"""Runs patternlint on a tiny project for every drawing of the page, so no red arrow shows a rule that does not fire.

Usage: python3 docs/check_examples.py
"""
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

CG = {
    "main.py": "from main_controller.main import run\n\n\ndef start():\n    return run()\n",
    "main_controller/main.py": "from sub_controllers.content.main import run as content\nfrom sub_controllers.forms.main import run as forms\nfrom main_gateway.main import run as send\n\n\ndef run():\n    return send(content(1), forms(1))\n",
    "main_gateway/main.py": "from sub_gateways.content.main import run as content\nfrom sub_gateways.forms.main import run as forms\n\n\ndef run(x, y):\n    return content(x), forms(y)\n",
    "data_sources/disk.py": "def store(name):\n    return name\n",
    "layout_lib/place_boxes.py": "def place_boxes(x):\n    return x\n",
    "text_lib/wrap_lines.py": "def wrap_lines(x):\n    return x\n",
    "shared/clean_text.py": "def clean_text(x):\n    return x\n",
}
for _group, _cut, _pack, _save, _send in (("content", "cut_text", "pack_text", "save_text", "send_text"),
                                          ("forms", "cut_fields", "pack_fields", "save_form", "send_form")):
    CG |= {
        f"sub_controllers/{_group}/main.py": f"from sub_controllers.{_group}.{_cut} import {_cut}\nfrom sub_controllers.{_group}.{_pack} import {_pack}\n\n\ndef run(x):\n    return {_pack}({_cut}(x))\n",
        f"sub_controllers/{_group}/{_cut}.py": f"def {_cut}(x):\n    return x\n",
        f"sub_controllers/{_group}/{_pack}.py": f"def {_pack}(x):\n    return x\n",
        f"sub_gateways/{_group}/main.py": f"from sub_gateways.{_group}.{_save} import {_save}\nfrom sub_gateways.{_group}.{_send} import {_send}\n\n\ndef run(x):\n    return {_send}({_save}(x))\n",
        f"sub_gateways/{_group}/{_save}.py": f"def {_save}(x):\n    return x\n",
        f"sub_gateways/{_group}/{_send}.py": f"from data_sources.disk import store\n\n\ndef {_send}(x):\n    return store(x)\n",
    }

DAG = {
    "main.py": "from machine import gate\nfrom machine.state import State\nfrom pipelines.receiving.flow import receiving\nfrom pipelines.drafting.flow import drafting\nfrom pipelines.sending.flow import sending\n\nPIPELINES = {State.Receiving: receiving, State.Drafting: drafting, State.Sending: sending}\n\n\ndef main(job, ports):\n    state = State.Receiving\n    while state is not State.Done:\n        job, outcome = PIPELINES[state](job, ports)\n        state = gate.next_state(state, outcome)\n",
    "machine/state.py": "from enum import Enum, auto\n\n\nclass State(Enum):\n    Receiving = auto()\n    Drafting = auto()\n    Sending = auto()\n    Done = auto()\n\n\nclass Outcome(Enum):\n    Asked = auto()\n    Ready = auto()\n    Retry = auto()\n    Sent = auto()\n",
    "machine/gate.py": "from machine.state import Outcome, State\n\nNEXT = {\n    (State.Receiving, Outcome.Asked): State.Drafting,\n    (State.Drafting, Outcome.Ready): State.Sending,\n    (State.Sending, Outcome.Retry): State.Drafting,\n    (State.Sending, Outcome.Sent): State.Done,\n}\n\n\ndef next_state(state, outcome):\n    return NEXT[state, outcome]\n",
    "machine/job.py": "from dataclasses import dataclass\n\n\n@dataclass(frozen=True)\nclass Job:\n    text: str = ''\n",
    "ports/read.py": "class ReadPort:\n    pass\n",
    "shared/effects/send_message.py": "def send_message(write, x):\n    write.log(x)\n    write.send(x)\n",
    "pipelines/drafting/flow.py": "from pipelines.drafting import post, pre\nfrom pipelines.drafting.build_draft import build_draft\nfrom pipelines.drafting.pick_tone import pick_tone\nfrom pipelines.drafting.read_style import read_style\n\n\ndef drafting(job, ports):\n    parts = pre.pre(job)\n    style = read_style(parts)\n    tone = pick_tone(parts)\n    draft = build_draft(style, tone)\n    return post.post(job, draft, ports.write)\n",
    "pipelines/drafting/pre.py": "def pre(job):\n    return job.text\n",
    "pipelines/drafting/read_style.py": "def read_style(x):\n    return x\n",
    "pipelines/drafting/pick_tone.py": "def pick_tone(x):\n    return x\n",
    "pipelines/drafting/build_draft.py": "def build_draft(x, y):\n    return x + y\n",
    "pipelines/drafting/post.py": "from machine.state import Outcome\nfrom shared.effects.send_message import send_message\n\n\ndef post(job, draft, write):\n    send_message(write, draft)\n    return job, Outcome.Ready\n",
}
for _name, _outcome in (("receiving", "Asked"), ("sending", "Sent")):
    DAG |= {
        f"pipelines/{_name}/flow.py": f"from pipelines.{_name} import post, pre\n\n\ndef {_name}(job, ports):\n    return post.post(job, pre.pre(job))\n",
        f"pipelines/{_name}/pre.py": "def pre(job):\n    return job.text\n",
        f"pipelines/{_name}/post.py": f"from machine.state import Outcome\n\n\ndef post(job, x):\n    return job, Outcome.{_outcome}\n",
    }

