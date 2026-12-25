"""Checks the drawings of each project with its own settings."""
from machine.job import Finding
from shared.nodes.check_plans import check_plans


def check_groups(groups: list[tuple[dict, dict[str, str]]]) -> list[Finding]:
    return [finding for config, texts in groups for finding in check_plans(texts, config)]
