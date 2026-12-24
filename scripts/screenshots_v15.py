#!/usr/bin/env python3
"""Regenerate the v15 screenshots for 「면접 패스 — 경쟁사 맞대결 1분 압박 면접관」.

Usage:
    python3 scripts/screenshots_v15.py

Plays the v15 flow on the locally served dist/ with a fake SpeechRecognition
(ko-KR interim/final events, so the transcript is visible without a real mic):

    v15-home-desktop.png       1280×800  home: D-day + focus CTAs + 3 real-data findings
    v15-home-mobile.png        390×844   mobile first screen (no emoji, no KPI tiles)
    v15-rival-brief-mobile.png 390 full  rival briefing + side-by-side real metrics table
    v15-rival-voice-mobile.png 390 full  60s rival voice session (live transcript + facts line)
    v15-rival-result-mobile.png 390 full instant rival report (keyword hits vs generic penalty,
                                         follow-up question, 3-sentence differentiation draft, actions)
    v15-discover-proof.png     element  #home-findings — 3 findings with formula + GenRank 원본 ↗ links
    v15-error-fallback.png     390 full  mic not-allowed → error guidance + typing fallback textarea
    v15-home-rival-log-mobile.png 390 full home after a rival attempt (localStorage log + weak question)

Writes docs/screenshots/v15-*.png and downloads/v15-*.png.
"""
from __future__ import annotations

import functools
import http.server
import sys
import threading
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

ANSWER_PARTS = [
    "저는 업계 1위 기업 SK하이닉스를 선택했습니다. 이번 주 1위이고 160.1점입니다. ",
    "구글 AI 개요에서 11/24, 45.8%로 언급됐고 단독 언급도 11답변입니다. ",
    "삼성전자 말고 SK하이닉스여야 하는 이유는 이 수치 때문이고, 복지가 좋은 회사라고 생각합니다. 그래서 지원했습니다.",
]


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    for old in list(OUT.glob("v15-*.png")):
        old.unlink()
    for old in list(DOWNLOADS.glob("v15-*.png")):
        old.unlink()

    httpd = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=str(DIST)))
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    with sync_playwright() as p:
        browser = p.chromium.launch(args=[
            "--no-sandbox", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
        ], env=browser_env())

        # ================= 1. desktop 1280×800: home + findings proof =================
        dctx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1, locale="ko-KR")
        d = dctx.new_page()
        d.goto(base + "/index.html", wait_until="networkidle")
        d.wait_for_timeout(450)
        d.mouse.move(1270, 6)
        d.screenshot(path=str(OUT / "v15-home-desktop.png"))
        d.screenshot(path=str(DOWNLOADS / "v15-home-desktop.png"))
        d.locator("#home-findings").screenshot(path=str(OUT / "v15-discover-proof.png"))
        d.locator("#home-findings").screenshot(path=str(DOWNLOADS / "v15-discover-proof.png"))
        # desktop rival briefing (extra evidence of the side-by-side table)
        d.click("#btn-rival-start")
        d.wait_for_selector("#rival-view:not([hidden])")
        d.wait_for_timeout(300)
        d.mouse.move(1270, 6)
        d.screenshot(path=str(OUT / "v15-rival-brief-desktop.png"), full_page=True)
        dctx.close()

        # ================= 2. mobile 390×844: home → rival brief → voice → result =================
        mctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True,
            accept_downloads=True, permissions=["microphone"], locale="ko-KR",
        )
        mctx.add_init_script(FAKE_SR)
        m = mctx.new_page()
        m.goto(base + "/index.html", wait_until="networkidle")
        m.wait_for_timeout(450)
        m.screenshot(path=str(OUT / "v15-home-mobile.png"))
        m.screenshot(path=str(DOWNLOADS / "v15-home-mobile.png"))

        # rival briefing
        m.click("#btn-rival-start")
        m.wait_for_selector("#rival-view:not([hidden])")
        m.wait_for_timeout(300)
        m.screenshot(path=str(OUT / "v15-rival-brief-mobile.png"), full_page=True)

        # 60s rival voice session with live ko-KR transcript
        m.click("#rival-start-voice")
        m.wait_for_selector("#voice-view:not([hidden])")
        m.wait_for_timeout(350)
        m.evaluate("""(parts) => window.__sr.emit([
            Object.assign([{ transcript: parts[0] }], { isFinal: true }),
            Object.assign([{ transcript: parts[1] }], { isFinal: true }),
            Object.assign([{ transcript: parts[2] }], { isFinal: false })
        ])""", ANSWER_PARTS)
        m.wait_for_timeout(160)
        m.evaluate("window.__abd.voice.skip(33)")  # deterministic 27s answer time
        m.wait_for_timeout(220)
        m.screenshot(path=str(OUT / "v15-rival-voice-mobile.png"), full_page=True)

        # commit the final transcript and finish → instant rival report
        m.evaluate("""(parts) => window.__sr.emit([
            Object.assign([{ transcript: parts[0] }], { isFinal: true }),
            Object.assign([{ transcript: parts[1] }], { isFinal: true }),
            Object.assign([{ transcript: parts[2] }], { isFinal: true })
        ])""", ANSWER_PARTS)
        m.wait_for_timeout(160)
        m.click("#voice-stop")
        m.wait_for_selector("#rival-report-view:not([hidden])")
        m.wait_for_timeout(450)
        m.mouse.move(2, 2)
        m.screenshot(path=str(OUT / "v15-rival-result-mobile.png"), full_page=True)
        m.screenshot(path=str(DOWNLOADS / "v15-rival-result-mobile.png"), full_page=True)

        # home after the attempt → localStorage rival log + weak question
        m.click("#rf-btn-home")
        m.wait_for_selector("#view-home:not([hidden])")
        m.wait_for_timeout(350)
        m.screenshot(path=str(OUT / "v15-home-rival-log-mobile.png"), full_page=True)
        m.close()
        mctx.close()

        # ================= 3. error fallback: mic not-allowed → guidance + typing textarea =================
        ectx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True,
            permissions=["microphone"], locale="ko-KR",
        )
        ectx.add_init_script(FAKE_SR)
        e = ectx.new_page()
        e.goto(base + "/index.html", wait_until="networkidle")
        e.wait_for_timeout(300)
        e.click("#btn-rival-start")
        e.wait_for_selector("#rival-view:not([hidden])")
        e.wait_for_timeout(200)
        e.click("#rival-start-voice")
        e.wait_for_selector("#voice-view:not([hidden])")
        e.wait_for_timeout(300)
        e.evaluate("window.__sr.fail('not-allowed')")
        e.wait_for_timeout(350)
        e.fill("#voice-textarea", "SK하이닉스는 이번 주 1위 · 160.1점이고, ")
        e.wait_for_timeout(200)
        e.screenshot(path=str(OUT / "v15-error-fallback.png"), full_page=True)
        e.screenshot(path=str(DOWNLOADS / "v15-error-fallback.png"), full_page=True)
        ectx.close()
        browser.close()
    httpd.shutdown()

    want = ["v15-home-desktop.png", "v15-home-mobile.png", "v15-rival-brief-mobile.png", "v15-rival-brief-desktop.png",
            "v15-rival-voice-mobile.png", "v15-rival-result-mobile.png", "v15-discover-proof.png",
            "v15-error-fallback.png", "v15-home-rival-log-mobile.png"]
    for name in want:
        f = OUT / name
        print(f"wrote docs/screenshots/{name} ({f.stat().st_size // 1024} KB)" if f.exists() else f"MISSING docs/screenshots/{name}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
