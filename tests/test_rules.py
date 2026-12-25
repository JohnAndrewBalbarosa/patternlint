"""Every rule: one small project that must trigger it, and a close neighbour that must not."""
import unittest

from projects import BASES, CG_PY, DAG_PY, DAG_RS, DAG_TS, ROOT, findings, run

R, SEND = "pipelines/receiving/", "pipelines/sending/"
PY_FLOW, RS_FLOW, TS_FLOW = DAG_PY[R + "flow.py"], DAG_RS[R + "mod.rs"], DAG_TS[R + "flow.ts"]
SAFE_PY = {R + "check_author.py": None, R + "check_author_threadsafe.py": DAG_PY[R + "check_author.py"],
           R + "flow.py": PY_FLOW.replace("receiving.check_author ", "receiving.check_author_threadsafe ")}
SAFE_RS = {R + "check_author.rs": None, R + "check_author.threadsafe.rs": DAG_RS[R + "check_author.rs"],
           R + "mod.rs": RS_FLOW.replace("mod check_author;", '#[path = "check_author.threadsafe.rs"]\nmod check_author;')}
POOL = "from concurrent.futures import ThreadPoolExecutor\n\n\ndef load_status(event, read):\n    with ThreadPoolExecutor() as pool:\n        return list(pool.map(read.status, event))\n"
SPAWN = "use std::thread;\n\npub fn load_status(event: &str, read: &dyn ReadPort) -> bool {\n    thread::scope(|s| s.spawn(|| read.status()).join().unwrap())\n}\n"
TOPIC = {"shared/nodes/fit_text.py": "def fit_text(x):\n    return True\n", "shared/nodes/cut_image.py": "def cut_image(x):\n    return x\n"}
MEDIATOR = "from shared.nodes.cut_image import cut_image\nfrom shared.nodes.fit_text import fit_text\n\n\ndef page_fit_mediator(page):\n    return fit_text(cut_image(page))\n"
WHY = "# direct: fit_text <-> cut_image: the image shrinks until the text fits\n"
MAIL = {"adapters/mail/gmail.py": "def gmail(): pass\n", "adapters/mail/base.py": "def base(): pass\n",
        "mediators/gmail_base_mediator.py": "# direct: gmail <-> base: the login is renewed while sending\nfrom adapters.mail.base import base\n"
                                            "from adapters.mail.gmail import gmail\n\n\ndef gmail_base_mediator():\n    return gmail(base())\n"}
VIA = "from mediators.gmail_base_mediator import gmail_base_mediator\n"
MAIL_RS = {"adapters/gmail.rs": "pub fn gmail() {}\n", "adapters/base.rs": "pub fn base() {}\n",
           "mediators/gmail_base_mediator.rs": "//! direct: gmail <-> base: the login is renewed while sending\nuse crate::adapters::{base::base, gmail::gmail};\n"}
VIA_RS = "use crate::mediators::gmail_base_mediator::gmail_base_mediator;\n"
TOPIC_RS = {"shared/nodes/fit_text.rs": "pub fn fit_text() {}\n", "shared/nodes/cut_image.rs": "pub fn cut_image() {}\n"}
MEDIATOR_RS = "use crate::shared::nodes::{cut_image::cut_image, fit_text::fit_text};\n\npub fn page_fit_mediator() { fit_text(); cut_image(); }\n"
WHY_RS = "//! direct: fit_text <-> cut_image: the image shrinks until the text fits\n"
STATE_PY, GATE_PY, STATE_RS, GATE_RS = DAG_PY["machine/state.py"], DAG_PY["machine/gate.py"], DAG_RS["machine/state.rs"], DAG_RS["machine/gate.rs"]
MAIN_CG, PAGES = CG_PY["main_controller/main.py"], CG_PY["sub_controllers/pages/main.py"]
ONE_TWO = {"tools/one.py": "def one():\n    return 1\n", "tools/two.py": "def two():\n    return 2\n"}
FORMS = {k.replace("mails", "forms"): v.replace("mails", "forms") for k, v in CG_PY.items() if "/mails/" in k}


def more(base: dict, path: str, first: str = "", last: str = "") -> dict:
    return {path: first + base[path] + last}


def swap(base: dict, path: str, old: str, new: str) -> dict:
    assert old in base[path], (path, old)
    return {path: base[path].replace(old, new)}


PLAN = "docs/visuals/plan.puml"


def plan(*lines: str, name: str = PLAN) -> dict:
    return {name: "\n".join(["@startuml", *lines, "@enduml", ""] if name.endswith(".puml") else [*lines, ""])}


def gate(*arrows: str) -> dict:
    """A machine with these arrows, and a folder for every state."""
    states = list(dict.fromkeys(state for arrow in arrows for state in arrow.split()))
    rows = "".join(f"    (State.{a}, Outcome.To{b}): State.{b},\n" for a, b in map(str.split, arrows))
    return {"machine/state.py": "from enum import Enum, auto\n\n\nclass State(Enum):\n" + "".join(f"    {s} = auto()\n" for s in states),
            "machine/gate.py": f"from machine.state import Outcome, State\n\nNEXT = {{\n{rows}}}\n"}


FLOW = ("Receiving Connecting", "Connecting SigningIn", "SigningIn Identifying", "Identifying Answering", "Answering Done")
STATES = ("[*] --> Receiving", "Receiving --> Connecting : Account", "Connecting --> SigningIn", "SigningIn --> Identifying", "Identifying --> [*]")

