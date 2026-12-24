#!/usr/bin/env python3
"""Write studies/<slug>/DESIGN.md in the open DESIGN.md format (github.com/google-labs-code/design.md):
YAML front matter with the measured tokens, then the markdown rationale in the spec's section order.

    python3 build_design_md.py --study-dir ~/Documents/UI-UX-Library/studies/<slug>

Inputs are files the skill already wrote, so nothing is copied by hand:
  tokens.json  (build_tokens.py) -> colors, typography, spacing, rounded, motion, components
  meta.json    -> name, description, Overview, and the optional prose in meta.designNotes;
                  without designNotes, Do's and Don'ts come from meta.evaluation.
Run it again after any --role change in build_tokens.py or any edit of meta.json.
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import re
from collections import Counter
from pathlib import Path
from typing import Any

_spec = importlib.util.spec_from_file_location("build_tokens", Path(__file__).with_name("build_tokens.py"))
bt = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(bt)

# build_tokens role -> DESIGN.md color token (spec's recommended names)
COLOR_NAMES = {
    "accent": "primary",
    "on-accent": "on-primary",
    "bg": "background",
    "surface": "surface",
    "text": "on-surface",
    "muted": "on-surface-variant",
    "border": "outline",
}
SCALE_NAMES = ["3xs", "2xs", "xs", "sm", "md", "lg", "xl", "2xl", "3xl", "4xl", "5xl", "6xl"]
HEADING_LEVELS = {"h1": "headline-display", "h2": "headline-lg", "h3": "headline-md", "h4": "headline-sm"}
SAFE_KEY = re.compile(r"^[A-Za-z][A-Za-z0-9_-]*$")


# ---------- YAML (front matter only needs maps, lists, strings and numbers) ----------

def yaml_scalar(v: Any) -> str:
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return bt.num(v)
    return json.dumps(str(v), ensure_ascii=False)  # JSON strings are valid YAML double-quoted scalars


def to_yaml(data: dict, indent: int = 0) -> list[str]:
    pad = "  " * indent
    lines: list[str] = []
    for key, value in data.items():
        k = key if SAFE_KEY.match(key) else json.dumps(key)
        if isinstance(value, dict):
            lines.append(f"{pad}{k}:")
            lines += to_yaml(value, indent + 1)
        elif isinstance(value, list):
            lines.append(f"{pad}{k}:")
            for item in value:
                if isinstance(item, dict):
                    first, *rest = to_yaml(item, indent + 2)
                    lines.append(f"{pad}  - {first.strip()}")
                    lines += rest
                else:
                    lines.append(f"{pad}  - {yaml_scalar(item)}")
        else:
            lines.append(f"{pad}{k}: {yaml_scalar(value)}")
    return lines


# ---------- token groups ----------

def colors(dtcg: dict) -> tuple[dict[str, str], dict[str, str], list[tuple[str, str]]]:
    """-> (tokens, source per token, unassigned extras)."""
    tokens: dict[str, str] = {}
    sources: dict[str, str] = {}
    extras: list[tuple[str, str]] = []
    for role, tok in (dtcg.get("color") or {}).items():
        value = tok.get("$value")
        if role.startswith("extra-"):
            extras.append((value, tok.get("$description", "")))
            continue
        name = COLOR_NAMES.get(role) or re.sub(r"[^a-z0-9]+", "-", role.lower()).strip("-")
        tokens[name] = value
        sources[name] = tok.get("$description", "")
    if "primary" not in tokens and "on-surface" in tokens:
        tokens = {"primary": tokens["on-surface"], **tokens}
        sources["primary"] = "trang không có màu nhấn rõ ràng nên primary = màu chữ chính (on-surface)"
    extras = [(v, d) for v, d in extras if v not in tokens.values()]
    order = list(COLOR_NAMES.values())
    ordered = {n: tokens[n] for n in order if n in tokens}
    ordered.update({n: v for n, v in tokens.items() if n not in ordered})
    return ordered, sources, extras


def line_height(lh: str | None, size: float) -> float | None:
    v = bt.PX_RE.findall(str(lh or ""))
    return round(float(v[0]) / size, 2) if v and size else None


def type_level(family: str, size: float, weight: Any, lh: str | None) -> dict[str, Any]:
    out: dict[str, Any] = {"fontFamily": family, "fontSize": f"{bt.num(size)}px"}
    if str(weight).isdigit():
        out["fontWeight"] = int(weight)
    ratio = line_height(lh, size)
    if ratio:
        out["lineHeight"] = ratio
    return out


def samples(m: dict) -> list[tuple[float, str, str, int]]:
    """typography.scaleSamples '14px / 20px / w400' -> [(size, lineHeight, weight, count)]."""
    out = []
    for e in (m.get("typography") or {}).get("scaleSamples") or []:
        parts = [p.strip() for p in str(e.get("value", "")).split("/")]
        size = bt.PX_RE.findall(parts[0]) if len(parts) == 3 else None
        if size:
            out.append((float(size[0]), parts[1], parts[2].lstrip("w"), e.get("count", 1)))
    return out


def typography(m: dict, mobile: dict | None) -> dict[str, Any]:
    fams = (m.get("typography") or {}).get("fontFamilies") or []
    family = bt.split_font_family(fams[0]["value"])[0] if fams else "sans-serif"
    out: dict[str, Any] = {}
    biggest: dict[str, tuple[float, dict]] = {}  # tag -> largest instance (small h2 labels are not the section titles)
    for h in (m.get("typography") or {}).get("headings") or []:
        tag, size = h.get("tag"), bt.PX_RE.findall(str(h.get("fontSize", "")))
        if tag in HEADING_LEVELS and size and float(size[0]) > biggest.get(tag, (0.0, {}))[0]:
            biggest[tag] = (float(size[0]), h)
    for tag, (size, h) in sorted(biggest.items()):
        out[HEADING_LEVELS[tag]] = type_level(family, size, h.get("fontWeight"), h.get("lineHeight"))
    smp = samples(m)
    if smp:
        body = max(smp, key=lambda s: s[3])
        out["body-md"] = type_level(family, body[0], body[2], body[1])
        for tag, (size, _) in biggest.items():  # a "heading" no larger than body text is styled as body
            if size <= body[0]:
                out.pop(HEADING_LEVELS[tag], None)
        by_size: Counter = Counter()
        for s in smp:
            by_size[s[0]] += s[3]
        for name, pick in (("body-sm", lambda v: v < body[0]), ("body-lg", lambda v: body[0] < v < 24)):
            sizes = [v for v in by_size if pick(v)]
            if sizes:
                size = max(sizes, key=lambda v: by_size[v])
                best = max((s for s in smp if s[0] == size), key=lambda s: s[3])
                out[name] = type_level(family, size, best[2], best[1])
    btn = (m.get("keyElements") or {}).get("primaryButton") or {}
    size = bt.PX_RE.findall(str(btn.get("fontSize", "")))
    if size and btn.get("text"):
        out["label-md"] = type_level(family, float(size[0]), btn.get("fontWeight"), btn.get("lineHeight"))
    if mobile:
        small = {k: v for k, v in typography(mobile, None).items() if k in ("headline-display", "body-md") and v != out.get(k)}
        if small:
            out["sm"] = small  # breakpoint group: values measured at 375px
    return out


def scale(values: list[tuple[str, str]]) -> dict[str, str]:
    """Ascending [(label, value)] -> t-shirt names, 'md' kept near the middle."""
    values = values[: len(SCALE_NAMES)]
    start = max(0, SCALE_NAMES.index("md") - len(values) // 2)
    start = min(start, len(SCALE_NAMES) - len(values))
    return {SCALE_NAMES[start + i]: v for i, (_, v) in enumerate(values)}


def px(v: str) -> float:
    return float(bt.PX_RE.findall(v)[0])


def rounded(dtcg: dict) -> dict[str, str]:
    radius = dtcg.get("radius") or {}
    numeric = sorted(((k, t["$value"]) for k, t in radius.items() if k != "pill" and bt.PX_RE.fullmatch(str(t["$value"]))),
                     key=lambda kv: px(kv[1]))
    out = {"none": "0px"} if numeric and px(numeric[0][1]) == 0 else {}
    out.update(scale([kv for kv in numeric if px(kv[1]) != 0]))
    if "pill" in radius:
        out["full"] = "9999px"
    return out


def spacing(dtcg: dict) -> dict[str, str]:
    vals = sorted(((k, t["$value"]) for k, t in (dtcg.get("spacing") or {}).items()), key=lambda kv: px(kv[1]))
    return scale(vals)


def easing_css(name: str, tok: dict) -> str:
    v = tok.get("$value")
    if name in bt.EASING_KEYWORDS:
        return name
    return f"cubic-bezier({', '.join(bt.num(x) for x in v)})" if isinstance(v, list) else str(v)


def motion(dtcg: dict) -> dict[str, dict]:
    durs = [t["$value"] for t in (dtcg.get("duration") or {}).values()]  # most frequent first
    eases = list((dtcg.get("easing") or {}).items())
    if not durs:
        return {}
    ease = easing_css(*eases[0]) if eases else "ease"
    # Only the most common transition becomes a token: which easing goes with the other durations is not measured.
    return {"state-change": {"duration": durs[0], "delay": "0ms", "timingFunction": ease}}


def ref_or_value(value: str, group: dict[str, str], prefix: str) -> str:
    for name, v in group.items():
        if v.upper() == value.upper():
            return f"{{{prefix}.{name}}}"
    return value


def components(m: dict, cols: dict[str, str], typo: dict, rnd: dict[str, str]) -> dict[str, dict]:
    out: dict[str, dict] = {}
    if "background" in cols and "on-surface" in cols:
        out["page"] = {"backgroundColor": "{colors.background}", "textColor": "{colors.on-surface}"}
        if "body-md" in typo:
            out["page"]["typography"] = "{typography.body-md}"
    if "surface" in cols and "on-surface" in cols:
        out["card"] = {"backgroundColor": "{colors.surface}", "textColor": "{colors.on-surface}"}
    if "on-surface-variant" in cols and "background" in cols:
        out["text-secondary"] = {"backgroundColor": "{colors.background}", "textColor": "{colors.on-surface-variant}"}
        if "body-sm" in typo:
            out["text-secondary"]["typography"] = "{typography.body-sm}"
    if "outline" in cols:
        out["divider"] = {"backgroundColor": "{colors.outline}", "height": "1px"}
    btn = (m.get("keyElements") or {}).get("primaryButton") or {}
    bg = bt.parse_color(btn.get("accentColor")) or bt.parse_color(btn.get("backgroundColor"))
    fg = bt.parse_color(btn.get("onAccentColor")) or bt.parse_color(btn.get("color"))
    if bg and btn.get("text"):
        b: dict[str, str] = {"backgroundColor": ref_or_value(bg["hex"], cols, "colors")}
        if fg:
            b["textColor"] = ref_or_value(fg["hex"], cols, "colors")
        if "label-md" in typo:
            b["typography"] = "{typography.label-md}"
        r = str(btn.get("borderRadius") or "")
        if bt.PX_RE.fullmatch(r) and px(r) >= 999 and "full" in rnd:
            b["rounded"] = "{rounded.full}"
        elif bt.PX_RE.fullmatch(r):
            b["rounded"] = ref_or_value(r, rnd, "rounded")
        pad = str(btn.get("padding") or "").split()
        if pad and all(bt.PX_RE.fullmatch(p) for p in pad) and any(px(p) for p in pad):
            b["padding"] = pad[-1] if len(pad) > 1 else pad[0]  # horizontal padding; full value is in the prose
        if btn.get("height"):
            b["height"] = f"{bt.num(round(float(btn['height'])))}px"
        out["button-primary"] = b
    return out


# ---------- prose ----------

def bullets(items: list[str]) -> str:
    return "\n".join(f"- {s}" for s in items)


def ratio(a: str, b: str) -> str:
    r = bt.contrast(a[:7], b[:7])
    verdict = "đạt AA" if r >= 4.5 else ("chỉ đạt AA cho chữ lớn" if r >= 3 else "không đạt AA")
    return f"{r:.2f}:1, {verdict}"


def build(study: Path) -> Path:
    tokens = json.loads((study / "tokens.json").read_text(encoding="utf-8"))
    measured = tokens.get("measured") or {}
    if "desktop" not in measured or "dtcg" not in tokens:
        raise SystemExit(f"{study / 'tokens.json'} không phải định dạng của build_tokens.py "
                         "(thiếu measured.desktop) — đo lại theo Bước 3 và chạy build_tokens.py trước.")
    meta_path = study / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    notes = meta.get("designNotes") or {}
    m, dtcg = measured["desktop"], tokens["dtcg"]

    cols, sources, extras = colors(dtcg)
    typo = typography(m, measured.get("mobile"))
    rnd, space, mot = rounded(dtcg), spacing(dtcg), motion(dtcg)
    comps = components(m, cols, typo, rnd)
    shadows = [t["$value"] for t in (dtcg.get("shadow") or {}).values()]

    front: dict[str, Any] = {"version": "alpha", "name": meta.get("title") or study.name}
    if meta.get("summary"):
        front["description"] = meta["summary"]
    omitted = [{"section": s, "reason": "không đo được trên trang"} for s, v in
               (("spacing", space), ("rounded", rnd), ("motion", mot), ("components", comps)) if not v]
    if omitted:
        front["omitted"] = omitted
    for key, value in (("colors", cols), ("typography", typo), ("rounded", rnd), ("spacing", space), ("motion", mot), ("components", comps)):
        if value:
            front[key] = value

    src = f"{meta.get('url', '')}".strip()
    when = meta.get("capturedAt") or (m.get("meta") or {}).get("capturedAt", "")
    body: list[str] = [f"# {' '.join(str(front['name']).split())}", ""]
    body.append(f"> Sinh tự động bởi `scripts/build_design_md.py` của skill ui-ux-library từ số đo computed style"
                f"{' của ' + src if src else ''}{' ngày ' + str(when)[:10] if when else ''}. Token trong front matter là giá trị đo thật; "
                "phần chữ là diễn giải. Đổi vai trò màu bằng `build_tokens.py --role` hoặc sửa `meta.json` → chạy lại, không sửa tay file này.")

    body += ["", "## Overview", ""]
    overview = notes.get("overview") or meta.get("summary") or ""
    facts = [f"**{k}:** {meta[k]}" for k in ("category", "mode", "style", "density") if meta.get(k)]
    body += [overview, ""] if overview else []
    if facts:
        body.append(bullets(facts))
    if meta.get("highlights"):
        body += ["", "Điểm đặc trưng:", "", bullets(meta["highlights"])]

    names = {"primary": "Primary", "on-primary": "On Primary", "background": "Background", "surface": "Surface",
             "on-surface": "On Surface", "on-surface-variant": "On Surface Variant", "outline": "Outline"}
    body += ["", "## Colors", ""]
    if notes.get("colors"):
        body += [notes["colors"], ""]
    lines = [f"**{names.get(n, n)} (`{v}`)**" + (f": {sources[n]}" if sources.get(n) else "") for n, v in cols.items()]
    body.append(bullets(lines))
    pairs = [("on-surface", "background"), ("on-surface", "surface"), ("on-surface-variant", "background"), ("on-primary", "primary")]
    checks = [f"`{a}` trên `{b}`: {ratio(cols[a], cols[b])}" for a, b in pairs if a in cols and b in cols]
    if checks:
        body += ["", "Tương phản WCAG đo từ token:", "", bullets(checks)]
    summary = (tokens.get("analysis") or {}).get("contrastSummary")
    if summary:
        body += ["", f"Kiểm toán tương phản trên trang: {summary}."]
    if extras:
        body += ["", "Màu xuất hiện nhiều nhưng chưa rõ vai trò (không đưa vào token, xem `@tokens.css`): "
                 + ", ".join(f"`{v}`" for v, _ in extras) + "."]

    body += ["", "## Typography", ""]
    if notes.get("typography"):
        body += [notes["typography"], ""]
    fams = (m.get("typography") or {}).get("fontFamilies") or []
    if fams:
        body += [f"Font stack đầy đủ: `{fams[0]['value']}`.", ""]
    tl = []
    for name, t in typo.items():
        if name == "sm":
            tl += [f"**{n} @375px:** {v['fontSize']}" + (f" / w{v['fontWeight']}" if 'fontWeight' in v else "") for n, v in t.items()]
        else:
            tl.append(f"**{name}:** {t['fontSize']}" + (f" / w{t['fontWeight']}" if "fontWeight" in t else "")
                      + (f" / line-height {bt.num(t['lineHeight'])}" if "lineHeight" in t else ""))
    body.append(bullets(tl))

    body += ["", "## Layout", ""]
    if notes.get("layout"):
        body += [notes["layout"], ""]
    hint = (tokens.get("analysis") or {}).get("densityHint")
    if hint:
        body.append(f"Mật độ: {hint}.")
    if not hint and not space:
        body.append("Không đo được padding/gap.")
    if space:
        body.append("Thang khoảng cách đo được (padding/gap lặp lại ≥ 2 lần): " + ", ".join(space.values()) + ".")

    body += ["", "## Elevation & Depth", ""]
    if notes.get("elevation"):
        body += [notes["elevation"], ""]
    body.append(bullets([f"`{s}`" for s in shadows]) if shadows else "Không đo được box-shadow nào: phân tầng bằng màu nền và viền.")

    body += ["", "## Shapes", ""]
    if notes.get("shapes"):
        body += [notes["shapes"], ""]
    if rnd:
        body.append("Bo góc đo được: " + ", ".join(f"{k} = {v}" for k, v in rnd.items()) + ".")
    if "circle" in (dtcg.get("radius") or {}):
        body.append("Có phần tử tròn (`border-radius: 50%`, thường là avatar/nút icon).")
    elif not rnd:
        body.append("Không đo được bo góc: các khối dùng góc vuông.")

    body += ["", "## Motion & Micro-interaction", ""]
    if notes.get("motion"):
        body += [notes["motion"], ""]
    if mot:
        durs = [t["$value"] for t in (dtcg.get("duration") or {}).values()]
        eases = [easing_css(n, t) for n, t in (dtcg.get("easing") or {}).items()]
        body.append("`state-change` là transition phổ biến nhất trên trang. Thời lượng đo được (phổ biến nhất trước): "
                    + ", ".join(durs) + (f"; easing: {', '.join(f'`{e}`' for e in eases)}" if eases else "") + ".")
    else:
        body.append("Không đo được transition nào.")

    if notes.get("voice"):
        v = notes["voice"]
        body += ["", "## Voice & Content Strategy", "", bullets(v) if isinstance(v, list) else str(v)]

    body += ["", "## Components", ""]
    if notes.get("components"):
        body += [notes["components"], ""]
    btn = (m.get("keyElements") or {}).get("primaryButton") or {}
    if "button-primary" in comps:
        body.append(f"- **button-primary:** nút chính \"{str(btn.get('text', ''))[:40]}\", padding gốc `{btn.get('padding')}`"
                    + (f", bo góc `{btn.get('borderRadius')}`" if btn.get("borderRadius") else "") + ".")
    for name, desc in (("page", "nền trang và chữ chính"), ("card", "khối nội dung trên nền surface"),
                       ("text-secondary", "chữ phụ/metadata"), ("divider", "đường phân cách 1px")):
        if name in comps:
            body.append(f"- **{name}:** {desc}.")
    if meta.get("screenshots") or (study / "screenshots").is_dir():
        body.append("- Ảnh chụp từng màn hình nằm trong thư mục `screenshots/` cạnh file này.")

    body += ["", "## Do's and Don'ts", ""]
    ev = meta.get("evaluation") or {}
    if notes.get("dos") or notes.get("donts"):
        dos = [f"- Do: {s}" for s in notes.get("dos", [])]
        donts = [f"- Don't: {s}" for s in notes.get("donts", [])]
    else:  # fall back to the UI/UX evaluation: keep strengths, apply improvements, avoid the weaknesses
        dos = [f"- Do (giữ điểm mạnh): {s}" for s in ev.get("strengths", [])] + \
            [f"- Do: {i['action']}" for i in ev.get("improvements", []) if isinstance(i, dict) and i.get("action")]
        donts = [f"- Don't (lỗi của bản gốc): {s}" for s in ev.get("weaknesses", [])]
    if "on-surface-variant" in cols and "background" in cols and bt.contrast(cols["on-surface-variant"][:7], cols["background"][:7]) < 4.5:
        donts.append("- Don't: dùng `on-surface-variant` cho chữ thường dưới 24px trên `background` (dưới 4.5:1).")
    body += dos + donts
    if not dos and not donts:
        body.append("- Do: giữ tương phản WCAG AA (4.5:1 cho chữ thường).")

    text = "---\n" + "\n".join(to_yaml(front)) + "\n---\n\n" + "\n".join(body).rstrip() + "\n"
    out = study / "DESIGN.md"
    out.write_text(text, encoding="utf-8")
    return out


def main() -> None:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles/pipes default to a legacy code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--study-dir", required=True, help="Thư mục studies/<slug>/ đã có tokens.json")
    out = build(Path(ap.parse_args().study_dir).expanduser().resolve())
    print(f"Đã ghi {out}")
    print("Kiểm tra theo chuẩn (nếu có Node.js): npx -y @google/design.md lint " + str(out))


if __name__ == "__main__":
    main()
