from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.extract import extract_text
from app.chunk import create_text_chunks
from app.embeddings import generate_embeddings
from app.vector_store import (
    add_chunks_to_vector_store,
    search_similar_chunks
)

from app.database import get_db
from app.models import Document


router = APIRouter(
    prefix="/documents",
    tags=["Documents"]
)


BASE_DIR = Path(__file__).resolve().parents[2]
UPLOAD_DIR = BASE_DIR / "data" / "uploads"


# ============================================================
# DAY 9 - LIST DOCUMENTS FROM POSTGRESQL
# ============================================================

@router.get("/")
def list_documents(
    db: Session = Depends(get_db)
):
    documents = (
        db.query(Document)
        .order_by(Document.uploaded_at.desc())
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
# SEARCH DOCUMENTS
# ============================================================

@router.get("/search")
def search_documents(
    query: str = Query(..., min_length=1),
    top_k: int = Query(3, ge=1, le=10)
):

    query = query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty"
        )

    try:

        query_embedding = generate_embeddings([query])[0]

        results = search_similar_chunks(
            query_embedding=query_embedding,
            top_k=top_k
        )

        documents = results.get("documents", [[]])[0]
        metadatas = results.get("metadatas", [[]])[0]
        distances = results.get("distances", [[]])[0]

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

        print(f"Search error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Failed to search documents"
        )


# ============================================================
# EXTRACT DOCUMENT TEXT
# ============================================================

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


# ============================================================
# CREATE DOCUMENT CHUNKS
# ============================================================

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

        pages = extract_text(file_path)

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


# ============================================================
# GENERATE DOCUMENT EMBEDDINGS
# ============================================================

@router.get("/{filename}/embeddings")
def embed_document(filename: str):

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

        # Step 3: Get text from chunks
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
        embeddings = generate_embeddings(texts)

    except HTTPException:

        raise

    except ValueError as error:

        raise HTTPException(
            status_code=400,
            detail=str(error)
        )

    except Exception as error:

        print(f"Embedding error: {error}")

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
def index_document(filename: str):

    filename = filename.strip()

    file_path = UPLOAD_DIR / filename

    if not file_path.exists():
        raise HTTPException(
            status_code=404,
            detail="Document not found"
        )

    try:

        pages = extract_text(file_path)

        chunks = create_text_chunks(
            pages=pages,
            filename=filename
        )

        texts = [
            chunk["text"]
            for chunk in chunks
        ]

        if not texts:
            raise HTTPException(
                status_code=400,
                detail="No text found in document"
            )

        embeddings = generate_embeddings(texts)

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

        print(f"Indexing error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Failed to index document"
        )