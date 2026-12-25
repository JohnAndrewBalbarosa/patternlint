"""The pictures: well formed, the same for the same code, true to the calls in the code, and there when they must be."""
import json
import os
import re
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path

from projects import CG_PY, CG_TOML, DAG_PY, DAG_RS, DAG_TS, run, write

from machine.job import Visuals
from shared.nodes.check_visuals import check_visuals
from shared.nodes.draw_uml import name_of

SETTINGS = {"uml": [".puml", ".mmd"], "images": [".svg", ".png"], "margin_minutes": 5}
CG, DAG = CG_PY | {"patternlint.toml": 'pattern = "controller-gateway"\n'}, DAG_PY | {"patternlint.toml": 'pattern = "dfa-dag"\n'}
V = "docs/visuals/"


class Picture(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()

    def draw(self, files: dict, command: str = "graph") -> str:
        write(self.folder, files)
        run(command, self.folder)
        return (self.folder / V / "graph.svg").read_text()


class Uml(Picture):
    BAD = "@startuml\n[a] --> [b]\n[b] --> [c]\n[a] --> [c]\n@enduml\n"

    def test_the_command_needs_no_code(self):
        write(self.folder, {"one.puml": self.BAD, "sub/two.mmd": "flowchart LR\nA --> B\n"})
        code, out, _ = run("uml", self.folder)
        self.assertEqual(code, 1)
        self.assertIn("one.puml:4: error uml/triangle", out)
        self.assertIn("2 UML files: 1 errors, 0 warnings", out)
        self.assertEqual(run("uml", self.folder / "sub/two.mmd")[0], 0)
        self.assertEqual(run("uml", self.folder / "sub/none")[0], 2)

    def test_nothing_to_read_is_not_a_pass(self):
        code, out, err = run("uml", self.folder)
        self.assertEqual(code, 2)
        self.assertIn("no .puml or .mmd files found here", out + err)

    def test_what_patternlint_draws_can_be_read_again(self):
        for name, files in (("dag", DAG), ("rust", DAG_RS), ("ts", DAG_TS), ("cg", CG)):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                write(folder, files)
                run("graph", folder)
                code, out, _ = run("uml", folder)
                self.assertEqual((code, out.count(" 0 errors, 0 warnings")), (0, 1), out)

    def test_the_hook_reads_a_plan(self):
        write(self.folder, DAG | {V + "plan.puml": self.BAD})
        given = json.dumps({"cwd": str(self.folder), "tool_input": {"file_path": str(self.folder / V / "plan.puml")}})
        code, _, err = run("hook", stdin=given)
        self.assertEqual(code, 2)
        self.assertIn("uml/triangle", err)


class Drawing(Picture):
    def test_well_formed(self):
        odd = {"mail_lib/a.py": "import data_sources.disk\n", "sub_controllers/notes.py": "", "sub_gateways/more.py": "", "text_lib/<b>&'.py": ""}
        for name, files in (("dag", DAG), ("rust", DAG_RS), ("ts", DAG_TS), ("cg", CG), ("odd", CG | odd), ("bare", {"patternlint.toml": CG_TOML, "a.py": ""})):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                write(folder, files)
                self.assertEqual(run("graph", folder)[0], 0)
                xml.dom.minidom.parse(f"{folder}/{V}graph.svg")
                self.uml((Path(folder) / V / "graph.puml").read_text())
                self.assertIn("graph.svg", (Path(folder) / V / "index.html").read_text())

    def uml(self, text: str):
        """Blocks open and close in turn, every name is declared once, and every arrow joins declared names."""
        marks = re.findall(r"^@(start|end)uml", text, re.M)
        self.assertEqual(marks, ["start", "end"] * (len(marks) // 2))
        self.assertGreater(len(marks), 1)
        for title, block in re.findall(r"^@startuml (\w+)\n(.*?)^@enduml", text, re.M | re.S):
            names = re.findall(r'^component ".*" as (\w+)$', block, re.M)
            self.assertEqual(len(names), len(set(names)))
            for line in block.splitlines():
                self.assertRegex(line, r'^component "[^"]*" as \w+$|^state \w+$|^(\w+|\[\*\]) --> (\w+|\[\*\])( : \w+)?$')
                arrow = re.match(r"(\w+) --> (\w+)", line)
                if arrow and title != "machine":
                    self.assertLessEqual({arrow[1], arrow[2]}, set(names))

    def test_uml_names_never_meet(self):
        paths = ["a/b_c.py", "a_b/c.py", "a_b_c.py", "a/b/c.py", "a/b.c.py", "a_/b.py", "a/_b.py", "a_s_b.py", "a-b.py"]
        self.assertEqual(len({name_of(p) for p in paths}), len(paths))

    def test_same_code_same_picture(self):
        bad = {"config/One.py": "", "text_lib/x.py": "import layout_lib.place_boxes\n"}
        for number, files in enumerate((DAG | bad, CG | bad)):
            first = self.draw(files)
            self.assertIn("problem", first)
            self.assertEqual(self.draw({}, "check"), first)
            run("hook", stdin=f'{{"tool_input": {{"file_path": "{self.folder}/main.py"}}}}')       # an edit of another file
            self.assertEqual((self.folder / V / "graph.svg").read_text(), first)
            self.assertNotEqual(self.draw({f"text_lib/new_{number}.py": ""}), first)

    def test_the_date_is_refreshed(self):
        self.draw(DAG)
        os.utime(self.folder / V / "graph.svg", (1, 1))
        self.draw({}, "check")
        self.assertGreater((self.folder / V / "graph.svg").stat().st_mtime, 1)

    def test_no_draw_and_projects_of_others(self):
        write(self.folder, DAG)
        run("check", self.folder, "--no-draw")
        self.assertFalse((self.folder / "docs").exists())
        (self.folder / "patternlint.toml").unlink()
        run("check", self.folder)
        self.assertFalse((self.folder / "docs").exists())

    def test_out(self):
        write(self.folder, DAG)
        target = self.folder / "a/b.svg"
        self.assertEqual(run("graph", self.folder, "--out", target)[0], 0)
        xml.dom.minidom.parse(str(target))
        self.assertFalse((self.folder / "docs").exists())
        code, out, err = run("graph", self.folder, "--out", self.folder)       # a folder is in the way
        self.assertEqual((code, out), (2, ""))
        self.assertIn("could not be saved", err)


class SolidArrows(Picture):
    def arrow(self, svg: str, a: str, b: str) -> str:
        return re.search(rf'<path class="([^"]*)"[^>]*><title>{a} -&gt; {b}</title>', svg)[1]

    def pages(self, files: dict) -> tuple[str, str]:
        svg = self.draw(CG | files)
        return self.arrow(svg, "main_controller", "sub_controllers/pages"), self.arrow(svg, "main_controller", "sub_controllers/mails")

    def test_solid_only_for_a_call_in_the_code(self):
        door = "main_controller/main.py"
        both = "from sub_controllers.pages.main import run as run_pages\nfrom sub_controllers.mails.main import run as run_mails\n"
        for name, files, wanted in (
                ("both are called", {}, ("e", "e")),
                ("by name at run time", {door: "import importlib\nimportlib.import_module('sub_controllers.pages.main')\n"}, ("e x", "e x")),
                ("only in a comment", {door: "# from sub_controllers.pages.main import run\n"}, ("e x", "e x")),
                ("imported, never used", {door: both + "run_mails()\n"}, ("e x", "e")),
                ("only a type", {door: "from sub_controllers.pages.main import Page\ndef f(x: Page): pass\n"}, ("e x", "e x")),
                ("one out of the __init__", {"sub_controllers/__init__.py": both, door: "from sub_controllers import run_pages\nrun_pages()\n"}, ("e", "e x")),
                ("through the folder", {"sub_controllers/__init__.py": both, door: "import sub_controllers\nsub_controllers.run_mails()\n"}, ("e x", "e"))):
            with self.subTest(name):
                self.assertEqual(self.pages(files), wanted)
                (self.folder / "sub_controllers/__init__.py").unlink(missing_ok=True)

    def test_only_the_mains_are_joined(self):
        svg = self.draw(CG)
        self.assertEqual(self.arrow(svg, "main_controller", "main_gateway"), "e")
        self.assertEqual(self.arrow(svg, "main_gateway", "sub_gateways/pages"), "e")
        self.assertNotRegex(svg, "<title>sub_controllers/\\w+ -&gt; sub_gateways")
        svg = self.draw(CG | {"main_controller/main.py": "def run(): pass\n"})
        self.assertEqual(self.arrow(svg, "main_controller", "main_gateway"), "e x")


class Visual(Picture):
    def rule(self, files: list[tuple[str, float]], code: float = 1000.0) -> list[str]:
        return [f.rule for f in check_visuals(Visuals("docs/visuals", tuple(files), "main.py", code), SETTINGS)]

    def test_margin(self):
        at = lambda date: [("plan.puml", 0.0), ("plan.svg", date)]
        self.assertEqual(self.rule(at(1000 - 300)), [])
        self.assertEqual(self.rule(at(1000 - 300.1)), ["common/visuals-old"])
        self.assertEqual(self.rule(at(9999)), [])
        self.assertEqual([f.rule for f in check_visuals(Visuals("v", tuple(at(1))), SETTINGS)], [])          # only a plan, no code yet

    def test_one_is_missing(self):
        for files, wanted in (([("plan.puml", 1000)], "no image"), ([("plan.svg", 1000)], "no UML file"), ([("notes.txt", 1)], "no UML file and no image"), ([], "no UML file and no image")):
            with self.subTest(files):
                found = check_visuals(Visuals("v", tuple(files), "main.py", 1), SETTINGS)
                self.assertEqual([f.rule for f in found], ["common/visuals-missing"])
                self.assertTrue(found[0].message.startswith(wanted + " in"))
        self.assertEqual(self.rule([("plan.mmd", 1000), ("plan.png", 1000)]), [])

    def check(self, files: dict) -> str:
        write(self.folder, files)
        return run("check", self.folder, "--no-draw")[1]

    def test_on_disk(self):
        self.assertIn("common/visuals-missing", self.check(DAG | {V + "plan.puml": "x", V + "plan.svg": ""}))       # an empty file is no picture
        self.assertNotIn("common/visuals", self.check({V + "plan.svg": "x"}))
        for name in ("plan.svg", "plan.puml"):
            os.utime(self.folder / V / name, (1, 1))
        self.assertIn("common/visuals-old", self.check({}))
        self.assertIn("drawn again now", run("check", self.folder)[1])
        self.assertNotIn("common/visuals", self.check({}))


if __name__ == "__main__":
    unittest.main()
