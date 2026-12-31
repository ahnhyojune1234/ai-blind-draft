#!/usr/bin/env python3
"""Playwright E2E tests for 「반씩 살기」 v16.2 (desktop 1280×800 + mobile 390×844).

Run (needs playwright + chromium):
    python3 scripts/test_playwright.py

Covers:
  * desktop home: title/hero/one-liner, v16.1 2-column interactive hero (floor plan SVG + 3 sample
    roommate switchers updating score/summary/hot zones + 합의서 열기), 8 situations, 6 GenRank categories,
    first-viewport layout, zero JS errors, no horizontal overflow
  * full 2-person flow over URL hash: my answers → #share → copy link (clipboard) → roommate opens
    #me= link → their 8 answers → result: conflict score, 3-line summary, top-3 area cards,
    GenRank candidates (week + GenRank.com 원본 ↗), rule picker (canvas redraw), budget split half
  * exports: agreement PNG (1080px PNG with signature boxes), duty roster .ics (16 VEVENT, TZID, CRLF),
    1-month review .ics (1 VEVENT + reopen link)
  * localStorage board: save → open → rule check → week duty check → persistence after reload → reset
  * demo presets: 야행성 룸메 (42), 깔끔주의 룸메 (29), 배달파 룸메 (40, budget area has no category → 6 candidates)
  * v16.2 measured risk: 싸움 위험 지수 = Σ(d·w)/Σw with w = 0.5 + r/100 from the GenRank matrix, risk lines,
    candidate coverage badges + 합의 1순위, weekly tracker (next week 2026-12-27), findings section, GenRank links
  * same-device flow (같이 앉아서 이어서 하기)
  * error states: invalid share link, broken b token, empty token, unknown demo, empty board,
    corrupt localStorage board, localStorage unavailable
  * slow / failed GenRank snapshot: loading → slow notice → candidates; aborted fetch → failed banner +
    rules still usable + retry loads candidates
  * static SEO pages: 8 situations, 6 categories, 48 brand pages linked, guide, 404 page
  * GitHub Pages subpath shape (/ai-blind-draft/): home, demo, candidate link, share link keeps subpath
  * mobile 390×844: no overflow, touch targets ≥44px, full quiz→result flow, downloads, board,
    error screen, situation page
"""
from __future__ import annotations

import functools
import http.server
import json
import re
import shutil
import sys
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path
from struct import unpack

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from screenshots_v16 import browser_env, serve, Quiet, Handler  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except Exception as exc:  # pragma: no cover
    print("Playwright가 필요합니다: pip install playwright && python3 -m playwright install chromium", file=sys.stderr)
    raise SystemExit(2) from exc

results: list[tuple[str, bool, str]] = []
LS_BOARD = "banssik.v16.board"


def check(name: str, ok: bool, detail="") -> bool:
    results.append((name, bool(ok), "" if ok else str(detail)[:400]))
    if not ok:
        print("FAIL  " + name + ("  -> " + str(detail)[:400] if detail != "" else ""))
    return bool(ok)


def overflow(page) -> int:
    return page.evaluate("document.documentElement.scrollWidth - window.innerWidth")


def no_overflow(page, label: str) -> None:
    ov = overflow(page)
    check(f"{label}: no horizontal overflow", ov <= 1, ov)


def load(page, url: str, wait_until: str = "networkidle") -> None:
    """Force a fresh document load even when only the hash differs."""
    page.goto("about:blank")
    page.goto(url, wait_until=wait_until)


def attach_errors(page) -> list[str]:
    errs: list[str] = []
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    return errs


def answer_quiz(page, picks: list[int], stage: str = "quiz") -> None:
    """v17.0 quiz: tap option card (1-based) then the sticky [다음] button for each of the 8 questions."""
    for i, pick in enumerate(picks):
        page.wait_for_selector(".quiz .opt", timeout=5000)
        page.locator(".quiz .opt").nth(pick - 1).click()
        page.wait_for_timeout(40)
        page.click("#quiz-next")
        page.wait_for_timeout(60)


def png_size(path: Path) -> tuple[int, int]:
    data = path.read_bytes()
    w, h = unpack(">II", data[16:24])
    return w, h


def contrast_ratio(fg: str, bg: str) -> float:
    """WCAG 2.x contrast ratio between two computed `rgb(...)`/`rgba(...)` color strings."""
    def lum(s: str) -> float:
        r, g, b = (int(x) / 255.0 for x in re.findall(r"\d+", s)[:3])
        def ch(c: float) -> float:
            return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
        return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)
    la, lb = lum(fg), lum(bg)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


BADGE_STYLE_JS = """(sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const s = getComputedStyle(el);
  const isClear = (c) => !c || c === 'transparent' || c === 'rgba(0, 0, 0, 0)';
  let bg = s.backgroundColor, n = el;
  while (isClear(bg) && n.parentElement) { n = n.parentElement; bg = getComputedStyle(n).backgroundColor; }
  return { color: s.color, bg: bg };
}"""


class SlowSnapshotHandler(Handler):
    """Delays data/snapshot.json by 1.6s so the loading + slow notices are observable."""

    def do_GET(self):
        if "data/snapshot.json" in self.path:
            time.sleep(1.6)
        return super().do_GET()


PLAN_TEXT_BOXES_JS = r"""() => {
  const svg = document.querySelector('#hero-plan svg');
  const out = [];
  svg.querySelectorAll('text').forEach(t => {
    const r = t.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    const b = t.getBBox();
    out.push({t: t.textContent, x: b.x, y: b.y, w: b.width, h: b.height});
  });
  return out;
}"""

PLAN_PILL_JS = r"""() => {
  const svg = document.querySelector('#hero-plan svg');
  const issues = [];
  const order = Array.from(svg.querySelectorAll('*'));
  const fxEls = Array.from(svg.querySelectorAll('[data-fx]'));
  const fxIndex = Math.max(...fxEls.map(e => order.indexOf(e)));
  const tagLayer = svg.querySelector('.fx-tag-layer');
  const labLayer = svg.querySelector('.plan-labels');
  const tape = svg.querySelector('.tape-layer');
  if (!tagLayer || !labLayer) return ['missing tag/label layer'];
  if (order.indexOf(tagLayer) < fxIndex) issues.push('fx-tag-layer before fx shapes');
  if (order.indexOf(labLayer) < order.indexOf(tagLayer)) issues.push('plan-labels before fx-tag-layer');
  if (tape && order.indexOf(tape) < order.indexOf(labLayer)) issues.push('tape before labels');
  svg.querySelectorAll('.fx-tag.is-on').forEach(g => {
    const rect = g.querySelector('rect');
    const text = g.querySelector('text');
    const fill = getComputedStyle(rect).fill;
    const rb = rect.getBBox(), tb = text.getBBox();
    if (fill !== 'rgb(250, 249, 246)') issues.push('fx tag fill ' + fill + ' ' + text.textContent);
    if (tb.x < rb.x - 1 || tb.x + tb.width > rb.x + rb.width + 1 || tb.y < rb.y - 1 || tb.y + tb.height > rb.y + rb.height + 1) issues.push('fx text outside rect ' + text.textContent);
  });
  svg.querySelectorAll('.plan-labels .plan-caption, .plan-labels .plan-ghost').forEach(t => {
    const r = t.getBoundingClientRect();
    if (r.width === 0 || r.height === 0) return;
    const g = t.closest('.plan-pill');
    if (!g) { issues.push('caption without pill ' + t.textContent); return; }
    const rect = g.querySelector('rect');
    const rb = rect.getBBox(), tb = t.getBBox();
    if (tb.x < rb.x - 1 || tb.x + tb.width > rb.x + rb.width + 1 || tb.y < rb.y - 1 || tb.y + tb.height > rb.y + rb.height + 1) issues.push('caption outside pill ' + t.textContent);
    const fill = getComputedStyle(rect).fill;
    if (fill !== 'rgb(250, 249, 246)' && fill !== 'rgb(243, 230, 226)') issues.push('caption pill fill ' + fill + ' ' + t.textContent);
  });
  return issues;
}"""


def text_overlaps(boxes):
    hits = []
    for i in range(len(boxes)):
        for j in range(i + 1, len(boxes)):
            a, b = boxes[i], boxes[j]
            ox = min(a["x"] + a["w"], b["x"] + b["w"]) - max(a["x"], b["x"])
            oy = min(a["y"] + a["h"], b["y"] + b["h"]) - max(a["y"], b["y"])
            if ox > 0.5 and oy > 0.5:
                hits.append((a["t"], b["t"], round(ox, 1), round(oy, 1)))
    return hits


