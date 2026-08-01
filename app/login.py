"""登入邏輯 —— 監控課版本：失敗登入 / 登入嘗試寫進 log（指紋可見）。"""
import logging

from fastapi import APIRouter
from fastapi.responses import JSONResponse
from pydantic import BaseModel

logger = logging.getLogger("devops-demo")

router = APIRouter()


class LoginRequest(BaseModel):
    email: str | None = None
    password: str | None = None


@router.post("/login")
def login(body: LoginRequest):
    if not body.email or not body.email.strip():
        logger.warning("login failed: empty email")
        return JSONResponse(status_code=400, content={"error": "email is required"})
    logger.info("login attempt: email=%r", body.email)
    return {"message": f"welcome, {body.email}"}
