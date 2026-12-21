#!/usr/bin/env python3
"""Regenerate docs/screenshots/, downloads/v5-*.png, v6-*.png, v7-*.png, v8-* and v9-* with a headless browser.

Requirements (not needed to build the site):
    pip install playwright pillow
    python3 -m playwright install chromium

Usage:
    python3 scripts/screenshots.py

Plays a full 4-question round for SK하이닉스 with the curated answers
(Q1 deliberately wrong once so the localStorage 「복습할 오답」 queue has one item,
Q2-Q4 correct -> 3/4 summary card from real GenRank.com data), then saves it to
「내 면접 준비함」 with an interview date (D-day), one checklist item and a 1-line
memo, and captures (v9):
    docs/screenshots/v9-home-desktop.png      1280x800 (fresh home first viewport: 1-line subtitle + 6 company cards + rehearsal below)
    docs/screenshots/v9-result-desktop.png    1280x800 (result top: 「이 회사에서 확인한 GenRank 실측 요약」 3 cells)
    docs/screenshots/v9-result-mobile.png     390x844  (mobile result top with the 3-cell summary)
    docs/screenshots/v9-error-state.png       1280x800 (?company=unknown error panel)
    downloads/v9-home-desktop.png · downloads/v9-result-desktop.png · downloads/v9-result-mobile.png · downloads/v9-error-state.png
    downloads/v9-sample-review.ics          same browser-generated RFC 5545 sample as v8-sample-review.ics
and also captures (v8):
    downloads/v8-home-desktop.png          1280x800  (home 「오늘 밤 3분 리허설 코스」 + 랜덤 질문 버튼)
    downloads/v8-result-desktop.png        1280x800  (result 「면접 전날 실전 액션」: .ics · 치트시트)
    downloads/v8-result-mobile.png         390x844   (mobile result 실전 액션 + 치트시트)
    downloads/v8-cheatsheet.pdf            A4 1장   (window.print() → PDF 흑백 1장 치트시트)
    downloads/v8-sample-review.ics         RFC 5545 (브라우저에서 생성된 복습 일정 .ics)
    docs/screenshots/v8-*.png              (README v8 gallery)

(v7):
    downloads/v7-home-desktop.png          1280x800  (fresh home + revisit bar)
    downloads/v7-brand-sk-hynix.png        1280x800  (no-JS SSR brand page /c/orgs-companies/sk-hynix/)
    downloads/v7-brand-quiz.png            1280x800  (brand page auto-starting Q1)
    downloads/v7-result-desktop.png        1280 wide (full result: insight + prep)
    downloads/v7-home-mobile.png           390x844   (2-column company cards + brand-page links)
    downloads/v7-result-mobile.png         390x844   (2-line bars + AI 6곳 편차 + 4-week sparkline)
    downloads/v7-result-card-1080x1350.png 1080x1350 (saved interview card PNG)
    docs/screenshots/v7-*.png              (README v7 gallery)
    docs/screenshots/v6-*.png / v5 / legacy (still regenerated)

On Linux boxes without /etc/fonts/fonts.conf (common in slim containers),
Chromium falls back to Unifont — a pixel font. This script detects a missing
fontconfig and launches Chromium with a temporary fonts.conf pointing at
/usr/share/fonts so Noto CJK KR is rendered smoothly instead.
"""
from __future__ import annotations

import functools
import http.server
import json
import os
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
DIST = ROOT / "dist"
OUT = ROOT / "docs" / "screenshots"
DOWNLOADS = WORKSPACE / "downloads"
PROFILES_PATH = ROOT / "src" / "company_profiles.json"
STORE_KEY = "ai-interview-quiz:v5:store"
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_site as bs  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except Exception as exc:  # pragma: no cover
    print("Playwright가 필요합니다: pip install playwright && python3 -m playwright install chromium", file=sys.stderr)
    raise SystemExit(2) from exc


def browser_env() -> dict:
    env = dict(os.environ)
    try:
        has_system_conf = Path("/etc/fonts/fonts.conf").exists()
        if not has_system_conf and Path("/usr/share/fonts").is_dir():
            tmp = Path(tempfile.mkdtemp(prefix="abd-fonts-"))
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
    return env


