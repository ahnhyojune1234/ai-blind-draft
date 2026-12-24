#!/usr/bin/env python3
"""Regenerate the v14 screenshots + sample .ics for 「면접 패스 — 1분 음성 압박 면접관」.

Usage:
    python3 scripts/screenshots_v14.py

Plays the v14 flow on the locally served dist/:
    home (390×844 · 1280×800) → 60s voice session (fake SpeechRecognition
    ko-KR interim/final events so the live transcript is visible without a mic)
    → 1-click 예시 답변 채점 리포트 (score 78 · keywords 3 hit / 1 miss ·
    말 빠르기 · 군더더기 · 추상 빈말 · 꼬리질문 · 3문장 개선 답변 · next actions)
    → 결과 카드 PNG (1080×1350 via #vf-btn-png) → 4 VEVENT .ics
    → 회사 / 발견 / 내 기록 tabs → brand no-JS SSR → offline banner / loading skeleton.

Writes docs/screenshots/v14-*.png and downloads/v14-*.png (+ v14-sample-milestones.ics).
"""
from __future__ import annotations

import functools
import http.server
import json
import sys
import threading
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
DIST = ROOT / "dist"
OUT = ROOT / "docs" / "screenshots"
DOWNLOADS = WORKSPACE / "downloads"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from screenshots import browser_env  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except Exception as exc:  # pragma: no cover
    print("Playwright가 필요합니다: pip install playwright && python3 -m playwright install chromium", file=sys.stderr)
    raise SystemExit(2) from exc


