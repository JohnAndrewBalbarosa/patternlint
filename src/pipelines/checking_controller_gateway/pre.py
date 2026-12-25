"""Gives each file its side, group and level."""
from machine.job import Job
from shared.nodes.gateway_project import GatewayProject, gateway_project


def pre(job: Job) -> GatewayProject:
    return gateway_project(job.units, job.config, job.visuals, job.plans)
