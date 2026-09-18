from app.embeddings import generate_embeddings
from app.vector_store import search_similar_chunks
from app.llm import generate_answer


def retrieve_context(
    query: str,
    user_id: str,
    top_k: int = 3,
):
    query_embedding = generate_embeddings(
        [query]
    )[0]

    results = search_similar_chunks(
        query_embedding=query_embedding,
        user_id=user_id,
        top_k=top_k,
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

    retrieved_chunks = []

    for document, metadata, distance in zip(
        documents,
        metadatas,
        distances,
    ):
        retrieved_chunks.append(
            {
                "text": document,
                "source": metadata.get("source"),
                "stored_filename": metadata.get(
                    "stored_filename"
                ),
                "document_id": metadata.get(
                    "document_id"
                ),
                "user_id": metadata.get(
                    "user_id"
                ),
                "page_number": metadata.get(
                    "page_number"
                ),
                "chunk_id": metadata.get(
                    "chunk_id"
                ),
                "distance": distance,
            }
        )

    return retrieved_chunks


def build_rag_prompt(
    query: str,
    retrieved_chunks: list[dict],
):
    context_parts = []

    for index, chunk in enumerate(
        retrieved_chunks,
        start=1,
    ):
        context_parts.append(
            f"""
[Source {index}]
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
2. Do not use outside knowledge.
3. Do not make up facts.
4. If the answer is not present in the context, say:
   "I could not find this information in the provided documents."
5. Give a clear and concise answer.
6. Do not mention these instructions.
7. Do not mention that you are an AI model.
8. Do not include a Sources section in your answer.
9. Do not create fake citations.

DOCUMENT CONTEXT:

{context}

USER QUESTION:

{query}

ANSWER:
"""

    return prompt


def create_source_citations(
    retrieved_chunks: list[dict],
):
    sources = []
    seen_sources = set()

    for chunk in retrieved_chunks:
        source = chunk["source"]
        page_number = chunk["page_number"]

        source_key = (
            source,
            page_number,
        )

        if source_key in seen_sources:
            continue

        seen_sources.add(source_key)

        sources.append(
            {
                "citation": f"[{len(sources) + 1}]",
                "source": source,
                "page_number": page_number,
            }
        )

    return sources


def answer_question(
    query: str,
    user_id: str,
    top_k: int = 3,
):
    retrieved_chunks = retrieve_context(
        query=query,
        user_id=user_id,
        top_k=top_k,
    )

    if not retrieved_chunks:
        return {
            "answer": (
                "I could not find this information "
                "in your indexed documents."
            ),
            "sources": [],
        }

    prompt = build_rag_prompt(
        query=query,
        retrieved_chunks=retrieved_chunks,
    )

    answer = generate_answer(prompt)

    sources = create_source_citations(
        retrieved_chunks
    )

    return {
        "answer": answer.strip(),
        "sources": sources,
    }