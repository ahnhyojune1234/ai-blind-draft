#!/usr/bin/env python3
"""Record the v14 demo video for 「면접 패스 — 1분 음성 압박 면접관」.

    python3 scripts/record_demo_v14.py

Captures real Playwright frames from the local dist/ build (desktop 1280×720 +
mobile 390×844 composited onto paper background), composites a quiet E-ink
caption bar, then encodes:
    downloads/ai-blind-draft-v14-demo.mp4   (1280×720 · H.264 yuv420p · ~50s · silent AAC · +faststart)
    downloads/v14-demo-frame-1.png / -2.png / -3.png (extracted verification frames)
"""
from __future__ import annotations

import functools
import http.server
import json
import shutil
import subprocess
import sys
import tempfile
import threading
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKSPACE = ROOT.parents[1]
DIST = ROOT / "dist"
DOWNLOADS = WORKSPACE / "downloads"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from screenshots import browser_env  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except Exception as exc:  # pragma: no cover
    print("Playwright가 필요합니다: pip install playwright && python3 -m playwright install chromium", file=sys.stderr)
    raise SystemExit(2) from exc

from PIL import Image, ImageDraw, ImageFont  # noqa: E402

BG = (234, 232, 225)       # #EAE8E1 outer paper
PAPER = (244, 242, 236)    # #F4F2EC
CARD = (251, 249, 244)     # #FBF9F4
INK = (31, 31, 29)         # #1F1F1D
INK2 = (82, 81, 76)        # #52514C
MUTED = (102, 101, 95)     # #66655F
LINE = (213, 210, 201)     # #D5D2C9
TILE = (226, 224, 216)     # #E2E0D8
W, H, BAR = 1280, 720, 48

FONT_CANDIDATES = [
    "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
]


def font(size: int) -> ImageFont.FreeTypeFont:
    for c in FONT_CANDIDATES:
        if Path(c).exists():
            return ImageFont.truetype(c, size)
    return ImageFont.load_default()


FAKE_SR = """
class FakeSpeechRecognition {
  constructor() { this.lang = ''; this.interimResults = false; this.continuous = false; window.__sr = this; }
  start() { if (this.onstart) this.onstart(); }
  stop() { if (this.onend) this.onend(); }
  emit(results) { if (this.onresult) this.onresult({ resultIndex: 0, results: results }); }
  fail(code) { if (this.onerror) this.onerror({ error: code }); }
}
window.SpeechRecognition = FakeSpeechRecognition;
window.webkitSpeechRecognition = FakeSpeechRecognition;
"""


