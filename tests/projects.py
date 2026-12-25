"""Small clean projects for the tests, and the helpers that write and check them in temp folders."""
import contextlib
import io
import json
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))
sys.dont_write_bytecode = True

import main as patternlint  # noqa: E402

QUIET = '[severity]\n"common/visuals-missing" = "off"\n"common/visuals-old" = "off"\n'
DAG_TOML = f'pattern = "dfa-dag"\n{QUIET}'
CG_TOML = f'pattern = "controller-gateway"\n{QUIET}'

DAG_PY = {
    "patternlint.toml": DAG_TOML,
    "main.py": """
from machine import gate, pipelines
from machine.state import State


def main(job, ports):
    state = State.Receiving
    while state is not State.Done:
        job, outcome = pipelines.run(state, job, ports)
        state = gate.next_state(state, outcome)
""",
    "machine/pipelines.py": """
from machine.state import State
from pipelines.receiving.flow import receiving
from pipelines.sending.flow import sending

PIPELINES = {State.Receiving: receiving, State.Sending: sending}


def run(state, job, ports):
    return PIPELINES[state](job, ports)
""",
    "machine/state.py": """
from enum import Enum, auto


class State(Enum):
    Receiving = auto()
    Sending = auto()
    Done = auto()


class Outcome(Enum):
    Ready = auto()
    Sent = auto()
    Retry = auto()
""",
    "machine/gate.py": """
from machine.state import Outcome, State

NEXT = {
    (State.Receiving, Outcome.Ready): State.Sending,
    (State.Sending, Outcome.Retry): State.Sending,
    (State.Sending, Outcome.Sent): State.Done,
}


def next_state(state, outcome):
    return NEXT[state, outcome]
""",
    "machine/job.py": "class Job:\n    text = ''\n",
    "ports/read.py": "class ReadPort:\n    pass\n",
    "ports/write.py": "class WritePort:\n    pass\n",
    "shared/effects/send_message.py": "def send_message(write, text):\n    write.log(text)\n    write.send(text)\n",
    "pipelines/receiving/flow.py": """
from pipelines.receiving import post, pre
from pipelines.receiving.check_author import check_author
from pipelines.receiving.load_status import load_status


def receiving(job, ports):
    event = pre.pre(job)
    author = check_author(event)
    status = load_status(event, ports.read)
    return post.post(job, author, status)
""",
    "pipelines/receiving/pre.py": "def pre(job):\n    return job.text\n",
    "pipelines/receiving/check_author.py": "def check_author(event):\n    return bool(event)\n",
    "pipelines/receiving/load_status.py": "from ports.read import ReadPort\n\n\ndef load_status(event, read: ReadPort):\n    return read.status(event)\n",
    "pipelines/receiving/post.py": "from machine.state import Outcome\n\n\ndef post(job, author, status):\n    return job, Outcome.Ready\n",
    "pipelines/sending/flow.py": """
from pipelines.sending import post, pre


def sending(job, ports):
    text = pre.pre(job)
    return post.post(job, text, ports.write)
""",
    "pipelines/sending/pre.py": "def pre(job):\n    return job.text\n",
    "pipelines/sending/post.py": """
from machine.state import Outcome
from shared.effects.send_message import send_message


def post(job, text, write):
    send_message(write, text)
    return job, Outcome.Sent
""",
}

