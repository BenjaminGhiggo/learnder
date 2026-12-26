#!/usr/bin/env python3
"""Render Learnder lessons (lesson.json + stage files) into static HTML pages.

Usage:
    python render.py <learnder-dir>            # renders every lesson in .learnder/
    python render.py <learnder-dir>/<lesson>   # renders one lesson

Only the standard library is used. Pages work offline (file://).
"""
from __future__ import annotations

import argparse
import builtins
import difflib
import html
import io
import json
import keyword
import re
import shutil
import sys
import tokenize
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
ASSETS_SRC = SKILL_ROOT / "assets"
BUILTIN_NAMES = set(dir(builtins))
STRING_TOKENS = {"STRING", "FSTRING_START", "FSTRING_MIDDLE", "FSTRING_END"}
MAIN = "__main__"  # key used for single-file stages
SKIP_DIRS = {"__pycache__", ".venv", "venv", ".mypy_cache", ".pytest_cache"}
FIELDS = ["origin", "receives", "does", "returns"]

STRINGS = {
    "es": {
        "origin": "Origen", "receives": "Recibe", "does": "Hace", "returns": "Devuelve",
        "stage": "Etapa", "of": "de", "problem": "Problema", "new_terms": "Términos nuevos",
        "click_hint": "clic en el término subrayado del código", "changes": "Cambios", "full": "Completo",
        "copy": "Copiar", "copied": "Copiado ✓", "run_it": "Ejecútalo", "output": "Salida",
        "real": "Salida real · verificada", "expected": "Salida esperada · no ejecutada",
        "requires": "requiere", "not_run": "no se ejecuta automáticamente", "no_output": "(sin salida)",
        "predict": "🔮 Predice antes de ejecutar", "answer": "Ver respuesta", "map": "Mapa",
        "mark": "Marcar como entendida", "marked": "Entendida ✓", "new_program": "Programa nuevo: todo el código es nuevo.",
        "changes_from": "Cambios respecto a la etapa", "comes_from": "viene de la etapa",
        "new_line": "línea nueva", "removed_line": "línea quitada", "stages": "etapas", "lesson": "Lección",
        "start": "Empezar por la etapa 1 →", "resume": "Continuar", "target": "Código objetivo",
        "target_hint": "Esto es lo que vas a entender al final", "before": "Antes de empezar",
        "block": "Bloque", "understood": "entendidas", "lessons_title": "Lecciones de este proyecto",
        "lessons_lead": "Cada lección parte de un programa mínimo y crece etapa por etapa hasta llegar al código real.",
        "unchanged": "sin cambios", "new_file": "archivo nuevo", "removed_file": "archivo eliminado",
        "stdin": "Entrada (stdin)",
    },
    "en": {
        "origin": "Origin", "receives": "Receives", "does": "Does", "returns": "Returns",
        "stage": "Stage", "of": "of", "problem": "Problem", "new_terms": "New terms",
        "click_hint": "click an underlined term in the code", "changes": "Changes", "full": "Full",
        "copy": "Copy", "copied": "Copied ✓", "run_it": "Run it", "output": "Output",
        "real": "Real output · verified", "expected": "Expected output · not run",
        "requires": "requires", "not_run": "not run automatically", "no_output": "(no output)",
        "predict": "🔮 Predict before running", "answer": "Show answer", "map": "Map",
        "mark": "Mark as understood", "marked": "Understood ✓", "new_program": "New program: all code is new.",
        "changes_from": "Changes from stage", "comes_from": "comes from stage",
        "new_line": "new line", "removed_line": "removed line", "stages": "stages", "lesson": "Lesson",
        "start": "Start at stage 1 →", "resume": "Resume", "target": "Target code",
        "target_hint": "This is what you will understand by the end", "before": "Before you start",
        "block": "Block", "understood": "understood", "lessons_title": "Lessons in this project",
        "lessons_lead": "Each lesson starts from a minimal program and grows stage by stage into the real code.",
        "unchanged": "unchanged", "new_file": "new file", "removed_file": "removed file",
        "stdin": "Input (stdin)",
    },
}


