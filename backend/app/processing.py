"""Reads and indexes an uploaded file in the background."""
import logging
import threading

from sqlalchemy import select, update

from app import vector_store
from app.chunk import create_chunks
from app.config import UPLOAD_DIR
from app.database import SessionLocal
from app.embeddings import embed
from app.extract import UnreadableFile, extract_text
from app.models import Document

log = logging.getLogger("intellidocs")
_one_at_a_time = threading.Lock()  # keeps memory use steady on a small server


def process_document(document_id: int) -> None:
    with _one_at_a_time:
        with SessionLocal() as db:
            document = db.get(Document, document_id)
        if not document:
            return
        try:
            pages = extract_text(UPLOAD_DIR / document.stored_filename)
            chunks = create_chunks(pages)
            vector_store.remove(document_id)
            vectors = embed([c["text"] for c in chunks])
            vector_store.add(document.user_id, document_id, document.original_filename, chunks, vectors)
            result = {"status": "ready", "error": None, "chunk_count": len(chunks),
                      "page_count": max((p["page"] or 0) for p in pages)}
        except UnreadableFile as error:
            result = {"status": "failed", "error": str(error)}
        except FileNotFoundError:
            result = {"status": "failed", "error": "The file is no longer on the server. Upload it again."}
        except Exception:
            log.exception("Could not process document %s", document_id)
            result = {"status": "failed", "error": "Something went wrong while reading this file. Try again."}
        with SessionLocal() as db:
            changed = db.execute(update(Document).where(Document.id == document_id).values(**result))
            db.commit()
        if changed.rowcount == 0:  # deleted while it was being read
            vector_store.remove(document_id)


def resume_unfinished() -> None:
    """Finish files that were being read when the server last stopped, or that came from version 1."""
    with SessionLocal() as db:
        db.execute(update(Document).where(Document.status == "ready", Document.chunk_count == 0).values(status="processing"))
        db.commit()
        waiting = db.scalars(select(Document.id).where(Document.status == "processing")).all()
    for document_id in waiting:
        process_document(document_id)
