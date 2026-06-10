"""认证接口模块。"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user_optional, get_db
from app.core.security import create_access_token, verify_password
from app.models import User
from app.schemas.auth import LoginRequest, SessionResponse, TokenResponse, UserProfile
from app.utils.response import success_response

router = APIRouter()


@router.post("/login")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """使用账号密码登录并返回 JWT。"""
    user = db.scalar(select(User).where(User.username == payload.username))
    if user is None or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="用户名或密码错误")

    token = create_access_token(subject=user.username)
    data = TokenResponse(access_token=token, user=UserProfile.model_validate(user)).model_dump()
    return success_response(data=data, message="登录成功")


@router.get("/session")
def session(current_user: User | None = Depends(get_current_user_optional)):
    """返回当前登录态。"""
    if current_user is None:
        data = SessionResponse(authenticated=False, user=None).model_dump()
        return success_response(data=data)

    data = SessionResponse(authenticated=True, user=UserProfile.model_validate(current_user)).model_dump()
    return success_response(data=data)


@router.post("/logout")
def logout():
    """登出接口，前端主要用于统一清理本地令牌。"""
    return success_response(data=True, message="退出登录成功")
