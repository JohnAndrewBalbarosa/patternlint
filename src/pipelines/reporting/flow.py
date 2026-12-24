"""Reporting: turn the findings into an answer."""
from pipelines.reporting import post, pre
from pipelines.reporting.build_answer import build_answer
from pipelines.reporting.build_graph import build_graph
from pipelines.reporting.filter_findings import filter_findings
from pipelines.reporting.load_baseline import load_baseline


def reporting(job, ports):
    result = pre.pre(job)
    accepted = load_baseline(result, ports.read)
    findings = filter_findings(result, accepted)
    answer = build_answer(result, findings)
    pictures = build_graph(result, findings)
    return post.post(job, answer, findings, pictures, ports.write)
