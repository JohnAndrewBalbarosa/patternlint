"""Puts the drawings and what was found in the Job."""
from dataclasses import replace

from machine.job import Finding, Job
from machine.state import Outcome


def post(job: Job, groups: list[tuple[dict, dict[str, str]]], findings: list[Finding]) -> tuple[Job, Outcome]:
    if not groups:
        return replace(job, error="no .puml or .mmd files found here"), Outcome.Failed
    return replace(job, plans={path: text for _, texts in groups for path, text in texts.items()}, findings=tuple(findings)), Outcome.Checked
