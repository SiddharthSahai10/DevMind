import os
import time

from mcp_servers.sandbox_server import run_python


def test_passing_code_exits_zero():
    r = run_python("assert 1 + 1 == 2\nprint('ok')")
    assert r["exit_code"] == 0 and r["stdout"].strip() == "ok"


def test_failing_assert_is_not_success():
    assert run_python("assert 1 == 2")["exit_code"] != 0


def test_infinite_loop_is_killed_by_timeout():
    start = time.time()
    r = run_python("while True: pass", timeout=2)
    assert r["timed_out"] and time.time() - start < 5


def test_secrets_are_not_visible_to_sandboxed_code():
    os.environ["GOOGLE_API_KEY"] = os.environ.get("GOOGLE_API_KEY", "dummy")
    assert run_python("import os\nassert 'GOOGLE_API_KEY' not in os.environ")["exit_code"] == 0
