#!/usr/bin/env python3
"""Generate tokens.json (measured + W3C DTCG), tokens.css and the palette/typography of meta.json
from the output of references/extract-tokens.js, so no value is copied by hand.

    python3 build_tokens.py --study-dir ~/Documents/UI-UX-Library/studies/<slug> \\
        --measured desktop.json [--measured-mobile mobile.json] \\
        [--visual-results visual-results.json] [--role accent=#FF385C] [--role surface=none]

Roles are picked by fixed rules (see SKILL.md) and printed with their source so they can be checked
against the screenshots; override any of them with --role NAME=#HEX (or NAME=none to drop it).
"""

from __future__ import annotations

import argparse
import json
import sys
import re
import statistics
from collections import Counter
from pathlib import Path
from typing import Any

COLOR_RE = re.compile(r"^#([0-9A-Fa-f]{6})(?: \(a=([\d.]+)\))?(?: \[(.+)\])?$")
PX_RE = re.compile(r"(-?[\d.]+)px")
EASING_RE = re.compile(r"cubic-bezier\([^)]*\)|steps\([^)]*\)|ease-in-out|ease-in|ease-out|ease|linear|step-start|step-end")
EASING_KEYWORDS = {
    "ease": [0.25, 0.1, 0.25, 1],
    "ease-in": [0.42, 0, 1, 1],
    "ease-out": [0, 0, 0.58, 1],
    "ease-in-out": [0.42, 0, 0.58, 1],
    "linear": [0, 0, 1, 1],
}
ROLE_ORDER = ["accent", "on-accent", "text", "muted", "bg", "surface", "border"]


# ---------- parsing helpers ----------

def parse_color(value: str | None) -> dict | None:
    """'#11161F (a=0.5) [oklch(...)]' -> {'hex', 'alpha', 'authored'}; None if not a measured color."""
    if not value:
        return None
    m = COLOR_RE.match(value.strip())
    if not m:
        return None
    return {"hex": "#" + m.group(1).upper(), "alpha": float(m.group(2)) if m.group(2) else 1.0, "authored": m.group(3)}


def css_color(c: dict) -> str:
    if c.get("authored"):
        return c["authored"]
    if c["alpha"] < 1:
        return c["hex"] + format(round(c["alpha"] * 255), "02X")
    return c["hex"]


def luminance(hex_color: str) -> float:
    def ch(v: int) -> float:
        s = v / 255
        return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def is_neutral(hex_color: str, max_saturation: float = 0.25) -> bool:
    """Grey or tinted grey (low HSV saturation, e.g. slate #90A1B9): muted text, unlike link/brand colors."""
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    hi = max(r, g, b)
    return hi == 0 or (hi - min(r, g, b)) / hi <= max_saturation


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def px_values(entries: list[dict]) -> Counter:
    counts: Counter = Counter()
    for e in entries or []:
        for v in PX_RE.findall(str(e.get("value", ""))):
            n = float(v)
            if 0 < n <= 160:
                counts[round(n)] += e.get("count", 1)
    return counts


def num(n: float) -> str:
    return str(int(n)) if float(n).is_integer() else str(n)


def split_font_family(value: str) -> list[str]:
    parts, cur, quote = [], "", None
    for ch in value:
        if ch in "\"'":
            quote = None if quote == ch else (quote or ch)
            continue
        if ch == "," and not quote:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def duration_ms(token: str) -> float | None:
    token = token.strip()
    if token.endswith("ms"):
        return float(token[:-2])
    if token.endswith("s"):
        return float(token[:-1]) * 1000
    return None


# ---------- role selection ----------

def opaque_colors(entries: list[dict]) -> list[tuple[dict, int, int]]:
    """[(color, count, rank)] for opaque measured colors, most frequent first."""
    out = []
    for rank, e in enumerate(entries or [], start=1):
        c = parse_color(e.get("value"))
        if c and c["alpha"] >= 0.99:
            out.append((c, e.get("count", 1), rank))
    return out


