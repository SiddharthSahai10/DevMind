import pytest
from app.nodes import route_after_supervisor


@pytest.mark.parametrize("plan,expected", [
    ("research", "research_node"), ("both", "research_node"),
    ("execution", "synthesizer_node"), ("neither", "synthesizer_node"),
])
def test_route_after_supervisor(plan, expected):
    assert route_after_supervisor({"plan": plan}) == expected
