"""Turns one Rust or TypeScript file into a Unit.

There is no compiler here: comments and strings are blanked out first, then the code is read by its brackets. It is
exact for names, folders and imports, and a careful approximation for the rest.
"""
import re

from machine.job import Import, Unit
from shared.nodes.blank_code import blank_code
from shared.nodes.name_parts import name_parts
from shared.nodes.read_functions import read_functions
from shared.nodes.read_machine import read_machine
from shared.nodes.read_rust_paths import read_rust_paths

RUST_EFFECTS = (
    ("log", r"\b(?:e?println|e?print|dbg|info|warn|error|debug|trace)!|\b(?:log|tracing)::(?:info|warn|error|debug|trace)!"),
    ("write", r"\bfs::(?:write|remove_\w+|rename|create_dir\w*|copy)\b|\bFile::create\b|\bOpenOptions\b"),
    ("process", r"\bCommand::new\b"),
    ("network", r"\breqwest::\w+|\bTcpStream::connect\b|\bUdpSocket::bind\b"),
)
TS_EFFECTS = (
    ("log", r"\bconsole\.\w+"),
    ("write", r"\b(?:fs|fsp)\.(?:write\w*|rm\w*|unlink\w*|mkdir\w*|rename\w*|append\w*)|\b(?:writeFile|appendFile|unlink|mkdir)(?:Sync)?\b|\b(?:localStorage|sessionStorage)\.(?:setItem|removeItem)"),
    ("process", r"(?:(?<![.\w])|\b(?:child_process|cp)\.)(?:spawn|exec|execFile)(?:Sync)?\s*\("),     # not regex.exec()
    ("network", r"(?:(?<![.\w])|\b(?:window|globalThis)\.)fetch\s*\(|\baxios\b"),
)
THREADS = {"rust": r"\bthread::(?:spawn|scope|Builder)\b|\brayon::\w+|\.par_iter(?:_mut)?\(|\.into_par_iter\(|\bspawn_blocking\b",
           "typescript": r"\bnew\s+(?:Shared)?Worker\b"}
ASYNCS = {"rust": r"\b(?:try_join|join|select)!|\btokio::(?:task::)?spawn\b|\bjoin_all\b|\bJoinSet\b",
          "typescript": r"\bPromise\.(?:all|allSettled|race)\b"}
UNSAFE = {
    "rust": ((r"\bstatic\s+mut\s+(\w+)", "has the changeable global {}"),
             (r"\b(?:Rc|RefCell|Cell)(?=::|<)", "uses {0}, which only works in one thread"),
             (r"\bthread_local!", "keeps data per thread"), (r"\bunsafe\s+impl\b[^{;]*\b(?:Send|Sync)\b", "claims thread safety by hand (unsafe impl)")),
    "typescript": ((r"(?m)^(?:export\s+)?let\s+(\w+)", "has the changeable module variable {}"),),
}
JOB_WRITES = {"rust": r"(?<![\w.])job(?:\.\w+)+\s*(?:[-+*/|&]?=)(?![=>])|&(?:\s*'\w+)?\s*mut\s+(?:\w+::)*Job\b",
              "typescript": r"(?<![\w.])job(?:\.\w+)+(?:\[[^\]]*\])?\s*(?:[-+*/|&]?=)(?![=>])|(?<![\w.])job(?:\.\w+)+\.(?:push|pop|shift|unshift|splice|sort|reverse)\("}
DECISIONS = {"rust": r"(?<![\w!.#])(if|match|for|while|loop)\b", "typescript": r"(?<![\w.])(if|for|while|switch|do)\b(?=\s*[({])"}
TS_IMPORT = re.compile(r"""\b(?:import|export)\b(?:(\s+type\b)|)([^;'"]*?)\bfrom\s*["'][^"']*["']"""
                       r"""|\b(?:import|require)\s*\(\s*["'][^"']*["']|\bimport\s+["'][^"']*["']""")


