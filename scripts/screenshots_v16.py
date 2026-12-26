#!/usr/bin/env python3
"""Real screen captures for 「반씩 살기」 v16.1 into docs/screenshots/v16-*.png (+ v16-1-*.png mirrors).

Usage:
    python3 scripts/screenshots_v16.py [--out docs/screenshots] [--downloads ../../downloads]

Captures (viewport screenshots unless noted):
  v16-home-desktop.png        1280x800  first screen — 2-column interactive hero with floor plan (default 야행성 룸메, 44/100)
  v16-home-mobile.png         390x844   first screen
  v16-result-agreement.png    1280x1330 2-person conflict diagnosis + result floor plan + GenRank candidates + rule picker
  v16-exported-contract.png   the downloaded room agreement PNG (canvas export, 1080px wide, red 반씩 stamp + signature boxes)
  v16-error-fallback.png      1280x800  invalid share link guidance
  v16-network-fallback.png    1280x800  GenRank snapshot fetch failure (route aborted) guidance
  v16-board-desktop.png       1280x1180 this-month duty & rule checklist (localStorage)
  v16-situation-sleep.png     1280x800  situation page (static SEO page)
  v16-category-sleep.png      1280x800  GenRank measured category page
  v16-1-*.png                 copies of the five key v16.1 shots (also mirrored to downloads/ when present)
"""
from __future__ import annotations

import argparse
import functools
import http.server
import os
import shutil
import sys
import tempfile
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def browser_env() -> dict:
    env = dict(os.environ)
    try:
        has_system_conf = Path("/etc/fonts/fonts.conf").exists()
        if not has_system_conf and Path("/usr/share/fonts").is_dir():
            tmp = Path(tempfile.mkdtemp(prefix="bs-fonts-"))
            conf = tmp / "fonts.conf"
            cache = tmp / "cache"
            cache.mkdir(exist_ok=True)
            conf.write_text(
                '<?xml version="1.0"?>\n<!DOCTYPE fontconfig SYSTEM "fonts.dtd">\n<fontconfig>\n'
                "  <dir>/usr/share/fonts</dir>\n"
                f"  <cachedir>{cache}</cachedir>\n"
                "  <alias><family>sans-serif</family><prefer><family>Noto Sans CJK KR</family></prefer></alias>\n"
                "  <alias><family>serif</family><prefer><family>Noto Serif CJK KR</family></prefer></alias>\n"
                "  <alias><family>monospace</family><prefer><family>Noto Sans Mono CJK KR</family></prefer></alias>\n"
                "</fontconfig>\n",
                encoding="utf-8",
            )
            env["FONTCONFIG_FILE"] = str(conf)
    except Exception as e:  # pragma: no cover
        print("fontconfig 준비 실패(무시):", e, file=sys.stderr)
    pwlibs = Path("/workspace/tmp/pwlibs/usr/lib/x86_64-linux-gnu")
    if pwlibs.is_dir():
        cur = env.get("LD_LIBRARY_PATH", "")
        env["LD_LIBRARY_PATH"] = str(pwlibs) + ((":" + cur) if cur else "")
    return env


