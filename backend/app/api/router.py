"""总路由聚合模块。"""

from fastapi import APIRouter

from app.api.routes import auth, chat, conversations, documents

api_router = APIRouter()
api_router.include_router(auth.router, prefix="/auth", tags=["认证"])
api_router.include_router(conversations.router, prefix="/conversations", tags=["会话"])
api_router.include_router(documents.router, prefix="/documents", tags=["知识库"])
api_router.include_router(chat.router, prefix="/chat", tags=["问答"])