def ts_target(module: str, path: str, modules: dict[str, str]) -> str | None:
    if module.startswith("."):
        parts = path.split("/")[:-1]
        for piece in module.split("/"):
            parts = parts[:-1] if piece == ".." else parts if piece in (".", "") else [*parts, piece]
    else:
        parts = module.removeprefix("@/").removeprefix("~/").split("/")
    key = re.sub(r"\.(?:threaded|threadsafe)$", "", re.sub(r"\.(?:js|ts|tsx)$", "", "/".join(parts))).replace("/", ".")
    return modules.get(key) or modules.get(f"{key}.index".lstrip(".")) or None


def ts_imports(path: str, code: str, text: str, modules: dict[str, str], line_of) -> tuple[list[Import], dict[str, str]]:
    imports, names = [], {}
    for m in TS_IMPORT.finditer(code):
        module = re.search(r"""["']([^"']*)["']\s*$""", text[m.start(): m.end()])
        if module:
            target, what = ts_target(module[1], path, modules), m[2] or ""
            pieces = [p.strip() for p in what.strip(" {}\n").split(",") if p.strip()]
            only_types = bool(m[1]) or what.strip()[:1] == "{" and bool(pieces) and all(p.startswith("type ") for p in pieces)
            local = re.findall(r"\w+", re.sub(r"(?:\w+|\*)\s+as\s+|\btype\s", "", what))
            names |= dict.fromkeys(local, target)
            used = not local or m[0].startswith("export") or any(re.search(rf"\b{n}\b", code[: m.start()] + code[m.end():]) for n in local)
            imports.append(Import(module[1], line_of(m.start()), target, only_types, used))
    return imports, names


def parse_braces(path: str, text: str, modules: dict[str, str]) -> tuple[Unit, dict]:
    stem, tag, bad = name_parts(path)
    lang = "rust" if path.endswith(".rs") else "typescript"
    code = blank_code(text, lang)
    line_of = lambda at: code.count("\n", 0, at) + 1
    all_of = lambda pattern: [(m, line_of(m.start())) for m in re.finditer(pattern, code)]
    if code.count("{") != code.count("}"):
        return Unit(path=path, lang=lang, stem=stem, tag=tag, bad_tag=bad, text=text, error="the { } do not match"), {}
    if lang == "rust":
        imports, names, mods = read_rust_paths(path, code, text, modules)
    else:
        (imports, names), mods = ts_imports(path, code, text, modules, line_of), []
    bodies = read_functions(code, lang)
    effects = [(kind, " ".join(m[0].split()).rstrip("( "), line) for kind, pattern in (RUST_EFFECTS if lang == "rust" else TS_EFFECTS)
               for m, line in all_of(pattern)]
    unsafe = [(why.format(m[1] if m.re.groups else m[0]), line) for pattern, why in UNSAFE[lang] for m, line in all_of(pattern)]
    headers = [m.span() for m in re.finditer(r"\bimpl\b[^{;]*|\bfor\s*<", code)] if lang == "rust" else []    # impl X for Y is no loop
    decisions = [(m[1], line) for m, line in all_of(DECISIONS[lang]) if not any(a <= m.start() < b for a, b in headers)]
    return Unit(
        path=path, lang=lang, stem=stem, tag=tag, bad_tag=bad, text=text,
        functions=tuple((name, line) for name, (_, _, line) in bodies.items()) + tuple(
            (m[1], line) for m, line in all_of(r"\b(?:struct|enum|trait|class|interface)\s+(\w+)")),
        imports=tuple(dict.fromkeys(imports)), effects=tuple(effects),
        threads=tuple((" ".join(m[0].split()).strip("(."), line) for m, line in all_of(THREADS[lang])),
        asyncs=tuple((m[0], line) for m, line in all_of(ASYNCS[lang])), unsafe=tuple(unsafe),
        has_lock=bool(re.search(r"\b(?:Mutex|RwLock|Atomic\w+|mpsc|crossbeam)\b", code)),
        job_writes=tuple(("job", line) for _, line in all_of(JOB_WRITES[lang])), rust_mods=tuple(mods), **read_machine(code, line_of),
    ), dict(bodies={n: b[:2] for n, b in bodies.items()}, decisions=decisions, names=names)