# ---------- text helpers ----------

def esc(text: str) -> str:
    return html.escape(text, quote=True)


def inline(text: str) -> str:
    """Escape text and apply a tiny Markdown subset: `code` and **bold**."""
    out = []
    for part in re.split(r"(`[^`]+`)", text or ""):
        if len(part) > 1 and part.startswith("`") and part.endswith("`"):
            out.append(f"<code>{esc(part[1:-1])}</code>")
        else:
            out.append(re.sub(r"\*\*(.+?)\*\*", r"<strong>\1</strong>", esc(part)))
    return "".join(out)


# ---------- files ----------

def load_files(lesson_dir: Path, rel: str) -> dict[str, str]:
    """A stage is one file ({MAIN: text}) or a directory ({relative path: text})."""
    path = lesson_dir / rel
    if path.is_file():
        return {MAIN: path.read_text(encoding="utf-8").rstrip("\n")}
    files = {}
    for f in sorted(path.rglob("*")):
        if not f.is_file() or SKIP_DIRS & set(f.relative_to(path).parts):
            continue
        try:
            files[f.relative_to(path).as_posix()] = f.read_text(encoding="utf-8").rstrip("\n")
        except UnicodeDecodeError:
            continue  # binary data files are not shown
    return files


def ordered_names(files: dict[str, str], entry: str | None) -> list[str]:
    names = sorted(files)
    if entry in files:
        names.remove(entry)
        names.insert(0, entry)
    return names


def counterpart(name: str, prev: dict[str, str], entry: str | None) -> str | None:
    if name in prev:
        return prev[name]
    if MAIN in prev and (name == entry or name == MAIN):
        return prev[MAIN]
    if name == MAIN and entry and entry in prev:
        return prev[entry]
    return None


# ---------- syntax highlighting ----------

def highlight(code: str, token_terms: dict[str, str], mark_lines: set[int] | None, python: bool = True) -> list[str]:
    """Return one HTML string per line. Terms are marked only on `mark_lines` (None = all lines)."""
    lines = code.split("\n")
    out = [""] * len(lines)

    def put(text: str, row: int, cls: str | None, term_id: str | None = None):
        for i, piece in enumerate(text.split("\n")):
            r = row + i
            if not piece or r >= len(out):
                continue
            chunk = esc(piece)
            if cls:
                chunk = f'<span class="tk-{cls}">{chunk}</span>'
            if term_id:
                chunk = f'<span class="term" data-term="{term_id}" tabindex="0">{chunk}</span>'
            out[r] += chunk

    def gap(a: tuple[int, int], b: tuple[int, int]):
        (ar, ac), (br, bc) = a, b
        if ar == br:
            put(lines[ar - 1][ac:bc], ar - 1, None)
            return
        put(lines[ar - 1][ac:], ar - 1, None)
        for r in range(ar + 1, br):
            put(lines[r - 1], r - 1, None)
        put(lines[br - 1][:bc], br - 1, None)

    if not python:
        return [esc(line) for line in lines]
    try:
        tokens = list(tokenize.generate_tokens(io.StringIO(code).readline))
    except (tokenize.TokenError, SyntaxError):
        return [esc(line) for line in lines]

    cursor, prev_sig = (1, 0), None
    for i, tok in enumerate(tokens):
        name = tokenize.tok_name[tok.type]
        if name in ("ENDMARKER", "NEWLINE", "NL", "INDENT", "DEDENT") and not tok.string.strip():
            continue
        if tok.start > cursor:
            gap(cursor, tok.start)
        s, cls = tok.string, None
        if name in STRING_TOKENS:
            cls = "str"
        elif name == "COMMENT":
            cls = "com"
        elif name == "NUMBER":
            cls = "num"
        elif name == "NAME":
            if keyword.iskeyword(s) or keyword.issoftkeyword(s):
                cls = "kw"
            elif prev_sig in ("def", "class"):
                cls = "def"
            elif prev_sig == "@":
                cls = "deco"
            elif s in BUILTIN_NAMES:
                cls = "bi"
            else:
                nxt = next((t for t in tokens[i + 1:] if t.type != tokenize.NL), None)
                cls = "call" if nxt is not None and nxt.string == "(" else None
        elif name == "OP":
            cls = "deco" if s == "@" else "op"

        row = tok.start[0] - 1
        term_id = None
        if mark_lines is None or row in mark_lines:
            term_id = token_terms.get(s)
            if term_id is None and name in STRING_TOKENS:
                term_id = token_terms.get(s[1:-1] if s[:1] in "\"'" and s[-1:] == s[:1] else None) or next(
                    (v for k, v in token_terms.items() if k[-1:] in "\"'" and s.startswith(k)), None)
        put(s, row, cls, term_id)
        cursor, prev_sig = tok.end, s
    return out


