import chromadb
from chromadb.config import Settings as ChromaSettings

from app.config import CHROMA_DIR

_client = chromadb.PersistentClient(path=str(CHROMA_DIR), settings=ChromaSettings(anonymized_telemetry=False))
_collection = _client.get_or_create_collection(
    "intellidocs_passages", metadata={"hnsw:space": "cosine"}, embedding_function=None
)


def add(user_id: str, document_id: int, filename: str, chunks: list[dict], vectors: list[list[float]]) -> None:
    for start in range(0, len(chunks), 1000):
        part = chunks[start:start + 1000]
        _collection.upsert(
            ids=[f"{document_id}:{c['index']}" for c in part],
            embeddings=vectors[start:start + 1000],
            documents=[c["text"] for c in part],
            metadatas=[
                {"user_id": user_id, "document_id": document_id, "filename": filename, "page": c["page"] or 0}
                for c in part
            ],
        )


def remove(document_id: int) -> None:
    _collection.delete(where={"document_id": document_id})


def search(user_id: str, vector: list[float], limit: int, document_ids: list[int] | None = None) -> list[dict]:
    """Closest passages, only ever from this user's documents."""
    where: dict = {"user_id": user_id}
    if document_ids:
        where = {"$and": [where, {"document_id": {"$in": document_ids}}]}
    found = _collection.query(
        query_embeddings=[vector], n_results=limit, where=where, include=["documents", "metadatas", "distances"]
    )
    return [
        {
            "id": passage_id, "text": text, "document_id": meta["document_id"], "filename": meta["filename"],
            "page": meta["page"] or None, "score": 1 - distance,
        }
        for passage_id, text, meta, distance in zip(
            found["ids"][0], found["documents"][0], found["metadatas"][0], found["distances"][0]
        )
    ]
