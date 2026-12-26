# lesson.json schema

## Folder layout

```
.learnder/
├── index.html                 # generated: all lessons
├── assets/                    # generated: copied from the skill
└── <lesson-slug>/
    ├── lesson.json            # written by the agent
    ├── target.py | target/    # copy of the code being explained
    ├── code/
    │   ├── stage-01.py        # single-file stages (data files can sit here)
    │   └── stage-07/          # or multi-file stages: one folder per stage
    │       ├── main.py
    │       └── models.py
    ├── index.html             # generated: lesson map
    └── 01-<block-id>/NN-<stage-slug>.html   # generated: one page per stage
```

Edit only `lesson.json`, `target*` and `code/`. Everything else is regenerated.

## Lesson fields

| Field | Required | Meaning |
|---|---|---|
| `slug` | yes | folder name, kebab-case |
| `title`, `subtitle` | yes / no | shown on the map |
| `lang` | no | `"es"` (default) or `"en"`: UI language |
| `target` | yes | `"target.py"` or `"target"` (folder) |
| `intro`, `prerequisites` | no | inline Markdown: `` `code` `` and `**bold**` |
| `setup` | no | list of shell commands (install, env vars) |
| `blocks` | yes | `[{ "id", "title", "summary" }]`, in order |
| `stages` | yes | see below |

## Stage fields

| Field | Required | Meaning |
|---|---|---|
| `n` | yes | 1, 2, 3… |
| `block` | yes | a block `id` |
| `slug`, `title` | yes | page file name and heading |
| `problem` | yes (except stage 1) | why this stage exists |
| `code` | yes | `"code/stage-NN.py"` or `"code/stage-NN/"` |
| `entry` | multi-file | the file to run, for example `"main.py"` |
| `diff_from` | no | stage to diff against; default previous; `null` means a new program |
| `terms` | yes | cards: `{ "id", "label", "tokens": [...], "origin", "receives", "does", "returns" }` |
| `notes` | no | list of inline Markdown paragraphs |
| `bridge` | no | `{ "caption", "headers": [...], "rows": [[...]] }` |
| `challenge` | no | `{ "question", "answer" }` |
| `stdin` | no | text fed to the program |
| `run` / `run_note` | no | `false` = compile only (server, GUI, endless loop) |
| `requires` | no | env vars needed to run, such as `["OPENAI_API_KEY"]` |
| `output` | auto | `{ "kind": "real" \| "expected", "text" }`; `verify.py` writes `real`. Write `expected` by hand only for stages that cannot run. |

## Commands

```bash
python <skill-dir>/scripts/verify.py .learnder/<slug> --python .venv/bin/python [--offline]
python <skill-dir>/scripts/render.py .learnder          # re-render without running
```
