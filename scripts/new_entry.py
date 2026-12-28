#!/usr/bin/env python3
"""
Scaffold a new original blog post or curated translation in dendenpages,
and register it automatically in `site.json`.

Examples:
  # 1. New original post
  python3 scripts/new_entry.py original my-essay \
    --title "文章标题" \
    --subtitle "可选副标题" \
    --summary "一句话简介，用于首页与 RSS 摘要。" \
    --tags "思考 · 系统" \
    --read-time "约 8 分钟阅读" \
    --math

  # 2. New curated translation
  python3 scripts/new_entry.py translation category-theory-intro \
    --title "范畴论漫谈" \
    --orig-title "A Gentle Introduction to Category Theory" \
    --orig-author "Jane Doe" \
    --orig-author-url "https://example.com/about" \
    --orig-url "https://example.com/posts/category-theory/" \
    --orig-date 2025-03-10 \
    --summary "译自 Jane Doe：从对象、态射与函子讲起……" \
    --tags "数学 · 范畴论" \
    --read-time "约 15 分钟阅读" \
    --math
"""

from __future__ import annotations

import argparse
import datetime as dt
import html
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

KATEX_SNIPPET = """
    <!-- Local vendored KaTeX 0.16.11 (zero external CDN dependency) -->
    <link rel="stylesheet" href="../../vendor/katex/katex.min.css" />
    <script defer="" src="../../vendor/katex/katex.min.js"></script>
    <script>
      document.addEventListener("DOMContentLoaded", function () {
        var mathElements = document.getElementsByClassName("math");
        var macros = {
          "\\\\argmin": "\\\\operatorname*{arg\\\\,min}",
          "\\\\N": "\\\\mathbb{N}"
        };
        for (var i = 0; i < mathElements.length; i++) {
          var texText = mathElements[i].firstChild;
          if (mathElements[i].tagName === "SPAN" && texText) {
            katex.render(texText.data, mathElements[i], {
              displayMode: mathElements[i].classList.contains("display"),
              throwOnError: false,
              strict: false,
              macros: macros,
              fleqn: false
            });
          }
        }
      });
    </script>"""


def cn_date(date_str: str) -> str:
    y, m, d = [int(x) for x in date_str.split("-")]
    return f"{y} 年 {m} 月 {d} 日"


def esc(s: str) -> str:
    return html.escape(s, quote=True)


def validate_slug(slug: str) -> None:
    if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug):
        raise ValueError(f"Invalid slug '{slug}': use lowercase kebab-case (e.g. 'my-post').")


