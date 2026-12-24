"""Common rules on threads: the tag in the file name must match the code. Also gives the thread status of each file."""
from machine.job import Finding, ThreadStatus, Unit
from shared.nodes.check_connections import arrows


def reasons(units: tuple[Unit, ...], one_at_a_time: dict[str, str]) -> dict[str, tuple[str, int]]:
    """Why a file may not run in many threads at once: its own code first, then the project files it calls."""
    own = {}
    for unit in units:
        if unit.error:
            own[unit.path] = ("the file could not be read", 1)
        elif unit.unsafe and not unit.has_lock:
            own[unit.path] = unit.unsafe[0]
        elif outside := next(((what, line) for kind, what, line in unit.effects if kind != "log"), None):
            own[unit.path] = (f"acts on the outside: {outside[0]}", outside[1])
        elif unit.path in one_at_a_time:
            own[unit.path] = (one_at_a_time[unit.path], 1)
    graph, spreading = arrows(units), True
    while spreading:
        spreading = False
        for path, targets in graph.items():
            blocked = next((t for t in targets if t in own), None) if path not in own else None
            if blocked:
                own[path] = (f"calls {blocked}, which {own[blocked][0]}" if not own[blocked][0].startswith("calls ")
                             else f"calls {blocked}", targets[blocked])
                spreading = True
    return own


def check_threads(units: tuple[Unit, ...], one_at_a_time: dict[str, str]) -> tuple[list[Finding], tuple[ThreadStatus, ...]]:
    """one_at_a_time: files the pattern itself keeps single, with the reason (post, main, a gateway)."""
    found, table, why = [], [], reasons(units, one_at_a_time)
    for unit in units:
        if unit.stem in ("__init__", "index") or (unit.stem == "mod" and not unit.functions):
            continue
        if unit.threads:
            what, line = unit.threads[0]
            table.append(ThreadStatus(unit.path, "threaded", f"starts threads: {what}", line))
            if unit.tag != "threaded":
                found.append(Finding("common/thread-untagged", unit.path, line, f"uses {what}, so tag it threaded"))
            if unit.unsafe and not unit.has_lock:
                found.append(Finding("common/shared-write", unit.path, unit.unsafe[0][1], f"{unit.unsafe[0][0]} and has no lock"))
            continue
        if unit.tag == "threaded":
            found.append(Finding("common/thread-tag-wrong", unit.path, 1, "no thread is started here"))
        blocked = why.get(unit.path)
        if blocked:
            if unit.tag == "threadsafe":
                found.append(Finding("common/threadsafe-wrong", unit.path, blocked[1], blocked[0]))
            status, reason = ("async", "waits on many things at once, in one thread") if unit.asyncs else ("one-at-a-time", blocked[0])
            table.append(ThreadStatus(unit.path, status, reason, blocked[1]))
        else:
            reason = "nothing shared is changed" if not unit.has_lock else "shared data is behind a lock, check the lock by hand"
            table.append(ThreadStatus(unit.path, "async" if unit.asyncs else "can-thread", reason))
            if not unit.tag and unit.functions and not unit.asyncs:
                found.append(Finding("common/threadable", unit.path, 1, reason))
    return found, tuple(table)
