#!/usr/bin/env python3
"""Real screen captures for 「반씩 살기」 v18.0.1 (5 required) into docs/screenshots/ and downloads/.

Usage:
    python3 scripts/screenshots_v180.py [--out docs/screenshots] [--downloads ../../downloads]

Captures:
  v18-home-swipe-mobile.png    390×844 first screen — fullscreen swipe deck card 1 / 8 (새벽 1시 형광등, 켜 둘까요?)
  v18-swipe-drag-mobile.png    390×844 mid-drag — card tilt + live red 「선 넘음」 stamp (pointer held, not released)
  v18-result-bill-mobile.png   390×844 after 8 cards — 한 학기 방 규칙 청구서 (stats · TOP 3 · 합의 1순위)
  v18-error-state-mobile.png   390×844 상태 sheet — API 오류 state UI with [다시 불러오기] + [마지막 정상 스냅샷으로 복구]
  v18-home-desktop.png         1280×800 desktop first screen
"""
from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from screenshots_v16 import browser_env, serve  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "screenshots"))
    ap.add_argument("--downloads", default=str(ROOT.parents[1] / "downloads"))
    args = ap.parse_args()
    out_dir = Path(args.out)
    dl_dir = Path(args.downloads)
    out_dir.mkdir(parents=True, exist_ok=True)
    dl_dir.mkdir(parents=True, exist_ok=True)

    from playwright.sync_api import sync_playwright

    httpd, port = serve(DIST)
    base = f"http://127.0.0.1:{port}"
    saved: list[str] = []
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ---------- mobile 390×844
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                   locale="ko-KR", device_scale_factor=1)
        mp = mctx.new_page()
        mp.goto("about:blank")
        mp.goto(base + "/index.html", wait_until="networkidle")
        mp.wait_for_timeout(450)
        p1 = out_dir / "v18-home-swipe-mobile.png"
        mp.screenshot(path=str(p1))
        saved.append(p1.name)

        # mid-drag: hold the pointer 64px to the left → tilt + live red stamp
        box = mp.locator("#deck-card").bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        mp.mouse.move(cx, cy)
        mp.mouse.down()
        mp.mouse.move(cx - 62, cy, steps=10)
        mp.wait_for_timeout(120)
        p2 = out_dir / "v18-swipe-drag-mobile.png"
        mp.screenshot(path=str(p2))
        saved.append(p2.name)
        mp.mouse.move(cx, cy, steps=6)  # move back under the threshold and release (no answer recorded)
        mp.mouse.up()
        mp.wait_for_timeout(200)

        # 8 swipes → answers [선 넘음, 괜찮아, 선 넘음, 괜찮아, 선 넘음, 괜찮아, 선 넘음, 괜찮아]
        for i in range(8):
            mp.locator("#swipe-no" if i % 2 == 0 else "#swipe-yes").click()
            mp.wait_for_timeout(300)
        mp.wait_for_timeout(450)
        mp.evaluate("window.scrollTo(0, 0)")
        mp.wait_for_timeout(150)
        p3 = out_dir / "v18-result-bill-mobile.png"
        mp.screenshot(path=str(p3))
        saved.append(p3.name)

        # error state UI: 상태 → API 오류 상태
        mp.goto("about:blank")
        mp.goto(base + "/index.html", wait_until="networkidle")
        mp.wait_for_timeout(350)
        mp.locator("#status-btn").click()
        mp.wait_for_timeout(180)
        mp.locator("#state-btn-error").click()
        mp.wait_for_timeout(220)
        p4 = out_dir / "v18-error-state-mobile.png"
        mp.screenshot(path=str(p4))
        saved.append(p4.name)
        mctx.close()

        # ---------- desktop 1280×800
        dctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", device_scale_factor=1)
        dp = dctx.new_page()
        dp.goto("about:blank")
        dp.goto(base + "/index.html", wait_until="networkidle")
        dp.wait_for_timeout(450)
        p5 = out_dir / "v18-home-desktop.png"
        dp.screenshot(path=str(p5))
        saved.append(p5.name)
        dctx.close()
        browser.close()
    httpd.shutdown()

    for name in saved:
        shutil.copyfile(out_dir / name, dl_dir / name)
    print(f"saved {len(saved)} v18 captures → {out_dir} (+ downloads mirror {dl_dir}): " + ", ".join(saved))
    return 0


if __name__ == "__main__":
    sys.exit(main())
