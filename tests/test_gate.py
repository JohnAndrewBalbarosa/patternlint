"""The gate in front of git and gh: which command, which folder, and which projects it looks at."""
import json
import os
import tempfile
import tomllib
import unittest
from pathlib import Path

from projects import ROOT, run, write

from pipelines.guarding.find_commands import find_commands

GATED = tomllib.loads((ROOT / "src/config/defaults.toml").read_text())["visuals"]["gated"]
V = "docs/visuals/"
LINES = {
    "git commit -m 'x'": [("git commit", "/p")],
    "cd sub && git commit -m x && git push": [("git commit", "/p/sub"), ("git push", "/p/sub")],
    "cd /a; cd b\ngit push": [("git push", "/a/b")],
    "cd /a # go there\ngit push": [("git push", "/a")],
    "(cd /a && git commit) && git push": [("git commit", "/a"), ("git push", "/p")],
    "git -C /a -C b commit": [("git commit", "/a/b")],
    'git -C "my folder" -c user.name="A B" commit': [("git commit", "/p/my folder")],
    "git --no-pager commit; /usr/bin/git push": [("git commit", "/p"), ("git push", "/p")],
    "FOO=1 BAR='a b' git commit": [("git commit", "/p")],
    "sudo env X=1 git push": [("git push", "/p")],
    "if git diff --quiet; then git push; fi": [("git push", "/p")],
    "git diff | tee x && git commit -am \"a && git push\"": [("git commit", "/p")],
    "git add . && \\\n  git commit -m x": [("git commit", "/p")],
    "git commit -m fix#12 && git push": [("git commit", "/p"), ("git push", "/p")],
    "bash -c 'cd /a && git push'": [("git push", "/a")],
    "git commit -m \"$(cat <<'EOF'\nit's a note; git push\nEOF\n)\"": [("git commit", "/p")],
    "cat > notes <<EOF && git commit -m x\ngit push\nEOF\ngit push": [("git commit", "/p"), ("git push", "/p")],
    "cat <<'A' > x\ngh repo create\nA\n": [],
    "echo it's git push": [],
    "echo 'git push'": [], "echo git push": [], "# git push": [], "grep 'x' <<< git": [], "": [], "&&": [],
    "git status; git log; git stash push; git commit-tree x": [],
    "git commit --help": [], "git push --dry-run": [],
    "gh repo create me/x --source /a --push": [("gh repo create", "/a")],
    "gh repo create me/x --source=. --private": [("gh repo create", "/p")],
    "gh repo create x -s sub": [("gh repo create", "/p/sub")],
    "gh -R me/x pr create; gh release create v1": [("gh pr create", "/p"), ("gh release create", "/p")],
    "gh pr list; gh repo view": [],
}


class Finding(unittest.TestCase):
    def test_lines(self):
        for line, wanted in LINES.items():
            with self.subTest(line):
                self.assertEqual(find_commands({"command": line, "folder": "/p"}, GATED), wanted)


class Gate(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name).resolve() / "project"
        self.folder.mkdir()

    def gate(self, command: str = "git commit -m x", folder=None):
        return run("gate", stdin=json.dumps({"cwd": str(folder or self.folder), "tool_input": {"command": command}}))

    def test_new_repository(self):
        write(self.folder, {".git/HEAD": "ref: refs/heads/main\n", ".git/refs/heads/.keep": None, "main.py": ""})
        (self.folder / ".git/refs/heads").mkdir(parents=True)
        code, out, err = self.gate()
        self.assertEqual((code, out), (2, ""))
        self.assertIn("git commit stopped: no UML file and no image", err)
        self.assertEqual(self.gate("git status"), (0, "", ""))
        write(self.folder, {V + "plan.puml": "x", V + "plan.svg": "x"})
        self.assertEqual(self.gate(), (0, "", ""))

    def test_a_plan_that_breaks_a_rule_stops_the_commit(self):
        write(self.folder, {"patternlint.toml": 'pattern = "dfa-dag"\n', V + "plan.svg": "x",
                            V + "plan.puml": "@startuml\n[a] --> [b]\n[b] --> [c]\n[a] --> [c]\n@enduml\n"})
        code, _, err = self.gate()
        self.assertEqual(code, 2)
        self.assertIn("git commit stopped: a goes straight to c, but b already leads there", err)
        write(self.folder, {V + "plan.puml": "@startuml\n[a] --> [b]\n[b] --> [c]\n@enduml\n"})
        self.assertEqual(self.gate(), (0, "", ""))

    def test_old_repository_is_left_alone(self):
        write(self.folder, {".git/refs/heads/feature/one": "abc\n", "main.py": "", "sub/a.py": ""})
        self.assertEqual(self.gate(), (0, "", ""))
        self.assertEqual(self.gate(folder=self.folder / "sub"), (0, "", ""))

    def test_packed_and_worktree(self):
        write(self.folder, {".git/packed-refs": "abc refs/heads/main\n", "main.py": ""})
        self.assertEqual(self.gate()[0], 0)
        tree = self.folder.parent / "tree"
        write(tree, {".git": "gitdir: ../project/.git/worktrees/tree\n", "main.py": ""})
        self.assertEqual(self.gate(folder=tree)[0], 0)

    def test_a_project_that_follows_a_pattern(self):
        write(self.folder, {".git/refs/heads/main": "abc\n", "main.py": "", "patternlint.toml": ""})
        self.assertEqual(self.gate()[0], 0)                                     # an empty file sets nothing
        write(self.folder, {"patternlint.toml": 'pattern = "dfa-dag"\n'})
        self.assertEqual(self.gate()[0], 2)
        write(self.folder, {V + "graph.puml": "x", V + "graph.svg": "x"})
        self.assertEqual(self.gate()[0], 0)
        for name in ("graph.puml", "graph.svg"):
            os.utime(self.folder / V / name, (1, 1))
        self.assertIn("minutes older than main.py", self.gate()[2])

    def test_broken_settings_do_not_open_the_gate(self):
        write(self.folder, {".git/refs/heads/main": "abc\n", "main.py": "", "patternlint.toml": "pattern = "})
        self.assertEqual(self.gate()[0], 2)

    def test_strange_input(self):
        for text in ("", "{", "[]", "{}", '{"tool_input": null}', '{"tool_input": {"command": null}, "cwd": null}'):
            with self.subTest(text):
                self.assertEqual(run("gate", stdin=text), (0, "", ""))
        self.assertEqual(self.gate("cd /nothing/here && git push"), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
