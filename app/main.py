import sys
import uuid
from dotenv import load_dotenv
load_dotenv()

from langgraph.types import Command
from app.graph import devmind_graph


def ask_approval(request: dict) -> str:
    print(f"\n[approval] guardrail blocked the fix: {request['violations']}\n----- code -----\n{request['code']}\n----------------")
    return input("Run it in the sandbox anyway? (approve/reject) > ").strip().lower()


if __name__ == "__main__":
    if len(sys.argv) > 1:  # resume a paused session from its checkpoint, e.g. after closing the terminal
        session_id = sys.argv[1]
        config = {"configurable": {"thread_id": session_id}}
        interrupts = devmind_graph.get_state(config).interrupts
        if not interrupts:
            sys.exit(f"[resume] {session_id} is not paused waiting for approval -- nothing to resume.")
        result = devmind_graph.invoke(Command(resume=ask_approval(interrupts[0].value)), config)
    else:
        # chained tracebacks contain single blank lines, so only two in a row (or EOF when piped) ends the paste
        print("Paste your error/traceback, then press Enter on two empty lines:")
        lines = []
        while lines[-2:] != ["", ""]:
            try:
                lines.append(input())
            except EOFError:
                break
        error = "\n".join(lines).strip()
        session_id = f"session-{uuid.uuid4().hex[:8]}"
        config = {"configurable": {"thread_id": session_id}}
        print(f"[session] {session_id}")
        result = devmind_graph.invoke({"session_id": session_id, "raw_error": error}, config=config)

    while "__interrupt__" in result:
        result = devmind_graph.invoke(Command(resume=ask_approval(result["__interrupt__"][0].value)), config)

    print(f"\n--- Diagnosis [{session_id}] ---")
    print(f"Type: {result['error_type']} ({result['library']})")
    print(f"Plan: {result['plan']}")
    print(f"Memory recalls: {len(result.get('memory_findings', []))}")
    print(f"Fix verified in sandbox: {result.get('fix_verified', False)}")
    print(f"\n{result['final_answer']}")