def token_map(terms: list[dict]) -> dict[str, str]:
    m: dict[str, str] = {}
    for term in terms:
        for tok in term.get("tokens", []):
            m.setdefault(tok, term["id"])
    return m


# ---------- diff ----------

def added_lines(prev: str | None, cur: str) -> set[int]:
    cur_lines = cur.split("\n")
    if prev is None:
        return set(range(len(cur_lines)))
    sm = difflib.SequenceMatcher(None, prev.split("\n"), cur_lines, autojunk=False)
    return {j for tag, _a, _b, j1, j2 in sm.get_opcodes() if tag in ("insert", "replace") for j in range(j1, j2)}


def code_rows(prev: str | None, cur: str, new_terms: dict, old_terms: dict, python: bool, show_diff: bool) -> tuple[str, int, int]:
    cur_lines = cur.split("\n")
    added = added_lines(prev, cur)
    cur_hl = highlight(cur, new_terms, added, python)
    if old_terms:
        fb = highlight(cur, old_terms, None, python)
        cur_hl = [b if 'class="term"' in b and 'class="term"' not in a else a for a, b in zip(cur_hl, fb)]
    prev_lines = prev.split("\n") if prev is not None else []
    prev_hl = highlight(prev, {}, set(), python) if prev is not None else []
    sm = difflib.SequenceMatcher(None, prev_lines, cur_lines, autojunk=False)

    rows, n_add, n_del = [], 0, 0
    sign = {"add": "+", "del": "−", "same": ""}

    def row(kind: str, num: str, content: str):
        rows.append(f'<div class="ln ln-{kind}"><span class="ln-num">{num}</span><span class="ln-sign">{sign[kind]}</span>'
                    f'<span class="ln-code">{content or "&#8203;"}</span></div>')

    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for j in range(j1, j2):
                row("same", str(j + 1), cur_hl[j])
        if tag in ("delete", "replace"):
            for i in range(i1, i2):
                row("del", "", prev_hl[i])
                n_del += 1
        if tag in ("insert", "replace"):
            for j in range(j1, j2):
                row("add" if show_diff else "same", str(j + 1), cur_hl[j])
                n_add += 1
    return "\n".join(rows), n_add, n_del


# ---------- page pieces ----------

def page(title: str, body: str, assets: str, attrs: str, lang: str) -> str:
    i18n = esc(json.dumps({k: STRINGS[lang][k] for k in ("copy", "copied", "mark", "marked", "of", "understood")}, ensure_ascii=False))
    return f"""<!doctype html>
<html lang="{lang}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<link rel="stylesheet" href="{assets}/learnder.css">
</head>
<body {attrs} data-i18n="{i18n}">
{body}
<script src="{assets}/learnder.js"></script>
</body>
</html>
"""


def legend(t: dict) -> str:
    items = "".join(f'<span class="lg lg-{k}"><i></i>{t[k]}</span>' for k in FIELDS)
    return (f'<div class="legend">{items}<span class="lg lg-add"><i></i>{t["new_line"]}</span>'
            f'<span class="lg lg-del"><i></i>{t["removed_line"]}</span></div>')


