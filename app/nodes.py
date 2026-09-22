from typing import Literal
from langchain_google_genai import ChatGoogleGenerativeAI

from .schemas import PerceptionSchema
from .tools import search_stackoverflow
from .state import DevMindState
from . import memory

model = ChatGoogleGenerativeAI(model="gemini-3.1-flash-lite", temperature=0)
structured_perception_model = model.with_structured_output(PerceptionSchema)


def perception_node(state: DevMindState):
    prompt = f"Analyze this error and classify it:\n\n{state['raw_error']}"
    result = structured_perception_model.invoke(prompt)

    return {
        "error_type": result.error_type,
        "library": result.library,
        "needs_research": result.needs_research,
    }


def memory_node(state: DevMindState):
    findings = memory.recall(state["raw_error"], state["error_type"], state["library"])
    print(f"[memory] recalled {len(findings)} past episode(s)")
    for f in findings:
        print(f"  - similarity {f['similarity']}: {f['problem'][:70]}")

    return {"memory_findings": findings}


def route_after_memory(state: DevMindState) -> Literal["research_node", "synthesizer_node"]:
    if state["needs_research"]:
        print("[routing] needs_research=True -> going to research_node")
        return "research_node"
    else:
        print("[routing] needs_research=False -> skipping research, going straight to synthesizer_node")
        return "synthesizer_node"


def research_node(state: DevMindState):
    query = f"{state['error_type']} {state['library']}"
    findings = search_stackoverflow(query=query, tag=state["library"].lower())

    return {"research_findings": findings}


def synthesizer_node(state: DevMindState):
    research = state.get("research_findings", "No external research was needed for this one.")

    recalls = state.get("memory_findings", [])
    if recalls:
        past = "\n".join(f"- (similarity {r['similarity']}) {r['problem']}\n  Previous fix: {r['solution']}" for r in recalls)
    else:
        past = "No similar past episodes."

    prompt = f"""You are a developer assistant diagnosing an error.

Error: {state['raw_error']}
Classified type: {state['error_type']}
Library: {state['library']}

Similar problems this developer hit before:
{past}

Relevant research:
{research}

Write a concise, actionable diagnosis and fix suggestion. If a past episode is relevant, say so explicitly. Cite research links if you used them."""

    answer_obj = model.invoke(prompt).content
    answer = answer_obj[0]['text'] if isinstance(answer_obj, list) and isinstance(answer_obj[0], dict) and 'text' in answer_obj[0] else str(answer_obj)

    memory.store_episode(
        session_id=state["session_id"],
        raw_error=state["raw_error"],
        error_type=state["error_type"],
        library=state["library"],
        solution=answer,
    )

    return {"final_answer": answer}