class Quiet(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class SlowHandler(Handler):
    """Delays data/snapshot.json by 0.9s so the v14 loading skeleton is observable."""

    def do_GET(self):
        if "data/snapshot.json" in self.path:
            time.sleep(0.9)
        return super().do_GET()


FAKE_SR = """
class FakeSpeechRecognition {
  constructor() { this.lang = ''; this.interimResults = false; this.continuous = false; window.__sr = this; }
  start() { window.__srStarted = (window.__srStarted || 0) + 1; if (this.onstart) this.onstart(); }
  stop() { if (this.onend) this.onend(); }
  emit(results) { if (this.onresult) this.onresult({ resultIndex: 0, results: results }); }
  fail(code) { if (this.onerror) this.onerror({ error: code }); }
}
window.SpeechRecognition = FakeSpeechRecognition;
window.webkitSpeechRecognition = FakeSpeechRecognition;
"""


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("v14-*.png")):
        old.unlink()
    for old in list(DOWNLOADS.glob("v14-*")):
        if old.is_file():
            old.unlink()

    httpd = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=str(DIST)))
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    httpd_slow = Quiet(("127.0.0.1", 0), functools.partial(SlowHandler, directory=str(DIST)))
    base_slow = f"http://127.0.0.1:{httpd_slow.server_address[1]}"
    threading.Thread(target=httpd_slow.serve_forever, daemon=True).start()

    with sync_playwright() as p:
        browser = p.chromium.launch(args=[
            "--no-sandbox", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
        ], env=browser_env())

        # ================= 1. home desktop 1280×800 =================
        dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        d = dctx.new_page()
        d.goto(base + "/index.html", wait_until="networkidle")
        d.wait_for_timeout(400)
        d.mouse.move(1270, 6)
        d.screenshot(path=str(OUT / "v14-home-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v14-home-desktop.png"))
        # desktop feedback report (same context, 예시 답변 1-click)
        d.click("#btn-demo-grade")
        d.wait_for_selector("#vreport-view:not([hidden])")
        d.wait_for_timeout(450)
        d.mouse.move(1270, 6)
        d.screenshot(path=str(OUT / "v14-feedback-desktop.png"))
        d.screenshot(path=str(OUT / "v14-feedback-desktop-full.png"), full_page=True)
        dctx.close()

        # ================= 2. mobile 390×844 — home, voice active, feedback =================
        mctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True,
            accept_downloads=True, permissions=["microphone"], locale="ko-KR",
        )
        mctx.add_init_script(FAKE_SR)
        m = mctx.new_page()
        m.goto(base + "/index.html", wait_until="networkidle")
        m.wait_for_timeout(400)
        m.screenshot(path=str(OUT / "v14-home-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v14-home-mobile.png"))

        # --- 60s voice session: live ko-KR interim → final transcript + running timer
        m.click("#btn-voice-start")
        m.wait_for_selector("#voice-view:not([hidden])")
        m.wait_for_timeout(350)
        m.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: '저는 SK하이닉스가 D램과 HBM 같은 메모리 ' }], { isFinal: true }),
            Object.assign([{ transcript: '반도체를 만드는 회사라고 생각합니다.' }], { isFinal: false })
        ])""")
        m.wait_for_timeout(150)
        m.evaluate("window.__abd.voice.skip(37.6)")
        m.wait_for_timeout(220)
        m.screenshot(path=str(OUT / "v14-voice-active-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v14-voice-active-mobile.png"))

        # finish the same voice answer → report (voice mode · localStorage attempt #1)
        m.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: '저는 SK하이닉스가 D램과 HBM 같은 메모리 반도체를 만드는 회사라고 생각합니다. 음, Samsung Electronics와 비교하면 메모리에 집중한다는 점이 차별점입니다. 입사하면 열심히 하겠습니다.' }], { isFinal: true })
        ])""")
        m.wait_for_timeout(150)
        m.evaluate("window.__abd.voice.skip(36.8)")  # deterministic 23.2s answer time
        m.wait_for_timeout(120)
        m.click("#voice-stop")
        m.wait_for_selector("#vreport-view:not([hidden])")
        m.wait_for_timeout(450)
        m.screenshot(path=str(OUT / "v14-feedback-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v14-feedback-mobile.png"))
        m.screenshot(path=str(OUT / "v14-feedback-mobile-full.png"), full_page=True)

        # --- result card PNG 1080×1350 via the real #vf-btn-png button
        with m.expect_download() as dl_info:
            m.click("#vf-btn-png")
        dl = dl_info.value
        dl.save_as(str(OUT / "v14-card-1080x1350.png"))
        dl.save_as(str(DOWNLOADS / "v14-card-1080x1350.png"))
        m.wait_for_timeout(200)

        # --- 4 VEVENT .ics sample (exam date 2026-12-26)
        m.evaluate("""() => {
            const k = 'ai-interview-quiz:v5:store';
            const s = JSON.parse(localStorage.getItem(k) || '{}');
            s.activity = s.activity || {}; s.activity.examDate = '2026-12-26';
            localStorage.setItem(k, JSON.stringify(s));
        }""")
        m.reload(wait_until="networkidle")
        m.wait_for_timeout(300)
        m.click("#btn-demo-grade")
        m.wait_for_selector("#vreport-view:not([hidden])")
        m.wait_for_timeout(250)
        with m.expect_download() as ics_info:
            m.click("#vf-btn-ics")
        ics = ics_info.value
        ics.save_as(str(DOWNLOADS / "v14-sample-milestones.ics"))
        m.wait_for_timeout(2300)  # let the toast fade before tab screenshots

        # retry → second attempt delta (localStorage before/after score)
        m.click("#vf-btn-home")
        m.wait_for_selector("#view-home:not([hidden])")
        m.wait_for_timeout(250)

        # --- company directory / discoveries / records (mobile)
        m.click("#tab-companies")
        m.wait_for_timeout(300)
        m.screenshot(path=str(OUT / "v14-companies-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v14-companies-mobile.png"))

        m.click("#tab-discoveries")
        m.wait_for_timeout(300)
        m.screenshot(path=str(OUT / "v14-discoveries-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v14-discoveries-mobile.png"))

        m.click("#tab-records")
        m.wait_for_timeout(300)
        m.screenshot(path=str(OUT / "v14-records-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v14-records-mobile.png"))
        m.evaluate("() => document.querySelector('#rec-voice').scrollIntoView({ block: 'start' })")
        m.wait_for_timeout(200)
        m.screenshot(path=str(OUT / "v14-records-voice-mobile.png"))
        m.close()
        mctx.close()

        # ================= 3. brand page no-JS SSR (1280×800) =================
        nctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, java_script_enabled=False)
        np = nctx.new_page()
        np.goto(base + "/c/orgs-companies/sk-hynix/", wait_until="load")
        np.wait_for_timeout(300)
        np.screenshot(path=str(OUT / "v14-brand-sk-hynix-noscript.png"))
        nctx.close()

        # ================= 4. offline banner + loading skeleton (index) =================
        ectx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        ep = ectx.new_page()
        ep.route("**/data/snapshot.json", lambda route: route.abort())
        ep.goto(base + "/index.html", wait_until="domcontentloaded")
        ep.wait_for_selector("#offline-banner", timeout=8000)
        ep.wait_for_timeout(300)
        ep.mouse.move(1270, 6)
        ep.screenshot(path=str(OUT / "v14-error-state.png"))
        ectx.close()

        lctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
        lp = lctx.new_page()
        lp.goto(base_slow + "/index.html", wait_until="domcontentloaded")
        lp.wait_for_timeout(380)
        lp.mouse.move(1270, 6)
        lp.screenshot(path=str(OUT / "v14-loading-state.png"))
        lctx.close()

        browser.close()
    httpd.shutdown()
    httpd_slow.shutdown()

    want_docs = [
        "v14-home-desktop.png", "v14-home-mobile.png", "v14-voice-active-mobile.png",
        "v14-feedback-mobile.png", "v14-feedback-mobile-full.png", "v14-feedback-desktop.png",
        "v14-feedback-desktop-full.png", "v14-card-1080x1350.png", "v14-companies-mobile.png",
        "v14-discoveries-mobile.png", "v14-records-mobile.png", "v14-records-voice-mobile.png", "v14-brand-sk-hynix-noscript.png",
        "v14-error-state.png", "v14-loading-state.png",
    ]
    for name in want_docs:
        f = OUT / name
        print(f"wrote docs/screenshots/{name} ({f.stat().st_size // 1024} KB)" if f.exists() else f"MISSING docs/screenshots/{name}")
    want_dl = ["v14-home-mobile.png", "v14-home-desktop.png", "v14-voice-active-mobile.png",
               "v14-feedback-mobile.png", "v14-card-1080x1350.png", "v14-companies-mobile.png",
               "v14-discoveries-mobile.png", "v14-records-mobile.png", "v14-sample-milestones.ics"]
    for name in want_dl:
        f = DOWNLOADS / name
        print(f"wrote downloads/{name} ({f.stat().st_size // 1024} KB)" if f.exists() else f"MISSING downloads/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
