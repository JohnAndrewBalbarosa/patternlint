"""The picture of the state machine: one arrow for what every state shares, and no line through a box."""
import re
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from shared.nodes.draw_machine_map import draw_machine_map, find_shared_exit  # noqa: E402

STATES = ["Receiving", "Reading", "Drafting", "Sending", "Failing", "Answering", "Done"]
WORK = STATES[:4]
WORDS = {("Receiving", "Reading"): "Read", ("Receiving", "Drafting"): "Draft", ("Receiving", "Sending"): "Send", ("Drafting", "Sending"): "Ready",
         ("Sending", "Drafting"): "Retry", ("Reading", "Answering"): "Fetched", ("Drafting", "Answering"): "Kept", ("Sending", "Answering"): "Sent",
         ("Failing", "Answering"): "Handled", ("Answering", "Done"): "Answered"} | {(name, "Failing"): "Failed" for name in WORK}


class MachineMapTests(unittest.TestCase):
    def draw(self, words: dict) -> str:
        return "\n".join(draw_machine_map(STATES, words, 0)[0])

    def test_one_arrow_when_every_state_shares_it(self):
        self.assertEqual(find_shared_exit(STATES, WORDS), ("Failed", "Failing", set(WORK)))
        svg = self.draw(WORDS)
        self.assertEqual(len(re.findall(r"<title>[^<]*-&gt; Failing", svg)), 1)
        self.assertEqual(svg.count("<title>"), len(WORDS) - 3 + len(STATES))      # nothing else is left out

    def test_no_frame_when_one_state_goes_another_way(self):
        words = {pair: text for pair, text in WORDS.items() if pair != ("Reading", "Failing")}
        self.assertEqual(find_shared_exit(STATES, words)[1], "")
        self.assertEqual(self.draw(words).count("<title>"), len(words) + len(STATES))

    def test_a_broken_arrow_is_red(self):
        svg = "\n".join(draw_machine_map(STATES, WORDS, 0, frozenset({("Receiving", "Sending")}))[0])
        red = re.findall(r'<path class="e" style="stroke:#ff6b6b[^>]*><title>([^<]*)', svg)
        self.assertEqual(red, ["Receiving -&gt; Sending Send"])

    def test_a_flow_in_a_lower_row_stays_in_its_row(self):
        states = ["Start", "Aa", "Bb", "Cc", "Low", "Lower", "Lowest"]
        words = {("Start", "Aa"): "a", ("Start", "Bb"): "b", ("Start", "Low"): "l", ("Low", "Lower"): "m", ("Lower", "Lowest"): "n", ("Lowest", "Cc"): "c"}
        svg = "\n".join(draw_machine_map(states, words, 0)[0])
        row = {name: y for y, name in re.findall(r'y="(\d+)" width="\d+" height="\d+" rx="7"/><text[^>]*>(\w+)</text>', svg)}
        self.assertEqual(row["Low"], row["Lower"])
        self.assertEqual(row["Low"], row["Lowest"])

    def test_no_line_runs_through_a_box(self):
        svg = self.draw(WORDS)
        boxes = [tuple(map(int, m)) for m in re.findall(r'<rect class="b state" x="(\d+)" y="(\d+)" width="(\d+)" height="(\d+)"', svg)]
        self.assertEqual(len(boxes), len(STATES))
        for road in re.findall(r'<path class="e"[^>]* d="([^"]+)"', svg):
            x, y = 0.0, 0.0
            for step, one, two in re.findall(r"([MHV])(-?\d+)(?: (-?\d+))?", road):
                to = (float(one), float(two)) if step == "M" else (float(one), y) if step == "H" else (x, float(one))
                if step != "M":
                    for bx, by, wide, tall in boxes:
                        self.assertFalse(max(x, to[0]) > bx + 1 and min(x, to[0]) < bx + wide - 1
                                         and max(y, to[1]) > by + 1 and min(y, to[1]) < by + tall - 1, road)
                x, y = to


if __name__ == "__main__":
    unittest.main()
