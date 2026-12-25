"""Reads the diagrams of PlantUML and Mermaid files: boxes and arrows. What cannot be read is reported, not skipped."""
import re
from dataclasses import replace

from machine.job import Drawing
from shared.nodes.dag_project import snake

END = r'(\[\*\]|\[[^\]]+\]|"[^"]+"|[\w/]+)'
ARROW = re.compile(rf"{END}\s*(<{{0,2}}\|?[-.]+(?:\[[^\]]*\])?(?:left|right|up|down|[lrud])?[-.]*\|?>{{0,2}})\s*{END}\s*(?::.*)?")
BOX = re.compile(r'(?:component|state|rectangle|node|database|file|artifact|agent|queue|storage|cloud|card|usecase)\s+'
                 r'(?:"([^"]+)"|\[([^\]]+)\]|([\w/.]+))(?:\s+as\s+(\w+))?[^{]*(\{)?')
SHORT_BOX = re.compile(r"\[([^\]*]+)\](?:\s+as\s+(\w+))?")
OTHER = re.compile(r"(participant|actor|activate|autonumber|class|interface|abstract|enum|start$|:.*;$)")
NOTE = re.compile(r"^[ \t]*note\b[^:\n]*\n.*?^[ \t]*end ?note|/'.*?'/", re.M | re.S)
LOOKS = re.compile(r"[-.=]>|<[-.]")
SHAPE = r"(?:\[[^\]]*\]+|\(+[^)]*\)+|\{+[^}]*\}+|>[^\]]*\])?"
STEP = re.compile(rf"\s*(\w+)({SHAPE})(?::::\w+)?\s*")
LINK = re.compile(r"\s*(<)?(?:(?:--|==|-\.)[^-=.>|][^>|]*?)?(?:-{2,}|={2,}|-?\.+-)(>)?\s*(?:\|[^|]*\|)?")
SKIPPED = ("subgraph", "end", "direction", "style", "classDef", "class", "linkStyle", "click", "%%")


def blank(match: re.Match) -> str:
    return "\n" * match[0].count("\n")


def parse_uml(texts: dict[str, str]) -> tuple[Drawing, ...]:
    drawings = []
    for path, text in texts.items():
        if path.endswith(".svg"):
            continue
        text = NOTE.sub(blank, text.replace("\r\n", "\n"))
        if path.endswith(".mmd"):
            drawings.append(read_mermaid(path, text.split("\n")))
            continue
        blocks = list(re.finditer(r"^[ \t]*@startuml\b[ \t]*(.*?)[ \t]*\n(.*?)(?=^[ \t]*@enduml|\Z)", text, re.M | re.S))
        drawings += [read_plantuml(path, block[1], text.count("\n", 0, block.start(2)), block[2].split("\n")) for block in blocks]
        if not blocks:
            drawings.append(Drawing(path, "", 1, "unknown"))
    folders = {(d.path, snake(box)) for d in drawings if d.kind == "states" for box in d.boxes}
    return tuple(replace(d, kind="pipeline") if d.kind == "boxes" and (d.path, d.name) in folders else d for d in drawings)


def build(path: str, name: str, line: int, kind: str, labels: dict[str, str], raw: list, unread: list[int], said: dict[str, int]) -> Drawing:
    """Ids become the text in the box, unless two boxes have the same text."""
    ids = list(dict.fromkeys([*labels, *(end for a, b, _ in raw for end in (a, b) if end != "[*]")]))
    texts = [labels.get(i, i) for i in ids]
    shown = {i: text if texts.count(text) == 1 else i for i, text in zip(ids, texts)}
    arrows = tuple((shown[a], shown[b], at) for a, b, at in raw if "[*]" not in (a, b))
    stems = [text.rsplit("/", 1)[-1].split(".")[0].lower() for text in texts]
    if kind == "boxes" and stems.count("pre") == stems.count("post") == 1 and not {"main", "flow", "mod"} & set(stems):
        kind = "pipeline"
    first = {end: at for a, b, at in reversed(raw) for end in (a, b)} | said
    return Drawing(path, name, line, kind if arrows or kind == "states" and raw else "unknown", tuple(shown.values()), arrows,
                   tuple(shown[b] for a, b, _ in raw if a == "[*]" != b), tuple(shown[a] for a, b, _ in raw if b == "[*]" != a), tuple(unread),
                   tuple((shown[i], first.get(i, line)) for i in ids))


