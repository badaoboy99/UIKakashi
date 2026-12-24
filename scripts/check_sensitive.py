#!/usr/bin/env python3
"""Scan a study folder for personal data and secrets before it is saved to the library (SKILL.md, Bước 4b).

    python3 check_sensitive.py ~/Documents/UI-UX-Library/studies/<slug> [--ignore "1900 1234"]

Checks study.md, pages/*.md, meta.json, tokens.json, tokens.css, DESIGN.md for: emails, VN phone numbers,
CMND/CCCD numbers, card numbers (Luhn-checked), JWTs, and URLs carrying session/token parameters.
Exit code 1 when something is found. Screenshots cannot be scanned (no OCR): check them by eye.
Use --ignore for values that are genuinely public (a company hotline shown on a public site).
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

PATTERNS = [
    ("email", re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}")),
    ("card", re.compile(r"(?<![\d#])(?:\d[ -]?){12,18}\d(?!\d)")),
    # The digit right after 0/84 must follow directly, so decimals such as 0.00404751 do not match.
    ("phone", re.compile(r"(?<![\d#.-])(?:\+?84[ .-]?|0)\d(?:[ .-]?\d){8,9}(?!\d)")),
    ("id", re.compile(r"(?<![\d#.])(?:\d{12}|\d{9})(?![\d.])")),
    ("jwt", re.compile(r"eyJ[\w-]{10,}\.[\w-]{10,}\.[\w-]{5,}")),
    ("url-secret", re.compile(
        r"[?&](?:access_token|token|session|sessionid|sid|auth|key|apikey|api_key|code|password|pwd|signature|sig)=[^&\s\"')]+",
        re.IGNORECASE,
    )),
]
SAFE_EMAIL_DOMAINS = ("example.com", "example.org", "example.net")
FILES = ["study.md", "meta.json", "tokens.json", "tokens.css", "DESIGN.md"]


def luhn(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def redact(s: str) -> str:
    return s[:3] + "…" + s[-2:] if len(s) > 6 else "…"


def scan(study: Path, ignore: list[str]) -> list[str]:
    files = [study / f for f in FILES if (study / f).exists()]
    if (study / "pages").is_dir():
        files += sorted((study / "pages").glob("*.md"))
    findings = []
    for path in files:
        for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="replace").splitlines(), start=1):
            if any(ig in line for ig in ignore):
                continue
            taken: list[tuple[int, int]] = []
            for kind, rx in PATTERNS:
                for m in rx.finditer(line):
                    if any(a < m.end() and m.start() < b for a, b in taken):
                        continue  # already reported as a more specific kind
                    value = m.group(0)
                    if kind == "email" and value.lower().endswith(SAFE_EMAIL_DOMAINS):
                        continue
                    if kind == "card" and not luhn(re.sub(r"\D", "", value)):
                        continue
                    taken.append((m.start(), m.end()))
                    findings.append(f"{path.relative_to(study)}:{lineno}: {kind}: {redact(value)}")
    return findings


def main() -> None:
    for stream in (sys.stdout, sys.stderr):  # Windows consoles/pipes default to a legacy code page
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("study_dir", help="Thư mục studies/<slug>/")
    ap.add_argument("--ignore", action="append", default=[], help="Chuỗi công khai được phép (lặp lại được)")
    args = ap.parse_args()
    study = Path(args.study_dir).expanduser().resolve()
    if not study.is_dir():
        sys.exit(f"Không tìm thấy thư mục {study}")
    findings = scan(study, args.ignore)
    if findings:
        print("Phát hiện dữ liệu có thể nhạy cảm — che/xóa rồi chạy lại (hoặc --ignore nếu là thông tin công khai):")
        print("\n".join(f"  {f}" for f in findings))
        print("Lưu ý: ảnh trong screenshots/ không quét được, hãy tự kiểm tra bằng mắt.")
        sys.exit(1)
    print(f"OK: không thấy dữ liệu nhạy cảm trong {study} (ảnh chụp vẫn cần tự kiểm tra bằng mắt).")


if __name__ == "__main__":
    main()
