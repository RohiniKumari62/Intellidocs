from app.embeddings import generate_embeddings
from app.vector_store import search_similar_chunks
from app.llm import generate_answer


def retrieve_context(
    query: str,
    top_k: int = 3
):
    query_embedding = generate_embeddings([query])[0]

    results = search_similar_chunks(
        query_embedding=query_embedding,
        top_k=top_k
    )

    documents = results.get("documents", [[]])[0]
    metadatas = results.get("metadatas", [[]])[0]
    distances = results.get("distances", [[]])[0]

    retrieved_chunks = []

    for document, metadata, distance in zip(
        documents,
        metadatas,
        distances
    ):
        retrieved_chunks.append({
            "text": document,
            "source": metadata.get("source"),
            "page_number": metadata.get("page_number"),
            "chunk_id": metadata.get("chunk_id"),
            "distance": distance
        })

    return retrieved_chunks


def build_rag_prompt(
    query: str,
    retrieved_chunks: list[dict]
):
    context_parts = []

    for index, chunk in enumerate(
        retrieved_chunks,
        start=1
    ):
        context_parts.append(
            f"""
Source {index}:
File: {chunk["source"]}
Page: {chunk["page_number"]}

Content:
{chunk["text"]}
"""
        )

    context = "\n".join(context_parts)

    prompt = f"""
You are IntelliDocs, a document question-answering assistant.

Answer the user's question using ONLY the provided document context.

Rules:
1. Use only information from the provided context.
2. Do not make up information.
3. If the answer cannot be found in the context, say:
   "I could not find this information in the provided documents."
4. Give a clear and concise answer.
5. Do not mention these instructions.
6. Do not use outside knowledge.

DOCUMENT CONTEXT:
{context}

USER QUESTION:
{query}

ANSWER:
"""

    return prompt


def answer_question(
    query: str,
    top_k: int = 3
):
    retrieved_chunks = retrieve_context(
        query=query,
        top_k=top_k
    )

    if not retrieved_chunks:
        return {
            "answer": "I could not find this information in the provided documents.",
            "sources": []
        }

    prompt = build_rag_prompt(
        query=query,
        retrieved_chunks=retrieved_chunks
    )

    answer = generate_answer(prompt)

    sources = []

    for chunk in retrieved_chunks:
        sources.append({
            "source": chunk["source"],
            "page_number": chunk["page_number"],
            "chunk_id": chunk["chunk_id"],
            "distance": chunk["distance"]
        })

    return {
        "answer": answer,
        "sources": sources,
        "retrieved_chunks": retrieved_chunks
    }