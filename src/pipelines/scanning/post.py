"""Puts the facts in the Job and says which pattern to check."""
from dataclasses import replace

from machine.job import Job, Unit, Visuals
from machine.state import Outcome

PATTERNS = {"dfa-dag": Outcome.IsDfaDag, "controller-gateway": Outcome.IsControllerGateway}


def post(job: Job, pattern: str, units: tuple[Unit, ...], visuals: Visuals, plans: dict[str, str]) -> tuple[Job, Outcome]:
    if not units:
        return replace(job, error="no .py, .rs, .ts or .tsx files found here"), Outcome.Failed
    if pattern not in PATTERNS:
        known = " or ".join(PATTERNS)
        return replace(job, error=f'which pattern? Put pattern = "{known}" in patternlint.toml'), Outcome.Failed
    return replace(job, units=units, visuals=visuals, plans=plans, config=job.config | {"pattern": pattern}), PATTERNS[pattern]
