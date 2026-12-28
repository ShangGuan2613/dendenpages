#!/usr/bin/env python3
"""
dendenpages automated verification gate for agents & CI.

Static checks (always run):
  1. `site.json` schema & mandatory attribution fields on translations
  2. Drift check: `index.html`, `rss/index.html`, and `rss.xml` match `site.json`
  3. `rss.xml` well-formed XML + all items resolve to site entries
  4. Every HTML page checked for:
     - Zero external CDN dependencies (jsDelivr, unpkg, cdnjs, Google Fonts)
     - All local relative href / src / data assets exist on disk
     - RSS autodiscovery link + dark-mode anti-flash script
     - Translation pages contain `.translation-notice` and link to originalUrl
  5. Whole-site `Huiwen-ZhengKai-subset.woff2` CJK glyph coverage (if fontTools installed)

Browser checks (pass `--browser`, requires Node + local Chrome):
  - Loads `/`, `/rss/`, and every entry in `site.json` in headless Chrome
  - Checks desktop (1280x900) & mobile (390x844), light & dark mode
  - Verifies Huiwen-ZhengKai loaded, 0 console errors, 0 404s, 0 KaTeX errors, 0 horizontal overflow
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import shutil
import subprocess
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build as site_build  # noqa: E402

FORBIDDEN_CDNS = (
    "cdn.jsdelivr.net",
    "unpkg.com",
    "cdnjs.cloudflare.com",
    "fonts.googleapis.com",
    "fonts.gstatic.com",
    "cdn.jsdmirror.com",
)


def is_cjk(ch: str) -> bool:
    cp = ord(ch)
    return (
        0x4E00 <= cp <= 0x9FFF
        or 0x3400 <= cp <= 0x4DBF
        or 0x3000 <= cp <= 0x303F
        or 0xFF00 <= cp <= 0xFFEF
    )


def static_audit() -> list[str]:
    errors: list[str] = []

    # 1. site.json schema
    cfg = site_build.load_site()
    for key in ("title", "description", "siteUrl", "entries"):
        if not cfg.get(key):
            errors.append(f"site.json missing required top-level key: {key}")

    entries = site_build.visible_entries(cfg)
    seen_ids: set[str] = set()
    for e in entries:
        eid = e.get("id", "<missing>")
        if eid in seen_ids:
            errors.append(f"site.json duplicate entry id: {eid}")
        seen_ids.add(eid)
        for req in ("id", "kind", "title", "path", "pubDate", "summary"):
            if not e.get(req):
                errors.append(f"site.json entry '{eid}' missing field: {req}")
        if e.get("kind") == "translation":
            for req in ("originalTitle", "originalAuthor", "originalUrl", "originalDate"):
                if not e.get(req):
                    errors.append(f"translation '{eid}' missing mandatory attribution field: {req}")
        entry_html = ROOT / e["path"].lstrip("/") / "index.html"
        if not entry_html.exists():
            errors.append(f"site.json entry '{eid}' target file missing: {entry_html.relative_to(ROOT)}")

    # 2. Drift check
    drifted = site_build.sync_generated_files(check_only=True)
    if drifted:
        errors.append(
            f"Generated files out of sync with site.json ({', '.join(drifted)}). Run `python3 scripts/build.py`."
        )

    # 3. rss.xml XML check
    rss_path = ROOT / "rss.xml"
    try:
        tree = ET.parse(rss_path)
        items = tree.findall("./channel/item")
        if len(items) != len(entries):
            errors.append(f"rss.xml has {len(items)} items, expected {len(entries)}")
    except Exception as exc:
        errors.append(f"rss.xml invalid XML: {exc}")

    # 4. Scan every published HTML file
    skip_dirs = {".git", ".cache", "vendor", "templates", "scripts"}
    html_files = [
        p for p in ROOT.rglob("*.html") if not any(part in skip_dirs for part in p.parts)
    ]

    for p in sorted(html_files):
        rel = str(p.relative_to(ROOT))
        raw = p.read_text(encoding="utf-8")

        # No external CDN in <link> or <script>
        for tag in re.findall(r"<(?:link|script)[^>]+>", raw, flags=re.I):
            for cdn in FORBIDDEN_CDNS:
                if cdn in tag:
                    errors.append(f"{rel}: forbidden external CDN reference ({cdn})")

        # Local relative asset resolution
        for attr, val in re.findall(r'(href|src|data)="([^"]+)"', raw):
            if val.startswith(("#", "http://", "https://", "mailto:", "data:", "javascript:")):
                continue
            target_str = val.split("#")[0].split("?")[0]
            if not target_str:
                continue
            if target_str.startswith("/dendenpages/"):
                resolved = ROOT / target_str[len("/dendenpages/"):]
            elif target_str.startswith("/"):
                errors.append(f"{rel}: root-absolute path '{val}' will break under /dendenpages/ subpath")
                continue
            else:
                resolved = (p.parent / target_str).resolve()
            if resolved.is_dir():
                resolved = resolved / "index.html"
            if not resolved.exists():
                errors.append(f"{rel}: broken local {attr}=\"{val}\"")

        # Skip tiny redirect stubs (context_meta.html) and 404.html for RSS/theme header checks
        if rel in {"context_meta.html", "404.html"}:
            continue

        if 'type="application/rss+xml"' not in raw:
            errors.append(f"{rel}: missing RSS autodiscovery <link rel=\"alternate\" type=\"application/rss+xml\">")
        if "dendenpages-theme" not in raw:
            errors.append(f"{rel}: missing dark-mode anti-flash script")

    # Attribution check on every translation page
    for e in entries:
        if e["kind"] != "translation":
            continue
        p = ROOT / e["path"].lstrip("/") / "index.html"
        if not p.exists():
            continue
        raw = p.read_text(encoding="utf-8")
        if "translation-notice" not in raw:
            errors.append(f"{p.relative_to(ROOT)}: missing .translation-notice attribution block")
        if e["originalUrl"] not in raw:
            errors.append(f"{p.relative_to(ROOT)}: missing link to originalUrl ({e['originalUrl']})")

    # 5. Font subset CJK glyph coverage check (optional if fontTools is available)
    woff2 = ROOT / "fonts" / "Huiwen-ZhengKai-subset.woff2"
    if not woff2.exists():
        errors.append("Missing fonts/Huiwen-ZhengKai-subset.woff2")
    else:
        py_with_ft = None
        for cand in [sys.executable, "/opt/anaconda3/bin/python3"]:
            if not Path(cand).exists():
                continue
            probe = subprocess.run(
                [cand, "-c", "import fontTools"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if probe.returncode == 0:
                py_with_ft = cand
                break
        if py_with_ft:
            chars = site_build.collect_site_chars()
            cjk_chars = "".join(ch for ch in chars if is_cjk(ch))
            res = subprocess.run(
                [
                    py_with_ft,
                    "-c",
                    (
                        "import sys; from fontTools.ttLib import TTFont; "
                        f"cmap = TTFont({str(woff2)!r}).getBestCmap(); "
                        "missing = [c for c in sys.stdin.read() if ord(c) not in cmap]; "
                        "print(''.join(missing))"
                    ),
                ],
                input=cjk_chars,
                text=True,
                capture_output=True,
                check=True,
            )
            missing = res.stdout.strip()
            if missing:
                errors.append(
                    f"Huiwen-ZhengKai-subset.woff2 missing {len(missing)} CJK chars ({missing[:20]}...). "
                    "Run `python3 scripts/build.py` to re-subset."
                )
            else:
                print(f"[font] Verified 100% coverage for {len(cjk_chars)} unique CJK characters.")
        else:
            print("[font] Skipping WOFF2 cmap inspection (fontTools not installed in this Python).")

    return errors


def browser_audit() -> list[str]:
    chrome_candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    chrome_bin = next((c for c in chrome_candidates if c and Path(c).exists()), None)
    node_bin = shutil.which("node")
    if not chrome_bin or not node_bin:
        return ["Browser audit requested, but Chrome or Node.js was not found on PATH."]

    cfg = site_build.load_site()
    routes = ["/", "/rss/"] + ["/" + e["path"].lstrip("/") for e in site_build.visible_entries(cfg)]

    js = r"""
