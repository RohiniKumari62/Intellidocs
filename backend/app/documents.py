from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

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
    search_similar_chunks,
)


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


# ============================================================
# Database dependency
# ============================================================

def get_database():
    db = SessionLocal()

    try:
        yield db

    finally:
        db.close()


# ============================================================
# Helper: get document owned by current user
# ============================================================

def get_owned_document(
    filename: str,
    user_id: str,
    db: Session,
):
    filename = filename.strip()

    document = (
        db.query(Document)
        .filter(
            Document.stored_filename == filename,
            Document.user_id == user_id
        )
        .first()
    )

    if not document:
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    return document


# ============================================================
# GET /
# List documents belonging to logged-in user
# ============================================================

@router.get("/")
def list_documents(
    current_user=Depends(get_current_user),
    db: Session = Depends(get_database),
):
    user_id = str(current_user.id)

    documents = (
        db.query(Document)
        .filter(
            Document.user_id == user_id
        )
        .order_by(
            Document.uploaded_at.desc()
        )
        .all()
    )

    return {
        "total_documents": len(documents),
        "documents": [
            {
                "id": document.id,
                "original_filename": document.original_filename,
                "stored_filename": document.stored_filename,
                "file_type": document.file_type,
                "file_size": document.file_size,
                "uploaded_at": document.uploaded_at,
            }
            for document in documents
        ],
    }


# ============================================================
# GET /me
# Return logged-in user information
# ============================================================

@router.get("/me")
def get_current_user_info(
    current_user=Depends(get_current_user),
):
    return {
        "user_id": str(current_user.id),
        "email": current_user.email,
    }


# ============================================================
# GET /search
# Search only logged-in user's indexed documents
# ============================================================

@router.get("/search")
def search_documents(
    query: str = Query(
        ...,
        min_length=1
    ),
    top_k: int = Query(
        3,
        ge=1,
        le=10
    ),
    current_user=Depends(get_current_user),
):
    query = query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty"
        )

    user_id = str(current_user.id)

    try:

        # --------------------------------------------------------
        # Generate query embedding
        # --------------------------------------------------------

        query_embedding = generate_embeddings(
            [query]
        )[0]

        # --------------------------------------------------------
        # Search only this user's ChromaDB chunks
        # --------------------------------------------------------

        results = search_similar_chunks(
            query_embedding=query_embedding,
            user_id=user_id,
            top_k=top_k
        )

        return {
            "query": query,
            "top_k": top_k,
            "results": results,
        }

    except Exception as error:

        print(
            "Document search error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to search documents"
        )


# ============================================================
# GET /{filename}/extract
# Extract text from user's own document
# ============================================================

@router.get("/{filename}/extract")
def extract_document(
    filename: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_database),
):
    user_id = str(current_user.id)

    document = get_owned_document(
        filename=filename,
        user_id=user_id,
        db=db
    )

    file_path = UPLOAD_DIR / document.stored_filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )

    try:

        pages = extract_text(file_path)

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(
            "Document extraction error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to extract document text"
        )

    return {
        "document_id": document.id,
        "original_filename": document.original_filename,
        "stored_filename": document.stored_filename,
        "total_pages": len(pages),
        "pages": pages,
    }


# ============================================================
# GET /{filename}/chunks
# Create chunks from user's own document
# ============================================================

@router.get("/{filename}/chunks")
def chunk_document(
    filename: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_database),
):
    user_id = str(current_user.id)

    document = get_owned_document(
        filename=filename,
        user_id=user_id,
        db=db
    )

    file_path = UPLOAD_DIR / document.stored_filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )

    try:

        # --------------------------------------------------------
        # Extract text
        # --------------------------------------------------------

        pages = extract_text(file_path)

        # --------------------------------------------------------
        # Create chunks
        # --------------------------------------------------------

        chunks = create_text_chunks(
            pages=pages,
            filename=document.original_filename
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(
            "Document chunking error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to create document chunks"
        )

    return {
        "document_id": document.id,
        "original_filename": document.original_filename,
        "stored_filename": document.stored_filename,
        "total_pages": len(pages),
        "total_chunks": len(chunks),
        "chunks": chunks,
    }


# ============================================================
# POST /{filename}/index
# Manually re-index an existing document
# ============================================================

@router.post("/{filename}/index")
def index_document(
    filename: str,
    current_user=Depends(get_current_user),
    db: Session = Depends(get_database),
):
    user_id = str(current_user.id)

    document = get_owned_document(
        filename=filename,
        user_id=user_id,
        db=db
    )

    file_path = UPLOAD_DIR / document.stored_filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )

    try:

        # ========================================================
        # 1. Extract text
        # ========================================================

        pages = extract_text(file_path)

        if not pages:
            raise HTTPException(
                status_code=400,
                detail="No text could be extracted from the document"
            )

        # ========================================================
        # 2. Create chunks
        # ========================================================

        chunks = create_text_chunks(
            pages=pages,
            filename=document.original_filename
        )

        if not chunks:
            raise HTTPException(
                status_code=400,
                detail="No text chunks could be created from the document"
            )

        # ========================================================
        # 3. Generate embeddings
        # ========================================================

        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        embeddings = generate_embeddings(texts)

        if not embeddings:
            raise HTTPException(
                status_code=500,
                detail="Failed to generate document embeddings"
            )

        if len(embeddings) != len(chunks):
            raise HTTPException(
                status_code=500,
                detail="Number of embeddings does not match number of chunks"
            )

        # ========================================================
        # 4. Delete previous ChromaDB chunks
        # ========================================================

        delete_document_chunks(
            user_id=user_id,
            document_id=document.id
        )

        # ========================================================
        # 5. Add fresh chunks to ChromaDB
        # ========================================================

        chunks_added = add_document_chunks(
            chunks=chunks,
            embeddings=embeddings,
            user_id=user_id,
            document_id=document.id,
            original_filename=document.original_filename,
            stored_filename=document.stored_filename
        )

        if chunks_added != len(chunks):
            raise HTTPException(
                status_code=500,
                detail="Not all document chunks were indexed"
            )

    except HTTPException:
        raise

    except ValueError as error:

        print(
            "Document indexing validation error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(
            "Document indexing error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to index document"
        )

    return {
        "message": "Document indexed successfully",
        "document_id": document.id,
        "user_id": user_id,
        "original_filename": document.original_filename,
        "stored_filename": document.stored_filename,
        "total_pages": len(pages),
        "total_chunks": len(chunks),
        "embedding_dimension": len(embeddings[0]),
        "collection": "intellidocs_documents",
        "chunks_added": chunks_added,
    }