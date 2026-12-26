from pathlib import Path
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.auth import get_current_user
from app.chunk import create_text_chunks
from app.database import SessionLocal
from app.embeddings import generate_embeddings
from app.extract import extract_text
from app.models import Document
from app.paths import UPLOAD_DIR
from app.vector_store import (
    add_document_chunks,
    delete_document_chunks,
    get_collection,
)


router = APIRouter(
    prefix="/upload",
    tags=["Upload"]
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
    # ============================================================
    # 1. Validate filename
    # ============================================================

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

    # ============================================================
    # 2. Read uploaded file
    # ============================================================

    try:
        file_content = await file.read()

    except Exception as error:
        print(
            "File read error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=400,
            detail="Failed to read uploaded file"
        )

    # ============================================================
    # 3. Validate file size
    # ============================================================

    if not file_content:
        raise HTTPException(
            status_code=400,
            detail="Uploaded file is empty"
        )

    if len(file_content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="File size must be 10 MB or less"
        )

    # ============================================================
    # 4. Generate internal UUID filename
    # ============================================================

    stored_filename = f"{uuid4().hex}{extension}"

    file_path = UPLOAD_DIR / stored_filename

    db = SessionLocal()

    document = None

    try:

        # ========================================================
        # 5. Save physical file
        # ========================================================

        file_path.write_bytes(file_content)

        if not file_path.exists():
            raise RuntimeError(
                "Uploaded file was not created"
            )

        # ========================================================
        # 6. Create database record
        # ========================================================

        document = Document(
            user_id=str(current_user.id),
            original_filename=filename,
            stored_filename=stored_filename,
            file_type=extension,
            file_size=len(file_content)
        )

        db.add(document)

        # Generate document.id before indexing into ChromaDB
        db.flush()

        # ========================================================
        # 7. Extract document text
        # ========================================================

        pages = extract_text(file_path)

        if not pages:
            raise ValueError(
                "No text could be extracted from the document"
            )

        # ========================================================
        # 8. Create text chunks
        # ========================================================

        chunks = create_text_chunks(
            pages=pages,
            filename=filename
        )

        if not chunks:
            raise ValueError(
                "No text chunks could be created from the document"
            )

        # ========================================================
        # 9. Generate embeddings
        # ========================================================

        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        embeddings = generate_embeddings(texts)

        if not embeddings:
            raise RuntimeError(
                "Failed to generate document embeddings"
            )

        if len(embeddings) != len(chunks):
            raise RuntimeError(
                "Number of embeddings does not match number of chunks"
            )

        # ========================================================
        # 10. Store chunks in ChromaDB
        # ========================================================

        chunks_added = add_document_chunks(
            chunks=chunks,
            embeddings=embeddings,
            user_id=str(current_user.id),
            document_id=document.id,
            original_filename=document.original_filename,
            stored_filename=document.stored_filename
        )

        if chunks_added != len(chunks):
            raise RuntimeError(
                "Not all document chunks were added to ChromaDB"
            )

        # ========================================================
        # 11. Commit database transaction
        # ========================================================

        db.commit()

        db.refresh(document)

        # ========================================================
        # 12. Return success response
        # ========================================================

        return {
            "message": "File uploaded and indexed successfully",
            "document_id": document.id,
            "user_id": str(current_user.id),
            "original_filename": document.original_filename,
            "stored_filename": document.stored_filename,
            "file_type": document.file_type,
            "file_size": document.file_size,
            "total_pages": len(pages),
            "total_chunks": len(chunks),
            "embedding_dimension": len(embeddings[0]),
            "collection": get_collection().name,
            "chunks_added": chunks_added
        }

    # ============================================================
    # Handle expected document-processing errors
    # ============================================================

    except ValueError as error:

        db.rollback()

        # Remove ChromaDB chunks if they were already added
        if document is not None and document.id is not None:
            try:
                delete_document_chunks(
                    user_id=str(current_user.id),
                    document_id=document.id
                )
            except Exception as cleanup_error:
                print(
                    "Chroma cleanup error: "
                    f"{type(cleanup_error).__name__}: "
                    f"{cleanup_error}"
                )

        # Remove physical file
        if file_path.exists():
            try:
                file_path.unlink()
            except Exception as cleanup_error:
                print(
                    "File cleanup error: "
                    f"{type(cleanup_error).__name__}: "
                    f"{cleanup_error}"
                )

        print(
            "Document processing error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    # ============================================================
    # Handle unexpected errors
    # ============================================================

    except Exception as error:

        db.rollback()

        # Remove ChromaDB chunks if they were already added
        if document is not None and document.id is not None:
            try:
                delete_document_chunks(
                    user_id=str(current_user.id),
                    document_id=document.id
                )
            except Exception as cleanup_error:
                print(
                    "Chroma cleanup error: "
                    f"{type(cleanup_error).__name__}: "
                    f"{cleanup_error}"
                )

        # Remove physical file
        if file_path.exists():
            try:
                file_path.unlink()
            except Exception as cleanup_error:
                print(
                    "File cleanup error: "
                    f"{type(cleanup_error).__name__}: "
                    f"{cleanup_error}"
                )

        print(
            "Upload/indexing error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to upload and index document"
        )

    finally:
        db.close()