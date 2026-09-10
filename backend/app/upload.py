from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, UploadFile, File, HTTPException


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


# Get the IntelliDocs project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Store uploaded files in:
# D:\GEN-AI\IntelliDocs\data\uploads
UPLOAD_DIR = BASE_DIR / "data" / "uploads"


ALLOWED_EXTENSIONS = {
    ".pdf",
    ".docx",
    ".txt"
}


MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB


@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):

    # Check if a file was selected
    if not file.filename:
        raise HTTPException(
            status_code=400,
            detail="No file selected"
        )


    # Get file extension
    file_extension = Path(file.filename).suffix.lower()


    # Validate file type
    if file_extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail="Only PDF, DOCX, and TXT files are allowed"
        )


    # Read uploaded file
    file_content = await file.read()


    # Validate file size
    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must be less than 10 MB"
        )


    # Create upload directory if it doesn't exist
    UPLOAD_DIR.mkdir(
        parents=True,
        exist_ok=True
    )


    # Generate unique filename
    unique_filename = f"{uuid4().hex}{file_extension}"


    # Create complete file path
    file_path = UPLOAD_DIR / unique_filename


    # Save file
    file_path.write_bytes(file_content)


    return {
        "message": "Document uploaded successfully",
        "original_filename": file.filename,
        "saved_filename": unique_filename,
        "file_type": file_extension,
        "file_size": len(file_content)
    }