class Quiet(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def click_choice(page, text: str) -> None:
    btns = page.locator("#quiz-choices .choice")
    for i in range(btns.count()):
        t = btns.nth(i).locator(".choice__text").inner_text().strip()
        if t == text:
            btns.nth(i).click()
            return
    raise RuntimeError(f"choice not found: {text!r}")


def main() -> int:
    snapshot = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    profiles = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))["profiles"]
    cats = {c["key"]: c for c in snapshot["categories"]}
    OUT.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("*.png"):
        old.unlink()
    for old in DOWNLOADS.glob("v6-*.png"):
        old.unlink()
    for old in DOWNLOADS.glob("v7-*.png"):
        if not old.name.startswith("v7-demo-frame-"):
            old.unlink()
    for old in DOWNLOADS.glob("v8-*"):
        old.unlink()
    for old in DOWNLOADS.glob("v9-*"):
        old.unlink()

    httpd = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=str(DIST)))
    port = httpd.server_address[1]
    base = f"http://127.0.0.1:{port}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    profile = profiles["sk-hynix"]
    brand = next(b for b in cats["orgs-companies"]["pool"] if b["name"] == profile["name"])
    rival = brand["co_top"]["name"]
    prev = brand["previous_rank"]
    rank = brand["rank"]
    if prev is None:
        trend_word = f"{rank}위 · 신규 진입"
    elif rank == prev:
        trend_word = f"{rank}위 · 지난주와 유지"
    elif rank < prev:
        trend_word = f"{rank}위 · 지난주 대비 {prev - rank}계단 상승"
    else:
        trend_word = f"{rank}위 · 지난주 대비 {rank - prev}계단 하락"
    q1_correct = profile["q1"]["choices"][profile["q1"]["answer"]]

    store_json = None

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ---- desktop 1280x800
        dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, accept_downloads=True)
        d = dctx.new_page()
        d.goto(base + "/index.html", wait_until="networkidle")
        d.wait_for_timeout(300)
        d.mouse.move(640, 8)
        d.screenshot(path=str(OUT / "v6-home-fresh-1280x800.png"))
        d.screenshot(path=str(OUT / "v7-home-1280x800.png"))
        d.screenshot(path=str(DOWNLOADS / "v7-home-desktop.png"))
        # v9: fresh home first viewport (1-line subtitle + 6 company cards + rehearsal course below)
        d.screenshot(path=str(OUT / "v9-home-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v9-home-desktop.png"))
        d.screenshot(path=str(OUT / "v8-home-top-1280x800.png"))
        d.evaluate("() => { const el = document.querySelector('#rehearsal-course'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 150, behavior: 'instant' }); }")
        d.wait_for_timeout(250)
        d.mouse.move(1268, 12)
        d.wait_for_timeout(120)
        d.screenshot(path=str(OUT / "v8-home-1280x800.png"))
        d.screenshot(path=str(DOWNLOADS / "v8-home-desktop.png"))
        d.evaluate("window.scrollTo({ top: 0, behavior: 'instant' })")
        d.wait_for_timeout(150)
        d.mouse.move(640, 8)

        d.click('button.pick[data-company-id="sk-hynix"]')
        d.wait_for_selector("#quiz-question")
        d.mouse.move(640, 8)
        d.wait_for_timeout(250)
        d.screenshot(path=str(OUT / "desktop-quiz-1280x800.png"))

        # Q1 wrong on purpose (fills the review queue), then show the red feedback
        q1_texts = d.locator("#quiz-choices .choice__text").all_inner_texts()
        q1_wrong = next(t for t in q1_texts if t != q1_correct)
        click_choice(d, q1_wrong)
        d.wait_for_timeout(250)
        d.screenshot(path=str(OUT / "desktop-quiz-feedback-1280x800.png"))
        d.screenshot(path=str(OUT / "v6-quiz-feedback-1280x800.png"))
        d.click("#btn-next")
        d.wait_for_timeout(200)
        # Q2 correct
        click_choice(d, rival)
        d.wait_for_timeout(150)
        d.click("#btn-next")
        d.wait_for_timeout(200)
        # Q3 correct
        click_choice(d, trend_word)
        d.wait_for_timeout(150)
        d.click("#btn-next")
        d.wait_for_timeout(200)
        # Q4 correct
        click_choice(d, profile["q4"]["choices"][profile["q4"]["answer"]])
        d.wait_for_timeout(200)
        d.screenshot(path=str(OUT / "desktop-quiz-q4-feedback-1280x800.png"))
        d.click("#btn-next")
        d.wait_for_selector("#result-view .scorebadge")
        d.wait_for_timeout(500)

        # fill 준비함: interview date (D-day), one checklist item, 1-line memo, then save
        d.fill("#prep-date", "2026-12-26")
        d.dispatch_event("#prep-date", "change")
        d.wait_for_timeout(200)
        d.check("#prep-chk-core")
        d.wait_for_timeout(200)
        d.fill("#prep-note", "D램·HBM에 집중하고, 종합 전자인 경쟁사와의 차별점으로 답한다")
        d.wait_for_timeout(500)
        d.click("#btn-save-prep")
        d.wait_for_timeout(2300)  # let the save toast fade before clean screenshots
        d.mouse.move(640, 8)
        d.wait_for_timeout(150)

        d.screenshot(path=str(OUT / "desktop-reveal-1280x800.png"))
        # v9: result top — 「이 회사에서 확인한 GenRank 실측 요약」 3 cells right under the score badge
        d.evaluate("() => { const el = document.querySelector('#result-view'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 12, behavior: 'instant' }); }")
        d.wait_for_timeout(250)
        d.mouse.move(640, 8)
        d.wait_for_timeout(100)
        d.screenshot(path=str(OUT / "v9-result-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v9-result-desktop.png"))
        d.screenshot(path=str(OUT / "desktop-reveal-full.png"), full_page=True)
        d.screenshot(path=str(DOWNLOADS / "v5-result-desktop.png"), full_page=True)
        d.screenshot(path=str(DOWNLOADS / "v6-result-desktop.png"), full_page=True)

        d.evaluate("() => { const el = document.querySelector('#block-insight'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 12, behavior: 'instant' }); }")
        d.wait_for_timeout(250)
        d.screenshot(path=str(OUT / "desktop-insight-1280x800.png"))
        d.screenshot(path=str(OUT / "v6-result-insight-1280x800.png"))
        d.screenshot(path=str(OUT / "v7-result-insight-1280x800.png"))
        d.screenshot(path=str(DOWNLOADS / "v7-result-desktop.png"), full_page=True)
        d.evaluate("document.querySelector('#block-next').scrollIntoView({block:'start'})")
        d.wait_for_timeout(250)
        d.screenshot(path=str(OUT / "desktop-next-1280x800.png"))
        d.evaluate("document.querySelector('#block-prep').scrollIntoView({block:'start'})")
        d.wait_for_timeout(250)
        d.screenshot(path=str(OUT / "desktop-prep-1280x800.png"))

        # ---- v8 result: 면접 전날 실전 액션 (.ics · 치트시트 복사 · 1장 인쇄)
        d.evaluate("() => { const el = document.querySelector('#block-action'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 16, behavior: 'instant' }); }")
        d.wait_for_timeout(300)
        d.mouse.move(640, 8)
        d.wait_for_timeout(120)
        d.screenshot(path=str(OUT / "v8-result-1280x800.png"))
        d.screenshot(path=str(DOWNLOADS / "v8-result-desktop.png"))
        # .ics download from the real button
        with d.expect_download(timeout=15000) as dl_ics:
            d.click("#btn-ics")
        dl_ics.value.save_as(str(DOWNLOADS / "v8-sample-review.ics"))
        dl_ics.value.save_as(str(DOWNLOADS / "v9-sample-review.ics"))
        d.wait_for_timeout(400)
        d.screenshot(path=str(OUT / "v8-result-ics-1280x800.png"))
        # print sheet: A4 PDF (1 page) + A4-sized print-media screenshot
        try:
            d.pdf(path=str(DOWNLOADS / "v8-cheatsheet.pdf"), format="A4", print_background=True)
        except Exception as e:  # pragma: no cover
            print("PDF 생성 실패(무시):", e, file=sys.stderr)
        d.emulate_media(media="print")
        d.set_viewport_size({"width": 794, "height": 1123})
        d.wait_for_timeout(250)
        d.screenshot(path=str(OUT / "v8-print-a4-794x1123.png"))
        d.set_viewport_size({"width": 1280, "height": 800})
        d.emulate_media(media="screen")
        d.wait_for_timeout(150)
        d.mouse.move(640, 8)

        with d.expect_download(timeout=15000) as dl:
            d.click("#btn-png")
        dl.value.save_as(str(OUT / "result-card-1080x1350.png"))
        dl.value.save_as(str(OUT / "v6-result-card-1080x1350.png"))
        dl.value.save_as(str(OUT / "v7-result-card-1080x1350.png"))
        dl.value.save_as(str(DOWNLOADS / "v5-result-card-1080x1350.png"))
        dl.value.save_as(str(DOWNLOADS / "v6-result-card-1080x1350.png"))
        dl.value.save_as(str(DOWNLOADS / "v7-result-card-1080x1350.png"))

        store_json = d.evaluate(f"() => localStorage.getItem('{STORE_KEY}')")

        # back home (return visit: 준비함 + 복습할 오답 + GenRank 원본 링크)
        d.click("#btn-other")
        d.wait_for_timeout(2300)  # let the toast fade out
        d.mouse.move(640, 8)
        d.wait_for_timeout(150)
        d.screenshot(path=str(OUT / "desktop-1280x800.png"))
        d.screenshot(path=str(OUT / "v6-home-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v5-home-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v6-home-desktop.png"))

        d.click("#tab-tech")
        d.wait_for_timeout(200)
        d.screenshot(path=str(OUT / "desktop-tech-1280x800.png"))
        d.click("#tab-company")
        d.wait_for_timeout(150)
        d.evaluate("document.querySelector('#topics').scrollIntoView({block:'start'})")
        d.wait_for_timeout(300)
        d.screenshot(path=str(OUT / "desktop-topics-1280x800.png"))
        d.close()

        d2 = dctx.new_page()
        d2.goto(base + "/c/services-restaurant-brands/", wait_until="networkidle")
        d2.wait_for_timeout(300)
        d2.screenshot(path=str(OUT / "desktop-category-1280x800.png"))
        dctx.close()

        # ---- v7 brand page: no-JS SSR facts + JS auto-start quiz
        nctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, java_script_enabled=False)
        nj = nctx.new_page()
        nj.goto(base + "/c/orgs-companies/sk-hynix/", wait_until="load")
        nj.wait_for_timeout(250)
        nj.mouse.move(640, 8)
        nj.screenshot(path=str(OUT / "v7-brand-sk-hynix-1280x800.png"))
        nj.screenshot(path=str(DOWNLOADS / "v7-brand-sk-hynix.png"))
        nj.screenshot(path=str(OUT / "v7-brand-sk-hynix-full.png"), full_page=True)
        nctx.close()
        bctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        bp = bctx.new_page()
        bp.goto(base + "/c/orgs-companies/sk-hynix/", wait_until="networkidle")
        bp.wait_for_selector("#quiz-question")
        bp.wait_for_timeout(250)
        bp.mouse.move(640, 8)
        bp.screenshot(path=str(OUT / "v7-brand-quiz-1280x800.png"))
        bp.screenshot(path=str(DOWNLOADS / "v7-brand-quiz.png"))
        bctx.close()

        # ---- v9: missing company error state (?company=unknown)
        ectx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        ep = ectx.new_page()
        ep.goto(base + "/index.html?company=unknown", wait_until="networkidle")
        ep.wait_for_selector("#picker-state.statepanel--error", timeout=6000)
        ep.wait_for_timeout(300)
        ep.mouse.move(640, 8)
        ep.screenshot(path=str(OUT / "v9-error-state.png"))
        ep.screenshot(path=str(DOWNLOADS / "v9-error-state.png"))
        ectx.close()

        # ---- mobile 390x844
        # dpr 2 -> docs legacy screenshots (mobile-390x844.png ...)
        # dpr 1 -> exact 390x844 v6 gallery + downloads (v6-home-mobile.png, v6-result-mobile.png)
        seed_js = "try{localStorage.setItem(%s, %s)}catch(e){}" % (json.dumps(STORE_KEY), json.dumps(store_json))
        for dpr in (2, 1):
            mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=dpr, is_mobile=True, has_touch=True)
            mctx.add_init_script(seed_js)
            m = mctx.new_page()
            m.goto(base + "/index.html", wait_until="networkidle")
            m.wait_for_timeout(400)
            if dpr == 2:
                m.screenshot(path=str(OUT / "mobile-390x844.png"))
            else:
                m.mouse.move(195, 6)
                m.wait_for_timeout(150)
                m.screenshot(path=str(OUT / "v6-home-mobile.png"))
                m.screenshot(path=str(OUT / "v7-home-mobile-390x844.png"))
                m.screenshot(path=str(DOWNLOADS / "v6-home-mobile.png"))
                m.screenshot(path=str(DOWNLOADS / "v7-home-mobile.png"))
            m.click('button.pick[data-company-id="sk-hynix"]')
            m.wait_for_selector("#quiz-question")
            m.mouse.move(195, 6)
            m.wait_for_timeout(250)
            if dpr == 2:
                m.screenshot(path=str(OUT / "mobile-quiz-390x844.png"))
            click_choice(m, q1_correct)
            m.wait_for_timeout(150)
            m.click("#btn-next")
            m.wait_for_timeout(150)
            click_choice(m, rival)
            m.wait_for_timeout(150)
            m.click("#btn-next")
            m.wait_for_timeout(150)
            click_choice(m, trend_word)
            m.wait_for_timeout(150)
            m.click("#btn-next")
            m.wait_for_timeout(150)
            click_choice(m, profile["q4"]["choices"][profile["q4"]["answer"]])
            m.wait_for_timeout(150)
            m.click("#btn-next")
            m.wait_for_selector("#result-view .scorebadge")
            m.wait_for_timeout(500)
            if dpr == 2:
                m.screenshot(path=str(OUT / "mobile-reveal-390x844.png"))
                m.screenshot(path=str(OUT / "mobile-reveal-full.png"), full_page=True)
            else:
                # v9: mobile result top with the 3-cell GenRank summary
                m.evaluate("() => { const el = document.querySelector('#result-view'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 8, behavior: 'instant' }); }")
                m.wait_for_timeout(250)
                m.mouse.move(195, 6)
                m.wait_for_timeout(100)
                m.screenshot(path=str(OUT / "v9-result-mobile.png"))
                m.screenshot(path=str(DOWNLOADS / "v9-result-mobile.png"))
                m.evaluate("() => { const el = document.querySelector('#block-insight'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 8, behavior: 'instant' }); }")
                m.wait_for_timeout(300)
                m.mouse.move(195, 6)
                m.wait_for_timeout(120)
                m.screenshot(path=str(OUT / "v6-result-mobile.png"))
                m.screenshot(path=str(OUT / "v7-result-mobile-390x844.png"))
                m.screenshot(path=str(DOWNLOADS / "v6-result-mobile.png"))
                m.screenshot(path=str(DOWNLOADS / "v7-result-mobile.png"))
                m.evaluate("() => { const el = document.querySelector('#block-action'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 8, behavior: 'instant' }); }")
                m.wait_for_timeout(300)
                m.mouse.move(195, 6)
                m.wait_for_timeout(120)
                m.screenshot(path=str(OUT / "v8-result-mobile-390x844.png"))
                m.screenshot(path=str(DOWNLOADS / "v8-result-mobile.png"))
                m.evaluate("() => { const el = document.querySelector('#result-view'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 12, behavior: 'instant' }); }")
                m.wait_for_timeout(300)
                m.screenshot(path=str(OUT / "v6-result-mobile-top.png"))
            m.close()
            mctx.close()

        m2ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        m2 = m2ctx.new_page()
        m2.goto(base + "/c/services-restaurant-brands/", wait_until="networkidle")
        m2.wait_for_timeout(300)
        m2.screenshot(path=str(OUT / "mobile-category-390x844.png"))
        m2.close()
        m2ctx.close()
        browser.close()
    httpd.shutdown()

    for f in sorted(OUT.glob("*.png")):
        print(f"wrote docs/screenshots/{f.name} ({f.stat().st_size // 1024} KB)")
    for name in ("v6-home-desktop.png", "v6-home-mobile.png", "v6-result-desktop.png", "v6-result-mobile.png",
                 "v6-result-card-1080x1350.png", "v7-home-desktop.png", "v7-brand-sk-hynix.png",
                 "v7-brand-quiz.png", "v7-result-desktop.png", "v7-home-mobile.png", "v7-result-mobile.png",
                 "v7-result-card-1080x1350.png", "v8-home-desktop.png", "v8-result-desktop.png",
                 "v8-result-mobile.png", "v8-cheatsheet.pdf", "v8-sample-review.ics",
                 "v9-home-desktop.png", "v9-result-desktop.png", "v9-result-mobile.png",
                 "v9-error-state.png", "v9-sample-review.ics"):
        f = DOWNLOADS / name
        print(f"wrote downloads/{name} ({f.stat().st_size // 1024} KB)" if f.exists() else f"MISSING downloads/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
