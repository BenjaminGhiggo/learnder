# Learnder

Understand any Python code by watching it grow from a hello world.

Learnder is a Claude Code skill. You point it at code you want to understand, and it builds a lesson: a chain of small, runnable programs. Stage 1 prints something. Each later stage adds **one** idea to solve a problem the previous stage could not. The last stage is your code, unchanged.

Every new term gets a card with four colored fields:

| 🔵 Origin | 🟠 Receives | 🟣 Does | 🟢 Returns |
|---|---|---|---|
| where it comes from | what goes in | what it does | what comes out |

Lessons are static HTML pages. They work offline and need no server.

- **Diffs:** each stage shows what changed from the previous one (green = new, red = removed). Toggle between changes and full code.
- **Linked cards:** click an underlined term in the code to jump to its card.
- **Real outputs:** every stage is executed and its real output is shown. Stages that need API keys or never end are marked as expected output.
- **Predict first:** challenges ask you to predict an output before you reveal the answer.
- **Progress:** move with the ← → keys, mark stages as understood, and see your progress on the lesson map.

## Install

### Claude Code plugin (recommended)

```text
/plugin marketplace add BenjaminGhiggo/learnder
/plugin install learnder@learnder
```

To get updates later: `/plugin marketplace update learnder`.

### Manual (skill only)

```bash
git clone https://github.com/BenjaminGhiggo/learnder.git
cp -r learnder/skills/learnder ~/.claude/skills/learnder
```

Requirements: Python 3.9+. The scripts use only the standard library.

## Use

In any project, ask Claude:

```text
learnder: explain src/agent.py step by step
```

Claude will:

1. Read the code and list every term it uses.
2. Show you a stage map (blocks, stages, new terms) and wait for your approval.
3. Write the lesson under `.learnder/<lesson>/`, run every stage and fix the ones that fail.
4. Open `.learnder/<lesson>/index.html`.

It handles single files, multi-file packages, programs that read `input()`, and servers or endless loops (compiled but not run). Stages that call paid APIs only run if you agree.

## Try the example

A 25-stage lesson that goes from an f-string to a LangGraph agent with tools:

```bash
python skills/learnder/scripts/render.py examples
xdg-open examples/langgraph-agent/index.html   # macOS: open, Windows: start
```

## Layout

```
.claude-plugin/          plugin + marketplace manifests
skills/learnder/
├── SKILL.md             instructions Claude follows
├── references/          methodology and lesson.json schema
├── scripts/             render.py (HTML) and verify.py (runs stages)
└── assets/              CSS and JS shared by every lesson
examples/langgraph-agent lesson source: lesson.json, code/, target.py
```

## License

MIT
