#!/usr/bin/env python3
"""v16.7 screen captures for 「반씩 살기」 into docs/screenshots/v16-7-*.png (+ downloads/ mirror).

Usage:
    python3 scripts/screenshots_v167.py [--out docs/screenshots] [--downloads ../../downloads]

Captures:
  v16-7-home-desktop.png          1280x800 first screen — knock door + 6-category measured-r strip (left), simulator 51 + derived compare line (right)
  v16-7-derived-desktop.png       1280x800 #derived section — cross-derived r → w table + unweighted vs weighted compare + 4^8 corpus check
  v16-7-result-nextsteps.png      1280x800 result — 다음 행동 3단계 + 단톡방 문구 복사 feedback + 주간 재점검 리마인더 .ics button
  v16-7-exported-contract.png     downloaded 합의서 PNG (1080x1718, doc no. 제 v16.7-20261220-42호)
  v16-7-verdict-receipt.png       downloaded 판결 영수증 PNG (1080x1350)
  v16-7-home-mobile.png           390x844 mobile first screen — knock card + 6-category strip + start button inside 844px
  v16-7-simulator-3chips.png      390x844 mobile — 3 intrusion chips on (스탠드·청소기·치킨): score 55 + derived compare line
  v16-7-swipe-mobile.png          390x844 mobile — 4-direction quick select after 절대 안 돼 ×3 on 새벽 2시 치킨 (score 69)
  v16-7-result-weekly-mobile.png  390x844 mobile result — #next-steps with 단톡방 문구 복사 + 주간 재점검 리마인더 .ics button
  v16-7-revisit-mobile.png        390x844 mobile home with last-visit record seeded — 지난 방문 대비 delta line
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

DOC_Y_JS = "(sel) => { const e = document.querySelector(sel); return e ? e.getBoundingClientRect().top + window.scrollY : null; }"
SCROLL_JS = "(y) => { document.documentElement.style.scrollBehavior = 'auto'; window.scrollTo(0, y); }"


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

    def settle(page):
        try:
            page.evaluate("document.fonts && document.fonts.ready ? document.fonts.ready.then(() => true) : true")
        except Exception:
            pass
        page.wait_for_timeout(220)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ---------- desktop first screen (1280x800) — door closed, default 51
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True, locale="ko-KR",
                                   permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        page.goto(base + "/index.html", wait_until="networkidle")
        settle(page)
        page.evaluate(SCROLL_JS, 0)
        page.wait_for_timeout(120)
        shot(page, "v16-7-home-desktop.png")

        # #derived section — cross-derived r/w table + unweighted vs weighted compare + corpus check
        der_y = page.evaluate(DOC_Y_JS, "#derived")
        page.evaluate(SCROLL_JS, max(0, der_y - 16))
        page.wait_for_timeout(220)
        shot(page, "v16-7-derived-desktop.png")

        # result view: derived compare + 다음 행동 3단계 + 단톡방 문구 복사 + 주간 재점검 리마인더 .ics
        page.goto(base + "/index.html#demo=owl", wait_until="networkidle")
        page.wait_for_selector("#result-view", timeout=6000)
        page.wait_for_selector("#next-steps", timeout=4000)
        settle(page)
        ns_y = page.evaluate(DOC_Y_JS, "#next-steps")
        page.evaluate(SCROLL_JS, max(0, ns_y - 420))
        page.wait_for_timeout(200)
        page.click("#copy-chat-result")
        page.wait_for_selector("#copy-chat-msg.ok", timeout=4000)
        page.wait_for_timeout(150)
        shot(page, "v16-7-result-nextsteps.png")
        page.locator("#save-png").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        with page.expect_download(timeout=8000) as dl:
            page.click("#save-png")
        contract_path = out_dir / "v16-7-exported-contract.png"
        dl.value.save_as(str(contract_path))
        saved.append(contract_path)
        page.wait_for_timeout(200)

        # verdict receipt PNG via the real #court button (수면 소음·조명, 나(A), 합의 전 → 높음 r 23.9)
        page.goto(base + "/index.html#court", wait_until="networkidle")
        page.wait_for_timeout(250)
        page.click("#court-case-sleep")
        page.wait_for_timeout(180)
        page.locator("#court-save").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        with page.expect_download(timeout=8000) as dl:
            page.click("#court-save")
        receipt_path = out_dir / "v16-7-verdict-receipt.png"
        dl.value.save_as(str(receipt_path))
        saved.append(receipt_path)
        page.wait_for_timeout(200)
        ctx.close()

        # ---------- mobile 390x844
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                   is_mobile=True, has_touch=True, accept_downloads=True, locale="ko-KR")
        mp = mctx.new_page()
        mp.goto(base + "/index.html", wait_until="networkidle")
        settle(mp)
        mp.evaluate(SCROLL_JS, 0)
        mp.wait_for_timeout(120)
        shot(mp, "v16-7-home-mobile.png")

        # simulator: default stand + vacuum + tap chicken → 3 chips on, tape ×3, score 55
        mp.locator("#chip-chicken").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.locator("#chip-chicken").tap()
        mp.wait_for_timeout(200)
        plan_y = mp.evaluate(DOC_Y_JS, "#hero-plan")
        mp.evaluate(SCROLL_JS, max(0, plan_y - 18))
        mp.wait_for_timeout(200)
        shot(mp, "v16-7-simulator-3chips.png")

        # 4-direction quick card: reset → tap ↑ 절대 안 돼 ×3 on 새벽 2시 치킨 → 69, warning on
        mp.locator("#quick-reset").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.locator("#quick-reset").tap()
        mp.wait_for_timeout(150)
        mp.locator("#quick-up").tap()
        mp.wait_for_timeout(200)
        quick_y = mp.evaluate(DOC_Y_JS, "#quick")
        mp.evaluate(SCROLL_JS, max(0, quick_y - 424))
        mp.wait_for_timeout(220)
        shot(mp, "v16-7-swipe-mobile.png")

        # mobile result: #next-steps with 단톡방 문구 복사 + 주간 재점검 리마인더 .ics button
        mp.goto("about:blank")
        mp.goto(base + "/index.html#demo=owl", wait_until="networkidle")
        mp.wait_for_selector("#result-view", timeout=6000)
        mp.wait_for_selector("#next-steps", timeout=4000)
        settle(mp)
        mp.locator("#save-ics-weekly").scroll_into_view_if_needed()
        mp.wait_for_timeout(200)
        ns_y = mp.evaluate(DOC_Y_JS, "#next-steps")
        mp.evaluate(SCROLL_JS, max(0, ns_y - 120))
        mp.wait_for_timeout(220)
        shot(mp, "v16-7-result-weekly-mobile.png")

        # revisit: seed the last-visit record (banssik.v16.last) + a restored simulator state
        mp.evaluate("""() => {
          localStorage.setItem('banssik.v16.last', JSON.stringify({
            v: 1, simScore: 45, simTop: ['수면'], simDate: '2026-12-29T01:00:00.000Z', simWeek: '2026-12-20'
          }));
          localStorage.setItem('banssik.v16.sim', JSON.stringify({
            v: 1, fx: { stand: 1, vacuum: 1, chicken: 1 }, quick: {}, ts: '2026-12-29T01:00:00.000Z'
          }));
        }""")
        mp.goto("about:blank")
        mp.goto(base + "/index.html", wait_until="networkidle")
        settle(mp)
        mp.evaluate(SCROLL_JS, 0)
        mp.wait_for_timeout(200)
        shot(mp, "v16-7-revisit-mobile.png")

        mctx.close()
        browser.close()

    httpd.shutdown()
    return saved


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "screenshots"))
    ap.add_argument("--downloads", default=str(ROOT.parents[1] / "downloads"),
                    help="workspace downloads/ folder to mirror v16-7-*.png into (skipped if missing)")
    args = ap.parse_args()
    out = Path(args.out)
    paths = capture(out)
    for p in paths:
        print("saved", p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)
    dl = Path(args.downloads)
    if dl.is_dir():
        for p in paths:
            if p.name.startswith("v16-7-"):
                target = dl / p.name
                shutil.copyfile(p, target)
                print("mirrored", target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
