"""Collects the findings into the Job."""
from dataclasses import replace

from machine.job import Finding, Job
from machine.state import Outcome


def post(job: Job, threads: tuple, groups: list[list[Finding]]) -> tuple[Job, Outcome]:
    thread_findings, table = threads
    findings = tuple(f for group in (*groups, thread_findings) for f in group)
    return replace(job, findings=findings, threads=table), Outcome.Checked
