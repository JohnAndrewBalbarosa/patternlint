"""The data passed from state to state. Data only, no logic."""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Import:
    module: str                 # as written in the code
    line: int
    target: str | None = None   # project file it points to, None when it is outside the project
    type_only: bool = False     # only used in annotations, so nothing is called through it
    used: bool = True           # False: imported, but the code never names it again
    name: str = ""              # what the file calls it (Python)


@dataclass(frozen=True)
class Flow:
    """The DAG read from a flow file."""
    nodes: tuple[str, ...] = ()
    edges: tuple[tuple[str, str], ...] = ()
    threaded: tuple[tuple[str, int], ...] = ()    # nodes this flow starts in threads
    decisions: tuple[tuple[str, int], ...] = ()   # if / loop / recursion lines, which wiring may not have
    write_uses: tuple[int, ...] = ()              # lines that give the write port to something that is not post


@dataclass(frozen=True)
class Unit:
    """One source file, reduced to the facts the rules need."""
    path: str
    lang: str                   # python | rust | typescript
    stem: str                   # file name without tag and extension
    tag: str = ""               # threaded | threadsafe | ""
    bad_tag: str = ""
    text: str = ""
    error: str = ""
    functions: tuple[tuple[str, int], ...] = ()
    imports: tuple[Import, ...] = ()
    effects: tuple[tuple[str, str, int], ...] = ()       # kind (log|write|network|process), what, line
    threads: tuple[tuple[str, int], ...] = ()
    asyncs: tuple[tuple[str, int], ...] = ()
    unsafe: tuple[tuple[str, int], ...] = ()             # why it may not run in many threads
    has_lock: bool = False
    state_loops: tuple[int, ...] = ()
    state_uses: tuple[tuple[str, int], ...] = ()
    states: tuple[tuple[str, int], ...] = ()             # members, when this file declares the State enum
    transitions: tuple[tuple[str, str, str], ...] = ()   # from, outcome, to
    catch_alls: tuple[int, ...] = ()
    job_writes: tuple[tuple[str, int], ...] = ()
    rust_mods: tuple[tuple[str, str, int], ...] = ()     # full module, #[path] file, line
    allows: tuple[tuple[int, str], ...] = ()             # line, rule allowed there
    flow: Flow | None = None


@dataclass(frozen=True)
class Finding:
    rule: str
    path: str
    line: int
    message: str
    severity: str = "error"


@dataclass(frozen=True)
class ThreadStatus:
    path: str
    status: str                 # threaded | async | can-thread | one-at-a-time
    why: str
    line: int = 0


@dataclass(frozen=True)
class Visuals:
    """What is on disk: the pictures of a project, and when its code last changed."""
    folder: str                              # as written in the settings, like docs/visuals
    files: tuple[tuple[str, float], ...]     # name, date
    newest_code: str = ""
    code_date: float = 0.0


@dataclass(frozen=True)
class Drawing:
    """One diagram of a .puml or .mmd file."""
    path: str
    name: str
    line: int
    kind: str                                # states | pipeline | boxes | unknown
    boxes: tuple[str, ...] = ()
    arrows: tuple[tuple[str, str, int], ...] = ()    # from, to, line
    starts: tuple[str, ...] = ()
    ends: tuple[str, ...] = ()
    unread: tuple[int, ...] = ()             # lines that look like an arrow but could not be read
    places: tuple[tuple[str, int], ...] = ()         # box, the line that shows it first

    def where(self, box: str) -> int:
        return dict(self.places).get(box, self.line)


@dataclass(frozen=True)
class Job:
    argv: tuple[str, ...]
    command: str = "check"
    options: dict = field(default_factory=dict)
    config: dict = field(default_factory=dict)
    rules: dict = field(default_factory=dict)
    units: tuple[Unit, ...] = ()
    findings: tuple[Finding, ...] = ()
    threads: tuple[ThreadStatus, ...] = ()
    visuals: Visuals | None = None
    plans: dict[str, str] = field(default_factory=dict)      # UML files and their pictures, by path
    answer: str = ""            # already final, Reporting only shows it
    error: str = ""
    exit_code: int = 0
