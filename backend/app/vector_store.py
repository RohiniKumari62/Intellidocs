from pathlib import Path

import chromadb


BASE_DIR = Path(__file__).resolve().parents[2]

CHROMA_DIR = BASE_DIR / "chroma_db"


def get_chroma_client():
    return chromadb.PersistentClient(
        path=str(CHROMA_DIR)
    )


def get_collection():
    client = get_chroma_client()

    collection = client.get_or_create_collection(
        name="intellidocs_documents"
    )

    return collection


def add_chunks_to_vector_store(
    chunks: list[dict],
    embeddings: list[list[float]]
):
    collection = get_collection()

    documents = []
    ids = []
    metadatas = []

    for chunk in chunks:
        chunk_id = f"{chunk['source']}_{chunk['chunk_id']}"

        documents.append(chunk["text"])

        ids.append(chunk_id)

        metadatas.append({
            "source": chunk["source"],
            "page_number": chunk["page_number"],
            "chunk_id": chunk["chunk_id"]
        })

    collection.upsert(
        ids=ids,
        documents=documents,
        embeddings=embeddings,
        metadatas=metadatas
    )

    return {
        "collection": collection.name,
        "chunks_added": len(documents)
    }


def search_similar_chunks(
    query_embedding: list[float],
    top_k: int = 3
):
    collection = get_collection()

    results = collection.query(
        query_embeddings=[query_embedding],
        n_results=top_k
    )

    return results