REASON = "# direct: fit_text <-> resize_image: the image shrinks until the text fits\n"
MEDIATOR = "from shared.nodes.fit_text import fit_text\nfrom shared.nodes.resize_image import resize_image\n\n\ndef page_fit_mediator(page):\n    while not fit_text(page):\n        page = resize_image(page)\n    return page\n"
SIDES = {"shared/nodes/fit_text.py": "def fit_text(x):\n    return True\n",
         "shared/nodes/resize_image.py": "def resize_image(x):\n    return x\n"}
DRAFT = "pipelines/drafting/"


def plus(files: dict, path: str, first: str = "", last: str = "") -> dict:
    return {path: first + files[path] + last}


# name of the drawing: (base project, changed files, rule that must fire or None when it must be clean)
CASES = {
    "cg clean": (CG, {}, None),
    "cg core-to-core": (CG, plus(CG, "sub_controllers/forms/pack_fields.py", "from sub_gateways.forms.save_form import save_form\n"), "cg/core-to-core"),
    "cg skip-level": (CG, plus(CG, "main_controller/main.py", "from sub_controllers.content.pack_text import pack_text\n"), "cg/skip-level"),
    "cg sub-crosses": (CG, plus(CG, "sub_controllers/content/main.py", "from sub_gateways.content.main import run as send\n"), "cg/sub-crosses"),
    "cg cross-group": (CG, plus(CG, "sub_controllers/content/main.py", "from sub_controllers.forms.main import run as other\n"), "cg/cross-group"),
    "cg upward-import": (CG, plus(CG, "sub_controllers/content/pack_text.py", "from main_controller.main import run\n"), "cg/upward-import"),
    "cg library-cross": (CG, plus(CG, "layout_lib/place_boxes.py", "from text_lib.wrap_lines import wrap_lines\n"), "cg/library-cross"),
    "cg controller-acts": (CG, plus(CG, "sub_controllers/forms/pack_fields.py", "", "\n\ndef keep(path, x):\n    path.write_text(x)\n"), "cg/controller-acts"),
    "dag clean": (DAG, {}, None),
    "dag effect-outside-post": (DAG, plus(DAG, DRAFT + "read_style.py", "", "\n\ndef keep(path, x):\n    path.write_text(x)\n"), "dag/effect-outside-post"),
    "dag flow-cycle": (DAG, {DRAFT + "flow.py": DAG[DRAFT + "flow.py"].replace("    return", "    tone = pick_tone(draft)\n    draft = build_draft(style, tone)\n    return")}, "dag/flow-cycle"),
    "dag node-calls-node": (DAG, plus(DAG, DRAFT + "read_style.py", "from pipelines.drafting.pick_tone import pick_tone\n"), "dag/node-calls-node"),
    "dag wrong-import": (DAG, plus(DAG, DRAFT + "build_draft.py", "from pipelines.sending.flow import sending\n"), "dag/wrong-import"),
    "dag transition-outside-gate": (DAG, plus(DAG, DRAFT + "build_draft.py", "from machine.state import State\n", "\n\nNEXT = State.Sending\n"), "dag/transition-outside-gate"),
    "dag state-dead-end": (DAG, {
        "machine/state.py": DAG["machine/state.py"].replace("    Done", "    Polling = auto()\n    Done").replace("    Sent", "    Again = auto()\n    Sent"),
        "machine/gate.py": DAG["machine/gate.py"].replace("}", "    (State.Sending, Outcome.Again): State.Polling,\n    (State.Polling, Outcome.Again): State.Polling,\n}")}, "dag/state-dead-end"),
    "mediator, sides call each other": (DAG, {"shared/nodes/fit_text.py": "from shared.nodes.resize_image import resize_image\n", "shared/nodes/resize_image.py": "from shared.nodes.fit_text import fit_text\n"}, "common/import-cycle"),
    "mediator with reason": (DAG, {**SIDES, "mediators/page_fit_mediator.py": REASON + MEDIATOR}, None),
    "mediator without reason": (DAG, {**SIDES, "mediators/page_fit_mediator.py": MEDIATOR}, "dag/mediator-no-reason"),
    "mediator tagged threaded, starts threads": (DAG, {**SIDES, "mediators/page_fit_mediator_threaded.py": REASON + "from concurrent.futures import ThreadPoolExecutor\n" + MEDIATOR + "\n\ndef fit_all(pages):\n    with ThreadPoolExecutor() as pool:\n        return list(pool.map(page_fit_mediator, pages))\n"}, None),
    "mediator tagged threaded, no threads": (DAG, {**SIDES, "mediators/page_fit_mediator_threaded.py": REASON + MEDIATOR}, "common/thread-tag-wrong"),
    "mediator in Rust, as on the page": (DAG, {
        "shared/nodes/fit_text.rs": "pub fn fit_text(page: &Page) -> bool { true }\n",
        "shared/nodes/resize_image.rs": "pub fn resize_image(page: Page) -> Page { page }\n",
        "lib.rs": '#[path = "mediators/page_fit_mediator.threaded.rs"]\nmod page_fit_mediator;\n',
        "mediators/page_fit_mediator.threaded.rs": REASON.replace("#", "//") + "use rayon::prelude::*;\nuse crate::shared::nodes::fit_text::fit_text;\nuse crate::shared::nodes::resize_image::resize_image;\n\npub fn page_fit_mediator(mut page: Page) -> Page {\n    while !fit_text(&page) {\n        page = resize_image(page);\n    }\n    page\n}\n\npub fn fit_all(pages: Vec<Page>) -> Vec<Page> {\n    pages.into_par_iter().map(page_fit_mediator).collect()\n}\n"}, None),
    "mediator between gmail and base": (DAG, {"shared/effects/send_gmail.py": "def send_gmail(x):\n    return x\n", "shared/effects/load_base.py": "def load_base(x):\n    return x\n", "mediators/gmail_base_mediator.py": "# direct: send_gmail <-> load_base: the login is renewed while sending\nfrom shared.effects.load_base import load_base\nfrom shared.effects.send_gmail import send_gmail\n\n\ndef gmail_base_mediator(x):\n    return send_gmail(load_base(x))\n"}, None),
    "many-to-many K2,2": (CG, {f"providers/{a}.py": "from tools.one import one\nfrom tools.two import two\n" for a in ("gmail", "imap")} | {f"tools/{t}.py": f"def {t}():\n    return 1\n" for t in ("one", "two")}, "common/many-to-many"),
}
MAIL = {"providers/base.py": "class Base:\n    pass\n", "providers/gmail.py": "from providers.base import Base\n\n\nclass Gmail(Base):\n    pass\n"}
ONE = "from providers.gmail import Gmail\n"
CASES |= {
    "shortcut triangle": (CG, MAIL | {"providers/mailctl.py": ONE + "from providers.base import Base\n"}, "common/shortcut"),
    "shortcut fixed by adapter": (CG, MAIL | {"providers/mailctl.py": ONE}, None),
    "shortcut fixed by controller": (DAG, {
        "clients/mailctl.py": "from clients.mail_controller import send\n",
        "clients/mail_controller.py": "from clients.base import login\nfrom clients.gmail import deliver\n\n\ndef send(x):\n    return deliver(login(x))\n",
        "clients/base.py": "def login(x):\n    return x\n", "clients/gmail.py": "def deliver(x):\n    return x\n"}, None),
}


