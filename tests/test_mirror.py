"""Code and drawing are judged the same: break the code, draw it, and the drawing must break the same rules."""
import json
import tempfile
import tomllib
import unittest
from pathlib import Path

from projects import BASES, ROOT, run, write
from test_rules import CASES

MIRRORED = set(tomllib.loads((ROOT / "src/config/defaults.toml").read_text())["drawing_rules"])
STEPS = ("@startuml machine", "[*] --> Receiving", "Receiving --> Sending", "Sending --> Done", "Done --> [*]", "@enduml",
         "@startuml receiving", "[pre] --> [check_author]", "[check_author] --> [post]", "@enduml",
         "@startuml sending", "[pre] --> [post]", "@enduml")


def both(files: dict) -> tuple[set[str], set[str]]:
    """(rules the code breaks, rules its drawing breaks), only those a drawing can show. A library (uses requests) is not in it."""
    with tempfile.TemporaryDirectory() as folder:
        write(folder, files)
        code = json.loads(run("check", folder, "--json", "--no-draw")[1])["findings"]
        run("graph", folder)
        drawn = json.loads(run("uml", str(Path(folder, "docs/visuals/graph.puml")), "--json")[1])["findings"]
        return {f["rule"] for f in code if not f["message"].startswith("uses ")} & MIRRORED, {f["rule"] for f in drawn} & MIRRORED


class Mirror(unittest.TestCase):
    def test_every_mirrored_rule(self):
        self.assertLessEqual(MIRRORED, set(CASES))
        for rule in sorted(MIRRORED):
            for number, (base, bad, good, *_) in enumerate(CASES[rule]):
                for changes in (bad, good):
                    with self.subTest(rule, base=base, number=number, bad=changes is bad):
                        code, drawn = both(BASES[base] | changes)
                        self.assertEqual(code, drawn)

    def findings(self, *lines: str) -> list[str]:
        """What a plan breaks before there is any code."""
        with tempfile.TemporaryDirectory() as folder:
            write(folder, {"patternlint.toml": 'pattern = "dfa-dag"\n', "docs/visuals/plan.puml": "\n".join(lines) + "\n"})
            return [f"{f['rule']}:{f['line']}" for f in json.loads(run("uml", folder, "--json")[1])["findings"]]

    def test_a_plan_with_short_names(self):
        self.assertEqual(self.findings(*STEPS), [])
        change = lambda old, new: [line.replace(old, new) for line in STEPS]
        self.assertEqual(self.findings(*change("check_author", "author")), ["dag/node-verb:8"])
        self.assertEqual(self.findings(*change("@startuml sending", "@startuml mailing")), ["dag/state-no-pipeline:3", "dag/pipeline-no-state:12"])
        self.assertEqual(self.findings(*change("[check_author] --> [post]", "")), ["dag/pipeline-parts:8"])
        self.assertEqual(self.findings(*change("[pre] --> [post]", "[pre] --> [post]\n[pre] --> [load_page]")), ["dag/node-not-reaching-post:11"])
        self.assertEqual(self.findings(*(line.replace("Sending", "Send").replace("sending", "send") for line in STEPS)), ["dag/state-name:3"])

    def test_only_the_machine_is_drawn(self):
        self.assertEqual(self.findings(*STEPS[:6]), [])


if __name__ == "__main__":
    unittest.main()
