from typing import TypedDict


class DevMindState(TypedDict):
    session_id: str
    raw_error: str
    error_type: str
    library: str
    needs_research: bool
    memory_findings: list
    research_findings: str
    final_answer: str
