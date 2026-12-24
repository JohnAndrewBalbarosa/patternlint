"""Realistic code that is easy to read wrong: strings, comments, generics, early returns, thread pools, tricky imports."""
import itertools
import random
import time
import unittest

from projects import CG_PY, DAG_PY, DAG_RS, DAG_TS, findings, flow

from shared.nodes.blank_code import blank_code
from shared.nodes.check_connections import cycles, tangles
from shared.nodes.parse_braces import parse_braces
from shared.nodes.parse_python import parse_python
from shared.nodes.read_functions import read_functions

R = "pipelines/receiving/"
PY = {("pre", "check_author"), ("pre", "load_status"), ("check_author", "post"), ("load_status", "post")}
HUBS = {"hubs": []}


def py_flow(body: str) -> set:
    head = DAG_PY[R + "flow.py"].split("def receiving")[0] + "from concurrent.futures import ThreadPoolExecutor\nimport asyncio\n"
    return flow(DAG_PY | {R + "flow.py": head + "async def receiving(job, ports):\n" + body})


def rs_flow(body: str, more: str = "") -> set:
    head = DAG_RS[R + "mod.rs"].split("pub fn receiving")[0]
    return flow(DAG_RS | {R + "mod.rs": head + more + "pub async fn receiving(job: Job, ports: &Ports) -> (Job, [u8; 4]) {\n" + body + "}\n"})


def ts_flow(body: str) -> set:
    head = DAG_TS[R + "flow.ts"].split("export async")[0] + 'import * as status from "./load-status"\n'
    return flow(DAG_TS | {R + "load-status.ts": "export function loadStatus() {}\n",
                          R + "flow.ts": head + "export const receiving = async (job: Job, ports: Map<string, Ports>): Promise<{ a: Job }> => {\n" + body + "}\n"})


def effects(text: str, path: str = "a.py") -> list[str]:
    unit, _ = (parse_python if path.endswith(".py") else parse_braces)(path, text, {})
    return [kind for kind, _, _ in unit.effects]


class PythonFlows(unittest.TestCase):
    def same(self, body: str, wanted: set = PY):
        self.assertEqual(py_flow(body), wanted)

    def test_pool_submit_and_result(self):
        self.same("    event = pre.pre(job)\n    with ThreadPoolExecutor() as pool:\n        one = pool.submit(check_author, event)\n"
                  "        two = pool.submit(load_status, event, ports.read)\n    return post.post(job, one.result(), two.result())\n")

    def test_gather_and_tuples(self):
        self.same("    event = pre.pre(job)\n    a, b = await asyncio.gather(check_author(event), load_status(event, ports.read))\n    return post.post(job, a, b)\n")
        self.same("    event = pre.pre(job)\n    a, b = check_author(event), load_status(event, ports.read)\n    c = a\n    return post.post(job, b, c)\n")

    def test_try_keeps_the_first_value(self):
        self.same("    event = pre.pre(job)\n    author = check_author(event)\n    try:\n        status = load_status(event, ports.read)\n"
                  "    except OSError:\n        status = None\n    return post.post(job, author, status)\n")

    def test_same_name_again(self):
        self.same("    x = pre.pre(job)\n    x = check_author(x)\n    x = load_status(x, ports.read)\n    return post.post(job, x)\n",
                  {("pre", "check_author"), ("check_author", "load_status"), ("load_status", "post")})

    def test_strings_and_keyword_names_are_not_values(self):
        self.same("    event = pre.pre(job)\n    author = check_author(event)\n    status = load_status('author', author=event, note=f'{event} author')\n"
                  "    return post.post(job, status, author)\n")

    def test_methods_of_results(self):
        self.same("    event = pre.pre(job)\n    author = check_author(event.text.strip())\n    status = load_status(event).author.post(1)\n"
                  "    return post.post(job, author, status)\n")

    def test_local_helper_with_keywords(self):
        body = "    event = pre.pre(job)\n    return end(job, b=load_status(event), a=check_author(event))\n\n\ndef end(job, a, b):\n    return post.post(job, a, b)\n"
        self.same(body)

    def test_only_the_node_in_the_pool_is_threaded(self):
        flow_file = ("from pipelines.receiving import post, pre\nfrom pipelines.receiving.check_author_threadsafe import check_author\n"
                     "from pipelines.receiving.load_status import load_status\n\n\ndef receiving(job, ports):\n    event = pre.pre(job)\n    status = load_status(event)\n"
                     "    with ThreadPoolExecutor() as p:\n        found = p.map(check_author, event)\n        return post.post(job, status, p.submit(check_author, event).result())\n")
        safe = {R + "check_author.py": None, R + "check_author_threadsafe.py": DAG_PY[R + "check_author.py"], R + "flow.py": flow_file}
        self.assertNotIn("dag/parallel-unsafe", {f["rule"] for f in findings(DAG_PY | safe)})
        unsafe = {R + "flow.py": flow_file.replace("_threadsafe", "").replace("p.submit(check_author, event).result()", "found")}
        self.assertEqual([f["message"] for f in findings(DAG_PY | unsafe) if f["rule"] == "dag/parallel-unsafe"],
                         [f"starts {R}check_author.py in a thread"])


