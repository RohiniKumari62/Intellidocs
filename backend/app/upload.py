from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import SessionLocal
from app.models import Document


router = APIRouter(
    prefix="/upload",
    tags=["Upload"]
)


BASE_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = BASE_DIR / "data" / "uploads"

UPLOAD_DIR.mkdir(
    parents=True,
    exist_ok=True
)


ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt"
}

MAX_FILE_SIZE = 10 * 1024 * 1024


@router.post("/")
async def upload_file(
    file: UploadFile = File(...),
    current_user=Depends(get_current_user)
):
    filename = (file.filename or "").strip()

    if not filename:
        raise HTTPException(
            status_code=400,
            detail="Filename cannot be empty"
        )

    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX, and TXT files are supported"
        )

    file_content = await file.read()

    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must be 10 MB or less"
        )

    stored_filename = f"{uuid4().hex}{extension}"

    file_path = UPLOAD_DIR / stored_filename

    try:
        file_path.write_bytes(file_content)

    except Exception as error:
        print(f"File save error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Failed to save uploaded file"
        )

    db: Session = SessionLocal()

    try:
        document = Document(
            user_id=str(current_user.id),
            original_filename=filename,
            stored_filename=stored_filename,
            file_type=extension,
            file_size=len(file_content)
        )

        db.add(document)

        db.commit()

        db.refresh(document)

    except Exception as error:
        db.rollback()

        if file_path.exists():
            file_path.unlink()

        print(f"Database save error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Failed to save document metadata"
        )

    finally:
        db.close()

    return {
        "message": "File uploaded successfully",
        "document_id": document.id,
        "user_id": str(current_user.id),
        "original_filename": document.original_filename,
        "stored_filename": document.stored_filename,
        "file_type": document.file_type,
        "file_size": document.file_size
    }