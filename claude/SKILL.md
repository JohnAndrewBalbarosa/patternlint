---
name: patternlint
description: Check code against its design pattern with the deterministic patternlint tool - file structure, file names, thread tags, arrows between files, controller/gateway levels, DFA + DAG pipelines, effects only in post, no many-to-many - and UML drawings (.puml, .mmd) for triangles, loops and dead ends. Use when the user types /patternlint, asks to "lint check" the architecture, design pattern or a UML diagram, asks which files are or can be threaded, or after writing or moving files in a project that has a patternlint.toml.
---

# patternlint

The tool decides, not you. Run it, report what it says, and never call code clean without running it.

1. Run `patternlint check <path>` (the path the user gave, else the project you are working in).
   `patternlint threads <path>` answers questions about threads, `patternlint flow <path>` shows the workflow,
   `patternlint explain <rule>` gives the reason and the fix.
   `patternlint uml <path>` checks drawings (.puml, .mmd), also without code. Run it on every UML you draw, before
   you show it. Drawings follow the same rules as code (the format is that of `graph.puml`). `uml/not-checked` means nobody checked that part: say so.
2. No `patternlint.toml` yet: the tool picks the pattern from the folder names. If it asks which pattern, look at the
   code and ask the user; write the file only when they agree.
   - `controller-gateway`: main_controller -> its sub-controllers, main_gateway -> its sub-gateways, and one crossing: main_controller -> main_gateway. Subs return data up to their own main and never cross. No mediator.
   - `dfa-dag`: main runs a state machine and knows no pipeline; `machine/pipelines` maps each state to the pipeline of the same name (State.Drafting -> pipelines/drafting/); each pipeline is a DAG `pre -> nodes -> post`, effects only in `post`, direct
     links only through `mediators/<job>_mediator`.
3. Group the report by rule, most serious first, in the user's language, with file:line. Say what the smallest fix is.
4. Fix only when asked. Fix the code, not the check: do not add allow comments, change severities or save a baseline
   unless the user says so. Run the check again after fixing and give the real numbers.

A `git` or `gh` command stopped by `patternlint gate` means the project has no agreed picture yet, an old one, or a drawing that breaks a rule.
Do not work around it and do not make an empty or token file to pass:
- No code yet: draw the plan with the user, get their yes, then save it as `docs/visuals/plan.puml` and `plan.svg`.
- Code already there: run `patternlint check` (it draws `docs/visuals/` again), then repeat the command.

"Can thread" means no evidence against it was found. Say that instead of promising thread safety.
Tool, tests and diagrams: ~/projects/patternlint (docs/index.html).
