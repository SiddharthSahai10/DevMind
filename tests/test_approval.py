import uuid
from app.graph import devmind_graph


def test_blocked_fix_pauses_graph_before_execution():
    config = {"configurable": {"thread_id": f"test-{uuid.uuid4().hex[:8]}"}}
    devmind_graph.update_state(config, {"fix_code": "import subprocess"}, as_node="fix_node")
    result = devmind_graph.invoke(None, config)

    assert result["__interrupt__"][0].value["violations"] == ["import subprocess"]
    state = devmind_graph.get_state(config)
    assert state.next == ("approval_node",)
    assert "execution_result" not in state.values
