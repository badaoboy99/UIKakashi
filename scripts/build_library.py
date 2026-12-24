#!/usr/bin/env python3
"""Build a self-contained offline UI/UX Library gallery (index.html) from studies/."""

from __future__ import annotations

import argparse
import html
import json
import sys
import os
import re
from pathlib import Path
from typing import Any


DEFAULT_LIBRARY = Path.home() / "Documents" / "UI-UX-Library"


SAFE_RELATIVE_SRC = re.compile(r"^(?![a-zA-Z][\w+.-]*:)(?!/)(?!.*(?:^|/)\.\.(?:/|$))[\w./%-]+$")


def image_html(alt: str, src: str, img_base: str) -> str:
    """Images: https URLs, or paths relative to the study folder (no '..', no other schemes)."""
    if src.startswith("https://") or src.startswith("http://"):
        url = src
    elif SAFE_RELATIVE_SRC.match(src):
        url = img_base + (src[2:] if src.startswith("./") else src)
    else:
        return alt
    return f'<img class="md-img" src="{url}" alt="{alt}" loading="lazy">'


def escape_inline(text: str, img_base: str = "") -> str:
    """Escape HTML and format inline markdown (code, images, bold, italic, links)."""
    code_spans: list[str] = []

    def stash_code(match: re.Match[str]) -> str:
        idx = len(code_spans)
        code_spans.append(f"<code>{html.escape(match.group(1))}</code>")
        return f"\x00CODE{idx}\x00"

    text = re.sub(r"`([^`]+)`", stash_code, text)
    text = html.escape(text)
    text = re.sub(r"!\[([^\]]*)\]\(([^)\s]+)\)", lambda m: image_html(m.group(1), m.group(2), img_base), text)
    text = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2" target="_blank" rel="noopener noreferrer">\1</a>', text)
    text = re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", text)
    text = re.sub(r"(?<!\*)\*([^*]+)\*(?!\*)", r"<em>\1</em>", text)

    for idx, code_html in enumerate(code_spans):
        text = text.replace(f"\x00CODE{idx}\x00", code_html)
    return text


def is_table_separator(line: str) -> bool:
    stripped = line.strip()
    return bool(re.match(r"^\|?[\s:|-]+\|[\s:|-]*$", stripped)) and "-" in stripped


def parse_table_row(line: str) -> list[str]:
    stripped = line.strip().strip("|")
    return [cell.strip() for cell in stripped.split("|")]


LIST_ITEM = re.compile(r"^(\s*)([-*]|\d+\.)\s+(.*)$")


def render_list(lines: list[str], i: int, inline) -> tuple[str, int]:
    """Render a (possibly nested) list starting at lines[i]; nesting follows indentation."""
    first = LIST_ITEM.match(lines[i])
    base = len(first.group(1).expandtabs(4))
    tag = "ol" if first.group(2)[0].isdigit() else "ul"
    items: list[str] = []
    n = len(lines)
    while i < n:
        m = LIST_ITEM.match(lines[i])
        if m:
            indent = len(m.group(1).expandtabs(4))
            if indent < base:
                break
            if indent > base and items:
                sub, i = render_list(lines, i, inline)
                items[-1] = items[-1][:-5] + sub + "</li>"
                continue
            items.append(f"<li>{inline(m.group(3))}</li>")
            i += 1
            continue
        # An indented, non-empty line continues the previous item.
        if items and lines[i].strip() and len(lines[i]) - len(lines[i].lstrip()) > base:
            items[-1] = items[-1][:-5] + " " + inline(lines[i].strip()) + "</li>"
            i += 1
            continue
        break
    return f"<{tag}>{''.join(items)}</{tag}>", i


def markdown_to_html(md_text: str, img_base: str = "") -> str:
    """Convert study Markdown into clean, safe HTML without external dependencies.
    img_base: prefix for relative image paths (the study folder, as seen from index.html)."""
    def inline(t: str) -> str:
        return escape_inline(t, img_base)

    lines = md_text.splitlines()
    out: list[str] = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        if stripped.startswith("```"):
            lang = stripped[3:].strip()
            code_lines: list[str] = []
            i += 1
            while i < n and not lines[i].strip().startswith("```"):
                code_lines.append(lines[i])
                i += 1
            i += 1
            cls = f' class="lang-{html.escape(lang)}"' if lang else ""
            out.append(f"<pre><code{cls}>{html.escape(chr(10).join(code_lines))}</code></pre>")
            continue

        if re.match(r"^-{3,}$|^\*{3,}$", stripped):
            out.append("<hr>")
            i += 1
            continue

        heading_match = re.match(r"^(#{1,4})\s+(.*)$", stripped)
        if heading_match:
            level = len(heading_match.group(1))
            out.append(f"<h{level}>{inline(heading_match.group(2))}</h{level}>")
            i += 1
            continue

        if stripped.startswith(">"):
            quote_lines: list[str] = []
            while i < n and lines[i].strip().startswith(">"):
                quote_lines.append(inline(lines[i].strip().lstrip(">").strip()))
                i += 1
            out.append(f"<blockquote>{'<br>'.join(quote_lines)}</blockquote>")
            continue

        if "|" in stripped and i + 1 < n and is_table_separator(lines[i + 1]):
            headers = parse_table_row(stripped)
            i += 2
            rows: list[list[str]] = []
            while i < n and "|" in lines[i].strip() and lines[i].strip():
                rows.append(parse_table_row(lines[i]))
                i += 1
            thead = "".join(f"<th>{inline(h)}</th>" for h in headers)
            tbody = "".join(
                "<tr>" + "".join(f"<td>{inline(c)}</td>" for c in row) + "</tr>"
                for row in rows
            )
            out.append(f'<div class="table-wrap"><table><thead><tr>{thead}</tr></thead><tbody>{tbody}</tbody></table></div>')
            continue

        if LIST_ITEM.match(line):
            list_html, i = render_list(lines, i, inline)
            out.append(list_html)
            continue

        para_lines: list[str] = []
        while i < n:
            cur = lines[i].strip()
            if (
                not cur
                or cur.startswith("#")
                or cur.startswith("```")
                or cur.startswith(">")
                or re.match(r"^[-*]\s+", cur)
                or re.match(r"^\d+\.\s+", cur)
                or re.match(r"^-{3,}$", cur)
            ):
                break
            para_lines.append(inline(cur))
            i += 1
        out.append(f"<p>{' '.join(para_lines)}</p>")

    return "\n".join(out)


