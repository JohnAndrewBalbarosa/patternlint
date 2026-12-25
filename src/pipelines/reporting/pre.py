"""Takes what the report needs out of the Job."""
from dataclasses import dataclass

from machine.job import Finding, Job, ThreadStatus, Unit, Visuals


@dataclass(frozen=True)
class Result:
    command: str
    options: dict
    config: dict
    rules: dict
    units: tuple[Unit, ...]
    findings: tuple[Finding, ...]
    threads: tuple[ThreadStatus, ...]
    error: str
    visuals: Visuals | None
    answer: str
    plans: dict[str, str]


def pre(job: Job) -> Result:
    return Result(job.command, job.options, job.config, job.rules, job.units, job.findings, job.threads, job.error, job.visuals,
                  job.answer, job.plans)
