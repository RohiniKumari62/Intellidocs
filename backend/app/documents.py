from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app import vector_store
from app.auth import User, current_user
from app.config import UPLOAD_DIR, settings
from app.database import get_db
from app.extract import READERS
from app.models import Document
from app.processing import process_document

router = APIRouter(prefix="/api/documents", tags=["documents"])


def present(d: Document) -> dict:
    return {
        "id": d.id, "name": d.original_filename, "type": d.file_type.lstrip("."), "size": d.file_size,
        "status": d.status, "error": d.error, "pages": d.page_count, "passages": d.chunk_count,
        "uploaded_at": d.uploaded_at,
    }


def _own(db: Session, user: User, document_id: int) -> Document:
    document = db.scalar(select(Document).where(Document.id == document_id, Document.user_id == user.id))
    if not document:
        raise HTTPException(404, "That document no longer exists.")
    return document


@router.get("")
def list_documents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(select(Document).where(Document.user_id == user.id).order_by(Document.id.desc()))
    limit = settings.guest_max_documents if user.guest else settings.max_documents
    return {"documents": [present(d) for d in rows], "limit": limit, "max_file_mb": settings.max_file_mb}


@router.post("", status_code=201)
def upload_document(
    background: BackgroundTasks,
    file: UploadFile = File(...),
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    name = Path((file.filename or "").replace("\\", "/")).name.replace("\x00", "").strip()[-255:]
    extension = Path(name).suffix.lower()
    if extension not in READERS:
        raise HTTPException(400, "Upload a PDF, DOCX or TXT file.")
    limit = settings.guest_max_documents if user.guest else settings.max_documents
    if db.scalar(select(func.count(Document.id)).where(Document.user_id == user.id)) >= limit:
        raise HTTPException(400, f"You can keep up to {limit} documents. Delete one to make room.")
    allowed = settings.max_file_mb * 1024 * 1024
    content = file.file.read(allowed + 1)
    if not content:
        raise HTTPException(400, "This file is empty.")
    if len(content) > allowed:
        raise HTTPException(413, f"Files can be up to {settings.max_file_mb} MB.")

    path = UPLOAD_DIR / f"{uuid4().hex}{extension}"
    path.write_bytes(content)
    document = Document(user_id=user.id, original_filename=name, stored_filename=path.name,
                        file_type=extension, file_size=len(content), status="processing")
    try:
        db.add(document)
        db.commit()
    except Exception:
        path.unlink(missing_ok=True)
        raise
    background.add_task(process_document, document.id)
    return present(document)


@router.post("/{document_id}/retry")
def retry_document(
    document_id: int, background: BackgroundTasks,
    user: User = Depends(current_user), db: Session = Depends(get_db),
):
    document = _own(db, user, document_id)
    if document.status == "failed":
        document.status, document.error = "processing", None
        db.commit()
        background.add_task(process_document, document.id)
    return present(document)


@router.delete("/{document_id}", status_code=204)
def delete_document(document_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    document = _own(db, user, document_id)
    vector_store.remove(document.id)
    db.delete(document)
    db.commit()
    (UPLOAD_DIR / document.stored_filename).unlink(missing_ok=True)