def read_arrows(lines: list[str], first: int, comment: str) -> tuple[dict, list, list[int], set[str], dict[str, int]]:
    """Lines like A --> B : text. Also says which kinds of lines were seen."""
    labels, raw, unread, seen, said = {}, [], [], set(), {}
    for number, line in enumerate(lines, first + 1):
        line = line.strip()
        if not line or line.startswith(comment):
            continue
        if arrow := ARROW.fullmatch(line):
            a, sign, b = (part.strip('"') if part != "[*]" else part for part in arrow.groups())
            for end in (a, b):
                if end[0] == "[" and end != "[*]":
                    labels.setdefault(end, end[1:-1])
                    seen.add("box")
            seen |= {"[*]"} & {a, b}
            raw += [(a, b, number)] if sign.endswith(">") else []
            raw += [(b, a, number)] if sign.startswith("<") else []
        elif box := BOX.fullmatch(line):
            text = box[1] or box[2] or box[3]
            is_state = line.startswith("state")
            seen.add("state" if is_state else "box")
            if is_state or not box[5]:                  # rectangle x { ... } is a frame around boxes
                name = box[4] or (f"[{text}]" if box[2] else text)
                labels[name] = text
                said.setdefault(name, number)
        elif box := SHORT_BOX.fullmatch(line):
            labels[box[2] or f"[{box[1]}]"] = box[1]
            said.setdefault(box[2] or f"[{box[1]}]", number)
            seen.add("box")
        elif OTHER.match(line):
            seen.add("other")
        elif LOOKS.search(line) and not re.match(r"(title|note|legend|skinparam|header|footer|caption)\b", line):
            unread.append(number)
    return labels, raw, unread, seen, said


def read_plantuml(path: str, name: str, first: int, lines: list[str]) -> Drawing:
    labels, raw, unread, seen, said = read_arrows(lines, first, "'")
    kind = "states" if seen & {"[*]", "state"} else "unknown" if "other" in seen or "box" not in seen else "boxes"
    return build(path, name, first, kind, labels, raw, unread if kind != "unknown" else [], said)


def read_mermaid(path: str, lines: list[str]) -> Drawing:
    at = next((n for n, line in enumerate(lines) if re.match(r"\s*(stateDiagram|flowchart|graph)\b", line)), None)
    if at is None:
        return Drawing(path, "", 1, "unknown")
    if lines[at].strip().startswith("stateDiagram"):
        labels, raw, unread, _, said = read_arrows(lines[at + 1:], at + 1, "%%")
        return build(path, "", at + 1, "states", labels, raw, unread, said)
    labels, raw, unread = {}, [], []
    for number, line in enumerate(lines[at + 1:], at + 2):
        quoted = []
        line = re.sub(r'"([^"]*)"', lambda m: quoted.append(m[1]) or f"\0{len(quoted) - 1}\0", line)
        for part in line.split(";"):
            if part.strip() and part.split()[0] not in SKIPPED and not part.strip().startswith("%%"):
                if not read_chain(part, number, quoted, labels, raw):
                    unread.append(number)
    return build(path, "", at + 1, "boxes", labels, raw, unread, {})


def read_chain(text: str, number: int, quoted: list[str], labels: dict, raw: list) -> bool:
    """A --> B & C --> D. False when a part of it could not be read."""
    at, last, link = 0, [], None
    while True:
        group = []
        while step := STEP.match(text, at):
            words = re.sub(r"\0(\d+)\0", lambda m: quoted[int(m[1])], step[2]).strip("[](){}>/ ")
            if words:
                labels[step[1]] = re.split(r"<br\s*/?>", words)[0].strip()
            labels.setdefault(step[1], step[1])
            group.append(step[1])
            at = step.end()
            if text[at: at + 1] != "&":
                break
            at += 1
        if not group:
            return False
        if link:
            raw += [(a, b, number) for a in last for b in group if link[2]] + [(b, a, number) for a in last for b in group if link[1]]
        if not text[at:].strip():
            return True
        link, last = LINK.match(text, at), group
        if not link:
            return False
        at = link.end()