class Quiet(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def serve(directory: Path):
    httpd = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def capture(out_dir: Path) -> list[Path]:
    from playwright.sync_api import sync_playwright

    out_dir.mkdir(parents=True, exist_ok=True)
    httpd, port = serve(DIST)
    base = f"http://127.0.0.1:{port}"
    saved: list[Path] = []

    def shot(page, name: str):
        p = out_dir / name
        page.screenshot(path=str(p))
        saved.append(p)
        return p

    def settle_fonts(page):
        try:
            page.evaluate("document.fonts && document.fonts.ready ? document.fonts.ready.then(() => true) : true")
        except Exception:
            pass
        page.wait_for_timeout(200)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ---------- desktop home
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                                  permissions=["clipboard-read", "clipboard-write"], locale="ko-KR")
        page = ctx.new_page()
        page.goto(base + "/index.html", wait_until="networkidle")
        settle_fonts(page)
        shot(page, "v16-home-desktop.png")

        # ---------- demo result (야행성 룸메) — wait for GenRank candidates
        page.goto(base + "/index.html#demo=owl", wait_until="networkidle")
        page.wait_for_selector(".cand", timeout=8000)
        settle_fonts(page)
        page.set_viewport_size({"width": 1280, "height": 1330})
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(250)
        shot(page, "v16-result-agreement.png")

        # names + rule picker (2번 규칙) then export the contract PNG through the real download
        page.fill("#name-1", "효준")
        page.fill("#name-2", "민재")
        page.locator('input[name="rule-sleep"][value="1"]').check()
        page.wait_for_timeout(150)
        with page.expect_download(timeout=8000) as dl:
            page.click("#save-png")
        d = dl.value
        contract_path = out_dir / "v16-exported-contract.png"
        d.save_as(str(contract_path))
        saved.append(contract_path)
        page.wait_for_timeout(200)

        # board (save → open)
        page.click("#save-board")
        page.wait_for_selector("#open-board-link", timeout=4000)
        page.click("#open-board-link")
        page.wait_for_selector("#board-view", timeout=4000)
        page.set_viewport_size({"width": 1280, "height": 1180})
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(200)
        shot(page, "v16-board-desktop.png")
        page.set_viewport_size({"width": 1280, "height": 800})

        # ---------- invalid share link
        page.goto(base + "/index.html#me=v1.broken", wait_until="load")
        page.wait_for_selector("#error-card", timeout=4000)
        page.wait_for_timeout(150)
        shot(page, "v16-error-fallback.png")

        # ---------- snapshot fetch failure (network error banner in result)
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        p2 = ctx2.new_page()
        p2.route("**/data/snapshot.json", lambda route: route.abort())
        p2.goto(base + "/index.html#demo=owl", wait_until="load")
        p2.wait_for_selector(".data-status.is-failed", timeout=6000)
        p2.wait_for_timeout(150)
        shot(p2, "v16-network-fallback.png")
        ctx2.close()

        # ---------- static SEO pages
        page.goto(base + "/situations/sleep.html", wait_until="networkidle")
        page.wait_for_timeout(150)
        shot(page, "v16-situation-sleep.png")
        page.goto(base + "/c/products-health-sleep.html", wait_until="networkidle")
        page.wait_for_timeout(150)
        shot(page, "v16-category-sleep.png")

        # ---------- mobile home
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                   is_mobile=True, has_touch=True, locale="ko-KR")
        mp = mctx.new_page()
        mp.goto(base + "/index.html", wait_until="networkidle")
        settle_fonts(mp)
        shot(mp, "v16-home-mobile.png")
        mctx.close()
        ctx.close()
        browser.close()

    httpd.shutdown()

    # v16.1 mirrors of the five key shots
    mirrors = {
        "v16-home-desktop.png": "v16-1-home-desktop.png",
        "v16-home-mobile.png": "v16-1-home-mobile.png",
        "v16-result-agreement.png": "v16-1-result-agreement.png",
        "v16-exported-contract.png": "v16-1-exported-contract.png",
        "v16-error-fallback.png": "v16-1-error-fallback.png",
    }
    for src_name, dst_name in mirrors.items():
        src = out_dir / src_name
        if src.is_file():
            dst = out_dir / dst_name
            shutil.copyfile(src, dst)
            saved.append(dst)
    return saved


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "screenshots"))
    ap.add_argument("--downloads", default=str(ROOT.parents[1] / "downloads"),
                    help="workspace downloads/ folder to mirror v16-1-*.png into (skipped if missing)")
    args = ap.parse_args()
    out = Path(args.out)
    paths = capture(out)
    for p in paths:
        print("saved", p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)
    dl = Path(args.downloads)
    if dl.is_dir():
        for p in paths:
            if p.name.startswith("v16-1-"):
                target = dl / p.name
                shutil.copyfile(p, target)
                print("mirrored", target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