class Quiet(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def wrap_text(draw: ImageDraw.ImageDraw, text: str, fnt, max_w: int) -> list[str]:
    words = text.split(" ")
    lines: list[str] = []
    cur = ""
    for w in words:
        test = (cur + " " + w).strip()
        if draw.textlength(test, font=fnt) <= max_w:
            cur = test
        else:
            if cur:
                lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def draw_bar(img: Image.Image, caption: str, step: str = "") -> None:
    d = ImageDraw.Draw(img)
    d.rectangle([0, H - BAR, W, H], fill=INK)
    f = font(17)
    d.text((24, H - BAR + 12), caption, font=f, fill=PAPER, stroke_width=1, stroke_fill=PAPER)
    if step:
        f2 = font(14)
        tw = d.textlength(step, font=f2)
        d.text((W - 24 - tw, H - BAR + 15), step, font=f2, fill=TILE)


def compose_desktop(raw_path: Path, out_path: Path, caption: str, step: str) -> None:
    img = Image.new("RGB", (W, H), BG)
    raw = Image.open(raw_path).convert("RGB").resize((1195, 672), Image.LANCZOS)
    img.paste(raw, ((W - 1195) // 2, 0))
    draw_bar(img, caption, step)
    img.save(out_path)


def compose_mobile(raw_path: Path, out_path: Path, kicker: str, title: str, subs: list[str], bar: str, step: str) -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # left editorial panel
    d.text((66, 88), "면접 패스", font=font(22), fill=INK, stroke_width=1, stroke_fill=INK)
    d.text((190, 92), "1-MIN VOICE INTERVIEWER · v14", font=font(14), fill=MUTED)
    d.line([66, 124, 740, 124], fill=LINE, width=2)
    d.text((66, 152), kicker, font=font(18), fill=INK2, stroke_width=1, stroke_fill=INK2)
    ty = 190
    ft = font(40)
    for ln in wrap_text(d, title, ft, 660):
        d.text((66, ty), ln, font=ft, fill=INK, stroke_width=1, stroke_fill=INK)
        ty += 52
    ty += 16
    fs = font(20)
    for s in subs:
        for ln in wrap_text(d, "· " + s, fs, 640):
            d.text((66, ty), ln, font=fs, fill=INK2)
            ty += 30
        ty += 8
    # phone frame on right
    px, py, pw, ph = 800, 20, 360, 680
    d.rounded_rectangle([px, py, px + pw, py + ph], radius=28, fill=CARD, outline=LINE, width=2)
    raw = Image.open(raw_path).convert("RGB")
    tw = 322
    th = round(raw.height * tw / raw.width)
    if th > 640:
        th = 640
        tw = round(raw.width * th / raw.height)
    raw = raw.resize((tw, th), Image.LANCZOS)
    mask = Image.new("L", (tw, th), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, tw - 1, th - 1], radius=14, fill=255)
    img.paste(raw, (px + (pw - tw) // 2, py + 12 + (656 - th) // 2), mask)
    draw_bar(img, bar, step)
    img.save(out_path)


def compose_card(raw_path: Path, out_path: Path, caption: str, step: str) -> None:
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    d.text((66, 88), "면접 패스", font=font(22), fill=INK, stroke_width=1, stroke_fill=INK)
    d.text((190, 92), "RESULT CARD PNG · 1080×1350", font=font(14), fill=MUTED)
    d.line([66, 124, 720, 124], fill=LINE, width=2)
    d.text((66, 168), "결과 카드 PNG", font=font(48), fill=INK, stroke_width=1, stroke_fill=INK)
    d.text((66, 236), "1080×1350 · 저장·공유용", font=font(26), fill=INK2, stroke_width=1, stroke_fill=INK2)
    ty = 304
    for s in ["종합 준비도 점수와 이전 시도 대비 변화",
              "GenRank 실측 키워드 적중표 (말함 ✓ / 빠짐 ✗)",
              "말 빠르기 · 시간 활용 · 군더더기 · 추상 빈말",
              "맞춤 압박 꼬리질문 1개 + 3문장 개선 답변 초안",
              "출처: GenRank.com · 측정 주 2026-12-20 · 방법론 v7.2"]:
        for ln in wrap_text(d, "· " + s, font(20), 650):
            d.text((66, ty), ln, font=font(20), fill=INK2)
            ty += 30
        ty += 8
    raw = Image.open(raw_path).convert("RGB")
    th = 640
    tw = round(raw.width * th / raw.height)
    raw = raw.resize((tw, th), Image.LANCZOS)
    x = 760 + (480 - tw) // 2
    d.rounded_rectangle([x - 8, 24, x + tw + 8, 24 + th + 16], radius=16, fill=CARD, outline=LINE, width=2)
    img.paste(raw, (x, 32))
    draw_bar(img, caption, step)
    img.save(out_path)


def main() -> int:
    snapshot = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    chijijik = next(b for c in snapshot["categories"] if c["key"] == "software-entertainment-live"
                    for b in c["pool"] if b["name"] == "치지직")
    tmp = Path(tempfile.mkdtemp(prefix="abd-v14-video-"))
    raw_dir = tmp / "raw"
    frames_dir = tmp / "frames"
    raw_dir.mkdir()
    frames_dir.mkdir()
    httpd = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=str(DIST)))
    base = f"http://127.0.0.1:{httpd.server_address[1]}"
    threading.Thread(target=httpd.serve_forever, daemon=True).start()

    shots: list[tuple[str, float]] = []  # (frame_path, duration)
    counter = [0]

    def add_frame(path: Path, dur: float) -> None:
        counter[0] += 1
        fp = frames_dir / f"f{counter[0]:03d}.png"
        shutil.copyfile(path, fp)
        shots.append((str(fp), dur))

    def raw(name: str) -> Path:
        return raw_dir / (name + ".png")

    with sync_playwright() as p:
        browser = p.chromium.launch(args=[
            "--no-sandbox", "--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream",
        ], env=browser_env())

        # ===================== desktop 1280×720 =====================
        dctx = browser.new_context(viewport={"width": 1280, "height": 720}, device_scale_factor=1, locale="ko-KR")
        dctx.add_init_script(FAKE_SR)
        d = dctx.new_page()
        d.goto(base + "/index.html", wait_until="networkidle")
        d.wait_for_timeout(400)
        d.screenshot(path=str(raw("d_home")))
        compose_desktop(raw("d_home"), raw("f_home"), "① 홈 — D-day · 3타일 · 지금 지원할 회사 · GenRank 실측 1줄 + GenRank 원본 ↗ · ONE CTA ‘1분 음성 답변 시작’", "v14 · 1분 음성 압박 면접관")
        add_frame(raw("f_home"), 3.0)

        d.click("#tab-companies")
        d.wait_for_timeout(350)
        d.screenshot(path=str(raw("d_companies")))
        compose_desktop(raw("d_companies"), raw("f_companies"), "② 회사 — 144개 브랜드 · 줄마다 ‘1분 음성’ 버튼 + GenRank 원본 ↗ 링크", "홈 · 회사 · 발견 · 내 기록")
        add_frame(raw("f_companies"), 2.4)

        # pick a company from the 144 list — non-embedded topic resolved from the cached snapshot.json
        d.fill("#company-search", "치지직")
        d.wait_for_timeout(220)
        d.screenshot(path=str(raw("d_pick_list")))
        compose_desktop(raw("d_pick_list"), raw("f_pick_list"), "②-b 회사 고르기 — 검색으로 144곳 중 ‘치지직’ 선택 · 줄마다 1분 음성 버튼 + GenRank 원본 ↗", "pick a company")
        add_frame(raw("f_pick_list"), 1.3)
        d.locator(f'#company-list .company-voice[data-entity-id="{chijijik["id"]}"]').first.click()
        d.wait_for_selector("#voice-view:not([hidden])")
        d.wait_for_timeout(300)
        d.evaluate("window.__abd.voice.skip(51.2)")
        d.wait_for_timeout(180)
        d.screenshot(path=str(raw("d_pick_voice")))
        compose_desktop(raw("d_pick_voice"), raw("f_pick_voice"), "②-c 고른 회사로 바로 60초 음성 면접 — ‘치지직’ 질문 + 묶임 지수 82.5% + GenRank 원본 ↗ (캐시된 스냅샷에서 해석 · 새 API 호출 0회)", "치지직 · 60초")
        add_frame(raw("f_pick_voice"), 1.8)
        d.click("#voice-back")
        d.wait_for_timeout(200)

        d.click("#tab-discoveries")
        d.wait_for_timeout(350)
        d.screenshot(path=str(raw("d_discoveries")))
        compose_desktop(raw("d_discoveries"), raw("f_discoveries"), "③ 발견 — 계산된 발견 3가지 + 2축 포지션 매트릭스 · 각각 ‘이 수치로 1분 답변 연습하기’ →", "치지직 82.5% · 애니타임 28.7% · Copilot +571.0%")
        add_frame(raw("f_discoveries"), 2.5)

        # 60s voice pressure session — live timer + interim/final transcript
        d.click("#tab-home")
        d.wait_for_timeout(200)
        d.click("#btn-voice-start")
        d.wait_for_selector("#voice-view:not([hidden])")
        d.wait_for_timeout(350)
        d.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: '저는 SK하이닉스가 D램과 HBM 같은 메모리 ' }], { isFinal: true }),
            Object.assign([{ transcript: '반도체를 만드는 회사라고' }], { isFinal: false })
        ])""")
        d.wait_for_timeout(120)
        d.evaluate("window.__abd.voice.skip(52.4)")
        d.wait_for_timeout(180)
        d.screenshot(path=str(raw("d_voice1")))
        compose_desktop(raw("d_voice1"), raw("f_voice1"), "④ 60초 음성 압박 면접 — GenRank 실측 질문 + GenRank 원본 ↗ · 60.0s 카운트다운 · 진행 바 · 마이크 레벨 · 실시간 한국어 전사(Web Speech API ko-KR)", "질문 1개 · 60초")
        add_frame(raw("f_voice1"), 2.0)

        d.evaluate("window.__abd.voice.skip(44.8)")
        d.wait_for_timeout(160)
        d.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: '저는 SK하이닉스가 D램과 HBM 같은 메모리 ' }], { isFinal: true }),
            Object.assign([{ transcript: '반도체를 만드는 회사라고 생각합니다. 음, Samsung Electronics와 비교하면' }], { isFinal: false })
        ])""")
        d.wait_for_timeout(180)
        d.screenshot(path=str(raw("d_voice2")))
        compose_desktop(raw("d_voice2"), raw("f_voice2"), "⑤ 말하는 동안 실시간 받아쓰기 — 60초가 지나면 자동 채점, ‘답변 완료 & 즉시 채점’으로 조기 종료도 가능", "타이머는 계속 흐릅니다")
        add_frame(raw("f_voice2"), 2.0)

        d.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: '저는 SK하이닉스가 D램과 HBM 같은 메모리 반도체를 만드는 회사라고 생각합니다. 음, Samsung Electronics와 비교하면 메모리에 집중한다는 점이 차별점입니다. 입사하면 열심히 하겠습니다.' }], { isFinal: true })
        ])""")
        d.evaluate("window.__abd.voice.skip(35.2)")
        d.wait_for_timeout(180)
        d.screenshot(path=str(raw("d_voice3")))
        compose_desktop(raw("d_voice3"), raw("f_voice3"), "⑥ 음성 인식 미지원·마이크 거부·무음·네트워크 오류 시 같은 타이머의 타이핑 60초 모드로 즉시 전환 (예시 답변 1클릭 체험)", "fallback")
        add_frame(raw("f_voice3"), 2.0)

        d.evaluate("window.__abd.voice.skip(35.0)")  # deterministic 25s answer time
        d.wait_for_timeout(120)
        d.click("#voice-stop")
        d.wait_for_selector("#vreport-view:not([hidden])")
        d.wait_for_timeout(420)
        d.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
        d.wait_for_timeout(120)
        d.screenshot(path=str(raw("d_report_top")))
        compose_desktop(raw("d_report_top"), raw("f_report_top"), "⑦ 즉시 채점 — 종합 준비도 0–100 · 키워드 적중표(말함 ✓ / 빠짐 ✗) · 줄마다 GenRank 원본 ↗", "즉시 채점 리포트")
        add_frame(raw("f_report_top"), 2.8)

        d.evaluate("() => document.querySelector('#vf-habits').scrollIntoView({ block: 'start' })")
        d.wait_for_timeout(220)
        d.screenshot(path=str(raw("d_report_habits")))
        compose_desktop(raw("d_report_habits"), raw("f_report_habits"), "⑧ 말하기 습관 분석 — 말 빠르기(자/분, 240–320 안정적) · 시간 활용 · 군더더기(음/어/그…) · 추상 빈말 + 실측으로 바꾸는 교체 문장", "SPM · 군더더기 · 추상 빈말")
        add_frame(raw("f_report_habits"), 2.6)

        d.evaluate("() => document.querySelector('#vf-followup').scrollIntoView({ block: 'start' })")
        d.wait_for_timeout(220)
        d.screenshot(path=str(raw("d_report_follow")))
        compose_desktop(raw("d_report_follow"), raw("f_report_follow"), "⑨ 빠진 키워드·빈말을 찌르는 맞춤 압박 꼬리질문 1개 + 바로 소리 내어 말할 수 있는 3문장 개선 답변 초안", "꼬리질문 + 3문장 초안")
        add_frame(raw("f_report_follow"), 2.8)

        d.evaluate("() => document.querySelector('#vf-actions').scrollIntoView({ block: 'center' })")
        d.wait_for_timeout(220)
        d.screenshot(path=str(raw("d_report_actions")))
        compose_desktop(raw("d_report_actions"), raw("f_report_actions"), "⑩ 바로 이어서 할 일 — 같은 질문 60초 다시 도전 · 꼬리질문 바로 연습 · 복습 일정 .ics · 결과 카드 PNG(1080×1350) · 개선 답변 복사", "next-action bar")
        add_frame(raw("f_report_actions"), 2.6)

        # same-question retry with a stronger answer → 이전 시도 대비 delta
        d.click("#vf-btn-retry")
        d.wait_for_selector("#voice-view:not([hidden])")
        d.wait_for_timeout(350)
        d.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: 'SK하이닉스는 D램과 HBM을 만드는 메모리 반도체 회사입니다. 이번 주 1위 160.1점이고 Samsung Electronics와 묶임 지수 61.9%로 가장 자주 비교되지만, 저는 반도체 공정 이해로 차별화하겠습니다.' }], { isFinal: true })
        ])""")
        d.evaluate("window.__abd.voice.skip(30.0)")
        d.wait_for_timeout(150)
        d.click("#voice-stop")
        d.wait_for_selector("#vreport-view:not([hidden])")
        d.wait_for_timeout(420)
        d.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
        d.wait_for_timeout(120)
        d.screenshot(path=str(raw("d_report_retry")))
        delta_txt = d.inner_text("#vf-delta").strip()
        compose_desktop(raw("d_report_retry"), raw("f_report_retry"), "⑪ 같은 질문 60초 다시 도전 → ‘" + delta_txt + "’ 변화를 localStorage에 쌓아 보여 줍니다", "재도전 · +변화")
        add_frame(raw("f_report_retry"), 2.6)

        # 내 기록 voice log
        d.click("#vf-btn-home")
        d.wait_for_selector("#view-home:not([hidden])")
        d.wait_for_timeout(250)
        d.click("#tab-records")
        d.wait_for_timeout(300)
        d.evaluate("() => document.querySelector('#rec-voice').scrollIntoView({ block: 'center' })")
        d.wait_for_timeout(220)
        d.screenshot(path=str(raw("d_records")))
        compose_desktop(raw("d_records"), raw("f_records"), "⑫ 내 기록 — 1분 음성 답변 기록(점수 · 키워드 적중 · 말 빠르기 · 군더더기)이 이 브라우저에만 쌓입니다 · D-day 4단계 .ics", "localStorage")
        add_frame(raw("f_records"), 2.2)
        dctx.close()

        # ===================== mobile 390×844 (composited) =====================
        mctx = browser.new_context(
            viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True,
            accept_downloads=True, permissions=["microphone"], locale="ko-KR",
        )
        mctx.add_init_script(FAKE_SR)
        m = mctx.new_page()
        m.goto(base + "/index.html", wait_until="networkidle")
        m.wait_for_timeout(400)
        m.screenshot(path=str(raw("m_home")))
        compose_mobile(raw("m_home"), raw("f_m_home"), "390×844 모바일", "한 화면에 끝나는 홈",
                        ["D-day · 연속 훈련일 · 실전 답변 수 · 평균 키워드 적중",
                         "지금 지원할 회사 1블록 + GenRank 실측 1줄 + GenRank 원본 ↗",
                         "1분 음성 답변 시작 (ONE CTA) · 키보드 60초 · 예시 답변 1클릭",
                         "아래 고정 4탭: 홈 · 회사 · 발견 · 내 기록"],
                        "390×844 홈 — 스크롤 없이 한 화면", "home · 390×844")
        add_frame(raw("f_m_home"), 2.5)

        m.click("#btn-voice-start")
        m.wait_for_selector("#voice-view:not([hidden])")
        m.wait_for_timeout(300)
        m.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: '저는 SK하이닉스가 D램과 HBM 같은 메모리 ' }], { isFinal: true }),
            Object.assign([{ transcript: '반도체를 만드는 회사라고 생각합니다.' }], { isFinal: false })
        ])""")
        m.evaluate("window.__abd.voice.skip(41.3)")
        m.wait_for_timeout(200)
        m.screenshot(path=str(raw("m_voice")))
        compose_mobile(raw("m_voice"), raw("f_m_voice"), "390×844 모바일", "60초 음성 압박 면접",
                        ["GenRank 실측 압박 질문 + GenRank 원본 ↗",
                         "큰 60.0s 카운트다운 · 얇은 진행 바 · 조용한 마이크 레벨",
                         "Web Speech API(ko-KR · interimResults · continuous) 실시간 전사",
                         "오류·거부 시 같은 타이머로 타이핑 60초 모드"],
                        "60초 음성 세션 — 37.4s · 실시간 전사", "voice · 390×844")
        add_frame(raw("f_m_voice"), 2.5)

        m.click("#voice-back")
        m.wait_for_selector("#view-home:not([hidden])")
        m.wait_for_timeout(200)
        m.click("#btn-demo-grade")
        m.wait_for_selector("#vreport-view:not([hidden])")
        m.wait_for_timeout(420)
        m.evaluate("() => window.scrollTo({ top: 0, behavior: 'instant' })")
        m.wait_for_timeout(120)
        m.screenshot(path=str(raw("m_report")))
        compose_mobile(raw("m_report"), raw("f_m_report"), "390×844 모바일", "예시 답변 1클릭 채점",
                        ["종합 준비도 78/100 · 합격권 · 첫 시도",
                         "키워드 적중표: 말함 ✓ 3 / 빠짐 ✗ 1 (실측 지표 빠짐)",
                         "말 빠르기 269자/분 안정적 · 군더더기 1회 · 빈말 1개",
                         "맞춤 꼬리질문 1개 → 3문장 개선 답변 초안"],
                        "즉시 채점 리포트", "report · 390×844")
        add_frame(raw("f_m_report"), 2.5)

        m.evaluate("() => document.querySelector('#vf-actions').scrollIntoView({ block: 'center' })")
        m.wait_for_timeout(220)
        m.screenshot(path=str(raw("m_actions")))
        compose_mobile(raw("m_actions"), raw("f_m_actions"), "390×844 모바일", "다음 할 일이 화면에 바로",
                        ["같은 질문 60초 다시 도전 (primary)",
                         "꼬리질문 바로 연습",
                         "복습 일정 .ics 저장 · 결과 카드 PNG 1080×1350 · 개선 답변 복사",
                         "50문제+ 심화 훈련 · 3턴 훈련은 보조 링크로 유지"],
                        "next-action bar", "actions · 390×844")
        add_frame(raw("f_m_actions"), 2.5)

        m.click("#vf-btn-home")
        m.wait_for_selector("#view-home:not([hidden])")
        m.wait_for_timeout(200)
        m.click("#tab-companies")
        m.wait_for_timeout(300)
        m.screenshot(path=str(raw("m_companies")))
        compose_mobile(raw("m_companies"), raw("f_m_companies"), "390×844 모바일", "144개 회사 · 원본 링크",
                        ["검색 + 18개 주제 필터 pill",
                         "회사 이름을 누르면 3턴 훈련 · 1분 음성을 누르면 60초 음성 면접",
                         "줄마다 GenRank 원본 ↗ 링크"],
                        "회사 144곳 — 1분 음성 + GenRank 원본 ↗", "companies · 390×844")
        add_frame(raw("f_m_companies"), 2.3)
        mctx.close()
        browser.close()

    httpd.shutdown()

    # ===================== result card + closing =====================
    card_path = ROOT / "docs" / "screenshots" / "v14-card-1080x1350.png"
    compose_card(card_path, raw("f_card"), "⑬ 결과 카드 PNG 1080×1350 — 리포트의 모든 핵심을 한 장으로 저장·공유", "결과 카드 PNG · 1080×1350")
    add_frame(raw("f_card"), 2.8)

    add_frame(raw("f_home"), 2.2)  # closing loop back to home

    # ===================== ffmpeg encode =====================
    concat = tmp / "list.txt"
    with concat.open("w", encoding="utf-8") as f:
        for fp, dur in shots:
            f.write(f"file '{fp}'\nduration {dur}\n")
        f.write(f"file '{shots[-1][0]}'\n")
    total = sum(d for _, d in shots)
    out_mp4 = DOWNLOADS / "ai-blind-draft-v14-demo.mp4"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat),
        "-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo",
        "-vf", "fps=25,format=yuv420p", "-c:v", "libx264", "-profile:v", "high", "-level", "4.0",
        "-crf", "19", "-preset", "medium", "-movflags", "+faststart",
        "-c:a", "aac", "-b:a", "64k", "-shortest", str(out_mp4),
    ]
    subprocess.run(cmd, check=True)

    # ===================== extract 3 verification frames =====================
    # choose seconds around voice session / report / mobile composite
    marks = [(12.0, "v14-demo-frame-1.png"), (29.2, "v14-demo-frame-2.png"), (38.8, "v14-demo-frame-3.png")]
    for sec, name in marks:
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-ss", f"{sec}", "-i", str(out_mp4),
            "-frames:v", "1", str(DOWNLOADS / name),
        ], check=True)

    probe = subprocess.run([
        "ffprobe", "-v", "error", "-show_entries", "stream=codec_name,width,height,pix_fmt",
        "-show_entries", "format=duration,size", "-of", "json", str(out_mp4),
    ], capture_output=True, text=True, check=True)
    info = json.loads(probe.stdout)
    print(f"storyboard frames: {len(shots)} · planned {total:.1f}s")
    print(json.dumps(info, ensure_ascii=False))
    print(f"wrote downloads/{out_mp4.name} ({out_mp4.stat().st_size // 1024} KB)")
    for _, name in marks:
        f = DOWNLOADS / name
        print(f"wrote downloads/{name} ({f.stat().st_size // 1024} KB)")
    shutil.rmtree(tmp, ignore_errors=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
