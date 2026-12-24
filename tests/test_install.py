"""install and uninstall. Always in temp folders: the real ~/.claude and ~/.local/bin are never touched."""
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from projects import ROOT, run

OTHERS = {"model": "opus", "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "beep"}]}],
                                     "PostToolUse": [{"matcher": "Bash", "hooks": [{"type": "command", "command": "note é"}]}]}}


class Install(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.home = Path(folder.name).resolve()
        self.claude = self.home / "claude config"
        self.claude.mkdir()
        self.settings = self.claude / "settings.json"
        patch = mock.patch.dict(os.environ, {"HOME": str(self.home), "CLAUDE_CONFIG_DIR": str(self.claude)})
        patch.start()
        self.addCleanup(patch.stop)
        # a .env in the package wins over the environment, so these tests must not run beside one
        self.assertFalse((ROOT / ".env").exists(), "move .env away: it would point these tests at a real Claude folder")
        self.assertEqual(Path("~").expanduser(), self.home)

    def do(self, command: str):
        return run(command, "--no-claude-test")

    def files(self) -> dict[str, str]:
        return {str(p.relative_to(self.home)): "" if p.is_symlink() or p.is_dir() else p.read_text() for p in sorted(self.home.rglob("*"))}

    def test_install_twice_and_take_out(self):
        self.settings.write_text(json.dumps(OTHERS))
        self.settings.chmod(0o600)
        self.assertEqual(self.do("install")[0], 0)
        first = self.files()
        self.assertEqual(self.do("install")[0], 0)
        self.assertEqual(self.files(), first)
        now = json.loads(self.settings.read_text())
        commands = [h["command"] for groups in now["hooks"].values() for g in groups for h in g["hooks"]]
        self.assertEqual(sorted(c.split("/")[-1] for c in commands), ["beep", "note é", "patternlint gate", "patternlint hook", "patternlint hook"])
        self.assertEqual((now["model"], self.settings.stat().st_mode & 0o777), ("opus", 0o600))
        link = self.home / ".local/bin/patternlint"
        self.assertEqual(link.resolve(), (ROOT / "bin/patternlint").resolve())
        self.assertEqual(json.loads((self.claude / "settings.json.bak-patternlint").read_text()), OTHERS)
        self.assertEqual(self.do("uninstall")[0], 0)
        self.assertEqual(json.loads(self.settings.read_text()), OTHERS)
        self.assertFalse(link.is_symlink() or (self.claude / "skills").exists())
        self.assertEqual(self.do("uninstall")[0], 0)

    def test_first_backup_stays(self):
        self.settings.write_text("{}")
        self.do("install")
        self.settings.write_text(json.dumps(json.loads(self.settings.read_text()) | {"model": "new"}))
        self.do("install")
        self.assertEqual((self.claude / "settings.json.bak-patternlint").read_text(), "{}")

    def test_no_trace_when_there_was_nothing(self):
        self.assertEqual(self.do("install")[0], 0)
        self.assertEqual(self.do("uninstall")[0], 0)
        self.assertEqual([p for p in self.files() if not p.startswith(".local")], ["claude config"])
        self.assertEqual(list((self.home / ".local/bin").iterdir()), [])

    def test_a_problem_changes_nothing(self):
        for text in ("{bad", "[]", '{"hooks": []}', '{"hooks": {"Stop": {}}}', '{"hooks": {"Stop": ["x"]}}', '{"hooks": {"Stop": [{"hooks": "x"}]}}'):
            for command in ("install", "uninstall"):
                with self.subTest(text, command=command):
                    self.settings.write_text(text)
                    before = self.files()
                    code, _, err = self.do(command)
                    self.assertEqual((code, self.files()), (2, before))
                    self.assertIn("nothing was changed", err)

    def test_another_program_or_no_claude(self):
        program = self.home / ".local/bin/patternlint"
        program.parent.mkdir(parents=True)
        program.write_text("mine")
        self.assertEqual((self.do("install")[0], program.read_text()), (2, "mine"))
        self.assertEqual((self.do("uninstall")[0], program.read_text()), (0, "mine"))
        self.claude.rmdir()
        self.assertEqual(self.do("install")[0], 2)

    def test_settings_that_are_a_link(self):
        real = self.home / "dotfiles.json"
        real.write_text(json.dumps(OTHERS))
        self.settings.symlink_to(real)
        self.do("install")
        self.assertTrue(self.settings.is_symlink())
        self.assertIn("patternlint gate", real.read_text())
        self.do("uninstall")
        self.assertEqual(json.loads(real.read_text()), OTHERS)


if __name__ == "__main__":
    unittest.main()