def run(files: dict, *command: str):
    with tempfile.TemporaryDirectory() as folder:
        for path, text in files.items():
            (Path(folder) / path).parent.mkdir(parents=True, exist_ok=True)
            (Path(folder) / path).write_text(text)
        done = subprocess.run(["patternlint", *command, folder], capture_output=True, text=True)
        return json.loads(done.stdout)


# files in docs/visuals, is there code, minutes the pictures are behind, must the gate stop it
GATE = [((), False, 0, True), (("plan.puml", "plan.svg"), False, 0, False), (("plan.puml",), False, 0, True),
        (("graph.puml", "graph.svg"), True, 4, False), (("graph.puml", "graph.svg"), True, 6, True)]


def gate(pictures: tuple, code: bool, behind: int) -> bool:
    """Is git commit stopped in a new repository with these files?"""
    with tempfile.TemporaryDirectory() as folder:
        subprocess.run(["git", "init", "-q", folder], check=True)
        now, visuals = time.time(), Path(folder) / "docs/visuals"
        visuals.mkdir(parents=True)
        for name in pictures:
            (visuals / name).write_text("x")
            os.utime(visuals / name, (now - behind * 60,) * 2)
        if code:
            (Path(folder) / "main.py").write_text("X = 1\n")
            os.utime(Path(folder) / "main.py", (now, now))
        asked = json.dumps({"tool_name": "Bash", "tool_input": {"command": "git commit -m x"}, "cwd": folder})
        return subprocess.run(["patternlint", "gate"], input=asked, capture_output=True, text=True).returncode != 0


def main() -> int:
    bad = 0
    for pictures, code, behind, stops in GATE:
        ok = gate(pictures, code, behind) == stops
        bad += not ok
        print("ok  " if ok else "FAIL", "gate:", ", ".join(pictures) or "no pictures", f"code={code} behind={behind} min ->", "stop" if stops else "go")
    for name, (base, changes, rule) in CASES.items():
        pattern = "controller-gateway" if base is CG else "dfa-dag"
        out = run({**base, **changes, "patternlint.toml": f'pattern = "{pattern}"\n'}, "check", "--json")
        rules = sorted({f["rule"] for f in out["findings"]})
        if "Rust" in name:      # its lib.rs stands beside the Python main.py of the base project
            rules = [r for r in rules if r != "dag/state-not-in-main"]
        ok = rule in rules if rule else not rules
        bad += not ok
        print("ok  " if ok else "FAIL", name, "->", ", ".join(rules) or "clean")
    print(f"{len(CASES) + len(GATE) - bad} of {len(CASES) + len(GATE)} drawings match the tool")
    return bool(bad)


if __name__ == "__main__":
    raise SystemExit(main())