def pick_roles(m: dict, sampled: int | str) -> dict[str, dict]:
    pal = m.get("palette", {})
    bgs = opaque_colors(pal.get("backgrounds"))
    text_bgs = opaque_colors(pal.get("textBackgrounds"))
    texts = opaque_colors(pal.get("textColors"))
    borders = opaque_colors(pal.get("borderColors"))
    btn = (m.get("keyElements") or {}).get("primaryButton") or {}
    roles: dict[str, dict] = {}

    def put(name: str, color: dict, source: str) -> None:
        roles[name] = {**color, "source": source}

    body_bg = parse_color(((m.get("keyElements") or {}).get("body") or {}).get("backgroundColor"))
    # The page's own background wins over a card color that only holds slightly more text.
    page = next((t for t in text_bgs if body_bg and body_bg["alpha"] >= 0.99 and t[0]["hex"] == body_bg["hex"]), None)
    if page and text_bgs and page[1] * 2 >= text_bgs[0][1]:
        c, n, r = page
        put("bg", c, f"nền của <body>, textBackgrounds #{r} (nền sau {n} đoạn chữ)")
    elif text_bgs:
        c, n, r = text_bgs[0]
        put("bg", c, f"textBackgrounds #{r} (nền sau {n} đoạn chữ)")
    elif bgs:
        c, n, r = bgs[0]
        put("bg", c, f"backgrounds #{r} ({n}/{sampled} mẫu)")
    accent = parse_color(btn.get("accentColor")) or parse_color(btn.get("backgroundColor"))
    if accent and accent["alpha"] >= 0.99 and accent["hex"] != roles.get("bg", {}).get("hex"):
        put("accent", accent, f"nền của primaryButton \"{btn.get('text', '')[:30]}\"")
        on_accent = parse_color(btn.get("onAccentColor")) or parse_color(btn.get("color"))
        if on_accent:
            put("on-accent", on_accent, "màu chữ/icon hiển thị trên primaryButton")
    used = {v["hex"] for v in roles.values()}
    for c, n, r in text_bgs:  # most common background behind text other than bg = cards/panels
        if c["hex"] not in used:
            put("surface", c, f"textBackgrounds #{r} (nền sau {n} đoạn chữ)")
            break
    else:
        for c, n, r in bgs:
            if c["hex"] not in used:
                put("surface", c, f"backgrounds #{r} ({n}/{sampled} mẫu)")
                break
    if texts:
        c, n, r = texts[0]
        put("text", c, f"textColors #{r} ({n}/{sampled} mẫu)")
        if "bg" in roles:
            base = contrast(c["hex"], roles["bg"]["hex"])
            for c2, n2, r2 in texts[1:]:
                # Clearly lighter than text (<= 75% of its contrast) yet still readable (>= 2:1).
                if c2["hex"] != c["hex"] and is_neutral(c2["hex"]) and 2 <= contrast(c2["hex"], roles["bg"]["hex"]) <= base * 0.75:
                    put("muted", c2, f"textColors #{r2} ({n2}/{sampled} mẫu), màu xám nhạt hơn text")
                    break
    for c, n, r in borders:  # a border the same color as the page is invisible
        if c["hex"] != roles.get("bg", {}).get("hex"):
            put("border", c, f"borderColors #{r} ({n}/{sampled} mẫu)")
            break

    # Remaining frequent colors, without guessing a role.
    used = {v["hex"] for v in roles.values()}
    pool: Counter = Counter()
    first: dict[str, dict] = {}
    for c, n, _ in bgs + texts + borders:
        if c["hex"] not in used:
            pool[c["hex"]] += n
            first.setdefault(c["hex"], c)
    for i, (hx, n) in enumerate(pool.most_common(6), start=1):
        put(f"extra-{i}", first[hx], f"xuất hiện {n} lần trong mẫu, chưa rõ vai trò")
    return roles


def apply_overrides(roles: dict[str, dict], overrides: list[str]) -> None:
    for item in overrides or []:
        name, _, value = item.partition("=")
        name, value = name.strip(), value.strip()
        if not name:
            continue
        if value.lower() == "none":
            roles.pop(name, None)
            continue
        c = parse_color(value) or (
            {"hex": value.upper(), "alpha": 1.0, "authored": None} if re.fullmatch(r"#[0-9A-Fa-f]{6}", value) else None
        )
        if not c:
            raise SystemExit(f"--role {item}: giá trị phải là #RRGGBB hoặc none")
        roles[name] = {**c, "source": "chỉnh tay (--role)"}


# ---------- token groups ----------

