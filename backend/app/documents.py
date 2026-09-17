from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.auth import get_current_user
from app.database import SessionLocal, get_db
from app.models import Document
from app.extract import extract_text
from app.chunk import create_text_chunks
from app.embeddings import generate_embeddings
from app.vector_store import (
    add_chunks_to_vector_store,
    search_similar_chunks
)


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


BASE_DIR = Path(__file__).resolve().parents[2]

UPLOAD_DIR = BASE_DIR / "data" / "uploads"


# ============================================================
# HELPER - VERIFY DOCUMENT OWNERSHIP
# ============================================================

def get_user_document(
    filename: str,
    user_id: str
):
    """
    Find a document that belongs to the authenticated user.
    """

    db = SessionLocal()

    try:
        document = (
            db.query(Document)
            .filter(
                Document.stored_filename == filename,
                Document.user_id == user_id
            )
            .first()
        )

        return document

    finally:
        db.close()


# ============================================================
# LIST CURRENT USER'S DOCUMENTS
# ============================================================

@router.get("/")
def list_documents(
    db: Session = Depends(get_db),
    current_user=Depends(get_current_user)
):
    """
    Return only documents belonging to the authenticated user.
    """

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
                "uploaded_at": document.uploaded_at
            }
            for document in documents
        ]
    }


# ============================================================
# CURRENT USER INFORMATION
# ============================================================

@router.get("/me")
def get_current_user_info(
    current_user=Depends(get_current_user)
):
    """
    Return information about the authenticated user.
    """

    return {
        "user_id": str(current_user.id),
        "email": current_user.email
    }


# ============================================================
# SEARCH DOCUMENTS
# ============================================================

@router.get("/search")
def search_documents(
    query: str = Query(..., min_length=1),
    top_k: int = Query(3, ge=1, le=10)
):
    """
    Search the ChromaDB vector store.

    NOTE:
    User-level filtering is not implemented here yet because
    the existing ChromaDB records do not contain user_id metadata.
    This will be handled during the vector-store security update.
    """

    query = query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty"
        )

    try:

        query_embedding = generate_embeddings(
            [query]
        )[0]

        results = search_similar_chunks(
            query_embedding=query_embedding,
            top_k=top_k
        )

        documents = results.get(
            "documents",
            [[]]
        )[0]

        metadatas = results.get(
            "metadatas",
            [[]]
        )[0]

        distances = results.get(
            "distances",
            [[]]
        )[0]

        matches = []

        for document, metadata, distance in zip(
            documents,
            metadatas,
            distances
        ):

            matches.append({
                "text": document,
                "source": metadata.get("source"),
                "page_number": metadata.get("page_number"),
                "chunk_id": metadata.get("chunk_id"),
                "distance": distance
            })

        return {
            "query": query,
            "top_k": top_k,
            "matches": matches
        }

    except Exception as error:

        print(
            f"Search error: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to search documents"
        )


# ============================================================
# EXTRACT DOCUMENT TEXT
# ============================================================

@router.get("/{filename}/extract")
def extract_document(
    filename: str,
    current_user=Depends(get_current_user)
):
    """
    Extract text from a document belonging to the current user.
    """

    filename = filename.strip()

    user_id = str(
        current_user.id
    )

    document = get_user_document(
        filename=filename,
        user_id=user_id
    )

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = UPLOAD_DIR / filename

    if not file_path.exists():

        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )

    try:

        pages = extract_text(
            file_path
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(
            f"Extraction error: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to extract document text"
        )

    return {
        "filename": filename,
        "total_pages": len(pages),
        "pages": pages
    }


# ============================================================
# CREATE DOCUMENT CHUNKS
# ============================================================

@router.get("/{filename}/chunks")
def chunk_document(
    filename: str,
    current_user=Depends(get_current_user)
):
    """
    Create text chunks from a document belonging
    to the current user.
    """

    filename = filename.strip()

    user_id = str(
        current_user.id
    )

    document = get_user_document(
        filename=filename,
        user_id=user_id
    )

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = UPLOAD_DIR / filename

    if not file_path.exists():

        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )

    try:

        pages = extract_text(
            file_path
        )

        chunks = create_text_chunks(
            pages=pages,
            filename=filename
        )

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(
            f"Chunking error: {error}"
        )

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


# ============================================================
# GENERATE DOCUMENT EMBEDDINGS
# ============================================================

@router.get("/{filename}/embeddings")
def embed_document(
    filename: str,
    current_user=Depends(get_current_user)
):
    """
    Generate embeddings for a document belonging
    to the current user.
    """

    filename = filename.strip()

    user_id = str(
        current_user.id
    )

    document = get_user_document(
        filename=filename,
        user_id=user_id
    )

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = UPLOAD_DIR / filename

    if not file_path.exists():

        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )

    try:

        # Step 1: Extract text

        pages = extract_text(
            file_path
        )

        # Step 2: Create chunks

        chunks = create_text_chunks(
            pages=pages,
            filename=filename
        )

        # Step 3: Get chunk text

        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        if not texts:

            raise HTTPException(
                status_code=400,
                detail="No text found in document"
            )

        # Step 4: Generate embeddings

        embeddings = generate_embeddings(
            texts
        )

    except HTTPException:

        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(
            f"Embedding error: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to generate embeddings"
        )

    return {
        "filename": filename,
        "total_chunks": len(chunks),
        "embedding_dimension": len(embeddings[0]),
        "embeddings": embeddings
    }


# ============================================================
# INDEX DOCUMENT INTO CHROMADB
# ============================================================

@router.post("/{filename}/index")
def index_document(
    filename: str,
    current_user=Depends(get_current_user)
):
    """
    Extract, chunk, embed and index a document
    belonging to the current user.
    """

    filename = filename.strip()

    user_id = str(
        current_user.id
    )

    document = get_user_document(
        filename=filename,
        user_id=user_id
    )

    if not document:

        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    file_path = UPLOAD_DIR / filename

    if not file_path.exists():

        raise HTTPException(
            status_code=404,
            detail="Document file not found"
        )

    try:

        # Step 1: Extract text

        pages = extract_text(
            file_path
        )

        # Step 2: Create chunks

        chunks = create_text_chunks(
            pages=pages,
            filename=filename
        )

        # Step 3: Get chunk text

        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        if not texts:

            raise HTTPException(
                status_code=400,
                detail="No text found in document"
            )

        # Step 4: Generate embeddings

        embeddings = generate_embeddings(
            texts
        )

        # Step 5: Store vectors

        result = add_chunks_to_vector_store(
            chunks=chunks,
            embeddings=embeddings
        )

        return {
            "filename": filename,
            "total_pages": len(pages),
            "total_chunks": len(chunks),
            "embedding_dimension": len(embeddings[0]),
            "vector_store": result
        }

    except HTTPException:

        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(
            f"Indexing error: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to index document"
        )