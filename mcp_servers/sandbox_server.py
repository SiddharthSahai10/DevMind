import os
import subprocess
import sys
import tempfile

from mcp.server.mcpserver import MCPServer

mcp = MCPServer("devmind-sandbox")
POSIX = os.name == "posix"


def _limit_resources():  # runs inside the child process just before the code starts (Linux/macOS only)
    import resource
    resource.setrlimit(resource.RLIMIT_CPU, (5, 5))
    resource.setrlimit(resource.RLIMIT_AS, (512 * 1024**2, 512 * 1024**2))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


@mcp.tool()
def run_python(code: str, timeout: int = 10) -> dict[str, str | int | bool]:
    """Run untrusted Python in a throwaway process: empty env (no secrets), temp cwd, hard timeout."""
    limits = "timeout+cpu+memory+no-core" if POSIX else "timeout only (setrlimit unavailable on Windows)"
    env = {"SYSTEMROOT": os.environ.get("SYSTEMROOT", "")} if not POSIX else {}
    with tempfile.TemporaryDirectory() as workdir:
        try:
            p = subprocess.run([sys.executable, "-I", "-c", code], cwd=workdir, env=env, capture_output=True,
                               text=True, timeout=timeout, preexec_fn=_limit_resources if POSIX else None)
        except subprocess.TimeoutExpired:
            return {"exit_code": -1, "timed_out": True, "stdout": "", "stderr": f"killed after {timeout}s", "limits": limits}
    return {"exit_code": p.returncode, "timed_out": False, "stdout": p.stdout[-2000:], "stderr": p.stderr[-2000:], "limits": limits}


if __name__ == "__main__":
    mcp.run(transport="streamable-http", port=8003)
