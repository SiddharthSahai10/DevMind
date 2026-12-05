import pytest
from app.nodes import route_after_supervisor, route_after_research, route_after_guardrail, route_after_approval


@pytest.mark.parametrize("plan,expected", [
    ("research", "research_node"), ("both", "research_node"),
    ("execution", "fix_node"), ("neither", "synthesizer_node"),
])
def test_route_after_supervisor(plan, expected):
    assert route_after_supervisor({"plan": plan}) == expected


def test_route_after_research():
    assert route_after_research({"plan": "both"}) == "fix_node"
    assert route_after_research({"plan": "research"}) == "synthesizer_node"


def test_guardrail_routes_blocked_code_to_human():
    assert route_after_guardrail({"guardrail_violations": ["import socket"]}) == "approval_node"
    assert route_after_guardrail({"guardrail_violations": []}) == "execution_node"


def test_approval_decides_execution():
    assert route_after_approval({"approved": True}) == "execution_node"
    assert route_after_approval({"approved": False}) == "synthesizer_node"
