import socket
import subprocess
import sys
import time

import pytest

from app.mcp_client import call_tool
from mcp_servers.search_server import search_stackoverflow, check_package_version


def test_search_returns_real_dated_results():
    posts = search_stackoverflow(query="TimeoutError", tag="sqlalchemy")
    assert posts and {"title", "score", "link", "created"} <= posts[0].keys()


def test_search_nonsense_returns_empty():
    assert search_stackoverflow(query="asdkjfhaslkdjfhlaskjdfh_nonsense_query_12345") == []


def test_pypi_real_package_and_missing_package():
    assert check_package_version("requests")["found"] is True
    assert check_package_version("zz-definitely-not-a-package-9876")["found"] is False


def test_search_server_over_mcp_then_killed_degrades():
    if socket.socket().connect_ex(("127.0.0.1", 8001)) == 0:
        pytest.skip("a search server is already running on 8001; stop it to run this test")
    server = subprocess.Popen([sys.executable, "-m", "mcp_servers.search_server"],
                              stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    for _ in range(40):
        try:
            socket.create_connection(("127.0.0.1", 8001), 1).close()
            break
        except OSError:
            time.sleep(0.25)

    assert call_tool("search", "check_package_version", {"package": "requests"})["found"] is True

    server.kill()
    server.wait()
    assert call_tool("search", "check_package_version", {"package": "requests"}, fallback="down") == "down"
