from app.chunk import create_text_chunks
from app.database import SessionLocal
from app.embeddings import generate_embeddings
from app.extract import extract_text
from app.models import Document
from app.paths import UPLOAD_DIR
from app.vector_store import (
    add_document_chunks,
    reset_collection,
)


def reindex_all_documents():

    print("Starting ChromaDB rebuild...")

    reset_collection()

    db = SessionLocal()

    try:

        documents = (
            db.query(Document)
            .order_by(Document.id)
            .all()
        )

        print(
            f"Found {len(documents)} documents in PostgreSQL."
        )

        total_chunks = 0
        indexed_documents = 0
        skipped_documents = 0

        for document in documents:

            # --------------------------------------------------
            # Validate user
            # --------------------------------------------------

            if not document.user_id:

                print(
                    f"Skipping document {document.id}: "
                    "user_id is missing."
                )

                skipped_documents += 1
                continue

            # --------------------------------------------------
            # Build file path
            # --------------------------------------------------

            file_path = (
                UPLOAD_DIR /
                document.stored_filename
            )

            # --------------------------------------------------
            # Verify physical file exists
            # --------------------------------------------------

            if not file_path.exists():

                print(
                    f"Skipping document {document.id}: "
                    f"file not found - {file_path}"
                )

                skipped_documents += 1
                continue

            print(
                f"\nIndexing: "
                f"{document.original_filename}"
            )

            try:

                # --------------------------------------------------
                # 1. Extract text
                # --------------------------------------------------

                pages = extract_text(file_path)

                # --------------------------------------------------
                # 2. Create chunks
                # --------------------------------------------------

                chunks = create_text_chunks(
                    pages=pages,
                    filename=document.original_filename,
                )

                if not chunks:

                    print(
                        "  No text chunks found. Skipping."
                    )

                    skipped_documents += 1
                    continue

                # --------------------------------------------------
                # 3. Generate embeddings
                # --------------------------------------------------

                texts = [
                    chunk["text"]
                    for chunk in chunks
                ]

                embeddings = generate_embeddings(
                    texts
                )

                if not embeddings:

                    print(
                        "  Embedding generation failed. Skipping."
                    )

                    skipped_documents += 1
                    continue

                # --------------------------------------------------
                # 4. Add to ChromaDB
                # --------------------------------------------------

                chunks_added = add_document_chunks(
                    chunks=chunks,
                    embeddings=embeddings,
                    user_id=str(document.user_id),
                    document_id=document.id,
                    original_filename=document.original_filename,
                    stored_filename=document.stored_filename,
                )

                print(
                    f"  Pages: {len(pages)}"
                )

                print(
                    f"  Chunks: {len(chunks)}"
                )

                print(
                    f"  Added: {chunks_added}"
                )

                indexed_documents += 1
                total_chunks += chunks_added

            except Exception as error:

                print(
                    f"  Failed to index document: "
                    f"{type(error).__name__}: {error}"
                )

                skipped_documents += 1

        print("\n--------------------------------")
        print("ChromaDB rebuild completed.")
        print(
            f"Indexed documents: {indexed_documents}"
        )
        print(
            f"Total chunks: {total_chunks}"
        )
        print(
            f"Skipped documents: {skipped_documents}"
        )
        print("--------------------------------")

    finally:

        db.close()


if __name__ == "__main__":
    reindex_all_documents()