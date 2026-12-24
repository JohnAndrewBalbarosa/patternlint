"""The command line: exit codes, baseline, allow comments, settings, the hook, and files that are hard to read."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from projects import CG_PY, DAG_PY, DAG_RS, DAG_TOML, QUIET, ROOT, findings, run, write

BAD = {"config/utils.py": "", "config/One.py": "", "shared/nodes/x.py": "print(1)\n"}
NODE = "pipelines/receiving/check_author.py"


class Project(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve()

    def check(self, files: dict, *options):
        write(self.folder, files)
        return run("check", self.folder, "--no-draw", *options)


class Commands(Project):
    def test_exit_codes(self):
        self.assertEqual(self.check(DAG_PY)[0], 0)
        self.assertEqual(self.check(BAD)[0], 1)
        self.assertEqual(run("flow", self.folder)[0], 0)
        self.assertEqual(run("threads", self.folder, "--json")[0], 0)
        self.assertEqual(run("explain", "dag/flow-cycle")[0], 0)
        for argv in (["check", self.folder / "nothing"], ["explain", "dag/nothing"], ["check", "--what"], [], ["check", self.folder, "--config", "/nothing"]):
            with self.subTest(argv):
                self.assertEqual(run(*argv)[0], 2)

    def test_empty_folder(self):
        code, out, err = run("check", self.folder)
        self.assertEqual((code, out), (2, ""))
        self.assertIn("no .py", err)

    def test_same_answer_every_time(self):
        write(self.folder, DAG_PY | BAD | CG_PY | {"patternlint.toml": DAG_TOML})
        for command in (["check", "--hints", "--json", "--no-draw"], ["flow", "--json"], ["threads"]):
            answers = {subprocess.run([sys.executable, ROOT / "src/main.py", command[0], self.folder, *command[1:]], capture_output=True,
                                      env=os.environ | {"PYTHONHASHSEED": seed}).stdout for seed in ("0", "0", "1", "42")}
            with self.subTest(command):
                self.assertEqual(len(answers), 1)
                self.assertGreater(len(answers.pop()), 100)

    def test_baseline(self):
        self.assertEqual(self.check(DAG_PY | BAD, "--save-baseline")[0], 0)
        code, out, _ = self.check({})
        self.assertEqual(code, 0)
        self.assertIn("accepted in the baseline", out)
        code, out, _ = self.check({"config/Two.py": ""}, "--json")
        self.assertEqual((code, [f["path"] for f in json.loads(out)["findings"]]), (1, ["config/Two.py"]))
        # a second one of the same kind in the same file is new too
        self.assertEqual(len(json.loads(self.check({"config/Two.py": None, "shared/nodes/x.py": "print(1)\nprint(2)\n"}, "--json")[1])["findings"]), 2)
        self.assertGreater(len(json.loads(self.check({}, "--json", "--no-baseline")[1])["findings"]), 3)

    def test_broken_baseline(self):
        for text in ("{bad", "{}", "[1]"):
            with self.subTest(text):
                self.assertEqual(self.check(DAG_PY | {"patternlint.baseline.json": text})[0], 2)
        self.assertEqual(self.check({}, "--save-baseline")[0], 0)
        self.assertEqual(self.check({})[0], 0)

    def test_allow_needs_a_reason(self):
        rule = "common/vague-name"
        for first, allowed in ((f"# patternlint: allow {rule} the framework wants it", True), (f"# patternlint: allow {rule}: because", True),
                               (f"# patternlint: allow {rule}", False), (f"# patternlint: allow {rule} --", False),
                               ("# patternlint: allow common/bad-tag because", False)):
            with self.subTest(first):
                self.assertEqual(rule not in {f["rule"] for f in findings(DAG_PY | {"config/utils.py": first + "\n"})}, allowed)
        block = DAG_RS | {"config/utils.rs": f"/* patternlint: allow {rule} */\n"}
        self.assertIn(rule, {f["rule"] for f in findings(block)})

    def test_allow_holds_for_its_own_line(self):
        allow = "# patternlint: allow dag/effect-outside-post a reason"
        body = "def check_author(event):\n"
        for lines, left in ((f"    print(1)  {allow}\n    print(2)\n", 1), (f"    {allow}\n    print(1)\n    print(2)\n", 1), ("    print(1)\n    print(2)\n", 2)):
            with self.subTest(lines):
                found = [f for f in findings(DAG_PY | {NODE: body + lines}) if f["rule"] == "dag/effect-outside-post"]
                self.assertEqual(len(found), left)

    def test_severity(self):
        for level, code in (("off", 0), ("hint", 0), ("warning", 0), ("error", 1)):
            with self.subTest(level):
                self.assertEqual(self.check(DAG_PY | {"config/utils.py": "", "patternlint.toml": DAG_TOML + f'"common/vague-name" = "{level}"\n'})[0], code)

    def test_broken_settings(self):
        for text in ("pattern = ", '[severity]\n"common/nothing" = "off"\n', '[severity]\n"common/bad-tag" = "fatal"\n', "severity = 'x'\n",
                     "exclude = 'x'\n", "[dfa-dag]\nterminal = 'Done'\n", "visuals = 1\n", "pattern = 'other'\n", "[visuals]\nmargin_minutes = '5'\n"):
            with self.subTest(text):
                code, out, err = self.check(DAG_PY | {"patternlint.toml": text})
                self.assertEqual((code, out), (2, ""))
                self.assertTrue(err.startswith("patternlint: "), err)

    def test_hard_to_read_files(self):
        clean = DAG_PY[NODE]
        good = {"bom": b"\xef\xbb\xbf" + clean.encode(), "crlf": clean.replace("\n", "\r\n").encode(), "latin": b"# caf\xe9\n" + clean.encode(),
                "escape": clean + 'X = "\\d"\n'}
        for name, content in good.items():
            with self.subTest(name):
                self.assertEqual((self.check(DAG_PY | {NODE: content})[0], self.check({})[2]), (0, ""))
        for content in ("def f(:\n", "x = '\0'\n", "(" * 5000, "x = " + "-" * 100000 + "1"):
            with self.subTest(content[:9]):
                code, out, _ = self.check({NODE: content}, "--json")
                self.assertEqual((code, "common/parse-error" in out), (1, True))

    def test_crlf_and_bom_settings(self):
        text = b"\xef\xbb\xbf" + DAG_TOML.replace("\n", "\r\n").encode()
        self.assertEqual(self.check(DAG_PY | {"patternlint.toml": text})[0], 0)
        rust = {path: text.replace("\n", "\r\n") for path, text in DAG_RS.items()}
        self.assertEqual([f for f in findings(rust) if f["severity"] != "hint"], [])

    def test_links_that_point_nowhere(self):
        write(self.folder, DAG_PY)
        (self.folder / "machine/lock.py").symlink_to("/nothing/here")
        self.assertEqual(self.check({})[0], 0)

    def test_src_is_found(self):
        for base, name in ((DAG_PY, "main.py"), (DAG_RS, "main.rs")):
            with self.subTest(name), tempfile.TemporaryDirectory() as folder:
                write(folder, {(path if path.endswith(".toml") else f"src/{path}"): text for path, text in base.items()})
                self.assertEqual(run("check", folder, "--no-draw")[0], 0)

    def test_which_pattern(self):
        for base, pattern in ((DAG_PY, "dfa-dag"), (CG_PY, "controller-gateway")):
            with self.subTest(pattern):
                self.assertTrue(findings(base | {"patternlint.toml": QUIET, "tools/utils.py": ""}))
        self.assertEqual(self.check({"a.py": "x = 1\n"})[0], 2)


class Hook(Project):
    def hook(self, **given):
        return run("hook", stdin=json.dumps(given))

    def edited(self, path: str):
        return self.hook(cwd=str(self.folder), tool_input={"file_path": str(self.folder / path)})

    def test_only_the_edited_file(self):
        write(self.folder, DAG_PY | {"config/One.py": "", "adapters/deep/One.py": ""})
        code, out, err = self.edited("adapters/deep/One.py")
        self.assertEqual((code, out, err.count(": error ")), (2, "", 1))
        self.assertIn("adapters/deep/One.py", err)
        self.assertEqual(self.edited("main.py"), (0, "", ""))

    def test_same_name_higher_up(self):
        write(self.folder, DAG_PY | {"Notes.py": "", "adapters/ai/Notes.py": ""})
        self.assertNotIn("only main belongs", self.edited("adapters/ai/Notes.py")[2])

    def test_code_in_src_and_paths_from_here(self):
        write(self.folder, {(p if p.endswith(".toml") else f"src/{p}"): t for p, t in DAG_PY.items()} | {"src/config/One.py": ""})
        self.assertEqual(self.edited("src/config/One.py")[0], 2)
        before = os.getcwd()
        try:
            os.chdir(self.folder)
            self.assertEqual(self.hook(tool_input={"file_path": "src/config/One.py"})[0], 2)
        finally:
            os.chdir(before)

    def test_end_of_turn_draws_and_says_nothing(self):
        write(self.folder, DAG_PY | BAD)
        self.assertEqual(self.hook(cwd=str(self.folder)), (0, "", ""))
        self.assertTrue((self.folder / "docs/visuals/graph.svg").is_file())

    def test_projects_without_settings_are_left_alone(self):
        write(self.folder, {"a.py": "x = 1\n"})
        self.assertEqual(self.edited("a.py"), (0, "", ""))
        self.assertFalse((self.folder / "docs").exists())

    def test_strange_input_never_stops_claude(self):
        for text in ("", "{", "[]", '{"tool_input": null}', '{"cwd": null}', '{"cwd": "/nothing/here"}', '{"tool_input": {"file_path": null}}'):
            with self.subTest(text):
                self.assertEqual(run("hook", stdin=text)[0], 0)


if __name__ == "__main__":
    unittest.main()