DAG_RS = {
    "patternlint.toml": DAG_TOML,
    "main.rs": """
mod machine { pub mod gate; pub mod job; pub mod pipelines; pub mod state; }
mod ports { pub mod read; pub mod write; }
mod shared { pub mod effects { pub mod send_message; } }
mod pipelines { pub mod receiving; pub mod sending; }

use machine::{gate, job::Job, pipelines::run, state::State};

fn main() {
    let (mut job, mut state) = (Job::default(), State::Receiving);
    while state != State::Done {
        let (next, outcome) = run(state, job);
        job = next;
        state = gate::next_state(state, outcome);
    }
}
""",
    "machine/pipelines.rs": """
use crate::machine::{job::Job, state::{Outcome, State}};
use crate::pipelines::{receiving, sending};

pub fn run(state: State, job: Job) -> (Job, Outcome) {
    match state {
        State::Receiving => receiving::receiving(job),
        State::Sending => sending::sending(job),
        State::Done => unreachable!("the loop stops before this"),
    }
}
""",
    "machine/state.rs": "#[derive(Clone, Copy, PartialEq)]\npub enum State {\n    /// first\n    Receiving,\n    Sending,\n    Done,\n}\n"
                        "\npub enum Outcome { Ready, Sent, Retry(u8) }\n",
    "machine/gate.rs": """
use crate::machine::state::{Outcome, State};

pub fn next_state(state: State, outcome: Outcome) -> State {
    match (state, outcome) {
        (State::Receiving, _) => State::Sending,
        (State::Sending, Outcome::Retry(_)) => State::Sending,
        (State::Sending, Outcome::Sent | Outcome::Ready) => State::Done,
        (State::Done, _) => State::Done,
    }
}
""",
    "machine/job.rs": "#[derive(Default)]\npub struct Job { pub text: String }\n",
    "ports/read.rs": "pub trait ReadPort { fn status(&self) -> bool; }\n",
    "ports/write.rs": "pub trait WritePort { fn send(&self, text: &str); }\n",
    "shared/effects/send_message.rs": "use crate::ports::write::WritePort;\n\npub fn send_message(write: &dyn WritePort, text: &str) {\n    write.log(text);\n    write.send(text);\n}\n",
    "pipelines/receiving/mod.rs": """
mod check_author;
mod load_status;
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};

pub fn receiving(job: Job, ports: &Ports) -> (Job, Outcome) {
    let event = pre::pre(&job);
    let author = check_author::check_author(&event);
    let status = load_status::load_status(&event, &ports.read);
    post::post(job, author, status)
}
""",
    "pipelines/receiving/pre.rs": "use crate::machine::job::Job;\n\npub fn pre(job: &Job) -> String {\n    job.text.clone()\n}\n",
    "pipelines/receiving/check_author.rs": "pub fn check_author(event: &str) -> bool {\n    !event.is_empty()\n}\n",
    "pipelines/receiving/load_status.rs": "use crate::ports::read::ReadPort;\n\npub fn load_status(event: &str, read: &dyn ReadPort) -> bool {\n    read.status()\n}\n",
    "pipelines/receiving/post.rs": "use crate::machine::{job::Job, state::Outcome};\n\npub fn post(job: Job, author: bool, status: bool) -> (Job, Outcome) {\n    (job, Outcome::Ready)\n}\n",
    "pipelines/sending/mod.rs": """
mod post;
mod pre;

use crate::machine::{job::Job, state::Outcome};

pub fn sending(job: Job, ports: &Ports) -> (Job, Outcome) {
    let text = pre::pre(&job);
    post::post(job, text, &ports.write)
}
""",
    "pipelines/sending/pre.rs": "use crate::machine::job::Job;\n\npub fn pre(job: &Job) -> String {\n    job.text.clone()\n}\n",
    "pipelines/sending/post.rs": """
use crate::machine::{job::Job, state::Outcome};
use crate::ports::write::WritePort;
use crate::shared::effects::send_message::send_message;

pub fn post(job: Job, text: String, write: &dyn WritePort) -> (Job, Outcome) {
    send_message(write, &text);
    (job, Outcome::Sent)
}
""",
}

DAG_TS = {
    "patternlint.toml": DAG_TOML,
    "main.ts": """
import { State } from "./machine/state";
import { nextState } from "./machine/gate";
import { run } from "./machine/pipelines";

export async function main(job, ports) {
  let state = State.Receiving;
  while (state !== State.Done) {
    const [next, outcome] = await run(state, job, ports);
    job = next;
    state = nextState(state, outcome);
  }
}
""",
    "machine/pipelines.ts": """
import { State } from "./state";
import { receiving } from "../pipelines/receiving/flow";

const PIPELINES = { [State.Receiving]: receiving };

export const run = (state, job, ports) => PIPELINES[state](job, ports);
""",
    "machine/state.ts": 'export enum State {\n  Receiving = "Receiving",\n  Done = "Done",\n}\nexport enum Outcome { Ready }\n',
    "machine/gate.ts": """
import { Outcome, State } from "./state";

const NEXT = {
  [State.Receiving]: { [Outcome.Ready]: State.Done },
};

export function nextState(state: State, outcome: Outcome): State {
  return NEXT[state][outcome];
}
""",
    "machine/job.ts": "export interface Job { text: string }\n",
    "pipelines/receiving/flow.ts": """
import { pre } from "./pre"
import { checkAuthor } from "./check-author"
import { post } from "./post"

export async function receiving(job: Job, ports: Ports): Promise<{ job: Job }> {
  const event = pre(job)
  const author = await checkAuthor(event)
  return post(job, author)
}
""",
    "pipelines/receiving/pre.ts": "export const pre = (job: Job): string => job.text;\n",
    "pipelines/receiving/check-author.ts": "export async function checkAuthor(event: string) {\n  return event !== '';\n}\n",
    "pipelines/receiving/post.ts": 'import { Outcome } from "../../machine/state";\n\nexport function post(job: Job, author: boolean) {\n  return [job, Outcome.Ready];\n}\n',
}


