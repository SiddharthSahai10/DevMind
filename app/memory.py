import sqlite3
from datetime import datetime, timezone

import chromadb
from chromadb.utils import embedding_functions

SIMILARITY_THRESHOLD = 0.85

_client = chromadb.PersistentClient(path="./memory_store")
_embedder = embedding_functions.GoogleGenaiEmbeddingFunction(api_key_env_var="GOOGLE_API_KEY")
_episodes = _client.get_or_create_collection(
    "episodes", 
    embedding_function=_embedder,
    metadata={"hnsw:space": "cosine"} # Use cosine distance instead of default l2
)

_conn = sqlite3.connect("devmind_memory.db", check_same_thread=False)
_conn.execute(
    "CREATE TABLE IF NOT EXISTS episodes ("
    "session_id TEXT PRIMARY KEY, error_type TEXT, library TEXT, solution TEXT, timestamp TEXT)"
)
_conn.commit()


def recall(raw_error: str, error_type: str, library: str, n: int = 3) -> list[dict]:
    if _episodes.count() == 0:
        return []

    res = _episodes.query(query_texts=[f"{error_type} {library} {raw_error}"], n_results=n)
    findings = []
    for doc, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
        # ChromaDB defaults to L2 squared distance.
        # For normalized Google embeddings, L2^2 = 2 - 2 * cosine_similarity.
        # Therefore, cosine_similarity = 1 - (dist / 2)
        similarity = round(1 - (dist / 2), 3)
        if similarity >= SIMILARITY_THRESHOLD:
            findings.append({"problem": doc, "solution": meta["solution"], "similarity": similarity})
    return findings


def store_episode(session_id: str, raw_error: str, error_type: str, library: str, solution: str):
    _episodes.upsert(
        ids=[session_id],
        documents=[f"{error_type} {library} {raw_error}"],
        metadatas=[{"solution": solution, "error_type": error_type, "library": library}],
    )
    _conn.execute(
        "INSERT OR REPLACE INTO episodes VALUES (?, ?, ?, ?, ?)",
        (session_id, error_type, library, solution, datetime.now(timezone.utc).isoformat()),
    )
    _conn.commit()
