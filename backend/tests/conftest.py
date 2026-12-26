"""Runs on a temporary SQLite file, or on PostgreSQL when TEST_DATABASE_URL is set."""
import os
import tempfile

_folder = tempfile.mkdtemp()
os.environ |= {
    "DATABASE_URL": os.environ.get("TEST_DATABASE_URL") or f"sqlite:///{_folder}/test.db",
    "DATA_DIR": f"{_folder}/data", "SUPABASE_URL": "https://example.supabase.co",
    "SUPABASE_PUBLISHABLE_KEY": "test-key", "LLM_API_KEY": "", "GUEST_LOGIN": "false",
}

import math
import re
import zlib

import pytest
from fastapi.testclient import TestClient

from app import llm, processing, rag, vector_store
from app.auth import User, current_user
from app.database import Base, engine, prepare_database
from app.main import app

if "_test" not in str(engine.url.database) and not str(engine.url).startswith("sqlite"):
    raise SystemExit("TEST_DATABASE_URL must name a database containing _test, because its tables are dropped.")


def word_vectors(texts):
    """A tiny stand-in for the real model: texts that share words get similar vectors."""
    vectors = []
    for text in texts:
        v = [0.0] * 384
        for word in re.findall(r"[a-z0-9]{3,}", text.lower()):
            v[zlib.crc32(word.encode()) % 384] += 1
        size = math.sqrt(sum(x * x for x in v)) or 1
        vectors.append([x / size for x in v])
    return vectors


class Person:
    """A signed-in browser."""

    def __init__(self, user: User):
        self.user, self.http = user, TestClient(app)

    def __getattr__(self, method):
        def call(*args, **kwargs):
            app.dependency_overrides[current_user] = lambda: self.user
            return getattr(self.http, method)(*args, **kwargs)
        return call

    def upload(self, name="policy.txt", content=b"Annual leave is 24 days each year."):
        return self.post("/api/documents", files={"file": (name, content)})

    def ask(self, question, **extra):
        response = self.post("/api/ask", json={"question": question, **extra})
        if response.status_code != 200:
            return response
        import json
        return [(kind, json.loads(data)) for kind, data in re.findall(r"event: (\w+)\ndata: (.*)\n\n", response.text)]


@pytest.fixture(autouse=True)
def fresh(monkeypatch):
    Base.metadata.drop_all(engine)
    prepare_database()
    if saved := vector_store._collection.get(include=[])["ids"]:
        vector_store._collection.delete(ids=saved)
    monkeypatch.setattr(rag, "embed", word_vectors)
    monkeypatch.setattr(processing, "embed", word_vectors)
    monkeypatch.setattr(rag, "MIN_SCORE", 0.15)
    prompts = []

    def answer(messages):
        prompts.append(messages)
        yield "It is 24 days "
        yield "[1]."

    monkeypatch.setattr(llm, "stream_answer", answer)
    yield prompts
    app.dependency_overrides.clear()


@pytest.fixture
def asha():
    return Person(User("11111111-1111-1111-1111-111111111111", "asha@example.com"))


@pytest.fixture
def ravi():
    return Person(User("22222222-2222-2222-2222-222222222222", "ravi@example.com"))
