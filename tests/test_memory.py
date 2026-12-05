import sqlite3
import uuid

import chromadb
import pytest

from app import memory


@pytest.fixture(autouse=True)
def temp_stores(monkeypatch):
    collection = chromadb.EphemeralClient().create_collection(
        f"test-{uuid.uuid4().hex}", embedding_function=memory._embedder, metadata={"hnsw:space": "cosine"})
    conn = sqlite3.connect(":memory:")
    conn.execute("CREATE TABLE episodes (session_id TEXT PRIMARY KEY, error_type TEXT, library TEXT, solution TEXT, timestamp TEXT)")
    monkeypatch.setattr(memory, "_episodes", collection)
    monkeypatch.setattr(memory, "_conn", conn)


def test_recall_returns_empty_when_store_is_empty():
    assert memory.recall("some error", "TypeError", "requests") == []


def test_store_then_recall_roundtrip():
    memory.store_episode(
        session_id="test-roundtrip",
        raw_error="ImportError: cannot import name 'RunnableSequence' from 'langchain'",
        error_type="ImportError",
        library="langchain",
        solution="Pin langchain-core to a compatible version",
    )

    found = memory.recall("langchain imports broke after upgrading", "ImportError", "langchain")
    assert any(f["solution"] == "Pin langchain-core to a compatible version" for f in found)
    assert memory._conn.execute("SELECT count(*) FROM episodes").fetchone()[0] == 1
