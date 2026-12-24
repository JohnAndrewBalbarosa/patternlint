"""Builds the small job Claude gets. A picture appears in the folder only if our hook really ran."""


def build_trial(now: dict, options: dict) -> dict:
    if options["command"] == "uninstall" or options["no_claude_test"] or not now["has_claude"]:
        return {}
    return {
        "prompt": "Use the Write tool to create first.py in the current folder with exactly this one line: "
                  "import second  Then stop. Do not do anything else.",
        "files": {"patternlint.toml": 'pattern = "controller-gateway"\n[severity]\n"cg/missing-main" = "off"\n"cg/library-cross" = "off"\n',
                  "second.py": "VALUE = 1\n"},
        "look_for": "docs/visuals/graph.svg",
    }
