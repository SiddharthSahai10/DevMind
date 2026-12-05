from typing import TypedDict


class DevMindState(TypedDict):
    session_id: str
    raw_error: str
    error_type: str
    library: str
    plan: str
    memory_findings: list
    research_findings: str
    fix_code: str
    guardrail_violations: list
    approved: bool
    execution_result: dict
    fix_verified: bool
    final_answer: str
