"""问答接口模块。"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.api.routes.conversations import get_owned_conversation
from app.models import Conversation, Message, MessageRole, User
from app.schemas.conversation import ChatStreamRequest
from app.services.rag_service import rag_service

router = APIRouter()


@router.post("/stream")
def stream_chat(
    payload: ChatStreamRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """执行基于知识库的流式问答。"""
    prompt = payload.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="提问内容不能为空")

    conversation = _resolve_conversation(
        db=db,
        current_user=current_user,
        conversation_id=payload.conversation_id,
        prompt=prompt,
    )

    user_message = Message(
        id=str(uuid4()),
        conversation_id=conversation.id,
        role=MessageRole.USER,
        content=prompt,
        sources=[],
    )
    if conversation.title.strip() == "新对话":
        conversation.title = prompt[:24] or "新对话"
    conversation.updated_at = datetime.now(UTC)
    db.add(user_message)
    db.commit()

    return StreamingResponse(
        rag_service.stream_answer(
            conversation_id=conversation.id,
            prompt=prompt,
            use_context=payload.use_context,
        ),
        media_type="application/x-ndjson",
    )


def _resolve_conversation(db: Session, current_user: User, conversation_id: str | None, prompt: str) -> Conversation:
    """获取现有会话，或按首条问题自动创建会话。"""
    if conversation_id:
        return get_owned_conversation(db=db, conversation_id=conversation_id, user_id=current_user.id)

    title = prompt[:24] if len(prompt) > 24 else prompt
    conversation = Conversation(
        id=str(uuid4()),
        user_id=current_user.id,
        title=title or "新对话",
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)
    return conversation