def term_cards(terms: list[dict], t: dict) -> str:
    cards = []
    for term in terms:
        fields = "".join(f'<div class="f f-{k}"><span class="f-label">{t[k]}</span><span class="f-val">{inline(term.get(k, "—"))}</span></div>'
                         for k in FIELDS)
        cards.append(f'<article class="card" id="term-{term["id"]}" data-term="{term["id"]}">'
                     f'<h3 class="card-term"><code>{esc(term["label"])}</code></h3>{fields}</article>')
    return "\n".join(cards)


def output_panel(stage: dict, t: dict) -> str:
    out = stage.get("output") or {}
    text = out.get("text", "")
    if out.get("kind") == "real":
        badge = f'<span class="badge badge-real">{t["real"]}</span>'
    else:
        reasons = []
        if stage.get("requires"):
            reasons.append(f'{t["requires"]} {", ".join(stage["requires"])}')
        if stage.get("run") is False:
            reasons.append(stage.get("run_note") or t["not_run"])
        why = f' ({esc("; ".join(reasons))})' if reasons else ""
        badge = f'<span class="badge badge-expected">{t["expected"]}{why}</span>'
    stdin = ""
    if stage.get("stdin"):
        stdin = f'<div class="stdin"><span>{t["stdin"]}</span><pre>{esc(stage["stdin"].rstrip())}</pre></div>'
    body = esc(text) if text else f"<em>{t['no_output']}</em>"
    return (f'<section class="panel term-out"><header class="panel-head"><span>{t["output"]}</span>{badge}</header>'
            f"{stdin}<pre>{body}</pre></section>")


def bridge_table(bridge: dict) -> str:
    head = "".join(f"<th>{inline(h)}</th>" for h in bridge["headers"])
    body = "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in bridge["rows"])
    cap = f"<caption>{inline(bridge['caption'])}</caption>" if bridge.get("caption") else ""
    return f'<section class="bridge"><table>{cap}<thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></section>'


def file_panel(label: str, rows: str, raw: str, note: str, t: dict, collapsed: bool, foot: str = "") -> str:
    head = (f'<header class="panel-head"><span class="file">{esc(label)}</span><span class="diff-note">{note}</span>'
            f'<span class="tools"><span class="seg" role="group"><button type="button" data-set-view="diff">{t["changes"]}</button>'
            f'<button type="button" data-set-view="full">{t["full"]}</button></span>'
            f'<button type="button" class="copy">{t["copy"]}</button></span></header>')
    inner = f'<div class="code">{rows}</div><textarea class="raw" hidden>{esc(raw)}</textarea>{foot}'
    if collapsed:
        return (f'<details class="panel code-panel collapsed" data-view="diff"><summary class="panel-head">'
                f'<span class="file">{esc(label)}</span><span class="diff-note">{t["unchanged"]}</span></summary>{inner}</details>')
    return f'<section class="panel code-panel" data-view="diff">{head}{inner}</section>'


# ---------- lesson ----------

def block_index(lesson: dict, block_id: str) -> int:
    return next(i for i, b in enumerate(lesson["blocks"]) if b["id"] == block_id)


def stage_path(lesson: dict, stage: dict) -> str:
    return f'{block_index(lesson, stage["block"]) + 1:02d}-{stage["block"]}/{stage["n"]:02d}-{stage["slug"]}.html'


def run_hint(stage: dict) -> str:
    code = stage["code"].rstrip("/")
    if stage.get("entry"):
        return f'cd {code} && python {stage["entry"]}'
    return f"python {code}"


