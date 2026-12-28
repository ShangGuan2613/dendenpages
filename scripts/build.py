#!/usr/bin/env python3
"""
dendenpages maintenance script:
  1. Generate standards-compliant rss.xml from site.json
  2. Scan all HTML/CSS/JS/XSL/XML files and rebuild fonts/Huiwen-ZhengKai-subset.woff2
     (requires fonttools / pyftsubset and a local path to 汇文正楷.ttf)

Usage:
  python3 scripts/build.py
  python3 scripts/build.py --ttf /path/to/汇文正楷.ttf
  python3 scripts/build.py --rss-only
"""

from __future__ import annotations

import argparse
import datetime as dt
import email.utils
import html
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from xml.sax.saxutils import escape

ROOT = Path(__file__).resolve().parent.parent


def to_rfc2822(date_str: str) -> str:
    d = dt.datetime.strptime(date_str, "%Y-%m-%d").replace(
        hour=12, minute=0, second=0, tzinfo=dt.timezone(dt.timedelta(hours=8))
    )
    return email.utils.format_datetime(d)


def build_rss() -> Path:
    cfg = json.loads((ROOT / "site.json").read_text(encoding="utf-8"))
    site_url = cfg["siteUrl"].rstrip("/") + "/"
    feed_url = site_url + "rss.xml"
    entries = sorted(cfg["entries"], key=lambda e: e["pubDate"], reverse=True)
    last_build = to_rfc2822(entries[0]["pubDate"]) if entries else email.utils.format_datetime(
        dt.datetime.now(dt.timezone(dt.timedelta(hours=8)))
    )

    items_xml = []
    for entry in entries:
        link = site_url + entry["path"].lstrip("/")
        pub_date = to_rfc2822(entry["pubDate"])
        desc = entry["summary"]
        if entry.get("kind") == "translation" and entry.get("originalAuthor"):
            desc = (
                f"【译文 · 原作：{entry['originalAuthor']} / {entry.get('originalTitle', '')}】"
                f"{desc} 原文链接：{entry.get('originalUrl', '')}"
            )
        items_xml.append(
            "    <item>\n"
            f"      <title>{escape(entry['title'])}</title>\n"
            f"      <link>{escape(link)}</link>\n"
            f"      <guid isPermaLink=\"true\">{escape(link)}</guid>\n"
            f"      <pubDate>{escape(pub_date)}</pubDate>\n"
            f"      <category>{escape(entry.get('category', '博客'))}</category>\n"
            f"      <description>{escape(desc)}</description>\n"
            "    </item>"
        )

    rss_xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{escape(cfg['title'])}</title>\n"
        f"    <link>{escape(site_url)}</link>\n"
        f"    <description>{escape(cfg['description'])}</description>\n"
        f"    <language>{escape(cfg.get('language', 'zh-CN'))}</language>\n"
        f"    <lastBuildDate>{escape(last_build)}</lastBuildDate>\n"
        f'    <atom:link href="{escape(feed_url)}" rel="self" type="application/rss+xml" />\n'
        + "\n".join(items_xml)
        + "\n  </channel>\n"
        "</rss>\n"
    )

    out = ROOT / "rss.xml"
    out.write_text(rss_xml, encoding="utf-8")
    print(f"[rss] Wrote {out} ({len(entries)} items)")
    return out


def collect_site_chars() -> str:
    buf = []
    exts = {".html", ".css", ".js", ".xsl", ".xml", ".json"}
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in {".git", "vendor", "fonts", "assets", "scripts"} for part in p.parts):
            continue
        if p.suffix.lower() not in exts:
            continue
        raw = p.read_text(encoding="utf-8", errors="ignore")
        if p.suffix.lower() in {".html", ".xsl", ".xml"}:
            cleaned = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
            cleaned = html.unescape(re.sub(r"<[^>]+>", " ", cleaned))
            buf.append(cleaned)
        else:
            buf.append(raw)

    # Always include core ASCII, punctuation, numerals, and Chinese theorem/UI symbols
    extra = (
        "".join(chr(c) for c in range(0x20, 0x7F))
        + "〇一二三四五六七八九十百千万亿"
        + "定理公理引理定义推论法则证明目录回顶日间夜间复制已复制"
        + "（）《》「」『』“”‘’—–…·，。；：！？、©§±≥≤≈→←↑↓"
    )
    buf.append(extra)
    return "".join(sorted(set("".join(buf))))


def find_pyftsubset() -> str | None:
    for candidate in [
        shutil.which("pyftsubset"),
        "/opt/anaconda3/bin/pyftsubset",
        "/opt/homebrew/bin/pyftsubset",
    ]:
        if candidate and Path(candidate).exists():
            return candidate
    return None


def subset_font(ttf_path: Path) -> None:
    pyft = find_pyftsubset()
    if not pyft:
        raise RuntimeError("pyftsubset not found; install fonttools + brotli to subset fonts.")
    if not ttf_path.exists():
        raise FileNotFoundError(f"Font file not found: {ttf_path}")

    chars = collect_site_chars()
    out_woff2 = ROOT / "fonts" / "Huiwen-ZhengKai-subset.woff2"
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".txt", delete=False) as tf:
        tf.write(chars)
        chars_file = tf.name

    try:
        subprocess.run(
            [
                pyft,
                str(ttf_path),
                f"--text-file={chars_file}",
                "--flavor=woff2",
                f"--output-file={out_woff2}",
                "--layout-features=*",
                "--no-hinting",
            ],
            check=True,
        )
    finally:
        os.unlink(chars_file)

    size_kb = out_woff2.stat().st_size / 1024
    print(f"[font] Subsetted {len(chars)} unique codepoints -> {out_woff2} ({size_kb:.1f} KB)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build RSS feed and subset Huiwen-ZhengKai font.")
    parser.add_argument("--rss-only", action="store_true", help="Only regenerate rss.xml")
    parser.add_argument(
        "--ttf",
        type=Path,
        default=Path("/tmp/denden_font/package/汇文正楷.ttf"),
        help="Path to full 汇文正楷.ttf for subsetting",
    )
    args = parser.parse_args()

    build_rss()
    if not args.rss_only:
        subset_font(args.ttf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
