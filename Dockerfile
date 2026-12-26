# 1. Build the website
FROM node:22-alpine AS website
WORKDIR /web
COPY frontend/package*.json ./
RUN npm ci
COPY frontend ./
RUN npm run build

# 2. The server, which also serves the website
FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 DATA_DIR=/data
WORKDIR /srv
COPY backend/requirements.lock ./backend/
RUN pip install --no-cache-dir -r backend/requirements.lock
# Download the embedding model now, so the app starts quickly. Its checksum is verified.
RUN python -c "from chromadb.utils.embedding_functions import ONNXMiniLM_L6_V2 as M; M()(['ready'])"
COPY backend/app ./backend/app
COPY --from=website /web/dist ./frontend/dist
WORKDIR /srv/backend
EXPOSE 8000
# One worker: ChromaDB's files must be used by a single process.
CMD ["sh", "-c", "exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
