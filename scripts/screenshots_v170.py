#!/usr/bin/env python3
"""v17.0.1 대형 앱 UX screen captures for 「반씩 살기」 into docs/screenshots/v17-*.png (+ downloads/ mirror).

Usage:
    python3 scripts/screenshots_v170.py [--out docs/screenshots] [--downloads ../../downloads]

Captures:
  v17-home-mobile.png        390x844  첫 화면 — 2줄 헤드라인 + 실측 숫자 카드(GenRank 원본 링크) + 484조합 훅 + 미니 침범 미리보기 + Sticky CTA + 하단 탭바
  v17-quiz-mobile.png        390x844  합의 탭 설문 — 진행률 바(1 / 8) + 큰 선택 카드 4개(2번 선택됨) + 이전/다음 CTA
  v17-simulator-mobile.png   390x844  침범 탭 — 도면 카드 + 2열 칩 3개(스탠드·청소기·치킨) + 점수 55
  v17-swipe-mobile.png       390x844  침범 탭 — 4방향 빠른 선택(절대 안 돼 ×3 → 69, 테이프 ×3)
  v17-result-mobile.png      390x844  합의 탭 결과 — 인스타 피드식 요약 카드 + 캐러셀 탭/점 + 합의서 PNG 저장 CTA
  v17-carousel-mobile.png    390x844  결과 캐러셀 2번 슬라이드(단순 평균 vs 실측 가중 w — 484조합 역전 문장 + w 원본 링크)
  v17-verdict-mobile.png     390x844  판결 탭 — 수면 소음·조명 사건 판결(r 23.9)
  v17-revisit-mobile.png     390x844  재방문 — 지난 방문 대비 변화 배너 + 저장된 침범 선택
  v17-home-desktop.png       1280x800 첫 화면(상단 탭 + 중앙 앱 컨테이너, 겹침 없는 흐름 CTA)
  v17-result-nextsteps.png   1280x800 결과 캐러셀 1번 슬라이드(요약 3줄 + 다음 행동 3단계 + 단톡방 문구 복사 완료)
  v17-derived-desktop.png    1280x800 홈 #derived 절(실제 역전 예 + 65,535 조합 검산 + r·w 교차 표)
  v17-exported-contract.png  합의서 PNG 다운로드 (1080x1718, 문서 번호 제 v17.0.1-20261220-42호)
  v17-verdict-receipt.png    판결 영수증 PNG 다운로드 (1080x1350)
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
        page.wait_for_timeout(240)

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ---------- desktop first screen (1280x800)
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True, locale="ko-KR",
                                  permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        page.goto(base + "/index.html", wait_until="networkidle")
        settle(page)
        page.evaluate(SCROLL_JS, 0)
        page.wait_for_timeout(120)
        shot(page, "v17-home-desktop.png")

        # #derived section — reversal example + 65,535 corpus check + r/w cross table
        der_y = page.evaluate(DOC_Y_JS, "#derived")
        page.evaluate(SCROLL_JS, max(0, der_y - 16))
        page.wait_for_timeout(220)
        shot(page, "v17-derived-desktop.png")

        # result carousel slide 1 (요약·다음 행동) — copy-chat feedback + weekly .ics row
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
        shot(page, "v17-result-nextsteps.png")

        # exported 합의서 PNG (1080x1718) — document number 제 v17.0.1-20261220-42호
        page.locator("#save-png").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        with page.expect_download(timeout=8000) as dl:
            page.click("#save-png")
        contract_path = out_dir / "v17-exported-contract.png"
        dl.value.save_as(str(contract_path))
        saved.append(contract_path)
        page.wait_for_timeout(200)

        # verdict receipt PNG (1080x1350) via the real #court button (수면 소음·조명, 나(A), 합의 전 → 높음 r 23.9)
        page.goto(base + "/index.html#court", wait_until="networkidle")
        page.wait_for_timeout(250)
        page.click("#court-case-sleep")
        page.wait_for_timeout(180)
        page.locator("#court-save").scroll_into_view_if_needed()
        page.wait_for_timeout(120)
        with page.expect_download(timeout=8000) as dl:
            page.click("#court-save")
        receipt_path = out_dir / "v17-verdict-receipt.png"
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
        shot(mp, "v17-home-mobile.png")

        # quiz (합의 탭): progress bar 1 / 8 + 4 big option cards, option 2 selected
        mp.click("#start-btn")
        mp.wait_for_selector(".quiz", timeout=5000)
        settle(mp)
        mp.locator(".quiz .opt").nth(1).tap()
        mp.wait_for_timeout(220)
        mp.evaluate(SCROLL_JS, 0)
        mp.wait_for_timeout(120)
        shot(mp, "v17-quiz-mobile.png")

        # simulator (침범 탭): default stand + vacuum + tap chicken → 3 chips, score 55
        mp.goto("about:blank")
        mp.goto(base + "/index.html#simulator", wait_until="networkidle")
        mp.wait_for_selector("#hero-plan svg", timeout=6000)
        settle(mp)
        mp.locator("#chip-chicken").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.locator("#chip-chicken").tap()
        mp.wait_for_timeout(220)
        sim_y = mp.evaluate(DOC_Y_JS, "#hero-demo")
        mp.evaluate(SCROLL_JS, max(0, sim_y - 4))
        mp.wait_for_timeout(220)
        shot(mp, "v17-simulator-mobile.png")

        # 4-direction quick select: reset → ↑ 절대 안 돼 ×3 on 새벽 2시 치킨 → 69, tape ×3
        mp.locator("#quick-reset").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.locator("#quick-reset").tap()
        mp.wait_for_timeout(150)
        mp.locator("#quick-up").tap()
        mp.wait_for_timeout(220)
        quick_y = mp.evaluate(DOC_Y_JS, "#quick")
        mp.evaluate(SCROLL_JS, max(0, quick_y - 360))
        mp.wait_for_timeout(220)
        shot(mp, "v17-swipe-mobile.png")

        # result (합의 탭): summary card + carousel tabs + sticky save CTA
        mp.goto("about:blank")
        mp.goto(base + "/index.html#demo=owl", wait_until="networkidle")
        mp.wait_for_selector("#result-view", timeout=6000)
        mp.wait_for_selector(".cand", timeout=6000)
        settle(mp)
        mp.evaluate(SCROLL_JS, 0)
        mp.wait_for_timeout(220)
        shot(mp, "v17-result-mobile.png")

        # carousel slide 2 (단순 평균 vs 실측 가중): tap the 2nd carousel tab
        mp.locator("#car-tab-1").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.locator("#car-tab-1").tap()
        mp.wait_for_timeout(700)
        mp.evaluate(SCROLL_JS, 0)
        mp.wait_for_timeout(120)
        car_y = mp.evaluate(DOC_Y_JS, "#result-carousel")
        mp.evaluate(SCROLL_JS, max(0, car_y - 170))
        mp.wait_for_timeout(220)
        shot(mp, "v17-carousel-mobile.png")

        # verdict (판결 탭): 수면 소음·조명 (r 23.9)
        mp.goto("about:blank")
        mp.goto(base + "/index.html#court", wait_until="networkidle")
        mp.wait_for_selector("#court-verdict", timeout=6000)
        settle(mp)
        mp.locator("#court-case-sleep").scroll_into_view_if_needed()
        mp.wait_for_timeout(120)
        mp.locator("#court-case-sleep").tap()
        mp.wait_for_timeout(300)
        court_y = mp.evaluate(DOC_Y_JS, "#court-verdict")
        mp.evaluate(SCROLL_JS, max(0, court_y - 64))
        mp.wait_for_timeout(220)
        shot(mp, "v17-verdict-mobile.png")

        # revisit: seed last-visit record (banssik.v16.last) + restored simulator state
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
        mp.wait_for_timeout(220)
        shot(mp, "v17-revisit-mobile.png")

        mctx.close()
        browser.close()

    httpd.shutdown()
    return saved


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "screenshots"))
    ap.add_argument("--downloads", default=str(ROOT.parents[1] / "downloads"),
                    help="workspace downloads/ folder to mirror v17-*.png into (skipped if missing)")
    args = ap.parse_args()
    out = Path(args.out)
    paths = capture(out)
    for p in paths:
        print("saved", p.relative_to(ROOT) if p.is_relative_to(ROOT) else p)
    dl = Path(args.downloads)
    if dl.is_dir():
        for p in paths:
            if p.name.startswith("v17-"):
                target = dl / p.name
                shutil.copyfile(p, target)
                print("mirrored", target)
    return 0


if __name__ == "__main__":
    sys.exit(main())
