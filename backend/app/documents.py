from pathlib import Path

from fastapi import APIRouter, HTTPException

from app.extract import extract_text
from app.chunk import create_text_chunks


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


@router.get("/{filename}/chunks")
def chunk_document(filename: str):

    filename = filename.strip()

    file_path = UPLOAD_DIR / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:

        # Step 1: Extract text
        pages = extract_text(file_path)

        # Step 2: Create chunks
        chunks = create_text_chunks(
            pages=pages,
            filename=filename
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception:

        raise HTTPException(
            status_code=500,
            detail="Failed to create document chunks"
        )

    return {
        "filename": filename,
        "total_pages": len(pages),
        "total_chunks": len(chunks),
        "chunks": chunks
    }