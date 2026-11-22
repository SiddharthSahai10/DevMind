import os
from typing import Literal
from langchain_google_genai import ChatGoogleGenerativeAI

from .schemas import PerceptionSchema, SupervisorSchema
from .state import DevMindState
from .mcp_client import call_tool

model = ChatGoogleGenerativeAI(model=os.getenv("DEVMIND_MODEL", "gemini-3.1-flash-lite"), temperature=0)
perception_model = model.with_structured_output(PerceptionSchema)
supervisor_model = model.with_structured_output(SupervisorSchema)


def as_text(content) -> str:
    if isinstance(content, list):
        return "".join(b["text"] if isinstance(b, dict) else str(b) for b in content)
    return str(content)


def perception_node(state: DevMindState):
    result = perception_model.invoke(f"Classify this error. Do not suggest fixes.\n\n{state['raw_error']}")
    return {"error_type": result.error_type, "library": result.library}


def memory_node(state: DevMindState):
    args = {"raw_error": state["raw_error"], "error_type": state["error_type"], "library": state["library"]}
    findings = call_tool("memory", "recall", args, fallback=[])
    print(f"[memory] recalled {len(findings)} past episode(s)")
    return {"memory_findings": findings}


def supervisor_node(state: DevMindState):
    recalls = "\n".join(f"- (similarity {r['similarity']}) fix: {r['solution'][:300]}" for r in state["memory_findings"])
    prompt = f"""You plan how to debug an error. You do not fix it.

Error: {state['raw_error']}
Type: {state['error_type']}   Library: {state['library']}
Past episodes from memory:
{recalls or "none"}

Choose: research (version-specific/library behaviour worth checking online), execution (a fix should be
run to prove it works), both, or neither (memory already solves it, or it is trivial)."""
    result = supervisor_model.invoke(prompt)
    print(f"[supervisor] plan={result.plan} -- {result.reason}")
    return {"plan": result.plan}


def route_after_supervisor(state: DevMindState) -> Literal["research_node", "synthesizer_node"]:
    # execution_node arrives in Phase 4; until then "execution" is recorded in state but not run.
    if state["plan"] in ("research", "both"):
        return "research_node"
    return "synthesizer_node"


def research_node(state: DevMindState):
    lib = state["library"].lower()
    posts = call_tool("search", "search_stackoverflow", {"query": state["error_type"], "tag": lib})
    if posts is None:
        return {"research_findings": "Research unavailable: the search server could not be reached."}
    pkg = call_tool("search", "check_package_version", {"package": lib}, fallback={"found": False})

    since = pkg["series_since"] if pkg["found"] else ""
    lines = [f"PyPI: {lib} latest {pkg['latest']}, {pkg['series']}.x series since {since}" if since
             else f"PyPI: no version info for '{lib}'"]
    for p in posts:
        stale = " [PREDATES CURRENT SERIES - may be outdated]" if p["created"] < since else ""
        lines.append(f"- {p['title']} (score {p['score']}, {p['created']}){stale} {p['link']}")
    if not posts:
        lines.append("No relevant Stack Overflow results.")
    print(f"[research] {len(posts)} post(s), {sum('PREDATES' in l for l in lines)} flagged as predating {since or 'n/a'}")
    return {"research_findings": "\n".join(lines)}


def synthesizer_node(state: DevMindState):
    research = state.get("research_findings", "No external research was done for this one.")
    past = "\n".join(f"- (similarity {r['similarity']}) {r['problem']}\n  Previous fix: {r['solution']}"
                     for r in state["memory_findings"]) or "No similar past episodes."

    prompt = f"""You are a developer assistant diagnosing an error.

Error: {state['raw_error']}
Classified type: {state['error_type']}
Library: {state['library']}

Similar problems this developer hit before:
{past}

Relevant research (posts marked PREDATES may describe an API that has since changed):
{research}

Write a concise, actionable diagnosis and fix suggestion. If a past episode is relevant, say so explicitly.
Only cite links that appear in the research above. The fix has NOT been executed, so never call it verified."""
    answer = as_text(model.invoke(prompt).content)

    args = {"session_id": state["session_id"], "raw_error": state["raw_error"], "error_type": state["error_type"],
            "library": state["library"], "solution": answer}
    call_tool("memory", "store_episode", args)
    return {"final_answer": answer}
