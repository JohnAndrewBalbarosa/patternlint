"""Turns one Python file into a Unit, using the real Python parser."""
import ast
import copy
import re
import sys
import warnings

from machine.job import Import, Unit
from shared.nodes.name_parts import name_parts
from shared.nodes.read_python_calls import dotted, read_python_calls

MUTATORS = {"append", "add", "update", "extend", "insert", "pop", "popitem", "remove", "clear", "setdefault", "discard",
            "sort", "reverse", "appendleft"}
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef)
DECISIONS = {ast.If: "if", ast.IfExp: "if", ast.For: "for", ast.AsyncFor: "for", ast.While: "while", ast.Match: "match",
             ast.ListComp: "for", ast.DictComp: "for", ast.SetComp: "for", ast.GeneratorExp: "for"}


def root_name(node) -> str:
    while isinstance(node, (ast.Attribute, ast.Subscript, ast.Starred)):
        node = node.value
    return node.id if isinstance(node, ast.Name) else ""


def set_places(node) -> list:
    """The places an assignment writes to, one by one: a, b.c = 1, 2 gives a and b.c."""
    targets = node.targets if isinstance(node, (ast.Assign, ast.Delete)) else [node.target]
    return [e for t in targets for e in (t.elts if isinstance(t, (ast.Tuple, ast.List)) else [t])]


def annotation_names(every: list) -> tuple[set[str], set[str]]:
    """(names used only in annotations, all other names used)."""
    inside = set()
    for node in every:
        for part in (getattr(node, "annotation", None), getattr(node, "returns", None)):
            if isinstance(part, ast.AST):
                inside |= {id(n) for n in ast.walk(part)}
    typed, used = set(), set()
    for node in every:
        if isinstance(node, ast.Name):
            (typed if id(node) in inside else used).add(node.id)
        elif isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) in inside:
            typed |= set(re.findall(r"\w+", node.value))
    return typed - used, used


def python_imports(every: list, path: str, modules: dict[str, str]) -> tuple[list[Import], dict[str, str]]:
    typed, used = annotation_names(every)
    checking = {id(n) for node in every if isinstance(node, ast.If) and dotted(node.test).endswith("TYPE_CHECKING")
                for part in node.body for n in ast.walk(part)}
    package = path.split("/")[:-1]
    found, names = [], {}

    def resolve(module: str) -> str | None:
        """With and without the name of the project package, but logging.config is never our config."""
        parts = module.split(".")
        return modules.get(module) or (modules.get(".".join(parts[1:])) if parts[0] not in sys.stdlib_module_names else None) or None

    def add(module: str, node, target: str | None, name: str) -> None:
        only_types = name in typed or id(node) in checking
        found.append(Import(module, node.lineno, target, only_types, name in used or name == "*", name))

    for node in every:
        if isinstance(node, ast.Import):
            for alias in node.names:
                target = resolve(alias.name)
                add(alias.name, node, target, alias.asname or alias.name.split(".")[0])
                names[alias.asname or alias.name] = target
        elif isinstance(node, ast.ImportFrom):
            base = ".".join(package[: len(package) - node.level + 1]) if node.level else ""
            module = ".".join(filter(None, [base, node.module or ""]))
            for alias in node.names:
                name, full = alias.asname or alias.name, f"{module}.{alias.name}".lstrip(".")
                target = resolve(full) or resolve(module)
                add(full, node, target, name)
                names[name] = target
    return found, names


