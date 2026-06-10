"""会话接口模块。"""

from __future__ import annotations

from datetime import UTC, datetime
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models import Conversation, Message, User
from app.schemas.conversation import ConversationCreate, ConversationDetail, ConversationRead, MessageRead
from app.utils.response import success_response

router = APIRouter()


def get_owned_conversation(db: Session, conversation_id: str, user_id: int) -> Conversation:
    """获取当前用户拥有的会话。"""
    conversation = db.scalar(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user_id),
    )
    if conversation is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="会话不存在")
    return conversation


@router.get("")
def list_conversations(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """返回当前用户的全部会话列表。"""
    rows = db.execute(
        select(
            Conversation,
            func.count(Message.id).label("message_count"),
        )
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .where(Conversation.user_id == current_user.id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc()),
    ).all()

    items = [
        ConversationRead(
            id=conversation.id,
            title=conversation.title,
            created_at=conversation.created_at,
            updated_at=conversation.updated_at,
            message_count=message_count,
        ).model_dump()
        for conversation, message_count in rows
    ]
    return success_response(data=items)


@router.post("")
def create_conversation(
    payload: ConversationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """创建新会话。"""
    conversation = Conversation(
        id=str(uuid4()),
        user_id=current_user.id,
        title=(payload.title or "新对话").strip() or "新对话",
    )
    db.add(conversation)
    db.commit()
    db.refresh(conversation)

    data = ConversationRead(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        message_count=0,
    ).model_dump()
    return success_response(data=data, message="会话创建成功")


@router.get("/{conversation_id}/messages")
def get_conversation_messages(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """返回指定会话的详细消息记录。"""
    conversation = get_owned_conversation(db=db, conversation_id=conversation_id, user_id=current_user.id)
    messages = db.scalars(
        select(Message).where(Message.conversation_id == conversation_id).order_by(Message.created_at.asc()),
    ).all()

    data = ConversationDetail(
        id=conversation.id,
        title=conversation.title,
        created_at=conversation.created_at,
        updated_at=conversation.updated_at,
        messages=[
            MessageRead(
                id=message.id,
                role=message.role.value.lower(),
                content=message.content,
                sources=message.sources,
                created_at=message.created_at,
            )
            for message in messages
        ],
    ).model_dump()
    return success_response(data=data)


@router.delete("/{conversation_id}")
def delete_conversation(
    conversation_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除指定会话。"""
    conversation = get_owned_conversation(db=db, conversation_id=conversation_id, user_id=current_user.id)
    conversation.updated_at = datetime.now(UTC)
    db.delete(conversation)
    db.commit()
    return success_response(data=True, message="会话删除成功")