def _num(v: Any) -> float | None:
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def normalize_evaluation(meta: dict[str, Any], slug: str) -> dict[str, Any] | None:
    """meta.evaluation -> clean structure for the "Đánh giá UI/UX" tab.

    The total is always recomputed from the criteria (single source of truth); a different
    meta.score is reported as a warning. Returns None when the study has no evaluation yet.
    """
    ev = meta.get("evaluation")
    if not isinstance(ev, dict):
        return None
    criteria = []
    for c in ev.get("criteria") or []:
        if not isinstance(c, dict):
            continue
        score, mx = _num(c.get("score")), _num(c.get("max")) or 2.0
        if score is None:
            continue
        if not 0 <= score <= mx:
            print(f"Warning [{slug}]: tiêu chí '{c.get('name')}' có điểm {score} ngoài khoảng 0–{mx}")
            score = min(max(score, 0.0), mx)
        criteria.append({"name": str(c.get("name", "")), "score": score, "max": mx, "note": str(c.get("note", ""))})

    total = sum(c["score"] for c in criteria)
    max_total = sum(c["max"] for c in criteria)
    score10 = round(total / max_total * 10, 1) if max_total else _num(ev.get("score"))

    improvements = []
    for imp in ev.get("improvements") or []:
        if isinstance(imp, str):
            imp = {"action": imp}
        if not isinstance(imp, dict) or not imp.get("action"):
            continue
        improvements.append({
            "action": str(imp["action"]),
            "criterion": str(imp.get("criterion", "")),
            "gain": _num(imp.get("gain")) or 0.0,
            "priority": str(imp.get("priority", "")),
        })
    # Gains cannot lift a criterion above its maximum.
    room = {c["name"]: c["max"] - c["score"] for c in criteria}
    for imp in improvements:
        if imp["criterion"] in room:
            capped = min(imp["gain"], max(room[imp["criterion"]], 0.0))
            if capped < imp["gain"]:
                print(f"Warning [{slug}]: cải thiện '{imp['action'][:40]}' cộng {imp['gain']} nhưng tiêu chí "
                      f"'{imp['criterion']}' chỉ còn {room[imp['criterion']]} điểm — đã giới hạn")
            imp["gain"] = capped
            room[imp["criterion"]] -= capped
    potential = None
    if max_total and score10 is not None:
        gained = sum(i["gain"] for i in improvements)
        potential = round(min(max_total, total + gained) / max_total * 10, 1)

    declared = _num(str(meta.get("score", "")).split("/")[0]) if meta.get("score") else None
    if declared is not None and score10 is not None and abs(declared - score10) > 0.05:
        print(f"Warning [{slug}]: meta.score = {meta.get('score')} khác tổng điểm tiêu chí ({score10}/10) — dùng tổng tiêu chí")

    return {
        "score": score10,
        "potential": potential,
        "criteria": criteria,
        "strengths": [str(x) for x in ev.get("strengths") or []],
        "weaknesses": [str(x) for x in ev.get("weaknesses") or []],
        "improvements": improvements,
    }