# rule: [(base, changes that must trigger it, changes that must not, and sometimes: only look at files with this in the name)]
CASES = {
    "common/snake-case": [
        ("dag-py", {"config/loadAll.py": ""}, {"config/load_all.py": ""}),
        ("dag-rs", {"config/loadAll.rs": ""}, {"config/load_all2.rs": ""}),
        ("dag-ts", {"config/LoadAll.ts": ""}, {"config/load-all.ts": ""}),
        ("dag-py", {"config/MyParts/load_all.py": ""}, {"config/my_parts/load_all.py": ""})],
    "common/vague-name": [
        ("dag-py", {"config/utils.py": ""}, {"config/utils_table.py": ""}),
        ("dag-rs", {"config/helpers.rs": ""}, {"config/read_helpers.rs": ""})],
    "common/bad-tag": [
        ("dag-rs", {"config/resize.parallel.rs": ""}, {"config/resize.rs": ""}),
        ("dag-ts", {"config/resize.fast.ts": ""}, {"config/resize.config.ts": ""}),
        ("dag-py", {"config/resize.threaded.py": ""}, {"config/resize_fast.py": ""})],
    "common/rust-path": [
        ("dag-rs", SAFE_RS | {R + "mod.rs": RS_FLOW}, SAFE_RS),
        # a module of the same name somewhere else does not count
        ("dag-rs", SAFE_RS | {R + "mod.rs": RS_FLOW, SEND + "check_author.threadsafe.rs": "pub fn check_author() {}\n",
                              SEND + "mod.rs": '#[path = "check_author.threadsafe.rs"]\nmod check_author;\n' + DAG_RS[SEND + "mod.rs"]}, SAFE_RS)],
    "common/parse-error": [
        ("dag-py", {"config/load_all.py": "def f(:\n"}, {"config/load_all.py": "def f(): pass\n"}),
        ("dag-rs", {"config/load_all.rs": "fn f() {\n"}, {"config/load_all.rs": "fn f() { let a = '{'; let b = \"{\"; } // {\n"}),
        ("dag-ts", {"config/load_all.ts": "function f() {\n"}, {"config/load_all.ts": "function f() { return `{${a}{`; }\n"})],
    "common/import-cycle": [
        ("dag-py", {"config/one.py": "import config.two\n", "config/two.py": "import config.one\n"},
         {"config/one.py": "import config.two\n", "config/two.py": "import json\n"}),
        ("dag-rs", {"adapters/one.rs": "use super::two::b;\npub fn a() { b() }\n", "adapters/two.rs": "pub fn b() { crate::adapters::one::a() }\n"},
         {"adapters/one.rs": "use super::two::b;\npub fn a() { b() }\n", "adapters/two.rs": "pub fn b() {}\n"}),
        ("dag-ts", {"adapters/one.ts": 'import { b } from "./two";\n', "adapters/two.ts": 'import { a } from "./one";\n'},
         {"adapters/one.ts": 'import { b } from "./two";\n', "adapters/two.ts": 'import type { a } from "./one";\n'})],
    "common/thread-untagged": [
        ("dag-py", {R + "load_status.py": POOL}, {R + "load_status.py": "from discord import Thread\n\n\ndef load_status(event, read):\n    return Thread(event)\n"}),
        ("dag-rs", {R + "load_status.rs": SPAWN}, {R + "load_status.rs": SPAWN.replace("thread::scope(|s| s.spawn(|| read.status()).join().unwrap())", "thread::sleep(ONE)")}),
        ("dag-ts", {"adapters/resize.ts": "const w = new Worker('x.js');\n"}, {"adapters/resize.ts": "const w = 'new Worker()';\n"})],
    "common/thread-tag-wrong": [
        ("dag-py", {"adapters/resize_threaded.py": "def resize(x):\n    return x\n"}, {"adapters/resize_threaded.py": POOL}),
        ("dag-rs", {"adapters/resize.threaded.rs": "pub fn resize() {}\n"}, {"adapters/resize.threaded.rs": SPAWN})],
    "common/threadsafe-wrong": [
        ("dag-py", SAFE_PY | {R + "check_author_threadsafe.py": "seen = []\n\n\ndef check_author(event):\n    seen.append(event)\n"},
         SAFE_PY | {R + "check_author_threadsafe.py": "seen = []\n\n\ndef check_author(event):\n    seen = list(event)\n    seen.append(1)\n"}),
        ("dag-rs", SAFE_RS | {R + "check_author.threadsafe.rs": "static mut SEEN: u8 = 0;\npub fn check_author() {}\n"}, SAFE_RS)],
    "common/shared-write": [
        ("dag-py", {"adapters/resize_threaded.py": "done = []\n" + POOL + "\n\ndef keep(x):\n    done.append(x)\n"},
         {"adapters/resize_threaded.py": "from threading import Lock\ndone = []\nlock = Lock()\n" + POOL + "\n\ndef keep(x):\n    with lock:\n        done.append(x)\n"}),
        ("dag-rs", {"adapters/resize.threaded.rs": "static mut DONE: u8 = 0;\n" + SPAWN}, {"adapters/resize.threaded.rs": "static DONE: Mutex<u8> = Mutex::new(0);\n" + SPAWN})],
    "common/threadable": [
        ("dag-py", {}, SAFE_PY, "check_author"), ("dag-rs", {}, SAFE_RS, "check_author")],
    "common/many-to-many": [
        ("cg-py", ONE_TWO | {f"mail_lib/{n}.py": "from tools.one import one\nfrom tools.two import two\n" for n in ("gmail", "imap")},
         ONE_TWO | {"mail_lib/gmail.py": "from tools.one import one\nfrom tools.two import two\n", "mail_lib/imap.py": "from tools.one import one\n"}),
        ("dag-rs", {"adapters/a1.rs": "pub fn a() {}", "adapters/a2.rs": "pub fn a() {}"}
         | {f"clients/{n}.rs": "use crate::adapters::{a1::a, a2};\n" for n in ("c1", "c2")},
         {"adapters/a1.rs": "pub fn a() {}", "adapters/a2.rs": "pub fn a() {}", "clients/c1.rs": "use crate::adapters::{a1::a, a2};\n"})],
    "common/shortcut": [
        ("cg-py", {"mail_lib/a.py": "import mail_lib.b\nimport mail_lib.c\n", "mail_lib/b.py": "import mail_lib.c\n", "mail_lib/c.py": ""},
         {"mail_lib/a.py": "import mail_lib.b\n", "mail_lib/b.py": "import mail_lib.c\n", "mail_lib/c.py": ""}),
        ("dag-rs", {"adapters/a.rs": "use super::{b::x, c::y};\n", "adapters/b.rs": "use super::c::y;\n", "adapters/c.rs": ""},
         {"adapters/a.rs": "use super::b::x;\n", "adapters/b.rs": "use super::c::y;\n", "adapters/c.rs": ""}),
        # a type and a file made for everyone do not count
        ("cg-py", {"mail_lib/a.py": "import mail_lib.b\nfrom mail_lib.c import C\nC()\n", "mail_lib/b.py": "import mail_lib.c\n", "mail_lib/c.py": "class C: pass\n"},
         {"mail_lib/a.py": "import mail_lib.b\nfrom mail_lib.c import C\n\n\ndef f(x: C): pass\n", "mail_lib/b.py": "import mail_lib.c\n", "mail_lib/c.py": "class C: pass\n"}),
        ("cg-py", {"mail_lib/a.py": "import mail_lib.b\nimport mail_lib.c\n", "mail_lib/b.py": "import mail_lib.c\n", "mail_lib/c.py": ""},
         {"mail_lib/a.py": "import mail_lib.b\nimport shared.clean_text\n", "mail_lib/b.py": "import shared.clean_text\n"})],
    "common/visuals-missing": [
        ("dag-py", {"patternlint.toml": 'pattern = "dfa-dag"\n', "docs/visuals/plan.puml": "x"},
         {"patternlint.toml": 'pattern = "dfa-dag"\n', "docs/visuals/plan.puml": "x", "docs/visuals/plan.svg": "x"})],
    "common/visuals-old": [],           # needs dates, see test_pictures.py
    "cg/missing-main": [
        ("cg-py", {"main_gateway/main.py": None}, {"main_gateway/open_log.py": "def open_log():\n    pass\n"}), ("cg-rs", {"main_controller/main.rs": None}, {})],
    "cg/sub-no-main": [
        ("cg-py", {"sub_controllers/pages/main.py": None}, {"sub_controllers/pages/parts/cut_more.py": ""}), ("cg-rs", {"sub_gateways/pages/main.rs": None, "sub_gateways/pages/load_all.rs": ""}, {})],
    "cg/skip-level": [
        ("cg-py", more(CG_PY, "main_controller/main.py", "from sub_controllers.pages.cut_pages import cut_pages\n"), {}),
        ("cg-py", more(CG_PY, "main_gateway/main.py", "from sub_gateways.pages.read_all import read_all\n") | {"sub_gateways/pages/read_all.py": "def read_all(): pass\n"},
         {"sub_gateways/pages/read_all.py": "def read_all(): pass\n"} | more(CG_PY, "sub_gateways/pages/main.py", "from sub_gateways.pages.read_all import read_all\n")),
        ("cg-rs", {"main_controller/main.rs": "pub fn run() { crate::sub_controllers::pages::cut_pages::cut_pages(String::new()); }\n"}, {})],
    "cg/upward-import": [
        ("cg-py", {"sub_controllers/pages/cut_pages.py": "from main_controller.main import run\n"}, {"sub_controllers/pages/cut_pages.py": "from shared.clean_text import clean_text\n"}),
        ("cg-py", more(CG_PY, "sub_gateways/pages/main.py", "from main_gateway.main import open_data\n"), {}),
        ("cg-rs", {"sub_controllers/pages/cut_pages.rs": "use crate::main_controller::main::run;\n"}, {})],
    "cg/cross-group": [
        ("cg-py", more(CG_PY, "sub_controllers/pages/main.py", "from sub_controllers.mails.main import run as other\n"), more(CG_PY, "sub_controllers/pages/main.py", "from text_lib.wrap_lines import wrap_lines\n")),
        ("cg-rs", {"sub_controllers/mails/main.rs": "pub fn run() { super::super::pages::main::run(); }\n"}, {})],
    "cg/sub-crosses": [
        ("cg-py", more(CG_PY, "sub_controllers/pages/main.py", "from sub_gateways.pages.main import load\n"), {}),
        ("cg-py", more(CG_PY, "sub_controllers/pages/main.py", "from main_gateway.main import open_data\n"), {}),
        ("cg-py", more(CG_PY, "main_controller/main.py", "from sub_gateways.pages.main import load\n"), {}),
        ("cg-rs", {"sub_controllers/mails/main.rs": "use crate::sub_gateways::mails::main::load;\n"}, {}),
        ("cg-rs", {"main_controller/main.rs": "pub fn run() { crate::sub_gateways::pages::main::load(); }\n"}, {"main_controller/main.rs": "pub fn run() { crate::main_gateway::main::open_data(\"x\"); }\n"})],
    "cg/gateway-calls-controller": [
        ("cg-py", more(CG_PY, "sub_gateways/pages/main.py", "from sub_controllers.pages.cut_pages import cut_pages\n"), more(CG_PY, "sub_gateways/pages/main.py", "from shared.clean_text import clean_text\n")),
        ("cg-rs", {"main_gateway/main.rs": "use crate::main_controller::main::run;\n"}, {})],
    "cg/library-up": [
        ("cg-py", {"text_lib/wrap_lines.py": "from main_gateway.main import open_data\n"}, {"text_lib/wrap_lines.py": "from shared.clean_text import clean_text\n"}),
        ("cg-py", {"shared/clean_text.py": "from sub_controllers.pages.main import run\n"}, {"sub_controllers/__init__.py": "from sub_controllers.pages.main import run\n"}),
        ("cg-rs", {"text_lib/wrap.rs": "use crate::main_gateway::main::open_data;\n"}, {"text_lib/wrap.rs": "use std::fmt;\n"})],
    "cg/library-cross": [
        ("cg-py", {"text_lib/wrap_lines.py": "from layout_lib.place_boxes import place_boxes\n"}, {"text_lib/wrap_lines.py": "from text_lib.cut_line import cut_line\n", "text_lib/cut_line.py": "def cut_line(): pass\n"}),
        ("cg-rs", {"text_lib/wrap.rs": "use crate::layout_lib::place::a;\n", "layout_lib/place.rs": ""}, {"text_lib/wrap.rs": "use crate::text_lib::place::a;\n", "text_lib/place.rs": ""})],
    "cg/controller-acts": [
        ("cg-py", {"sub_controllers/pages/cut_pages.py": "def cut_pages(path):\n    path.write_text('x')\n"}, {"sub_controllers/pages/cut_pages.py": "def cut_pages(text):\n    return text.replace('a', 'b')\n"}),
        ("cg-rs", {"sub_controllers/pages/cut_pages.rs": 'pub fn cut_pages() { std::fs::write("a", "b").unwrap(); }\n'}, {"sub_controllers/pages/cut_pages.rs": 'pub fn cut_pages() { let a = "fs::write"; }\n'})],
    "cg/connection-outside-gateway": [
        ("cg-py", {"text_lib/wrap_lines.py": "import sqlite3\n"}, more(CG_PY, "main_gateway/main.py", "import sqlite3\n")),
        ("cg-py", {"sub_controllers/pages/cut_pages.py": "import data_sources.disk\n"}, more(CG_PY, "sub_gateways/pages/main.py", "import sqlite3\n")),
        ("cg-py", {"text_lib/wrap_lines.py": "import sqlite3\n"}, {"text_lib/wrap_lines.py": "from typing import TYPE_CHECKING\nif TYPE_CHECKING:\n    import sqlite3\n"}),
        ("cg-rs", {"text_lib/wrap.rs": "use rusqlite::Connection;\n"}, {"text_lib/wrap.rs": "use rusqlite_like::Connection;\n"})],
    "cg/entry-name": [
        ("cg-py", FORMS | swap(FORMS, "sub_controllers/forms/main.py", "def run", "def start"), FORMS)],
    "cg/core-to-core": [
        ("cg-py", {"sub_controllers/pages/cut_pages.py": "from sub_gateways.pages.main import load\n"}, {}),
        ("cg-rs", {"sub_controllers/pages/cut_pages.rs": "use crate::sub_gateways::pages::main::load;\n"}, {})],
    "dag/missing-file": [
        ("dag-py", {"machine/job.py": None}, {}), ("dag-rs", {"machine/gate.rs": None}, {}), ("dag-ts", {"machine/job.ts": None}, {})],
    "dag/unknown-place": [
        ("dag-py", {"tools/build_all.py": ""}, {"clients/build_all.py": ""}), ("dag-rs", {"shared/text.rs": ""}, {"shared/nodes/cut_text.rs": ""}),
        ("dag-py", {"notes.py": ""}, {"tests/notes.py": ""})],
    "dag/deep-folder": [
        ("dag-py", {R + "parts/check_more.py": ""}, {"adapters/ai/parts/ask_more.py": ""}), ("dag-rs", {R + "parts/check_more.rs": ""}, {})],
    "dag/state-no-pipeline": [
        ("dag-py", {SEND + n: None for n in ("flow.py", "pre.py", "post.py")}, {}),
        ("dag-rs", {SEND + n: None for n in ("mod.rs", "pre.rs", "post.rs")}, {}),
        ("dag-py", swap(DAG_PY, "machine/state.py", "    Done", "    Waiting = auto()\n    Done"),
         swap(DAG_PY, "machine/state.py", "    Done", "    Waiting = auto()\n    Done") | {"patternlint.toml": DAG_PY["patternlint.toml"] + '[dfa-dag]\nparked = ["Waiting"]\n'})],
    "dag/pipeline-no-state": [
        ("dag-py", {"pipelines/editing/pre.py": ""}, {}), ("dag-rs", {"pipelines/editing/pre.rs": ""}, {})],
    "dag/pipeline-parts": [
        ("dag-py", {SEND + "post.py": None}, {}), ("dag-rs", {SEND + "pre.rs": None}, {}), ("dag-ts", {R + "pre.ts": None}, {})],
    "dag/state-name": [
        ("dag-py", swap(DAG_PY, "machine/state.py", "Sending", "Send"), swap(DAG_PY, "machine/state.py", "Sending", "SendingMail")),
        ("dag-rs", swap(DAG_RS, "machine/state.rs", "Sending", "Send"), {})],
    "dag/node-verb": [
        ("dag-py", {R + "author.py": "def author(): pass\n"}, {}), ("dag-rs", {R + "author_check.rs": "pub fn author_check() {}\n"}, {}),
        ("dag-ts", {R + "author.ts": "export function author() {}\n"}, {}), ("dag-py", {"shared/effects/message.py": ""}, {"shared/effects/publish_page.py": ""})],
    "dag/node-function": [
        ("dag-py", {R + "check_author.py": "def check(event):\n    return 1\n"}, {R + "check_author.py": "async def check_author(event):\n    return 1\n"}),
        ("dag-rs", {R + "check_author.rs": "pub fn check() {}\n"}, {R + "check_author.rs": "pub async fn check_author<'a, F: Fn(u8) -> u8>(f: F) -> [u8; 4] { f(1) }\n"}),
        ("dag-ts", {R + "check-author.ts": "export class CheckAuthor {}\n"}, {R + "check-author.ts": "export const checkAuthor = async (event: string) => event;\n"})],
    "dag/flow-cycle": [
        ("dag-py", swap(DAG_PY, R + "flow.py", "    return", "    author = check_author(status)\n    status = load_status(author, ports.read)\n    return"), swap(DAG_PY, R + "flow.py", "(event, ports.read)", "(author, ports.read)")),
        ("dag-rs", swap(DAG_RS, R + "mod.rs", "    post::", "    let event = pre::pre(&author);\n    let author = check_author::check_author(&event);\n    post::"), {}),
        ("dag-ts", swap(DAG_TS, R + "flow.ts", "  return", "  const again = pre(author)\n  const last = checkAuthor(again)\n  return"), {})],
    "dag/flow-decides": [
        ("dag-py", swap(DAG_PY, R + "flow.py", "    author =", "    if event:\n        return job\n    author ="),
         swap(DAG_PY, R + "flow.py", "    author = check_author(event)", "    try:\n        author = check_author(event)\n    except ValueError:\n        author = None")),
        ("dag-rs", swap(DAG_RS, R + "mod.rs", "    post::", "    for x in 0..3 {}\n    post::"),
         more(DAG_RS, R + "mod.rs", "", "\nstruct A;\nimpl From<u8> for A { fn from(x: u8) -> A { A } }\nfn call<F>(f: F) where F: for<'a> Fn(&'a str) { f(\"if\") }\n")),
        ("dag-ts", swap(DAG_TS, R + "flow.ts", "  return", "  if (author) { }\n  return"), swap(DAG_TS, R + "flow.ts", "pre(job)", "pre(job.text.match(/if (x)/))")),
        ("dag-py", swap(DAG_PY, R + "flow.py", "    return post.post(job, author, status)", "    return again(job, author, status)\n\n\ndef again(job, author, status):\n    again(job, author, status)\n    return post.post(job, author, status)"), {})],
    "dag/node-not-wired": [
        ("dag-py", {R + "check_more.py": "def check_more(): pass\n"}, {}), ("dag-rs", {R + "check_more.rs": "pub fn check_more() {}\n"}, {}),
        ("dag-ts", {R + "check-more.ts": "export function checkMore() {}\n"}, {})],
    "dag/node-not-reaching-post": [
        ("dag-py", swap(DAG_PY, R + "flow.py", "post(job, author, status)", "post(job, author)"), {}),
        ("dag-py", swap(DAG_PY, R + "flow.py", "post(job, author, status)", "post(job, author, 'status', status=None)"), swap(DAG_PY, R + "flow.py", "post(job, author, status)", "post(job, author, state=status)")),
        ("dag-rs", swap(DAG_RS, R + "mod.rs", "author, status)", "author, true)"), swap(DAG_RS, R + "mod.rs", "author, status)", "author, Kind { status })")),
        ("dag-ts", swap(DAG_TS, R + "flow.ts", "post(job, author)", "post(job, 'author')"), swap(DAG_TS, R + "flow.ts", "post(job, author)", "post(job, `by ${author}`)"))],
    "dag/node-calls-node": [
        ("dag-py", more(DAG_PY, R + "load_status.py", "from .check_author import check_author\n"), more(DAG_PY, R + "load_status.py", "from machine.job import Job\n")),
        ("dag-rs", more(DAG_RS, R + "load_status.rs", "use super::check_author::check_author;\n"),
         more(DAG_RS, R + "load_status.rs", "", "\n#[cfg(test)]\nmod tests {\n    use super::*;\n    use super::super::check_author;\n    fn t() { println!(\"x\"); }\n}\n")),
        ("dag-ts", more(DAG_TS, R + "check-author.ts", 'import { pre } from "./pre";\n'), {})],
    "dag/wrong-import": [
        ("dag-py", more(DAG_PY, R + "check_author.py", "from pipelines.sending.pre import pre\n"), more(DAG_PY, R + "check_author.py", "import machine.job\n")),
        ("dag-rs", more(DAG_RS, R + "check_author.rs", "use crate::pipelines::sending;\n"), more(DAG_RS, R + "check_author.rs", "use crate::machine::job::Job;\n")),
        ("dag-py", {"main.py": DAG_PY["main.py"], "adapters/disk.py": "", R + "pre.py": "import adapters.disk\ndef pre(job): return 1\n"}, more(DAG_PY, "main.py", "import adapters.disk\n") | {"adapters/disk.py": ""}),
        # a mediator between adapters is for main and adapters; from a flow or post it would go around the ports
        ("dag-py", MAIL | more(DAG_PY, SEND + "post.py", VIA), MAIL | more(DAG_PY, "main.py", VIA)),
        ("dag-py", MAIL | more(DAG_PY, SEND + "flow.py", VIA), MAIL | {"adapters/mail/outbox.py": VIA}),
        ("dag-rs", MAIL_RS | more(DAG_RS, SEND + "post.rs", VIA_RS), MAIL_RS | more(DAG_RS, "main.rs", VIA_RS)),
        # a mediator between nodes or effects is for a flow or post
        ("dag-py", TOPIC | {"mediators/page_fit_mediator.py": WHY + MEDIATOR} | more(DAG_PY, "main.py", "import mediators.page_fit_mediator\n"),
         TOPIC | {"mediators/page_fit_mediator.py": WHY + MEDIATOR} | more(DAG_PY, SEND + "post.py", "import mediators.page_fit_mediator\n"))],
    "dag/state-loop": [
        ("dag-py", {R + "check_author.py": "def check_author(state):\n    while state != 'Done':\n        state = 'Done'\n"}, {R + "check_author.py": "def check_author(n):\n    while n:\n        n -= 1\n"}),
        ("dag-rs", {R + "check_author.rs": "pub fn check_author() { while state != 1 { } }\n"}, {})],
    "dag/transition-outside-gate": [
        ("dag-py", {R + "check_author.py": "from machine.state import State\n\n\ndef check_author(e):\n    return State.Sending\n"}, {R + "check_author.py": "from machine.state import Outcome\n\n\ndef check_author(e):\n    return Outcome.Ready\n"}),
        ("dag-rs", {R + "check_author.rs": "pub fn check_author() -> State { State::Sending }\n"}, {R + "check_author.rs": "pub fn check_author() -> Kind { Kind::Sending } // State::Sending\n"})],
    "dag/state-not-in-table": [
        ("dag-py", swap(DAG_PY, "machine/pipelines.py", ", State.Sending: sending", ""), {}),
        ("dag-rs", swap(DAG_RS, "machine/pipelines.rs", "State::Sending =>", "State::Receiving =>"), {})],
    "dag/state-wrong-pipeline": [
        ("dag-py", swap(DAG_PY, "machine/pipelines.py", "State.Sending: sending", "State.Sending: receiving"), {}),
        ("dag-py", more(DAG_PY, "machine/pipelines.py", "from pipelines.sending.flow import sending as send_it\n") | swap(DAG_PY, "machine/pipelines.py", "State.Sending: sending", "State.Sending: send_it"), {}),
        ("dag-ts", swap(DAG_TS, "machine/pipelines.ts", "[State.Receiving]: receiving", "[State.Receiving]: receiveIt"), {}),
        ("dag-rs", swap(DAG_RS, "machine/pipelines.rs", "State::Sending => sending::sending(job)", "State::Sending => receiving::receiving(job)"),
         swap(DAG_RS, "machine/pipelines.rs", "State::Sending => sending::sending(job)", "State::Sending => { sending::sending(job) }"))],
    "dag/main-knows-pipeline": [
        ("dag-py", more(DAG_PY, "main.py", "from pipelines.sending.flow import sending\n"), more(DAG_PY, "main.py", "from machine import pipelines\n")),
        ("dag-py", more(DAG_PY, "main.py", "from pipelines.sending.pre import pre\n"), {}),
        # Rust has to declare its folders in main.rs; that is not a call
        ("dag-rs", more(DAG_RS, "main.rs", "", "\nuse crate::pipelines::sending;\n"), {}),
        ("dag-ts", more(DAG_TS, "main.ts", 'import { receiving } from "./pipelines/receiving/flow";\n'), {})],
    "dag/state-not-in-gate": [
        ("dag-py", {"machine/gate.py": "\n".join(line for line in GATE_PY.split("\n") if "(State.Sending" not in line)}, {}),
        ("dag-rs", {"machine/gate.rs": "\n".join(line for line in GATE_RS.split("\n") if "(State::Sending" not in line)}, {})],
    "dag/state-unreachable": [
        ("dag-py", swap(DAG_PY, "machine/gate.py", "Outcome.Ready): State.Sending", "Outcome.Ready): State.Done"), {}),
        ("dag-rs", swap(DAG_RS, "machine/gate.rs", "(State::Receiving, _) => State::Sending", "(State::Receiving, _) => State::Done"), {}),
        # the start is what main says, not what is written first
        ("dag-py", swap(DAG_PY, "main.py", "state = State.Receiving", "state = State.Sending"), swap(DAG_PY, "machine/state.py", "    Receiving = auto()\n    Sending = auto()\n", "    Sending = auto()\n    Receiving = auto()\n"))],
    "dag/state-dead-end": [
        ("dag-py", swap(DAG_PY, "machine/gate.py", "Outcome.Sent): State.Done", "Outcome.Sent): State.Receiving"), {}),
        ("dag-rs", swap(DAG_RS, "machine/gate.rs", "Outcome::Ready) => State::Done", "Outcome::Ready) => State::Receiving"), {})],
    "dag/state-shortcut": [
        ("dag-py", gate(*FLOW, "Receiving SigningIn"), gate(*FLOW)),
        # early to the state that ends it, and back to an earlier state
        ("dag-py", gate(*FLOW, "Connecting Identifying"), gate(*FLOW, "Connecting Answering", "SigningIn Receiving", "Identifying Receiving")),
        # an exit that most states share
        ("dag-py", gate(*FLOW, "Receiving Identifying", "Connecting Identifying"),
         gate(*FLOW, *(f"{s} Failing" for s in ("Receiving", "Connecting", "SigningIn", "Identifying")), "Failing Closing", "Closing Answering")),
        ("dag-rs", {"machine/state.rs": "pub enum State {\n    Receiving,\n    Connecting,\n    SigningIn,\n    Identifying,\n    Done,\n}\n\npub enum Outcome { X, Y }\n",
                    "machine/gate.rs": "use crate::machine::state::{Outcome, State};\n\npub fn next_state(state: State, outcome: Outcome) -> State {\n    match (state, outcome) {\n"
                    "        (State::Receiving, Outcome::X) => State::Connecting,\n        (State::Receiving, Outcome::Y) => State::SigningIn,\n        (State::Connecting, _) => State::SigningIn,\n"
                    "        (State::SigningIn, _) => State::Identifying,\n        (State::Identifying, _) => State::Done,\n        (State::Done, _) => State::Done,\n    }\n}\n"}, {})],
    "uml/triangle": [
        # Done is the end, so the state before it may be reached early, the same as in code
        ("dag-py", plan(*STATES[:4], "Identifying --> Answering", "Answering --> Done", "Done --> [*]", "Connecting --> Identifying"),
         plan(*STATES[:4], "Identifying --> Answering", "Answering --> Done", "Done --> [*]", "Connecting --> Answering")),
        ("dag-py", plan(*STATES, "Receiving --> SigningIn : SignIn"), plan(*STATES, "Receiving --> [*]", "SigningIn --> Receiving")),
        ("cg-py", plan("[a] --> [b]", "[b] -down-> [c]", "[c] <-- [a]"), plan("[a] --> [b]", "[b] -down-> [c]", "[d] --> [c]")),
        ("dag-py", plan("component main", "main --> shared", "main --> x", "x --> y", "main --> y"), plan("component main", "main --> shared", "main --> x", "x --> shared")),
        # the steps of a pipeline hand data on, so a step may use what came two steps before
        ("dag-py", plan("[pre] --> [load]", "[load] --> [cut]", "[pre] --> [cut]"), plan("[pre] --> [load]", "[load] --> [post]", "[pre] --> [post]")),
        ("dag-ts", plan("flowchart LR", 'A["one (1)"] -->|yes| B(two) --> C{three}', "A -- no --> C", name="docs/visuals/plan.mmd"),
         plan("flowchart LR", "%% A --> C", "A --> B & D --> C;", name="docs/visuals/plan.mmd")),
        ("dag-ts", plan("stateDiagram-v2", *STATES, "Receiving --> SigningIn", name="docs/visuals/plan.mmd"), plan("stateDiagram-v2", *STATES, name="docs/visuals/plan.mmd"))],
    "uml/many-to-many": [
        ("dag-py", plan("[a] --> [x]", "[a] --> [y]", "[b] --> [x]", "[b] --> [y]"), plan("[a] --> [x]", "[a] --> [y]", "[b] --> [y]"))],
    "uml/cycle": [
        ("dag-py", plan("[a] --> [b]", "[b] --> [a]"), plan(*STATES, "SigningIn --> Receiving")),
        ("dag-py", plan("[pre] --> [cut]", "[cut] --> [cut]", "[cut] --> [post]"), plan("[pre] --> [cut]", "[cut] --> [post]"))],
    "uml/unreachable": [
        ("dag-py", plan(*STATES, "Waiting --> Identifying"), plan(*STATES)),
        ("dag-py", plan(*STATES, "state Waiting"), plan(*STATES, 'state "Signs in" as SigningIn'))],
    "uml/dead-end": [
        ("dag-py", plan(*STATES, "Receiving --> Waiting", "Waiting --> Asking", "Asking --> Waiting"), plan(*STATES, "Receiving --> Waiting"))],
    "uml/not-checked": [
        ("dag-py", plan("Ana -> Ben : hello"), plan("[Ana] -> [Ben] : hello")),
        ("dag-py", plan("participant Ana", "Ana -> Ben"), {}),
        ("dag-py", {PLAN: "just text"}, plan(*STATES, "note left of Receiving : a --> b", "note right", "x ==> y", "end note", "' a => b")),
        ("dag-py", plan(*STATES, "Receiving ==> Identifying ==> x"), {}),
        ("dag-ts", plan("sequenceDiagram", "A->>B: x", name="docs/visuals/plan.mmd"), plan("graph TD", "A --> B", name="docs/visuals/plan.mmd")),
        ("dag-ts", plan("flowchart LR", "A --> B", "A ~~> C", name="docs/visuals/plan.mmd"), {})],
    "uml/image-differs": [
        ("dag-py", plan(*STATES) | {"docs/visuals/plan.svg": "<svg><text>Receiving</text><text>Connecting</text></svg>"},
         plan("[a & b] --> [c d]") | {"docs/visuals/plan.svg": "<svg><g><text>a &amp; b</text><text>c</text><text><tspan>d</tspan></text></g></svg>"})],
    "dag/catch-all": [
        ("dag-py", more(DAG_PY, "machine/gate.py", "", "\n\ndef other(state):\n    match state:\n        case State.Done:\n            return 1\n        case _:\n            return 2\n"),
         more(DAG_PY, "main.py", "", "\n\ndef setup(provider):\n    match provider:\n        case 'claude':\n            return 1\n        case _:\n            return 2\n")),
        ("dag-rs", swap(DAG_RS, "machine/gate.rs", "(State::Done, _)", "_"),
         more(DAG_RS, "main.rs", "", "\nfn setup(provider: &str) -> u8 { match provider { \"claude\" => 1, _ => 2 } }\n")),
        ("dag-rs", swap(DAG_RS, "machine/gate.rs", "(State::Done, _)", "(state, outcome)"), {}),
        ("dag-ts", more(DAG_TS, "machine/gate.ts", "", "\nfunction f(state) { switch (state) { case State.Done: return 1; default: return 2; } }\n"), {})],
    "dag/effect-outside-post": [
        ("dag-py", {R + "check_author.py": "import subprocess as sp\n\n\ndef check_author(event):\n    sp.run(['x'])\n"}, {R + "check_author.py": "def check_author(event):\n    log = {}\n    log.update(a=1)\n    return event.replace('print(1)', '')\n"}),
        ("dag-rs", {R + "check_author.rs": 'pub fn check_author() { println!("x"); }\n'}, {R + "check_author.rs": 'pub fn check_author() -> &\'static str { r#"println!("x")"# } /* a /* b */ println!("x") */\n'}),
        ("dag-ts", {R + "check-author.ts": "export function checkAuthor(e) { console.log(e); }\n"}, {R + "check-author.ts": "export function checkAuthor(e) { return /console.log\"/.exec(e); }\n"})],
    "dag/write-port-outside-post": [
        ("dag-py", {R + "check_author.py": "from ports.write import WritePort\n\n\ndef check_author(event): pass\n"}, {R + "check_author.py": "from ports.read import ReadPort\n\n\ndef check_author(event): pass\n"}),
        ("dag-py", swap(DAG_PY, R + "flow.py", "ports.read", "ports.write"), swap(DAG_PY, SEND + "flow.py", "post.post(job, text, ports.write)", "post.post(\n        job,\n        text,\n        ports.write,\n    )")),
        ("dag-py", swap(DAG_PY, R + "flow.py", "ports.read", "ports"), {}),
        ("dag-rs", {R + "check_author.rs": "use crate::ports::write::WritePort;\npub fn check_author() {}\n"}, {R + "check_author.rs": "use crate::ports::read::ReadPort;\npub fn check_author() {}\n"}),
        ("dag-rs", swap(DAG_RS, R + "mod.rs", "&ports.read", "&ports.write"), swap(DAG_RS, SEND + "mod.rs", "(job, text, &ports.write)", "(\n        job,\n        text,\n        &ports.write,\n    )"))],
    "dag/job-changed": [
        ("dag-py", {R + "pre.py": "def pre(job):\n    job.items.append(1)\n"}, {R + "pre.py": "def pre(job):\n    items = list(job.items)\n    items.append(1)\n    return items\n"}),
        ("dag-py", {R + "pre.py": "def pre(job):\n    job.a, x = 1, 2\n"}, {R + "pre.py": "def pre(job):\n    return job.a == 1\n"}),
        ("dag-rs", {R + "pre.rs": "pub fn pre<'a>(job: &'a mut Job) {}\n"}, {R + "pre.rs": "pub fn pre(job: &Job) -> bool { job.text == job.name }\n"}),
        ("dag-ts", {R + "pre.ts": "export function pre(job) { job.text = 'x'; }\n"}, {R + "pre.ts": "export function pre(job) { return job.text === 'x'; }\n"})],
    "dag/vendor-outside-adapter": [
        ("dag-py", {R + "check_author.py": "from discord import Client\n\n\ndef check_author(event): pass\n"}, {"adapters/discord_bot.py": "from discord import Client\n"}),
        ("dag-rs", {R + "check_author.rs": "pub fn check_author() { reqwest::blocking::get(1); }\n"}, more(DAG_RS, "main.rs", "use std::process::ExitCode;\n")),
        ("dag-ts", {R + "check-author.ts": 'import x from "mongodb/lib";\nexport function checkAuthor() {}\n'}, {"adapters/db.ts": 'import x from "mongodb";\n'})],
    "dag/post-no-log": [
        ("dag-py", {"shared/effects/send_message.py": "# the logic\ndef send_message(write, text):\n    write.send(text)\n"}, {}),
        ("dag-rs", {"shared/effects/send_message.rs": "pub fn send_message() {}\n"}, {})],
    "dag/parallel-unsafe": [
        ("dag-py", swap(DAG_PY, R + "flow.py", "    author = check_author(event)", "    with ThreadPoolExecutor() as pool:\n        author = pool.submit(check_author, event).result()"),
         SAFE_PY | {R + "flow.py": SAFE_PY[R + "flow.py"].replace("    author = check_author(event)", "    with ThreadPoolExecutor() as pool:\n        author = pool.submit(check_author, event).result()")}),
        ("dag-rs", swap(DAG_RS, R + "mod.rs", "check_author::check_author(&event)", "thread::spawn(move || check_author::check_author(&event)).join()"),
         SAFE_RS | {R + "mod.rs": SAFE_RS[R + "mod.rs"].replace("check_author::check_author(&event)", "thread::spawn(move || check_author::check_author(&event)).join()")})],
    "dag/mediator-name": [
        ("dag-py", TOPIC | {"mediators/page_fit.py": WHY + MEDIATOR}, TOPIC | {"mediators/page_fit_mediator.py": WHY + MEDIATOR}),
        ("dag-rs", TOPIC_RS | {"adapters/page_mediator.rs": ""}, TOPIC_RS | {"mediators/page_fit_mediator.rs": WHY_RS + MEDIATOR_RS})],
    "dag/mediator-sides": [
        ("dag-py", TOPIC | {"mediators/page_fit_mediator.py": WHY + "from shared.nodes.fit_text import fit_text\n"}, TOPIC | {"mediators/page_fit_mediator.py": WHY + MEDIATOR}),
        ("dag-rs", TOPIC_RS | {"mediators/page_fit_mediator.rs": WHY_RS + "use crate::shared::nodes::fit_text::fit_text;\n"}, TOPIC_RS | {"mediators/page_fit_mediator.rs": WHY_RS + MEDIATOR_RS})],
    "dag/mediator-no-reason": [
        ("dag-py", TOPIC | {"mediators/page_fit_mediator.py": MEDIATOR}, TOPIC | {"mediators/page_fit_mediator.py": WHY + MEDIATOR}),
        ("dag-py", TOPIC | {"mediators/page_fit_mediator.py": "# direct: a <-> b:\n" + MEDIATOR}, TOPIC | {"mediators/page_fit_mediator.py": "#\n" * 9 + WHY + MEDIATOR}),
        ("dag-py", TOPIC | {"mediators/page_fit_mediator.py": "#\n" * 10 + WHY + MEDIATOR}, TOPIC | {"mediators/page_fit_mediator.py": WHY + MEDIATOR}),
        ("dag-rs", TOPIC_RS | {"mediators/page_fit_mediator.rs": "/* direct: a <-> b: */\n" + MEDIATOR_RS}, TOPIC_RS | {"mediators/page_fit_mediator.rs": WHY_RS + MEDIATOR_RS})],
    "dag/side-knows-side": [
        ("dag-py", TOPIC | {"shared/nodes/fit_text.py": "import shared.nodes.cut_image\n", "mediators/page_fit_mediator.py": WHY + MEDIATOR}, TOPIC | {"mediators/page_fit_mediator.py": WHY + MEDIATOR}),
        ("dag-rs", TOPIC_RS | {"shared/nodes/fit_text.rs": "use super::cut_image::cut_image;\n", "mediators/page_fit_mediator.rs": WHY_RS + MEDIATOR_RS}, TOPIC_RS | {"mediators/page_fit_mediator.rs": WHY_RS + MEDIATOR_RS})],
}


