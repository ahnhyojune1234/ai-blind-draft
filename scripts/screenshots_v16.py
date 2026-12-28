#!/usr/bin/env python3
"""Real screen captures for 「반씩 살기」 v16.3 into docs/screenshots/v16-3-*.png (+ downloads/ mirror).

Usage:
    python3 scripts/screenshots_v16.py [--out docs/screenshots] [--downloads ../../downloads]

Key captures (the five the brief asks for):
  v16-3-home-desktop.png       1280x800 first screen — 침범 칩 3개(스탠드·청소기·치킨)를 눌러 소음 파동·조명 부채꼴·냄새 물결·붉은 주의 테이프가 보이는 상태
  v16-3-home-mobile.png        390x844 mobile first screen
  v16-3-simulator-mobile.png   390x844 mobile — 침범 칩이 켜진 평면도 + 점수 변화(51 → 55)
  v16-3-verdict-receipt.png    downloaded 판결 영수증 PNG (canvas export 1080x1350, 절취선·문서 번호·판결 확정 직인)
  v16-3-exported-contract.png  downloaded upgraded 방 규칙 합의서 PNG (1080px, 미세 격자·문서 번호·원형 반씩 직인)

Extra captures:
  v16-3-court-desktop.png      #court (10초 갈등 판결소) element shot
  v16-3-court-guide.png        /guide/court.html static page
  v16-3-court-mobile.png       390x844 mobile court section
  v16-3-result-agreement.png   1280x1400 result — 싸움 위험 지수 + 실측 위험 가중치 + GenRank 후보 + 규칙 선택
  v16-3-board-desktop.png      1280x1180 this-month duty & rule checklist
  v16-3-findings.png           실측 발견 5건
  v16-3-trouble.png            안 될 때 화면에 나오는 말
  v16-3-network-fallback.png   GenRank snapshot fetch failure (route aborted) guidance
  v16-3-category-matrix.png    category page with 6-surface mention matrix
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
        page.wait_for_timeout(220)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ---------- desktop home: 3 intrusion chips on (stand + vacuum default + chicken)
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                                  permissions=["clipboard-read", "clipboard-write"], locale="ko-KR")
        page = ctx.new_page()
        page.goto(base + "/index.html", wait_until="networkidle")
        settle_fonts(page)
        page.click("#chip-chicken")
        page.wait_for_timeout(180)
        shot(page, "v16-3-home-desktop.png")

        # static home sections (element shots)
        for sel, name in [("#court", "v16-3-court-desktop.png"), ("#findings", "v16-3-findings.png"),
                          ("#trouble", "v16-3-trouble.png")]:
            el = page.locator(sel)
            el.scroll_into_view_if_needed()
            page.wait_for_timeout(160)
            el.screenshot(path=str(out_dir / name))
            saved.append(out_dir / name)

        # verdict receipt PNG through the real button (수면 소음·조명, 나(A), 합의 전 → 높음 r 23.9)
        page.click("#court-case-sleep")
        page.wait_for_timeout(180)
        page.locator("#court-save").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        with page.expect_download(timeout=8000) as dl:
            page.click("#court-save")
        receipt_path = out_dir / "v16-3-verdict-receipt.png"
        dl.value.save_as(str(receipt_path))
        saved.append(receipt_path)
        page.wait_for_timeout(200)

        # ---------- demo result (야행성 룸메) — wait for GenRank candidates
        page.goto(base + "/index.html#demo=owl", wait_until="networkidle")
        page.wait_for_selector(".cand", timeout=8000)
        settle_fonts(page)
        page.set_viewport_size({"width": 1280, "height": 1400})
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(250)
        shot(page, "v16-3-result-agreement.png")

        # names + rule picker (2번 규칙) then export the contract PNG through the real download
        page.fill("#name-1", "효준")
        page.fill("#name-2", "민재")
        page.locator('input[name="rule-sleep"][value="1"]').check()
        page.wait_for_timeout(150)
        with page.expect_download(timeout=8000) as dl:
            page.click("#save-png")
        contract_path = out_dir / "v16-3-exported-contract.png"
        dl.value.save_as(str(contract_path))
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
        shot(page, "v16-3-board-desktop.png")
        page.set_viewport_size({"width": 1280, "height": 800})

        # ---------- snapshot fetch failure (network error banner in result)
        ctx2 = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        p2 = ctx2.new_page()
        p2.route("**/data/snapshot.json", lambda route: route.abort())
        p2.goto(base + "/index.html#demo=owl", wait_until="load")
        p2.wait_for_selector(".data-status.is-failed", timeout=6000)
        p2.wait_for_timeout(150)
        shot(p2, "v16-3-network-fallback.png")
        ctx2.close()

        # ---------- static SEO pages
        page.goto(base + "/c/products-health-sleep.html", wait_until="networkidle")
        page.locator("#matrix").scroll_into_view_if_needed()
        page.wait_for_timeout(150)
        shot(page, "v16-3-category-matrix.png")
        page.goto(base + "/guide/court.html", wait_until="networkidle")
        settle_fonts(page)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(150)
        shot(page, "v16-3-court-guide.png")

        # ---------- mobile home + simulator (chips on) + court
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                   is_mobile=True, has_touch=True, accept_downloads=True, locale="ko-KR")
        mp = mctx.new_page()
        mp.goto(base + "/index.html", wait_until="networkidle")
        settle_fonts(mp)
        shot(mp, "v16-3-home-mobile.png")
        mp.locator("#chip-chicken").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.locator("#chip-chicken").tap()
        mp.wait_for_timeout(160)
        mp.evaluate("document.getElementById('hero-demo').scrollIntoView({block: 'start'})")
        mp.wait_for_timeout(180)
        shot(mp, "v16-3-simulator-mobile.png")
        mp.evaluate("document.getElementById('court').scrollIntoView({block: 'start'})")
        mp.wait_for_timeout(200)
        shot(mp, "v16-3-court-mobile.png")
        mctx.close()
        ctx.close()
        browser.close()

    httpd.shutdown()
    return saved


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "screenshots"))
    ap.add_argument("--downloads", default=str(ROOT.parents[1] / "downloads"),
                    help="workspace downloads/ folder to mirror v16-3-*.png into (skipped if missing)")
    args = ap.parse_args()
    out = Path(args.out)
    paths = capture(out)
    for p in paths:
        print("saved", p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)
    dl = Path(args.downloads)
    if dl.is_dir():
        for p in paths:
            if p.name.startswith("v16-3-"):
                target = dl / p.name
                shutil.copyfile(p, target)
                print("mirrored", target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