class RustFlows(unittest.TestCase):
    def test_join_question_mark_and_closures(self):
        for middle in ("let (a, b) = tokio::join!(check_author::check_author(&e), load_status::load_status(&e, &*ports.read));",
                       "let (a, b): (bool, Vec<(A, B)>) = (check_author::check_author(&e), load_status::load_status::<Status>(&e)?);",
                       "let a = check_author::check_author(&e).map_err(|error| error.to_string())?;\n    let b = Some(1).map(|x| load_status::load_status(&e));",
                       "let mut a = false;\n    a = self::check_author::check_author(&e);\n    let b = crate::pipelines::receiving::load_status::load_status(&e);"):
            with self.subTest(middle):
                self.assertEqual(rs_flow(f"    let e = pre::pre(&job)?;\n    {middle}\n    post::post(job, a, b).await\n"), PY)

    def test_names_strings_and_types(self):
        body = ("    let e = pre::pre(&job);\n    let a = check_author::check_author(&e);\n    let s = load_status::Status::new(&a, r#\"a \"quoted\" a\"#);\n"
                "    let b = load_status::load_status(&e, 'a', b\"a\");\n    let Pair { a: first, .. } = Pair { a, b: 1 };\n"
                "    post::post(job, first, format!(\"{b}\"))\n")
        self.assertEqual(rs_flow(body), PY)

    def test_use_with_another_name(self):
        head = "use check_author::check_author as by_whom;\nuse load_status::*;\n"
        self.assertEqual(rs_flow("    let e = pre::pre(&job);\n    let a = by_whom(&e);\n    let b = load_status(&e);\n    post::post(job, a, b)\n", head), PY)

    def test_helper_with_generic_parameters(self):
        body = "    let e = pre::pre(&job);\n    end(job, HashMap::new(), check_author::check_author(&e), load_status::load_status(&e))\n"
        head = "fn end<F: Fn(u8) -> u8>(job: Job, m: HashMap<String, Vec<u8>>, a: bool, b: bool) -> (Job, Outcome) {\n    post::post(job, a, b)\n}\n"
        self.assertEqual(rs_flow(body, head), PY)


class TypeScriptFlows(unittest.TestCase):
    WANTED = {("pre", "check-author"), ("pre", "load-status"), ("check-author", "post"), ("load-status", "post")}

    def test_promise_all_templates_and_no_semicolons(self):
        for middle in ("const [a, b] = await Promise.all([checkAuthor(e), status.loadStatus(e)])",
                       "const a = await checkAuthor(e)\n  const b = status.loadStatus<Map<string, number>>(`x ${e} }`)",
                       "let a = null;\n  a = checkAuthor(e);\n  const { b } = status.loadStatus({ a: e });"):
            with self.subTest(middle):
                self.assertEqual(ts_flow(f"  const e = pre(job)\n  {middle}\n  return post(job, `${{a}} ${{b}}`)\n"), self.WANTED)


class Blanking(unittest.TestCase):
    def test_nothing_moves(self):
        for lang, text in (("rust", 'let a = r"C:\\"; let q = \'"\'; let e = \'\\\'\'; fn f<\'a>(x: &\'a str) {} /* a /* } */ } */ let z = br##"}"#"##; x'),
                           ("typescript", "const a = `x ${b ? `}${c}` : '}'} y`; const r = /[/\"}]/g; const d = a / b / c; // }\nx")):
            with self.subTest(lang):
                code = blank_code(text, lang)
                self.assertEqual(len(code), len(text))
                self.assertEqual(code.count("{"), code.count("}"))
                self.assertTrue(code.endswith("x"))
        self.assertIn("a / b / c", blank_code("d = a / b / c;", "typescript"))

    def test_functions(self):
        found = read_functions("fn f<'a, F>(m: Map<A, B>, y: &'a str) -> [u8; 4] where F: Fn() -> u8 { g(y) }\ntrait T { fn h(&self); }", "rust")
        self.assertEqual([(name, params) for name, (params, _, _) in found.items()], [("f", ["m", "y"])])
        found = read_functions("const f = (a) => a.b\nconst n = (a + b) * c\nfunction g(x: { y: number }): { z: number } { return x }", "typescript")
        self.assertEqual(list(found), ["f", "g"])

    def test_long_names_do_not_hang(self):
        parse_braces("machine/gate.rs", f"fn f() {{ x({'A' * 5000} + 1); y({'State::A | ' * 500}B) }}", {})
        started = time.perf_counter()
        parse_braces("a.ts", "const picture = f(`" + "ab {(\n" * 20000 + "`);", {})
        self.assertLess(time.perf_counter() - started, 2)


