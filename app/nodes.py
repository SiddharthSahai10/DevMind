import os
from typing import Literal
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.types import interrupt

from .schemas import PerceptionSchema, SupervisorSchema, FixSchema
from .guardrail import check_code
from .state import DevMindState
from .mcp_client import call_tool

model = ChatGoogleGenerativeAI(model=os.getenv("DEVMIND_MODEL", "gemini-3.1-flash-lite"), temperature=0)
perception_model = model.with_structured_output(PerceptionSchema)
supervisor_model = model.with_structured_output(SupervisorSchema)
fix_model = model.with_structured_output(FixSchema)


def as_text(content) -> str:
    if isinstance(content, list):
        return "".join(b.get("text", "") if isinstance(b, dict) else str(b) for b in content)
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

Choose: research (version-specific/library behaviour worth checking online), execution (the fix is a code
change that a small self-contained script can demonstrate; prefer this whenever possible, because only an
executed fix can be called verified; being obvious is NOT a reason to skip it), both, or neither (ONLY when
memory already holds the fix, or the fix is not a code change, e.g. installing a package or editing config)."""
    result = supervisor_model.invoke(prompt)
    print(f"[supervisor] plan={result.plan} -- {result.reason}")
    return {"plan": result.plan}


def route_after_supervisor(state: DevMindState) -> Literal["research_node", "fix_node", "synthesizer_node"]:
    if state["plan"] in ("research", "both"):
        return "research_node"
    if state["plan"] == "execution":
        return "fix_node"
    return "synthesizer_node"


def route_after_research(state: DevMindState) -> Literal["fix_node", "synthesizer_node"]:
    return "fix_node" if state["plan"] == "both" else "synthesizer_node"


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


def fix_node(state: DevMindState):
    prompt = f"""Write a minimal Python script that reproduces this error's situation with the fix applied and
proves the fix works with assert statements. Standard library plus '{state['library']}' only.

Error: {state['raw_error']}
Research:
{state.get('research_findings', 'none')}"""
    return {"fix_code": fix_model.invoke(prompt).fix_code}


def guardrail_node(state: DevMindState):
    violations = check_code(state["fix_code"])
    print(f"[guardrail] {'BLOCKED: ' + ', '.join(violations) if violations else 'passed'}")
    return {"guardrail_violations": violations}


def route_after_guardrail(state: DevMindState) -> Literal["approval_node", "execution_node"]:
    return "approval_node" if state["guardrail_violations"] else "execution_node"


def approval_node(state: DevMindState):
    decision = interrupt({"violations": state["guardrail_violations"], "code": state["fix_code"]})
    return {"approved": decision == "approve"}


def route_after_approval(state: DevMindState) -> Literal["execution_node", "synthesizer_node"]:
    return "execution_node" if state["approved"] else "synthesizer_node"


def execution_node(state: DevMindState):
    result = call_tool("sandbox", "run_python", {"code": state["fix_code"]}, fallback={"error": "sandbox unreachable"})
    verified = result.get("exit_code") == 0 and not result.get("timed_out")
    print(f"[execution] verified={verified} {result}")
    return {"execution_result": result, "fix_verified": verified}


def synthesizer_node(state: DevMindState):
    research = state.get("research_findings", "No external research was done for this one.")
    past = "\n".join(f"- (similarity {r['similarity']}) {r['problem']}\n  Previous fix: {r['solution']}"
                     for r in state["memory_findings"]) or "No similar past episodes."

    if state.get("fix_verified"):
        status = "VERIFIED: the fix script below ran in the sandbox and all its asserts passed."
    elif "execution_result" in state:
        status = f"NOT VERIFIED: the fix script ran and failed: {state['execution_result']}"
    else:
        status = "NOT VERIFIED: the fix was not executed."
    code = state.get("fix_code", "")

    prompt = f"""You are a developer assistant diagnosing an error.

Error: {state['raw_error']}
Classified type: {state['error_type']}
Library: {state['library']}

Similar problems this developer hit before:
{past}

Relevant research (posts marked PREDATES may describe an API that has since changed):
{research}

Fix script:
{code or "none"}
Execution status (set by code, not by you): {status}

Write a concise, actionable diagnosis and fix suggestion. If a past episode is relevant, say so explicitly.
Only cite links that appear in the research above. Only call the fix verified if the status says VERIFIED."""
    answer = as_text(model.invoke(prompt).content)

    args = {"session_id": state["session_id"], "raw_error": state["raw_error"], "error_type": state["error_type"],
            "library": state["library"], "solution": answer}
    call_tool("memory", "store_episode", args)
    return {"final_answer": answer}