def render_code(lesson_dir: Path, st: dict, prev: dict | None, cur: dict, t: dict, diff_from) -> str:
    entry = st.get("entry")
    terms = st.get("terms", [])
    names = ordered_names(cur, entry)

    # Terms that appear on new lines anywhere are underlined only there; the rest wherever they appear.
    new_ids = set()
    for name in names:
        before = counterpart(name, prev, entry) if prev is not None else None
        added = [cur[name].split("\n")[i] for i in added_lines(before, cur[name])]
        for term in terms:
            if any(tok in line for tok in term.get("tokens", []) for line in added):
                new_ids.add(term["id"])
    new_tm = token_map([x for x in terms if x["id"] in new_ids])
    old_tm = token_map([x for x in terms if x["id"] not in new_ids])

    panels = []
    multi = len(cur) > 1 or MAIN not in cur
    for name in names:
        before = counterpart(name, prev, entry) if prev is not None else None
        label = st["code"] if name == MAIN else f'{st["code"].rstrip("/")}/{name}'
        show_diff = prev is not None and before is not None
        rows, n_add, n_del = code_rows(before if show_diff else None, cur[name], new_tm, old_tm,
                                       name == MAIN or name.endswith(".py"), show_diff)
        if prev is None:
            note = t["new_program"]
        elif before is None:
            note = f'<b class="c-add">{t["new_file"]}</b>'
        else:
            jump = "" if diff_from == st["n"] - 1 else f' <span class="jump">↩ {t["comes_from"]} {diff_from}</span>'
            note = f"{t['changes_from']} {diff_from}: <b class='c-add'>+{n_add}</b> <b class='c-del'>−{n_del}</b>{jump}"
        collapsed = multi and show_diff and n_add == 0 and n_del == 0
        foot = f'<footer class="panel-foot">{t["run_it"]}: <code>{esc(run_hint(st))}</code></footer>' if name in (MAIN, entry) else ""
        panels.append(file_panel(label, rows, cur[name], note, t, collapsed, foot))

    if prev is not None:
        for name in sorted(prev):
            if name == MAIN or name in cur or (entry and name == entry):
                continue
            rows = "\n".join(f'<div class="ln ln-del"><span class="ln-num"></span><span class="ln-sign">−</span>'
                             f'<span class="ln-code">{line or "&#8203;"}</span></div>'
                             for line in highlight(prev[name], {}, set(), name.endswith(".py")))
            panels.append(file_panel(f'{name}', rows, "", f'<b class="c-del">{t["removed_file"]}</b>', t, False))
    return "\n".join(panels)


