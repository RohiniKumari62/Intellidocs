from fastapi import APIRouter, HTTPException, Query

from app.rag import answer_question


router = APIRouter(
    prefix="/qa",
    tags=["Question Answering"]
)


@router.get("/ask")
def ask_question(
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
        result = answer_question(
            query=query,
            top_k=top_k
        )

        return {
            "query": query,
            "answer": result["answer"],
            "sources": result["sources"],
            "retrieved_chunks": result["retrieved_chunks"]
        }

    except Exception as error:
        print(f"Question answering error: {error}")

        raise HTTPException(
            status_code=500,
            detail="Failed to generate answer"
        )