class Rules(unittest.TestCase):
    def test_a_mediator_around_the_ports_says_so(self):
        found = [f["message"] for f in findings(DAG_PY | MAIL | more(DAG_PY, SEND + "post.py", VIA)) if f["rule"] == "dag/wrong-import"]
        self.assertEqual(len(found), 1)
        self.assertIn("around the ports", found[0])

    def test_path_line_in_a_mod_file_of_a_subfolder(self):
        name = "shared/nodes/cut_text.threadsafe.rs"
        files = {name: "pub fn cut_text() {}\n", "shared/nodes/mod.rs": '#[path = "cut_text.threadsafe.rs"]\npub mod cut_text;\n', "shared/mod.rs": "pub mod nodes;\n"}
        self.assertNotIn("common/rust-path", {f["rule"] for f in findings(DAG_RS | files)})
        self.assertIn("common/rust-path", {f["rule"] for f in findings(DAG_RS | files | {"shared/nodes/mod.rs": "pub mod cut_text;\n"})})

    def test_a_triangle_names_the_line_and_the_way_round(self):
        code = [f for f in findings(DAG_PY | gate(*FLOW, "Receiving SigningIn")) if f["rule"] == "dag/state-shortcut"]
        self.assertEqual([(f["path"], f["line"]) for f in code], [("machine/gate.py", 9)])
        self.assertIn("Receiving goes straight to SigningIn, but Connecting already leads there", code[0]["message"])
        drawn = [f for f in findings(DAG_PY | plan(*STATES, "Receiving --> SigningIn")) if f["rule"] == "uml/triangle"]
        self.assertEqual([(f["path"], f["line"]) for f in drawn], [(PLAN, 7)])

    def test_every_rule_has_a_test(self):
        _, out, _ = run("rules")
        self.assertEqual({line.split()[0] for line in out.splitlines()}, set(CASES))
        self.assertEqual([rule for rule, cases in CASES.items() if not cases], ["common/visuals-old"])

    def test_clean_projects(self):
        for name, base in BASES.items():
            with self.subTest(name):
                self.assertEqual([f for f in findings(base) if f["severity"] != "hint"], [])

    def test_each_rule(self):
        for rule, cases in CASES.items():
            for number, (base, bad, good, *where) in enumerate(cases):
                seen = lambda files: {f["rule"] for f in findings(files) if not where or where[0] in f["path"]}
                with self.subTest(rule, base=base, number=number):
                    self.assertIn(rule, seen(BASES[base] | bad))
                    self.assertNotIn(rule, seen(BASES[base] | good))

    def test_the_linter_and_the_examples_pass(self):
        for folder in (ROOT, ROOT / "examples/discord_rust", ROOT / "examples/controller_gateway_python"):
            with self.subTest(folder.name):
                code, out, _ = run("check", folder, "--no-draw")
                errors = [line for line in out.splitlines() if ": error " in line and "common/visuals-" not in line]
                self.assertEqual(errors, [])


if __name__ == "__main__":
    unittest.main()
