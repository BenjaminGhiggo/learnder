#!/usr/bin/env python3
"""Run every stage of a Learnder lesson and store its real output in lesson.json.

A stage is compiled only (never run) when it sets "run": false (servers, GUIs,
endless loops) or when an env var listed in "requires" is missing. Those keep
their expected output. "stdin" is fed to the program when present. The lesson
is re-rendered afterwards.

Usage:
    python verify.py <learnder-dir>/<lesson> [--python PATH] [--timeout SECONDS] [--offline]
"""
from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402


def python_files(lesson_dir: Path, stage: dict) -> list[Path]:
    path = lesson_dir / stage["code"]
    if path.is_file():
        return [path]
    return [p for p in sorted(path.rglob("*.py")) if not render.SKIP_DIRS & set(p.relative_to(path).parts)]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lesson", type=Path)
    ap.add_argument("--python", default=sys.executable, help="interpreter with the lesson's dependencies")
    ap.add_argument("--timeout", type=int, default=120)
    ap.add_argument("--offline", action="store_true", help="never run stages with \"requires\" (paid APIs), even if the env vars exist")
    args = ap.parse_args()

    lesson_dir = args.lesson.resolve()
    lesson_file = lesson_dir / "lesson.json"
    lesson = json.loads(lesson_file.read_text(encoding="utf-8"))
    failed = 0

    for st in sorted(lesson["stages"], key=lambda s: s["n"]):
        n = f"{st['n']:02d}"
        bad = False
        for f in python_files(lesson_dir, st):
            try:
                compile(f.read_text(encoding="utf-8"), str(f), "exec")
            except SyntaxError as e:
                print(f"FAIL  {n} syntax error: {e}")
                bad = True
        if bad:
            failed += 1
            continue

        missing = st.get("requires", []) if args.offline else [v for v in st.get("requires", []) if not os.environ.get(v)]
        if st.get("run") is False or missing:
            why = "run: false" if st.get("run") is False else ("offline" if args.offline else f"missing {', '.join(missing)}")
            print(f"SKIP  {n} compiled only ({why})")
            st.setdefault("output", {})["kind"] = "expected"
            continue

        path = lesson_dir / st["code"]
        cwd, script = (path.parent, path.name) if path.is_file() else (path, st.get("entry", "main.py"))
        try:
            proc = subprocess.run([args.python, script], cwd=cwd, input=st.get("stdin", ""),
                                  capture_output=True, text=True, timeout=args.timeout)
        except subprocess.TimeoutExpired:
            print(f"FAIL  {n} timed out after {args.timeout}s (use \"run\": false for servers or endless programs)")
            failed += 1
            continue
        if proc.returncode != 0:
            last = (proc.stderr.strip().splitlines() or ["(no stderr)"])[-1]
            print(f"FAIL  {n} exit {proc.returncode}: {last}")
            failed += 1
            continue
        st["output"] = {"kind": "real", "text": proc.stdout.rstrip("\n")}
        print(f"OK    {n} {st['slug']}")

    lesson_file.write_text(json.dumps(lesson, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    warnings = render.render_all(lesson_dir)
    for w in warnings:
        print(f"WARNING: {w}")
    print(f"\n{len(lesson['stages'])} stages, {failed} failed, {len(warnings)} warnings")
    return 1 if failed or warnings else 0


if __name__ == "__main__":
    sys.exit(main())
