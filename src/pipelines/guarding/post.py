"""Puts what was found in the Job."""
from dataclasses import replace

from machine.job import Finding, Job
from machine.state import Outcome


def post(job: Job, findings: list[Finding]) -> tuple[Job, Outcome]:
    return replace(job, findings=tuple(findings)), Outcome.Guarded