def render_lesson(lesson_dir: Path) -> dict:
    lesson = json.loads((lesson_dir / "lesson.json").read_text(encoding="utf-8"))
    lang = lesson.get("lang", "es") if lesson.get("lang", "es") in STRINGS else "es"
    t = STRINGS[lang]
    stages = sorted(lesson["stages"], key=lambda s: s["n"])
    files = {s["n"]: load_files(lesson_dir, s["code"]) for s in stages}
    total, slug, warnings = len(stages), lesson["slug"], []

    for idx, st in enumerate(stages):
        out_file = lesson_dir / stage_path(lesson, st)
        out_file.parent.mkdir(parents=True, exist_ok=True)
        diff_from = st.get("diff_from", stages[idx - 1]["n"] if idx else None)
        prev = files.get(diff_from) if diff_from is not None else None
        code_html = render_code(lesson_dir, st, prev, files[st["n"]], t, diff_from)

        block = lesson["blocks"][block_index(lesson, st["block"])]
        prev_link = f"../{stage_path(lesson, stages[idx - 1])}" if idx else "../index.html"
        next_link = f"../{stage_path(lesson, stages[idx + 1])}" if idx + 1 < total else "../index.html"
        prev_label = f'← {t["stage"]} {stages[idx - 1]["n"]}' if idx else f'← {t["map"]}'
        next_label = f'{t["stage"]} {stages[idx + 1]["n"]} →' if idx + 1 < total else f'{t["map"]} →'

        problem = (f'<section class="problem"><h2>{t["problem"]}</h2><p>{inline(st["problem"])}</p></section>'
                   if st.get("problem") else "")
        terms = st.get("terms", [])
        cards = (f'<section><h2 class="sec">{t["new_terms"]} <span class="hint">{t["click_hint"]}</span></h2>'
                 f'<div class="cards">{term_cards(terms, t)}</div></section>' if terms else "")
        notes = "".join(f'<p class="note">{inline(n)}</p>' for n in st.get("notes", []))
        bridge = bridge_table(st["bridge"]) if st.get("bridge") else ""
        challenge = ""
        if st.get("challenge"):
            ch = st["challenge"]
            challenge = (f'<section class="challenge"><h2>{t["predict"]}</h2><p>{inline(ch["question"])}</p>'
                         f'<details><summary>{t["answer"]}</summary><p>{inline(ch["answer"])}</p></details></section>')
        pct = round(100 * (idx + 1) / total)
        body = f"""
<header class="topbar">
  <a class="crumb" href="../index.html">{esc(lesson["title"])}</a>
  <span class="crumb-block">{esc(block["title"])}</span>
  <span class="count">{t["stage"]} {st["n"]} {t["of"]} {total}</span>
  <div class="bar"><span style="width:{pct}%"></span></div>
</header>
<main class="wrap">
  <h1><span class="num">{st["n"]:02d}</span>{inline(st["title"])}</h1>
  {problem}
  {code_html}
  {cards}
  {notes}
  {bridge}
  {output_panel(st, t)}
  {challenge}
  <nav class="pager">
    <a href="{prev_link}" data-nav="prev">{prev_label}</a>
    <button type="button" class="done-btn">{t["mark"]}</button>
    <a href="{next_link}" data-nav="next">{next_label}</a>
  </nav>
  {legend(t)}
</main>"""
        title = f'{st["n"]:02d} · {re.sub(r"[`*]", "", st["title"])}'
        out_file.write_text(page(title, body, "../../assets",
                                 f'data-lesson="{esc(slug)}" data-stage="{st["n"]}" data-total="{total}"', lang),
                            encoding="utf-8")

    target_rel = lesson.get("target")
    if target_rel and (lesson_dir / target_rel).exists():
        target = load_files(lesson_dir, target_rel)
        final = files[stages[-1]["n"]]
        if MAIN in target and MAIN not in final:
            same = target[MAIN] == final.get(stages[-1].get("entry"))
        elif MAIN in final and MAIN not in target:
            same = False
        else:
            same = target == final
        if not same:
            warnings.append(f"{slug}: the last stage is NOT identical to {target_rel}")
    else:
        warnings.append(f"{slug}: target not found ({target_rel})")
        target = files[stages[-1]["n"]]

    render_lesson_index(lesson, lesson_dir, stages, target, t, lang)
    return {"lesson": lesson, "warnings": warnings}


