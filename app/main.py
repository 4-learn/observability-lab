"""hello —— 監控課版本：加 /metrics 端點 + application logging。

基礎是 devops-demo（DevOps 課的 FastAPI app），這版為了「能觀測」加了：
1. /metrics 端點（Prometheus 抓）
2. application logging（登入嘗試寫進 log，讓「指紋」看得見）
"""
import logging
import os

from fastapi import FastAPI
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from starlette.responses import Response

from app.login import router as login_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger("devops-demo")

VERSION = os.getenv("APP_VERSION", "v1.0")

app = FastAPI(title="hello")
app.include_router(login_router)

REQUESTS = Counter("http_requests_total", "total requests", ["method", "path", "status"])
REQUEST_TIME = Histogram("http_request_duration_seconds", "request duration", ["method", "path"])


@app.middleware("http")
async def metrics(request, call_next):
    # /metrics 是 Prometheus 自己刮的，計進 metric/log 只會製造噪音，直接放行
    if request.url.path == "/metrics":
        return await call_next(request)
    path = request.url.path
    with REQUEST_TIME.labels(request.method, path).time():
        response = await call_next(request)
    REQUESTS.labels(request.method, path, response.status_code).inc()
    logger.info("%s %s -> %s", request.method, path, response.status_code)
    return response


@app.get("/")
def root():
    return {"service": "hello", "version": VERSION}


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/metrics")
def metrics():
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)
