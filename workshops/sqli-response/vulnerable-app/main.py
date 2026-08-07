import json

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

app = FastAPI(title="SQLi response workshop app")


def emit(event: str, client_ip: str, **fields: str) -> None:
    print(json.dumps({"event": event, "client_ip": client_ip, **fields}), flush=True)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/search")
def search(request: Request, q: str = ""):
    client_ip = request.client.host if request.client else "unknown"
    if "'" in q or "union" in q.lower() or "select" in q.lower():
        emit("sql_error", client_ip, path="/search", status="500", reason="syntax_error")
        return JSONResponse(status_code=500, content={"status": "sql_error", "client_ip": client_ip})

    emit("search", client_ip, path="/search", status="200")
    return {"status": "ok", "client_ip": client_ip}
