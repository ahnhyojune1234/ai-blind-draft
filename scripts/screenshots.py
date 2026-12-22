#!/usr/bin/env python3
"""Regenerate the v13e screenshots for 「면접 패스」 (E-ink reader ultra-calm minimal UI).

Requirements (not needed to build the site):
    pip install playwright pillow
    python3 -m playwright install chromium

Usage:
    python3 scripts/screenshots.py

Plays the full flow for SK하이닉스 on the locally served dist/:
    home (D-day bar + clean cards) -> discovery cards -> 1턴 경쟁사 차별화(일부러 오답)
    -> 2턴 핵심 사실 체크 -> 3턴 실전 질문 답변 -> 면접 패스 (67% · 61.9% · 포지션 매트릭스 · D-day 4단계)
    -> PNG(1080×1350) · .ics(단일 + 4단계 milestones) · 심화 50문제+ 피드백 · 오프라인/로딩 상태

Writes:
    docs/screenshots/v13e-home-desktop.png          1280x800
    docs/screenshots/v13e-home-mobile.png           390x844
    docs/screenshots/v13e-discovery-mobile.png      390x844  (swipeable discovery rail)
    docs/screenshots/v13e-turn1-desktop.png         1280x800
    docs/screenshots/v13e-turn2-evidence-desktop.png 1280x800
    docs/screenshots/v13e-result-desktop.png        1280x800  (clean 면접 패스 + 61.9% + 포지션 매트릭스)
    docs/screenshots/v13e-result-mobile.png         390x844
    docs/screenshots/v13e-answer-builder-mobile.png 390x844  (1분 답변 조립기)
    docs/screenshots/v13e-card-1080x1350.png        1080x1350 (v13e clean card PNG)
    docs/screenshots/v13e-drill50-feedback-mobile.png 390x844
    docs/screenshots/v13e-home-mobile-returning.png 390x844  (D-4 · SK하이닉스 · 복습할 오답 1개 · streak)
    docs/screenshots/v13e-error-state.png           1280x800 (?snapshot offline banner)
    docs/screenshots/v13e-loading-state.png         1280x800 (slow snapshot skeleton)
    docs/screenshots/v13e-brand-sk-hynix-noscript.png 1280x800 (brand page no-JS SSR + 포지션 매트릭스)
    downloads/v13e-home-desktop.png · v13e-home-mobile.png · v13e-result-mobile.png
    downloads/v13e-discovery-mobile.png · v13e-card-1080x1350.png · v13e-error-state.png
    downloads/v13e-sample-review.ics · v13e-sample-milestones.ics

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
import time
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


class SlowHandler(Handler):
    def do_GET(self):
        if "data/snapshot.json" in self.path:
            time.sleep(0.9)
        return super().do_GET()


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


def scroll_to(page, selector: str, offset: int = 10) -> None:
    page.evaluate("""([sel, off]) => {
      const el = document.querySelector(sel);
      if (el) window.scrollTo({ top: Math.max(0, el.getBoundingClientRect().top + window.scrollY - off), behavior: 'instant' });
    }""", [selector, offset])


def main() -> int:
    snapshot = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    profiles = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))["profiles"]
    cats = {c["key"]: c for c in snapshot["categories"]}
    OUT.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("v13e-*.png")) + list(OUT.glob("v13-*.png")):
        old.unlink()
    for old in list(DOWNLOADS.glob("v13e-*")) + list(DOWNLOADS.glob("v13-*")):
        if old.is_file():
            old.unlink()

    httpd = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=str(DIST)))
    port = httpd.server_address[1]
    base = f"http://127.0.0.1:{port}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    httpd_slow = Quiet(("127.0.0.1", 0), functools.partial(SlowHandler, directory=str(DIST)))
    base_slow = f"http://127.0.0.1:{httpd_slow.server_address[1]}"
    threading.Thread(target=httpd_slow.serve_forever, daemon=True).start()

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
        d.screenshot(path=str(OUT / "v13e-home-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v13e-home-desktop.png"))

        d.click("#tab-companies")
        d.wait_for_timeout(200)
        d.click('button.company-row[data-company-id="sk-hynix"]')
        d.wait_for_selector("#quiz-question")
        d.wait_for_timeout(250)
        d.mouse.move(1270, 6)
        d.screenshot(path=str(OUT / "v13e-quiz-desktop.png"))

        click_wrong_quiz(d, rival)
        d.wait_for_timeout(250)
        d.screenshot(path=str(OUT / "v13e-quiz-feedback-desktop.png"))
        d.click("#btn-next")
        d.wait_for_selector("#quiz-question")
        d.wait_for_timeout(200)

        click_choice(d, q1_correct)
        d.wait_for_selector("#feedback-evidence")
        d.wait_for_timeout(200)
        d.click("#btn-next")
        d.wait_for_selector("#quiz-question")
        d.wait_for_timeout(200)
        click_choice(d, q4_correct)
        d.wait_for_timeout(200)
        d.click("#btn-next")
        d.wait_for_selector("#receipt-card")
        d.wait_for_timeout(400)

        # save into localStorage 준비함: date + checklist + memo
        d.fill("#prep-date", "2026-12-26")
        d.dispatch_event("#prep-date", "change")
        d.wait_for_timeout(180)
        d.check("#prep-chk-core")
        d.wait_for_timeout(180)
        d.fill("#prep-note", "D램·HBM에 집중하고, 종합 전자인 경쟁사와의 차별점으로 답한다")
        d.wait_for_timeout(420)
        d.click("#btn-save-prep")
        d.wait_for_timeout(400)
        d.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
        d.wait_for_timeout(250)
        d.mouse.move(1270, 6)
        d.wait_for_timeout(100)
        d.screenshot(path=str(OUT / "v13e-result-desktop.png"))

        with d.expect_download(timeout=15000) as dl_png:
            d.click("#btn-png")
        dl_png.value.save_as(str(OUT / "v13e-card-1080x1350.png"))
        dl_png.value.save_as(str(DOWNLOADS / "v13e-card-1080x1350.png"))
        with d.expect_download(timeout=15000) as dl_ics:
            d.click("#btn-ics")
        dl_ics.value.save_as(str(DOWNLOADS / "v13e-sample-review.ics"))
        with d.expect_download(timeout=15000) as dl_mics:
            d.click("#btn-ics-milestones")
        dl_mics.value.save_as(str(DOWNLOADS / "v13e-sample-milestones.ics"))
        d.wait_for_timeout(300)
        d.close()
        dctx.close()

        # ================= error state (offline banner) + loading skeleton =================
        ectx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        ep = ectx.new_page()
        ep.route("**/data/snapshot.json", lambda route: route.abort())
        ep.goto(base + "/index.html", wait_until="domcontentloaded")
        ep.wait_for_selector("#offline-banner", timeout=8000)
        ep.wait_for_timeout(300)
        ep.mouse.move(1270, 6)
        ep.screenshot(path=str(OUT / "v13e-error-state.png"))
        ectx.close()

        lctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        lp = lctx.new_page()
        lp.goto(base_slow + "/index.html", wait_until="domcontentloaded")
        lp.wait_for_timeout(380)
        lp.mouse.move(1270, 6)
        lp.screenshot(path=str(OUT / "v13e-loading-state.png"))
        lctx.close()

        # ================= mobile 390x844 =================
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True, accept_downloads=True)
        m = mctx.new_page()
        m.goto(base + "/index.html", wait_until="networkidle")
        m.wait_for_timeout(350)
        m.screenshot(path=str(OUT / "v13e-home-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v13e-home-mobile.png"))

        m.click("#tab-companies")
        m.wait_for_timeout(250)
        m.screenshot(path=str(OUT / "v13e-companies-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v13e-companies-mobile.png"))

        m.click("#tab-discoveries")
        m.wait_for_timeout(250)
        m.screenshot(path=str(OUT / "v13e-discoveries-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v13e-discoveries-mobile.png"))

        m.click("#tab-records")
        m.wait_for_timeout(250)
        m.screenshot(path=str(OUT / "v13e-records-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v13e-records-mobile.png"))

        m.click("#tab-home")
        m.wait_for_timeout(200)
        m.click("#btn-focus-start")
        m.wait_for_selector("#quiz-question")
        m.wait_for_timeout(200)
        m.screenshot(path=str(OUT / "v13e-quiz-mobile.png"))
        click_wrong_quiz(m, rival)
        m.wait_for_timeout(200)
        m.screenshot(path=str(OUT / "v13e-quiz-feedback-mobile.png"))
        m.click("#btn-next")
        m.wait_for_selector("#quiz-question")
        click_choice(m, q1_correct)
        m.wait_for_selector("#feedback-evidence")
        m.wait_for_timeout(200)
        m.click("#btn-next")
        m.wait_for_selector("#quiz-question")
        click_choice(m, q4_correct)
        m.wait_for_timeout(200)
        m.click("#btn-next")
        m.wait_for_selector("#receipt-card")
        m.wait_for_timeout(400)
        m.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
        m.wait_for_timeout(200)
        m.screenshot(path=str(OUT / "v13e-result-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v13e-result-mobile.png"))
        # 1분 답변 조립기 on mobile
        scroll_to(m, "#answer-builder", 10)
        m.wait_for_timeout(220)
        m.screenshot(path=str(OUT / "v13e-answer-builder-mobile.png"))

        # save prep + date, then home → returning visitor (D-4 · 67% · SK하이닉스)
        m.fill("#prep-date", "2026-12-26")
        m.dispatch_event("#prep-date", "change")
        m.wait_for_timeout(200)
        m.check("#prep-chk-core")
        m.wait_for_timeout(200)
        m.click("#btn-save-prep")
        m.wait_for_timeout(400)
        m.evaluate("() => document.querySelector('#btn-other').scrollIntoView({ block: 'center' })")
        m.wait_for_timeout(150)
        m.click("#btn-other")
        m.wait_for_selector("#home-view:not([hidden])")
        m.wait_for_timeout(2300)  # let toast fade
        m.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
        m.wait_for_timeout(250)
        m.screenshot(path=str(OUT / "v13e-home-mobile-returning.png"))
        m.close()
        mctx.close()
        browser.close()
    httpd.shutdown()
    httpd_slow.shutdown()

    want_docs = [
        "v13e-home-desktop.png", "v13e-home-mobile.png", "v13e-companies-mobile.png",
        "v13e-discoveries-mobile.png", "v13e-records-mobile.png", "v13e-result-mobile.png",
        "v13e-result-desktop.png", "v13e-quiz-desktop.png", "v13e-quiz-mobile.png",
        "v13e-quiz-feedback-desktop.png", "v13e-quiz-feedback-mobile.png",
        "v13e-answer-builder-mobile.png", "v13e-card-1080x1350.png",
        "v13e-error-state.png", "v13e-loading-state.png", "v13e-home-mobile-returning.png",
    ]
    for name in want_docs:
        f = OUT / name
        print(f"wrote docs/screenshots/{name} ({f.stat().st_size // 1024} KB)" if f.exists() else f"MISSING docs/screenshots/{name}")
    want_dl = ["v13e-home-mobile.png", "v13e-home-desktop.png", "v13e-companies-mobile.png",
               "v13e-discoveries-mobile.png", "v13e-records-mobile.png", "v13e-result-mobile.png",
               "v13e-card-1080x1350.png", "v13e-sample-review.ics", "v13e-sample-milestones.ics"]
    for name in want_dl:
        f = DOWNLOADS / name
        print(f"wrote downloads/{name} ({f.stat().st_size // 1024} KB)" if f.exists() else f"MISSING downloads/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
