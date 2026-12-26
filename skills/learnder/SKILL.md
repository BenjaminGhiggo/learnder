---
name: learnder
description: "Trigger: learnder, explain this code step by step, from hello world, understand where each thing comes from. Build staged HTML lessons that grow code into a Python target."
license: MIT
metadata:
  author: BenjaminGhiggo
  version: "1.0"
---

## Activation Contract

Use when the user wants to understand existing Python code (a file, a package, a snippet) by growing it from a minimal program, stage by stage, with every term explained by origin, input, behavior and output. Do not use for writing new features or for a quick one-line answer.

## Hard Rules

- Follow `references/methodology.md` for every stage decision. Its rules are mandatory.
- Write lessons under `.learnder/<lesson-slug>/` at the project root. Never modify the user's code.
- Every stage is a complete, runnable program. The last stage is identical to the target.
- One new idea per stage. No term is used before a stage explains it with a card.
- Explanations use the user's language (`"lang"`); code keeps the target's identifiers.
- Never invent outputs: `verify.py` fills real outputs. Write expected outputs only for stages that cannot run.
- Before running stages that call paid APIs, ask the user. Otherwise pass `--offline`.

## Decision Gates

| Target shape | Stage shape |
|---|---|
| One file or snippet | `"code": "code/stage-NN.py"`; data files go in `code/` |
| Several modules | `"code": "code/stage-NN/"` + `"entry"`, one folder per stage |
| Reads `input()` | add `"stdin"` |
| Server, GUI, endless loop | `"run": false` + `"run_note"` |
| Needs API keys | `"requires": ["ENV_VAR"]` + expected output |
| Learner level unknown | ask once; otherwise add a prerequisites block |

## Execution Steps

1. Read the whole target. Save a snippet to `.learnder/<slug>/target.py`, or point `"target"` to a copy of the file or folder.
2. List every term (syntax, built-ins, imports, calls, patterns) with its origin, then order them by dependency.
3. Group the terms into blocks and stages. Show the user the stage map (number, title, new terms) and wait for approval.
4. Write the stage files and `lesson.json` following `references/lesson-schema.md`.
5. Run `python <skill-dir>/scripts/verify.py .learnder/<slug> --python <project interpreter>`. Fix stages until it reports 0 failed and 0 warnings.
6. Open `.learnder/<slug>/index.html` (`xdg-open`, `open` or `start`).

## Output Contract

Report the lesson path, the number of stages and blocks, how many outputs are real vs expected and why, and any stage the user should run manually.

## References

- `references/methodology.md`: how to split code into stages and write problems, cards and challenges.
- `references/lesson-schema.md`: `lesson.json` fields and folder layout.
- `scripts/render.py`, `scripts/verify.py`: generate HTML and run stages (standard library only).
- `../../examples/langgraph-agent/`: a complete 25-stage lesson.
