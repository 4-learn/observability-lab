"""登入邏輯 —— 監控課版本：真實檢查帳號密碼。

- 固定帳號（demo@example.com / secret），猜錯回 401 並寫 `login failed`（指紋可見）
- 帳號正確回 200（`login ok`），讓「成功登入」也有 log 可比對
"""
import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

logger = logging.getLogger("devops-demo")

router = APIRouter()

VALID_EMAIL = "demo@example.com"
VALID_PASSWORD = "secret"


class LoginRequest(BaseModel):
    email: str | None = None
    password: str | None = None


@router.post("/login")
def login(body: LoginRequest):
    email = (body.email or "").strip()
    password = body.password or ""
    if email != VALID_EMAIL or password != VALID_PASSWORD:
        logger.warning("login failed: email=%r", email)
        return JSONResponse(status_code=401, content={"error": "invalid credentials"})
    logger.info("login ok: email=%r", email)
    return {"message": f"welcome, {email}"}