def controller(group: str) -> dict[str, str]:
    return {
        f"sub_controllers/{group}/main.py": f"from sub_controllers.{group}.cut_{group} import cut_{group}\n\n\ndef run(text):\n    return cut_{group}(text)\n",
        f"sub_controllers/{group}/cut_{group}.py": f"def cut_{group}(text):\n    return text[:9]\n",
        f"sub_gateways/{group}/main.py": f"from data_sources.disk import read\n\n\ndef load():\n    return read('{group}')\n",
    }


CG_PY = {
    "patternlint.toml": CG_TOML,
    "main.py": "from main_controller.main import run\n\nrun()\n",
    "main_controller/main.py": "from main_gateway.main import open_data\nfrom sub_controllers.pages.main import run as run_pages\nfrom sub_controllers.mails.main import run as run_mails\n\n\n"
                               "def run():\n    return run_pages(open_data('pages')), run_mails(open_data('mails'))\n",
    "main_gateway/main.py": "from sub_gateways.mails.main import load as load_mails\nfrom sub_gateways.pages.main import load as load_pages\n\n"
                            "LOAD = {'pages': load_pages, 'mails': load_mails}\n\n\ndef open_data(name):\n    return LOAD[name]()\n",
    "data_sources/disk.py": "def read(name):\n    return open(name).read()\n",
    "text_lib/wrap_lines.py": "def wrap_lines(text):\n    return text\n",
    "layout_lib/place_boxes.py": "def place_boxes(boxes):\n    return boxes\n",
    "shared/clean_text.py": "def clean_text(text):\n    return text.strip()\n",
    **controller("pages"), **controller("mails"),
}

MODS = "mod main_controller { pub mod main; }\nmod main_gateway { pub mod main; }\nmod sub_controllers { pub mod pages { pub mod main; pub mod cut_pages; } pub mod mails { pub mod main; } }\n" \
       "mod sub_gateways { pub mod pages { pub mod main; } pub mod mails { pub mod main; } }\n"
CG_RS = {
    "patternlint.toml": CG_TOML,
    "main.rs": MODS + "fn main() { main_controller::main::run(); }\n",
    "main_controller/main.rs": "use crate::main_gateway::main::open_data;\nuse crate::sub_controllers::{mails, pages};\n\n"
                               "pub fn run() { pages::main::run(open_data(\"pages\")); mails::main::run(open_data(\"mails\")); }\n",
    "main_gateway/main.rs": "use crate::sub_gateways::{mails, pages};\n\npub fn open_data(name: &str) -> String { if name == \"pages\" { pages::main::load() } else { mails::main::load() } }\n",
    "sub_controllers/pages/main.rs": "use crate::sub_controllers::pages::cut_pages::cut_pages;\n\npub fn run(text: String) -> String { cut_pages(text) }\n",
    "sub_controllers/pages/cut_pages.rs": "pub fn cut_pages(text: String) -> String { text }\n",
    "sub_controllers/mails/main.rs": "pub fn run(text: String) -> String { text }\n",
    "sub_gateways/pages/main.rs": 'pub fn load() -> String { std::fs::read_to_string("pages").unwrap() }\n',
    "sub_gateways/mails/main.rs": 'pub fn load() -> String { std::fs::read_to_string("mails").unwrap() }\n',
}
BASES = {"dag-py": DAG_PY, "dag-rs": DAG_RS, "dag-ts": DAG_TS, "cg-py": CG_PY, "cg-rs": CG_RS}


def write(folder, files: dict[str, str | bytes | None]) -> None:
    """None means: this file of the base is not there."""
    for path, content in files.items():
        if content is not None:
            target = Path(folder, path)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(content if isinstance(content, bytes) else content.encode())


def run(*argv, stdin: str = "") -> tuple[int, str, str]:
    """(exit code, stdout, stderr) of one command, in this process."""
    out, err, before = io.StringIO(), io.StringIO(), sys.stdin
    sys.stdin = io.StringIO(stdin)
    try:
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = patternlint.main([str(a) for a in argv])
    except SystemExit as stop:
        code = stop.code
    finally:
        sys.stdin = before
    return code, out.getvalue(), err.getvalue()


def findings(files: dict, *options: str) -> list[dict]:
    with tempfile.TemporaryDirectory() as folder:
        write(folder, files)
        code, out, err = run("check", folder, "--json", "--hints", "--no-draw", *options)
        assert code in (0, 1), err
        return json.loads(out)["findings"]


def rules(files: dict) -> set[str]:
    return {f["rule"] for f in findings(files)}


def flow(files: dict, name: str = "receiving") -> set[tuple[str, str]]:
    """The edges of one pipeline, by file name without tag."""
    with tempfile.TemporaryDirectory() as folder:
        write(folder, files)
        code, out, err = run("flow", folder, "--json")
        assert code == 0, err
        short = lambda path: path.rsplit("/", 1)[-1].split(".")[0]
        return {(short(a), short(b)) for a, b in json.loads(out)["pipelines"][name]["edges"]}
