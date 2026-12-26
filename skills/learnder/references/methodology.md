# Learnder methodology

Goal: the learner sees where every piece of the target comes from, what it receives, what it does and what it returns, by watching a minimal program grow into the target.

## Stage rules

1. **Stage 1 is tiny and runnable.** Usually one or two lines that print something.
2. **One new idea per stage.** Two terms are allowed only when one is useless without the other (`def` + `return`). If a stage needs three cards, split it.
3. **Every stage starts with a problem** that the previous stage cannot solve, written from the learner's point of view ("I want to…", "This breaks when…"). The new idea is the answer to that problem.
4. **Every stage is a complete program**, never a fragment. It runs on its own and prints something that shows the new idea working.
5. **No term before its card.** Anything the stage uses that has not appeared before needs a card, including Python syntax (decorators, comprehensions, `with`, `async`), built-ins and library calls.
6. **Make invisible things visible.** When a value's type or shape matters, print it (`type(x)`, `x.keys()`, the repr) before using it.
7. **Show the failure before the fix** when it teaches something (for example, print the first character of a string you expected to be a list).
8. **The last stage equals the target** exactly. If the target prints nothing useful, the previous stages carry the outputs.

## Ordering

- Inventory first: list every term in the target with its origin (syntax, built-in, standard library, third-party package, the project itself).
- Order by dependency: a term comes after everything it needs.
- Group into blocks: (A) prerequisite language features the target relies on; (B, C…) each library or layer, from the most basic to the most abstract.
- Start a block with a fresh program (`"diff_from": null`) when the previous code is unrelated. Point `diff_from` to an earlier stage when the new stage evolves that one, for example `@loud` → `@tool`.
- When an abstraction replaces code written by hand earlier, first build the manual version, then the abstraction, and add a `bridge` table that maps one to the other.

## Cards (origin · receives · does · returns)

- **Origin:** exactly where it comes from: "Python syntax", "built-in", "`json` (standard library)", "`langgraph.graph`", "defined here".
- **Receives:** the arguments or input, with types. For syntax, what goes in each slot.
- **Does:** one sentence about behavior. Mention surprises ("does NOT validate", "returns a new model").
- **Returns:** the value and its type. Use "nothing (statement)" for syntax that returns nothing.
- `tokens`: the exact source tokens to underline (`"invoke"`, `"@"`, `"f\""`, `"\"\"\""`). They are underlined on the stage's new lines.

## Problems, notes and challenges

- Keep the problem to one or two sentences.
- Notes link back to earlier stages ("this is stage 6 again") or forward ("stage 10 reads these annotations").
- Challenges ask the learner to predict an output or a failure. The answer must be checked (run it) before it is written.

## Granularity check

Before writing files, read the stage map and ask: could a beginner explain each stage's diff in one sentence? If not, split it. Long lessons (20–40 stages) are fine. Skipped steps are not.
