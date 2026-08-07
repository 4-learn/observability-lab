# SQLi Response Workshop

This profile is intentionally isolated from the normal `devops-demo` service.
The receiver shares the SQLi App network namespace and directly operates an
`ipset` rule in that isolated namespace. It does not change the host firewall.

## Start

```bash
docker compose --profile sqli-response up -d --build
```

| Service | URL |
|---|---|
| Vulnerable app | http://localhost:8022 |
| Alert receiver | http://localhost:18000 |
| Grafana | http://localhost:3000 (admin / admin) |

## Capture the actual client IP

```bash
curl -i -G http://localhost:8022/search \
  --data-urlencode "q=' OR '1'='1"
docker compose logs sqli-vulnerable-app
```

The response and JSON log show the IP seen by the App. It is often a Docker
gateway address rather than the IP shown by `ip addr` on the student laptop.

Repeat the request four times. The provisioned Grafana rule should fire and
send a Webhook to the receiver. The receiver adds the IP to an `ipset` with a
60-second timeout. Later requests to the App port will time out until the TTL
expires.

## Inspect and recover

```bash
curl http://localhost:18000/bans
curl -X POST http://localhost:18000/unban/<CLIENT_IP> \
  -H 'Authorization: Bearer workshop-secret'
curl -X POST http://localhost:18000/reset \
  -H 'Authorization: Bearer workshop-secret'
```

The iptables rule is limited to the App port inside the shared namespace. No
host firewall is modified. Use `curl --max-time 3` when testing a blocked
request because a dropped packet does not return HTTP `403`.
