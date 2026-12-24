"""Reads the DAG out of the straight-line calls of a flow file, for any language.

A statement is (assigned names, right side as text, line). Following each name from where it is made to where it is
used gives the edges, so the flow file itself is the only source of the drawing.
"""
import re

from machine.job import Flow

POOL = re.compile(r"\b(?:(?:Thread|Process)PoolExecutor|ThreadPool|Pool)\s*\(")
PARALLEL = re.compile(r"(?:\b(?:submit|to_thread|\w*spawn\w*|rayon::join|run_in_executor|Thread)|(?i:pool|executor)\w*\s*\.\s*\w*map\w*)\s*\(")
HANDED_OVER = re.compile(r"(?:\b(?:submit|to_thread|apply_async|partial|\w*map\w*)\s*\(|\brun_in_executor\s*\([^,()]*,|\btarget\s*=)\s*$")
WORD = re.compile(r"[A-Za-z_][\w]*(?:\s*(?:::|\.)\s*[A-Za-z_]\w*)*")
JOIN = re.compile(r"(?:join!|gather|Promise\.all|rayon::join|\bjoin)\s*(?=[(\[{])")
NOT_USED = re.compile(r"\s*=(?!=)")          # the name in f(name=x) or an inner let: it is set here, not used
IS_POST = re.compile(r"/post\.\w+$")


def closing(text: str, start: int) -> int:
    """Index of the bracket that closes the one at start."""
    depth = 0
    for i in range(start, len(text)):
        depth += text[i] in "([{"
        depth -= text[i] in ")]}"
        if depth == 0:
            return i
    return len(text) - 1


def split_args(text: str, generics: bool = False) -> list[str]:
    """Splits on the commas outside brackets. generics: < > are brackets too, as in Map<A, B>."""
    parts, depth, last = [], 0, 0
    for i, char in enumerate(text):
        depth += char in "([{" or generics and char == "<"
        depth -= char in ")]}" or generics and char == ">" and text[i - 1: i] not in ("-", "=")
        if char == "," and depth == 0:
            parts.append(text[last:i])
            last = i + 1
    return [part.strip() for part in [*parts, text[last:]] if part.strip()]


def items_of(text: str) -> list[str]:
    """The values of a tuple, a list or a join, one by one. Empty when the text is something else."""
    text = re.sub(r"^\s*(?:await\s+)?", "", text).strip()
    join = JOIN.search(text)
    opens = join.end() if join else 0
    if not text or text[opens: opens + 1] not in ("(", "[", "{") or not join and closing(text, 0) != len(text) - 1:
        return []
    inside = text[opens + 1: closing(text, opens)].strip()
    if join and inside.startswith("[") and closing(inside, 0) == len(inside) - 1:
        inside = inside[1:-1]                       # Promise.all([a, b])
    return split_args(inside)


