# IntelliDocs

Ask questions about your PDF, Word and text files. Every answer links to the passage it came from.

## What it does

- Reads PDF (with page numbers), DOCX (tables included) and TXT files in the background
- Answers in your own words, streamed as it is written, with clickable sources
- Says so when the documents don't contain the answer
- Understands follow-up questions and can search all documents or only the ones you pick
- Keeps each person's documents and chats private to their account

## How it works

1. **Upload:** text is extracted, split into short overlapping passages, and turned into vectors with
   `all-MiniLM-L6-v2` (ONNX). ChromaDB stores them.
2. **Question:** the closest passages from that user's documents are found by meaning plus shared keywords.
   Weak matches are dropped, so unrelated questions never reach the AI.
3. **Answer:** a language model answers from those passages only and cites them. Only cited passages are shown.

| Part | Built with |
|---|---|
| Website | React, Tailwind CSS, Vite |
| Server | FastAPI, SQLAlchemy |
| Data | PostgreSQL (Supabase), ChromaDB |
| Sign-in | Supabase Auth |
| AI | Any OpenAI-compatible service: Groq, OpenAI or Ollama |

## Put it online

See [DEPLOY.md](DEPLOY.md). It runs as one Docker service.

## Run it on your computer

Copy `.env.example` to `.env`, fill it in, then:

```bash
docker compose up --build        # http://localhost:8000
```

Or without Docker (Python 3.12, Node 22):

```bash
cd frontend && npm install && npm run build && cd ../backend
python3.12 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000
```

While editing the website, also run `npm run dev` in `frontend` and open http://localhost:5173.

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest
```

They run on SQLite, or on PostgreSQL if `TEST_DATABASE_URL` names a database containing `_test`.

## Limits

- Scanned PDFs need to be converted to searchable text first
- The search model is trained mainly on English
- Run one copy of the server, because ChromaDB's files belong to a single process