def unsafe_facts(tree) -> list[tuple[str, int]]:
    """What in this file would clash if two threads ran it at once."""
    module_data = {root_name(t) for node in tree.body if isinstance(node, (ast.Assign, ast.AnnAssign))
                   and isinstance(node.value, (ast.List, ast.Dict, ast.Set, ast.Call, ast.ListComp, ast.DictComp))
                   for t in set_places(node)}
    facts = []
    for function in (n for n in tree.every if isinstance(n, FUNCTIONS)):
        params = {a.arg for a in [*function.args.posonlyargs, *function.args.args, *function.args.kwonlyargs]}
        body = [n for part in function.body for n in ast.walk(part)]
        shared = {name for n in body if isinstance(n, ast.Global) for name in n.names}
        rebound = {n.id for n in body if isinstance(n, ast.Name) and isinstance(n.ctx, ast.Store)} - shared
        changed = []
        for node in body:
            if isinstance(node, ast.Global):
                facts.append((f"changes the global {', '.join(node.names)}", node.lineno))
            elif isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Delete)):
                changed += [(root_name(t), node.lineno) for t in set_places(node) if isinstance(t, (ast.Attribute, ast.Subscript))]
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute) and node.func.attr in MUTATORS:
                changed.append((root_name(node.func.value), node.lineno))
        for name, line in changed:
            if name == "self" and function.name not in ("__init__", "__post_init__", "__new__"):
                facts.append(("changes its own object (self)", line))
            elif name in params - {"self"} - rebound:
                facts.append((f"changes its input {name}", line))
            elif name in module_data - params - rebound:
                facts.append((f"changes the module data {name}", line))
    return sorted(set(facts), key=lambda fact: (fact[1], fact[0]))


def constant_strings(node) -> tuple[str, ...] | None:
    if isinstance(node, ast.Call) and dotted(node.func) in ("frozenset", "set") and node.args:
        node = node.args[0]
    if isinstance(node, (ast.Set, ast.Tuple, ast.List)) and node.elts \
            and all(isinstance(e, ast.Constant) and isinstance(e.value, str) for e in node.elts):
        return tuple(e.value for e in node.elts)
    return None


def case_transitions(case) -> list[tuple[str, str, str]]:
    """case (State.A, Outcome.X | Outcome.Y): return State.B"""
    pair = case.pattern.patterns if isinstance(case.pattern, ast.MatchSequence) else []
    last = case.body[-1]
    to = dotted(last.value) if isinstance(last, (ast.Return, ast.Assign)) and last.value else ""
    if len(pair) != 2 or not to.startswith("State."):
        return []
    names = [[dotted(n.value) for n in ast.walk(side) if isinstance(n, ast.MatchValue)] or ["_"] for side in pair]
    return [(a[6:], o.split(".")[-1], to[6:]) for a in names[0] for o in names[1] if a.startswith("State.")]


def machine_facts(tree) -> dict:
    states, transitions, uses, catch_alls = [], [], [], []
    for node in tree.every:
        if isinstance(node, ast.ClassDef) and node.name == "State":
            states = [(t.id, item.lineno) for item in node.body if isinstance(item, ast.Assign)
                      for t in item.targets if isinstance(t, ast.Name)]
        elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "State":
            uses.append((node.attr, node.lineno))
        elif isinstance(node, ast.Dict):
            for key, value in zip(node.keys, node.values):
                pair = [dotted(e) for e in key.elts] if isinstance(key, ast.Tuple) else []
                if len(pair) == 2 and pair[0].startswith("State.") and dotted(value).startswith("State."):
                    transitions.append((pair[0][6:], pair[1].split(".")[-1], dotted(value)[6:]))
                elif dotted(key).startswith("State.") and isinstance(value, ast.Dict):
                    transitions += [(dotted(key)[6:], dotted(k).split(".")[-1], dotted(v)[6:])
                                    for k, v in zip(value.keys, value.values) if dotted(v).startswith("State.")]
        elif isinstance(node, ast.Match) and re.search(r"\b(?:[Ss]tate|[Oo]utcome)\b", ast.unparse(node)):
            for case in node.cases:                     # main may match on a setting as well, that one is fine
                first = case.pattern.patterns[0] if isinstance(case.pattern, ast.MatchSequence) and case.pattern.patterns else case.pattern
                catch_alls += [case.pattern.lineno] if isinstance(first, ast.MatchAs) and first.pattern is None else []
                transitions += case_transitions(case)
    loops = [n.lineno for n in tree.every if isinstance(n, ast.While)       # a for over a list of states is fine
             and any(isinstance(x, ast.Name) and x.id in ("state", "State") for x in ast.walk(n.test))]
    return dict(states=tuple(states), transitions=tuple(transitions), state_uses=tuple(uses),
                catch_alls=tuple(catch_alls), state_loops=tuple(loops))


def plain(node) -> str:
    """The code of an expression without the text inside its strings, which could look like code."""
    node = copy.deepcopy(node)
    for part in ast.walk(node):
        if isinstance(part, ast.Constant) and isinstance(part.value, str):
            part.value = ""
    return ast.unparse(node)


