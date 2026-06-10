"""接口依赖模块。"""

from __future__ import annotations

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.db import SessionLocal
from app.core.security import decode_access_token
from app.models import User

bearer_scheme = HTTPBearer(auto_error=False)


def get_db():
    """为每个请求提供独立数据库会话。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """尽量解析当前登录用户，失败时返回空值。"""
    if credentials is None:
        return None

    try:
        username = decode_access_token(credentials.credentials)
    except ValueError:
        return None

    return db.scalar(select(User).where(User.username == username))


def get_current_user(current_user: User | None = Depends(get_current_user_optional)) -> User:
    """要求当前请求必须已登录。"""
    if current_user is None:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="未登录或登录已失效")
    return current_user