def render_lesson_index(lesson: dict, lesson_dir: Path, stages: list[dict], target: dict, t: dict, lang: str) -> None:
    panels = []
    for name in ordered_names(target, None):
        label = lesson.get("target", "") if name == MAIN else f'{lesson.get("target", "").rstrip("/")}/{name}'
        rows = "\n".join(f'<div class="ln ln-same"><span class="ln-num">{i + 1}</span><span class="ln-sign"></span>'
                         f'<span class="ln-code">{line or "&#8203;"}</span></div>'
                         for i, line in enumerate(highlight(target[name], {}, set(), name == MAIN or name.endswith(".py"))))
        panels.append(f'<section class="panel code-panel" data-view="full"><header class="panel-head">'
                      f'<span class="file">{t["target"]} · {esc(label)}</span><span class="diff-note">{t["target_hint"]}</span>'
                      f'</header><div class="code">{rows}</div></section>')
    blocks_html = []
    for bi, block in enumerate(lesson["blocks"]):
        items = []
        for st in [s for s in stages if s["block"] == block["id"]]:
            chips = "".join(f"<code>{esc(x['label'])}</code>" for x in st.get("terms", []))
            items.append(f'<li><a class="stage-link" href="{stage_path(lesson, st)}" data-n="{st["n"]}">'
                         f'<span class="dot"></span><span class="num">{st["n"]:02d}</span>'
                         f'<span class="st-title">{inline(st["title"])}</span><span class="chips">{chips}</span></a></li>')
        blocks_html.append(f'<section class="block"><h2><span class="block-n">{t["block"]} {chr(65 + bi)}</span>{esc(block["title"])}</h2>'
                           f'<p class="muted">{inline(block.get("summary", ""))}</p><ol class="stages">{"".join(items)}</ol></section>')
    setup = "".join(f"<code>{esc(s)}</code>" for s in lesson.get("setup", []))
    prereq = f'<p class="muted">{t["before"]}: {inline(lesson["prerequisites"])}</p>' if lesson.get("prerequisites") else ""
    body = f"""
<header class="topbar"><a class="crumb" href="../index.html">Learnder</a><span class="count" id="lesson-progress"></span>
<div class="bar"><span id="lesson-bar" style="width:0%"></span></div></header>
<main class="wrap">
  <p class="eyebrow">{t["lesson"]} · {len(stages)} {t["stages"]}</p>
  <h1 class="hero">{esc(lesson["title"])}</h1>
  <p class="lead">{inline(lesson.get("subtitle", ""))}</p>
  <p>{inline(lesson.get("intro", ""))}</p>
  {prereq}
  {f'<div class="setup">{setup}</div>' if setup else ""}
  <p><a class="cta" href="{stage_path(lesson, stages[0])}">{t["start"]}</a> <a class="cta ghost" id="resume" hidden href="#">{t["resume"]}</a></p>
  {"".join(panels)}
  {"".join(blocks_html)}
  {legend(t)}
</main>"""
    (lesson_dir / "index.html").write_text(
        page(lesson["title"], body, "../assets",
             f'data-lesson="{esc(lesson["slug"])}" data-total="{len(stages)}" data-page="lesson-index"', lang),
        encoding="utf-8")


def render_root(root: Path, lessons: list[dict]) -> None:
    lang = next((l.get("lang") for l in lessons if l.get("lang") in STRINGS), "es")
    t = STRINGS[lang]
    items = "".join(
        f'<li><a class="lesson-card" href="{esc(l["slug"])}/index.html" data-lesson-card="{esc(l["slug"])}" data-total="{len(l["stages"])}">'
        f'<strong>{esc(l["title"])}</strong><span class="muted">{inline(l.get("subtitle", ""))}</span>'
        f'<span class="count">{len(l["stages"])} {t["stages"]}</span><span class="mini-bar"><span></span></span></a></li>'
        for l in lessons)
    body = f"""
<main class="wrap">
  <p class="eyebrow">Learnder</p>
  <h1 class="hero">{t["lessons_title"]}</h1>
  <p class="lead">{t["lessons_lead"]}</p>
  <ul class="lessons">{items}</ul>
</main>"""
    (root / "index.html").write_text(page("Learnder", body, "assets", 'data-page="root"', lang), encoding="utf-8")


def copy_assets(root: Path) -> None:
    dest = root / "assets"
    dest.mkdir(parents=True, exist_ok=True)
    for f in ASSETS_SRC.iterdir():
        shutil.copy2(f, dest / f.name)


def render_all(path: Path) -> list[str]:
    path = path.resolve()
    if (path / "lesson.json").exists():
        root, lesson_dirs = path.parent, [path]
    else:
        root, lesson_dirs = path, sorted(p.parent for p in path.glob("*/lesson.json"))
    if not lesson_dirs:
        raise SystemExit(f"No lessons found in {path}")
    copy_assets(root)
    warnings = []
    for d in lesson_dirs:
        res = render_lesson(d)
        warnings += res["warnings"]
        print(f"rendered {d.name}: {len(res['lesson']['stages'])} stages -> {d / 'index.html'}")
    render_root(root, [json.loads(p.read_text(encoding="utf-8")) for p in sorted(root.glob("*/lesson.json"))])
    return warnings


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("path", type=Path, help=".learnder/ directory or one lesson directory inside it")
    warnings = render_all(ap.parse_args().path)
    for w in warnings:
        print(f"WARNING: {w}", file=sys.stderr)
    return 1 if warnings else 0


if __name__ == "__main__":
    sys.exit(main())
