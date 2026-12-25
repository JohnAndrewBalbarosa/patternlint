"""Gives each file its role, so the checks do not have to look at folders again."""
from machine.job import Job
from shared.nodes.dag_project import DagProject, dag_project


def pre(job: Job) -> DagProject:
    return dag_project(job.units, job.config, job.visuals, job.plans)
