from app import memory


def test_recall_returns_empty_when_store_is_empty():
    if memory._episodes.count() == 0:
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
