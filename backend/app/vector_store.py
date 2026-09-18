import os
from pathlib import Path

import chromadb

BASE_DIR = Path(
    os.getenv(
        "INTELLIDOCS_DATA_ROOT",
        Path(__file__).resolve().parents[2]
    )
)

CHROMA_DIR = BASE_DIR / "chroma_db"

COLLECTION_NAME = "intellidocs_documents"

client = chromadb.PersistentClient(path=str(CHROMA_DIR))


def get_collection():
    return client.get_or_create_collection(
        name=COLLECTION_NAME
    )


def add_document_chunks(
    chunks: list[dict],
    embeddings: list[list[float]],
    user_id: str,
    document_id: int,
    original_filename: str,
    stored_filename: str,
):
    collection = get_collection()

    ids = []
    documents = []
    metadatas = []

    for chunk, embedding in zip(chunks, embeddings):
        chunk_id = chunk["chunk_id"]

        record_id = (
            f"{user_id}:{document_id}:{chunk_id}"
        )

        metadata = {
            "user_id": user_id,
            "document_id": document_id,
            "source": original_filename,
            "stored_filename": stored_filename,
            "chunk_id": chunk_id,
        }

        page_number = chunk.get("page_number")

        if page_number is not None:
            metadata["page_number"] = page_number

        ids.append(record_id)
        documents.append(chunk["text"])
        metadatas.append(metadata)

    if not ids:
        return 0

    collection.upsert(
        ids=ids,
        embeddings=embeddings,
        documents=documents,
        metadatas=metadatas,
    )

    return len(ids)


def delete_document_chunks(
    user_id: str,
    document_id: int,
):
    collection = get_collection()

    collection.delete(
        where={
            "$and": [
                {"user_id": user_id},
                {"document_id": document_id},
            ]
        }
    )


def search_similar_chunks(
    query_embedding: list[float],
    user_id: str,
    top_k: int = 3,
):
    collection = get_collection()

    total_records = collection.count()

    if total_records == 0:
        return {
            "documents": [[]],
            "metadatas": [[]],
            "distances": [[]],
        }

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(top_k, total_records),
        where={
            "user_id": user_id
        },
        include=[
            "documents",
            "metadatas",
            "distances",
        ],
    )

    return results


def reset_collection():
    try:
        client.delete_collection(
            name=COLLECTION_NAME
        )
        print(
            f"Deleted ChromaDB collection: {COLLECTION_NAME}"
        )
    except Exception:
        print(
            f"Collection '{COLLECTION_NAME}' did not exist."
        )

    get_collection()

    print(
        f"Created fresh ChromaDB collection: {COLLECTION_NAME}"
    )