#!/usr/bin/env python3
"""Regenerate the v12 screenshots for 「면접 패스 — 3분 기업 훈련 & 1분 답변 조립기」.

Requirements (not needed to build the site):
    pip install playwright pillow
    python3 -m playwright install chromium

Usage:
    python3 scripts/screenshots.py

Plays the full v11 flow for SK하이닉스 on the locally served dist/:
    home -> 1턴 경쟁사 차별화(일부러 오답 → 실제 co_top 공개) -> 2턴 핵심 사실 체크(Q1 정답 + GenRank 실측 근거 3칸)
    -> 3턴 실전 질문 답변(Q4 정답) -> 내 면접 피드백 리포트 (면접 준비도 67% · 2/3 완료)
    -> 피드백 카드 PNG(1080×1350) · .ics 저장 · 심화 50문제+ 12문항 → 최종 모의면접 피드백

Writes:
    docs/screenshots/v12-home-desktop.png          1280x800 (ticket-stub home + lock badges)
    docs/screenshots/v12-home-mobile.png           390x844
    docs/screenshots/v12-turn1-desktop.png         1280x800
    docs/screenshots/v12-turn2-evidence-desktop.png 1280x800 (핵심 사업 + GenRank 실측 근거 3칸)
    docs/screenshots/v12-result-desktop.png        1280x800 (면접 패스 + 경쟁사 묶임 지수 61.9%)
    docs/screenshots/v12-result-mobile.png         390x844  (모바일 면접 패스 상단 + sticky pill)
    docs/screenshots/v12-pass-mobile.png           390x844  (모바일 1분 답변 조립기)
    docs/screenshots/v12-answer-builder-mobile.png 390x844  (모바일 완성된 3문장 초안)
    docs/screenshots/v12-card-1080x1350.png        1080x1350 (수험표형 면접 패스 PNG 저장본)
    docs/screenshots/v12-drill50-question-mobile.png 390x844 (심화 50문제+ 문항 화면)
    docs/screenshots/v12-drill50-feedback-mobile.png 390x844 (심화 50문제+ 최종 피드백)
    docs/screenshots/v12-error-state.png           1280x800 (?company=unknown)
    docs/screenshots/v12-brand-sk-hynix-noscript.png 1280x800 (브랜드 페이지 no-JS SSR)
    downloads/v12-home-desktop.png · v12-home-mobile.png · v12-result-desktop.png
    downloads/v12-result-mobile.png · v12-pass-mobile.png · v12-card-1080x1350.png
    downloads/v12-drill50-feedback-mobile.png · v12-error-state.png · v12-sample-review.ics

On Linux boxes without /etc/fonts/fonts.conf, Chromium falls back to Unifont — a
pixel font. browser_env() points fontconfig at /usr/share/fonts so Noto CJK KR is
rendered smoothly instead.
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
    # Local Chromium may lack libnspr4/libX.* — use bundled copies when present.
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


def click_choice(page, text: str) -> None:
    btns = page.locator("#quiz-choices .choice")
    for i in range(btns.count()):
        t = btns.nth(i).locator(".choice__text").inner_text().strip()
        if t == text:
            btns.nth(i).click()
            return
    raise RuntimeError(f"choice not found: {text!r}")


def click_wrong_quiz(page, correct_text: str) -> None:
    btns = page.locator("#quiz-choices .choice")
    for i in range(btns.count()):
        t = btns.nth(i).locator(".choice__text").inner_text().strip()
        if t != correct_text:
            btns.nth(i).click()
            return
    raise RuntimeError("no wrong choice found")


def click_choice_containing(page, selector: str, needle: str) -> None:
    btns = page.locator(selector + " .choice")
    for i in range(btns.count()):
        t = btns.nth(i).locator(".choice__text").inner_text().strip()
        if needle in t:
            btns.nth(i).click()
            return
    raise RuntimeError(f"choice not containing {needle!r}")


def click_drill_page(page, index: int, brand_name: str) -> None:
    """Answer the current drill question — mostly right, every 3rd wrong (deterministic showcase)."""
    correct = page.evaluate("""(brandName) => {
      const payload = JSON.parse(document.getElementById('abd-page-data').textContent);
      const c = payload.categories[0];
      const b = c.pool.find(x => x.name === brandName);
      const prof = Object.values(payload.profiles).find(p => p.name === brandName) || null;
      const d = window.__abd.buildDrill(c, b, prof);
      const qt = document.getElementById('drill-question').textContent.trim();
      const q = d.questions.find(x => x.question.trim() === qt);
      return q ? q.choices.find(x => x.correct).text : null;
    }""", brand_name)
    btns = page.locator("#drill-choices .choice")
    texts = [btns.nth(i).locator(".choice__text").inner_text().strip() for i in range(btns.count())]
    want = correct if (index % 3 != 2) else next((t for t in texts if t != correct), texts[0])
    for i, t in enumerate(texts):
        if t == want:
            btns.nth(i).click()
            return
    btns.first.click()


def main() -> int:
    snapshot = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    profiles = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))["profiles"]
    cats = {c["key"]: c for c in snapshot["categories"]}
    OUT.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("v12-*.png"):
        old.unlink()
    for old in DOWNLOADS.glob("v12-*"):
        if old.is_file():
            old.unlink()

    httpd = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=str(DIST)))
    port = httpd.server_address[1]
    base = f"http://127.0.0.1:{port}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    profile = profiles["sk-hynix"]
    brand = next(b for b in cats["orgs-companies"]["pool"] if b["name"] == profile["name"])
    rival = brand["co_top"]["name"]
    q1_correct = profile["q1"]["choices"][profile["q1"]["answer"]]
    q4_correct = profile["q4"]["choices"][profile["q4"]["answer"]]

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ================= desktop 1280x800 =================
        dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, accept_downloads=True)
        d = dctx.new_page()
        d.goto(base + "/index.html", wait_until="networkidle")
        d.wait_for_timeout(350)
        d.mouse.move(1270, 6)
        d.wait_for_timeout(120)
        d.screenshot(path=str(OUT / "v12-home-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v12-home-desktop.png"))

        d.click('button.pick[data-company-id="sk-hynix"]')
        d.wait_for_selector("#quiz-question")
        d.wait_for_timeout(250)
        d.mouse.move(1270, 6)
        d.screenshot(path=str(OUT / "v12-turn1-desktop.png"))

        # Turn 1 — wrong on purpose → real co_top as 경쟁사 차별화 답변 포인트 (Samsung Electronics, 39건)
        click_wrong_quiz(d, rival)
        d.wait_for_timeout(250)
        d.screenshot(path=str(OUT / "v12-turn1-feedback-desktop.png"))
        d.click("#btn-next")
        d.wait_for_selector("#quiz-question")
        d.wait_for_timeout(200)

        # Turn 2 — profile Q1 correct → 핵심 사업 explanation + GenRank 실측 근거 3칸
        click_choice(d, q1_correct)
        d.wait_for_selector("#feedback-evidence")
        d.wait_for_timeout(300)
        d.evaluate("() => { const el = document.querySelector('#quiz-asker'); window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 14), behavior: 'instant' }); }")
        d.wait_for_timeout(250)
        d.mouse.move(1270, 6)
        d.wait_for_timeout(100)
        d.screenshot(path=str(OUT / "v12-turn2-evidence-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v12-turn2-evidence-desktop.png"))

        d.click("#btn-next")
        d.wait_for_selector("#quiz-question")
        d.wait_for_timeout(200)
        # Turn 3 — correct profile Q4
        click_choice(d, q4_correct)
        d.wait_for_timeout(200)
        d.screenshot(path=str(OUT / "v12-turn3-feedback-desktop.png"))
        d.click("#btn-next")
        d.wait_for_selector("#receipt-card")
        d.wait_for_timeout(400)

        # save into localStorage 준비함: date + 1 checklist + memo
        d.fill("#prep-date", "2026-12-26")
        d.dispatch_event("#prep-date", "change")
        d.wait_for_timeout(180)
        d.check("#prep-chk-core")
        d.wait_for_timeout(180)
        d.fill("#prep-note", "D램·HBM에 집중하고, 종합 전자인 경쟁사와의 차별점으로 답한다")
        d.wait_for_timeout(420)
        d.click("#btn-save-prep")
        d.wait_for_timeout(2300)  # let the toast fade
        d.evaluate("() => { const el = document.querySelector('#result-view'); window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 8), behavior: 'instant' }); }")
        d.wait_for_timeout(250)
        d.mouse.move(1270, 6)
        d.wait_for_timeout(100)
        d.screenshot(path=str(OUT / "v12-result-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v12-result-desktop.png"))

        with d.expect_download(timeout=15000) as dl_png:
            d.click("#btn-png")
        dl_png.value.save_as(str(OUT / "v12-card-1080x1350.png"))
        dl_png.value.save_as(str(DOWNLOADS / "v12-card-1080x1350.png"))
        with d.expect_download(timeout=15000) as dl_ics:
            d.click("#btn-ics")
        dl_ics.value.save_as(str(DOWNLOADS / "v12-sample-review.ics"))
        d.wait_for_timeout(300)

        # Drill 50+ desktop: answer 14 (mix of right/wrong), then open feedback
        d.evaluate("() => { const el = document.querySelector('#receipt-actions-sub'); window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 300), behavior: 'instant' }); }")
        d.wait_for_timeout(150)
        d.click("#btn-drill")
        d.wait_for_selector("#drill-question")
        d.wait_for_timeout(200)
        for k in range(14):
            click_drill_page(d, k, "SK하이닉스")
            d.click("#drill-next")
            d.wait_for_timeout(25)
        d.click("#btn-drill-feedback")
        d.wait_for_selector("#drill-feedback-view")
        d.wait_for_timeout(300)
        d.mouse.move(1270, 6)
        d.screenshot(path=str(OUT / "v12-drill50-feedback-desktop.png"))

        d.close()
        dctx.close()

        # ================= error state + no-JS brand SSR =================
        ectx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        ep = ectx.new_page()
        ep.goto(base + "/index.html?company=unknown", wait_until="networkidle")
        ep.wait_for_selector("#picker-state.statepanel--error", timeout=6000)
        ep.wait_for_timeout(300)
        ep.mouse.move(1270, 6)
        ep.screenshot(path=str(OUT / "v12-error-state.png"))
        ep.screenshot(path=str(DOWNLOADS / "v12-error-state.png"))
        ectx.close()

        nctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, java_script_enabled=False)
        nj = nctx.new_page()
        nj.goto(base + "/c/orgs-companies/sk-hynix/", wait_until="load")
        nj.wait_for_timeout(250)
        nj.mouse.move(1270, 6)
        nj.screenshot(path=str(OUT / "v12-brand-sk-hynix-noscript.png"))
        nctx.close()

        # ================= mobile 390x844 =================
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, accept_downloads=True)
        m = mctx.new_page()
        m.goto(base + "/index.html", wait_until="networkidle")
        m.wait_for_timeout(350)
        m.mouse.move(388, 4)
        m.wait_for_timeout(120)
        m.screenshot(path=str(OUT / "v12-home-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v12-home-mobile.png"))

        m.click('button.pick[data-company-id="sk-hynix"]')
        m.wait_for_selector("#quiz-question")
        m.wait_for_timeout(200)
        click_wrong_quiz(m, rival)
        m.wait_for_timeout(200)
        m.screenshot(path=str(OUT / "v12-turn1-feedback-mobile.png"))
        m.click("#btn-next")
        m.wait_for_selector("#quiz-question")
        click_choice(m, q1_correct)
        m.wait_for_selector("#feedback-evidence")
        m.wait_for_timeout(250)
        m.evaluate("() => { const el = document.querySelector('#quiz-asker'); window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 8), behavior: 'instant' }); }")
        m.wait_for_timeout(200)
        m.mouse.move(388, 4)
        m.screenshot(path=str(OUT / "v12-turn2-evidence-mobile.png"))
        m.click("#btn-next")
        m.wait_for_selector("#quiz-question")
        click_choice(m, q4_correct)
        m.wait_for_timeout(200)
        m.click("#btn-next")
        m.wait_for_selector("#receipt-card")
        m.wait_for_timeout(400)
        m.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
        m.wait_for_timeout(200)
        m.mouse.move(388, 4)
        m.screenshot(path=str(OUT / "v12-result-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v12-result-mobile.png"))
        # v12: scroll to the 1분 답변 조립기 (pass + chip builder) on mobile
        m.evaluate("() => { const el = document.querySelector('#answer-builder'); window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 14), behavior: 'instant' }); }")
        m.wait_for_timeout(220)
        m.mouse.move(388, 4)
        m.screenshot(path=str(OUT / "v12-pass-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v12-pass-mobile.png"))
        m.evaluate("() => { const el = document.querySelector('#answer-draft'); window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 190), behavior: 'instant' }); }")
        m.wait_for_timeout(220)
        m.mouse.move(388, 4)
        m.screenshot(path=str(OUT / "v12-answer-builder-mobile.png"))

        # Drill 50+ mobile: answer 12, capture question + feedback
        m.evaluate("() => { const el = document.querySelector('#btn-drill'); el.scrollIntoView({ block: 'center' }); }")
        m.wait_for_timeout(200)
        m.click("#btn-drill")
        m.wait_for_selector("#drill-question")
        m.wait_for_timeout(200)
        m.mouse.move(388, 4)
        m.screenshot(path=str(OUT / "v12-drill50-question-mobile.png"))
        for k in range(12):
            click_drill_page(m, k, "SK하이닉스")
            m.click("#drill-next")
            m.wait_for_timeout(25)
        m.click("#btn-drill-feedback")
        m.wait_for_selector("#drill-feedback-view")
        m.wait_for_timeout(350)
        m.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
        m.wait_for_timeout(200)
        m.mouse.move(388, 4)
        m.screenshot(path=str(OUT / "v12-drill50-feedback-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v12-drill50-feedback-mobile.png"))
        # feedback scrolled to topics + analysis (mobile second screen)
        m.evaluate("() => { const el = document.querySelector('#drill-topic-bars'); window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - 60), behavior: 'instant' }); }")
        m.wait_for_timeout(200)
        m.screenshot(path=str(OUT / "v12-drill50-feedback-mobile-detail.png"))
        m.close()
        mctx.close()
        browser.close()
    httpd.shutdown()

    want = [
        "v12-home-desktop.png", "v12-home-mobile.png", "v12-turn1-desktop.png",
        "v12-turn2-evidence-desktop.png", "v12-result-desktop.png", "v12-result-mobile.png",
        "v12-pass-mobile.png", "v12-answer-builder-mobile.png",
        "v12-card-1080x1350.png", "v12-drill50-question-mobile.png",
        "v12-drill50-feedback-mobile.png", "v12-drill50-feedback-desktop.png",
        "v12-error-state.png", "v12-brand-sk-hynix-noscript.png",
    ]
    for name in want:
        f = OUT / name
        print(f"wrote docs/screenshots/{name} ({f.stat().st_size // 1024} KB)" if f.exists() else f"MISSING docs/screenshots/{name}")
    for name in ("v12-home-desktop.png", "v12-home-mobile.png", "v12-result-desktop.png",
                 "v12-result-mobile.png", "v12-pass-mobile.png", "v12-card-1080x1350.png",
                 "v12-drill50-feedback-mobile.png", "v12-error-state.png", "v12-sample-review.ics"):
        f = DOWNLOADS / name
        print(f"wrote downloads/{name} ({f.stat().st_size // 1024} KB)" if f.exists() else f"MISSING downloads/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
