# patternlint

Checks that code really follows its design pattern: folders, file names, arrows between files, the DAG inside each
state, side effects, and thread tags. Same input, same answer: it only reads code, no AI and no network.
Python 3.11+ and nothing to install.

```
patternlint check [PATH]            errors and how to fix them (exit code 1 when there are errors)
patternlint threads [PATH]          which files use threads, could use them, or must run one at a time
patternlint flow [PATH]             the workflow, read from the code
patternlint graph [PATH]            the workflow and the files as an SVG picture
patternlint uml [PATH]              check the drawings themselves: a folder, or one .puml or .mmd file
patternlint gate                    for the git hook, see "Pictures are required"
patternlint rules                   every rule
patternlint explain dag/flow-cycle  why a rule exists and how to fix it
```

## Two patterns

| Pattern | Rules | Shape |
|---|---|---|
| `controller-gateway` | `cg/*` | `main_controller` calls its sub-controllers, `main_gateway` calls its sub-gateways, and only the two mains are connected. One level at a time; results go back up as return values. |
| `dfa-dag` | `dag/*` | `main` runs a state machine. `machine/pipelines` gives every state the pipeline with the same name, and `main` knows none of them. Every pipeline is one DAG (`pre -> nodes -> post`), only `post` lets something out. |

`common/*` rules hold for both: names, thread tags, cycles, many-to-many, and shortcuts (A calls B, B calls C, and A also
calls C). When two parts of a `dfa-dag` project really must talk directly, put a mediator between them in `mediators/`,
with the reason on top: `direct: a <-> b: why`.

`docs/index.html` shows every rule as a drawing you can click (text in Taglish). `examples/` has one project per pattern.

## Drawings are checked too

`uml/*` rules read PlantUML and Mermaid: no triangles, no many-to-many, loops only in a state machine, and every state
can be reached and can reach the end. They run on your own drawings in `docs/visuals/` with every check, after an edit
by Claude, and before a commit. `patternlint uml` also works without code. `dag/state-shortcut` is the same triangle
rule for the transitions in `machine/gate`, and the picture shows those arrows in red.

**The mirror.** A drawing is turned into the same facts as code, and the same functions check both, so a rule cannot
mean one thing in code and another in a plan. `drawing_rules` in `src/config/defaults.toml` lists the code rules that
also run on drawings, under the same name: places and names of files, state names, one pipeline per state, `pre -> nodes
-> post`, and who may call whom. Put all diagrams of a plan in one file, in the format of `graph.puml`: `@startuml machine`,
one `@startuml <state>` for every pipeline, and `@startuml files`. Rules without a mirror need the code itself: effects,
libraries, threads, functions, and changes to the Job. `tests/test_mirror.py` breaks code, draws it, and compares.

`plan.svg` must show every box of `plan.puml` (`uml/image-differs`). Arrows inside a picture are not read.

Between states, three arrows are fine because they do not enter a flow half way: to the end or a state that only leads
to the end, to an exit shared by most states (four or more, and more than half), and back to an earlier state.
Inside a pipeline a later step may use what an earlier one returned, so only loops are checked there.
Sequence and class diagrams are not read; that is reported as `uml/not-checked`. A PNG is not read either.

## Thread tags

| Meaning | Rust, TypeScript | Python |
|---|---|---|
| starts threads itself | `resize.threaded.rs` | `resize_threaded.py` |
| safe to run in many threads | `check_author.threadsafe.rs` | `check_author_threadsafe.py` |

Rust needs `#[path = "resize.threaded.rs"] mod resize;`. The linter checks the tag against the code.
It looks for evidence of a problem, so "can thread" means nothing was found, not that it is proven.

## Settings: `patternlint.toml` in the project

```toml
pattern = "dfa-dag"
root = "src"
exclude = ["generated/*"]

[dfa-dag]
terminal = ["Done"]
parked = ["Waiting"]

[severity]
"dag/node-verb" = "off"     # error | warning | hint | off
```

Allow one line, with a reason: `# patternlint: allow common/vague-name the framework needs this name`.
In an old project, run `patternlint check --save-baseline` once. After that only new problems are reported.

## Install

You need Python 3.11+, Linux or macOS, and Claude Code if you want the hooks. To use only the linter, skip this and run
`bin/patternlint`. The installer adds a link in `~/.local/bin`, a skill, and three hooks in Claude's `settings.json`.

```
git clone https://github.com/JohnAndrewBalbarosa/patternlint && cd patternlint
./install.sh        checks the package, sets it up, reads it back, then lets Claude try it once
./uninstall.sh      takes it out again
```

It finds Claude's folder by itself: `CLAUDE_CONFIG_DIR` in `.env` (see `.env.example`), then in the environment, then
`~/.claude`. If the check before setup fails, nothing is changed. If a check after it
fails, the files stay and it says which line failed; `./uninstall.sh` takes them out. Your first `settings.json` is kept as `settings.json.bak-patternlint`.
The try-out starts Claude Haiku for one small edit; `./install.sh --no-claude-test` skips it.

## Pictures are required

Every project keeps its pictures in `docs/visuals/`:

| File | From |
|---|---|
| `plan.puml` (or `.mmd`) and `plan.svg` (or `.png`) | you, before there is code: the plan that was agreed on |
| `graph.puml`, `graph.svg`, `index.html` | patternlint, drawn from the code on every check and after every edit by Claude |

`patternlint gate` runs before Claude's `git commit`, `git push`, `gh repo create`, `gh pr create` and `gh release create`.
It stops them when there is no UML file and image, or when they are more than 5 minutes older than the code.
It looks at projects with a `patternlint.toml` and at repositories without a first commit. Older ones are left alone.
Of pictures only names and dates are compared. A plan in `.puml` or `.mmd` must also have no `uml/*` errors.

## A new pattern

1. `src/pipelines/checking_<name>/` with `flow`, `pre`, its checks and `post`
2. one state and outcome in `machine/state.py`, two lines in `machine/gate.py`, one in `machine/pipelines.py`
3. its name in `pipelines/scanning/post.py`, its rules in `config/rules/<prefix>.toml`

patternlint follows the `dfa-dag` pattern itself: `patternlint check` in this folder must stay at 0 errors.
Tests: `python3 -m unittest discover -s tests`.

## Limits

- Rust and TypeScript are read by their brackets and imports, not by a compiler. Macros can hide things.
- `common/shortcut` finds a lot in code that was not written for these patterns. Start with a baseline there.
- Tested on Linux with Python 3.13 only. The Rust example shows the shape and was never compiled.

MIT license, see `LICENSE`.