def typography(m: dict, mobile: dict | None) -> dict[str, Any]:
    typo = m.get("typography", {})
    families = typo.get("fontFamilies") or []
    family = families[0]["value"] if families else "sans-serif"

    sizes: Counter = Counter()
    line_heights: dict[int, Counter] = {}
    weights: Counter = Counter()
    for e in typo.get("scaleSamples") or []:
        parts = [p.strip() for p in str(e.get("value", "")).split("/")]
        if len(parts) != 3:
            continue
        size = PX_RE.findall(parts[0])
        if not size:
            continue
        s = round(float(size[0]))
        sizes[s] += e.get("count", 1)
        line_heights.setdefault(s, Counter())[parts[1]] += e.get("count", 1)
        weights[parts[2].lstrip("w")] += e.get("count", 1)
    headings: dict[str, int] = {}
    for h in typo.get("headings") or []:
        v = PX_RE.findall(str(h.get("fontSize", "")))
        if v and h.get("tag") not in headings:
            headings[h["tag"]] = round(float(v[0]))
            sizes[round(float(v[0]))] += 0  # make sure heading sizes are in the scale
    body = sizes.most_common(1)[0][0] if sizes else 16

    body_mobile = None
    if mobile:
        mt = typography(mobile, None)
        if mt["body"] != body:
            body_mobile = mt["body"]
    return {
        "family": family,
        "body": body,
        "bodyLineHeight": line_heights.get(body, Counter()).most_common(1)[0][0] if body in line_heights else None,
        "bodyMobile": body_mobile,
        "headings": headings,
        "scale": sorted(sizes),
        "weights": sorted(weights, key=lambda w: int(w) if w.isdigit() else 0),
    }


def spacing(m: dict) -> tuple[list[int], str]:
    sl = m.get("spacingAndLayout", {})
    counts = px_values(sl.get("paddings")) + px_values(sl.get("gaps"))
    keep = sorted(v for v, n in counts.items() if n >= 2) or sorted(v for v, _ in counts.most_common(10))
    weighted = [v for v, n in counts.items() for _ in range(n)]
    med = statistics.median(weighted) if weighted else 0
    density = "Dense" if med < 8 else ("Standard" if med <= 16 else "Spacious")
    return keep[:16], f"{density} (trung vị padding/gap = {num(med)}px)"


def radii(m: dict) -> dict[str, str]:
    out: dict[str, str] = {}
    for e in (m.get("shapeAndElevation") or {}).get("borderRadii") or []:
        v = str(e.get("value", "")).strip()
        parts = v.split()
        if len(set(parts)) != 1:
            continue  # per-corner radii are component-specific, not scale tokens
        p = parts[0]
        if p.endswith("%"):
            if p == "50%":
                out.setdefault("circle", "50%")
            continue
        px = PX_RE.findall(p)
        if not px:
            continue
        n = float(px[0])
        if n >= 999:
            out.setdefault("pill", "9999px")
        else:
            out.setdefault(num(round(n, 1)), f"{num(round(n, 1))}px")
    return dict(sorted(out.items(), key=lambda kv: (kv[0].isalpha(), float(kv[0]) if not kv[0].isalpha() else 0)))


def split_top_level(value: str) -> list[str]:
    parts, depth, cur = [], 0, ""
    for ch in value:
        depth += ch == "("
        depth -= ch == ")"
        if ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def visible_shadow_layer(layer: str) -> bool:
    """Drop layers that draw nothing: fully transparent color, or zero offset/blur/spread."""
    if re.search(r"rgba\([^)]*,\s*0\)|/\s*0\)|transparent", layer):
        return False
    lengths = [float(v) for v in PX_RE.findall(layer)]
    return any(v != 0 for v in lengths)


def shadows(m: dict) -> list[str]:
    out: list[str] = []
    for e in (m.get("shapeAndElevation") or {}).get("boxShadows") or []:
        layers = [ly for ly in split_top_level(str(e.get("value", ""))) if visible_shadow_layer(ly)]
        cleaned = ", ".join(layers)
        if cleaned and cleaned not in out:
            out.append(cleaned)
        if len(out) == 3:
            break
    return out


def motion(m: dict) -> tuple[list[float], list[str]]:
    durs: Counter = Counter()
    eases: Counter = Counter()
    for e in (m.get("motionAndTransitions") or {}).get("transitions") or []:
        value = str(e.get("value", ""))
        _, _, rest = value.partition(":")
        for tok in re.findall(r"[\d.]+m?s", rest):
            d = duration_ms(tok)
            if d:
                durs[d] += e.get("count", 1)
        for ez in EASING_RE.findall(rest):
            eases[ez] += e.get("count", 1)
    return [d for d, _ in durs.most_common(4)], [ez for ez, _ in eases.most_common(3)]


