from app.nodes import route_after_memory


def test_routes_to_research_when_needed():
    assert route_after_memory({"needs_research": True}) == "research_node"


def test_routes_to_synthesizer_when_not_needed():
    assert route_after_memory({"needs_research": False}) == "synthesizer_node"
