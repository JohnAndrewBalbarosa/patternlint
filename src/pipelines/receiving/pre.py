"""Takes only the command line out of the Job."""
from machine.job import Job


def pre(job: Job) -> list[str]:
    return list(job.argv)
