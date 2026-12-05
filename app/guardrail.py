import ast

FORBIDDEN_MODULES = {"subprocess", "socket", "requests", "urllib", "http", "httpx", "ctypes", "multiprocessing",
                     "importlib", "shutil", "pty"}
FORBIDDEN_CALLS = {"eval", "exec", "compile", "__import__", "globals", "breakpoint"}
# no benign meaning on any object, so matched by bare name
FORBIDDEN_ATTRS = {"system", "popen", "write_text", "write_bytes", "__subclasses__", "__globals__", "__builtins__",
                   "__code__", "create_subprocess_exec", "create_subprocess_shell", "open_connection", "start_server"}
# dangerous only on the os module (os.remove deletes files, list.remove does not); prefixes cover execv, spawnl, killpg...
OS_MODULES = {"os", "posix", "nt"}
OS_PREFIXES = ("remove", "unlink", "rmdir", "kill", "fork", "exec", "spawn")


def _dangerous(module: str, name: str) -> bool:
    return name in FORBIDDEN_ATTRS or (module in OS_MODULES and (name == "*" or name.startswith(OS_PREFIXES)))


def check_code(code: str) -> list[str]:
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return [f"unparseable code: {e.msg}"]
    aliases = {a.asname or a.name.split(".")[0]: a.name.split(".")[0]
               for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    violations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            violations += [f"import {a.name}" for a in node.names if a.name.split(".")[0] in FORBIDDEN_MODULES]
        elif isinstance(node, ast.ImportFrom):
            module = (node.module or "").split(".")[0]
            if module in FORBIDDEN_MODULES:
                violations.append(f"from {node.module} import ...")
            violations += [f"from {node.module} import {a.name}" for a in node.names if _dangerous(module, a.name)]
        elif isinstance(node, ast.Name) and node.id in FORBIDDEN_CALLS:
            violations.append(f"use of {node.id}")
        elif isinstance(node, ast.Attribute):
            owner = aliases.get(node.value.id, node.value.id) if isinstance(node.value, ast.Name) else ""
            if _dangerous(owner, node.attr):
                violations.append(f"attribute {owner}.{node.attr}" if owner else f"attribute .{node.attr}")
        elif isinstance(node, ast.Call) and getattr(node.func, "id", "") == "open" and (len(node.args) > 1 or node.keywords):
            violations.append("open() with a mode (possible file write)")
    return violations