def straight(body: list, sometimes: bool = False):
    """Every statement as (names, right side, line). sometimes: it may be skipped, so the older value of a name stays."""
    for node in body:
        if isinstance(node, (ast.Assign, ast.AnnAssign, ast.AugAssign)) and node.value is not None:
            names = [root_name(place) for place in set_places(node)]
            keeps = sometimes or isinstance(node, ast.AugAssign)
            yield names, f"[{', '.join([plain(node.value), *names])}]" if keeps else plain(node.value), node.lineno
        elif isinstance(node, (ast.Return, ast.Expr)) and node.value is not None and not isinstance(node.value, ast.Constant):
            yield [], plain(node.value), node.lineno
        elif not isinstance(node, (*FUNCTIONS, ast.ClassDef)):
            for item in getattr(node, "items", []):
                yield [root_name(item.optional_vars)] if item.optional_vars else [], plain(item.context_expr), node.lineno
            for part in ("test", "iter", "subject"):
                if isinstance(getattr(node, part, None), ast.AST):
                    yield [root_name(node.target)] if part == "iter" else [], plain(getattr(node, part)), node.lineno
            yield from straight(getattr(node, "body", []), sometimes or not isinstance(node, (ast.With, ast.AsyncWith, ast.Try)))
            for part in ("handlers", "orelse", "finalbody", "cases"):
                yield from straight(getattr(node, part, []), True)


def flow_bodies(tree) -> tuple[dict, list[tuple[str, int]]]:
    """Each function as (params, statements), plus every decision in the file."""
    bodies, decisions = {}, []
    for function in (n for n in tree.body if isinstance(n, FUNCTIONS)):
        args = function.args
        bodies[function.name] = ([a.arg for a in [*args.posonlyargs, *args.args, *args.kwonlyargs]], list(straight(function.body)))
        decisions += [(DECISIONS[type(n)], n.lineno) for n in ast.walk(function) if type(n) in DECISIONS]
    return bodies, decisions


def job_writes(every: list) -> tuple[tuple[str, int], ...]:
    places = [(t, n.lineno) for n in every if isinstance(n, (ast.Assign, ast.AugAssign, ast.AnnAssign, ast.Delete)) for t in set_places(n)]
    calls = [(n.func.value, n.lineno) for n in every if isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
             and n.func.attr in MUTATORS]
    return tuple(("job", line) for place, line in [*places, *calls]
                 if isinstance(place, (ast.Attribute, ast.Subscript)) and root_name(place) == "job")


def parse_python(path: str, text: str, modules: dict[str, str]) -> tuple[Unit, dict]:
    """The Unit, and what the flow reader needs: function bodies, decisions, and which file each name comes from."""
    stem, tag, bad = name_parts(path)
    unit = dict(path=path, lang="python", stem=stem, tag=tag, bad_tag=bad, text=text)
    try:
        with warnings.catch_warnings(action="ignore"):      # Python's remarks about the code that is read, like "\d" in a string
            tree = ast.parse(text)
    except SyntaxError as error:
        return Unit(**unit, error=f"line {error.lineno}: {error.msg}"), {}
    except (ValueError, RecursionError, MemoryError) as error:
        return Unit(**unit, error=f"cannot be parsed: {error or type(error).__name__}"), {}
    tree.every = list(ast.walk(tree))           # walked once, read by every step below
    imports, names = python_imports(tree.every, path, modules)
    bodies, decisions = flow_bodies(tree) if path.startswith("pipelines/") else ({}, [])
    return Unit(
        **unit,
        functions=tuple((n.name, n.lineno) for n in tree.body if isinstance(n, (*FUNCTIONS, ast.ClassDef))),
        imports=tuple(imports),
        unsafe=tuple(unsafe_facts(tree)),
        job_writes=job_writes(tree.every),
        name_sets=tuple((n.targets[0].id, strings) for n in tree.body if isinstance(n, ast.Assign)
                        and isinstance(n.targets[0], ast.Name) and (strings := constant_strings(n.value))),
        **read_python_calls(tree.every),
        **machine_facts(tree),
    ), dict(bodies=bodies, decisions=decisions, names=names)