class PythonFacts(unittest.TestCase):
    def test_effects(self):
        for text, wanted in (("from math import log\nlog(3)", []), ("log = []\nlog.append(1)", []), ("log = Book()\nlog.info(1)", []),
                             ("log = logging.getLogger()\nlog.info(1)", ["log"]), ("self.logger.info(1)", ["log"]),
                             ("import logging\nlogging.getLogger('a').error(1)", ["log"]), ("'a'.replace('a', 'b')", []),
                             ("import os\nos.replace('a', 'b')", ["write"]), ("from os import remove\nremove('a')", ["write"]),
                             ("items.remove('a')", []), ("open('a')", []), ("open('w')", []), ("open('a', 'rb')", []), ("open('a', mode='w')", ["write"]),
                             ("p.open('w')", ["write"]), ("from subprocess import run as go\ngo([])", ["process"]), ("run([])", []),
                             ("from urllib.parse import urlunparse\nurlunparse(x)", []), ("import requests as r\nr.get(1)", ["network"])):
            with self.subTest(text):
                self.assertEqual(effects(text), wanted)

    def test_typescript_exec(self):
        self.assertEqual(effects("const m = /a/.exec(b); re.exec(c);", "a.ts"), [])
        self.assertEqual(effects("exec('ls'); child_process.spawn('x');", "a.ts"), ["process", "process"])

    def test_threads_and_unsafe(self):
        read = lambda text: parse_python("a.py", text, {})[0]
        self.assertEqual(read("class W(threading.Thread): pass\nimport threading").threads[0][0], "Thread")
        self.assertEqual(read("class Thread: pass\nThread()").threads, ())
        self.assertEqual(read("def f(a):\n    b = {}\n    b.update(a)\n    return b").unsafe, ())
        self.assertEqual(read("rows = []\ndef f(a):\n    for rows in a:\n        rows.append(1)").unsafe, ())
        self.assertEqual(len(read("def f(a):\n    a.update(b=1)\n    a['x']: int = 1").unsafe), 2)

    def test_imports(self):
        modules = {"config": "config.py", "pkg.one": "pkg/one.py", "pkg.two": "pkg/two.py"}
        found = lambda text: [(i.target, i.type_only) for i in parse_python("pkg/one.py", text, modules)[0].imports]
        self.assertEqual(found("import logging.config"), [(None, False)])
        self.assertEqual(found("from . import two\ntwo()"), [("pkg/two.py", False)])
        self.assertEqual(found("from .two import x\nfrom ..config import y"), [("pkg/two.py", False), ("config.py", False)])
        self.assertEqual(found("import typing\nif typing.TYPE_CHECKING:\n    from pkg.two import x"), [(None, False), ("pkg/two.py", True)])
        self.assertEqual(found("import project.pkg.two"), [("pkg/two.py", False)])

    def test_ts_types(self):
        found = lambda text: parse_braces("a.ts", text, {"b": "b.ts"})[0].imports[0].type_only
        self.assertTrue(found('import type { B } from "./b";') and found('import { type B, type C as D } from "./b";'))
        self.assertFalse(found('import { type B, c } from "./b";'))

    def test_match_in_the_gate(self):
        text = "def f(s, o):\n    match (s, o):\n        case (State.A, Outcome.X | Outcome.Y):\n            return State.B\n        case (State.B, _):\n            return State.A\n"
        self.assertEqual(parse_python("machine/gate.py", text, {})[0].transitions, (("A", "X", "B"), ("A", "Y", "B"), ("B", "_", "A")))

    def test_decorated_async_node(self):
        self.assertEqual([f for f in findings(DAG_PY | {R + "check_author.py": "import functools\n\n\n@functools.wraps\nasync def check_author(event):\n    return 1\n"})
                          if f["severity"] == "error"], [])


class Graphs(unittest.TestCase):
    """Random graphs against the slow and obvious way."""
    def graphs(self):
        dice = random.Random(7)
        for _ in range(150):
            nodes = [f"m/{n}" for n in range(dice.randint(3, 9))]
            yield {a: {b: 1 for b in nodes if a != b and dice.random() < dice.choice((.15, .35))} for a in nodes}

    def test_cycles_are_complete(self):
        for graph in self.graphs():
            reach = {a: {a} for a in graph}
            for _ in graph:
                reach = {a: r.union(*(graph[b] for b in r)) for a, r in reach.items()}
            wanted = {tuple(sorted(b for b in graph if b in reach[a] and a in reach[b])) for a in graph}
            self.assertEqual(sorted(tuple(g) for g in cycles(graph)), sorted(g for g in wanted if len(g) > 1))

    def test_many_to_many_is_exactly_two_by_two(self):
        for graph in self.graphs():
            squares = [{(a, x), (a, y), (b, x), (b, y)} for a, b in itertools.combinations(graph, 2)
                       for x, y in itertools.combinations(sorted(set(graph[a]) & set(graph[b])), 2)]
            groups = []
            for square in squares:
                near = [g for g in groups if g & square]
                groups = [g for g in groups if not g & square] + [square.union(*near)]
            self.assertEqual(tangles(graph, HUBS), sorted(sorted(g) for g in groups))

    def test_a_ring_of_four_folders(self):
        ring = {f"lib_{n}/a.py": f"import lib_{(n + 1) % 4}.a\n" for n in range(4)}
        found = [f["message"] for f in findings(CG_PY | ring) if f["rule"] == "common/import-cycle"]
        self.assertEqual(found, ["these files import each other: " + ", ".join(sorted(ring))])


if __name__ == "__main__":
    unittest.main()