class FlowReader:
    def __init__(self, bodies: dict[str, tuple[list[str], list]], steps: dict[str, str]):
        self.bodies, self.steps = bodies, steps      # local functions; name used in the code -> step file
        self.nodes, self.edges, self.threaded, self.decisions, self.write_uses = {}, {}, {}, {}, {}
        self.pools, self.receiver = set(), ""        # names of thread pools; the step whose arguments are read now

    def step_of(self, word: str, env: dict) -> str | None:
        """check_channel, check_channel.run and check_channel::check_channel all mean the same step."""
        parts = re.split(r"\s*(?:::|\.)\s*", word)
        if any(part[0].isupper() for part in parts) or "." in word and parts[0] in env:
            return None                              # a type from the step's file, or a method of a value
        return next((step for end in range(len(parts), 0, -1) if (step := self.steps.get(".".join(parts[:end])))), None)

    def in_thread(self, text: str, at: int) -> bool:
        """Is this place inside the brackets of a call that starts a thread?"""
        pools = [re.compile(rf"\b{re.escape(name)}\s*\.\s*\w+\s*\(") for name in sorted(self.pools)]
        return any(m.end() <= at <= closing(text, m.end() - 1) for pattern in (PARALLEL, *pools) for m in pattern.finditer(text))

    def value(self, text: str, env: dict[str, set], line: int, stack: tuple) -> set[str]:
        """The steps whose results this expression holds. Calls found on the way become nodes and edges."""
        found, at = set(), 0
        while match := WORD.search(text, at):
            word, at = match[0], match.end()
            before, rest = text[: match.start()].rstrip(), text[at:]
            opens = at + len(rest) - len(rest.lstrip()) if rest.lstrip().startswith("(") else None
            if before.endswith(".") and not before.endswith("..") or NOT_USED.match(rest):
                continue                             # .text of a result, or a name that is being set
            step = self.step_of(word, env)
            if step and (opens is not None or HANDED_OVER.search(text[: match.start()])):
                end = closing(text, opens) if opens is not None else self.end_of_args(text, at)
                inside = text[(opens if opens is not None else at) + 1: end]
                self.nodes.setdefault(step, line)
                outer, self.receiver = self.receiver, step
                for source in sorted(self.value(inside, env, line, stack)):
                    self.edges.setdefault((source, step), line)
                self.receiver = outer
                if self.in_thread(text, match.start()):
                    self.threaded.setdefault(step, line)
                found.add(step)
                at = end + 1 if opens is not None else end
            elif word in self.bodies and opens is not None:
                end = closing(text, opens)
                found |= self.call(word, split_args(text[opens + 1: end]), env, line, stack)
                at = end + 1
            else:
                parts = re.split(r"\s*(?:::|\.)\s*", word)
                if not IS_POST.search(self.receiver) and (parts[:2] == ["ports", "write"] or word == "ports" and self.receiver):
                    self.write_uses.setdefault(line)
                found |= env.get(parts[0], set())
        return found

    @staticmethod
    def end_of_args(text: str, at: int) -> int:
        depth = 0
        for i in range(at, len(text)):
            depth += text[i] in "([{"
            depth -= text[i] in ")]}"
            if depth < 0:
                return i
        return len(text)

    def call(self, name: str, args: list[str], env: dict, line: int, stack: tuple) -> set[str]:
        if name in stack:
            self.decisions.setdefault(f"{name} calls itself", line)
            return set()
        params, statements = self.bodies[name]
        named = {m[1]: arg[m.end():] for arg in args if (m := re.match(r"(\w+)\s*=(?!=)", arg))}
        given = dict(zip(params, (arg for arg in args if not re.match(r"\w+\s*=(?!=)", arg)))) | named
        inner = {}
        for param, arg in given.items():
            inner |= dict.fromkeys(re.findall(r"\w+", param), self.value(arg, env, line, stack))
        return self.run(statements, inner, (*stack, name))

    def run(self, statements: list, env: dict, stack: tuple) -> set[str]:
        last = set()
        for names, text, line in statements:
            if POOL.search(text):
                self.pools |= set(names)
            parts = items_of(text) if len(names) > 1 else []
            if len(parts) == len(names) > 1:           # let (a, b) = join!(x(..), y(..))
                values = [self.value_in(part, text, env, line, stack) for part in parts]
                env |= zip(names, values)
                last = set().union(*values)
                continue
            last = self.value(text, env, line, stack)
            env |= dict.fromkeys(names, last)
        return last

    def value_in(self, part: str, text: str, env: dict, line: int, stack: tuple) -> set[str]:
        """The value of one item. In rayon::join(|| a(), || b()) every item runs in a thread."""
        before = set(self.nodes)
        found = self.value(part, env, line, stack)
        if re.match(r"\s*(?:rayon::)?join\s*\(", text):
            self.threaded |= dict.fromkeys(sorted(set(self.nodes) - before), line)
        return found


def read_flow(bodies: dict, steps: dict[str, str], entry: str, decisions: list[tuple[str, int]]) -> Flow:
    reader = FlowReader(bodies, steps)
    if entry in bodies:
        reader.run(bodies[entry][1], {}, (entry,))
    return Flow(tuple(reader.nodes), tuple(reader.edges), tuple(reader.threaded.items()),
                (*decisions, *reader.decisions.items()), tuple(reader.write_uses))