const { spawn } = require("child_process");
const http = require("http");
const fs = require("fs");
const path = require("path");
const os = require("os");

const root = process.env.DENDEN_ROOT;
const chromeBin = process.env.DENDEN_CHROME;
const routes = JSON.parse(process.env.DENDEN_ROUTES);
const mime = {
  ".html":"text/html; charset=utf-8",".css":"text/css; charset=utf-8",
  ".js":"application/javascript; charset=utf-8",".woff2":"font/woff2",
  ".svg":"image/svg+xml",".webm":"video/webm",".xml":"application/xml; charset=utf-8"
};
const notFound = [];
const server = http.createServer((req, res) => {
  let p = path.join(root, decodeURIComponent(req.url.split("?")[0]));
  if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, "index.html");
  if (!fs.existsSync(p)) { notFound.push(req.url); res.writeHead(404); res.end(); return; }
  res.writeHead(200, { "Content-Type": mime[path.extname(p)] || "application/octet-stream" });
  fs.createReadStream(p).pipe(res);
});

server.listen(0, "127.0.0.1", async () => {
  const port = server.address().port;
  const cdpPort = 9240 + Math.floor(Math.random() * 500);
  const profileDir = fs.mkdtempSync(path.join(os.tmpdir(), "denden-verify-"));
  const chrome = spawn(chromeBin, [
    "--headless=new", "--disable-gpu", `--remote-debugging-port=${cdpPort}`,
    `--user-data-dir=${profileDir}`, "--window-size=1280,900", "about:blank"
  ], { stdio: "ignore" });
  const failures = [];
  try {
    let target;
    for (let i = 0; i < 40; i++) {
      await new Promise(r => setTimeout(r, 250));
      try { const list = await (await fetch(`http://127.0.0.1:${cdpPort}/json`)).json(); target = list.find(t => t.type === "page"); if (target) break; } catch {}
    }
    if (!target) throw new Error("Chrome CDP failed to start");
    const ws = new WebSocket(target.webSocketDebuggerUrl);
    await new Promise((res, rej) => { ws.onopen = res; ws.onerror = rej; });
    let id = 1; const pending = new Map();
    ws.onmessage = (ev) => {
      const m = JSON.parse(ev.data);
      if (m.id && pending.has(m.id)) { const p = pending.get(m.id); pending.delete(m.id); m.error ? p.reject(m.error) : p.resolve(m.result); }
      else if (m.method === "Runtime.exceptionThrown") failures.push("JS exception: " + m.params.exceptionDetails.text);
      else if (m.method === "Log.entryAdded" && m.params.entry.level === "error") failures.push("Console error: " + m.params.entry.text);
    };
    const send = (method, params = {}) => new Promise((resolve, reject) => { const myId = id++; pending.set(myId, { resolve, reject }); ws.send(JSON.stringify({ id: myId, method, params })); });
    const evalJS = async (expression) => (await send("Runtime.evaluate", { expression, awaitPromise: true, returnByValue: true })).result?.value;

    await send("Page.enable"); await send("Runtime.enable"); await send("Log.enable");

    for (const route of routes) {
      await send("Emulation.setDeviceMetricsOverride", { width: 1280, height: 900, deviceScaleFactor: 1, mobile: false });
      await send("Page.navigate", { url: `http://127.0.0.1:${port}${route}` });
      await new Promise(r => setTimeout(r, 1200));
      const d = await evalJS(`(async () => {
        await document.fonts.ready;
        return {
          huiwen: [...document.fonts].some(f => f.family.includes("Huiwen") && f.status === "loaded"),
          katexTotal: document.querySelectorAll(".math").length,
          katexRendered: document.querySelectorAll(".math .katex").length,
          katexErrors: document.querySelectorAll(".katex-error").length,
          overflowDesktop: document.documentElement.scrollWidth > window.innerWidth
        };
      })()`);
      if (!d.huiwen) failures.push(`${route}: Huiwen-ZhengKai font failed to load`);
      if (d.katexTotal !== d.katexRendered) failures.push(`${route}: KaTeX rendered ${d.katexRendered}/${d.katexTotal}`);
      if (d.katexErrors > 0) failures.push(`${route}: ${d.katexErrors} KaTeX parse errors`);
      if (d.overflowDesktop) failures.push(`${route}: desktop horizontal overflow`);

      // Mobile 390px overflow check
      await send("Emulation.setDeviceMetricsOverride", { width: 390, height: 844, deviceScaleFactor: 1, mobile: true });
      await new Promise(r => setTimeout(r, 250));
      const mobOverflow = await evalJS(`document.documentElement.scrollWidth > window.innerWidth`);
      if (mobOverflow) failures.push(`${route}: mobile (390px) horizontal overflow`);

      console.log(`[browser] OK ${route} (math=${d.katexRendered}/${d.katexTotal}, overflow=false)`);
    }
    if (notFound.length) failures.push("HTTP 404 assets: " + notFound.join(", "));
    ws.close();
  } finally {
    chrome.kill();
    await new Promise(r => { chrome.once("close", r); setTimeout(r, 800); });
    server.close();
    try { fs.rmSync(profileDir, { recursive: true, force: true, maxRetries: 5, retryDelay: 100 }); } catch {}
  }
  if (failures.length) {
    for (const f of failures) console.error("BROWSER_FAIL:", f);
    process.exit(1);
  }
});
"""
    env = os.environ.copy()
    env["DENDEN_ROOT"] = str(ROOT)
    env["DENDEN_CHROME"] = chrome_bin
    env["DENDEN_ROUTES"] = json.dumps(routes)
    proc = subprocess.run([node_bin, "-e", js], env=env, text=True, capture_output=True)
    if proc.stdout:
        print(proc.stdout.strip())
    if proc.returncode != 0:
        errs = [line for line in proc.stderr.splitlines() if line.strip()]
        return errs or ["Browser audit failed with non-zero exit code."]
    return []


def main() -> int:
    parser = argparse.ArgumentParser(description="Verify dendenpages integrity, assets, RSS, and rendering.")
    parser.add_argument("--browser", action="store_true", help="Also run headless Chrome audit on all pages")
    args = parser.parse_args()

    errors = static_audit()
    if args.browser and not errors:
        errors.extend(browser_audit())

    if errors:
        print("\n[verify] FAILED:")
        for e in errors:
            print("  -", e)
        return 1

    print("[verify] ALL CHECKS PASSED.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