def cubic(ez: str) -> list[float] | None:
    if ez in EASING_KEYWORDS:
        return EASING_KEYWORDS[ez]
    m = re.match(r"cubic-bezier\(([^)]*)\)", ez)
    return [float(x) for x in m.group(1).split(",")] if m else None


# ---------- output ----------

def build(args: argparse.Namespace) -> None:
    study = Path(args.study_dir).expanduser().resolve()
    study.mkdir(parents=True, exist_ok=True)
    measured = json.loads(Path(args.measured).read_text(encoding="utf-8"))
    mobile = json.loads(Path(args.measured_mobile).read_text(encoding="utf-8")) if args.measured_mobile else None
    sampled = (measured.get("meta") or {}).get("sampledElements", "?")
    visual: list[dict] = []
    if args.visual_results:
        vr = json.loads(Path(args.visual_results).read_text(encoding="utf-8"))
        run_id = (measured.get("meta") or {}).get("capturedAt")
        if isinstance(vr, dict) and vr.get("runId") == run_id:
            visual = vr.get("results", [])
        else:
            print(f"CẢNH BÁO: {args.visual_results} không thuộc lần đo {run_id} của --measured — bỏ qua. "
                  "Chạy lại Bước 3b trên cùng tab ngay sau extract-tokens.js.")

    roles = pick_roles(measured, sampled)
    apply_overrides(roles, args.role)
    typo = typography(measured, mobile)
    space, density = spacing(measured)
    radius = radii(measured)
    shadow = shadows(measured)
    durations, easings = motion(measured)

    dtcg: dict[str, Any] = {"color": {}, "font": {"family": {}, "size": {}, "weight": {}}, "spacing": {}, "radius": {}, "shadow": {}, "duration": {}, "easing": {}}
    css: list[str] = []
    ordered = [r for r in ROLE_ORDER if r in roles] + sorted(r for r in roles if r not in ROLE_ORDER)
    for name in ordered:
        c = roles[name]
        tok = {"$type": "color", "$value": c["hex"] if c["alpha"] >= 1 else css_color({**c, "authored": None}), "$description": c["source"]}
        if c.get("authored"):
            tok["$extensions"] = {"css": c["authored"]}
        dtcg["color"][name] = tok
        css.append(f"  --color-{name}: {css_color(c)};")

    css.append("")
    dtcg["font"]["family"]["base"] = {"$type": "fontFamily", "$value": split_font_family(typo["family"])}
    css.append(f"  --font-family-base: {typo['family']};")
    dtcg["font"]["size"]["body"] = {"$type": "dimension", "$value": f"{typo['body']}px", "$description": "cỡ chữ phổ biến nhất"}
    css.append(f"  --font-size-body: {typo['body']}px;")
    if typo["bodyLineHeight"]:
        css.append(f"  --line-height-body: {typo['bodyLineHeight']};")
    if typo["bodyMobile"]:
        dtcg["font"]["size"]["body-mobile"] = {"$type": "dimension", "$value": f"{typo['bodyMobile']}px", "$description": "đo ở 375px"}
        css.append(f"  --font-size-body-mobile: {typo['bodyMobile']}px;")
    for tag, size in sorted(typo["headings"].items()):
        dtcg["font"]["size"][tag] = {"$type": "dimension", "$value": f"{size}px", "$description": f"<{tag}> đầu tiên"}
        css.append(f"  --font-size-{tag}: {size}px;")
    for s in typo["scale"]:
        dtcg["font"]["size"][str(s)] = {"$type": "dimension", "$value": f"{s}px"}
        css.append(f"  --font-size-{s}: {s}px;")
    for w in typo["weights"]:
        dtcg["font"]["weight"][w] = {"$type": "fontWeight", "$value": int(w) if w.isdigit() else w}
        css.append(f"  --font-weight-{w}: {w};")

    css.append("")
    for v in space:
        dtcg["spacing"][str(v)] = {"$type": "dimension", "$value": f"{v}px"}
        css.append(f"  --space-{v}: {v}px;")
    for name, v in radius.items():
        dtcg["radius"][name] = {"$type": "dimension", "$value": v}
        css.append(f"  --radius-{name}: {v};")
    for i, v in enumerate(shadow, start=1):
        dtcg["shadow"][str(i)] = {"$value": v, "$description": "CSS box-shadow đo được (chưa tách thành object DTCG)"}
        css.append(f"  --shadow-{i}: {v};")
    for d in durations:
        dtcg["duration"][num(d)] = {"$type": "duration", "$value": f"{num(d)}ms"}
        css.append(f"  --duration-{num(d)}: {num(d)}ms;")
    for i, ez in enumerate(easings, start=1):
        name = ez if ez in EASING_KEYWORDS else f"custom-{i}"
        cb = cubic(ez)
        dtcg["easing"][name] = {"$type": "cubicBezier", "$value": cb} if cb else {"$value": ez}
        css.append(f"  --ease-{name}: {ez};")
    dtcg = {k: v for k, v in dtcg.items() if v and (not isinstance(v, dict) or any(v.values()))}

    audit = (measured.get("palette") or {})
    pairs = audit.get("contrastAudit") or []
    total = sum(e.get("count", 1) for e in pairs)
    passed = sum(e.get("count", 1) for e in pairs if "PASS" in e.get("value", ""))
    visual_needed = len(audit.get("contrastNeedsVisualCheck") or [])
    visual_fail = sum(1 for r in visual if r.get("verdict", "").startswith("FAIL"))
    summary = f"{passed}/{total} cặp màu mẫu đạt AA"
    if visual_needed:
        summary += f" · chữ trên ảnh: {len(visual)}/{visual_needed} đã đo, {visual_fail} không đạt"
        if visual and len(visual) < visual_needed:
            summary += f" ({visual_needed - len(visual)} không đo được: ngoài màn hình/bị che)"

    tokens = {
        "generatedBy": "scripts/build_tokens.py — không sửa tay giá trị; đổi vai trò bằng --role rồi chạy lại",
        "measured": {"desktop": measured, **({"mobile": mobile} if mobile else {})},
        **({"visualContrast": visual} if visual else {}),
        "analysis": {"densityHint": density, "contrastSummary": summary},
        "dtcg": dtcg,
    }
    (study / "tokens.json").write_text(json.dumps(tokens, ensure_ascii=False, indent=2), encoding="utf-8")
    header = "/* Sinh tự động bởi build_tokens.py từ số đo thật. Đổi vai trò màu bằng --role rồi chạy lại. */"
    (study / "tokens.css").write_text(f"{header}\n:root {{\n" + "\n".join(css) + "\n}\n", encoding="utf-8")

    meta_path = study / "meta.json"
    meta = json.loads(meta_path.read_text(encoding="utf-8")) if meta_path.exists() else {}
    meta.setdefault("slug", study.name)
    palette = [roles[r]["hex"] for r in ordered if r in roles]
    meta["palette"] = list(dict.fromkeys(palette))[:10]
    biggest = max(typo["headings"].values()) if typo["headings"] else None
    meta["typography"] = {
        "fontFamily": typo["family"],
        "baseSize": f"{typo['body']}px",
        **({"headingSize": f"{typo['headings'].get('h1', biggest)}px"} if biggest else {}),
    }
    meta["contrastSummary"] = summary
    meta_path.write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"Đã ghi {study / 'tokens.json'}, {study / 'tokens.css'} và cập nhật palette/typography trong {meta_path}")
    print("Vai trò màu (đối chiếu với ảnh chụp; sai thì chạy lại với --role TÊN=#HEX hoặc TÊN=none):")
    for name in ordered:
        c = roles[name]
        print(f"  {name:<10} {css_color(c):<28} ← {c['source']}")
    print(f"Font: {typo['family']} · body {typo['body']}px · headings {typo['headings'] or '—'}")
    print(f"Mật độ gợi ý: {density}")
    print(f"Tương phản: {summary}")


def main() -> None:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles/pipes default to a legacy code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--study-dir", required=True, help="Thư mục studies/<slug>/ của website")
    ap.add_argument("--measured", required=True, help="JSON của extract-tokens.js (Desktop)")
    ap.add_argument("--measured-mobile", help="JSON của extract-tokens.js ở 375px (tùy chọn)")
    ap.add_argument("--visual-results", help="Kết quả contrast_on_image.py --out (tùy chọn)")
    ap.add_argument("--role", action="append", default=[], help="Ghi đè vai trò màu: NAME=#RRGGBB hoặc NAME=none (lặp lại được)")
    build(ap.parse_args())


if __name__ == "__main__":
    main()
