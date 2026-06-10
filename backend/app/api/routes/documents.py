"""知识库文档接口模块。"""

from __future__ import annotations

from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models import Document, DocumentStatus, IngestionJob, IngestionJobStatus, User
from app.schemas.document import DocumentRead
from app.services.document_service import document_service
from app.utils.response import success_response

router = APIRouter()


@router.get("")
def list_documents(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """列出全部知识库文档。"""
    _ = current_user
    documents = db.scalars(select(Document).order_by(Document.created_at.desc())).all()
    items = [DocumentRead.model_validate(document).model_dump() for document in documents]
    return success_response(data=items)


@router.post("/upload")
def upload_document(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """上传文档并触发后台入库。"""
    _ = current_user
    content = file.file.read()
    try:
        document_service.validate_upload(file=file, content=content)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    document, job = document_service.build_document(file=file, content=content)
    document_service.save_file(stored_name=document.stored_name, content=content)

    db.add(document)
    db.add(job)
    db.commit()
    db.refresh(document)
    db.refresh(job)

    background_tasks.add_task(document_service.ingest_document, document.id, job.id)
    data = DocumentRead.model_validate(document).model_dump()
    return success_response(data=data, message="文档上传成功，正在入库")


@router.delete("/{document_id}")
def delete_document(
    document_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """删除知识库文档。"""
    _ = current_user
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")

    document_service.delete_document(document_id=document_id)
    return success_response(data=True, message="文档删除成功")


@router.post("/{document_id}/reindex")
def reindex_document(
    document_id: str,
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """重新构建指定文档的知识索引。"""
    _ = current_user
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="文档不存在")

    document.status = DocumentStatus.PROCESSING
    document.error_message = None
    job = IngestionJob(id=str(uuid4()), document_id=document_id, status=IngestionJobStatus.PROCESSING)
    db.add(job)
    db.commit()
    db.refresh(document)
    db.refresh(job)

    background_tasks.add_task(document_service.ingest_document, document.id, job.id)
    data = DocumentRead.model_validate(document).model_dump()
    return success_response(data=data, message="文档重建任务已开始")
