"""Reads the command line."""
import argparse

COMMANDS = {
    "check": "check the code against its design pattern",
    "threads": "show which files use threads, could use them, or must run one at a time",
    "flow": "draw the workflow as text: the machine and its DAGs, or the drill-down tree",
    "graph": "draw the workflow and the files as an SVG picture",
    "uml": "check the drawings themselves: every .puml and .mmd file in a folder, or one file",
    "gate": "stop git and gh when the project has no picture yet, or an old one (reads the hook input from stdin)",
    "install": "set up the command, the /patternlint skill and the hooks for Claude Code, then test them",
    "uninstall": "take out what install added",
    "rules": "list every rule, grouped by pattern",
    "explain": "explain one rule",
    "hook": "check the file Claude just edited and redraw the graph (reads the hook input from stdin)",
}


def pick_command(argv: list[str]) -> dict:
    parser = argparse.ArgumentParser(prog="patternlint", description="Checks that code follows its design pattern.")
    commands = parser.add_subparsers(dest="command", required=True, metavar="COMMAND")
    for name, text in COMMANDS.items():
        sub = commands.add_parser(name, help=text, description=text)
        if name in ("check", "threads", "flow", "graph", "uml"):
            sub.add_argument("path", nargs="?", default=".")
            sub.add_argument("--config", help="use this patternlint.toml instead of the one in the project")
            sub.add_argument("--json", action="store_true", help="machine readable output")
        if name == "graph":
            sub.add_argument("--out", help="save only the SVG, to this file")
        if name == "check":
            sub.add_argument("--hints", action="store_true", help="also show hints")
            sub.add_argument("--no-draw", action="store_true", help="only check the pictures, do not draw them again")
            sub.add_argument("--save-baseline", action="store_true", help="accept what is there now, report only new problems")
            sub.add_argument("--no-baseline", action="store_true", help="show accepted problems too")
        if name in ("install", "uninstall"):
            sub.add_argument("--no-claude-test", action="store_true", help="skip the test that starts Claude")
        if name == "explain":
            sub.add_argument("rule", help="for example dag/effect-outside-post")
    return vars(parser.parse_args(argv))
