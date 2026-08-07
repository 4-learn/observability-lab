import ipaddress
import os
import subprocess

from fastapi import FastAPI, Header, HTTPException

app = FastAPI(title="SQLi isolated firewall receiver")
SECRET = os.environ["WEBHOOK_SECRET"]
BAN_TTL = int(os.getenv("BAN_TTL", "60"))
SET_NAME = "workshop-ban"
APP_PORT = "8000"


def run(*args: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    return subprocess.run(args, check=check, text=True, capture_output=True)


def validate_ip(value: str) -> str:
    ip = ipaddress.ip_address(value)
    if ip.is_loopback or ip.is_unspecified or ip.is_multicast:
        raise ValueError("unsafe source address")
    return str(ip)


def authorized(value: str | None) -> bool:
    return value == f"Bearer {SECRET}"


def firewall_rule() -> list[str]:
    return [
        "iptables", "-C", "INPUT", "-p", "tcp", "--dport", APP_PORT,
        "-m", "set", "--match-set", SET_NAME, "src", "-j", "DROP",
    ]


def setup_firewall() -> None:
    run("ipset", "create", SET_NAME, "hash:ip", "timeout", "300", "-exist")
    check_rule = firewall_rule()
    if run(*check_rule, check=False).returncode != 0:
        run("iptables", "-I", "INPUT", "-p", "tcp", "--dport", APP_PORT,
            "-m", "set", "--match-set", SET_NAME, "src", "-j", "DROP")


def cleanup_firewall() -> None:
    rule = firewall_rule()
    run("iptables", "-D", *rule[2:], check=False)
    run("ipset", "destroy", SET_NAME, check=False)


def active_bans() -> list[str]:
    result = run("ipset", "list", SET_NAME, check=False)
    if result.returncode != 0:
        return []
    members = False
    values = []
    for line in result.stdout.splitlines():
        if line == "Members:":
            members = True
            continue
        if members and line.strip():
            values.append(line.split(" timeout ", 1)[0].strip())
    return values


@app.on_event("startup")
def startup() -> None:
    setup_firewall()


@app.on_event("shutdown")
def shutdown() -> None:
    cleanup_firewall()


@app.get("/health")
def health():
    return {"status": "ok", "firewall": "isolated-ipset"}


@app.get("/bans")
def list_bans():
    return {"bans": active_bans()}


@app.post("/api/alerts/grafana")
def grafana_webhook(payload: dict, authorization: str | None = Header(None)):
    if not authorized(authorization):
        raise HTTPException(status_code=401, detail="invalid webhook secret")

    actions = []
    for alert in payload.get("alerts", []):
        labels = alert.get("labels", {})
        if alert.get("status") != "firing" or labels.get("alertname") != "SQLInjectionBurst":
            print({"ignored": True, "status": alert.get("status"), "labels": labels}, flush=True)
            continue
        try:
            source_ip = validate_ip(labels["client_ip"])
        except (KeyError, ValueError) as exc:
            print({"ignored": True, "reason": str(exc), "labels": labels}, flush=True)
            continue
        run("ipset", "add", SET_NAME, source_ip, "timeout", str(BAN_TTL), "-exist")
        actions.append({"action": "ban", "ip": source_ip, "ttl": BAN_TTL})
    return {"accepted": True, "actions": actions}


@app.post("/unban/{source_ip}")
def unban(source_ip: str, authorization: str | None = Header(None)):
    if not authorized(authorization):
        raise HTTPException(status_code=401, detail="invalid webhook secret")
    try:
        source_ip = validate_ip(source_ip)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    run("ipset", "del", SET_NAME, source_ip, check=False)
    return {"unbanned": source_ip}


@app.post("/reset")
def reset(authorization: str | None = Header(None)):
    if not authorized(authorization):
        raise HTTPException(status_code=401, detail="invalid webhook secret")
    run("ipset", "flush", SET_NAME)
    return {"reset": True}
