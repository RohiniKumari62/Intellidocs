from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.extract import extract_text


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


BASE_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = BASE_DIR / "data" / "uploads"


@router.get("/{filename}/extract")
def extract_document(filename: str):

    filename = filename.strip()
    file_path = UPLOAD_DIR / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:
        pages = extract_text(file_path)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:
        raise HTTPException(
            status_code=500,
            detail="Failed to extract document text"
        )

    return {
        "filename": filename,
        "total_pages": len(pages),
        "pages": pages
    }