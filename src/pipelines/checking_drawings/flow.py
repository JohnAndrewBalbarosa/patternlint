"""CheckingDrawings: the UML files themselves, with or without code."""
from pipelines.checking_drawings import post, pre
from pipelines.checking_drawings.check_groups import check_groups
from pipelines.checking_drawings.load_drawings import load_drawings


def checking_drawings(job, ports):
    asked = pre.pre(job)
    groups = load_drawings(asked, ports.read)
    findings = check_groups(groups)
    return post.post(job, groups, findings)
