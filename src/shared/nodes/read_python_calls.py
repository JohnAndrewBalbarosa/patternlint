"""What the calls in a Python file do: write, log, open a connection, start threads or take a lock."""
import ast
import re

WRITE_METHODS = {"write_text", "write_bytes", "unlink", "mkdir", "rmdir", "touch", "symlink_to", "commit",
                 "executemany", "executescript"}
LOG_ROOTS = {"logging", "logger", "log", "_logger", "_log"}
LOG_METHODS = {"debug", "info", "warning", "error", "exception", "critical", "log"}
OS_WRITES = {"remove", "unlink", "rename", "replace", "makedirs", "mkdir", "rmdir", "system", "popen", "kill"}
NETWORK = {"requests", "httpx", "aiohttp", "smtplib", "urllib"}
THREADS = {"ThreadPoolExecutor", "ProcessPoolExecutor", "Thread", "Timer", "Process", "Pool", "to_thread", "run_in_executor", "ThreadPool"}
THREAD_LIBRARIES = {"threading", "concurrent", "multiprocessing", "asyncio"}
LOCKS = {"Lock", "RLock", "Semaphore", "BoundedSemaphore", "Condition"}
MODE = re.compile(r"[rbt]*[wax+][wabtrx+]*")


def dotted(node) -> str:
    if isinstance(node, ast.Name):
        return node.id
    if isinstance(node, ast.Attribute):
        return f"{dotted(node.value)}.{node.attr}"
    return ""


def import_names(every: list) -> dict[str, str]:
    """Name in this file -> full name: `import subprocess as sp` gives sp, `from os import remove` gives remove."""
    names = {}
    for node in every:
        if isinstance(node, ast.Import):
            names |= {a.asname or a.name.split(".")[0]: a.name if a.asname else a.name.split(".")[0] for a in node.names}
        elif isinstance(node, ast.ImportFrom):
            names |= {a.asname or a.name: f"{'.' * node.level}{node.module or ''}.{a.name}" for a in node.names}
    return names


def other_names(every: list) -> set[str]:
    """Names like `log` that this file sets to something that is no logger: log = [], log = math.log(x)."""
    kinds = {}
    for node in every:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id in LOG_ROOTS:
                    kinds.setdefault(target.id, []).append(bool(re.search(r"(?i)logger|logging|structlog", ast.unparse(node.value))))
    return {name for name, are_loggers in kinds.items() if not any(are_loggers)}


def is_log(call: ast.Call, name: str, others: set[str]) -> bool:
    *owners, last = name.split(".")
    from_factory = isinstance(call.func, ast.Attribute) and isinstance(call.func.value, ast.Call) \
        and dotted(call.func.value.func).endswith("getLogger")
    return last in LOG_METHODS and (from_factory or bool(owners) and owners[-1] in LOG_ROOTS - others)


def effect_of(call: ast.Call, names: dict[str, str], others: set[str]) -> tuple[str, str] | None:
    written = dotted(call.func)
    first, dot, rest = written.partition(".")
    name = names.get(first, first) + dot + rest
    root, last = name.partition(".")[0], name.rsplit(".", 1)[-1]
    is_method = isinstance(call.func, ast.Attribute)
    if name == "print" or name in ("sys.stdout.write", "sys.stderr.write") or is_log(call, written, others):
        return "log", written or f".{last}"
    if name == "open" or last == "open" and is_method:
        given = [*(call.args[1:2] if name == "open" else call.args[:2]), *(k.value for k in call.keywords if k.arg == "mode")]
        modes = [a.value for a in given if isinstance(a, ast.Constant) and isinstance(a.value, str) and MODE.fullmatch(a.value)]
        return ("write", f"open(..., {modes[0]!r})") if modes else None
    if last in WRITE_METHODS and is_method:
        return "write", f".{last}()"
    if root == "os" and last in OS_WRITES or root == "shutil" and last not in ("which", "disk_usage", "get_terminal_size"):
        return "write", written
    if root == "subprocess":
        return "process", written
    if root in NETWORK and not name.startswith(("urllib.parse.", "urllib.error.")):
        return "network", written
    return None


def starts_thread(name: str, names: dict[str, str]) -> bool:
    """Thread and Pool are also names of other things (a Discord Thread), so the library must be known for those."""
    first, dot, rest = name.partition(".")
    last = name.rsplit(".", 1)[-1]
    if names.get(first, first).split(".")[0] in THREAD_LIBRARIES:
        return names.get(first, "").rsplit(".", 1)[-1] in THREADS if not dot else last in THREADS
    return last in THREADS - {"Thread", "Pool", "Process", "Timer"} and first not in names or bool(dot) and first not in names and last == "Pool"


def read_python_calls(every: list) -> dict:
    """The effects, threads, asyncs and has_lock of a Unit."""
    names, others = import_names(every), other_names(every)
    calls = [n for n in every if isinstance(n, ast.Call)]
    name_of = lambda call: dotted(call.func) or getattr(call.func, "attr", "")
    bases = [(dotted(base), n.lineno) for n in every if isinstance(n, ast.ClassDef) for base in n.bases]
    last = lambda call: names.get(name_of(call), name_of(call)).rsplit(".", 1)[-1]
    return dict(
        effects=tuple((*effect, c.lineno) for c in calls if (effect := effect_of(c, names, others))),
        threads=tuple((name.rsplit(".", 1)[-1], line) for name, line in [*((name_of(c), c.lineno) for c in calls), *bases]
                      if starts_thread(name, names)),
        asyncs=tuple((last(c), c.lineno) for c in calls if last(c) in ("gather", "TaskGroup", "create_task")),
        has_lock=any(last(c) in LOCKS and names.get(name_of(c).split(".")[0], "").split(".")[0] != "asyncio" for c in calls),
    )
