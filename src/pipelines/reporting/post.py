"""Shows the answer and sets the exit code: 0 clean, 1 problems, 2 could not run (or stop Claude, for the hook)."""
from dataclasses import replace

from machine.job import Job
from machine.state import Outcome


def post(job: Job, answer: str, findings, pictures, write) -> tuple[Job, Outcome]:
    errors = any(f.severity == "error" for f in findings.shown)
    if job.answer:
        code = job.exit_code
    elif job.command in ("hook", "gate"):
        code = 2 if errors else 0
    elif job.error:
        code = 2
    elif job.command == "explain":
        code = 0 if job.options["rule"] in job.rules else 2
    else:
        code = 1 if errors and job.command in ("check", "uml") else 0
    if pictures.files:
        try:
            write.save_visuals(pictures.folder, pictures.files)
            answer = f"Drew {', '.join(pictures.files)} in {pictures.folder}" if job.command == "graph" else answer
        except OSError as error:            # a hook must not stop Claude for this
            write.warn(f"patternlint: the pictures could not be saved: {error}")
            answer, code = "" if job.command == "graph" else answer, code if job.command == "hook" else 2
    if job.options.get("save_baseline") and not job.error:
        write.save_baseline(job.config["project"], findings.keys)
        write.show(f"Accepted {len(findings.keys)} problems. Only new ones will be reported.")
        code = 0
    elif answer:
        (write.warn if job.error or job.command in ("hook", "gate") else write.show)(answer)
    return replace(job, exit_code=code), Outcome.Reported
