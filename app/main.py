import uuid
from dotenv import load_dotenv
load_dotenv()

from app.graph import devmind_graph

if __name__ == "__main__":
    error = input("Paste your error/traceback:\n> ")

    session_id = f"session-{uuid.uuid4().hex[:8]}"
    config = {"configurable": {"thread_id": session_id}}
    result = devmind_graph.invoke({"session_id": session_id, "raw_error": error}, config=config)

    print(f"\n--- Diagnosis [{session_id}] ---")
    print(f"Type: {result['error_type']} ({result['library']})")
    print(f"Research used: {'research_findings' in result}")
    print(f"Memory recalls: {len(result.get('memory_findings', []))}")
    print(f"\n{result['final_answer']}")