def main() -> int:
    parser = argparse.ArgumentParser(description="Scaffold a new dendenpages post or translation.")
    sub = parser.add_subparsers(dest="kind", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("slug", help="URL slug in lowercase kebab-case")
    common.add_argument("--title", required=True, help="Chinese article title")
    common.add_argument("--summary", required=True, help="1-sentence summary for homepage and RSS")
    common.add_argument("--tags", default="思考 · 笔记", help="Short topic tags, e.g. '方法论 · 认知'")
    common.add_argument("--read-time", default="约 10 分钟阅读", help="Estimated reading time")
    common.add_argument(
        "--date",
        default=dt.date.today().isoformat(),
        help="Publish date YYYY-MM-DD (defaults to today)",
    )
    common.add_argument("--math", action="store_true", help="Include local KaTeX math support")
    common.add_argument("--force", action="store_true", help="Overwrite if directory/entry exists")

    p_orig = sub.add_parser("original", parents=[common], help="Create a new original post")
    p_orig.add_argument("--subtitle", default="", help="Optional subtitle")

    p_trans = sub.add_parser("translation", parents=[common], help="Create a new curated translation")
    p_trans.add_argument("--orig-title", required=True, help="Original article title")
    p_trans.add_argument("--orig-author", required=True, help="Original author name")
    p_trans.add_argument("--orig-author-url", default="", help="Optional original author URL")
    p_trans.add_argument("--orig-url", required=True, help="Original article URL")
    p_trans.add_argument("--orig-date", required=True, help="Original publish date YYYY-MM-DD")

    args = parser.parse_args()
    validate_slug(args.slug)
    dt.datetime.strptime(args.date, "%Y-%m-%d")

    site_path = ROOT / "site.json"
    cfg = json.loads(site_path.read_text(encoding="utf-8"))
    if any(e["id"] == args.slug for e in cfg["entries"]) and not args.force:
        raise RuntimeError(f"Entry id '{args.slug}' already exists in site.json (use --force to replace).")

    katex_block = KATEX_SNIPPET if args.math else ""
    kicker = args.tags.split("·")[0].strip() if "·" in args.tags else args.tags

    if args.kind == "original":
        rel_path = f"posts/{args.slug}/"
        target_dir = ROOT / "posts" / args.slug
        target_html = target_dir / "index.html"
        if target_html.exists() and not args.force:
            raise RuntimeError(f"{target_html} already exists (use --force to overwrite).")
        target_dir.mkdir(parents=True, exist_ok=True)

        tpl = (ROOT / "templates" / "original.html").read_text(encoding="utf-8")
        subtitle_block = (
            f'            <p class="subtitle">{esc(args.subtitle)}</p>' if args.subtitle else ""
        )
        rendered = (
            tpl.replace("{{SLUG}}", args.slug)
            .replace("{{TITLE}}", esc(args.title))
            .replace("{{SUMMARY}}", esc(args.summary))
            .replace("{{KEYWORDS}}", esc(args.tags.replace(" · ", ", ")))
            .replace("{{PUB_DATE}}", args.date)
            .replace("{{PUB_DATE_CN}}", cn_date(args.date))
            .replace("{{READ_TIME}}", esc(args.read_time))
            .replace("{{KICKER}}", esc(kicker))
            .replace("{{SUBTITLE_BLOCK}}", subtitle_block)
            .replace("{{KATEX_BLOCK}}", katex_block)
        )
        target_html.write_text(rendered, encoding="utf-8")

        entry = {
            "id": args.slug,
            "kind": "original",
            "category": "原创博客",
            "title": args.title,
            "path": rel_path,
            "pubDate": args.date,
            "readTime": args.read_time,
            "tags": args.tags,
            "math": bool(args.math),
            "summary": args.summary,
        }
    else:
        dt.datetime.strptime(args.orig_date, "%Y-%m-%d")
        rel_path = f"translations/{args.slug}/"
        target_dir = ROOT / "translations" / args.slug
        target_html = target_dir / "index.html"
        if target_html.exists() and not args.force:
            raise RuntimeError(f"{target_html} already exists (use --force to overwrite).")
        (target_dir / "assets").mkdir(parents=True, exist_ok=True)

        tpl = (ROOT / "templates" / "translation.html").read_text(encoding="utf-8")
        author_link = (
            f'<a href="{esc(args.orig_author_url)}" target="_blank" rel="noopener noreferrer">{esc(args.orig_author)}</a>'
            if args.orig_author_url
            else f"<strong>{esc(args.orig_author)}</strong>"
        )
        footer_katex = ' · 公式渲染：<a href="https://katex.org">KaTeX</a>' if args.math else ""
        rendered = (
            tpl.replace("{{SLUG}}", args.slug)
            .replace("{{TITLE}}", esc(args.title))
            .replace("{{SUMMARY}}", esc(args.summary))
            .replace("{{KEYWORDS}}", esc(args.tags.replace(" · ", ", ")))
            .replace("{{ORIGINAL_TITLE}}", esc(args.orig_title))
            .replace("{{ORIGINAL_AUTHOR}}", esc(args.orig_author))
            .replace("{{ORIGINAL_AUTHOR_LINK}}", author_link)
            .replace("{{ORIGINAL_URL}}", esc(args.orig_url))
            .replace("{{ORIGINAL_DATE}}", args.orig_date)
            .replace("{{ORIGINAL_DATE_CN}}", cn_date(args.orig_date))
            .replace("{{READ_TIME}}", esc(args.read_time))
            .replace("{{KICKER}}", esc(kicker))
            .replace("{{KATEX_BLOCK}}", katex_block)
            .replace("{{FOOTER_KATEX}}", footer_katex)
        )
        target_html.write_text(rendered, encoding="utf-8")

        entry = {
            "id": args.slug,
            "kind": "translation",
            "category": "收藏译文",
            "title": args.title,
            "rssTitle": f"{args.title}（译自 {args.orig_author}）",
            "path": rel_path,
            "pubDate": args.date,
            "readTime": args.read_time,
            "tags": args.tags,
            "math": bool(args.math),
            "originalTitle": args.orig_title,
            "originalAuthor": args.orig_author,
            "originalAuthorUrl": args.orig_author_url,
            "originalUrl": args.orig_url,
            "originalDate": args.orig_date,
            "summary": args.summary,
        }

    cfg["entries"] = [e for e in cfg["entries"] if e["id"] != args.slug]
    cfg["entries"].insert(0, entry)
    site_path.write_text(json.dumps(cfg, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    print(f"[new] Created {target_html.relative_to(ROOT)}")
    print(f"[new] Registered '{args.slug}' in site.json")
    print("[next] 1) Write/translate content inside <article class=\"post\">")
    print("[next] 2) Run `python3 scripts/build.py` to sync homepage, RSS, and font subset")
    print("[next] 3) Run `python3 scripts/verify.py --browser` before pushing")
    return 0


if __name__ == "__main__":
    sys.exit(main())