def main() -> int:
    snap = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    content = json.loads((ROOT / "src" / "content.json").read_text(encoding="utf-8"))
    areas = content["areas"]
    n_areas = len(areas)
    check("content: 8 life-conflict questions", n_areas == 8, n_areas)
    check("content: 3 sample roommate presets", len(content["presets"]) == 3)
    check("content: 6 GenRank categories tied to areas",
          len({a["category"] for a in areas if a.get("category")}) == 6)
    check("content: every area has 4 options and 3 rules",
          all(len(a["options"]) == 4 and len(a["rules"]) == 3 for a in areas))
    check("content: presets are 8 answers each of 1..4",
          all(len(p["answers"]) == 8 and all(1 <= x <= 4 for x in p["answers"]) for p in content["presets"]))
    app_src = (DIST / "assets" / "app.js").read_text(encoding="utf-8")
    check("v17.0.1 document number: 합의서 문서 번호 uses 제 v17.0.1- (v17.0-/v16.7-/v16.6-/v16.5- removed)",
          "var docNo = '제 v17.0.1-'" in app_src and "제 v17.0-'" not in app_src and "v16.7-" not in app_src and "v16.6-" not in app_src and "v16.5-" not in app_src)
    check("v17.0 app.js: app shell (updateTabs) + carousel (initCarousel/carGo/carSetActive) + quizNext + mini preview present",
          all(fn in app_src for fn in ["function updateTabs", "function initCarousel", "function carGo", "function carSetActive",
                                       "function quizNext", "data-mini-intrusion", "function homeAnchorId"]))
    check("v16.7 app.js: weekly reminder RRULE + last-visit record + derived compare functions present",
          all(fn in app_src for fn in ["function buildWeeklyIcs", "RRULE:FREQ=WEEKLY;BYDAY=MO", "function saveWeeklyIcs",
                                       "function readLast", "function writeLast", "banssik.v16.last",
                                       "function derivedCompareHtml", "function heroDerivedHtml", "function derivedCompare"]))
    check("v16.6 content: every intrusion carries a plan-scale meter + sense unit (도면 추정 · 가정)",
          all(isinstance(i.get("meter"), (int, float)) and "도면 추정" in i.get("sense", "") and "가정" in i.get("sense", "")
              for i in content["intrusions"]))

    httpd, port = serve(DIST)
    base = f"http://127.0.0.1:{port}"
    slow = Quiet(("127.0.0.1", 0), functools.partial(SlowSnapshotHandler, directory=str(DIST)))
    threading.Thread(target=slow.serve_forever, daemon=True).start()
    base_slow = f"http://127.0.0.1:{slow.server_address[1]}"
    sub_root = Path(tempfile.mkdtemp(prefix="bs-subpath-"))
    shutil.copytree(DIST, sub_root / "ai-blind-draft")
    httpd_sub, port_sub = serve(sub_root)
    base_sub = f"http://127.0.0.1:{port_sub}/ai-blind-draft"

    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ============================================================
        # A. Desktop home + full 2-person flow
        # ============================================================
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                                  permissions=["clipboard-read", "clipboard-write"], locale="ko-KR")
        page = ctx.new_page()
        errs = attach_errors(page)
        page.goto(base + "/index.html", wait_until="networkidle")
        page.wait_for_timeout(200)
        check("desktop home: zero JS errors on load", not errs, errs)
        check("desktop home: title", "반씩 살기" in page.title() and "방 규칙 합의서" in page.title(), page.title())
        check("desktop home: h1 = 반씩 살기", page.inner_text(".hero-title").strip() == "반씩 살기")
        check("desktop home: subtitle v16.1 copy",
              "입주 전날 밤, 둘이 3분 만에 끝내는 방 규칙 합의서" in page.inner_text(".hero-sub"), page.inner_text(".hero-sub"))
        check("desktop home: footer keeps tagline 둘이 3분 만에 쓰는 방 규칙 합의서",
              "둘이 3분 만에 쓰는 방 규칙 합의서" in page.inner_text(".site-foot"))
        check("desktop home: one-line explainer visible",
              "생활 패턴 8가지" in page.inner_text(".hero-line") and "서명란 있는 방 규칙 합의서" in page.inner_text(".hero-line"))
        check("desktop home: start paths in first viewport (#sim-link·#court-btn in the quickstart row + 데스크톱 상단 탭 합의 → #start; flow CTA #home-cta sits at the end of the content)",
              page.locator("#sim-link").is_visible() and page.locator("#sim-link").bounding_box()["y"] < 800
              and page.locator("#court-btn").is_visible() and page.locator("#court-btn").bounding_box()["y"] < 800
              and page.locator('.top-tabs a[data-tab-link="agree"]').is_visible()
              and page.evaluate("getComputedStyle(document.getElementById('home-cta')).position") == "static")
        check("desktop home: 3 sample presets in first viewport",
              page.locator(".preset").count() == 3 and all(page.locator(".preset").nth(i).is_visible() for i in range(3)))
        check("desktop home: preset names",
              [page.inner_text(f"#preset-{pid} .preset-name") for pid in ("owl", "clean", "delivery")]
              == ["야행성 룸메", "깔끔주의 룸메", "배달파 룸메"])
        check("desktop home: 8 situation links", page.locator(".sit-link").count() == 8)
        check("desktop home: 6 GenRank category blocks with direct GenRank.com links",
              page.locator("#data .cat-block").count() == 6
              and page.locator('#data a[href^="https://www.genrank.com/"]').count() >= 72,
              page.locator('#data a[href^="https://www.genrank.com/"]').count())
        check("desktop home: static content shows GenRank week 2026-12-20", "2026-12-20" in page.inner_text("#data"))
        no_overflow(page, "desktop home")

        # ---- v17.0 대형 앱 셸: 중앙 정렬 앱 컨테이너 + 데스크톱 상단 탭 (하단 탭바는 모바일 전용)
        home_box = page.locator(".app-home .wrap").bounding_box()
        sim_box = page.locator("#simulator").bounding_box()
        check("v17.0 desktop: centered app container (≤760px) for the home tab, simulator tab section below it",
              home_box["width"] <= 760 and abs((home_box["x"] + home_box["width"] / 2) - 640) <= 2
              and sim_box["y"] >= home_box["y"] + home_box["height"] - 1,
              (home_box, sim_box))
        topbar_box = page.locator("#topbar").bounding_box()
        check("v17.0 desktop: 51px sticky topbar with brand + version chip + 4 top tabs (bottom tab bar hidden on desktop)",
              page.inner_text("#topbar .brand").strip() == "반씩 살기"
              and "v17.0.1 · 2026-12-20" in page.inner_text("#top-chip")
              and 48 <= topbar_box["height"] <= 52
              and page.evaluate("getComputedStyle(document.getElementById('topbar')).position") == "sticky"
              and page.locator(".top-tabs a").count() == 4
              and page.locator(".top-tabs a").first.is_visible()
              and not page.locator("#tabbar").is_visible()
              and [page.locator(".top-tabs a").nth(i).inner_text().strip() for i in range(4)] == ["홈", "침범", "합의", "판결"],
              (topbar_box, page.inner_text("#top-chip")))
        check("hero: floor plan SVG visible with 8 zones and 3 hot zones (sleep, noise, chores)",
              page.locator("#hero-plan svg").is_visible() and page.locator("#hero-plan .zone").count() == 8
              and page.eval_on_selector_all("#hero-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["sleep", "noise", "chores"])
        check("hero: default simulator score 51 / 100 (base 42 + 2 intrusions) + band + 3-line summary",
              page.inner_text("#hero-score").strip() == "51" and "규칙이 필요한 사이" in page.inner_text("#hero-band")
              and page.locator("#hero-summary li").count() == 3
              and page.inner_text("#hero-sim-note").strip() == "기본 42 · 침범 2개 켬 → 51 · 침대 1에 닿은 침범 2곳",
              page.inner_text("#hero-sim-note"))
        check("hero: risk note shows measured weights (수면 w 0.74 · 빨래·쓰레기 w 0.67 · 소음 w 0.55)",
              "수면 w 0.74" in page.inner_text("#hero-risk-note") and "빨래·쓰레기 w 0.67" in page.inner_text("#hero-risk-note"))
        check("home: findings section has 5 computed findings + formulas + GenRank source links",
              page.locator("#findings .finding").count() == 5 and page.locator("#findings .finding-formula").count() == 5
              and "48개 중 28개" in page.inner_text("#findings"))
        # ---- v16.5 숫자 바로 옆 GenRank.com 원본 직링크 (발견 카드 · 시뮬레이터)
        fin_inline = page.locator("#findings .finding h3 a.num-src, #findings .finding-body a.num-src")
        check("v16.5 findings: measured numbers are clickable GenRank.com original links right on the number",
              fin_inline.count() == 29
              and all(fin_inline.nth(i).get_attribute("href").startswith("https://www.genrank.com/") for i in range(fin_inline.count()))
              and "0개" in page.locator("#finding-1 h3 a.num-src").first.inner_text(), fin_inline.count())
        sim_src = page.locator("#hero-summary li a.num-src.sim-src")
        check("v16.5 hero summary: GenRank.com original link sits right next to each measured weight number",
              sim_src.count() == 3
              and all(sim_src.nth(i).get_attribute("href").startswith("https://www.genrank.com/ko-kr/c/") for i in range(3))
              and "침범 강도 85 × w 0.739 = 62.8" in page.locator("#hero-summary li").first.inner_text()
              and "수면 용품 원본" in sim_src.first.inner_text(), sim_src.count())
        note_src = page.locator("#hero-risk-note a.num-src")
        check("v16.5 hero risk note: each of the 3 measured weights is a GenRank.com original link",
              note_src.count() == 3
              and all(note_src.nth(i).get_attribute("href").startswith("https://www.genrank.com/ko-kr/c/") for i in range(3)))

        # ---- v16.7 교차 파생 지표 — 홈 #derived + 시뮬레이터 비교 줄
        der_txt = page.inner_text("#hero-derived-compare")
        check("v16.7 home hero: unweighted(단순 평균) vs weighted compare line (51 → 51, top-3 수면·소음·손님·귀가 → 수면·소음·빨래·쓰레기)",
              "가중치 미적용(단순 평균)" in der_txt and "51점" in der_txt
              and "수면 · 소음 · 손님·귀가" in der_txt and "수면 · 소음 · 빨래·쓰레기" in der_txt
              and "빨래·쓰레기 3순위" in der_txt, der_txt)
        check("v16.7 home #derived: 6-category cross table + 3 sample comparisons + 4^8 corpus check + GenRank links",
              page.locator("#derived .derived-table").count() == 2
              and page.locator("#derived .derived-table").nth(0).locator("tbody tr").count() == 6
              and page.locator("#derived .derived-table").nth(1).locator("tbody tr").count() == 3
              and "44,111" in page.inner_text("#derived") and "16,166" in page.inner_text("#derived")
              and "38,285" in page.inner_text("#derived") and "484" in page.inner_text("#derived")
              and "65,535" in page.inner_text("#derived") and "단순 평균 1순위가 실측 가중에서 바뀌는 답" in page.inner_text("#derived")
              and page.locator('#derived .src-link[href^="https://www.genrank.com/ko-kr/c/"]').count() == 6
              and page.locator('#derived a[href^="https://www.genrank.com/ko-kr/c/"]').count() == 7
              and "답 차이 29 < 33인데도 수면이 1순위로 역전" in page.inner_text("#derived")
              and page.inner_text("#derived").find("답 차이 29 < 33인데도 수면이 1순위로 역전") < page.inner_text("#derived").find("가중치 미적용(단순 평균) vs 실측 가중 w — 실제 2인 응답"))

        # ---- v16.6 도면 색 절제 — 무채색 기본 도면 + 침대 1에 닿은 활성 침범만 #b91c1c
        RED = "rgb(185, 28, 28)"
        plan_colors = page.evaluate("""() => {
          const cs = (el, prop) => el ? getComputedStyle(el)[prop] : null;
          const q = (s) => document.querySelector(s);
          return {
            standHit: q('#hero-plan [data-fx=stand]').classList.contains('is-hit'),
            vacuumHit: q('#hero-plan [data-fx=vacuum]').classList.contains('is-hit'),
            fanStroke: cs(q('#hero-plan [data-fx=stand] .fx-light'), 'stroke'),
            fanFill: cs(q('#hero-plan [data-fx=stand] .fx-light'), 'fill'),
            sleepStroke: cs(q('#hero-plan [data-zone=sleep] .zone-bg.b1'), 'stroke'),
            bed1Stroke: cs(q('#hero-plan [data-zone=sleep] .plan-obj.b1'), 'stroke'),
            bed2Stroke: cs(q('#hero-plan [data-zone=sleep] .plan-obj.b2'), 'stroke'),
            noiseStroke: cs(q('#hero-plan [data-zone=noise] .zone-bg'), 'stroke'),
            choresStroke: cs(q('#hero-plan [data-zone=chores] .zone-bg'), 'stroke'),
            tapeFill: cs(q('#hero-plan .fx-tape rect'), 'fill'),
            chipOnBg: cs(q('#chip-stand'), 'backgroundColor'),
            chipOnColor: cs(q('#chip-stand'), 'color'),
            chipOffBg: cs(q('#chip-chicken'), 'backgroundColor'),
            chipOffBorder: cs(q('#chip-chicken'), 'borderTopColor'),
            chipOffColor: cs(q('#chip-chicken'), 'color'),
            sleepTagFill: cs(q('#hero-plan [data-lzone=sleep] .zone-tag rect'), 'fill'),
            noiseTagFill: cs(q('#hero-plan [data-lzone=noise] .zone-tag rect'), 'fill'),
            bed1Caption: cs(q('#hero-plan [data-lzone=sleep] .cap-b1'), 'fill'),
            bed2Caption: cs(q('#hero-plan [data-lzone=sleep] .plan-pill:not(.plan-cap-bed1) .plan-caption'), 'fill'),
          };
        }""")
        check("v16.6 color restraint: default plan is achromatic except 침대 1 hit — red fan/sleep bed1/tape only",
              plan_colors["standHit"] and plan_colors["vacuumHit"]
              and plan_colors["fanStroke"] == RED and plan_colors["fanFill"] == "rgba(185, 28, 28, 0.14)"
              and plan_colors["sleepStroke"] == RED and plan_colors["bed1Stroke"] == RED
              and plan_colors["bed2Stroke"] == "rgb(24, 24, 22)"
              and plan_colors["noiseStroke"] == "rgb(110, 107, 100)"
              and plan_colors["choresStroke"] == "rgb(110, 107, 100)"
              and plan_colors["tapeFill"] == RED
              and plan_colors["sleepTagFill"] == RED and plan_colors["noiseTagFill"] == "rgb(74, 71, 65)"
              and plan_colors["bed1Caption"] == RED, plan_colors)
        check("v16.6 chip contrast: active #b91c1c + white text (≥5.5:1), inactive paper + dark 2px border",
              plan_colors["chipOnBg"] == RED and plan_colors["chipOnColor"] == "rgb(255, 255, 255)"
              and contrast_ratio(plan_colors["chipOnColor"], plan_colors["chipOnBg"]) >= 5.5
              and plan_colors["chipOffBg"] == "rgb(250, 249, 246)" and plan_colors["chipOffBorder"] == "rgb(110, 107, 100)"
              and plan_colors["chipOffColor"] == "rgb(24, 24, 22)"
              and page.eval_on_selector("#chip-chicken", "e => getComputedStyle(e).borderTopWidth") == "2px",
              (plan_colors["chipOnBg"], plan_colors["chipOffBorder"]))
        check("v16.6 sense units: summary lines carry plan-scale distance estimates + assumption note; GenRank is w only",
              "침대 1까지 2.2m(도면 추정) · 다시 잠들기 20분 가정" in page.inner_text("#hero-summary")
              and "침대 1까지 0.9m(도면 추정) · 아침 수면 40분 줄어듦 가정" in page.inner_text("#hero-summary")
              and page.locator("#hero-summary .sense-unit").count() == 2
              and "GenRank 실측은 가중치 w뿐" in page.inner_text("#hero-sense-note")
              and "추정치와 가정 예시" in page.inner_text("#hero-sense-note")
              and "도면 눈금" in page.inner_text("#hero-sense-note"))
        page.wait_for_timeout(50)
        check("home: week tracker shows this week 2026-12-20 and next week 2026-12-27 + refresh workflow",
              "2026-12-20" in page.inner_text("#week") and "2026-12-27" in page.inner_text("#week")
              and "refresh-data.yml" in page.inner_text("#week"))
        check("home: trouble table lists empty / slow / 8s timeout / link / court ledger / copy fallback / last-visit states (12 rows)",
              page.locator("#trouble tbody tr").count() == 12 and "1.2초" in page.inner_text("#trouble")
              and "8초 타임아웃" in page.inner_text("#trouble") and "판결 장부" in page.inner_text("#trouble")
              and "단톡방 문구 복사 실패" in page.inner_text("#trouble")
              and "지난 기록 손상" in page.inner_text("#trouble"))
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(100)
        open_box = page.locator("#agree-open").bounding_box()
        cta_box = page.locator("#home-cta").bounding_box()
        qs_box_d = page.locator("#quickstart").bounding_box()
        check("v17.0.1 desktop: #home-cta flows below the home content (position static — no fixed bottom bar floating over #quickstart or its button row); #agree-open → #demo=owl",
              page.get_attribute("#agree-open", "href") == "#demo=owl"
              and page.locator("#start-btn").is_visible()
              and page.inner_text("#start-btn").strip() == "내 답 고르기 시작 · 3분"
              and page.locator("#start-btn").bounding_box()["height"] >= 52
              and page.evaluate("getComputedStyle(document.getElementById('home-cta')).position") == "static"
              and cta_box["y"] >= qs_box_d["y"] + qs_box_d["height"] - 1 and cta_box["y"] > 800,
              (cta_box, open_box, qs_box_d))
        cover = page.evaluate("""() => {
          const res = {};
          for (const id of ["sim-link", "board-btn", "court-btn"]) {
            const el = document.getElementById(id);
            if (!el) { res[id] = "missing"; continue; }
            el.scrollIntoView({ block: "center", behavior: "instant" });
            const r = el.getBoundingClientRect();
            const hit = document.elementFromPoint(r.left + r.width / 2, r.top + r.height / 2);
            res[id] = !!hit && (hit === el || el.contains(hit));
          }
          const cta = document.getElementById("home-cta");
          res.ctaPosition = getComputedStyle(cta).position;
          return res;
        }""")
        check("v17.0.1 desktop: quickstart button row (#sim-link, #board-btn, #court-btn) is fully clickable — no sticky CTA covers it (document.elementFromPoint hits each button)",
              all(cover[k] is True for k in ("sim-link", "board-btn", "court-btn")) and cover["ctaPosition"] == "static", cover)
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(120)

        # ---- v17.0 첫 화면 (Above-the-fold 앱 홈): 2줄 헤드라인 + 큰 실측 숫자 카드 + 미니 침범 미리보기
        title_box = page.locator(".hero-title").bounding_box()
        kn_box = page.locator("#hero-numbers").bounding_box()
        qs_box = page.locator("#quickstart").bounding_box()
        check("v17.0 home above-the-fold: headline → big numbers card (#hero-numbers: 수면 0개 · r 23.9 · 484조합) → mini preview card (#quickstart)",
              title_box["y"] < kn_box["y"] < qs_box["y"]
              and "0개" in page.inner_text("#home-stats") and "r 23.9" in page.inner_text("#home-stats") and "484조합" in page.inner_text("#home-stats")
              and "수면 용품" in page.inner_text("#home-stats")
              and page.locator("#mini-plan svg").is_visible() and page.locator("#quickstart [data-mini-intrusion]").count() == 3
              and page.inner_text("#mini-score").strip() == "51", (title_box, kn_box, qs_box))
        check("v17.0 mini preview: tapping 치킨 mirrors the shared simulator engine (#mini-score 55, 침대 1 invaded, #hero-score 55) and toggling back returns 51",
              True)
        page.locator("#mini-chicken").click()
        page.wait_for_timeout(150)
        mini_on = page.evaluate("""() => ({
          mini: document.getElementById('mini-score').textContent.trim(),
          hero: document.getElementById('hero-score').textContent.trim(),
          inv: document.getElementById('mini-plan').classList.contains('is-invaded'),
          pressed: document.getElementById('mini-chicken').getAttribute('aria-pressed'),
          bedStroke: getComputedStyle(document.querySelector('#mini-plan .mp-bed1')).stroke
        })""")
        page.locator("#mini-chicken").click()
        page.wait_for_timeout(150)
        mini_off = page.evaluate("""() => ({
          mini: document.getElementById('mini-score').textContent.trim(),
          inv: document.getElementById('mini-plan').classList.contains('is-invaded'),
          pressed: document.getElementById('mini-chicken').getAttribute('aria-pressed')
        })""")
        results.pop()  # replace the placeholder check above with the real result
        check("v17.0 mini preview: tapping 치킨 mirrors the shared simulator engine (#mini-score 55, 침대 1 stroked #b91c1c, #hero-score 55) and toggling back returns 51",
              mini_on["mini"] == "55" and mini_on["hero"] == "55" and mini_on["inv"] is True and mini_on["pressed"] == "true"
              and mini_on["bedStroke"] == RED
              and mini_off["mini"] == "51" and mini_off["pressed"] == "false"
              and mini_off["inv"] is True, (mini_on, mini_off))

        # ---- v16.4 똑똑 방 문 (원버튼 노크) — v17.0 숫자 카드 안, 제목 아래
        knock_box = page.locator("#knock").bounding_box()
        check("v17.0 knock: closed door card sits inside the numbers card #hero-numbers below the title, in the first viewport",
              page.locator("#knock svg.knock-door-svg").is_visible()
              and page.locator("#knock-door-panel").is_visible()
              and kn_box["y"] <= knock_box["y"] and knock_box["y"] + knock_box["height"] <= kn_box["y"] + kn_box["height"]
              and knock_box["y"] + knock_box["height"] <= 800,
              (knock_box, title_box))
        finding = page.inner_text("#knock-finding")
        check("v16.4 knock: one-line reversal finding matches snapshot (sleep 0 brands on all 6 surfaces, r 23.9 top)",
              "수면 용품" in finding and "6개 화면" in finding and "0개" in finding
              and "AI 사각지대 1위" in finding and "r 23.9" in finding and "1위" in finding, finding)
        check("v16.4 knock: single button 똑똑, 방 침범 바로 보기 + GenRank source foot",
              page.inner_text("#knock-btn").strip() == "똑똑, 방 침범 바로 보기"
              and "출처: GenRank.com" in page.inner_text("#knock-foot") and "2026-12-20" in page.inner_text("#knock-foot")
              and page.get_attribute("#knock-btn", "aria-expanded") == "false")
        check("v16.4 knock: door panel has a CSS transition (0.55s) before the click",
              page.eval_on_selector("#knock-door-panel", "e => getComputedStyle(e).transitionDuration") == "0.55s")
        page.click("#knock-btn")
        page.wait_for_timeout(1300)
        demo_top = page.evaluate("Math.round(document.getElementById('hero-demo').getBoundingClientRect().top)")
        check("v16.4 knock: click opens the door (is-open + rotateY transform) and scrolls/focuses #hero-demo",
              "is-open" in (page.get_attribute("#knock", "class") or "")
              and page.get_attribute("#knock-btn", "aria-expanded") == "true"
              and page.eval_on_selector("#knock-door-panel", "e => getComputedStyle(e).transform") != "none"
              and page.evaluate("document.activeElement && document.activeElement.id") == "hero-demo"
              and -5 <= demo_top <= 80, (page.get_attribute("#knock", "class"), demo_top))

        # v16.4 knock with prefers-reduced-motion: no transition, immediate scroll + focus
        rmctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR", reduced_motion="reduce")
        rmp = rmctx.new_page()
        rmp.goto(base + "/index.html", wait_until="networkidle")
        rmp.wait_for_timeout(150)
        check("v16.4 knock: prefers-reduced-motion removes the door transition (0s)",
              rmp.eval_on_selector("#knock-door-panel", "e => getComputedStyle(e).transitionDuration") == "0s")
        rmp.click("#knock-btn")
        rmp.wait_for_timeout(120)
        check("v16.4 knock reduced-motion: door opens immediately and #hero-demo is focused without waiting",
              "is-open" in (rmp.get_attribute("#knock", "class") or "")
              and rmp.evaluate("document.activeElement && document.activeElement.id") == "hero-demo"
              and rmp.evaluate("Math.round(document.getElementById('hero-demo').getBoundingClientRect().top)") <= 80)
        rmctx.close()
        page.evaluate("window.scrollTo(0, 0)")
        page.wait_for_timeout(80)
        # ---- v16.5 문 버튼 바로 아래: 6개 카테고리 미니 요약 (숫자가 GenRank.com 원본 직링크) + 바로 이동 링크
        cat_links = page.locator("#knock-cats a[target=_blank]")
        check("v16.5 knock-cats: 6 category measured-r links right under the door button + direct jump links",
              page.locator("#knock-cats").is_visible() and cat_links.count() == 6
              and all(cat_links.nth(i).get_attribute("href").startswith("https://www.genrank.com/ko-kr/c/") for i in range(6))
              and page.locator("#knock-cats a[href='#data']").count() == 1
              and page.locator("#knock-cats a[href='#start']").count() == 1
              and "6개 카테고리 실측 위험 r" in page.inner_text("#knock-cats")
              and "23.9" in page.inner_text("#knock-cats") and "16.8" in page.inner_text("#knock-cats"), cat_links.count())
        cat_box = page.locator("#knock-cats").bounding_box()
        btn_box = page.locator("#knock-btn").bounding_box()
        qs_top = page.locator("#quickstart").bounding_box()["y"]
        check("v17.0 knock-cats: sits directly below the door button inside the numbers card, above the mini preview card",
              0 <= cat_box["y"] - (btn_box["y"] + btn_box["height"]) <= 40 and cat_box["y"] < qs_top,
              (btn_box, cat_box, qs_top))
        # ---- v17.0.1 데이터 새 쓰임 + GenRank 연결: 숫자 카드 3스탯·파생 훅·미니 미리보기 원본 링크
        stat_links = page.locator("#home-stats a.stat-link")
        check("v17.0.1 hero stats: all 3 big numbers are clickable GenRank.com original links (0개·r 23.9 → sleep category, 484조합 → methodology) + derived hook + mini preview source link",
              stat_links.count() == 3
              and stat_links.nth(0).get_attribute("href") == "https://www.genrank.com/ko-kr/c/products-health-sleep"
              and stat_links.nth(1).get_attribute("href") == "https://www.genrank.com/ko-kr/c/products-health-sleep"
              and stat_links.nth(2).get_attribute("href") == "https://www.genrank.com/methodology?hl=ko"
              and all(stat_links.nth(i).get_attribute("target") == "_blank" for i in range(3))
              and "GenRank.com 원본은 카테고리별 순위뿐" in page.inner_text("#derived-hook")
              and "65,536개 답 조합" in page.inner_text("#derived-hook") and "484조합" in page.inner_text("#derived-hook")
              and page.locator("#derived-hook a[href='#derived']").count() == 1
              and page.locator("#quickstart #qs-src").get_attribute("href") == "https://www.genrank.com/ko-kr/c/products-health-sleep"
              and "GenRank.com 원본" in page.inner_text("#qs-src")
              and "GenRank.com 원본" in page.inner_text("#knock-foot"))

        # ---- v16.3 10초 방 침범 시뮬레이터
        check("sim: 6 intrusion chips with Korean labels",
              page.locator("#hero-chips [data-intrusion]").count() == 6
              and [page.inner_text(f"#chip-{cid} .chip-label") for cid in ("chicken", "vacuum", "stand", "friends", "ramyeon", "video")]
              == ["새벽 2시 치킨", "주말 아침 청소기", "새벽 스탠드", "친구 3명 외박", "창문 닫고 라면", "이어폰 안 낀 영상"])
        check("sim: default chips stand + vacuum pressed, fx groups on (light fan + noise rings)",
              page.get_attribute("#chip-stand", "aria-pressed") == "true" and page.get_attribute("#chip-vacuum", "aria-pressed") == "true"
              and page.get_attribute("#chip-chicken", "aria-pressed") == "false"
              and page.eval_on_selector_all("#hero-plan [data-fx].is-on", "els => els.map(e => e.dataset.fx)") == ["vacuum", "stand"]
              and page.locator("#hero-plan [data-fx=stand] .fx-light").count() == 1
              and page.locator("#hero-plan [data-fx=vacuum] .fx-wave").count() == 7)
        check("sim: red caution tape 붙음 on 침대 1 with 충돌 text + sleep zone is-invaded",
              page.text_content("#tape-bed1-text") == "침대 1 충돌 ×2"
              and page.eval_on_selector("#tape-bed1", "e => e.classList.contains('is-on')")
              and page.eval_on_selector("#hero-plan [data-zone=sleep]", "e => e.classList.contains('is-invaded')"))
        check("sim: default summary lines quote intrusion strength x w and 2 clauses recommended",
              "새벽 스탠드 — 조명 부채꼴이 침대 1까지 · 침범 강도 85 × w 0.739 = 62.8" in page.inner_text("#hero-summary")
              and "주말 아침 청소기 — 소음 파동이 침대 1까지 · 침범 강도 85 × w 0.546 = 46.4" in page.inner_text("#hero-summary")
              and page.locator("#hero-clause-list li").count() == 2 and "늦게 자는 사람은 스탠드·이어폰만" in page.inner_text("#hero-clause"))
        first_summary = page.inner_text("#hero-summary")
        page.click("#chip-chicken")
        page.wait_for_timeout(80)
        check("sim: + 새벽 2시 치킨 → score 55, smell waves on, tape ×3, food enters top-3 summary",
              page.inner_text("#hero-score").strip() == "55" and page.get_attribute("#chip-chicken", "aria-pressed") == "true"
              and "chicken" in page.eval_on_selector_all("#hero-plan [data-fx].is-on", "els => els.map(e => e.dataset.fx)")
              and page.text_content("#tape-bed1-text") == "침대 1 충돌 ×3"
              and "새벽 2시 치킨" in page.inner_text("#hero-summary") and page.locator("#hero-clause-list li").count() == 3)
        check("sim: summary and clause count update immediately",
              page.inner_text("#hero-summary") != first_summary and "3개" in page.inner_text(".hero-clause-kicker"))
        check("v16.6 sense units: 새벽 2시 치킨 line adds 도면 추정 2.8m + 냄새로 15분 가정",
              "침대 1까지 2.8m(도면 추정) · 냄새로 다시 잠들기 15분 가정" in page.inner_text("#hero-summary")
              and page.locator("#hero-summary .sense-unit").count() == 3)
        der_txt2 = page.inner_text("#hero-derived-compare")
        check("v16.7 simulator: derived compare line follows chips (단순 평균 54점 → 실측 가중 55점, 같은 1~3순위)",
              "가중치 미적용(단순 평균)" in der_txt2 and "54점" in der_txt2 and "55점" in der_txt2
              and "수면 · 소음 · 야식·배달" in der_txt2 and der_txt2 != der_txt, der_txt2)
        page.click("#chip-chicken")
        page.wait_for_timeout(60)
        check("sim: toggling 치킨 off returns to 51 and ×2 tape",
              page.inner_text("#hero-score").strip() == "51" and page.text_content("#tape-bed1-text") == "침대 1 충돌 ×2")
        page.click("#chip-reset")
        page.wait_for_timeout(80)
        check("sim: 모두 끄기 → base 42, no fx, tape hidden, 0 hits, clause empty note",
              page.inner_text("#hero-score").strip() == "42"
              and page.locator("#hero-plan [data-fx].is-on").count() == 0
              and not page.eval_on_selector("#tape-bed1", "e => e.classList.contains('is-on')")
              and page.eval_on_selector("#hero-plan [data-zone=sleep]", "e => !e.classList.contains('is-invaded')")
              and page.inner_text("#hero-sim-note").strip() == "기본 42 · 침범 0개 켬 → 42 · 침대 1에 닿은 침범 0곳"
              and "침범 칩을 누르면" in page.inner_text("#hero-clause"))
        page.click("#preset-clean")
        page.wait_for_timeout(80)
        check("hero: 깔끔주의 switch → score 29, hot zones sleep/clean/chores, band 조금만 맞추면 편한 사이",
              page.inner_text("#hero-score").strip() == "29"
              and page.eval_on_selector_all("#hero-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["sleep", "clean", "chores"]
              and "조금만 맞추면 편한 사이" in page.inner_text("#hero-band"))
        check("hero: summary lines update, agree CTA → #demo=clean, aria-pressed moves",
              page.inner_text("#hero-summary") != first_summary and page.get_attribute("#agree-open", "href") == "#demo=clean"
              and page.get_attribute("#preset-clean", "aria-pressed") == "true"
              and page.get_attribute("#preset-owl", "aria-pressed") == "false")
        page.click("#preset-delivery")
        page.wait_for_timeout(80)
        check("hero: 배달파 switch → score 40, hot zones budget/food/guest",
              page.inner_text("#hero-score").strip() == "40"
              and page.eval_on_selector_all("#hero-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["budget", "food", "guest"]
              and page.get_attribute("#agree-open", "href") == "#demo=delivery")
        page.click("#preset-owl")
        page.wait_for_timeout(80)

        # ---- v16.3 single intrusion chips on the default owl sample (chips off)
        single = [("stand", "48", "조명 충돌", True), ("vacuum", "47", "소음 충돌", True),
                  ("video", "47", "음파 충돌", True), ("chicken", "47", "냄새 충돌", True),
                  ("friends", "46", "침대 1 충돌", False), ("ramyeon", "45", "침대 1 충돌", False)]
        single_ok = True
        single_detail = []
        for cid, want_score, want_tape, want_hit in single:
            page.click(f"#chip-{cid}")
            page.wait_for_timeout(60)
            got = (page.inner_text("#hero-score").strip(), page.text_content("#tape-bed1-text"),
                   page.eval_on_selector("#tape-bed1", "e => e.classList.contains('is-on')"),
                   page.eval_on_selector("#hero-plan [data-fx].is-on", f"e => e.dataset.fx === '{cid}'"))
            single_detail.append((cid, got))
            if got[0] != want_score or got[1] != want_tape or got[2] is not want_hit or got[3] is not True:
                single_ok = False
            page.click(f"#chip-{cid}")
            page.wait_for_timeout(40)
        check("sim: each of 6 chips alone → expected score, fx on, tape only when it reaches 침대 1", single_ok, single_detail)
        check("sim: after single-chip sweep back to base 42, zero fx",
              page.inner_text("#hero-score").strip() == "42" and page.locator("#hero-plan [data-fx].is-on").count() == 0)

        # ---- v16.4 4방향 빠른 선택 (OK / 상관없음 / 곤란 / 절대 안 돼 ×3) — state: fx={}, preset owl, base 42
        dirs = ("up", "left", "right", "down")
        check("quick: 4 direction buttons with the exact labels OK / 상관없음 / 곤란 / 절대 안 돼 ×3",
              [page.inner_text(f"#quick-{d} .qd-label").strip() for d in ("right", "down", "left", "up")]
              == ["OK ×1", "상관없음 0×", "곤란 ×2", "절대 안 돼 ×3"],
              [page.inner_text(f"#quick-{d} .qd-label") for d in dirs])
        check("quick: every direction button is a ≥ 44px tap target",
              all(page.locator(f"#quick-{d}").bounding_box()["height"] >= 44 and page.locator(f"#quick-{d}").bounding_box()["width"] >= 44 for d in dirs),
              [(d, page.locator(f"#quick-{d}").bounding_box()) for d in dirs])
        qc = page.locator("#quick-card").bounding_box()
        qu = page.locator("#quick-up").bounding_box()
        qd = page.locator("#quick-down").bounding_box()
        ql = page.locator("#quick-left").bounding_box()
        qr = page.locator("#quick-right").bounding_box()
        check("quick: cross layout — up above card, down below, left/right on the sides",
              qu["y"] + qu["height"] <= qc["y"] + 1 and qd["y"] >= qc["y"] + qc["height"] - 1
              and ql["x"] + ql["width"] <= qc["x"] + 1 and qr["x"] >= qc["x"] + qc["width"] - 1,
              (qu, qc, qd, ql, qr))
        check("quick: initial card is situation 1 / 6 새벽 2시 치킨 (basic strength 90) + empty status",
              page.inner_text("#quick-progress").strip() == "상황 1 / 6"
              and page.inner_text("#quick-card-label").strip() == "새벽 2시 치킨"
              and "기본 침범 강도 90" in page.inner_text("#quick-card-no")
              and "아직 고른 상황이 없어요" in page.inner_text("#quick-status")
              and page.inner_text("#quick-log").strip() == "고른 결과: 아직 없음")

        # OK ×1 on 새벽 2시 치킨 (mult 1, c 90, w 0.553) → 42 → 47
        page.click("#quick-right")
        page.wait_for_timeout(120)
        check("quick: OK ×1 on 치킨 → score 47, clause + summary show 침범 강도 90 × w 0.553 = 49.8",
              page.inner_text("#hero-score").strip() == "47"
              and page.eval_on_selector("#hero-plan [data-zone=sleep]", "e => e.classList.contains('is-invaded')")
              and page.text_content("#tape-bed1-text") == "냄새 충돌"
              and "90 × w 0.553 = 49.8" in page.inner_text("#hero-summary")
              and page.locator("#hero-clause-list li").count() == 1
              and "새벽 2시 치킨" in page.inner_text("#hero-clause"))
        check("quick: after answering, card advances to 2 / 6 주말 아침 청소기 and the answer log updates",
              page.inner_text("#quick-progress").strip() == "상황 2 / 6"
              and page.inner_text("#quick-card-label").strip() == "주말 아침 청소기"
              and "새벽 2시 치킨 OK ×1" in page.inner_text("#quick-log")
              and "지금 싸움 위험 지수 47 / 100" in page.inner_text("#quick-status"))
        # 절대 안 돼 ×3 on 주말 아침 청소기 (c 85, w 0.546) → 85×3×0.546 = 139.2
        page.click("#quick-up")
        page.wait_for_timeout(120)
        check("quick: 절대 안 돼 ×3 on 청소기 → weight tripled (침범 강도 85×3 × w 0.546 = 139.2), clause ×3 shown",
              "침범 강도 85×3 × w 0.546 = 139.2" in page.inner_text("#hero-summary")
              and "주말 아침 청소기 ×3" in page.inner_text("#hero-clause")
              and page.locator("#hero-clause-list li").count() == 2
              and page.inner_text("#quick-progress").strip() == "상황 3 / 6"
              and "절대 안 돼 ×3" in page.inner_text("#quick-log"),
              page.inner_text("#hero-summary"))
        page.click("#quick-reset")
        page.wait_for_timeout(120)
        check("quick: 지우기 resets to the default chips (stand + vacuum → 51), card 1 / 6, empty log",
              page.inner_text("#hero-score").strip() == "51"
              and page.inner_text("#quick-progress").strip() == "상황 1 / 6"
              and page.inner_text("#quick-log").strip() == "고른 결과: 아직 없음"
              and page.get_attribute("#quick-up", "aria-pressed") == "false"
              and page.eval_on_selector_all("#hero-plan [data-fx].is-on", "els => els.map(e => e.dataset.fx)") == ["vacuum", "stand"])

        # 절대 안 돼 ×3 vs 곤란 ×2 vs OK ×1 on the same situation (from the default 51 state)
        page.click("#quick-up")
        page.wait_for_timeout(120)
        check("quick: 절대 안 돼 ×3 on 치킨 (default chips) → score 69, tape ×3, is-invaded, 3 clauses, ×3 in clause",
              page.inner_text("#hero-score").strip() == "69"
              and page.text_content("#tape-bed1-text") == "침대 1 충돌 ×3"
              and page.eval_on_selector("#hero-plan [data-zone=sleep]", "e => e.classList.contains('is-invaded')")
              and page.locator("#hero-clause-list li").count() == 3
              and "새벽 2시 치킨 ×3" in page.inner_text("#hero-clause")
              and "침범 강도 90×3 × w 0.553 = 149.3" in page.inner_text("#hero-summary"))
        check("quick: chip button shares the same engine state (치킨 chip is pressed, ×3 label active in log)",
              page.get_attribute("#chip-chicken", "aria-pressed") == "true"
              and "새벽 2시 치킨 절대 안 돼 ×3" in page.inner_text("#quick-log")
              and "침대 1 경고 켜짐" in page.inner_text("#quick-status"))
        # toggling the chip off clears the quick answer for that situation
        page.click("#chip-chicken")
        page.wait_for_timeout(100)
        check("quick: toggling the 치킨 chip off drops ×3 back to default 51 and clears its quick answer",
              page.inner_text("#hero-score").strip() == "51"
              and page.inner_text("#quick-log").strip() == "고른 결과: 아직 없음"
              and page.get_attribute("#quick-up", "aria-pressed") == "false")
        page.click("#quick-reset")
        page.wait_for_timeout(100)
        page.click("#quick-left")
        page.wait_for_timeout(120)
        check("quick: 곤란 ×2 on 치킨 → score 62 (between OK 55 and 절대 안 돼 69), 침범 강도 90×2 = 99.5",
              page.inner_text("#hero-score").strip() == "62"
              and "침범 강도 90×2 × w 0.553 = 99.5" in page.inner_text("#hero-summary")
              and "새벽 2시 치킨 ×2" in page.inner_text("#hero-clause"))
        page.click("#quick-reset")
        page.wait_for_timeout(100)
        page.click("#quick-right")
        page.wait_for_timeout(120)
        check("quick: OK ×1 on 치킨 (default chips) → score 55 (1×, same as the plain chip)",
              page.inner_text("#hero-score").strip() == "55"
              and "침범 강도 90 × w 0.553 = 49.8" in page.inner_text("#hero-summary"))
        # 상관없음 0× turns a situation off
        page.click("#quick-reset")
        page.wait_for_timeout(100)
        page.click("#quick-down")
        page.wait_for_timeout(120)
        check("quick: 상관없음 0× on 치킨 keeps 51 (already off) and advances to card 2",
              page.inner_text("#hero-score").strip() == "51"
              and "새벽 2시 치킨 상관없음 0×" in page.inner_text("#quick-log")
              and page.inner_text("#quick-card-label").strip() == "주말 아침 청소기")
        page.click("#quick-down")
        page.wait_for_timeout(120)
        check("quick: 상관없음 0× on 주말 아침 청소기 turns the default vacuum chip off → 48, tape 조명 충돌",
              page.inner_text("#hero-score").strip() == "48"
              and page.get_attribute("#chip-vacuum", "aria-pressed") == "false"
              and page.text_content("#tape-bed1-text") == "조명 충돌"
              and page.inner_text("#quick-progress").strip() == "상황 3 / 6")
        page.click("#quick-reset")
        page.wait_for_timeout(80)
        page.click("#chip-reset")
        page.wait_for_timeout(100)
        check("quick: reset back to base 42 / no fx for the next checks",
              page.inner_text("#hero-score").strip() == "42" and page.locator("#hero-plan [data-fx].is-on").count() == 0)

        # ---- v16.4 평면도 라벨 겹침 0건 (3칩 이상 + 6칩 전부)
        page.click("#chip-stand")
        page.click("#chip-vacuum")
        page.click("#chip-chicken")
        page.wait_for_timeout(120)
        check("labels: 3 chips on (스탠드·청소기·치킨) → score 55, 3 fx shape groups + 3 fx tag pills on",
              page.inner_text("#hero-score").strip() == "55"
              and page.locator("#hero-plan [data-fx].is-on").count() == 3
              and page.locator("#hero-plan .fx-tag.is-on").count() == 3)
        boxes3 = page.evaluate(PLAN_TEXT_BOXES_JS)
        ov3 = text_overlaps(boxes3)
        check("labels: 3 chips on — 0 overlapping text boxes on the floor plan (real getBBox)",
              len(boxes3) >= 18 and ov3 == [], ov3)
        iss3 = page.evaluate(PLAN_PILL_JS)
        check("labels: 3 chips on — every label sits in an opaque paper pill above the fx shapes (layer order fx < tag < labels)",
              iss3 == [], iss3)
        for cid in ("friends", "ramyeon", "video"):
            page.click(f"#chip-{cid}")
        page.wait_for_timeout(150)
        boxes6 = page.evaluate(PLAN_TEXT_BOXES_JS)
        ov6 = text_overlaps(boxes6)
        check("labels: all 6 chips on — 0 overlapping text boxes and 0 pill issues (7 fx tags)",
              ov6 == [] and page.evaluate(PLAN_PILL_JS) == [] and page.locator("#hero-plan .fx-tag.is-on").count() == 7,
              (ov6, page.evaluate(PLAN_PILL_JS)))
        check("labels: 침대 1 caption hides under the caution tape and returns when tape is off",
              page.locator("#hero-plan .plan-cap-bed1.is-off").count() == 1
              and "침대 1 충돌" in page.text_content("#tape-bed1-text"))
        check("v16.6 color restraint: active fx that do not reach 침대 1 (친구·라면) stay neutral gray; hit fx (영상·치킨) are red",
              page.eval_on_selector("#hero-plan [data-fx=friends]", "e => e.classList.contains('is-on') && !e.classList.contains('is-hit')")
              and page.eval_on_selector("#hero-plan [data-fx=ramyeon]", "e => e.classList.contains('is-on') && !e.classList.contains('is-hit')")
              and page.eval_on_selector("#hero-plan [data-fx=friends] .fx-person circle", "e => getComputedStyle(e).stroke") == "rgb(110, 107, 100)"
              and page.eval_on_selector("#hero-plan [data-fx=ramyeon] .fx-vent", "e => getComputedStyle(e).stroke") == "rgb(110, 107, 100)"
              and page.eval_on_selector("#hero-plan [data-fx=video] .fx-wave", "e => getComputedStyle(e).stroke") == RED
              and page.eval_on_selector("#hero-plan [data-fx=chicken] .fx-smell", "e => getComputedStyle(e).stroke") == RED
              and page.eval_on_selector("#hero-plan [data-fx-tag=friends]", "e => e.classList.contains('is-on') && !e.classList.contains('is-hit')")
              and page.eval_on_selector("#hero-plan [data-fx-tag=video]", "e => e.classList.contains('is-hit')")
              and page.eval_on_selector("#hero-plan [data-zone=sleep] .plan-obj.b2", "e => getComputedStyle(e).stroke") == "rgb(24, 24, 22)")
        page.click("#chip-reset")
        page.wait_for_timeout(100)
        check("labels: 모두 끄기 → 42, caption 침대 1 visible again, fx tag pills all off",
              page.inner_text("#hero-score").strip() == "42"
              and page.locator("#hero-plan .plan-cap-bed1.is-off").count() == 0
              and page.locator("#hero-plan .fx-tag.is-on").count() == 0)
        page.click("#preset-clean")
        page.click("#chip-stand")
        page.click("#chip-vacuum")
        page.wait_for_timeout(80)
        check("sim + preset: 깔끔주의 with 스탠드+청소기 → 41, hot zones sleep/clean/noise, tape ×2",
              page.inner_text("#hero-score").strip() == "41"
              and page.eval_on_selector_all("#hero-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["sleep", "clean", "noise"]
              and page.text_content("#tape-bed1-text") == "침대 1 충돌 ×2")
        page.click("#preset-owl")
        page.wait_for_timeout(80)
        check("sim + preset: back to owl with chips → 51 again", page.inner_text("#hero-score").strip() == "51")
        page.click("#chip-reset")
        page.wait_for_timeout(60)
        page.click("#agree-open")
        page.wait_for_selector("#result-view", timeout=5000)
        page.wait_for_selector(".cand", timeout=6000)
        check("hero: [이 룸메와 합의서 열기] opens that roommate's result (42, plan hot zones sleep/noise/chores)",
              page.inner_text("#verdict-score").strip() == "42"
              and page.eval_on_selector_all("#result-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["sleep", "noise", "chores"])
        load(page, base + "/index.html")
        page.wait_for_timeout(150)

        # ---- start quiz A
        page.click("#start-btn")
        page.wait_for_selector(".quiz")
        check("quiz A: first question shown with progress 1 / 8",
              page.inner_text(".quiz-step").strip() == "1 / 8" and page.inner_text(".quiz-q").strip() == areas[0]["question"],
              page.inner_text(".quiz-step"))
        check("quiz A: 4 options, tag 내 답 고르기", page.locator(".quiz .opt").count() == 4
              and "내 답 고르기" in page.inner_text(".stage-tag"))
        # back button hidden on first question
        check("quiz A: first question has no 이전 질문 button", page.locator('[data-action="quiz-back"]').count() == 0)

        a_answers = [4, 2, 4, 3, 3, 4, 2, 4]  # same profile as the 야행성 룸메 preset
        # answer Q1, go back, re-answer to test the back button
        page.locator(".quiz .opt").nth(0).click()
        page.wait_for_timeout(60)
        check("v17.0 quiz A: option card highlights + stays on 1 / 8 until the sticky [다음] button is pressed",
              page.inner_text(".quiz-step").strip() == "1 / 8"
              and page.locator(".quiz .opt.is-selected").count() == 1
              and page.locator("#quiz-next").is_enabled()
              and page.get_attribute("#quiz-bar", "aria-valuenow") == "1")
        page.click("#quiz-next")
        page.wait_for_timeout(60)
        check("v17.0 quiz A: [다음] advances to question 2 / 8 and the progress bar fills to 25%",
              page.inner_text(".quiz-step").strip() == "2 / 8"
              and "25%" in page.get_attribute("#quiz-bar span", "style"))
        page.click('[data-action="quiz-back"]')
        page.wait_for_timeout(60)
        check("quiz A: back returns to 1 / 8 with previous choice highlighted",
              page.inner_text(".quiz-step").strip() == "1 / 8" and page.locator(".quiz .opt.is-selected").count() == 1)
        page.locator(".quiz .opt").nth(a_answers[0] - 1).click()
        page.wait_for_timeout(40)
        page.click("#quiz-next")
        page.wait_for_timeout(60)
        for pick in a_answers[1:]:
            page.locator(".quiz .opt").nth(pick - 1).click()
            page.wait_for_timeout(40)
            page.click("#quiz-next")
            page.wait_for_timeout(60)
        page.wait_for_selector("#share-panel", timeout=5000)
        check("share: hash is #share after finishing my answers", page.evaluate("location.hash") == "#share")
        check("share: heading asks to send link", "이제 이 링크를 룸메에게 보내세요" in page.inner_text("#share-panel"))
        share_link = page.input_value("#share-link")
        check("share: link contains #me=v1.<base64url>", "#me=v1." in share_link and share_link.startswith(base),
              share_link[-40:])
        check("share: link does not contain raw names/personal data", "효준" not in share_link and "반씩" not in share_link)
        page.click("#copy-link")
        page.wait_for_selector("#copy-msg.ok", timeout=4000)
        check("share: copy link shows copied message", "복사했어요" in page.inner_text("#copy-msg"), page.inner_text("#copy-msg"))
        clip = page.evaluate("navigator.clipboard.readText()")
        check("share: clipboard holds the same link", clip == share_link)

        # ---- roommate opens the link in a fresh context (B)
        rctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True, locale="ko-KR",
                                   permissions=["clipboard-read", "clipboard-write"])
        rpage = rctx.new_page()
        rerrs = attach_errors(rpage)
        rpage.goto(share_link, wait_until="networkidle")
        rpage.wait_for_selector("#shared-intro", timeout=5000)
        check("roommate: opening #me= link shows intro 도착했어요",
              "룸메의 답 8개가 도착했어요" in rpage.inner_text("#shared-intro"))
        check("roommate: intro has 내 답 고르기 + 첫 화면 buttons",
              rpage.locator("#start-b").is_visible() and rpage.locator('#shared-intro a[href="#home"]').count() == 1)
        rpage.click("#start-b")
        rpage.wait_for_selector(".quiz")
        check("roommate quiz: tag 룸메 답 고르기", "룸메 답 고르기" in rpage.inner_text(".stage-tag"))
        b_answers = content["baseline"]["answers"]  # [2,2,2,2,2,2,2,2]
        for pick in b_answers:
            rpage.locator(".quiz .opt").nth(pick - 1).click()
            rpage.wait_for_timeout(40)
            rpage.click("#quiz-next")
            rpage.wait_for_timeout(50)
        rpage.wait_for_selector("#result-view", timeout=5000)
        check("roommate result: hash carries both answers (#me=..&b=..)",
              "#me=v1." in rpage.evaluate("location.hash") and "&b=v1." in rpage.evaluate("location.hash"))
        check("roommate result: zero JS errors", not rerrs, rerrs)
        check("result: measured-risk score 42 / 100 for 야행성 answers vs baseline",
              rpage.inner_text("#verdict-score").strip() == "42", rpage.inner_text("#verdict-score"))
        check("result: floor plan summary highlights top-3 zones (sleep, noise, chores)",
              rpage.locator("#result-plan svg").is_visible()
              and rpage.eval_on_selector_all("#result-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["sleep", "noise", "chores"])
        check("result: formula line names the GenRank 실측 위험 가중치 and the measurement week",
              "GenRank 실측 위험 가중치" in rpage.inner_text("#verdict-formula") and "2026-12-20" in rpage.inner_text("#verdict-formula"))
        check("result: weekly tracker shows this week 2026-12-20 and next week 2026-12-27",
              "2026-12-20" in rpage.inner_text("#week-tracker") and "2026-12-27" in rpage.inner_text("#week-tracker"))
        check("result: top-3 badges show weighted hazard (위험 1순위 · 52.5 / 2순위 · 44.8 / 3순위 · 36.6)",
              [rpage.locator(".area-card.is-top .area-rank").nth(i).inner_text().strip() for i in range(3)]
              == ["위험 1순위 · 52.5", "위험 2순위 · 44.8", "위험 3순위 · 36.6"])
        check("result: sleep card shows 답 차이 71 × w 0.739 = 위험 점수 52.5 and risk weight line",
              "답 차이 71 × 실측 위험 가중치 w 0.739 = 위험 점수 52.5" in rpage.inner_text("#area-sleep .area-calc")
              and "w 0.739 = 0.5 + 23.9/100" in rpage.inner_text("#area-sleep .risk-line")
              and "화면 분열 35.4 · 4주 변동 23.8 · 단독 언급 12.5" in rpage.inner_text("#area-sleep .risk-line"),
              rpage.inner_text("#area-sleep .risk-line")[:200])
        check("result: budget area uses the 6-area average r (9.3) note",
              "연결된 측정 카테고리가 없어" in (rpage.locator("#area-budget .risk-line").text_content() or "")
              and "w 0.593 = 0.5 + 9.3/100" in (rpage.locator("#area-budget .risk-line").text_content() or ""))
        check("result: 3 strong conflicts (dist ≥ 50) get stamp-red tags + bold summary rows",
              rpage.locator("#conflict-summary li.is-strong").count() == 3
              and rpage.locator("#conflict-summary .tag-hot").count() == 3
              and rpage.locator(".area-card.is-top .area-rank.tag-hot").count() == 3)
        hot_style = rpage.evaluate(BADGE_STYLE_JS, ".area-card.is-top .area-rank.tag-hot")
        check("result: red conflict badge text is #FFFFFF white with contrast ≥ 4.5:1 (v16.1 muted-on-red fix)",
              hot_style is not None and hot_style["color"] == "rgb(255, 255, 255)"
              and contrast_ratio(hot_style["color"], hot_style["bg"]) >= 4.5, hot_style)
        sum_style = rpage.evaluate(BADGE_STYLE_JS, "#conflict-summary .tag-hot")
        check("result: summary red tag text is #FFFFFF with contrast ≥ 4.5:1",
              sum_style is not None and sum_style["color"] == "rgb(255, 255, 255)"
              and contrast_ratio(sum_style["color"], sum_style["bg"]) >= 4.5, sum_style)
        check("result: red 반씩 stamp mark on the agreement heading",
              rpage.locator(".result-title-row .stamp-mark").inner_text().strip() == "반씩")
        check("result: band text 규칙이 필요한 사이",
              "규칙이 필요한 사이" in rpage.inner_text("#verdict-band"), rpage.inner_text("#verdict-band"))
        summary_items = rpage.locator("#conflict-summary li")
        check("result: 3-line conflict summary", summary_items.count() == 3, summary_items.count())
        check("result: summary line 1 = 취침 시간 2시간 30분 차",
              "취침 시간 2시간 30분 차" in summary_items.nth(0).inner_text(), summary_items.nth(0).inner_text())
        check("result: summary line 2 = 빨래·쓰레기 area (measured risk 0.668 lifts it above 손님·귀가 0.506)",
              "빨래·쓰레기" in summary_items.nth(1).inner_text(), summary_items.nth(1).inner_text())
        check("result: summary line 3 = 소음 area", "소음" in summary_items.nth(2).inner_text(), summary_items.nth(2).inner_text())
        top_titles = [rpage.locator(".area-card.is-top .area-title").nth(i).inner_text().strip() for i in range(3)]
        check("result: top-3 area cards = 수면 / 빨래·쓰레기 / 소음",
              top_titles == ["수면 시간과 조명", "빨래·쓰레기 당번", "소음·통화·알람과 집중"], top_titles)
        check("result: names default 룸메 / 나 for shared link",
              rpage.input_value("#name-1") == "룸메" and rpage.input_value("#name-2") == "나")
        rpage.wait_for_selector(".cand", timeout=6000)
        check("result: 9 GenRank candidate rows (3 areas x 3 brands)", rpage.locator(".cand").count() == 9,
              rpage.locator(".cand").count())
        check("result: candidate shows measurement week 2026-12-20 and GenRank source link ↗",
              rpage.locator(".cand-week").first.inner_text().find("2026-12-20") >= 0
              and rpage.locator(".cand .src-link").first.inner_text().strip() == "GenRank.com 원본 ↗")
        check("result: candidate GenRank links point to genrank.com",
              rpage.locator(".cand .src-link").first.get_attribute("href").startswith("https://www.genrank.com/"))
        # ---- v16.5 결과 버튼 바로 아래 다음 행동 3단계
        ns_gap = rpage.evaluate("() => { const a=document.querySelector('#conflict-summary').getBoundingClientRect(); const n=document.querySelector('#next-steps').getBoundingClientRect(); return Math.round(n.top - a.bottom); }")
        check("v17.0 result: next action 3 steps sit inside carousel slide 1 under the 3-line summary (요약·다음 행동)",
              rpage.locator("#slide-1 #next-steps").count() == 1 and rpage.locator("#next-steps ol li").count() == 3
              and "결과를 받은 다음 행동 3단계" in rpage.inner_text("#next-steps")
              and "합의서 PNG 저장" in rpage.inner_text("#next-steps")
              and "당번·재점검 .ics 저장" in rpage.inner_text("#next-steps")
              and "이번 달 체크판에 저장" in rpage.inner_text("#next-steps")
              and rpage.locator("#next-steps a[href='#court']").count() == 1 and 0 <= ns_gap <= 40, ns_gap)
        # ---- v16.6 단톡방 문구 복사 원버튼
        check("v16.6 result: single-button 단톡방 문구 복사 sits inside #next-steps; share button hidden without navigator.share",
              rpage.locator("#next-steps #copy-chat-result").count() == 1
              and rpage.inner_text("#copy-chat-result").strip() == "단톡방 문구 복사"
              and rpage.locator("#next-steps #copy-chat-btn, #next-steps [data-action=copy-chat]").count() == 1
              and rpage.locator("#copy-chat-result").bounding_box()["height"] >= 44
              and rpage.evaluate("document.getElementById('share-chat-result').hidden") is True)
        rpage.click("#copy-chat-result")
        rpage.wait_for_selector("#copy-chat-msg.ok", timeout=4000)
        result_clip = rpage.evaluate("navigator.clipboard.readText()")
        check("v16.6 result: clipboard holds the group-chat summary (score 42 · 3 areas · 합의 1순위 · link) + clear feedback",
              "단톡방 문구를 복사했어요" in rpage.inner_text("#copy-chat-msg")
              and "[반씩 살기 · 방 규칙 합의서]" in result_clip and "싸움 위험 지수 42 / 100" in result_clip
              and "부딪히는 3곳: 수면, 빨래·쓰레기, 소음" in result_clip and "합의 1순위: 수면 → 템퍼" in result_clip
              and "측정 주 2026-12-20 · 출처: GenRank.com" in result_clip and "#me=v1." in result_clip,
              (result_clip[:200], rpage.inner_text("#copy-chat-msg")))
        # ---- v16.7 결과 화면 교차 비교 — 단순 평균 vs 실측 가중
        rc_box = rpage.locator("#derived-compare")
        rc_txt = rpage.inner_text("#derived-compare")
        check("v17.0 result: unweighted(단순 평균) 42 vs weighted 42 compare block sits in carousel slide 2 (단순 vs 가중)",
              rc_box.count() == 1 and rpage.locator("#slide-2 #derived-compare").count() == 1
              and rc_box.get_attribute("data-plain-score") == "42"
              and rc_box.get_attribute("data-weighted-score") == "42"
              and "가중치 미적용(단순 평균)" in rc_txt and "1~3순위 수면 · 소음 · 손님·귀가" in rc_txt
              and "1~3순위 수면 · 빨래·쓰레기 · 소음" in rc_txt, rc_txt)
        s2c = rpage.inner_text("#slide-2")
        s2_links = rpage.locator("#slide-2 a[href^='https://www.genrank.com/']")
        check("v17.0.1 result slide 2: contrast block (originals have only weekly ranks → 6-surface cross → 484조합(0.7%) reversal) + per-weight GenRank.com original links + 484 check-table link",
              rpage.locator("#slide-2 #slide2-contrast").count() == 1
              and "GenRank.com 원본에는 카테고리별 주간 순위만 있지만" in s2c
              and "484조합(0.7%)" in s2c and "65,535개 답 조합 중" in s2c
              and rpage.locator("#slide-2 #slide2-contrast a[href='#derived']").count() == 1
              and rpage.locator("#slide-2 #slide2-src a.num-src").count() == 3 and s2_links.count() == 3
              and all(s2_links.nth(i).get_attribute("href").startswith("https://www.genrank.com/ko-kr/c/") for i in range(s2_links.count()))
              and "이 답의 실측 가중 w:" in rpage.inner_text("#slide2-src")
              and "수면 w 0.739" in rpage.inner_text("#slide2-src"), (s2c[:120], s2_links.count()))
        check("v16.7 result: derived note names what changed (빨래·쓰레기 4위→2위, 손님·귀가 3위→4위) with measured w",
              "빨래·쓰레기 4위→2위" in rpage.inner_text("#derived-note")
              and "손님·귀가 3위→4위" in rpage.inner_text("#derived-note")
              and "0.739" in rpage.inner_text("#derived-note"), rpage.inner_text("#derived-note"))
        sleep_cand_names = [rpage.locator('#area-sleep .cand-name').nth(i).inner_text().strip() for i in range(3)]
        sleep_cat = next(c for c in snap["categories"] if c["key"] == "products-health-sleep")
        check("result: sleep candidates = GenRank 수면 용품 top 3",
              sleep_cand_names == [b["name"] for b in sleep_cat["brands"][:3]], sleep_cand_names)
        check("result: candidate name links to the brand page (c/...html)",
              rpage.locator('#area-sleep .cand-name').first.get_attribute("href").startswith("c/products-health-sleep/"))
        check("result: 3 candidates carry 화면 커버리지 badges (4/6, 5/6, 5/6) and 템퍼 is 합의 1순위",
              [rpage.locator('#area-sleep .cov-badge').nth(i).inner_text().strip() for i in range(3)]
              == ["화면 4/6곳 언급", "화면 5/6곳 언급", "화면 5/6곳 언급"]
              and rpage.locator('#area-sleep .rec-tag').count() == 1
              and rpage.locator('#area-sleep .cand').nth(1).inner_text().find("합의 1순위") >= 0
              and rpage.locator('#area-sleep .cand').nth(0).inner_text().find("합의 1순위") < 0
              and rpage.locator('#area-sleep .cand').nth(2).inner_text().find("합의 1순위") < 0)
        check("result: 3 합의 1순위 tags across the 9 candidates", rpage.locator(".rec-tag").count() == 3 and rpage.locator(".cov-badge").count() == 9)
        check("result: solo-mention warning names 재우다 프리미엄 수면 안대 (1/6)",
              "한 화면만 말한 브랜드" in rpage.inner_text("#area-sleep .solo-note")
              and "재우다 프리미엄 수면 안대" in rpage.inner_text("#area-sleep .solo-note"))
        check("result: budget default sleep = 30000 → 반반 나누면 각 15,000원",
              rpage.inner_text("#budget-out-sleep").strip() == "반반 나누면 각 15,000원", rpage.inner_text("#budget-out-sleep"))
        check("result: budget note marks 금액 as 참고용 사용자 입력",
              "참고용" in rpage.inner_text("#area-sleep .budget-note") and "가격 정보가 없어요" in rpage.inner_text("#area-sleep .budget-note"))
        tmp = Path(tempfile.mkdtemp(prefix="bs-dl-"))

        # budget input recalculation + invalid input guard
        rpage.fill("#budget-sleep", "40000")
        check("result: budget input recalculates half (40000 → 20,000원)",
              rpage.inner_text("#budget-out-sleep").strip() == "반반 나누면 각 20,000원", rpage.inner_text("#budget-out-sleep"))
        rpage.fill("#budget-sleep", "-5")
        check("result: negative budget shows Korean guidance",
              "0원 이상 숫자를 넣어 주세요" in rpage.inner_text("#budget-out-sleep"), rpage.inner_text("#budget-out-sleep"))
        rpage.fill("#budget-sleep", "30000")

        # rule picker → canvas redraw
        canvas_before = rpage.evaluate("document.getElementById('contract-canvas').toDataURL().length")
        rpage.locator('input[name="rule-sleep"][value="1"]').check()
        rpage.wait_for_timeout(120)
        canvas_after = rpage.evaluate("document.getElementById('contract-canvas').toDataURL().length")
        check("result: selecting another sleep rule redraws the contract canvas",
              rpage.locator('input[name="rule-sleep"][value="1"]').is_checked() and canvas_before != canvas_after,
              (canvas_before, canvas_after))
        check("result: more-areas details holds remaining 5 areas with rules",
              rpage.locator("details.more-areas .area-card").count() == 5)

        # names → contract updates
        rpage.fill("#name-1", "효준")
        rpage.fill("#name-2", "민재")
        rpage.wait_for_timeout(80)

        # ---- PNG export
        with rpage.expect_download(timeout=8000) as dli:
            rpage.click("#save-png")
        png_dl = dli.value
        check("export PNG: suggested filename 방규칙-합의서.png", png_dl.suggested_filename == "방규칙-합의서.png", png_dl.suggested_filename)
        png_path = tmp / "contract.png"
        png_dl.save_as(str(png_path))
        pw_, ph_ = png_size(png_path)
        check("export PNG: 1080px wide portrait agreement image", pw_ == 1080 and ph_ >= 1400, (pw_, ph_))
        check("export PNG: file size > 60KB", png_path.stat().st_size > 60000, png_path.stat().st_size)
        check("export PNG: success message mentions 서명란",
              "서명란" in rpage.inner_text("#save-msg"), rpage.inner_text("#save-msg"))

        # ---- duty roster ICS
        with rpage.expect_download(timeout=8000) as dli:
            rpage.click("#save-ics-duty")
        duty_dl = dli.value
        check("export duty ICS: filename .ics", duty_dl.suggested_filename.endswith(".ics")
              and "당번" in duty_dl.suggested_filename, duty_dl.suggested_filename)
        duty_text = Path(duty_dl.path()).read_bytes().decode("utf-8")
        check("duty ICS: VCALENDAR with CRLF line endings",
              duty_text.startswith("BEGIN:VCALENDAR\r\n") and duty_text.endswith("END:VCALENDAR\r\n"), duty_text[:60])
        check("duty ICS: 16 VEVENT (8 weeks x clean+trash)", duty_text.count("BEGIN:VEVENT") == 16, duty_text.count("BEGIN:VEVENT"))
        check("duty ICS: 8 clean + 8 trash summaries with both names",
              duty_text.count("SUMMARY:반씩 살기 — 청소 당번: 효준") == 4
              and duty_text.count("SUMMARY:반씩 살기 — 청소 당번: 민재") == 4
              and duty_text.count("SUMMARY:반씩 살기 — 쓰레기 당번: 민재") == 4
              and duty_text.count("SUMMARY:반씩 살기 — 쓰레기 당번: 효준") == 4,
              duty_text.count("청소 당번"))
        check("duty ICS: Asia/Seoul TZID + VTIMEZONE", "DTSTART;TZID=Asia/Seoul:" in duty_text and "BEGIN:VTIMEZONE" in duty_text)
        check("duty ICS: next Monday 20:00 first event", "DTSTART;TZID=Asia/Seoul:" in duty_text and "T200000" in duty_text)

        # ---- 1-month review ICS
        with rpage.expect_download(timeout=8000) as dli:
            rpage.click("#save-ics-review")
        rev_dl = dli.value
        check("export review ICS: filename has 재점검", "재점검" in rev_dl.suggested_filename and rev_dl.suggested_filename.endswith(".ics"),
              rev_dl.suggested_filename)
        rev_text = Path(rev_dl.path()).read_bytes().decode("utf-8")
        check("review ICS: 1 VEVENT with 1개월 뒤 재점검 summary",
              rev_text.count("BEGIN:VEVENT") == 1 and "SUMMARY:반씩 살기 — 1개월 뒤 방 규칙 재점검" in rev_text)
        check("review ICS: description contains #me= reopen link", "#me=v1." in rev_text and "&b=v1." in rev_text)

        # ---- v16.4 밤 10시 55분 소등 전 체크 ICS (0721식 재방문 알림)
        with rpage.expect_download(timeout=8000) as dli:
            rpage.click("#save-ics-lights")
        lights_dl = dli.value
        check("lights ICS: filename has 소등 전 체크 and .ics",
              "소등" in lights_dl.suggested_filename and "체크" in lights_dl.suggested_filename
              and lights_dl.suggested_filename.endswith(".ics"), lights_dl.suggested_filename)
        lights_text = Path(lights_dl.path()).read_bytes().decode("utf-8")
        check("lights ICS: 14 daily VEVENT at 22:55 KST with 밤 10시 55분 소등 전 체크 summary + CRLF",
              lights_text.startswith("BEGIN:VCALENDAR\r\n") and lights_text.count("BEGIN:VEVENT") == 14
              and lights_text.count("DTSTART;TZID=Asia/Seoul:") == 14 and lights_text.count("T225500") == 14
              and lights_text.count("SUMMARY:반씩 살기 — 밤 10시 55분 소등 전 체크") == 14)
        check("lights ICS: description cites measured sleep risk r 23.9 · 2026-12-20 · names",
              "r 23.9" in lights_text and "2026-12-20" in lights_text and "효준" in lights_text and "수면" in lights_text)
        check("lights ICS: save message names 밤 10시 55분", "밤 10시 55분" in rpage.inner_text("#save-msg"))

        # ---- v16.7 주간 재점검 리마인더 ICS (RRULE:FREQ=WEEKLY;BYDAY=MO) — 결과 #next-steps
        check("v16.7 result: 주간 재점검 리마인더 .ics button sits inside #next-steps and is ≥ 44px",
              rpage.locator("#next-steps #save-ics-weekly").count() == 1
              and "주간 재점검 리마인더" in rpage.inner_text("#save-ics-weekly")
              and rpage.locator("#save-ics-weekly").bounding_box()["height"] >= 44
              and "RRULE:FREQ=WEEKLY" in rpage.inner_text("#weekly-row"))
        with rpage.expect_download(timeout=8000) as dli:
            rpage.click("#save-ics-weekly")
        weekly_dl = dli.value
        check("weekly ICS: filename is 반씩살기-주간-재점검-리마인더.ics",
              weekly_dl.suggested_filename == "반씩살기-주간-재점검-리마인더.ics", weekly_dl.suggested_filename)
        weekly_text = Path(weekly_dl.path()).read_bytes().decode("utf-8")
        check("weekly ICS: 1 VEVENT with RRULE:FREQ=WEEKLY;BYDAY=MO, Monday 08:00 KST, CRLF, VTIMEZONE",
              weekly_text.startswith("BEGIN:VCALENDAR\r\n") and weekly_text.endswith("END:VCALENDAR\r\n")
              and weekly_text.count("BEGIN:VEVENT") == 1
              and "RRULE:FREQ=WEEKLY;BYDAY=MO" in weekly_text
              and "DTSTART;TZID=Asia/Seoul:" in weekly_text and "T080000" in weekly_text
              and "BEGIN:VTIMEZONE" in weekly_text and "X-WR-CALNAME:반씩 살기 — 주간 재점검 리마인더" in weekly_text,
              weekly_text)
        weekly_unfolded = weekly_text.replace("\r\n ", "")
        check("weekly ICS: summary names both people + description links the agreement and weekly Monday 03:00 KST refresh",
              "SUMMARY:반씩 살기 — 주간 방 규칙 재점검 (효준 · 민재)" in weekly_unfolded
              and "#me=v1." in weekly_unfolded and "&b=v1." in weekly_unfolded
              and "매주 월요일 03:00 KST" in weekly_unfolded and "GenRank.com" in weekly_unfolded, weekly_unfolded)
        check("weekly ICS: save message names 주간 재점검 리마인더",
              "주간 재점검 리마인더" in rpage.inner_text("#save-msg") and "매주 월요일" in rpage.inner_text("#save-msg"),
              rpage.inner_text("#save-msg"))

        # ---- save board → open board → checks → reload persistence → reset
        rpage.click("#save-board")
        rpage.wait_for_selector("#open-board-link", timeout=4000)
        check("board: save message + open link", "이번 달 체크판에 저장했어요" in rpage.inner_text("#save-msg"))
        rpage.click("#open-board-link")
        rpage.wait_for_selector("#board-view", timeout=4000)
        check("board: month heading", "년" in rpage.inner_text("#board-month") and "월" in rpage.inner_text("#board-month"),
              rpage.inner_text("#board-month"))
        check("board: 8 agreed rules listed", rpage.locator(".board-rule").count() == 8)
        check("board: chosen sleep rule (2nd) is listed",
              "늦게 자는 사람은 스탠드·이어폰만" in rpage.locator(".board-rule").nth(0).inner_text())
        n_weeks = rpage.locator(".week-row:not(.week-head)").count()
        check("board: 4–6 week rows for this month", 4 <= n_weeks <= 6, n_weeks)
        check("board: duty checkboxes = weeks x 4 tasks", rpage.locator("[data-board-check]").count() == n_weeks * 4)
        check("board: first week cleaner name 효준 (alternating)", "효준" in rpage.locator(".week-row:not(.week-head)").nth(0).inner_text())
        check("board: second week cleaner name 민재", "민재" in rpage.locator(".week-row:not(.week-head)").nth(1).inner_text())
        check("board: save-msg element exists", rpage.locator("#board-msg").count() == 1)
        check("board: v16.4 밤 10시 55분 소등 전 체크 .ics button available on the board",
              rpage.locator("#board-ics-lights").count() == 1 and "소등 전 체크" in rpage.inner_text("#board-ics-lights"))
        check("v16.7 board: 주간 재점검 리마인더 .ics button available on the board too",
              rpage.locator("#board-ics-weekly").count() == 1 and "주간 재점검 리마인더" in rpage.inner_text("#board-ics-weekly"))
        with rpage.expect_download(timeout=8000) as dli:
            rpage.click("#board-ics-weekly")
        board_weekly_text = Path(dli.value.path()).read_bytes().decode("utf-8")
        check("v16.7 board: weekly reminder .ics downloads from the board with RRULE:FREQ=WEEKLY;BYDAY=MO",
              dli.value.suggested_filename == "반씩살기-주간-재점검-리마인더.ics"
              and board_weekly_text.count("BEGIN:VEVENT") == 1 and "RRULE:FREQ=WEEKLY;BYDAY=MO" in board_weekly_text)
        with rpage.expect_download(timeout=8000) as dli:
            rpage.click("#board-ics-lights")
        check("board: 소등 전 체크 .ics downloads from the board too (14 VEVENT)",
              Path(dli.value.path()).read_bytes().decode("utf-8").count("BEGIN:VEVENT") == 14)
        check("board: shows the agreement measurement week 2026-12-20 and saved score 42",
              "합의서 측정 주 2026-12-20" in rpage.inner_text(".board-week") and "42" in rpage.inner_text(".board-week"),
              rpage.inner_text(".board-week"))

        rpage.check("#br-sleep")
        rpage.check('input[data-board-check="w0-clean"]')
        rpage.wait_for_timeout(80)
        stored = rpage.evaluate("JSON.parse(localStorage.getItem('banssik.v16.board'))")
        check("board: rule check persisted to localStorage", stored["ruleChecks"]["sleep"] is True, stored.get("ruleChecks"))
        check("board: week duty check persisted to localStorage", stored["checks"]["w0-clean"] is True, stored.get("checks"))
        check("board: checked rule row gets is-done class",
              "is-done" in rpage.locator(".board-rule").nth(0).get_attribute("class"))
        rpage.reload(wait_until="networkidle")
        rpage.wait_for_selector("#board-view", timeout=5000)
        check("board: reload restores checked rule", rpage.locator("#br-sleep").is_checked())
        check("board: reload restores checked week cell",
              rpage.locator('input[data-board-check="w0-clean"]').is_checked())
        # board → 합의서 다시 보기 restores names + rules from the saved board
        rpage.click("#board-back-result")
        rpage.wait_for_selector("#result-view", timeout=5000)
        check("board → 합의서 다시 보기 restores saved names (효준/민재)",
              rpage.input_value("#name-1") == "효준" and rpage.input_value("#name-2") == "민재")
        check("board → 합의서 다시 보기 restores chosen sleep rule",
              rpage.locator('input[name="rule-sleep"][value="1"]').is_checked())
        # week delta: a saved board from a previous week shows the change in 싸움 위험 지수
        rpage.evaluate("""() => { const b = JSON.parse(localStorage.getItem('banssik.v16.board')); b.week = '2026-12-13'; b.score = 39; localStorage.setItem('banssik.v16.board', JSON.stringify(b)); }""")
        rpage.evaluate("location.hash = '#board'")
        rpage.wait_for_selector("#board-view", timeout=4000)
        rpage.click("#board-back-result")
        rpage.wait_for_selector("#result-view", timeout=5000)
        rpage.wait_for_selector(".cand", timeout=6000)
        check("week delta: previous-week saved score 39 → now 42 (+3)",
              "지난번 저장(2026-12-13) 싸움 위험 지수 39 → 지금(2026-12-20) 42 (+3)" in rpage.inner_text("#week-delta"),
              rpage.inner_text("#week-tracker"))
        # board reset needs two clicks
        rpage.evaluate("location.hash = '#board'")
        rpage.wait_for_selector("#board-view", timeout=4000)
        rpage.click("#board-reset")
        check("board reset: first click only arms the button",
              "한 번 더 누르면 지워요" in rpage.inner_text("#board-reset")
              and rpage.evaluate("localStorage.getItem('banssik.v16.board')") is not None)
        rpage.click("#board-reset")
        rpage.wait_for_selector("#board-empty", timeout=4000)
        check("board reset: second click clears localStorage and shows empty state",
              rpage.evaluate("localStorage.getItem('banssik.v16.board')") is None
              and "아직 저장된 합의서가 없어요" in rpage.inner_text("#board-empty"))
        check("main flow: zero JS errors", not errs, errs)
        rctx.close()

        # ============================================================
        # A2. v16.4 재방문 — localStorage 마지막 침범 선택 · 합의서 복원 안내
        # ============================================================
        vctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        vp = vctx.new_page()
        vperrs = attach_errors(vp)
        vp.goto(base + "/index.html", wait_until="networkidle")
        vp.wait_for_timeout(200)
        check("revisit: fresh visitor — no notice (#revisit hidden) and no banssik.v16.sim saved",
              vp.eval_on_selector("#revisit", "e => e.hidden") is True
              and vp.evaluate("localStorage.getItem('banssik.v16.sim')") is None)
        vp.click("#quick-up")
        vp.wait_for_timeout(120)
        saved_sim = vp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.sim'))")
        check("revisit: answering 절대 안 돼 ×3 saves {fx:{chicken:3}, quick:{chicken:'never'}} to localStorage",
              saved_sim["fx"].get("chicken") == 3 and saved_sim["quick"].get("chicken") == "never"
              and vp.inner_text("#hero-score").strip() == "69", saved_sim)
        vp.reload(wait_until="networkidle")
        vp.wait_for_timeout(350)
        check("revisit: reload restores the last intrusion choices (score 69, card 1 shows 절대 안 돼 ×3 pressed)",
              vp.inner_text("#hero-score").strip() == "69"
              and vp.get_attribute("#quick-up", "aria-pressed") == "true"
              and vp.get_attribute("#chip-chicken", "aria-pressed") == "true")
        check("revisit: notice explains the restored 침범 selection with a reset button",
              vp.eval_on_selector("#revisit", "e => e.hidden") is False
              and "지난번 방 침범 선택" in vp.inner_text("#revisit-sim") and "불러왔어요" in vp.inner_text("#revisit-sim")
              and vp.locator("#revisit-clear").count() == 1, vp.inner_text("#revisit") if vp.locator("#revisit").is_visible() else "hidden")
        vp.click("#revisit-clear")
        vp.wait_for_timeout(150)
        check("revisit: 처음 상태로 clears the saved sim and returns to default 51 (v16.7 delta line stays)",
              vp.inner_text("#hero-score").strip() == "51"
              and vp.evaluate("localStorage.getItem('banssik.v16.sim')") is None
              and vp.locator("#revisit-sim").count() == 0
              and vp.locator("#revisit-delta").count() == 1,
              vp.inner_text("#revisit") if vp.locator("#revisit").is_visible() else "hidden")
        # saved agreement → notice with 체크판 열기 + 합의서 다시 보기
        vp.evaluate("""() => { localStorage.setItem('banssik.v16.board', JSON.stringify({v:1, month:'2026-12', savedAt:'2026-12-29T00:00:00.000Z', week:'2026-12-20', score:42, names:{a:'효준', b:'민재'}, rules:{sleep:1}, me:[2,2,2,2,2,2,2,2], you:[4,2,4,3,3,4,2,4], checks:{}, ruleChecks:{}})); }""")
        vp.reload(wait_until="networkidle")
        vp.wait_for_timeout(350)
        check("revisit: saved agreement notice shows week, score, names, date and two links",
              vp.eval_on_selector("#revisit", "e => e.hidden") is False
              and "2026-12-20" in vp.inner_text("#revisit-board") and "42" in vp.inner_text("#revisit-board")
              and "효준" in vp.inner_text("#revisit-board") and "민재" in vp.inner_text("#revisit-board")
              and vp.locator('#revisit-board a[href="#board"]').count() == 1
              and vp.locator('#revisit-board a[href^="#me=v1."]').count() == 1, vp.inner_text("#revisit"))
        vp.click('#revisit-board a[href="#board"]')
        vp.wait_for_selector("#board-view", timeout=4000)
        check("revisit: [이번 달 체크판 열기] opens the saved board", "2026년 12월" in vp.inner_text("#board-month"))
        check("revisit: zero JS errors across restore flow", not [e for e in vperrs if e.startswith("pageerror")], vperrs)
        vctx.close()

        # ============================================================
        # L. v16.7 다시 찾아오기 — 지난 방문 기록(banssik.v16.last) 대비 변화 한 줄 + 손상 안내 + 결과 지난 합의서 대비
        # ============================================================
        lctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True, locale="ko-KR")
        lp = lctx.new_page()
        lperrs = attach_errors(lp)
        lp.goto(base + "/index.html", wait_until="networkidle")
        lp.wait_for_timeout(200)
        check("v16.7 last-visit: first-time visitor has no #revisit-delta line and no banssik.v16.last",
              lp.locator("#revisit-delta").count() == 0 and lp.evaluate("localStorage.getItem('banssik.v16.last')") is None)
        lp.click("#quick-up")
        lp.wait_for_timeout(150)
        last_saved = lp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.last'))")
        check("v16.7 last-visit: answering saves {simScore, simTop, simDate} to banssik.v16.last",
              last_saved["simScore"] == 69 and isinstance(last_saved.get("simDate"), str)
              and last_saved.get("simTop") and last_saved["simWeek"] == "2026-12-20", last_saved)
        # seed a previous visit (45점 · 1순위 수면) + restored sim state stand+vacuum+chicken (55점 · 1순위 수면)
        lp.evaluate("""() => {
          localStorage.setItem('banssik.v16.last', JSON.stringify({v:1, simScore:45, simTop:['수면'], simDate:'2026-12-29T01:00:00.000Z'}));
          localStorage.setItem('banssik.v16.sim', JSON.stringify({v:1, fx:{stand:1, vacuum:1, chicken:1}, quick:{}, ts:'2026-12-29T01:00:00.000Z'}));
        }""")
        load(lp, base + "/index.html")
        lp.wait_for_timeout(300)
        delta_txt = lp.inner_text("#revisit-delta")
        check("v16.7 last-visit: revisit shows one-line change — 지난번(2026년 12월 29일) 45 → 지금 55 (+10) · 1순위 수면 유지",
              lp.locator("#revisit-delta").count() == 1 and "지난 방문 대비" in delta_txt
              and "2026년 12월 29일" in delta_txt and "45" in delta_txt and "55" in delta_txt
              and "(+10)" in delta_txt and "1순위 수면 유지" in delta_txt, delta_txt)
        lp.click("#chip-chicken")
        lp.wait_for_timeout(150)
        after_click = lp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.last'))")
        check("v16.7 last-visit: after a chip change localStorage updates to the new score 51 while the session keeps comparing to the previous visit 45",
              after_click["simScore"] == 51 and "45" in lp.inner_text("#revisit-delta") and "(+6)" in lp.inner_text("#revisit-delta"),
              (after_click.get("simScore"), lp.inner_text("#revisit-delta")))
        # corrupt last record → Korean guidance line and the key is removed
        lp.evaluate("localStorage.setItem('banssik.v16.last', '{broken-json')")
        load(lp, base + "/index.html")
        lp.wait_for_timeout(300)
        check("v16.7 last-visit: corrupt banssik.v16.last shows the Korean guidance line and clears the key",
              lp.locator("#revisit-corrupt").count() == 1
              and "지난 방문 기록을 읽을 수 없어 새로 저장할게요. 이번 방문 점수는 그대로 계산돼요." in lp.inner_text("#revisit-corrupt")
              and lp.evaluate("localStorage.getItem('banssik.v16.last')") is None, lp.inner_text("#revisit"))
        # result last delta: previous agreement 45점 · 1순위 소음 → now 42점 · 1순위 수면
        lp.evaluate("""() => {
          localStorage.setItem('banssik.v16.last', JSON.stringify({v:1, resultScore:45, resultTop:['소음'], resultDate:'2026-12-29T01:00:00.000Z'}));
          localStorage.removeItem('banssik.v16.sim');
        }""")
        load(lp, base + "/index.html#demo=owl")
        lp.wait_for_selector("#result-view", timeout=6000)
        lp.wait_for_timeout(250)
        res_delta = lp.inner_text("#result-last-delta")
        check("v16.7 result: 지난번 합의서(2026년 12월 29일) 45 → 지금 42 (-3) · 1순위 소음 → 수면",
              lp.locator("#result-last-delta").count() == 1 and "지난번 합의서" in res_delta
              and "2026년 12월 29일" in res_delta and "45" in res_delta and "42" in res_delta
              and "(-3)" in res_delta and "1순위 소음 → 수면" in res_delta, res_delta)
        lp.click("#save-board")
        lp.wait_for_timeout(200)
        saved_after_board = lp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.last'))")
        check("v16.7 result: saving the board records {resultScore 42, resultTop[0] 수면} into banssik.v16.last",
              saved_after_board.get("resultScore") == 42 and saved_after_board.get("resultTop", [None])[0] == "수면", saved_after_board)
        check("v16.7 last-visit: zero JS errors across the delta flow",
              not [e for e in lperrs if e.startswith("pageerror")], lperrs)
        lctx.close()

        # ============================================================
        # B. Demo presets
        # ============================================================
        load(page, base + "/index.html#demo=clean")
        page.wait_for_selector("#result-view")
        page.wait_for_selector(".cand", timeout=6000)
        check("demo 깔끔주의 룸메: score 29, band 조금만 맞추면 편한 사이",
              page.inner_text("#verdict-score").strip() == "29" and "조금만 맞추면 편한 사이" in page.inner_text("#verdict-band"),
              (page.inner_text("#verdict-score"), page.inner_text("#verdict-band")))
        check("demo 깔끔주의 룸메: mild conflicts (dist < 50) get grey tags + muted summary rows",
              page.locator("#conflict-summary li.is-mild").count() == 3
              and page.locator("#conflict-summary .tag-mute").count() == 3)
        mute_style = page.evaluate(BADGE_STYLE_JS, ".area-card.is-top .area-rank.tag-mute")
        mute_sum_style = page.evaluate(BADGE_STYLE_JS, "#conflict-summary .tag-mute")
        check("demo 깔끔주의 룸메: grey mild badges keep contrast ≥ 4.5:1 (card + summary)",
              mute_style is not None and mute_sum_style is not None
              and contrast_ratio(mute_style["color"], mute_style["bg"]) >= 4.5
              and contrast_ratio(mute_sum_style["color"], mute_sum_style["bg"]) >= 4.5,
              (mute_style, mute_sum_style))
        check("demo 깔끔주의 룸메: result plan hot zones sleep/clean/chores",
              page.eval_on_selector_all("#result-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["sleep", "clean", "chores"])
        check("demo 깔끔주의 룸메: names 나 / 깔끔주의 룸메",
              page.input_value("#name-1") == "나" and page.input_value("#name-2") == "깔끔주의 룸메")
        check("demo 깔끔주의 룸메: top3 = 청소 / 빨래·쓰레기 / 수면 (measured-risk order, tie broken by area order)",
              [page.locator(".area-card.is-top .area-title").nth(i).inner_text().strip() for i in range(3)]
              == ["청소 주기와 정리 기준", "빨래·쓰레기 당번", "수면 시간과 조명"])

        load(page, base + "/index.html#demo=delivery")
        page.wait_for_selector("#result-view")
        page.wait_for_selector(".cand", timeout=6000)
        check("demo 배달파 룸메: score 40", page.inner_text("#verdict-score").strip() == "40", page.inner_text("#verdict-score"))
        check("demo 배달파 룸메: top3 = 예산 / 야식·배달 / 손님·귀가",
              [page.locator(".area-card.is-top .area-title").nth(i).inner_text().strip() for i in range(3)]
              == ["공용 물건 예산 감각", "야식·배달·요리", "손님 초대와 귀가 시간"])
        check("demo 배달파 룸메: 6 candidates (budget area has no measured category)",
              page.locator(".cand").count() == 6 and "예산 항목은 실측 카테고리 대신" in page.inner_text("#area-budget"),
              page.locator(".cand").count())

        load(page, base + "/index.html#demo=owl")
        page.wait_for_selector("#result-view")
        page.wait_for_selector(".cand", timeout=6000)
        check("demo 야행성 룸메: score 42 and 9 candidates",
              page.inner_text("#verdict-score").strip() == "42" and page.locator(".cand").count() == 9)
        check("demo 야행성 룸메: candidate week + GenRank category link",
              "2026-12-20" in page.locator(".cand-week").first.inner_text()
              and page.locator(".cand-week a").first.get_attribute("href") == "c/products-health-sleep.html")

        # ============================================================
        # C. Error states
        # ============================================================
        load(page, base + "/index.html#demo=nope", wait_until="load")
        page.wait_for_selector("#error-card", timeout=4000)
        check("error: unknown demo shows 샘플 룸메를 찾을 수 없어요",
              "샘플 룸메를 찾을 수 없어요" in page.inner_text("#error-card"))
        check("error: unknown demo offers restart + sample + home buttons",
              page.locator("#err-restart").is_visible() and page.locator("#err-demo").is_visible() and page.locator("#err-home").is_visible())
        page.click("#err-demo")
        page.wait_for_selector("#result-view", timeout=5000)
        check("error: 샘플 룸메로 체험하기 button recovers to result", page.locator("#verdict-score").is_visible())

        load(page, base + "/index.html#me=v1.broken", wait_until="load")
        page.wait_for_selector("#error-card", timeout=4000)
        check("error: invalid share link → 공유 링크를 읽을 수 없어요",
              "공유 링크를 읽을 수 없어요" in page.inner_text("#error-card") and "link-invalid" in page.inner_text("#error-card"))
        no_overflow(page, "error screen")
        page.click("#err-restart")
        page.wait_for_selector(".quiz")
        check("error: 내 답 고르기 시작 button recovers to quiz 1 / 8", page.inner_text(".quiz-step").strip() == "1 / 8")

        # empty token / invalid b token
        load(page, base + "/index.html#me=", wait_until="load")
        page.wait_for_selector("#error-card", timeout=4000)
        check("error: empty me token shows link-invalid", "공유 링크를 읽을 수 없어요" in page.inner_text("#error-card"))
        good_token = "v1." + "WzEsMSwxLDEsMSwxLDEsMV0"  # v1.[1,1,1,1,1,1,1,1]
        load(page, base + "/index.html#me=" + good_token + "&b=v1.zzzz", wait_until="load")
        page.wait_for_selector("#error-card", timeout=4000)
        check("error: invalid b token shows link-invalid", "공유 링크를 읽을 수 없어요" in page.inner_text("#error-card"))
        # valid both tokens → score 0 result is still a valid result (not an error)
        load(page, base + "/index.html#me=" + good_token + "&b=" + good_token)
        page.wait_for_selector("#result-view", timeout=4000)
        page.wait_for_selector(".cand", timeout=6000)
        check("empty-conflict result (all answers equal): score 0 and friendly band",
              page.inner_text("#verdict-score").strip() == "0"
              and "거의 똑같아요" in page.inner_text("#verdict-band"), page.inner_text("#verdict-band"))

        # unknown plain anchor is ignored (home stays)
        load(page, base + "/index.html#situations")
        page.wait_for_timeout(150)
        check("unknown anchor (#situations) keeps home visible", page.locator("#home-view").is_visible() and page.locator("#app").is_hidden())

        # board empty state
        load(page, base + "/index.html#board")
        page.wait_for_selector("#board-empty", timeout=4000)
        check("board empty state: guidance + CTA buttons",
              "아직 저장된 합의서가 없어요" in page.inner_text("#board-empty")
              and page.locator('#board-empty a[href="#start"]').count() == 1)

        # corrupt localStorage board
        page.evaluate("localStorage.setItem('banssik.v16.board', '{not json')")
        load(page, base + "/index.html#board")
        page.wait_for_selector("#board-empty", timeout=4000)
        check("board corrupt localStorage: guidance to restart + key cleared",
              "저장된 체크판을 읽을 수 없어" in page.inner_text("#board-empty")
              and page.evaluate("localStorage.getItem('banssik.v16.board')") is None)

        # ============================================================
        # D. Same-device flow (같이 앉아서 이어서 하기)
        # ============================================================
        load(page, base + "/index.html#start", wait_until="load")
        page.wait_for_selector(".quiz")
        answer_quiz(page, [3, 3, 3, 4, 2, 4, 4, 3])
        page.wait_for_selector("#share-panel", timeout=5000)
        page.click("#same-device")
        page.wait_for_selector(".quiz")
        check("same-device: quiz B starts with tag 룸메 답 고르기", "룸메 답 고르기" in page.inner_text(".stage-tag"))
        answer_quiz(page, content["baseline"]["answers"])
        page.wait_for_selector("#result-view", timeout=5000)
        page.wait_for_selector(".cand", timeout=6000)
        check("same-device: result score 40 for 배달파-like answers",
              page.inner_text("#verdict-score").strip() == "40", page.inner_text("#verdict-score"))
        check("same-device: names default 나 / 룸메",
              page.input_value("#name-1") == "나" and page.input_value("#name-2") == "룸메",
              (page.input_value("#name-1"), page.input_value("#name-2")))

        # ============================================================
        # E. Static SEO pages
        # ============================================================
        page.goto(base + "/index.html", wait_until="networkidle")
        page.click('.sit-link[href="situations/sleep.html"]')
        page.wait_for_load_state("networkidle")
        check("situation page: navigates from home and shows h1", page.inner_text("h1").strip() == "수면 시간과 조명")
        check("situation page: 3 rules, 3 conflicts, 3 FAQ, 3 GenRank candidates",
              page.locator(".rule-list li").count() == 3 and page.locator(".conflict-list li").count() == 3
              and page.locator("details.faq").count() == 3 and page.locator(".rank-row").count() == 3)
        check("situation page: GenRank source link + week + demo CTA",
              page.locator(".src-link").first.inner_text().strip() == "GenRank.com 원본 ↗"
              and "측정 주 2026-12-20" in page.inner_text("#genrank")
              and page.locator('a[href="../index.html#demo=owl"]').count() == 1)
        page.goto(base + "/c/products-health-sleep.html", wait_until="networkidle")
        check("category page: 8 ranked brands, 5-week table, 3 questions",
              page.locator(".rank-row").count() == 8 and page.locator(".rank-table").nth(0).locator("tbody tr").count() == 8
              and page.locator(".q-list li").count() == 3)
        check("category page: 6-surface mention matrix (8 brands x 6 surfaces + coverage, Naver AI Tab column)",
              page.locator("#matrix .matrix-table tbody tr").count() == 8
              and page.locator("#matrix .matrix-table thead th").count() == 8
              and "Naver AI Tab" in page.inner_text("#matrix")
              and "실측 위험 가중치 r = 23.9" in page.inner_text("#matrix"))
        brand_href = page.locator(".rank-name").first.get_attribute("href")
        page.goto(base + "/" + brand_href, wait_until="networkidle")
        check("brand page: h1 = brand name and links back to category",
              page.inner_text("h1").strip() == sleep_cat["brands"][0]["name"]
              and page.locator('a[href="../products-health-sleep.html"]').count() >= 1)
        check("brand page: 5-week history rows + GenRank original link + 4-week surface mentions",
              page.locator(".rank-table tbody tr").count() == 5
              and "GenRank.com 원본 페이지 보기 ↗" in page.inner_text(".doc")
              and "화면 언급 (4주)" in page.inner_text(".doc") and "화면 커버리지 4/6" in page.inner_text(".doc"))
        page.goto(base + "/guide/how-it-works.html", wait_until="networkidle")
        guide = page.inner_text(".doc")
        check("guide page: GenRank 실측 vs 사용자 입력 + privacy + risk formula",
              "GenRank 실측" in guide and "사용자 입력" in guide and "서버로 전송되지 않아요" in guide
              and "싸움 위험 지수" in guide and "실측 위험 가중치" in guide)
        page.goto(base + "/guide/trouble.html", wait_until="networkidle")
        trouble = page.inner_text(".doc")
        check("trouble page: lists empty / slow / 8s timeout / link / storage / court-ledger / clipboard states with code locations",
              "안 될 때 화면에 나오는 말" in page.inner_text("h1") and "빈 결과" in trouble and "느린 응답 (1.2초)" in trouble
              and "8초 타임아웃" in trouble and "localStorage 차단" in trouble and "판결 장부 손상" in trouble
              and "클립보드 복사 차단" in trouble and "지난 기록 손상" in trouble
              and page.locator(".trouble-table tbody tr").count() == 13)
        page.goto(base + "/404.html", wait_until="networkidle")
        check("404 page: Korean guidance + home link",
              "페이지를 찾을 수 없어요" in page.inner_text("h1") and page.locator('a[href="/ai-blind-draft/index.html"]').count() >= 1)
        page.close()
        ctx.close()

        # ============================================================
        # F. Slow / failed snapshot
        # ============================================================
        sctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        sp = sctx.new_page()
        sp.goto(base_slow + "/index.html#demo=owl", wait_until="domcontentloaded")
        sp.wait_for_selector("#data-status", timeout=5000)
        t0 = sp.inner_text("#data-status")
        check("slow snapshot: loading notice shown first", "불러오는 중이에요" in t0, t0)
        sp.wait_for_function("document.getElementById('data-status') && document.getElementById('data-status').textContent.indexOf('시간이 걸리고 있어요') >= 0", timeout=4000)
        check("slow snapshot: after 1.2s shows slow guidance", "시간이 걸리고 있어요" in sp.inner_text("#data-status"))
        check("slow snapshot: rule options usable while loading", sp.locator("#area-sleep .rule-opt").count() == 3)
        sp.wait_for_selector(".cand", timeout=8000)
        check("slow snapshot: candidates appear after response", sp.locator(".cand").count() == 9 and sp.locator("#data-status").count() == 0)
        sctx.close()

        fctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True, locale="ko-KR")
        fp = fctx.new_page()
        ferrs = attach_errors(fp)
        fp.route("**/data/snapshot.json", lambda route: route.abort())
        fp.goto(base + "/index.html#demo=owl", wait_until="load")
        fp.wait_for_selector(".data-status.is-failed", timeout=6000)
        fail_text = fp.inner_text("#data-status")
        check("network failure: failed banner explains + says rules/PNG/ICS still work",
              "GenRank 실측 후보를 불러오지 못했어요" in fail_text and "그대로 만들 수 있어요" in fail_text, fail_text)
        check("network failure: candidate areas show fallback note instead of brands",
              fp.locator(".cand").count() == 0 and fp.locator(".cand-note").count() >= 3)
        check("network failure: score still uses the baked 2026-12-20 risk weights (42, w 0.739)",
              fp.inner_text("#verdict-score").strip() == "42"
              and "w 0.739 = 0.5 + 23.9/100" in fp.inner_text("#area-sleep .risk-line"),
              fp.inner_text("#area-sleep .risk-line")[:160])
        check("network failure: rule options still selectable",
              fp.locator("#area-sleep .rule-opt").count() == 3)
        fp.locator('input[name="rule-sleep"][value="2"]').check()
        check("network failure: rule selection still works", fp.locator('input[name="rule-sleep"][value="2"]').is_checked())
        with fp.expect_download(timeout=8000) as dli:
            fp.click("#save-png")
        check("network failure: agreement PNG still exports", dli.value.suggested_filename == "방규칙-합의서.png")
        fp.unroute("**/data/snapshot.json")
        fp.click("#retry-data")
        fp.wait_for_selector(".cand", timeout=8000)
        check("network failure: 다시 불러오기 loads 9 candidates and removes banner",
              fp.locator(".cand").count() == 9 and fp.locator("#data-status").count() == 0)
        # console errors from the aborted fetch are expected; make sure no page errors
        page_errs = [e for e in ferrs if e.startswith("pageerror")]
        check("network failure: zero page errors", not page_errs, page_errs)
        fctx.close()

        # ---- empty result: snapshot answers with 0 brands in a category
        ectx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        ep = ectx.new_page()
        empty_snap = json.loads(json.dumps(snap))
        empty_snap["risk"] = json.loads((DIST / "data" / "snapshot.json").read_text(encoding="utf-8"))["risk"]
        for c in empty_snap["categories"]:
            if c["key"] == "products-health-sleep":
                c["brands"] = []
        ep.route("**/data/snapshot.json", lambda route: route.fulfill(
            status=200, content_type="application/json", body=json.dumps(empty_snap)))
        ep.goto(base + "/index.html#demo=owl", wait_until="load")
        ep.wait_for_selector("#result-view", timeout=5000)
        ep.wait_for_timeout(400)
        check("empty result: a category with 0 brands shows the Korean empty note (no crash)",
              "이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요." in ep.inner_text("#area-sleep")
              and ep.locator("#area-sleep .cand").count() == 0 and ep.locator(".cand").count() == 6,
              ep.inner_text("#area-sleep")[:200])
        check("empty result: score and rule picker still work", ep.inner_text("#verdict-score").strip() == "42"
              and ep.locator("#area-sleep .rule-opt").count() == 3)
        ectx.close()

        # ============================================================
        # G. localStorage unavailable
        # ============================================================
        lctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        lp = lctx.new_page()
        lp.add_init_script("Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } });")
        lp.goto(base + "/index.html#demo=owl", wait_until="load")
        lp.wait_for_selector("#result-view", timeout=5000)
        lp.click("#save-board")
        lp.wait_for_timeout(100)
        check("localStorage blocked: save-board shows Korean warning",
              "기기 저장소를 쓸 수 없어" in lp.inner_text("#save-msg"), lp.inner_text("#save-msg"))
        lp.evaluate("location.hash = '#board'")
        lp.wait_for_selector("#board-empty", timeout=4000)
        check("localStorage blocked: board empty state explains + keeps PNG/ICS available",
              "기기 저장소를 쓸 수 없어요" in lp.inner_text("#board-empty") and "PNG" in lp.inner_text("#board-empty"))
        lctx.close()

        # ============================================================
        # H. GitHub Pages subpath shape (/ai-blind-draft/)
        # ============================================================
        pctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True, locale="ko-KR")
        pp = pctx.new_page()
        perrs = attach_errors(pp)
        pp.goto(base_sub + "/", wait_until="networkidle")
        check("subpath: home loads under /ai-blind-draft/", pp.inner_text(".hero-title").strip() == "반씩 살기")
        pp.goto("about:blank")
        pp.goto(base_sub + "/#demo=owl", wait_until="networkidle")
        pp.wait_for_selector(".cand", timeout=6000)
        check("subpath: demo result loads + 9 candidates", pp.locator(".cand").count() == 9)
        chref = pp.locator("#area-sleep .cand-name").first.get_attribute("href")
        check("subpath: candidate href is relative (c/...)", chref.startswith("c/products-health-sleep/"), chref)
        pp.goto("about:blank")
        pp.goto(base_sub + "/" + chref, wait_until="networkidle")
        check("subpath: brand page opens from candidate link", sleep_cat["brands"][0]["name"] in pp.inner_text("h1"))
        pp.goto("about:blank")
        pp.goto(base_sub + "/#start", wait_until="load")
        pp.wait_for_selector(".quiz")
        answer_quiz(pp, content["baseline"]["answers"])
        pp.wait_for_selector("#share-panel", timeout=5000)
        sl = pp.input_value("#share-link")
        check("subpath: share link keeps /ai-blind-draft/ path", sl.startswith(base_sub + "/") and "#me=v1." in sl, sl[:120])
        check("subpath: zero JS errors", not perrs, perrs)
        pctx.close()

        # ============================================================
        # J. v16.3 10초 갈등 판결소 + 판결 영수증 PNG + localStorage 판결 장부
        # ============================================================
        ctmp = Path(tempfile.mkdtemp(prefix="bs-court-"))
        cctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True, locale="ko-KR",
                                   permissions=["clipboard-read", "clipboard-write"])
        cp = cctx.new_page()
        cerrs = attach_errors(cp)
        cp.goto(base + "/index.html", wait_until="networkidle")
        cp.wait_for_timeout(200)
        check("court: hero #court-btn links #court and 6/2/3 chips exist",
              cp.get_attribute("#court-btn", "href") == "#court" and cp.locator("[data-court-case]").count() == 6
              and cp.locator("[data-court-side]").count() == 2 and cp.locator("[data-court-situation]").count() == 3)
        cp.click("#court-btn")
        cp.wait_for_timeout(250)
        check("court: #court-btn jumps to #court anchor and court verdict is visible",
              cp.evaluate("location.hash") == "#court" and cp.locator("#court-verdict").is_visible()
              and cp.locator("#court").bounding_box()["y"] < 200)
        check("court: default food/A/before verdict = 반씩 (mid r 5.3) with next action and clause",
              "반씩 — 오늘은 나(A)가 먼저 접고, 다음 회차에 룸메(B)가 같은 만큼 양보해요." in cp.inner_text("#court-headline")
              and "오늘 양보 · 나(A) / 다음 회차 · 룸메(B)" in cp.inner_text("#court-decision")
              and "실측 위험 중간(r 5.3 · w 0.553)" in cp.inner_text("#court-note")
              and "오늘 야식 배달은 나(A)가 참고 · 냄새 강한 메뉴는 공용 테이블에서 먹어요." in cp.inner_text("#court-action")
              and "야식·배달은 주 2회까지" in cp.inner_text("#court-clause"))
        ev0 = cp.inner_text("#court-evidence")
        check("court: evidence cites real snapshot numbers (화면 분열 2.1 · 4주 변동 13.8 · r 5.3 · w 0.553 · 1.24배 · 5주 1위)",
              "화면 분열 2.1 · 4주 변동 13.8 · 단독 언급 0.0 → r 5.3 · w 0.553" in ev0
              and "1위 컬리 (Kurly) 129.6 ÷ 2위 쿠팡 104.6 = 1.24배" in ev0
              and "5주 내내 1위 컬리 (Kurly)" in ev0 and cp.locator("#court-evidence li").count() == 3)
        check("court: static GenRank source link points to genrank.com",
              cp.locator("#court-verdict .court-source a").get_attribute("href").startswith("https://www.genrank.com/"))
        # ---- v16.5 판결 영수증 버튼 바로 아래 다음 행동 3단계
        cns_gap = cp.evaluate("() => { const a=document.querySelector('#court-actions, .court-actions').getBoundingClientRect(); const n=document.querySelector('#court-next-steps').getBoundingClientRect(); return Math.round(n.top - a.bottom); }")
        check("v16.5 court: next action 3 steps right under the verdict receipt PNG button",
              cp.locator("#court-next-steps").count() == 1 and cp.locator("#court-next-steps ol li").count() == 3
              and "판결 영수증을 받은 뒤 다음 행동 3단계" in cp.inner_text("#court-next-steps")
              and "판결 영수증 PNG 저장" in cp.inner_text("#court-next-steps")
              and "이번 달 판결 장부 확인" in cp.inner_text("#court-next-steps")
              and cp.locator("#court-next-steps a[href='#start']").count() == 1 and 0 <= cns_gap <= 120, cns_gap)
        # ---- v16.6 판결 요약 복사 원버튼
        check("v16.6 court: 판결 요약 복사 one button (≥44px) sits inside #court-next-steps",
              cp.locator("#court-next-steps #copy-court-btn").count() == 1
              and cp.inner_text("#copy-court-btn").strip() == "판결 요약 복사"
              and cp.locator("#copy-court-btn").bounding_box()["height"] >= 44)
        cp.click("#copy-court-btn")
        cp.wait_for_selector("#court-copy-msg.ok", timeout=4000)
        court_clip = cp.evaluate("navigator.clipboard.readText()")
        check("v16.6 court: clipboard holds verdict, next action, 추천 합의 조항, evidence, week + feedback",
              "판결 요약을 복사했어요" in cp.inner_text("#court-copy-msg")
              and "[반씩 살기 · 10초 갈등 판결소]" in court_clip and "판결:" in court_clip
              and "양보:" in court_clip and "다음 행동:" in court_clip and "추천 합의 조항:" in court_clip
              and "근거:" in court_clip and "출처: GenRank.com · 측정 주 2026-12-20" in court_clip,
              (court_clip[:200], cp.inner_text("#court-copy-msg")))

        # sleep case (high measured risk r 23.9) — A wins, B yields today
        cp.click("#court-case-sleep")
        cp.wait_for_timeout(100)
        check("court: 수면 case (r 23.9 높음) → 나(A) 손을 들어요, 오늘 양보 룸메(B)",
              cp.inner_text("#court-headline").strip() == "나(A) 손을 들어요 — 실측 위험 높음(r 23.9)이라 오늘 양보는 룸메(B) 몫이에요."
              and "오늘 양보 · 룸메(B) / 다음 회차 · 나(A)" in cp.inner_text("#court-decision")
              and "오늘 밤 스탠드·이어폰은 룸메(B)가 지켜요 · 내일 아침 알람은 나(A)가 먼저 끄고 깨워요." in cp.inner_text("#court-action"))
        evs = cp.inner_text("#court-evidence")
        check("court: 수면 evidence cites 분열 35.4 · 변동 23.8 · 단독 12.5 · 51.2 ÷ 41.7 = 1.23배 · solo brand",
              "화면 분열 35.4 · 4주 변동 23.8 · 단독 언급 12.5 → r 23.9 · w 0.739" in evs
              and "1위 컴포럽 프리미엄 암막 수면안대 51.2 ÷ 2위 템퍼 41.7 = 1.23배" in evs
              and "한 화면만 말한 브랜드: 재우다 프리미엄 수면 안대 (7위, 1/6 화면)" in evs)
        check("court: 수면 note quotes w 0.739 and 추천 합의 조항 is the sleep rule",
              "높은 실측 위험(r 23.9 · w 0.739)" in cp.inner_text("#court-note")
              and "늦게 자는 사람은 스탠드·이어폰만 쓰고" in cp.inner_text("#court-clause"))

        # side B: claim flips, defendant name flips
        cp.click("#court-side-B")
        cp.wait_for_timeout(100)
        check("court: side B flips verdict to 룸메(B) 손을 들어요 and swaps names in next action",
              cp.inner_text("#court-headline").startswith("룸메(B) 손을 들어요 — 실측 위험 높음(r 23.9)")
              and "오늘 양보 · 나(A) / 다음 회차 · 룸메(B)" in cp.inner_text("#court-decision")
              and "오늘 밤 스탠드·이어폰은 나(A)가 지켜요 · 내일 아침 알람은 룸메(B)가 먼저 끄고 깨워요." in cp.inner_text("#court-action")
              and cp.get_attribute("#court-side-B", "aria-pressed") == "true")
        # situation violated → the violator (other) yields regardless of r
        cp.click("#court-sit-violated")
        cp.wait_for_timeout(100)
        check("court: 이미 합의 위반 → 상대(나(A))가 양보 + 위반 1회 note",
              cp.inner_text("#court-headline").strip() == "룸메(B) 손을 들어요 — 이미 합의를 어긴 쪽(나(A))이 오늘 양보해요."
              and "위반 1회를 장부에 남기고" in cp.inner_text("#court-note")
              and "오늘 양보 · 나(A) / 다음 회차 · 룸메(B)" in cp.inner_text("#court-decision"))
        cp.click("#court-sit-second")
        cp.wait_for_timeout(100)
        check("court: 이번 주 두 번째 → 반복 위반은 규칙을 숫자로 다시 못 박기",
              cp.inner_text("#court-headline").strip() == "이번 주 두 번째 반복 — 나(A)가 오늘 양보하고 규칙을 숫자로 다시 못 박아요."
              and "실측 r 23.9·w 0.739 기준으로 다음 행동을 고정해요." in cp.inner_text("#court-note"))
        # low & mid & budget cases
        cp.click("#court-side-A")
        cp.click("#court-sit-before")
        cp.wait_for_timeout(80)
        cp.click("#court-case-money")
        cp.wait_for_timeout(100)
        evm = cp.inner_text("#court-evidence")
        check("court: 배달비 case (예산 → 평균 r 9.3 · w 0.593, 음식 배달 참고) verdict 반씩 + next action",
              "반씩 — 오늘은 나(A)가 먼저 접고" in cp.inner_text("#court-headline")
              and "연결된 실측 카테고리 없음 → 6개 카테고리 평균 r 9.3 · w 0.593 (= 0.5 + 9.3/100)" in evm
              and "배달비가 걸린 음식 배달: 화면 분열 2.1 · 4주 변동 13.8 · 단독 언급 0.0 → r 5.3 · w 0.553" in evm
              and "이번 주 배달비는 나(A)가 60% 부담 · 다음 주부터 영수증 사진으로 반반 정산해요." in cp.inner_text("#court-action"))
        cp.click("#court-case-space")
        cp.wait_for_timeout(100)
        evp = cp.inner_text("#court-evidence")
        check("court: 공용 공간 case (r 0.6 낮음) → 낮은 실측 위험, 싸움으로 키우지 말기 + 넷플릭스 437.0 ÷ TVING 393.4 = 1.11배",
              cp.inner_text("#court-headline").strip() == "실측 위험이 낮은 영역(r 0.6) — 싸움으로 키우지 말고 오늘은 나(A)가 한 번 접어요."
              and "1위 넷플릭스 437.0 ÷ 2위 TVING 393.4 = 1.11배" in evp
              and "화면 분열 0.0 · 4주 변동 1.9 · 단독 언급 0.0 → r 0.6 · w 0.506" in evp
              and "오늘 공용 공간 정리는 나(A)가 10분 먼저 · 손님 초대는 24시간 전에 말해요." in cp.inner_text("#court-action"))
        cp.click("#court-case-temp")
        cp.wait_for_timeout(100)
        evt = cp.inner_text("#court-evidence")
        check("court: 냉난방 case (r 4.7 낮음) → 낮은 실측 위험 + 5주 1위 변동 Samsung → LG전자",
              "실측 위험이 낮은 영역(r 4.7)" in cp.inner_text("#court-headline")
              and "화면 분열 4.2 · 4주 변동 10.0 · 단독 언급 0.0 → r 4.7 · w 0.547" in evt
              and "5주 1위 변동: Samsung Electronics(11-22) → LG전자(12-20)" in evt)
        cp.click("#court-case-clean")
        cp.wait_for_timeout(100)
        check("court: 세제·청소 case (r 16.8 높음) → 나(A) 손을 들어요, 설거지 면제 next action",
              cp.inner_text("#court-headline").strip() == "나(A) 손을 들어요 — 실측 위험 높음(r 16.8)이라 오늘 양보는 룸메(B) 몫이에요."
              and "오늘 설거지는 룸메(B) 담당 · 공용 세제는 다음 회차 나(A)가 구매해요." in cp.inner_text("#court-action")
              and "5주 1위 변동: 커클랜드 울트라 클린(12-13) → 자연퐁 스팀워시(12-20)" in cp.inner_text("#court-evidence"))

        # receipt canvas: size, torn edge transparency, doc number, save → PNG + ledger
        cp.click("#court-case-food")
        cp.wait_for_timeout(100)
        rec = cp.evaluate("""() => {
          const c = document.getElementById('receipt-canvas');
          const ctx = c.getContext('2d');
          const edge = ctx.getImageData(18, 1, 1, 1).data[3];
          const paper = ctx.getImageData(540, 300, 1, 1).data[3];
          let redPix = 0;
          for (let y = 500; y < 980; y += 4) {
            for (let x = 760; x < 1040; x += 4) {
              const d = ctx.getImageData(x, y, 1, 1).data;
              if (d[0] > 120 && d[1] < 100 && d[2] < 100 && d[3] > 100) redPix++;
            }
          }
          return { w: c.width, h: c.height, edge, paper, redPix, len: c.toDataURL('image/png').length };
        }""")
        check("court receipt canvas: 1080×1350, torn transparent notch at edge, opaque paper, red 판결 확정 stamp pixels, PNG data > 100KB",
              rec["w"] == 1080 and rec["h"] == 1350 and rec["edge"] == 0 and rec["paper"] == 255
              and rec["redPix"] >= 20 and rec["len"] > 100000, rec)
        today = time.strftime("%Y%m%d")
        check("court: doc number preview shows today-1호 (다음 판결) and ledger shows 0건",
              f"제 {today}-1호 (다음 판결)" in cp.inner_text("#court-docno") and "판결 0건" in cp.inner_text("#court-ledger"))
        with cp.expect_download(timeout=8000) as dli:
            cp.click("#court-save")
        rec_dl = dli.value
        check("court: 판결 확정 downloads 방규칙-판결-영수증.png", rec_dl.suggested_filename == "방규칙-판결-영수증.png", rec_dl.suggested_filename)
        rec_path = ctmp / "receipt.png"
        rec_dl.save_as(str(rec_path))
        rw, rh = png_size(rec_path)
        check("court receipt PNG: 1080×1350 portrait and file > 80KB", rw == 1080 and rh == 1350 and rec_path.stat().st_size > 80000,
              (rw, rh, rec_path.stat().st_size))
        check("court: save message confirms ledger + doc no shows saved state",
              "이번 달 1번째 판결로 장부에 남겼어요" in cp.inner_text("#court-msg")
              and f"제 {today}-1호 (이번 달 1번째 판결로 장부에 저장됨)" in cp.inner_text("#court-docno"))
        led = cp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.court'))")
        check("court ledger: localStorage banssik.v16.court total 1, side A 1/B 0 (food mid-band → A yields)",
              led["total"] == 1 and led["side"] == {"A": 1, "B": 0} and led["month"] == time.strftime("%Y-%m"), led)
        check("court ledger text: 이번 달 판결 1건 + 양보 균형 (나(A)가 1건 더 양보)",
              "판결 1건" in cp.inner_text("#court-ledger") and "양보 균형: 나(A)가 1건 더 양보했어요 (1 : 0)" in cp.inner_text("#court-ledger"))
        # sleep case (A wins → B yields) → balance 1:1
        cp.click("#court-case-sleep")
        cp.wait_for_timeout(100)
        with cp.expect_download(timeout=8000) as dli:
            cp.click("#court-save")
        cp.wait_for_timeout(80)
        led2 = cp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.court'))")
        check("court ledger: second verdict (sleep, B yields) → total 2, side 1:1, balance 반반",
              led2["total"] == 2 and led2["side"] == {"A": 1, "B": 1}
              and "판결 2건" in cp.inner_text("#court-ledger") and "양보 균형: 반반 (1 : 1)" in cp.inner_text("#court-ledger"))
        check("court: second verdict doc number uses seq 2 (YYYYMMDD-2호)",
              f"제 {today}-2호" in cp.inner_text("#court-docno"))
        # save the same selection again → total 3, B 2
        with cp.expect_download(timeout=8000) as dli:
            cp.click("#court-save")
        cp.wait_for_timeout(80)
        led3 = cp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.court'))")
        check("court ledger: same selection saved again → total 3, side 1:2, 룸메(B) 1건 더 양보",
              led3["total"] == 3 and led3["side"] == {"A": 1, "B": 2}
              and "양보 균형: 룸메(B)가 1건 더 양보했어요 (1 : 2)" in cp.inner_text("#court-ledger"), led3)
        # reload → ledger persists
        cp.reload(wait_until="networkidle")
        cp.wait_for_timeout(250)
        check("court ledger: reload restores this month's count (3건) and balance",
              "판결 3건" in cp.inner_text("#court-ledger") and "(1 : 2)" in cp.inner_text("#court-ledger"))
        # reset ledger: two-click arming
        cp.click("#court-ledger-reset")
        check("court ledger reset: first click only arms the button",
              "한 번 더 누르면 지워요" in cp.inner_text("#court-ledger-reset")
              and cp.evaluate("localStorage.getItem('banssik.v16.court')") is not None)
        cp.click("#court-ledger-reset")
        cp.wait_for_timeout(100)
        check("court ledger reset: second click clears localStorage and shows 0건",
              cp.evaluate("localStorage.getItem('banssik.v16.court')") is None
              and "판결 0건" in cp.inner_text("#court-ledger") and "판결 장부를 지웠어요" in cp.inner_text("#court-msg"))
        # corrupt ledger JSON → guidance + key cleared
        cp.evaluate("localStorage.setItem('banssik.v16.court', '{not json')")
        cp.reload(wait_until="networkidle")
        cp.wait_for_timeout(250)
        check("court ledger corrupt JSON: guidance shown, key cleared, receipt still drawn",
              "저장된 판결 장부를 읽을 수 없어 새로 시작할게요" in cp.inner_text("#court-ledger")
              and cp.evaluate("localStorage.getItem('banssik.v16.court')") is None
              and cp.evaluate("document.getElementById('receipt-canvas').toDataURL().length") > 100000)
        with cp.expect_download(timeout=8000) as dli:
            cp.click("#court-save")
        cp.wait_for_timeout(80)
        check("court ledger corrupt: a new verdict restarts the ledger (total 1)",
              cp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.court')).total") == 1
              and "판결 1건" in cp.inner_text("#court-ledger"))
        check("court: zero JS errors across court flow", not cerrs, cerrs)
        cctx.close()

        # court ledger with localStorage blocked → warning, receipt PNG still downloads
        cblk = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True, locale="ko-KR")
        cbp = cblk.new_page()
        cb_errs = attach_errors(cbp)
        cbp.add_init_script("Object.defineProperty(window, 'localStorage', { get() { throw new Error('blocked'); } });")
        cbp.goto(base + "/index.html", wait_until="load")
        cbp.wait_for_timeout(250)
        check("court ledger blocked: guidance explains PNG still works",
              "이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요." in cbp.inner_text("#court-ledger"))
        with cbp.expect_download(timeout=8000) as dli:
            cbp.click("#court-save")
        cbp.wait_for_timeout(100)
        check("court ledger blocked: receipt PNG still downloads + warning message",
              dli.value.suggested_filename == "방규칙-판결-영수증.png" and "장부를 저장할 수 없어요" in cbp.inner_text("#court-msg"))
        check("court ledger blocked: zero page errors", not [e for e in cb_errs if e.startswith("pageerror")], cb_errs)
        cblk.close()

        # static court guide page /guide/court.html
        gctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        gp = gctx.new_page()
        gp.goto(base + "/guide/court.html", wait_until="networkidle")
        check("court page: h1 + 6 case cards + 6-row evidence table + GenRank links",
              "싸울 때마다 10초 만에 여는 방 규칙 판결 영수증" in gp.inner_text("h1")
              and gp.locator(".court-case-card").count() == 6 and gp.locator(".court-table tbody tr").count() == 6
              and gp.locator('.doc a[href^="https://www.genrank.com/"]').count() >= 6)
        check("court page: static example verdicts cite measured r/w and next actions",
              "r 23.9" in gp.inner_text(".doc") and "r 16.8" in gp.inner_text(".doc") and "평균 r 9.3" in gp.inner_text(".doc")
              and "오늘 설거지는 룸메(B) 담당" in gp.inner_text(".doc"))
        no_overflow(gp, "desktop court page")
        gp.locator('.cta-box a[href="../index.html#court"]').click()
        gp.wait_for_selector("#court-verdict", timeout=5000)
        check("court page: CTA opens home #court with the interactive court",
              "index.html#court" in gp.evaluate("location.href") and gp.locator("#court-save").is_visible())
        gctx.close()

        # ============================================================
        # K. v16.6 단톡방 문구 — navigator.share 지원 시 공유 버튼 + 클립보드 차단 시 수동 복사칸
        # ============================================================
        share_ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        share_ctx.add_init_script("Object.defineProperty(navigator,'share',{value:function(d){window.__shared=d; return Promise.resolve();}, configurable:true});")
        sp2 = share_ctx.new_page()
        sp2.goto(base + "/index.html#demo=owl", wait_until="networkidle")
        sp2.wait_for_selector("#result-view", timeout=6000)
        sp2.wait_for_timeout(200)
        check("v16.6 share: 공유 시트로 보내기 is revealed only when navigator.share exists",
              sp2.evaluate("document.getElementById('share-chat-result').hidden") is False
              and sp2.inner_text("#share-chat-result").strip() == "공유 시트로 보내기")
        sp2.click("#share-chat-result")
        sp2.wait_for_timeout(200)
        shared = sp2.evaluate("window.__shared || null")
        check("v16.6 share: navigator.share receives the same 단톡방 문구 and shows shared feedback",
              bool(shared) and shared.get("title") == "반씩 살기" and "[반씩 살기 · 방 규칙 합의서]" in shared.get("text", "")
              and "공유 시트로 보냈어요." in sp2.inner_text("#copy-chat-msg"), shared)
        load(sp2, base + "/index.html#court")
        sp2.wait_for_timeout(250)
        check("v16.6 court: 판결 요약 복사 + 공유 버튼 revealed with navigator.share",
              sp2.locator("#court-next-steps #copy-court-btn").count() == 1
              and sp2.inner_text("#copy-court-btn").strip() == "판결 요약 복사"
              and sp2.evaluate("document.getElementById('share-court-btn').hidden") is False)
        sp2.click("#share-court-btn")
        sp2.wait_for_timeout(200)
        cshared = sp2.evaluate("window.__shared || null")
        check("v16.6 court share: navigator.share receives the court verdict summary",
              bool(cshared) and "[반씩 살기 · 10초 갈등 판결소]" in cshared.get("text", "")
              and "판결:" in cshared.get("text", "") and "추천 합의 조항:" in cshared.get("text", ""), cshared)
        share_ctx.close()

        fb_ctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        fb_ctx.add_init_script("Object.defineProperty(navigator,'clipboard',{value:{writeText:function(){return Promise.reject(new Error('denied'));}}, configurable:true}); document.execCommand=function(){return false;};")
        fp = fb_ctx.new_page()
        fp.goto(base + "/index.html#demo=owl", wait_until="networkidle")
        fp.wait_for_selector("#result-view", timeout=6000)
        fp.wait_for_timeout(200)
        fp.click("#copy-chat-result")
        fp.wait_for_timeout(300)
        check("v16.6 copy fallback: blocked clipboard shows a clear warning + readable manual-copy textarea",
              fp.inner_text("#copy-chat-msg").strip() == "복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요."
              and "warn" in (fp.get_attribute("#copy-chat-msg", "class") or "")
              and fp.evaluate("!document.getElementById('chat-fallback').hidden")
              and "[반씩 살기 · 방 규칙 합의서]" in fp.input_value("#chat-fallback"))
        load(fp, base + "/index.html#court")
        fp.wait_for_timeout(250)
        fp.click("#copy-court-btn")
        fp.wait_for_timeout(300)
        check("v16.6 copy fallback: court 판결 요약 also falls back to a manual-copy textarea",
              fp.inner_text("#court-copy-msg").strip() == "복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요."
              and fp.evaluate("!document.getElementById('court-chat-fallback').hidden")
              and "판결:" in fp.input_value("#court-chat-fallback"))
        fb_ctx.close()

        # ============================================================
        # I. Mobile 390×844
        # ============================================================
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                   is_mobile=True, has_touch=True, accept_downloads=True, locale="ko-KR")
        mp = mctx.new_page()
        merrs = attach_errors(mp)
        mp.goto(base + "/index.html", wait_until="networkidle")
        mp.wait_for_timeout(200)
        check("mobile home: zero JS errors", not merrs, merrs)
        no_overflow(mp, "mobile home")
        mkn = mp.locator("#knock").bounding_box()
        check("mobile home v16.4: closed door card + 똑똑 button fit in the first 844px viewport (button ≥ 44px)",
              mkn["y"] + mkn["height"] <= 844
              and mp.locator("#knock-btn").bounding_box()["height"] >= 44
              and mp.locator("#knock svg.knock-door-svg").is_visible(), mkn)
        check("mobile home v16.4: 4 direction buttons are ≥ 44px and feed the same simulator (절대 안 돼 ×3 → 69)",
              all(mp.locator(f"#quick-{d}").bounding_box()["height"] >= 44 for d in ("up", "left", "right", "down"))
              and mp.eval_on_selector("#quick-up", "e => e.scrollWidth <= e.clientWidth + 1"))
        mp.locator("#quick-up").scroll_into_view_if_needed()
        mp.wait_for_timeout(150)
        mp.locator("#quick-up").tap()
        mp.wait_for_timeout(150)
        check("mobile home v16.4: tapping ↑ 절대 안 돼 ×3 on 새벽 2시 치킨 → 69, tape ×3",
              mp.inner_text("#hero-score").strip() == "69" and mp.text_content("#tape-bed1-text") == "침대 1 충돌 ×3")
        no_overflow(mp, "mobile home with quick answer applied")
        mp.locator("#quick-reset").tap()
        mp.wait_for_timeout(120)
        check("mobile home v16.4: 4방향 선택 지우기 restores the default 51 state", mp.inner_text("#hero-score").strip() == "51")
        mp.evaluate("window.scrollTo(0, 0)")
        mp.wait_for_timeout(80)
        check("mobile home: start button visible in first viewport",
              mp.locator("#start-btn").is_visible() and mp.locator("#start-btn").bounding_box()["y"] < 844)
        btns = mp.locator(".hero-actions .btn")
        check("mobile home: touch targets ≥ 44px",
              all(btns.nth(i).bounding_box()["height"] >= 44 for i in range(btns.count())))
        check("mobile home: 3 preset cards stacked and visible",
              mp.locator(".preset").count() == 3 and mp.locator("#preset-owl").is_visible())
        ht = mp.locator("#home-top").bounding_box()
        md = mp.locator("#simulator").bounding_box()
        check("v17.0 mobile home: single-column app home (#home-top) stacked above the simulator tab section (#simulator)",
              md["y"] >= ht["y"] + ht["height"] - 1 and ht["width"] <= 390, (ht, md))
        tabbar = mp.locator("#tabbar").bounding_box()
        tabs = mp.locator("#tabbar .tab")
        cta = mp.locator("#home-cta").bounding_box()
        check("v17.0 mobile bottom tab bar: fixed at the bottom, 4 tabs 홈·침범·합의·판결 with 24px icons, each ≥ 48px tall, 홈 active",
              mp.evaluate("getComputedStyle(document.getElementById('tabbar')).position") == "fixed"
              and tabbar["y"] + tabbar["height"] >= 843 and tabbar["height"] >= 56
              and tabs.count() == 4
              and [tabs.nth(i).inner_text().strip() for i in range(4)] == ["홈", "침범", "합의", "판결"]
              and mp.locator("#tabbar .tab-ic").count() == 4
              and all(tabs.nth(i).bounding_box()["height"] >= 48 and tabs.nth(i).bounding_box()["width"] >= 44 for i in range(4))
              and "is-active" in (mp.get_attribute("#tabbar .tab", "class") or "")
              and mp.get_attribute("#tabbar .tab", "aria-current") == "page", tabbar)
        check("v17.0 mobile sticky CTA: #home-cta sits right above the tab bar with one 54px primary button",
              mp.evaluate("getComputedStyle(document.getElementById('home-cta')).position") == "fixed"
              and abs((cta["y"] + cta["height"]) - tabbar["y"]) <= 2
              and mp.locator("#start-btn").bounding_box()["height"] >= 52
              and mp.inner_text("#start-btn").strip() == "내 답 고르기 시작 · 3분", (cta, tabbar))
        chips_b = mp.locator("#quickstart .qs-chips").bounding_box()
        qs_b = mp.locator("#quickstart").bounding_box()
        check("v17.0 mobile above-the-fold: 2-line headline + numbers card + mini preview chips all fit above the sticky CTA in 390×844",
              chips_b["y"] + chips_b["height"] <= cta["y"] + 1 and qs_b["y"] + qs_b["height"] <= cta["y"] + 72
              and mp.locator("#quickstart [data-mini-intrusion]").count() == 3
              and all(mp.locator("#quickstart .qs-chip").nth(i).bounding_box()["height"] >= 44 for i in range(3)), (chips_b, cta))
        check("mobile home: floor plan SVG visible + preset buttons ≥ 44px",
              mp.locator("#hero-plan svg").is_visible()
              and all(mp.locator(".preset").nth(i).bounding_box()["height"] >= 44 for i in range(3)))
        check("mobile home: default simulator score 51 with 2 tap chips ≥ 44px and tape ×2",
              mp.inner_text("#hero-score").strip() == "51" and mp.text_content("#tape-bed1-text") == "침대 1 충돌 ×2"
              and all(mp.locator("#hero-chips .chip").nth(i).bounding_box()["height"] >= 44 for i in range(6))
              and all(mp.locator("#hero-chips .chip").nth(i).bounding_box()["width"] >= 44 for i in range(6)))
        check("mobile home v16.6: sense units + red-only-on-hit plan render at 390px",
              mp.locator("#hero-summary .sense-unit").count() == 2
              and "침대 1까지 2.2m(도면 추정)" in mp.inner_text("#hero-summary")
              and mp.eval_on_selector("#hero-plan [data-fx=stand] .fx-light", "e => getComputedStyle(e).stroke") == "rgb(185, 28, 28)"
              and mp.eval_on_selector("#hero-plan [data-zone=sleep] .plan-obj.b2", "e => getComputedStyle(e).stroke") == "rgb(24, 24, 22)")
        mder = mp.inner_text("#hero-derived-compare")
        check("v16.7 mobile home: unweighted vs weighted compare line renders at 390px (51 → 51, 빨래·쓰레기 3순위)",
              "가중치 미적용(단순 평균)" in mder and "51점" in mder and "빨래·쓰레기 3순위" in mder
              and mp.locator("#hero-derived-compare").bounding_box()["width"] <= 390, mder)
        mp.locator("#preset-clean").tap()
        mp.wait_for_timeout(120)
        check("mobile home: tapping 깔끔주의 with default chips → 41, hot zones sleep/clean/noise",
              mp.inner_text("#hero-score").strip() == "41"
              and mp.eval_on_selector_all("#hero-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["sleep", "clean", "noise"])
        mp.locator("#chip-reset").tap()
        mp.wait_for_timeout(100)
        check("mobile home: 모두 끄기 → 깔끔주의 base 29 with hot zones sleep/clean/chores",
              mp.inner_text("#hero-score").strip() == "29"
              and mp.eval_on_selector_all("#hero-plan .zone.is-hot", "els => els.map(e => e.dataset.zone)") == ["sleep", "clean", "chores"])
        no_overflow(mp, "mobile home after preset switch")
        mp.locator("#chip-chicken").tap()
        mp.locator("#chip-video").tap()
        mp.wait_for_timeout(100)
        check("mobile home: tapping 치킨 + 영상 chips → fx on, tape ×2 (both reach 침대 1), score changes",
              mp.eval_on_selector_all("#hero-plan [data-fx].is-on", "els => els.map(e => e.dataset.fx)") == ["chicken", "video"]
              and mp.text_content("#tape-bed1-text") == "침대 1 충돌 ×2"
              and mp.inner_text("#hero-score").strip() != "29")
        no_overflow(mp, "mobile home with chips on")
        mp.locator("#chip-reset").tap()
        mp.wait_for_timeout(60)
        mp.locator("#preset-owl").tap()
        mp.wait_for_timeout(100)
        check("mobile home: back to owl base 42 after reset", mp.inner_text("#hero-score").strip() == "42")
        # mobile court: #court button scrolls to the court section, fits, saves a receipt
        mp.locator("#court-btn").tap()
        mp.wait_for_timeout(200)
        check("mobile court: #court-btn navigates to #court and shows the verdict box",
              mp.evaluate("location.hash") == "#court" and mp.locator("#court-verdict").is_visible()
              and mp.locator("#court-case-food").is_visible())
        no_overflow(mp, "mobile court section")
        check("mobile court: case/side/situation chips ≥ 44px",
              all(mp.locator("#court .chip").nth(i).bounding_box()["height"] >= 44 for i in range(mp.locator("#court .chip").count())))
        check("mobile court v16.6: 판결 요약 복사 button visible and ≥ 44px",
              mp.locator("#copy-court-btn").is_visible() and mp.locator("#copy-court-btn").bounding_box()["height"] >= 44)
        mp.locator("#court-case-sleep").tap()
        mp.wait_for_timeout(120)
        check("mobile court: tapping 수면 소음·조명 renders high-risk verdict r 23.9",
              "실측 위험 높음(r 23.9)" in mp.inner_text("#court-headline"))
        with mp.expect_download(timeout=8000) as dli:
            mp.locator("#court-save").tap()
        check("mobile court: receipt PNG downloads (방규칙-판결-영수증.png) and ledger shows 1건",
              dli.value.suggested_filename == "방규칙-판결-영수증.png"
              and "판결 1건" in mp.inner_text("#court-ledger"))
        mp.locator("#court-ledger-reset").tap()
        mp.locator("#court-ledger-reset").tap()
        mp.wait_for_timeout(80)
        check("mobile court: ledger reset two taps clears this month's ledger",
              "판결 0건" in mp.inner_text("#court-ledger"))
        mp.evaluate("window.scrollTo(0, 0)")
        mp.wait_for_timeout(100)

        mp.click("#start-btn")
        mp.wait_for_selector(".quiz")
        no_overflow(mp, "mobile quiz")
        opts = mp.locator(".quiz .opt")
        check("mobile quiz: option buttons ≥ 44px tall", all(opts.nth(i).bounding_box()["height"] >= 44 for i in range(opts.count())))
        m_answers = [4, 2, 4, 3, 3, 4, 2, 4]
        for pick in m_answers:
            mp.locator(".quiz .opt").nth(pick - 1).click()
            mp.wait_for_timeout(40)
            mp.click("#quiz-next")
            mp.wait_for_timeout(50)
        mp.wait_for_selector("#share-panel", timeout=5000)
        no_overflow(mp, "mobile share")
        check("mobile share: link input + copy button visible",
              mp.locator("#share-link").is_visible() and mp.locator("#copy-link").is_visible())
        mp.click("#same-device")
        mp.wait_for_selector(".quiz")
        for pick in content["baseline"]["answers"]:
            mp.locator(".quiz .opt").nth(pick - 1).click()
            mp.wait_for_timeout(40)
            mp.click("#quiz-next")
            mp.wait_for_timeout(50)
        mp.wait_for_selector("#result-view", timeout=5000)
        mp.wait_for_selector(".cand", timeout=6000)
        no_overflow(mp, "mobile result")
        check("mobile result: score 42 and 9 candidates",
              mp.inner_text("#verdict-score").strip() == "42" and mp.locator(".cand").count() == 9)
        check("mobile result: action buttons ≥ 44px",
              all(mp.locator(".actions .btn").nth(i).bounding_box()["height"] >= 44 for i in range(mp.locator(".actions .btn").count())))
        check("mobile result v16.6: 단톡방 문구 복사 button visible and ≥ 44px",
              mp.locator("#copy-chat-result").is_visible() and mp.locator("#copy-chat-result").bounding_box()["height"] >= 44)
        check("v16.7 mobile result: 주간 재점검 리마인더 .ics button visible, ≥ 44px, and downloads with RRULE",
              mp.locator("#save-ics-weekly").is_visible() and mp.locator("#save-ics-weekly").bounding_box()["height"] >= 44
              and "RRULE:FREQ=WEEKLY" in mp.inner_text("#weekly-row"))
        with mp.expect_download(timeout=8000) as dli:
            mp.locator("#save-ics-weekly").tap()
        mweekly = Path(dli.value.path()).read_bytes().decode("utf-8")
        check("v16.7 mobile result: weekly reminder .ics downloads (1 VEVENT + RRULE:FREQ=WEEKLY;BYDAY=MO)",
              dli.value.suggested_filename == "반씩살기-주간-재점검-리마인더.ics"
              and mweekly.count("BEGIN:VEVENT") == 1 and "RRULE:FREQ=WEEKLY;BYDAY=MO" in mweekly)
        # open more areas details on mobile
        mp.locator("details.more-areas summary").click()
        mp.wait_for_timeout(100)
        check("mobile result: more-areas opens and shows 5 extra area cards",
              mp.locator("details.more-areas .area-card").count() == 5 and mp.locator("#area-budget").is_visible())
        no_overflow(mp, "mobile result with more areas")
        with mp.expect_download(timeout=8000) as dli:
            mp.click("#save-png")
        check("mobile export: agreement PNG downloads", dli.value.suggested_filename == "방규칙-합의서.png")
        with mp.expect_download(timeout=8000) as dli:
            mp.click("#save-ics-duty")
        check("mobile export: duty ICS downloads", dli.value.suggested_filename.endswith(".ics"))
        mp.click("#save-board")
        mp.wait_for_selector("#open-board-link", timeout=4000)
        mp.click("#open-board-link")
        mp.wait_for_selector("#board-view", timeout=4000)
        no_overflow(mp, "mobile board")
        check("mobile board: week table visible with 4 tasks per week",
              mp.locator(".week-row:not(.week-head)").count() >= 4 and mp.locator("[data-board-check]").count() >= 16)
        mp.evaluate("location.hash = '#board'")
        mp.wait_for_timeout(100)

        mp.goto("about:blank")
        mp.goto(base + "/index.html#me=v1.broken", wait_until="load")
        mp.wait_for_selector("#error-card", timeout=4000)
        no_overflow(mp, "mobile error screen")
        mp.goto(base + "/situations/clean.html", wait_until="networkidle")
        no_overflow(mp, "mobile situation page")
        mp.goto(base + "/c/services-food.html", wait_until="networkidle")
        no_overflow(mp, "mobile category page")
        check("mobile: zero JS errors across flow", not merrs, merrs)
        mctx.close()

        # ============================================================
        # J. v17.0 대형 앱 UX — 하단 고정 탭바 · 스티키 CTA · 1화면 1질문 · 스냅 캐러셀
        # ============================================================
        vctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1,
                                   is_mobile=True, has_touch=True, accept_downloads=True, locale="ko-KR")
        vp = vctx.new_page()
        verrs = attach_errors(vp)
        vp.goto(base + "/index.html", wait_until="networkidle")
        vp.wait_for_timeout(250)
        check("v17.0 tab bar: 홈 active on first load, 4 tab labels and 24px icons",
              "is-active" in (vp.get_attribute('[data-tab="home"]', "class") or "")
              and vp.locator("#tabbar .tab").count() == 4
              and vp.evaluate("getComputedStyle(document.querySelector('#tabbar .tab-ic')).width") == "24px")
        vp.locator('#tabbar [data-tab="sim"]').tap()
        vp.wait_for_timeout(700)
        sim_top = vp.evaluate("Math.round(document.getElementById('simulator').getBoundingClientRect().top)")
        check("v17.0 tab bar 침범: switches to #simulator, scrolls the simulator tab into view, active indicator moves",
              vp.evaluate("location.hash") == "#simulator" and -5 <= sim_top <= 120
              and "is-active" in (vp.get_attribute('[data-tab="sim"]', "class") or "")
              and "is-active" not in (vp.get_attribute('[data-tab="home"]', "class") or ""), sim_top)
        vp.locator('#tabbar [data-tab="court"]').tap()
        vp.wait_for_timeout(700)
        court_top = vp.evaluate("Math.round(document.getElementById('court').getBoundingClientRect().top)")
        check("v17.0 tab bar 판결: switches to #court, scrolls the court tab into view, 판결 active",
              vp.evaluate("location.hash") == "#court" and -5 <= court_top <= 120
              and "is-active" in (vp.get_attribute('[data-tab="court"]', "class") or ""), court_top)
        vp.locator('#tabbar [data-tab="agree"]').tap()
        vp.wait_for_selector(".quiz", timeout=5000)
        vp.wait_for_timeout(200)
        check("v17.0 tab bar 합의: opens the 1-question-per-screen quiz, 합의 active, tab bar stays visible",
              vp.locator(".quiz").is_visible() and vp.locator("#tabbar").is_visible()
              and "is-active" in (vp.get_attribute('[data-tab="agree"]', "class") or "")
              and vp.inner_text(".quiz-step").strip() == "1 / 8"
              and vp.locator("#quiz-next").is_disabled())
        bar0 = vp.evaluate("document.querySelector('#quiz-bar span').style.width")
        check("v17.0 quiz progress bar: role=progressbar, 1/8 → width 13% (round 12.5) and nav label 수면",
              vp.get_attribute("#quiz-bar", "role") == "progressbar" and vp.get_attribute("#quiz-bar", "aria-valuenow") == "1"
              and bar0 == "13%" and "수면" in vp.inner_text(".quiz-meta"), bar0)
        qbtn = vp.locator(".quiz .opt").first.bounding_box()
        check("v17.0 quiz option cards: 4 big cards ≥ 60px tall with 30px number bubbles + sticky 이전/다음 CTA buttons ≥ 48px",
              vp.locator(".quiz .opt").count() == 4 and qbtn["height"] >= 60
              and vp.evaluate("getComputedStyle(document.getElementById('quiz-cta')).position") == "fixed"
              and vp.locator("#quiz-next").bounding_box()["height"] >= 48
              and vp.locator("#quiz-home").bounding_box()["height"] >= 48
              and vp.locator('[data-action="quiz-back"]').count() == 0)
        vp.locator(".quiz .opt").nth(2).tap()
        vp.wait_for_timeout(150)
        check("v17.0 quiz feedback: tapped card gets is-selected + '선택됨' badge and enables [다음] (still 1 / 8)",
              vp.locator(".quiz .opt.is-selected").count() == 1
              and "선택됨" in vp.evaluate("getComputedStyle(document.querySelector('.quiz .opt.is-selected'), '::after').content")
              and vp.locator("#quiz-next").is_enabled() and vp.inner_text(".quiz-step").strip() == "1 / 8")
        vp.locator("#quiz-next").tap()
        vp.wait_for_timeout(200)
        check("v17.0 quiz next: moves to 2 / 8, progress bar 25%, [이전] button appears with data-action=quiz-back and is ≥ 48px",
              vp.inner_text(".quiz-step").strip() == "2 / 8"
              and vp.evaluate("document.querySelector('#quiz-bar span').style.width") == "25%"
              and vp.locator('[data-action="quiz-back"]').count() == 1
              and vp.locator("#quiz-prev").bounding_box()["height"] >= 48)
        vp.locator("#quiz-prev").tap()
        vp.wait_for_timeout(150)
        check("v17.0 quiz back: returns to 1 / 8 with the earlier pick still highlighted",
              vp.inner_text(".quiz-step").strip() == "1 / 8" and vp.locator(".quiz .opt.is-selected").count() == 1)
        vp.locator('#tabbar [data-tab="home"]').tap()
        vp.wait_for_timeout(500)
        check("v17.0 tab bar 홈: returns to the home view at the top with 홈 active again",
              vp.locator("#home-view").is_visible() and vp.locator("#app").is_hidden()
              and "is-active" in (vp.get_attribute('[data-tab="home"]', "class") or "")
              and vp.evaluate("Math.round(window.scrollY)") <= 2)

        # ---- result: Instagram-style summary card + horizontal snap carousel
        vp.goto(base + "/index.html#demo=owl", wait_until="networkidle")
        vp.wait_for_selector("#result-view", timeout=6000)
        vp.wait_for_selector(".cand", timeout=6000)
        vp.wait_for_timeout(300)
        snap = vp.evaluate("""() => {
          const t = document.getElementById('car-track');
          const cs = getComputedStyle(t);
          const slides = Array.from(t.querySelectorAll('.slide'));
          const s0 = getComputedStyle(slides[0]);
          return { snapType: cs.scrollSnapType, overflowX: cs.overflowX, n: slides.length,
                   align: s0.scrollSnapAlign, basis: s0.flexBasis, ids: slides.map(s => s.id) };
        }""")
        check("v17.0 result summary card: Instagram feed-style #res-card with avatar, score, 1~3위 pills, one-line verdict and small floor-plan badge",
              vp.locator("#res-card").is_visible() and vp.locator("#res-card .res-avatar").inner_text().strip() == "반"
              and vp.locator("#res-top3 .res-top-pill").count() == 3
              and "1위" in vp.locator("#res-top3").inner_text() and "수면" in vp.locator("#res-top3").inner_text()
              and vp.locator("#res-card #verdict-score").inner_text().strip() == "42"
              and vp.locator("#res-card #verdict-line").is_visible()
              and vp.locator("#res-card #result-plan svg").is_visible()
              and vp.locator("#verdict-line").bounding_box()["y"] < 700)
        check("v17.0 result carousel: 4 slides in one horizontal scroll-snap track (x mandatory), each slide 100% wide with snap-align start",
              snap["snapType"] == "x mandatory" and snap["n"] == 4 and snap["align"] == "start"
              and snap["ids"] == ["slide-1", "slide-2", "slide-3", "slide-4"]
              and vp.locator("#car-tab-0").get_attribute("aria-selected") == "true"
              and vp.inner_text("#car-now").strip() == "1 / 4"
              and vp.locator("#car-dots, .car-dots").locator(".car-dot").count() == 4
              and vp.locator(".car-tab").count() == 4
              and [vp.locator(".car-tab").nth(i).inner_text().strip() for i in range(4)] == ["요약·행동", "단순 vs 가중", "합의서", "주간 체크"], snap)
        h1_before = vp.evaluate("document.getElementById('car-track').style.height")
        vp.locator("#car-tab-1").tap()
        vp.wait_for_timeout(800)
        s2 = vp.evaluate("""() => { const t = document.getElementById('car-track');
          return { left: Math.round(t.scrollLeft), w: Math.round(t.clientWidth), h: t.style.height }; }""")
        check("v17.0 carousel tab: tapping '단순 vs 가중' scrolls the track to slide 2 (scrollLeft > 0), activates tab + dot, shows 2 / 4 and swaps the track height",
              s2["left"] > s2["w"] * 0.8 and vp.get_attribute("#car-tab-1", "aria-selected") == "true"
              and vp.get_attribute("#car-tab-0", "aria-selected") == "false"
              and vp.inner_text("#car-now").strip() == "2 / 4"
              and "is-active" in (vp.get_attribute('[data-car-dot="1"]', "class") or "")
              and s2["h"] != h1_before and vp.locator("#slide-2").is_visible(), (s2, h1_before))
        vp.evaluate("""() => { const t = document.getElementById('car-track');
          const sl = document.getElementById('slide-3');
          t.scrollTo({ left: sl.getBoundingClientRect().left - t.getBoundingClientRect().left + t.scrollLeft, behavior: 'instant' }); }""")
        vp.wait_for_timeout(500)
        check("v17.0 carousel swipe: scrolling the track to slide 3 (합의서) updates the tab, dot and 3 / 4 counter via scroll listener",
              vp.get_attribute("#car-tab-2", "aria-selected") == "true" and vp.inner_text("#car-now").strip() == "3 / 4"
              and "is-active" in (vp.get_attribute('[data-car-dot="2"]', "class") or ""))
        vp.locator('[data-car-dot="0"]').tap()
        vp.wait_for_timeout(800)
        check("v17.0 carousel dots: tapping dot 1 returns the track to slide 1 and 1 / 4",
              vp.get_attribute("#car-tab-0", "aria-selected") == "true" and vp.inner_text("#car-now").strip() == "1 / 4")
        check("v17.0 carousel: every slide holds its feature (1 next-steps, 2 derived compare, 3 contract canvas, 4 weekly tracker + .ics + board save)",
              vp.locator("#slide-1 #next-steps").count() == 1 and vp.locator("#slide-2 #derived-compare").count() == 1
              and vp.locator("#slide-3 #contract-canvas").count() == 1
              and vp.locator("#slide-4 #week-tracker").count() == 1 and vp.locator("#slide-4 #save-ics-weekly").count() == 0
              and vp.locator("#slide-4 #save-ics-duty").count() == 1 and vp.locator("#slide-4 #save-board").count() == 1
              and vp.locator("#slide-1 #save-ics-weekly").count() == 1)
        rcta = vp.locator("#result-cta").bounding_box()
        rtab = vp.locator("#tabbar").bounding_box()
        check("v17.0 result sticky CTA: #result-cta fixed above the tab bar with single [합의서 PNG 저장] (#save-png, 54px) and stays while scrolled",
              vp.evaluate("getComputedStyle(document.getElementById('result-cta')).position") == "fixed"
              and abs((rcta["y"] + rcta["height"]) - rtab["y"]) <= 2
              and vp.locator("#result-cta .btn").count() == 1
              and vp.locator("#save-png").bounding_box()["height"] >= 52
              and vp.inner_text("#save-png").strip() == "합의서 PNG 저장", (rcta, rtab))
        vp.evaluate("window.scrollTo(0, 1200)")
        vp.wait_for_timeout(200)
        rcta2 = vp.locator("#result-cta").bounding_box()
        check("v17.0 result sticky CTA: still on screen after scrolling 1200px down the area feed",
              abs(rcta2["y"] - rcta["y"]) <= 1 and rcta2["y"] + rcta2["height"] <= 845, (rcta, rcta2))
        check("v17.0 result: zero JS errors across carousel + tab flow", not [e for e in verrs if e.startswith("pageerror")], verrs)
        vctx.close()

        # ---- desktop top tabs (no bottom tab bar at ≥900px)
        dctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        dp = dctx.new_page()
        derrs = attach_errors(dp)
        dp.goto(base + "/index.html", wait_until="networkidle")
        dp.wait_for_timeout(200)
        dp.locator('.top-tabs a[data-tab-link="sim"]').click()
        dp.wait_for_timeout(700)
        dsim_top = dp.evaluate("Math.round(document.getElementById('simulator').getBoundingClientRect().top)")
        check("v17.0 desktop top tabs: 침범 tab scrolls to #simulator and marks the top tab active (no bottom tab bar)",
              dp.evaluate("location.hash") == "#simulator" and -5 <= dsim_top <= 120
              and "is-active" in (dp.get_attribute('.top-tabs a[data-tab-link="sim"]', "class") or "")
              and not dp.locator("#tabbar").is_visible(), dsim_top)
        dp.locator('.top-tabs a[data-tab-link="agree"]').click()
        dp.wait_for_selector(".quiz", timeout=5000)
        dp.wait_for_timeout(150)
        check("v17.0 desktop top tabs: 합의 opens the quiz and marks 합의 active",
              dp.locator(".quiz").is_visible()
              and "is-active" in (dp.get_attribute('.top-tabs a[data-tab-link="agree"]', "class") or ""))
        check("v17.0 desktop: zero JS errors", not derrs, derrs)
        dctx.close()

        browser.close()

    httpd.shutdown()
    slow.shutdown()
    httpd_sub.shutdown()

    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"test_playwright: {passed}/{total} checks passed")
    if passed != total:
        print("FAILED CHECKS:")
        for name, ok, detail in results:
            if not ok:
                print(f" - {name}: {detail}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