def load_studies(library_dir: Path) -> list[dict[str, Any]]:
    """Scan studies/*/meta.json and attach rendered study HTML and tokens."""
    studies_dir = library_dir / "studies"
    if not studies_dir.exists():
        return []

    records: list[dict[str, Any]] = []
    for entry in sorted(studies_dir.iterdir()):
        if not entry.is_dir():
            continue
        meta_path = entry / "meta.json"
        if not meta_path.exists():
            continue
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            print(f"Warning: skipping invalid JSON in {meta_path}: {exc}")
            continue

        slug = meta.get("slug") or entry.name
        img_base = html.escape(f"studies/{entry.name}/")
        study_path = entry / "study.md"
        study_md = study_path.read_text(encoding="utf-8") if study_path.exists() else ""

        tokens_path = entry / "tokens.json"
        tokens: dict[str, Any] = {}
        if tokens_path.exists():
            try:
                tokens = json.loads(tokens_path.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                tokens = {}

        tokens_css_path = entry / "tokens.css"
        tokens_css = tokens_css_path.read_text(encoding="utf-8") if tokens_css_path.exists() else ""
        design_md_path = entry / "DESIGN.md"
        design_md = design_md_path.read_text(encoding="utf-8") if design_md_path.exists() else ""

        pages_dir = entry / "pages"
        pages: list[dict[str, str]] = []
        if pages_dir.exists() and pages_dir.is_dir():
            for page_file in sorted(pages_dir.glob("*.md")):
                pages.append({
                    "name": page_file.stem,
                    "html": markdown_to_html(page_file.read_text(encoding="utf-8"), img_base),
                })

        screenshots = []
        for shot in meta.get("screenshots", []):
            rel_file = shot.get("file", "")
            if not rel_file:
                continue
            screenshots.append({
                "src": f"studies/{entry.name}/{rel_file.lstrip('/')}",
                "label": shot.get("label") or Path(rel_file).stem,
            })

        evaluation = normalize_evaluation(meta, slug)
        score = meta.get("score", "")
        if evaluation and evaluation["score"] is not None:
            score = f"{evaluation['score']:g}/10"

        records.append({
            "slug": slug,
            "dir": entry.name,
            "title": meta.get("title", slug),
            "url": meta.get("url", ""),
            "domain": meta.get("domain", ""),
            "category": meta.get("category", "General"),
            "tags": meta.get("tags", []),
            "mode": meta.get("mode", ""),
            "style": meta.get("style", ""),
            "density": meta.get("density", ""),
            "capturedAt": meta.get("capturedAt", ""),
            "score": score,
            "evaluation": evaluation,
            "summary": meta.get("summary", ""),
            "palette": meta.get("palette", []),
            "typography": meta.get("typography", {}),
            "highlights": meta.get("highlights", []),
            "screenshots": screenshots,
            "studyHtml": markdown_to_html(study_md, img_base),
            "pages": pages,
            "tokens": tokens,
            "tokensCss": tokens_css,
            "designMd": design_md,
        })

    records.sort(key=lambda r: (r.get("capturedAt", ""), r.get("title", "")), reverse=True)
    return records


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>UI/UX Study Library</title>
<style>
  :root {
    --bg: #ffffff;
    --surface: #ffffff;
    --surface-subtle: #f7f7f7;
    --surface-muted: #f2f2f2;
    --surface-hover: #ebebeb;
    --ink: #222222;
    --ink-muted: #6c6c6c;
    --ink-disabled: #c1c1c1;
    --border: #dddddd;
    --accent: #4f46e5;
    --accent-hover: #4338ca;
    --accent-gradient: linear-gradient(to right, #4f46e5 0%, #5b3fd9 50%, #6d28d9 100%);
    --shadow-card: 0 0 0 1px rgba(0, 0, 0, 0.02), 0 2px 6px rgba(0, 0, 0, 0.04), 0 4px 8px rgba(0, 0, 0, 0.10);
    --shadow-popover: 0 0 0 1px rgba(0, 0, 0, 0.02), 0 8px 24px rgba(0, 0, 0, 0.10);
    --radius-card: 20px;
    --radius-pill: 32px;
    --ease-snappy: cubic-bezier(0.2, 0, 0, 1);
    --font-sans: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
    --font-mono: ui-monospace, SFMono-Regular, Menlo, Monaco, Consolas, monospace;
  }
  [data-theme="dark"] {
    --bg: #121214;
    --surface: #1c1c20;
    --surface-subtle: #18181b;
    --surface-muted: #26262b;
    --surface-hover: #2e2e35;
    --ink: #f4f4f5;
    --ink-muted: #a1a1aa;
    --ink-disabled: #52525b;
    --border: #2e2e36;
    --shadow-card: 0 4px 16px rgba(0, 0, 0, 0.35);
    --shadow-popover: 0 16px 40px rgba(0, 0, 0, 0.55);
  }
  * { box-sizing: border-box; }
  body {
    margin: 0;
    font-family: var(--font-sans);
    background: var(--bg);
    color: var(--ink);
    font-size: 14px;
    line-height: 1.45;
    -webkit-font-smoothing: antialiased;
  }
  .container {
    max-width: 1440px;
    margin: 0 auto;
    padding: 0 40px;
  }
  .topbar {
    position: sticky;
    top: 0;
    z-index: 20;
    background: var(--bg);
    border-bottom: 1px solid var(--border);
  }
  .topbar-main {
    min-height: 84px;
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 20px;
    padding: 14px 0;
  }
  .brand {
    display: flex;
    align-items: center;
    gap: 10px;
    text-decoration: none;
    color: var(--accent);
    flex-shrink: 0;
    cursor: pointer;
  }
  .brand-name {
    font-size: 19px;
    font-weight: 700;
    letter-spacing: -0.02em;
    color: var(--accent);
  }
  .brand-sub {
    display: block;
    font-size: 11px;
    font-weight: 500;
    color: var(--ink-muted);
    letter-spacing: 0;
  }
  .search-pill {
    display: flex;
    align-items: center;
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius-pill);
    box-shadow: var(--shadow-card);
    padding: 6px 8px 6px 20px;
    flex: 1;
    max-width: 600px;
    gap: 10px;
    transition: box-shadow 0.2s var(--ease-snappy), border-color 0.2s var(--ease-snappy);
  }
  .search-pill:focus-within {
    box-shadow: var(--shadow-popover);
    border-color: var(--ink);
  }
  .search-input {
    border: none;
    background: transparent;
    color: var(--ink);
    font-size: 14px;
    font-weight: 500;
    outline: none;
    width: 100%;
    min-width: 0;
  }
  .search-input::placeholder { color: var(--ink-muted); font-weight: 400; }
  .pill-divider {
    width: 1px;
    height: 24px;
    background: var(--border);
    flex-shrink: 0;
  }
  .cat-select {
    border: none;
    background: transparent;
    color: var(--ink);
    font-size: 13px;
    font-weight: 600;
    outline: none;
    cursor: pointer;
    max-width: 165px;
    padding-right: 4px;
  }
  .cat-select option { background: var(--surface); color: var(--ink); }
  .search-go {
    width: 36px;
    height: 36px;
    border-radius: 50%;
    border: none;
    background: var(--accent);
    color: #fff;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    flex-shrink: 0;
    cursor: pointer;
    transition: background-color 0.15s linear, transform 0.2s var(--ease-snappy);
  }
  .search-go:hover { background: var(--accent-hover); transform: scale(1.04); }
  .header-actions {
    display: flex;
    align-items: center;
    gap: 8px;
    flex-shrink: 0;
  }
  .btn-pill {
    height: 38px;
    padding: 0 14px;
    border-radius: 999px;
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink);
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    white-space: nowrap;
    transition: background-color 0.15s linear, border-color 0.15s linear;
  }
  .btn-pill:hover { background: var(--surface-subtle); }
  .btn-pill.active {
    background: var(--ink);
    color: var(--bg);
    border-color: var(--ink);
  }
  .btn-cta {
    width: 100%;
    height: 46px;
    padding: 0 22px;
    border: none;
    border-radius: 999px;
    background: var(--accent-gradient);
    color: #ffffff;
    font-size: 15px;
    font-weight: 600;
    cursor: pointer;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    gap: 8px;
    transition: opacity 0.15s linear, transform 0.2s var(--ease-snappy);
  }
  .btn-cta:hover { opacity: 0.92; transform: translateY(-1px); }
  .cat-strip-wrap {
    border-top: 1px solid color-mix(in srgb, var(--border) 60%, transparent);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 16px;
  }
  .filters {
    display: flex;
    align-items: center;
    gap: 22px;
    overflow-x: auto;
    scrollbar-width: none;
    padding: 4px 0 0;
  }
  .filters::-webkit-scrollbar { display: none; }
  .cat-tab {
    border: none;
    background: transparent;
    color: var(--ink-muted);
    font-size: 12.5px;
    font-weight: 600;
    padding: 10px 2px 11px;
    border-bottom: 2px solid transparent;
    cursor: pointer;
    white-space: nowrap;
    display: inline-flex;
    align-items: center;
    gap: 6px;
    transition: color 0.15s linear, border-color 0.15s linear;
  }
  .cat-tab:hover { color: var(--ink); border-bottom-color: var(--border); }
  .cat-tab.active {
    color: var(--ink);
    border-bottom-color: var(--ink);
  }
  .stats {
    font-size: 12.5px;
    color: var(--ink-muted);
    white-space: nowrap;
    flex-shrink: 0;
  }
  .main-body {
    padding-top: 26px;
    padding-bottom: 64px;
  }
  .grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(280px, 1fr));
    gap: 28px 24px;
  }
  .card {
    display: flex;
    flex-direction: column;
    cursor: pointer;
  }
  .thumb {
    aspect-ratio: 16 / 11;
    border-radius: var(--radius-card);
    background: var(--surface-muted);
    overflow: hidden;
    position: relative;
  }
  .thumb img {
    width: 100%;
    height: 100%;
    object-fit: cover;
    object-position: top;
    display: block;
    transition: transform 0.25s var(--ease-snappy);
  }
  .card:hover .thumb img { transform: scale(1.03); }
  .thumb-empty {
    height: 100%;
    display: flex;
    align-items: center;
    justify-content: center;
    color: var(--ink-muted);
    font-size: 13px;
  }
  .badge-guest {
    position: absolute;
    top: 12px;
    left: 12px;
    padding: 5px 11px;
    border-radius: 999px;
    background: rgba(255, 255, 255, 0.94);
    color: #222222;
    font-size: 12px;
    font-weight: 600;
    box-shadow: 0 2px 6px rgba(0, 0, 0, 0.14);
    max-width: calc(100% - 64px);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }
  .fav-btn {
    position: absolute;
    top: 10px;
    right: 10px;
    width: 34px;
    height: 34px;
    border-radius: 50%;
    border: none;
    background: rgba(24, 24, 27, 0.36);
    color: #ffffff;
    display: inline-flex;
    align-items: center;
    justify-content: center;
    cursor: pointer;
    transition: transform 0.2s var(--ease-snappy), background-color 0.15s linear;
  }
  .fav-btn:hover { transform: scale(1.08); background: rgba(24, 24, 27, 0.55); }
  .fav-btn.pinned { background: rgba(255, 255, 255, 0.95); color: var(--accent); }
  .card-meta {
    padding-top: 10px;
    display: flex;
    flex-direction: column;
    gap: 3px;
  }
  .card-row1 {
    display: flex;
    align-items: baseline;
    justify-content: space-between;
    gap: 10px;
  }
  .card-title {
    margin: 0;
    font-size: 15px;
    font-weight: 600;
    color: var(--ink);
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .card-score {
    font-size: 13.5px;
    font-weight: 500;
    color: var(--ink);
    white-space: nowrap;
    flex-shrink: 0;
  }
  .card-row2 {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 8px;
    font-size: 13.5px;
    color: var(--ink-muted);
  }
  .card-domain {
    white-space: nowrap;
    overflow: hidden;
    text-overflow: ellipsis;
  }
  .swatches {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    flex-shrink: 0;
  }
  .swatch-dot {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    border: 1px solid rgba(128, 128, 128, 0.35);
  }
  .card-summary {
    margin: 2px 0 0;
    font-size: 13.5px;
    color: var(--ink-muted);
    display: -webkit-box;
    -webkit-line-clamp: 2;
    -webkit-box-orient: vertical;
    overflow: hidden;
  }
  .empty-state {
    background: var(--surface-subtle);
    border: 1px dashed var(--border);
    border-radius: var(--radius-card);
    padding: 56px 24px;
    text-align: center;
    color: var(--ink-muted);
    grid-column: 1 / -1;
  }
  dialog {
    width: min(1140px, 95vw);
    max-height: 90vh;
    border: 1px solid var(--border);
    border-radius: 24px;
    padding: 0;
    background: var(--surface);
    color: var(--ink);
    box-shadow: var(--shadow-popover);
    overflow: hidden;
  }
  dialog::backdrop {
    background: rgba(15, 15, 20, 0.56);
    backdrop-filter: blur(4px);
  }
  .modal-shell {
    display: flex;
    flex-direction: column;
    max-height: 90vh;
  }
  .modal-head {
    padding: 18px 26px;
    border-bottom: 1px solid var(--border);
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 16px;
  }
  .segmented-wrap {
    padding: 10px 26px;
    border-bottom: 1px solid var(--border);
    background: var(--surface-subtle);
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 12px;
    flex-wrap: wrap;
  }
  .segmented {
    display: inline-flex;
    background: var(--surface-hover);
    padding: 4px;
    border-radius: 999px;
    gap: 2px;
  }
  .tab-btn {
    padding: 7px 16px;
    border-radius: 999px;
    border: none;
    background: transparent;
    color: var(--ink-muted);
    font-size: 13px;
    font-weight: 600;
    cursor: pointer;
    transition: background-color 0.15s linear, color 0.15s linear;
  }
  .tab-btn.active {
    background: var(--surface);
    color: var(--ink);
    box-shadow: 0 1px 4px rgba(0, 0, 0, 0.10);
  }
  .modal-content {
    padding: 24px 26px 32px;
    overflow-y: auto;
    flex: 1;
  }
  .study-layout {
    display: grid;
    grid-template-columns: minmax(0, 1fr) 320px;
    gap: 28px;
    align-items: start;
  }
  .sticky-card {
    position: sticky;
    top: 0;
    border: 1px solid var(--border);
    border-radius: 16px;
    padding: 20px;
    background: var(--surface);
    box-shadow: var(--shadow-card);
    display: flex;
    flex-direction: column;
    gap: 14px;
  }
  .sticky-card h3 { margin: 0; font-size: 16px; }
  .eval-head { display: flex; gap: 24px; align-items: center; flex-wrap: wrap; margin-bottom: 24px; }
  .eval-score {
    width: 112px; height: 112px; border-radius: 50%; flex: none;
    display: grid; place-content: center; text-align: center;
    background: conic-gradient(var(--accent) calc(var(--pct) * 1%), var(--surface-muted) 0);
    position: relative;
  }
  .eval-score::before { content: ""; position: absolute; inset: 10px; border-radius: 50%; background: var(--surface); }
  .eval-score > * { position: relative; }
  .eval-score b { font-size: 30px; line-height: 1; }
  .eval-score small { font-size: 12px; color: var(--ink-muted); }
  .eval-verdict { font-size: 20px; font-weight: 700; margin: 0 0 4px; }
  .eval-potential { margin: 0; color: var(--ink-muted); font-size: 14px; }
  .eval-potential strong { color: var(--accent); }
  .eval-section-title { font-size: 15px; margin: 24px 0 10px; }
  .eval-criteria { display: grid; gap: 12px; }
  .eval-crit-row { display: grid; grid-template-columns: minmax(160px, 240px) 1fr 56px; gap: 12px; align-items: center; font-size: 14px; }
  .eval-crit-name { font-weight: 600; }
  .eval-crit-note { grid-column: 1 / -1; margin: -6px 0 0; font-size: 13px; color: var(--ink-muted); }
  .eval-bar { height: 8px; border-radius: 999px; background: var(--surface-muted); overflow: hidden; }
  .eval-bar > span { display: block; height: 100%; border-radius: inherit; background: var(--accent); }
  .eval-crit-score { text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; }
  .eval-cols { display: grid; grid-template-columns: 1fr 1fr; gap: 16px; }
  .eval-box { border: 1px solid var(--border); border-radius: 16px; padding: 16px 18px; }
  .eval-box h3 { margin: 0 0 10px; font-size: 15px; }
  .eval-box ul { margin: 0; padding-left: 0; list-style: none; display: grid; gap: 8px; font-size: 14px; line-height: 1.5; }
  .eval-box li { display: grid; grid-template-columns: 20px 1fr; }
  .eval-good li::before { content: "✓"; color: #15803d; font-weight: 700; }
  .eval-bad li::before { content: "✕"; color: #b91c1c; font-weight: 700; }
  .eval-improve { margin: 0; padding: 0; list-style: none; display: grid; gap: 10px; counter-reset: imp; }
  .eval-improve li {
    counter-increment: imp; display: grid; grid-template-columns: 28px 1fr auto; gap: 10px; align-items: start;
    border: 1px solid var(--border); border-radius: 14px; padding: 12px 14px; font-size: 14px; line-height: 1.5;
  }
  .eval-improve li::before {
    content: counter(imp); width: 24px; height: 24px; border-radius: 50%; display: grid; place-content: center;
    background: var(--surface-muted); font-size: 12px; font-weight: 700;
  }
  .eval-meta { display: flex; gap: 6px; flex-wrap: wrap; margin-top: 4px; }
  .eval-chip { font-size: 11.5px; font-weight: 600; padding: 2px 8px; border-radius: 999px; background: var(--surface-muted); color: var(--ink-muted); }
  .eval-chip.prio-cao { background: #fee2e2; color: #991b1b; }
  .eval-chip.prio-trung-binh { background: #fef3c7; color: #92400e; }
  .eval-chip.prio-thap { background: #dcfce7; color: #166534; }
  .eval-gain { font-weight: 700; color: var(--accent); white-space: nowrap; }
  .sticky-list { margin: 0; padding-left: 18px; font-size: 13px; color: var(--ink-muted); display: grid; gap: 6px; }
  .prose h1, .prose h2, .prose h3 { margin-top: 1.25em; margin-bottom: 0.5em; line-height: 1.3; }
  .prose h1:first-child { margin-top: 0; font-size: 24px; }
  .prose h2 { font-size: 17.5px; border-bottom: 1px solid var(--border); padding-bottom: 6px; }
  .prose h3 { font-size: 15px; }
  .prose p, .prose li { font-size: 14.5px; line-height: 1.55; }
  .prose .md-img { display: block; max-width: 100%; height: auto; margin: 8px 0; border: 1px solid var(--border); border-radius: 12px; }
  .prose li > ul, .prose li > ol { margin: 4px 0; }
  .prose code {
    font-family: var(--font-mono);
    font-size: 12.5px;
    background: var(--surface-muted);
    padding: 2px 6px;
    border-radius: 6px;
  }
  .prose pre {
    background: var(--surface-muted);
    padding: 14px 16px;
    border-radius: 12px;
    overflow-x: auto;
  }
  .prose blockquote {
    margin: 12px 0;
    padding: 10px 14px;
    border-left: 3px solid var(--accent);
    background: var(--surface-subtle);
    border-radius: 0 10px 10px 0;
  }
  .table-wrap { overflow-x: auto; margin: 12px 0; }
  table { width: 100%; border-collapse: collapse; font-size: 13.5px; }
  th, td { border: 1px solid var(--border); padding: 8px 12px; text-align: left; }
  th { background: var(--surface-subtle); font-weight: 600; }
  .token-grid {
    display: grid;
    grid-template-columns: repeat(auto-fill, minmax(165px, 1fr));
    gap: 12px;
    margin-bottom: 20px;
  }
  .token-chip {
    border: 1px solid var(--border);
    border-radius: 12px;
    overflow: hidden;
    cursor: pointer;
    transition: transform 0.15s var(--ease-snappy);
  }
  .token-chip:hover { transform: translateY(-2px); }
  .token-chip-color { height: 50px; }
  .token-chip-meta { padding: 8px 10px; font-family: var(--font-mono); font-size: 12px; }
  .bento-shots {
    display: grid;
    grid-template-columns: repeat(2, minmax(0, 1fr));
    gap: 14px;
  }
  .shot-card {
    border: 1px solid var(--border);
    border-radius: 16px;
    overflow: hidden;
    margin: 0;
    background: var(--surface-subtle);
  }
  .shot-card.hero-shot { grid-column: 1 / -1; }
  .shot-card img { width: 100%; display: block; }
  .shot-cap { padding: 10px 14px; font-size: 13px; font-weight: 600; }
  .mobile-nav { display: none; }
  @media (max-width: 900px) {
    .study-layout { grid-template-columns: 1fr; }
    .sticky-card { position: static; }
    .eval-cols { grid-template-columns: 1fr; }
    .eval-crit-row { grid-template-columns: 1fr 56px; }
    .eval-crit-row .eval-bar { grid-column: 1 / -1; grid-row: 2; }
  }
  @media (max-width: 640px) {
    .container { padding: 0 16px; }
    .topbar-main { min-height: 70px; padding: 10px 0; }
    .brand, .header-actions, .pill-divider, .cat-select, .stats { display: none; }
    .search-pill { max-width: none; width: 100%; padding: 6px 8px 6px 16px; }
    .grid { grid-template-columns: 1fr; gap: 24px; }
    .bento-shots { grid-template-columns: 1fr; }
    .main-body { padding-bottom: 88px; }
    .mobile-nav {
      position: fixed;
      bottom: 0;
      left: 0;
      right: 0;
      height: 62px;
      background: var(--bg);
      border-top: 1px solid var(--border);
      display: flex;
      justify-content: space-around;
      align-items: center;
      z-index: 30;
    }
    .m-nav-btn {
      border: none;
      background: transparent;
      color: var(--ink-muted);
      font-size: 11px;
      font-weight: 600;
      display: flex;
      flex-direction: column;
      align-items: center;
      gap: 3px;
      cursor: pointer;
    }
    .m-nav-btn.active { color: var(--accent); }
  }
</style>
</head>
<body>
<header class="topbar">
  <div class="container">
    <div class="topbar-main">
      <div class="brand" id="brand-reset" title="Về trang tất cả">
        <svg width="26" height="26" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
          <rect x="3" y="3" width="8" height="8" rx="2"></rect>
          <rect x="13" y="3" width="8" height="8" rx="2"></rect>
          <rect x="3" y="13" width="8" height="8" rx="2"></rect>
          <path d="M13 17h8M17 13v8"></path>
        </svg>
        <div>
          <span class="brand-name">UI/UX Library</span>
          <span class="brand-sub">Design System &amp; BA Research</span>
        </div>
      </div>

      <div class="search-pill" role="search">
        <input id="search" class="search-input" type="search" placeholder="Tìm website, domain, bài học UI/UX…">
        <span class="pill-divider" aria-hidden="true"></span>
        <select id="cat-select" class="cat-select" aria-label="Lọc theo lĩnh vực"></select>
        <button id="search-btn" class="search-go" type="button" aria-label="Tìm kiếm">
          <svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
            <circle cx="11" cy="11" r="8"></circle>
            <path d="m21 21-4.3-4.3"></path>
          </svg>
        </button>
      </div>

      <div class="header-actions">
        <button id="fav-filter-btn" class="btn-pill" type="button">Đã ghim (<span id="fav-count">0</span>)</button>
        <button id="theme-toggle" class="btn-pill" type="button">Chế độ tối</button>
      </div>
    </div>

    <div class="cat-strip-wrap">
      <div id="filters" class="filters" role="tablist" aria-label="Danh mục tag"></div>
      <div id="stats" class="stats"></div>
    </div>
  </div>
</header>

<main class="container main-body">
  <div id="grid" class="grid"></div>
</main>

<nav class="mobile-nav" aria-label="Điều hướng di động">
  <button id="m-nav-all" class="m-nav-btn active" type="button">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="11" cy="11" r="8"/><path d="m21 21-4.3-4.3"/></svg>
    <span>Khám phá</span>
  </button>
  <button id="m-nav-fav" class="m-nav-btn" type="button">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/></svg>
    <span>Đã ghim</span>
  </button>
  <button id="m-nav-theme" class="m-nav-btn" type="button">
    <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 3a6 6 0 0 0 9 9 9 9 0 1 1-9-9Z"/></svg>
    <span>Giao diện</span>
  </button>
</nav>

<dialog id="modal">
  <div class="modal-shell">
    <div class="modal-head">
      <div>
        <h2 id="m-title" style="margin:0;font-size:19px;font-weight:700;"></h2>
        <div id="m-sub" style="font-size:12.5px;color:var(--ink-muted);margin-top:3px;"></div>
      </div>
      <div style="display:flex;gap:8px;align-items:center;">
        <a id="m-url" class="btn-pill" href="#" target="_blank" rel="noopener noreferrer" style="text-decoration:none;">Mở web gốc</a>
        <button id="m-close" class="btn-pill" type="button" aria-label="Đóng hộp thoại">Đóng</button>
      </div>
    </div>
    <div class="segmented-wrap">
      <div class="segmented" role="tablist">
        <button class="tab-btn active" data-tab="study" type="button">Phân tích UI/UX &amp; BA</button>
        <button class="tab-btn" data-tab="evaluation" type="button">Đánh giá UI/UX</button>
        <button class="tab-btn" data-tab="tokens" type="button">Design Tokens &amp; CSS</button>
        <button class="tab-btn" data-tab="designmd" type="button">DESIGN.md</button>
        <button class="tab-btn" data-tab="shots" type="button">Thư viện ảnh (Bento)</button>
      </div>
      <div id="m-score" style="font-size:13px;font-weight:600;color:var(--ink);"></div>
    </div>
    <div id="m-body" class="modal-content"></div>
  </div>
</dialog>

<script type="application/json" id="library-data">__DATA_JSON__</script>
<script type="application/json" id="library-meta">__META_JSON__</script>
<script>
(() => {
  const studies = JSON.parse(document.getElementById('library-data').textContent || '[]');
  const libMeta = JSON.parse(document.getElementById('library-meta').textContent || '{}');
  const libraryRoot = libMeta.libraryRoot || '';
  const grid = document.getElementById('grid');
  const filtersEl = document.getElementById('filters');
  const statsEl = document.getElementById('stats');
  const searchEl = document.getElementById('search');
  const catSelect = document.getElementById('cat-select');
  const favFilterBtn = document.getElementById('fav-filter-btn');
  const favCountEl = document.getElementById('fav-count');
  const modal = document.getElementById('modal');
  const mTitle = document.getElementById('m-title');
  const mSub = document.getElementById('m-sub');
  const mUrl = document.getElementById('m-url');
  const mScore = document.getElementById('m-score');
  const mBody = document.getElementById('m-body');
  const themeBtn = document.getElementById('theme-toggle');

  let activeTag = 'ALL';
  let onlyPinned = false;
  let activeStudy = null;
  let activeTab = 'study';
  let pinnedSlugs = new Set(JSON.parse(localStorage.getItem('ux-lib-pinned') || '[]'));

  function toggleTheme() {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    document.documentElement.setAttribute('data-theme', isDark ? 'light' : 'dark');
    localStorage.setItem('ux-lib-theme', isDark ? 'light' : 'dark');
    themeBtn.textContent = isDark ? 'Chế độ tối' : 'Chế độ sáng';
  }
  if ((localStorage.getItem('ux-lib-theme') || 'light') === 'dark') {
    document.documentElement.setAttribute('data-theme', 'dark');
    themeBtn.textContent = 'Chế độ sáng';
  }
  themeBtn.addEventListener('click', toggleTheme);
  document.getElementById('m-nav-theme').addEventListener('click', toggleTheme);

  const categories = ['ALL', ...new Set(studies.map((s) => s.category).filter(Boolean))];
  for (const cat of categories) {
    const opt = document.createElement('option');
    opt.value = cat;
    opt.textContent = cat === 'ALL' ? 'Mọi lĩnh vực' : cat;
    catSelect.appendChild(opt);
  }
  catSelect.addEventListener('change', () => {
    activeTag = catSelect.value;
    renderFilters();
    renderGrid();
  });

  const allTags = ['ALL', ...new Set(studies.flatMap((s) => [s.category, ...(s.tags || [])]).filter(Boolean))];

  function renderFilters() {
    filtersEl.innerHTML = '';
    for (const tag of allTags) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.className = 'cat-tab' + (activeTag === tag && !onlyPinned ? ' active' : '');
      btn.textContent = tag === 'ALL' ? 'Tất cả' : tag;
      btn.addEventListener('click', () => {
        onlyPinned = false;
        activeTag = tag;
        if (categories.includes(tag)) catSelect.value = tag;
        else catSelect.value = 'ALL';
        syncFavButtons();
        renderFilters();
        renderGrid();
      });
      filtersEl.appendChild(btn);
    }
  }

  function syncFavButtons() {
    favCountEl.textContent = String(pinnedSlugs.size);
    favFilterBtn.classList.toggle('active', onlyPinned);
    document.getElementById('m-nav-all').classList.toggle('active', !onlyPinned);
    document.getElementById('m-nav-fav').classList.toggle('active', onlyPinned);
  }

  favFilterBtn.addEventListener('click', () => {
    onlyPinned = !onlyPinned;
    syncFavButtons();
    renderFilters();
    renderGrid();
  });
  document.getElementById('m-nav-all').addEventListener('click', () => {
    onlyPinned = false;
    syncFavButtons();
    renderFilters();
    renderGrid();
  });
  document.getElementById('m-nav-fav').addEventListener('click', () => {
    onlyPinned = true;
    syncFavButtons();
    renderFilters();
    renderGrid();
  });
  document.getElementById('brand-reset').addEventListener('click', () => {
    onlyPinned = false;
    activeTag = 'ALL';
    searchEl.value = '';
    catSelect.value = 'ALL';
    syncFavButtons();
    renderFilters();
    renderGrid();
  });

  function togglePin(slug, e) {
    e.stopPropagation();
    if (pinnedSlugs.has(slug)) pinnedSlugs.delete(slug);
    else pinnedSlugs.add(slug);
    localStorage.setItem('ux-lib-pinned', JSON.stringify([...pinnedSlugs]));
    syncFavButtons();
    renderGrid();
  }

  function renderGrid() {
    const q = searchEl.value.trim().toLowerCase();
    const list = studies.filter((s) => {
      if (onlyPinned && !pinnedSlugs.has(s.slug)) return false;
      const tagOk = activeTag === 'ALL' || s.category === activeTag || (s.tags || []).includes(activeTag);
      if (!tagOk) return false;
      if (!q) return true;
      const hay = [s.title, s.domain, s.category, s.style, s.summary, ...(s.tags || []), ...(s.highlights || [])].join(' ').toLowerCase();
      return hay.includes(q);
    });

    statsEl.textContent = `${list.length} / ${studies.length} website`;
    if (!list.length) {
      grid.innerHTML = '<div class="empty-state">Chưa có website nào khớp điều kiện lọc. Hãy thử đổi từ khóa hoặc dùng skill <code>ui-ux-library</code> để trích xuất thêm!</div>';
      return;
    }

    grid.innerHTML = '';
    for (const s of list) {
      const card = document.createElement('article');
      card.className = 'card';
      const firstShot = (s.screenshots || [])[0];
      const thumbHtml = firstShot
        ? `<img src="${escapeAttr(firstShot.src)}" alt="${escapeAttr(s.title)}">`
        : `<div class="thumb-empty">Chưa có ảnh chụp</div>`;
      const isPinned = pinnedSlugs.has(s.slug);
      const badgeHtml = s.category ? `<span class="badge-guest">${escapeHtml(s.category)}</span>` : '';
      const swatchHtml = (s.palette || []).slice(0, 5).map((c) => `<span class="swatch-dot" title="${escapeAttr(c)}" style="background:${safeColor(c)}"></span>`).join('');
      const scoreHtml = s.score ? `<span class="card-score">★ ${escapeHtml(s.score.replace('/10', ''))}</span>` : '';

      card.innerHTML = `
        <div class="thumb">
          ${thumbHtml}
          ${badgeHtml}
          <button class="fav-btn ${isPinned ? 'pinned' : ''}" type="button" aria-label="${escapeAttr((isPinned ? 'Bỏ ghim: ' : 'Ghim mẫu: ') + s.title)}">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="${isPinned ? 'currentColor' : 'none'}" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
              <path d="M19 14c1.49-1.46 3-3.21 3-5.5A5.5 5.5 0 0 0 16.5 3c-1.76 0-3 .5-4.5 2-1.5-1.5-2.74-2-4.5-2A5.5 5.5 0 0 0 2 8.5c0 2.3 1.5 4.05 3 5.5l7 7Z"/>
            </svg>
          </button>
        </div>
        <div class="card-meta">
          <div class="card-row1">
            <h2 class="card-title">${escapeHtml(s.title)}</h2>
            ${scoreHtml}
          </div>
          <div class="card-row2">
            <span class="card-domain">${escapeHtml(s.domain || s.url)} · ${escapeHtml(s.capturedAt)}</span>
            <span class="swatches">${swatchHtml}</span>
          </div>
          <p class="card-summary">${escapeHtml(s.summary || '')}</p>
        </div>
      `;
      card.querySelector('.fav-btn').addEventListener('click', (e) => togglePin(s.slug, e));
      card.addEventListener('click', () => openStudy(s));
      grid.appendChild(card);
    }
  }

  function openStudy(study) {
    activeStudy = study;
    activeTab = 'study';
    mTitle.textContent = study.title;
    mSub.textContent = [study.domain, study.category, study.style, study.density, study.capturedAt].filter(Boolean).join(' · ');
    mUrl.href = study.url || '#';
    mUrl.style.display = study.url ? 'inline-flex' : 'none';
    mScore.textContent = study.score ? `★ ${study.score}` : '';
    updateTabs();
    renderModalBody();
    modal.showModal();
  }

  function updateTabs() {
    document.querySelectorAll('.tab-btn').forEach((b) => {
      b.classList.toggle('active', b.dataset.tab === activeTab);
    });
  }

  function buildPromptAntigravity(study) {
    const studyDir = study.dir || study.slug;
    const baseDir = libraryRoot ? `${libraryRoot}/studies/${studyDir}` : `studies/${studyDir}`;
    return [
      `Thiết kế và triển khai giao diện [MÔ TẢ MÀN HÌNH / TÍNH NĂNG CỦA TÔI] dựa theo chuẩn UI/UX của "${study.title}" trong thư viện cá nhân:`,
      `- Đọc hướng dẫn phân tích chi tiết tại: ${baseDir}/study.md`,
      ...(study.designMd ? [`- Design system chuẩn DESIGN.md (token + quy tắc): ${baseDir}/DESIGN.md`] : []),
      `- Áp dụng bộ Design Tokens tại: ${baseDir}/tokens.css (và ${baseDir}/tokens.json)`,
      `- Tham chiếu ảnh mẫu trực quan trong: ${baseDir}/screenshots/`,
      `- Phong cách & mật độ: ${study.style || 'theo study'} · ${study.density || 'Standard'} · Mode ${study.mode || 'Operate'}`,
      `- Giữ nguyên kỷ luật phân cấp thị giác, microcopy rõ ràng, WCAG AA (>=4.5:1) và kiểm tra responsive Mobile 375px.`,
    ].join('\n');
  }

  function buildPromptStandalone(study) {
    const highlights = (study.highlights || []).map((h) => `- ${h}`).join('\n');
    const css = (study.tokensCss || '').trim();
    return [
      `Hãy thiết kế và code giao diện [MÔ TẢ MÀN HÌNH / TÍNH NĂNG CỦA TÔI] lấy cảm hứng từ hệ thống UI/UX của "${study.title}" (${study.url || study.domain}):`,
      ``,
      `## Định hướng hệ thống`,
      `- Style: ${study.style || 'Minimalism'} | Density: ${study.density || 'Standard'} | Mode: ${study.mode || 'Operate'}`,
      `- Font: ${study.typography?.fontFamily || 'sans-serif'} (Body ${study.typography?.baseSize || '14px'}, H1 ${study.typography?.headingSize || '26px'})`,
      `- Tóm tắt: ${study.summary || ''}`,
      ``,
      `## Nguyên tắc UX/UI cốt lõi cần giữ`,
      highlights || '- Giữ bố cục tối giản, phân cấp rõ ràng và minh bạch trạng thái.',
      ``,
      study.designMd
        ? `## Design system (DESIGN.md)\n\x60\x60\x60markdown\n${study.designMd.trim()}\n\x60\x60\x60`
        : (css ? `## Design Tokens (CSS Variables)\n\x60\x60\x60css\n${css}\n\x60\x60\x60` : `## Palette\n${(study.palette || []).join(', ')}`),
      ``,
      `## Yêu cầu chất lượng`,
      `- Đảm bảo tương phản chữ thường >= 4.5:1, hỗ trợ điều hướng bàn phím & aria-label cho nút icon.`,
      `- Responsive chuẩn trên Desktop và Mobile 375px (không tràn ngang, touch target >= 44px).`,
    ].join('\n');
  }

  // Download from the embedded text: works offline on file://, where <a download> to a local path is ignored.
  function downloadText(filename, text) {
    const url = URL.createObjectURL(new Blob([text], { type: 'text/markdown;charset=utf-8' }));
    const a = document.createElement('a');
    a.href = url;
    a.download = filename;
    document.body.appendChild(a);
    a.click();
    a.remove();
    setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  function copyWithFeedback(btn, text, defaultLabel) {
    navigator.clipboard?.writeText(text);
    btn.textContent = 'Đã copy vào clipboard!';
    setTimeout(() => { btn.textContent = defaultLabel; }, 1600);
  }

  function renderModalBody() {
    if (!activeStudy) return;
    if (activeTab === 'study') {
      const pagesHtml = (activeStudy.pages || []).map((p) => `
        <hr style="margin:24px 0;border:none;border-top:1px solid var(--border)">
        <div style="font-size:12px;font-weight:700;color:var(--accent);text-transform:uppercase;letter-spacing:.04em">Page Override: ${escapeHtml(p.name)}</div>
        ${p.html}
      `).join('');
      const hlHtml = (activeStudy.highlights || []).map((h) => `<li>${escapeHtml(h)}</li>`).join('');
      const colorSwatches = (activeStudy.palette || []).map((c) => {
        const clean = c.split(' ')[0];
        return `<button type="button" title="Copy ${escapeAttr(clean)}" data-copy-color="${escapeAttr(clean)}" style="width:24px;height:24px;border-radius:50%;border:1px solid var(--border);background:${safeColor(clean)};cursor:pointer"></button>`;
      }).join('');
      mBody.innerHTML = `
        <div class="study-layout">
          <div class="prose">${activeStudy.studyHtml || '<p>Chưa có nội dung study.md.</p>'}${pagesHtml}</div>
          <aside class="sticky-card">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <h3>Dùng ngay với AI</h3>
              <span style="font-size:12px;color:var(--ink-muted)">${escapeHtml(activeStudy.mode || '')}</span>
            </div>
            <button id="sticky-copy-agy" class="btn-cta" type="button">Copy Prompt (Antigravity)</button>
            <button id="sticky-copy-any" class="btn-pill" type="button" style="width:100%;justify-content:center">Copy Prompt (Mọi AI khác)</button>
            ${activeStudy.designMd ? '<button id="sticky-dl-design" class="btn-pill" type="button" style="width:100%;justify-content:center">Tải DESIGN.md</button>' : ''}
            ${activeStudy.tokensCss ? '<button id="sticky-copy-css" class="btn-pill" type="button" style="width:100%;justify-content:center">Copy tokens.css</button>' : ''}
            <hr style="border:none;border-top:1px solid var(--border);margin:2px 0">
            <ul class="sticky-list">${hlHtml || '<li>Chưa có ghi chú nổi bật.</li>'}</ul>
            <div>
              <div style="font-size:12px;font-weight:600;margin-bottom:6px">Bảng màu (bấm để copy)</div>
              <div style="display:flex;flex-wrap:wrap;gap:6px">${colorSwatches}</div>
            </div>
            <div style="font-size:12.5px;color:var(--ink-muted)">
              <strong>Font:</strong> ${escapeHtml(activeStudy.typography?.fontFamily || 'N/A')}
            </div>
            <button id="sticky-go-shots" class="btn-pill" type="button" style="width:100%;justify-content:center">Xem ${(activeStudy.screenshots || []).length} ảnh chụp màn hình</button>
          </aside>
        </div>
      `;
      document.getElementById('sticky-copy-agy').addEventListener('click', (e) => {
        copyWithFeedback(e.currentTarget, buildPromptAntigravity(activeStudy), 'Copy Prompt (Antigravity)');
      });
      document.getElementById('sticky-copy-any').addEventListener('click', (e) => {
        copyWithFeedback(e.currentTarget, buildPromptStandalone(activeStudy), 'Copy Prompt (Mọi AI khác)');
      });
      const sDesign = document.getElementById('sticky-dl-design');
      if (sDesign) {
        sDesign.addEventListener('click', () => downloadText('DESIGN.md', activeStudy.designMd || ''));
      }
      const sCopy = document.getElementById('sticky-copy-css');
      if (sCopy) {
        sCopy.addEventListener('click', (e) => {
          copyWithFeedback(e.currentTarget, activeStudy.tokensCss || '', 'Copy tokens.css');
        });
      }
      document.getElementById('sticky-go-shots').addEventListener('click', () => {
        activeTab = 'shots';
        updateTabs();
        renderModalBody();
      });
      return;
    }
    if (activeTab === 'evaluation') {
      mBody.innerHTML = renderEvaluation(activeStudy.evaluation);
      return;
    }
    if (activeTab === 'designmd') {
      const md = activeStudy.designMd || '';
      if (!md) {
        mBody.innerHTML = '<div class="empty-state">Study này chưa có DESIGN.md. Chạy <code>scripts/build_design_md.py --study-dir studies/' + escapeHtml(activeStudy.dir || activeStudy.slug) + '</code> (cần tokens.json do build_tokens.py sinh ra) rồi build lại thư viện.</div>';
        return;
      }
      const href = `studies/${encodeURIComponent(activeStudy.dir || activeStudy.slug)}/DESIGN.md`;
      mBody.innerHTML = `
        <div style="display:flex;justify-content:space-between;align-items:center;gap:12px;flex-wrap:wrap;margin-bottom:8px">
          <p style="margin:0;color:var(--ink-muted);font-size:13px">Design system theo chuẩn mở <strong>DESIGN.md</strong> (Google Labs): front matter YAML chứa token đo thật, phần markdown là quy tắc dùng. Đưa file này cho Stitch, Claude, Cursor… để tái dựng đúng phong cách.</p>
          <div style="display:flex;gap:8px">
            <a class="btn-pill" href="${escapeAttr(href)}" target="_blank" rel="noopener">Mở file</a>
            <button id="copy-design-btn" class="btn-pill" type="button">Copy</button>
            <button id="dl-design-btn" class="btn-cta" type="button" style="width:auto;height:38px">Tải DESIGN.md</button>
          </div>
        </div>
        <pre style="background:var(--surface-muted);padding:12px;border-radius:12px;overflow:auto;max-height:70vh;white-space:pre-wrap">${escapeHtml(md)}</pre>`;
      document.getElementById('copy-design-btn').addEventListener('click', (e) => {
        copyWithFeedback(e.currentTarget, md, 'Copy');
      });
      document.getElementById('dl-design-btn').addEventListener('click', () => downloadText('DESIGN.md', md));
      return;
    }
    if (activeTab === 'shots') {
      const shots = activeStudy.screenshots || [];
      if (!shots.length) {
        mBody.innerHTML = '<p style="color:var(--ink-muted)">Chưa có ảnh chụp màn hình.</p>';
        return;
      }
      mBody.innerHTML = `<div class="bento-shots">${shots.map((sh, idx) => `
        <figure class="shot-card ${idx === 0 ? 'hero-shot' : ''}">
          <img src="${escapeAttr(sh.src)}" alt="${escapeAttr(sh.label)}">
          <figcaption class="shot-cap">${escapeHtml(sh.label)}</figcaption>
        </figure>`).join('')}</div>`;
      return;
    }
    const palette = activeStudy.palette || [];
    const t = activeStudy.tokens || {};
    const typo = activeStudy.typography || {};
    const tokensCss = activeStudy.tokensCss || '';
    const swatches = palette.map((c) => {
      const clean = c.split(' ')[0];
      return `<div class="token-chip" data-copy-color="${escapeAttr(clean)}" title="Bấm để copy mã màu">
        <div class="token-chip-color" style="background:${safeColor(clean)}"></div>
        <div class="token-chip-meta">${escapeHtml(c)}</div>
      </div>`;
    }).join('');
    const cssBlock = tokensCss
      ? `<div style="display:flex;justify-content:space-between;align-items:center;margin:16px 0 8px"><h3 style="margin:0">CSS Variables (tokens.css)</h3><button id="copy-css-btn" class="btn-pill" type="button">Copy CSS</button></div><pre style="background:var(--surface-muted);padding:12px;border-radius:12px;overflow:auto;max-height:280px">${escapeHtml(tokensCss)}</pre>`
      : '';
    mBody.innerHTML = `
      <h3 style="margin-top:0">Bảng màu chính (bấm để copy)</h3>
      <div class="token-grid">${swatches || '<p>Chưa có bảng màu.</p>'}</div>
      ${cssBlock}
      <h3>Typography tóm tắt</h3>
      <pre style="background:var(--surface-muted);padding:12px;border-radius:12px;overflow:auto">${escapeHtml(JSON.stringify(typo, null, 2))}</pre>
      <h3>Dữ liệu đo &amp; W3C DTCG (tokens.json)</h3>
      <pre style="background:var(--surface-muted);padding:12px;border-radius:12px;overflow:auto;max-height:360px">${escapeHtml(JSON.stringify(t, null, 2))}</pre>
    `;
    const copyBtn = document.getElementById('copy-css-btn');
    if (copyBtn) {
      copyBtn.addEventListener('click', () => {
        navigator.clipboard?.writeText(tokensCss);
        copyBtn.textContent = 'Đã copy!';
        setTimeout(() => { copyBtn.textContent = 'Copy CSS'; }, 1500);
      });
    }
  }

  function verdictFor(score) {
    if (score >= 9) return 'Xuất sắc';
    if (score >= 7.5) return 'Tốt';
    if (score >= 6) return 'Khá';
    if (score >= 4) return 'Trung bình';
    return 'Yếu';
  }
  const fmt = (n) => (Math.round(n * 10) / 10).toLocaleString('vi-VN');
  const slugify = (s) => String(s || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/đ/g, 'd').replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '');

  function renderEvaluation(ev) {
    if (!ev) {
      return '<div class="empty-state">Study này chưa có mục đánh giá. Chạy lại skill <code>ui-ux-library</code> để chấm điểm theo 5 tiêu chí (trường <code>evaluation</code> trong meta.json).</div>';
    }
    const score = ev.score ?? 0;
    const head = `
      <div class="eval-head">
        <div class="eval-score" style="--pct:${Math.max(0, Math.min(100, score * 10))}" role="img" aria-label="Điểm ${fmt(score)} trên 10">
          <b>${fmt(score)}</b><small>/ 10</small>
        </div>
        <div>
          <p class="eval-verdict">${verdictFor(score)}</p>
          ${ev.potential != null && ev.potential > score
            ? `<p class="eval-potential">Có thể đạt <strong>${fmt(ev.potential)}/10</strong> nếu áp dụng ${ev.improvements.length} cải thiện bên dưới.</p>`
            : ''}
        </div>
      </div>`;
    const criteria = (ev.criteria || []).map((c) => `
      <div class="eval-crit-row">
        <span class="eval-crit-name">${escapeHtml(c.name)}</span>
        <div class="eval-bar"><span style="width:${c.max ? (c.score / c.max) * 100 : 0}%"></span></div>
        <span class="eval-crit-score">${fmt(c.score)}/${fmt(c.max)}</span>
        ${c.note ? `<p class="eval-crit-note">${escapeHtml(c.note)}</p>` : ''}
      </div>`).join('');
    const list = (items, empty) => items.length ? items.map((x) => `<li><span>${escapeHtml(x)}</span></li>`).join('') : `<li><span>${empty}</span></li>`;
    const improvements = (ev.improvements || []).map((i) => `
      <li>
        <div>
          ${escapeHtml(i.action)}
          <div class="eval-meta">
            ${i.priority ? `<span class="eval-chip prio-${escapeAttr(slugify(i.priority))}">Ưu tiên: ${escapeHtml(i.priority)}</span>` : ''}
            ${i.criterion ? `<span class="eval-chip">${escapeHtml(i.criterion)}</span>` : ''}
          </div>
        </div>
        ${i.gain ? `<span class="eval-gain">+${fmt(i.gain)} điểm</span>` : '<span></span>'}
      </li>`).join('');
    return `
      ${head}
      ${criteria ? `<h3 class="eval-section-title">Điểm theo tiêu chí</h3><div class="eval-criteria">${criteria}</div>` : ''}
      <div class="eval-cols" style="margin-top:24px">
        <div class="eval-box eval-good"><h3>Điểm mạnh</h3><ul>${list(ev.strengths || [], 'Chưa ghi nhận.')}</ul></div>
        <div class="eval-box eval-bad"><h3>Điểm yếu</h3><ul>${list(ev.weaknesses || [], 'Chưa ghi nhận.')}</ul></div>
      </div>
      <h3 class="eval-section-title">Cần cải thiện để tăng điểm</h3>
      ${improvements ? `<ol class="eval-improve">${improvements}</ol>` : '<p style="color:var(--ink-muted)">Chưa có đề xuất.</p>'}
    `;
  }

  function escapeHtml(v) {
    return String(v ?? '').replace(/[&<>"']/g, (m) => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[m]));
  }
  function escapeAttr(v) { return escapeHtml(v); }
  // Only real CSS colors may reach a style attribute; anything else renders as transparent.
  function safeColor(v) {
    const c = String(v ?? '').split(' ')[0];
    return window.CSS && CSS.supports('color', c) ? escapeAttr(c) : 'transparent';
  }

  // Copy palette colors via delegation instead of inline onclick (no data inside JS strings).
  mBody.addEventListener('click', (e) => {
    const el = e.target.closest('[data-copy-color]');
    if (el) navigator.clipboard?.writeText(el.dataset.copyColor);
  });

  document.querySelectorAll('.tab-btn').forEach((b) => {
    b.addEventListener('click', () => { activeTab = b.dataset.tab; updateTabs(); renderModalBody(); });
  });
  document.getElementById('m-close').addEventListener('click', () => modal.close());
  modal.addEventListener('click', (e) => { if (e.target === modal) modal.close(); });
  searchEl.addEventListener('input', renderGrid);
  document.getElementById('search-btn').addEventListener('click', renderGrid);

  syncFavButtons();
  renderFilters();
  renderGrid();
})();
</script>
</body>
</html>
"""


def ensure_gitignore(library_dir: Path) -> None:
    gi = library_dir / ".gitignore"
    if not gi.exists():
        gi.write_text(".DS_Store\nThumbs.db\n__pycache__/\n*.pyc\n", encoding="utf-8")


def json_for_script(data: Any) -> str:
    """Serialize JSON for an inline <script> block: escaping every '<' means no
    '</script' (any case) or '<!--' in scraped text can end the block early."""
    return json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")


def build(library_dir: Path) -> Path:
    library_dir.mkdir(parents=True, exist_ok=True)
    (library_dir / "studies").mkdir(exist_ok=True)
    ensure_gitignore(library_dir)

    studies = load_studies(library_dir)
    payload = json_for_script(studies)
    lib_meta = json_for_script({"libraryRoot": str(library_dir)})
    output_html = HTML_TEMPLATE.replace("__DATA_JSON__", payload).replace("__META_JSON__", lib_meta)
    out_path = library_dir / "index.html"
    out_path.write_text(output_html, encoding="utf-8")
    print(f"Built {out_path} with {len(studies)} study item(s).")
    return out_path


def main() -> None:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles/pipes default to a legacy code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    parser = argparse.ArgumentParser(description="Build UI/UX Study Library index.html")
    parser.add_argument("--library", default=str(DEFAULT_LIBRARY), help="Library root directory")
    args = parser.parse_args()
    build(Path(os.path.expanduser(args.library)).resolve())


if __name__ == "__main__":
    main()
