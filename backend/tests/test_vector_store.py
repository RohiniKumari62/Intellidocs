import uuid

import chromadb


def test_chromadb_user_isolation():
    client = chromadb.Client()

    collection_name = f"test_isolation_{uuid.uuid4().hex}"

    collection = client.create_collection(
        name=collection_name
    )

    user_a = "user-a-test"
    user_b = "user-b-test"

    collection.add(
        ids=[
            f"{user_a}:1:0",
            f"{user_b}:2:0",
        ],
        documents=[
            "User A private document contains working hours.",
            "User B private document contains training information.",
        ],
        embeddings=[
            [1.0, 0.0, 0.0],
            [0.0, 1.0, 0.0],
        ],
        metadatas=[
            {
                "user_id": user_a,
                "document_id": 1,
                "source": "user_a.pdf",
                "chunk_id": 0,
            },
            {
                "user_id": user_b,
                "document_id": 2,
                "source": "user_b.pdf",
                "chunk_id": 0,
            },
        ],
    )

    user_a_results = collection.query(
        query_embeddings=[[1.0, 0.0, 0.0]],
        n_results=10,
        where={"user_id": user_a},
    )

    user_b_results = collection.query(
        query_embeddings=[[0.0, 1.0, 0.0]],
        n_results=10,
        where={"user_id": user_b},
    )

    assert len(user_a_results["documents"][0]) == 1
    assert len(user_b_results["documents"][0]) == 1

    assert (
        user_a_results["metadatas"][0][0]["user_id"]
        == user_a
    )

    assert (
        user_b_results["metadatas"][0][0]["user_id"]
        == user_b
    )

    assert (
        user_a_results["metadatas"][0][0]["source"]
        == "user_a.pdf"
    )

    assert (
        user_b_results["metadatas"][0][0]["source"]
        == "user_b.pdf"
    )

    client.delete_collection(collection_name)