#!/usr/bin/env python3
"""Measure WCAG contrast of text drawn over images/gradients, from a real screenshot.

Flow (SKILL.md, Bước 3b): extract-tokens.js tags the text -> visual-check.js hides that text and returns
its boxes -> take a viewport PNG screenshot -> run this script:

    python3 contrast_on_image.py --checks visual.json --screenshot shot.png [--out result.json]

For every box it reads the background pixels behind the (hidden) text and reports the contrast at the
10th percentile (the darkest/lightest 10% of the background decides) plus the minimum.
Pure standard library: decodes 8-bit RGB/RGBA non-interlaced PNG (what Chrome screenshots produce).
"""

from __future__ import annotations

import argparse
import json
import struct
import sys
import zlib
from pathlib import Path

PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
MAX_PIXELS_PER_BOX = 40000


def read_png(path: Path, max_rows: int | None = None) -> tuple[int, int, int, list[bytearray]]:
    data = path.read_bytes()
    if data[:8] != PNG_SIGNATURE:
        sys.exit(f"{path}: không phải file PNG (hãy chụp với format png).")
    pos = 8
    width = height = bit_depth = color_type = interlace = None
    idat: list[bytes] = []
    while pos < len(data):
        (length,) = struct.unpack(">I", data[pos:pos + 4])
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _, _, interlace = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"IDAT":
            idat.append(chunk)
        elif ctype == b"IEND":
            break
    if bit_depth != 8 or color_type not in (2, 6) or interlace != 0:
        sys.exit(f"{path}: chỉ hỗ trợ PNG 8-bit RGB/RGBA không interlace (bit_depth={bit_depth}, color_type={color_type}).")

    bpp = 3 if color_type == 2 else 4
    stride = width * bpp
    raw = zlib.decompress(b"".join(idat))
    rows: list[bytearray] = []
    prev = bytearray(stride)
    i = 0
    last_row = height if max_rows is None else min(height, max_rows)
    for _ in range(last_row):
        filt = raw[i]
        line = bytearray(raw[i + 1:i + 1 + stride])
        i += 1 + stride
        if filt == 1:
            for x in range(bpp, stride):
                line[x] = (line[x] + line[x - bpp]) & 0xFF
        elif filt == 2:
            for x in range(stride):
                line[x] = (line[x] + prev[x]) & 0xFF
        elif filt == 3:
            for x in range(stride):
                left = line[x - bpp] if x >= bpp else 0
                line[x] = (line[x] + ((left + prev[x]) >> 1)) & 0xFF
        elif filt == 4:
            for x in range(stride):
                a = line[x - bpp] if x >= bpp else 0
                b = prev[x]
                c = prev[x - bpp] if x >= bpp else 0
                p = a + b - c
                pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
                pred = a if pa <= pb and pa <= pc else (b if pb <= pc else c)
                line[x] = (line[x] + pred) & 0xFF
        rows.append(line)
        prev = line
    return width, height, bpp, rows


def channel(v: float) -> float:
    s = v / 255
    return s / 12.92 if s <= 0.04045 else ((s + 0.055) / 1.055) ** 2.4


def luminance(r: float, g: float, b: float) -> float:
    return 0.2126 * channel(r) + 0.7152 * channel(g) + 0.0722 * channel(b)


def ratio(l1: float, l2: float) -> float:
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def measure_box(rows, bpp, box_px, fg) -> dict:
    x0, y0, x1, y1 = box_px
    area = max(1, (x1 - x0) * (y1 - y0))
    step = max(1, int((area / MAX_PIXELS_PER_BOX) ** 0.5))
    fr, fgc, fb, fa = fg
    ratios: list[float] = []
    for y in range(y0, y1, step):
        row = rows[y]
        for x in range(x0, x1, step):
            o = x * bpp
            br, bg, bb = row[o], row[o + 1], row[o + 2]
            # Semi-transparent text is seen blended over each background pixel.
            tr = fr * fa + br * (1 - fa)
            tg = fgc * fa + bg * (1 - fa)
            tb = fb * fa + bb * (1 - fa)
            ratios.append(ratio(luminance(tr, tg, tb), luminance(br, bg, bb)))
    ratios.sort()
    return {
        "p10": round(ratios[int(len(ratios) * 0.10)], 2),
        "median": round(ratios[len(ratios) // 2], 2),
        "min": round(ratios[0], 2),
        "pixels": len(ratios),
    }


def main() -> None:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles/pipes default to a legacy code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--checks", required=True, help="JSON trả về từ visual-check.js")
    ap.add_argument("--screenshot", required=True, help="Ảnh chụp viewport (PNG) ngay sau khi chạy visual-check.js")
    ap.add_argument("--out", help="Ghi kết quả JSON vào file này (nối thêm nếu file đã có)")
    args = ap.parse_args()

    checks = json.loads(Path(args.checks).read_text(encoding="utf-8"))
    items = checks.get("items") or []
    if not items:
        print("Không có mục nào trong viewport để đo.")
        return

    inner_w = (checks.get("innerSize") or checks.get("viewport") or [0])[0]
    max_bottom_css = max(it["box"][1] + it["box"][3] for it in items)
    dpr = float(checks.get("dpr") or 1)
    width, height, bpp, rows = read_png(Path(args.screenshot), max_rows=int((max_bottom_css + 2) * dpr * 2))
    scale = width / inner_w if inner_w else dpr

    results = []
    for it in items:
        x, y, w, h = it["box"]
        box_px = (
            max(0, int(x * scale)),
            max(0, int(y * scale)),
            min(width, int((x + w) * scale)),
            min(len(rows), int((y + h) * scale)),
        )
        if box_px[2] <= box_px[0] or box_px[3] <= box_px[1]:
            continue
        stats = measure_box(rows, bpp, box_px, it["fg"])
        required = 3.0 if it.get("large") else 4.5
        stats.update({
            "index": it["index"],
            "large": bool(it.get("large")),
            "required": required,
            "verdict": "PASS AA" if stats["p10"] >= required else "FAIL AA",
        })
        results.append(stats)
        print(
            f"#{it['index']}: p10 {stats['p10']}:1 · median {stats['median']}:1 · min {stats['min']}:1 "
            f"· {'large' if stats['large'] else 'normal'} text · {stats['verdict']} (cần {required}:1)"
        )

    if args.out:
        out = Path(args.out)
        run_id = checks.get("runId")
        existing = json.loads(out.read_text(encoding="utf-8")) if out.exists() else {}
        if not isinstance(existing, dict) or existing.get("runId") != run_id:
            if existing:
                print(f"{out} thuộc lần đo khác — bắt đầu file mới cho lần đo {run_id}")
            existing = {"runId": run_id, "results": []}
        by_index = {r["index"]: r for r in existing["results"]}
        by_index.update({r["index"]: r for r in results})
        existing["results"] = sorted(by_index.values(), key=lambda r: r["index"])
        out.write_text(json.dumps(existing, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"Đã ghi {out} ({len(existing['results'])} mục)")


if __name__ == "__main__":
    main()
