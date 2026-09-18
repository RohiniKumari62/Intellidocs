from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Query,
)

from app.auth import get_current_user
from app.rag import answer_question


router = APIRouter(
    prefix="/qa",
    tags=["Question Answering"],
)


@router.get("/ask")
def ask_question(
    query: str = Query(
        ...,
        min_length=1,
    ),
    top_k: int = Query(
        3,
        ge=1,
        le=10,
    ),
    current_user=Depends(get_current_user),
):
    query = query.strip()

    if not query:
        raise HTTPException(
            status_code=400,
            detail="Query cannot be empty",
        )

    user_id = str(current_user.id)

    try:
        result = answer_question(
            query=query,
            user_id=user_id,
            top_k=top_k,
        )

        return {
            "query": query,
            "answer": result["answer"],
            "sources": result["sources"],
        }

    except Exception as error:
        print(
            "Question answering error: "
            f"{type(error).__name__}: {error}"
        )

        raise HTTPException(
            status_code=500,
            detail="Failed to generate answer",
        )