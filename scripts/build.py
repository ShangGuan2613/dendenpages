#!/usr/bin/env python3
"""
dendenpages single-command builder (zero external framework).

Synchronizes all generated artifacts deterministically from `site.json`:
  1. `index.html`      — updates AUTO:POSTS_LIST and AUTO:TRANSLATIONS_LIST blocks
  2. `rss/index.html`  — updates AUTO:RSS_LIST block
  3. `rss.xml`         — regenerates standards-compliant RSS 2.0 feed
  4. `fonts/Huiwen-ZhengKai-subset.woff2` — subsets full 汇文正楷.ttf to every
     character used across the entire site (auto-downloads & caches TTF to
     `.cache/Huiwen-ZhengKai.ttf` if not already present)

Usage:
  python3 scripts/build.py                 # full build (lists + RSS + font subset)
  python3 scripts/build.py --no-font       # sync lists + RSS only
  python3 scripts/build.py --check         # verify zero drift (exit 1 if stale)
  python3 scripts/build.py --ttf /path.ttf # use explicit local TTF path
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
import tarfile
import tempfile
import urllib.request
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

ROOT = Path(__file__).resolve().parent.parent
CACHE_TTF = ROOT / ".cache" / "Huiwen-ZhengKai.ttf"
FONT_NPM_TGZ = "https://registry.npmjs.org/@fontpkg/huiwen-zheng-kai/-/huiwen-zheng-kai-1.0.0.tgz"


def load_site() -> dict:
    return json.loads((ROOT / "site.json").read_text(encoding="utf-8"))


def visible_entries(cfg: dict) -> list[dict]:
    entries = [e for e in cfg.get("entries", []) if not e.get("hidden")]
    return sorted(entries, key=lambda e: (e["pubDate"], e["id"]), reverse=True)


def fmt_dot_date(date_str: str) -> str:
    return date_str.replace("-", ".")


def to_rfc2822(date_str: str) -> str:
    d = dt.datetime.strptime(date_str, "%Y-%m-%d").replace(
        hour=12, minute=0, second=0, tzinfo=dt.timezone(dt.timedelta(hours=8))
    )
    return email.utils.format_datetime(d)


def h(text: str) -> str:
    return html.escape(text, quote=True)


def render_home_list(entries: list[dict], kind: str) -> str:
    filtered = [e for e in entries if e["kind"] == kind]
    if not filtered:
        empty_msg = "暂无已发布的原创文章。" if kind == "original" else "暂无收录译文。"
        return f'        <p class="bio-copy" style="color: var(--color-faded);">{empty_msg}</p>'

    items = []
    for e in filtered:
        tag_label = "原创" if kind == "original" else "译文"
        meta_parts = [f'                <span class="entry-tag">{tag_label}</span>']
        if kind == "translation":
            orig_author = h(e["originalAuthor"])
            orig_title = h(e["originalTitle"])
            orig_date = fmt_dot_date(e["originalDate"])
            meta_parts.append(
                f'                <span>原作：{orig_author} · <em lang="en">{orig_title}</em>（{orig_date}）</span>'
            )
        elif e.get("tags"):
            meta_parts.append(f'                <span>{h(e["tags"])}</span>')
        if e.get("readTime"):
            meta_parts.append(f'                <span>{h(e["readTime"])}</span>')

        items.append(
            "          <li>\n"
            f'            <a class="entry-link" href="{h(e["path"])}">\n'
            '              <div class="entry-row">\n'
            f'                <span class="entry-title">{h(e["title"])}</span>\n'
            f'                <time class="entry-date" datetime="{h(e["pubDate"])}">{fmt_dot_date(e["pubDate"])}</time>\n'
            "              </div>\n"
            f'              <p class="entry-desc">{h(e["summary"])}</p>\n'
            '              <div class="entry-meta">\n'
            + "\n".join(meta_parts)
            + "\n              </div>\n"
            "            </a>\n"
            "          </li>"
        )
    return '        <ol class="entry-list">\n' + "\n".join(items) + "\n        </ol>"


def render_rss_html_list(entries: list[dict]) -> str:
    items = []
    for e in entries:
        href = "../" + e["path"].lstrip("/")
        if e["kind"] == "translation":
            desc = (
                f'译自 {h(e["originalAuthor"])} 原作 <em lang="en">{h(e["originalTitle"])}</em>：'
                f'{h(e["summary"])}'
            )
        else:
            desc = h(e["summary"])
        items.append(
            "          <li>\n"
            f'            <a class="entry-link" href="{h(href)}">\n'
            '              <div class="entry-row">\n'
            f'                <span class="entry-title">{h(e["title"])}</span>\n'
            f'                <time class="entry-date" datetime="{h(e["pubDate"])}">{fmt_dot_date(e["pubDate"])}</time>\n'
            "              </div>\n"
            f'              <p class="entry-desc">{desc}</p>\n'
            '              <div class="entry-meta">\n'
            f'                <span class="entry-tag">{h(e.get("category", "博客"))}</span>\n'
            "              </div>\n"
            "            </a>\n"
            "          </li>"
        )
    return '        <ol class="entry-list">\n' + "\n".join(items) + "\n        </ol>"


def replace_marker_block(content: str, marker: str, replacement: str) -> str:
    pattern = re.compile(
        rf"(<!-- AUTO:{marker}:START -->\n)(.*?)(\n[ \t]*<!-- AUTO:{marker}:END -->)",
        re.S,
    )
    if not pattern.search(content):
        raise RuntimeError(f"Missing marker <!-- AUTO:{marker}:START/END -->")
    return pattern.sub(lambda m: m.group(1) + replacement + m.group(3), content, count=1)


def render_rss_xml(cfg: dict, entries: list[dict]) -> str:
    site_url = cfg["siteUrl"].rstrip("/") + "/"
    feed_url = site_url + "rss.xml"
    last_build = (
        to_rfc2822(entries[0]["pubDate"])
        if entries
        else email.utils.format_datetime(dt.datetime.now(dt.timezone(dt.timedelta(hours=8))))
    )

    items_xml = []
    for entry in entries:
        link = site_url + entry["path"].lstrip("/")
        pub_date = to_rfc2822(entry["pubDate"])
        rss_title = entry.get("rssTitle") or entry["title"]
        desc = entry["summary"]
        if entry.get("kind") == "translation" and entry.get("originalAuthor"):
            desc = (
                f"【译文 · 原作：{entry['originalAuthor']} / {entry.get('originalTitle', '')}】"
                f"{desc} 原文链接：{entry.get('originalUrl', '')}"
            )
        items_xml.append(
            "    <item>\n"
            f"      <title>{xml_escape(rss_title)}</title>\n"
            f"      <link>{xml_escape(link)}</link>\n"
            f'      <guid isPermaLink="true">{xml_escape(link)}</guid>\n'
            f"      <pubDate>{xml_escape(pub_date)}</pubDate>\n"
            f"      <category>{xml_escape(entry.get('category', '博客'))}</category>\n"
            f"      <description>{xml_escape(desc)}</description>\n"
            "    </item>"
        )

    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<rss version="2.0" xmlns:atom="http://www.w3.org/2005/Atom">\n'
        "  <channel>\n"
        f"    <title>{xml_escape(cfg['title'])}</title>\n"
        f"    <link>{xml_escape(site_url)}</link>\n"
        f"    <description>{xml_escape(cfg['description'])}</description>\n"
        f"    <language>{xml_escape(cfg.get('language', 'zh-CN'))}</language>\n"
        f"    <lastBuildDate>{xml_escape(last_build)}</lastBuildDate>\n"
        f'    <atom:link href="{xml_escape(feed_url)}" rel="self" type="application/rss+xml" />\n'
        + "\n".join(items_xml)
        + "\n  </channel>\n"
        "</rss>\n"
    )


def sync_generated_files(check_only: bool = False) -> list[str]:
    cfg = load_site()
    entries = visible_entries(cfg)
    changed: list[str] = []

    # 1. index.html
    index_path = ROOT / "index.html"
    orig_index = index_path.read_text(encoding="utf-8")
    new_index = replace_marker_block(orig_index, "POSTS_LIST", render_home_list(entries, "original"))
    new_index = replace_marker_block(
        new_index, "TRANSLATIONS_LIST", render_home_list(entries, "translation")
    )
    if new_index != orig_index:
        changed.append("index.html")
        if not check_only:
            index_path.write_text(new_index, encoding="utf-8")

    # 2. rss/index.html
    rss_page_path = ROOT / "rss" / "index.html"
    orig_rss_page = rss_page_path.read_text(encoding="utf-8")
    new_rss_page = replace_marker_block(orig_rss_page, "RSS_LIST", render_rss_html_list(entries))
    if new_rss_page != orig_rss_page:
        changed.append("rss/index.html")
        if not check_only:
            rss_page_path.write_text(new_rss_page, encoding="utf-8")

    # 3. rss.xml
    rss_xml_path = ROOT / "rss.xml"
    orig_rss_xml = rss_xml_path.read_text(encoding="utf-8") if rss_xml_path.exists() else ""
    new_rss_xml = render_rss_xml(cfg, entries)
    if new_rss_xml != orig_rss_xml:
        changed.append("rss.xml")
        if not check_only:
            rss_xml_path.write_text(new_rss_xml, encoding="utf-8")

    return changed


def collect_site_chars() -> str:
    buf = []
    exts = {".html", ".css", ".js", ".xml", ".json"}
    skip_dirs = {".git", ".cache", ".github", "vendor", "fonts", "assets", "scripts", "templates"}
    for p in ROOT.rglob("*"):
        if not p.is_file():
            continue
        if any(part in skip_dirs for part in p.parts):
            continue
        if p.suffix.lower() not in exts:
            continue
        raw = p.read_text(encoding="utf-8", errors="ignore")
        if p.suffix.lower() in {".html", ".xml"}:
            cleaned = re.sub(r"<script.*?</script>|<style.*?</style>", " ", raw, flags=re.S)
            cleaned = html.unescape(re.sub(r"<[^>]+>", " ", cleaned))
            buf.append(cleaned)
        else:
            buf.append(raw)

    extra = (
        "".join(chr(c) for c in range(0x20, 0x7F))
        + "〇一二三四五六七八九十百千万亿"
        + "定理公理引理定义推论法则证明目录回顶日间夜间复制已复制"
        + "（）《》「」『』“”‘’—–…·，。；：！？、©§±≥≤≈→←↑↓↗"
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


def ensure_ttf(explicit_ttf: Path | None) -> Path:
    if explicit_ttf:
        if not explicit_ttf.exists():
            raise FileNotFoundError(f"Font file not found: {explicit_ttf}")
        return explicit_ttf

    if CACHE_TTF.exists():
        return CACHE_TTF

    CACHE_TTF.parent.mkdir(parents=True, exist_ok=True)
    print(f"[font] Downloading 汇文正楷.ttf into {CACHE_TTF} ...")
    with tempfile.NamedTemporaryFile(suffix=".tgz", delete=False) as tf:
        tgz_path = Path(tf.name)
    try:
        urllib.request.urlretrieve(FONT_NPM_TGZ, tgz_path)
        with tarfile.open(tgz_path, "r:gz") as tar:
            member = next((m for m in tar.getmembers() if m.name.endswith(".ttf")), None)
            if not member:
                raise RuntimeError("No .ttf found inside @fontpkg/huiwen-zheng-kai tarball")
            src = tar.extractfile(member)
            assert src is not None
            CACHE_TTF.write_bytes(src.read())
    finally:
        if tgz_path.exists():
            tgz_path.unlink()
    return CACHE_TTF


def subset_font(explicit_ttf: Path | None) -> None:
    pyft = find_pyftsubset()
    if not pyft:
        raise RuntimeError(
            "pyftsubset not found. Install fonttools + brotli (`pip install fonttools brotli`), "
            "or pass --no-font if only metadata changed."
        )
    ttf_path = ensure_ttf(explicit_ttf)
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
    print(f"[font] Subsetted {len(chars)} unique codepoints -> {out_woff2.relative_to(ROOT)} ({size_kb:.1f} KB)")


def main() -> int:
    parser = argparse.ArgumentParser(description="Build dendenpages lists, RSS feed, and font subset.")
    parser.add_argument("--no-font", action="store_true", help="Skip Huiwen-ZhengKai WOFF2 subsetting")
    parser.add_argument("--check", action="store_true", help="Dry-run: exit 1 if generated files are out of sync")
    parser.add_argument("--ttf", type=Path, default=None, help="Explicit path to full 汇文正楷.ttf")
    args = parser.parse_args()

    changed = sync_generated_files(check_only=args.check)
    if args.check:
        if changed:
            print("[check] Drift detected in:", ", ".join(changed))
            print("[check] Run `python3 scripts/build.py` to synchronize.")
            return 1
        print("[check] index.html, rss/index.html, and rss.xml are in sync with site.json.")
        return 0

    if changed:
        print("[sync] Updated:", ", ".join(changed))
    else:
        print("[sync] All generated HTML/RSS files already up to date.")

    if not args.no_font:
        subset_font(args.ttf)
    return 0


if __name__ == "__main__":
    sys.exit(main())
