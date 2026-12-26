import json
import logging
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import delete, exists, select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import llm, rag
from app.auth import User, current_user
from app.config import settings
from app.database import SessionLocal, get_db
from app.models import Conversation, Document, Message, Usage, now

router = APIRouter(prefix="/api", tags=["questions"])
log = logging.getLogger("intellidocs")


class Ask(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    conversation_id: int | None = None
    document_ids: list[int] = Field(default=[], max_length=50)


def _own(db: Session, user: User, conversation_id: int) -> Conversation:
    conversation = db.scalar(
        select(Conversation).where(Conversation.id == conversation_id, Conversation.user_id == user.id)
    )
    if not conversation:
        raise HTTPException(404, "That chat no longer exists.")
    return conversation


def _count_question(db: Session, user: User) -> None:
    """Add one to today's count, refusing in the same step once the limit is reached."""
    limit = settings.guest_max_questions_per_day if user.guest else settings.max_questions_per_day
    today = datetime.now(timezone.utc).date().isoformat()
    try:
        db.add(Usage(user_id=user.id, day=today, questions=0))
        db.commit()
    except IntegrityError:
        db.rollback()  # today's row is already there
    added = db.execute(
        update(Usage).where(Usage.user_id == user.id, Usage.day == today, Usage.questions < limit)
        .values(questions=Usage.questions + 1)
    )
    db.commit()
    if added.rowcount == 0:
        raise HTTPException(429, f"You've asked {limit} questions today, which is the daily limit. Try again tomorrow.")


def _event(kind: str, data) -> str:
    return f"event: {kind}\ndata: {json.dumps(data)}\n\n"


@router.post("/ask")
def ask(body: Ask, user: User = Depends(current_user), db: Session = Depends(get_db)):
    question = body.question.replace("\x00", "").strip()
    if not question:
        raise HTTPException(422, "Type a question first.")
    history: list[tuple[str, str]] = []
    if body.conversation_id:
        _own(db, user, body.conversation_id)
        recent = db.scalars(
            select(Message).where(Message.conversation_id == body.conversation_id).order_by(Message.id.desc()).limit(3)
        ).all()
        history = [(m.question, m.answer) for m in reversed(recent)]
    if not db.scalar(select(exists().where(Document.user_id == user.id, Document.status == "ready"))):
        raise HTTPException(409, "Add a document first, and wait until it's ready.")
    _count_question(db, user)
    db.close()  # don't hold a connection while the answer is being written

    def reply():
        answer, sources = "", []
        try:
            passages = rag.find_passages(user.id, question, history[-1][0] if history else None, body.document_ids)
            if passages:
                yield _event("passages", rag.cited_sources("".join(f"[{p['number']}]" for p in passages), passages))
                for text in llm.stream_answer(rag.build_messages(question, passages, history)):
                    answer += text
                    yield _event("text", text)
                sources = rag.cited_sources(answer, passages)
            if not answer.strip():
                answer = rag.NOT_FOUND
                yield _event("text", answer)
            yield _event("done", _save(user, body.conversation_id, question, answer.strip(), sources))
        except llm.AnswerUnavailable as error:
            yield _event("error", str(error))
        except Exception:
            log.exception("Could not answer a question")
            yield _event("error", "Something went wrong while answering. Try again.")

    return StreamingResponse(
        reply(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"}
    )


def _save(user: User, conversation_id: int | None, question: str, answer: str, sources: list[dict]) -> dict:
    with SessionLocal() as db:
        conversation = db.get(Conversation, conversation_id) if conversation_id else None
        if not conversation:
            title = question if len(question) <= 60 else question[:57].rstrip() + "..."
            conversation = Conversation(user_id=user.id, title=title)
            db.add(conversation)
            db.flush()
        conversation.updated_at = now()
        message = Message(conversation_id=conversation.id, question=question, answer=answer, sources=sources)
        db.add(message)
        db.commit()
        return {"conversation_id": conversation.id, "title": conversation.title, "message_id": message.id,
                "answer": answer, "sources": sources}


@router.get("/conversations")
def list_conversations(user: User = Depends(current_user), db: Session = Depends(get_db)):
    rows = db.scalars(
        select(Conversation).where(Conversation.user_id == user.id).order_by(Conversation.updated_at.desc()).limit(100)
    )
    return [{"id": c.id, "title": c.title, "updated_at": c.updated_at} for c in rows]


@router.get("/conversations/{conversation_id}")
def read_conversation(conversation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    conversation = _own(db, user, conversation_id)
    rows = db.scalars(select(Message).where(Message.conversation_id == conversation_id).order_by(Message.id))
    return {"id": conversation.id, "title": conversation.title,
            "messages": [{"id": m.id, "question": m.question, "answer": m.answer, "sources": m.sources} for m in rows]}


@router.delete("/conversations/{conversation_id}", status_code=204)
def delete_conversation(conversation_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    _own(db, user, conversation_id)
    db.execute(delete(Message).where(Message.conversation_id == conversation_id))
    db.execute(delete(Conversation).where(Conversation.id == conversation_id))
    db.commit()
