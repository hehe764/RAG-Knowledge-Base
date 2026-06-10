"""应用启动初始化服务。"""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import select

from app.core.config import settings
from app.core.db import SessionLocal
from app.core.security import get_password_hash
from app.models import User


def ensure_upload_dir() -> Path:
    """确保上传目录存在。"""
    upload_path = settings.upload_path
    upload_path.mkdir(parents=True, exist_ok=True)
    return upload_path


def seed_default_user() -> None:
    """初始化默认管理员账号。"""
    db = SessionLocal()
    try:
        existing_user = db.scalar(select(User).where(User.username == settings.admin_username))
        if existing_user:
            return

        admin_user = User(
            username=settings.admin_username,
            password_hash=get_password_hash(settings.admin_password),
        )
        db.add(admin_user)
        db.commit()
    finally:
        db.close()


def bootstrap_application() -> None:
    """执行应用启动准备动作。"""
    ensure_upload_dir()
    seed_default_user()
