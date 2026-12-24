#!/usr/bin/env python3
"""Regression tests for the ui-ux-library skill. Standard library only (Python 3.9+).

Run from anywhere:  python3 tests/test_skill.py      (Windows: py -3 tests\\test_skill.py)

Fixtures in tests/fixtures/ were measured with the real references/extract-tokens.js and
visual-check.js on tests/fixtures/site.html (desktop 1440px and mobile 375px). The write-guard test
needs Node.js and is skipped without it.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
import zlib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SCRIPTS = ROOT / "scripts"
FIX = ROOT / "tests" / "fixtures"


def run(script: str, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    """Run a skill script the way the agent does (isolated mode, UTF-8 output decoded here)."""
    return subprocess.run(
        [sys.executable, "-I", str(SCRIPTS / script), *map(str, args)],
        capture_output=True, text=True, encoding="utf-8", errors="replace",
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", **(env or {})},
    )


def make_study(tmp: Path, *, with_meta: bool = True, with_visual: bool = True) -> Path:
    study = tmp / "studies" / "fixture-shop"
    study.mkdir(parents=True)
    args = ["--study-dir", study, "--measured", FIX / "measured-desktop.json",
            "--measured-mobile", FIX / "measured-mobile.json"]
    if with_visual:
        args += ["--visual-results", FIX / "visual-results.json"]
    r = run("build_tokens.py", *args)
    assert r.returncode == 0, r.stderr
    if with_meta:
        meta = json.loads((study / "meta.json").read_text(encoding="utf-8"))
        meta.update(json.loads((FIX / "meta-extra.json").read_text(encoding="utf-8")))
        (study / "meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return study


class TempDirTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="uikakashi-test-"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)


class BuildTokensTest(TempDirTest):
    def test_roles_from_real_measurement(self):
        study = make_study(self.tmp, with_meta=False)
        tokens = json.loads((study / "tokens.json").read_text(encoding="utf-8"))
        css = (study / "tokens.css").read_text(encoding="utf-8")
        expected = {"accent": "#2563EB", "on-accent": "#FFFFFF", "text": "#1F2937", "muted": "#6B7280",
                    "bg": "#FFFFFF", "surface": "#F9FAFB", "border": "#E5E7EB"}
        for role, hx in expected.items():
            self.assertIn(f"--color-{role}: {hx};", css, role)
        self.assertIn("measured", tokens)
        self.assertIn("desktop", tokens["measured"])
        self.assertIn("mobile", tokens["measured"])
        meta = json.loads((study / "meta.json").read_text(encoding="utf-8"))
        self.assertEqual(meta["slug"], "fixture-shop")
        self.assertEqual(meta["palette"][0], "#2563EB")
        self.assertIn("chữ trên ảnh: 2/2 đã đo", meta["contrastSummary"])

    def test_role_override(self):
        study = make_study(self.tmp, with_meta=False)
        r = run("build_tokens.py", "--study-dir", study, "--measured", FIX / "measured-desktop.json",
                "--role", "accent=#FF0000", "--role", "surface=none")
        self.assertEqual(r.returncode, 0, r.stderr)
        css = (study / "tokens.css").read_text(encoding="utf-8")
        self.assertIn("--color-accent: #FF0000;", css)
        self.assertNotIn("--color-surface:", css)

    def test_stale_visual_results_ignored(self):
        stale = self.tmp / "stale.json"
        data = json.loads((FIX / "visual-results.json").read_text(encoding="utf-8"))
        data["runId"] = "another-run"
        stale.write_text(json.dumps(data), encoding="utf-8")
        study = self.tmp / "studies" / "s"
        study.mkdir(parents=True)
        r = run("build_tokens.py", "--study-dir", study, "--measured", FIX / "measured-desktop.json",
                "--visual-results", stale)
        self.assertEqual(r.returncode, 0, r.stderr)
        meta = json.loads((study / "meta.json").read_text(encoding="utf-8"))
        self.assertNotIn("2/2 đã đo", meta["contrastSummary"])

    def test_windows_legacy_console(self):
        # Windows consoles default to a legacy code page; Vietnamese output must not crash the script.
        study = self.tmp / "studies" / "s"
        study.mkdir(parents=True)
        r = run("build_tokens.py", "--study-dir", study, "--measured", FIX / "measured-desktop.json",
                env={"PYTHONIOENCODING": "cp1252"})
        self.assertEqual(r.returncode, 0, r.stderr)


def front_matter(md: str) -> str:
    m = re.match(r"---\n(.*?)\n---\n", md, re.S)
    assert m, "DESIGN.md has no YAML front matter"
    return m.group(1)


def yaml_paths(fm: str) -> set[str]:
    """Dotted key paths of the (indentation-based, hand-written) front matter."""
    paths, stack = set(), []
    for line in fm.splitlines():
        m = re.match(r"^( *)(\"[^\"]+\"|[A-Za-z0-9_-]+):", line)
        if not m:
            continue
        depth = len(m.group(1)) // 2
        stack = stack[:depth] + [m.group(2).strip('"')]
        paths.add(".".join(stack))
    return paths


class BuildDesignMdTest(TempDirTest):
    def build(self) -> str:
        study = make_study(self.tmp)
        r = run("build_design_md.py", "--study-dir", study)
        self.assertEqual(r.returncode, 0, r.stderr)
        return (study / "DESIGN.md").read_text(encoding="utf-8")

    def test_tokens_and_references(self):
        md = self.build()
        fm = front_matter(md)
        self.assertRegex(fm, r'primary: "#2563EB"')
        self.assertRegex(fm, r'background: "#FFFFFF"')
        self.assertRegex(fm, r'on-surface: "#1F2937"')
        paths = yaml_paths(fm)
        refs = set(re.findall(r"\{([a-z0-9_.-]+)\}", fm))
        self.assertTrue(refs, "components should reference tokens")
        for ref in refs:
            self.assertIn(ref, paths, f"broken reference {{{ref}}}")

    def test_sections_in_spec_order(self):
        md = self.build()
        order = ["Overview", "Colors", "Typography", "Layout", "Elevation & Depth", "Shapes",
                 "Motion", "Components", "Do's and Don'ts"]
        headings = re.findall(r"^## (.+)$", md, re.M)
        positions = [next(i for i, h in enumerate(headings) if h.startswith(name)) for name in order]
        self.assertEqual(positions, sorted(positions), headings)
        self.assertFalse(any(h.startswith("Voice") for h in headings), "Voice must be omitted without notes")
        self.assertIn("Cửa hàng mẫu, sáng và thoáng", md)  # designNotes.overview
        self.assertIn("#B0B0B0", md)  # weakness from evaluation becomes a Don't

    def test_heading_levels_use_real_titles(self):
        # A small h2 used as a label must not become headline-lg; headings no larger than body text are dropped.
        import importlib.util
        spec = importlib.util.spec_from_file_location("bdm", SCRIPTS / "build_design_md.py")
        bdm = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(bdm)
        m = {"typography": {"fontFamilies": [{"value": "Inter, sans-serif", "count": 9}],
                            "scaleSamples": [{"value": "14px / 20px / w400", "count": 50}],
                            "headings": [{"tag": "h1", "fontSize": "28px", "fontWeight": "700", "lineHeight": "40px"},
                                         {"tag": "h2", "fontSize": "14px", "fontWeight": "400", "lineHeight": "20px"},
                                         {"tag": "h2", "fontSize": "22px", "fontWeight": "500", "lineHeight": "26px"},
                                         {"tag": "h3", "fontSize": "14px", "fontWeight": "500", "lineHeight": "18px"}]}}
        t = bdm.typography(m, None)
        self.assertEqual(t["headline-display"]["fontSize"], "28px")
        self.assertEqual(t["headline-lg"]["fontSize"], "22px")
        self.assertNotIn("headline-md", t)

    def test_old_format_rejected(self):
        study = self.tmp / "studies" / "old"
        study.mkdir(parents=True)
        (study / "tokens.json").write_text('{"color": {}}', encoding="utf-8")
        (study / "meta.json").write_text('{"slug": "old"}', encoding="utf-8")
        r = run("build_design_md.py", "--study-dir", study)
        self.assertNotEqual(r.returncode, 0)
        self.assertFalse((study / "DESIGN.md").exists())


class CheckSensitiveTest(TempDirTest):
    def test_clean_then_leak_then_ignore(self):
        study = make_study(self.tmp)
        (study / "study.md").write_text("# Fixture\nGiao diện sạch.\n", encoding="utf-8")
        self.assertEqual(run("check_sensitive.py", study).returncode, 0)
        (study / "study.md").write_text("# Fixture\nLiên hệ nguyenvana@congty.vn, 0912 345 678.\n", encoding="utf-8")
        self.assertEqual(run("check_sensitive.py", study).returncode, 1)
        r = run("check_sensitive.py", study, "--ignore", "nguyenvana@congty.vn", "--ignore", "0912 345 678")
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)

    def test_jwt_in_meta(self):
        study = make_study(self.tmp)
        meta = json.loads((study / "meta.json").read_text(encoding="utf-8"))
        meta["url"] = "https://app.example/?t=eyJhbGciOiJIUzI1NiJ9.eyJzdWIiOiIxMjM0NTY3ODkwIn0.abcdefghijklmnop"
        (study / "meta.json").write_text(json.dumps(meta), encoding="utf-8")
        self.assertEqual(run("check_sensitive.py", study).returncode, 1)


class BuildLibraryTest(TempDirTest):
    EVIL = '</script><script>window.pwned=1</script><img src=x onerror="window.pwned=2">'

    def test_escaping_and_scores(self):
        clean_lib = self.tmp / "clean"
        make_study(clean_lib)
        self.assertEqual(run("build_library.py", "--library", clean_lib).returncode, 0)
        baseline = (clean_lib / "index.html").read_text(encoding="utf-8")

        evil_lib = self.tmp / "evil"
        study = make_study(evil_lib)
        meta = json.loads((study / "meta.json").read_text(encoding="utf-8"))
        meta.update(title=self.EVIL, summary=self.EVIL, tags=[self.EVIL])
        meta["evaluation"]["strengths"].append(self.EVIL)
        (study / "meta.json").write_text(json.dumps(meta, ensure_ascii=False), encoding="utf-8")
        (study / "study.md").write_text(f"# T\n{self.EVIL}\n![x](javascript:alert(1))\n", encoding="utf-8")
        (study / "DESIGN.md").write_text(f"---\nname: x\n---\n{self.EVIL}\n", encoding="utf-8")
        r = run("build_library.py", "--library", evil_lib)
        self.assertEqual(r.returncode, 0, r.stderr)
        page = (evil_lib / "index.html").read_text(encoding="utf-8")
        self.assertEqual(page.lower().count("<script"), baseline.lower().count("<script"))
        self.assertNotIn("window.pwned=1</script>", page)
        data = json.loads(re.search(r'<script type="application/json" id="library-data">(.*?)</script>', page, re.S).group(1))
        self.assertNotIn('src="javascript:', data[0]["studyHtml"])
        self.assertNotIn("<img src=x", data[0]["studyHtml"])
        # Total score is recomputed from the criteria, and meta.score that disagrees is reported.
        self.assertEqual(data[0]["score"], "8.5/10")
        self.assertIn("khác tổng điểm tiêu chí", r.stdout)


def write_png(path: Path, width: int, height: int, pixel) -> None:
    raw = bytearray()
    for y in range(height):
        raw.append(0)
        for x in range(width):
            raw.extend(pixel(x, y))
    chunk = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d) & 0xFFFFFFFF)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0))
                     + chunk(b"IDAT", zlib.compress(bytes(raw))) + chunk(b"IEND", b""))


class ContrastOnImageTest(TempDirTest):
    def test_known_backgrounds(self):
        png = self.tmp / "shot.png"
        write_png(png, 200, 60, lambda x, y: (0, 0, 0) if x < 100 else (255, 255, 255))
        checks = {"runId": "r1", "viewport": [200, 60], "innerSize": [200, 60], "dpr": 1, "remaining": 0,
                  "skipped": [], "items": [
                      {"index": 0, "fg": [255, 255, 255, 1], "large": False, "box": [10, 10, 80, 40]},
                      {"index": 1, "fg": [119, 119, 119, 1], "large": False, "box": [110, 10, 80, 40]}]}
        cj = self.tmp / "checks.json"
        cj.write_text(json.dumps(checks), encoding="utf-8")
        out = self.tmp / "out.json"
        r = run("contrast_on_image.py", "--checks", cj, "--screenshot", png, "--out", out)
        self.assertEqual(r.returncode, 0, r.stderr)
        res = {x["index"]: x for x in json.loads(out.read_text(encoding="utf-8"))["results"]}
        self.assertEqual(res[0]["p10"], 21.0)
        self.assertEqual(res[0]["verdict"], "PASS AA")
        self.assertAlmostEqual(res[1]["p10"], 4.48, places=2)
        self.assertTrue(res[1]["verdict"].startswith("FAIL"))


@unittest.skipUnless(shutil.which("node"), "Node.js not installed")
class WriteGuardTest(unittest.TestCase):
    def test_blocks_writes_keeps_reads(self):
        r = subprocess.run(["node", str(ROOT / "tests" / "write_guard_harness.js")],
                           capture_output=True, text=True, encoding="utf-8")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertEqual(out["first"]["mode"], "before-page-scripts")
        self.assertEqual(out["sent"], ["fetch GET /api/list?page=2", "xhr GET /api/x", "form get /search"])
        self.assertTrue(out["fetchPost"].startswith("err:Blocked"))
        self.assertTrue(out["fetchRequestDelete"].startswith("err:Blocked"))
        self.assertEqual(out["xhrPutEvents"], ["error", "loadend"])
        self.assertIs(out["beacon"], False)
        self.assertIs(out["confirm"], False)
        self.assertIsNone(out["prompt"])
        self.assertFalse(out["getFormPrevented"])
        self.assertTrue(out["postFormPrevented"])
        self.assertEqual(out["second"]["blockedCount"], 9)
        self.assertEqual(out["second"]["installedAt"], out["first"]["installedAt"])  # not reinstalled
        targets = [b["target"] for b in out["second"]["blocked"]]
        self.assertNotIn("SECRET", " ".join(targets))  # query strings are not logged


class DocsTest(unittest.TestCase):
    def test_every_referenced_file_exists(self):
        text = "".join(p.read_text(encoding="utf-8") for p in [ROOT / "SKILL.md", *(ROOT / "references").glob("*.md")])
        refs = set(re.findall(r"(?:references|scripts)/[A-Za-z0-9_.-]+\.(?:js|py|md)", text))
        self.assertTrue(refs)
        for ref in refs:
            self.assertTrue((ROOT / ref).exists(), ref)

    def test_skill_md_stays_lean(self):
        self.assertLess((ROOT / "SKILL.md").stat().st_size, 20000, "move details to references/")


if __name__ == "__main__":
    unittest.main(verbosity=2)
