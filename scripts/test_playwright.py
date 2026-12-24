#!/usr/bin/env python3
"""Playwright interaction + layout checks for 「면접 패스 — 1분 음성 압박 면접관」 v14 (E-ink UI + Web Speech API voice flow).

Run (needs playwright + chromium):
    python3 scripts/test_playwright.py

Covers:
  * desktop 1280×800 home: title/hero, 6 company cards in first viewport, 12 AI·테크 tab picks,
    18 topic links, 1-line intro (핵심 3턴 훈련 + 내 면접 피드백 리포트 + D-day 복습 일정(.ics) + 심화 50문제+),
    random button, zero JS errors
  * SK하이닉스 3-turn training: Turn 1 (co_top Samsung Electronics 39건 동반 언급 · 경쟁사 차별화 답변 포인트),
    Turn 2 (profile Q1 핵심 사업 + GenRank 실측 근거 3칸), Turn 3 (profile Q4 실전 질문 답변),
    내 면접 피드백 리포트 67% / 2 of 3 완료, 1분 답변 핵심 키워드 3개, 경쟁사 차별화 메모, 보완 포인트,
    3-cell GenRank summary, GenRank 원본 links
  * feedback report actions: challenge link copy (?challenge=sk-hynix&sync=67&turns=2),
    feedback card PNG 1080×1350 download, RFC 5545 .ics download (3턴 · 언급 지표 · CRLF folding),
    cheatsheet copy, print A4 sheet
  * localStorage: attempts/drills/prep/notes/wrong; home prep hub; openPrep restore;
    wrong-turn review flow clears wrong queue
  * edge flows: 0/3 (애플), 3/3 (엔비디아), non-profile rank/momentum + category standing (버거킹, 샐러디),
    no co_top fallback (샐러디), profile Q1/Q4 (알파벳)
  * ?challenge= duel mode: banner (친구의 훈련 점수), auto-start, duel verdict win (index) & ahead (brand page),
    share link regenerated at new score
  * 심화 50문제+: bank ≥50 unique unambiguous questions for all 144 brands (18 category pages),
    5 topic chips (첫 주제 언급 지표), source badges (GenRank 실측 / 공개 정보 기반), jump/prev/quit-save/resume,
    10-question feedback unlock, topic bars, weakest-topic analysis, predicted Q3,
    retry-wrong, copy summary, back to 3-turn
  * states: ?company=unknown error panel, snapshot fetch failure notice, localStorage disabled
    panel, 404 page, /ai-blind-draft/ subpath (GitHub Pages shape), brand pages auto-start
    (6 sampled brands incl. fallback/equal/zero/profile/generic)
  * mobile 390×844: home / 3 turns / feedback report / drill feedback zero horizontal overflow,
    ≥44px touch targets, full flow works
  * v13: D-day home bar (first-time quick-setter → D-day + today's 1 task; returning D-X · 기업 · 오답 N개 ·
    지난 방문 대비 준비도 +X%p · streak · 오늘의 1분 복습 시작), 4 D-day milestones + multi-event .ics
    (D-7 · D-3 · D-1 · 당일), 3 computed cross-brand discovery cards (치지직 · 애니타임 피트니스 ·
    Microsoft Copilot vs ChatGPT) → straight into training, 2-axis 포지션 매트릭스 (result + brand SSR),
    slow-response loading skeleton, 8s AbortController timeout notice, offline banner + retry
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
from pathlib import Path
from struct import unpack
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from screenshots import browser_env  # noqa: E402
import build_site as bs  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except Exception as exc:  # pragma: no cover
    print("Playwright가 필요합니다: pip install playwright && python3 -m playwright install chromium", file=sys.stderr)
    raise SystemExit(2) from exc

results: list[tuple[str, bool, str]] = []
STORE_KEY = "ai-interview-quiz:v5:store"


def dday_text(iso: str) -> str:
    """Date-agnostic D-day label for 2026-12-26 in KST (today 2026-12-23 → D-3)."""
    from datetime import datetime, timedelta, timezone
    today = datetime.now(timezone(timedelta(hours=9))).date()
    t = datetime.strptime(iso, "%Y-%m-%d").date()
    d = (t - today).days
    if d > 0:
        return f"D-{d}"
    if d == 0:
        return "D-DAY"
    return f"D+{-d}"


def check(name: str, ok: bool, detail: str = "") -> bool:
    results.append((name, bool(ok), "" if ok else str(detail)[:400]))
    print(("PASS  " if ok else "FAIL  ") + name + ("" if ok else f"  -> {detail}"[:400]))
    return bool(ok)


class Quiet(http.server.ThreadingHTTPServer):
    allow_reuse_address = True
    daemon_threads = True


class Handler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


class SlowHandler(Handler):
    """Delays data/snapshot.json by 0.9s so the v13 loading skeleton is observable."""
    def do_GET(self):
        if "data/snapshot.json" in self.path:
            time.sleep(0.9)
        return super().do_GET()


def serve(directory: Path):
    httpd = Quiet(("127.0.0.1", 0), functools.partial(Handler, directory=str(directory)))
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd, httpd.server_address[1]


def overflow(page) -> dict:
    return page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")


def assert_no_overflow(page, label: str) -> None:
    m = overflow(page)
    check(f"{label}: no horizontal overflow", m["sw"] <= m["iw"] + 1, m)


def choice_texts(page, selector: str = "#quiz-choices") -> list[str]:
    return page.locator(selector + " .choice__text").all_inner_texts()


def click_choice_text(page, text: str, selector: str = "#quiz-choices") -> None:
    btns = page.locator(selector + " .choice")
    for i in range(btns.count()):
        t = btns.nth(i).locator(".choice__text").inner_text().strip()
        if t == text:
            btns.nth(i).click()
            return
    raise RuntimeError(f"choice not found: {text!r} in {choice_texts(page, selector)}")


def click_choice_contains(page, needle: str, selector: str = "#quiz-choices") -> None:
    btns = page.locator(selector + " .choice")
    for i in range(btns.count()):
        t = btns.nth(i).locator(".choice__text").inner_text().strip()
        if needle in t:
            btns.nth(i).click()
            return
    raise RuntimeError(f"choice containing {needle!r} not found in {choice_texts(page, selector)}")


def click_wrong_choice(page, correct: str, selector: str = "#quiz-choices") -> str:
    btns = page.locator(selector + " .choice")
    for i in range(btns.count()):
        t = btns.nth(i).locator(".choice__text").inner_text().strip()
        if t != correct:
            btns.nth(i).click()
            return t
    raise RuntimeError("no wrong choice available")


def brand_of(snapshot: dict, cat_key: str, name: str) -> dict:
    cat = next(c for c in snapshot["categories"] if c["key"] == cat_key)
    return next(b for b in cat["pool"] if b["name"] == name)


def profile_of(profiles: dict, pid: str) -> dict:
    return profiles[pid]


def turn2_correct(cat: dict, brand: dict, profile: dict | None) -> str:
    """v11 Turn 2 answer: profile Q1 (핵심 사업) for profiled brands, else rank/momentum label."""
    if profile and profile.get("q1"):
        return profile["q1"]["choices"][profile["q1"]["answer"]]
    return momentum_label(brand)


def momentum_label(brand: dict) -> str:
    prev = brand.get("previous_rank")
    rank = brand["rank"]
    if prev is None:
        return f"{rank}위 · 신규 진입"
    if rank == prev:
        return f"{rank}위 · 지난주와 유지"
    if rank < prev:
        return f"{rank}위 · 지난주 대비 {prev - rank}계단 상승"
    return f"{rank}위 · 지난주 대비 {rank - prev}계단 하락"


def turn3_correct(brand: dict, profile: dict | None, cat: dict | None = None) -> str:
    if profile and brand.get("co_top") and brand["co_top"]["name"] == profile["q4"]["rival"]:
        return profile["q4"]["choices"][profile["q4"]["answer"]]
    pool = (cat or {}).get("pool", [])
    banned = ("필립모리스", "kt&g", "bat", "담배")
    higher = [b for b in pool if b["id"] != brand["id"] and b["rank"] < brand["rank"]
              and not any(t in b["name"].lower() for t in banned)]
    return f"{len(higher)}곳"


def expected_bias(brand: dict) -> dict:
    cells = [s for s in brand["surfaces"] if (s.get("trials") or 0) > 0]
    max_m = max(s["mentions"] for s in cells)
    min_m = min(s["mentions"] for s in cells)
    tops = [s for s in cells if s["mentions"] == max_m]
    lows = [s for s in cells if s["mentions"] == min_m]
    high = next((s for s in tops if s["label"] == brand.get("top_surface", {}).get("label")), None) or sorted(tops, key=lambda s: s["label"])[0]
    low = next((s for s in sorted(lows, key=lambda s: s["label"]) if s["label"] != high["label"]), lows[0])
    return {"maxM": max_m, "minM": min_m, "high": high, "low": low, "trials": high["trials"]}


def play_interview(page, t1_pick: str, t2_pick: str, t3_pick: str, correct_mode: str = "correct"):
    """Answer the 3 turns. Each pick is the option text; correct_mode='correct'|'wrong'."""
    page.wait_for_selector("#quiz-question")
    for pick in (t1_pick, t2_pick, t3_pick):
        if correct_mode == "correct":
            click_choice_text(page, pick)
        else:
            click_wrong_choice(page, pick)
        page.click("#btn-next")
        page.wait_for_timeout(60)
    page.wait_for_selector("#receipt-card")


def store_of(page) -> dict:
    raw = page.evaluate(f"() => localStorage.getItem('{STORE_KEY}')")
    return json.loads(raw) if raw else {}


def drill_correct_text(page) -> str | None:
    return page.evaluate("""() => {
      const payload = JSON.parse(document.getElementById('abd-page-data').textContent);
      const cats = payload.categories;
      const qtext = document.getElementById('drill-question').textContent.trim();
      for (const c of cats) {
        for (const b of c.pool) {
          const prof = Object.values(payload.profiles || {}).find(p => p.category === c.key && p.name === b.name) || null;
          const d = window.__abd.buildDrill(c, b, prof);
          const q = d.questions.find(x => x.question.trim() === qtext);
          if (q) return q.choices.find(x => x.correct).text;
        }
      }
      return null;
    }""")


def answer_drill(page, want_correct: bool) -> None:
    texts = choice_texts(page, "#drill-choices")
    correct = drill_correct_text(page)
    target = correct if want_correct else next((t for t in texts if t != correct), texts[0])
    click_choice_text(page, target, "#drill-choices")


def main() -> int:
    snapshot = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    profiles_all = json.loads((ROOT / "src" / "company_profiles.json").read_text(encoding="utf-8"))["profiles"]
    cats = {c["key"]: c for c in snapshot["categories"]}
    slug_map = bs.build_slug_map(snapshot, json.loads((ROOT / "src" / "company_profiles.json").read_text(encoding="utf-8")))
    sk = brand_of(snapshot, "orgs-companies", "SK하이닉스")
    apple = brand_of(snapshot, "orgs-companies", "애플")
    sam = brand_of(snapshot, "orgs-companies", "Samsung Electronics")
    nv = brand_of(snapshot, "orgs-companies", "엔비디아")
    alphabet = brand_of(snapshot, "orgs-companies", "알파벳")
    burger = brand_of(snapshot, "services-restaurant-brands", "버거킹")
    salady = brand_of(snapshot, "services-restaurant-brands", "샐러디")
    sk_p = profiles_all["sk-hynix"]
    apple_p = profiles_all["apple"]
    nv_p = profiles_all["nvidia"]
    alphabet_p = profiles_all["alphabet"]

    sub_root = Path(tempfile.mkdtemp(prefix="abd-subpath-"))
    shutil.copytree(DIST, sub_root / "ai-blind-draft")
    httpd_root, port_root = serve(DIST)
    httpd_sub, port_sub = serve(sub_root)
    httpd_slow = Quiet(("127.0.0.1", 0), functools.partial(SlowHandler, directory=str(DIST)))
    port_slow = httpd_slow.server_address[1]
    threading.Thread(target=httpd_slow.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{port_root}"
    base_sub = f"http://127.0.0.1:{port_sub}/ai-blind-draft"
    base_slow = f"http://127.0.0.1:{port_slow}"

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # =============================================================
        # A. desktop home + SK하이닉스 full 3-turn flow + receipt actions
        # =============================================================
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                                  permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append("pageerror: " + str(e)))
        page.on("console", lambda m: errors.append("console: " + m.text) if m.type == "error" else None)
        page.goto(base + "/index.html", wait_until="networkidle")
        page.wait_for_timeout(200)
        check("desktop home: no JS errors on load", not errors, errors)
        # ---- v15: 「면접 패스 — 경쟁사 맞대결 1분 압박 면접관」 E-ink print home (2 columns on desktop)
        check("v15 desktop home: title = 면접 패스 — 경쟁사 맞대결 1분 압박 면접관 | GenRank 실측",
              page.title() == "면접 패스 — 경쟁사 맞대결 1분 압박 면접관 | GenRank 실측", page.title())
        check("v15 desktop home: status bar 면접 준비 · 2026-W52 + one-line title 경쟁사 맞대결 1분 압박 면접관 + giant D-day + 면접일 정하기 ›",
              page.inner_text(".statusbar__brand").strip() == "면접 준비" and page.inner_text("#status-week").strip() == "2026-W52"
              and page.inner_text(".etitle").strip() == "경쟁사 맞대결 1분 압박 면접관"
              and page.inner_text("#hero-dday").strip() == "D-day" and page.inner_text("#hero-dday-btn").strip() == "면접일 정하기 ›",
              (page.inner_text(".statusbar"), page.inner_text(".etitle")))
        ledger = " ".join(page.inner_text("#home-ledger").split())
        check("v15 desktop home: KPI tile grid removed (0 .etile) → one quiet ledger line 연속 훈련일 1일 · 실전 답변 0회 · 평균 키워드 적중 0%",
              page.locator(".etile").count() == 0 and page.locator(".etiles").count() == 0
              and ledger == "연속 훈련일 1일 · 실전 답변 0회 · 평균 키워드 적중 0%", ledger)
        check("v14 desktop home: active target company — SK하이닉스 · 기업 · 경쟁사 Samsung Electronics · GenRank 실측 line + GenRank 원본 ↗ link",
              page.inner_text(".efocus__label").startswith("지금 지원할 회사")
              and page.inner_text("#focus-name").strip() == "SK하이닉스" and page.inner_text("#focus-cover").strip() == "SK"
              and page.inner_text("#focus-meta").strip() == "기업 · 경쟁사 Samsung Electronics"
              and "이번 주 1위 · 160.1점 · ‘Samsung Electronics’와 묶임 61.9% · 최근 4주 +3.4% 안정형" in page.inner_text("#focus-ev-text")
              and page.get_attribute("#focus-gr", "href") == sk["gr_url"] and page.inner_text("#focus-gr").strip() == "GenRank 원본 ↗"
              and page.inner_text("#focus-evidence .srcbadge").strip() == "GenRank 실측",
              page.inner_text("#focus-company"))
        check("v15 desktop home: two CTAs — 경쟁사 맞대결 1분 압박 시작 (#btn-rival-start primary ink) + 1분 음성 답변 시작 (#btn-voice-start outline) + keyboard/demo links, zero 🎙 emoji",
              page.inner_text("#btn-rival-start").strip() == "경쟁사 맞대결 1분 압박 시작"
              and page.inner_text("#btn-voice-start").strip() == "1분 음성 답변 시작"
              and page.inner_text("#btn-type-start").strip() == "키보드로 60초 연습"
              and page.inner_text("#btn-demo-grade").strip() == "예시 답변으로 채점 미리보기"
              and page.locator("#btn-focus-start").count() == 0
              and "🎙" not in page.inner_text("#view-home"))
        vh = page.locator("#view-home").bounding_box()
        tb = page.locator("#tabbar").bounding_box()
        grid_cols = page.evaluate("getComputedStyle(document.querySelector('.home-grid')).gridTemplateColumns")
        check("v15 desktop home: 2-column print grid (≥900px, ≤1000px) — left focus/CTAs + right findings/rival log, all above the fixed tab bar, no horizontal overflow",
              vh is not None and vh["width"] <= 1000 and vh["y"] + vh["height"] <= tb["y"] + 1
              and len(grid_cols.split()) == 2 and page.evaluate("document.documentElement.scrollWidth") <= 1280, (vh, tb, grid_cols))
        find_txt = page.inner_text("#home-findings")
        check("v15 desktop home: 3 real-data findings printed on home — 스포애니 68.8%p · KT/LG유플러스 100.0% · 컴포즈커피 4.4배 with formulas + 7 GenRank 원본 ↗ links",
              page.locator(".efind-item").count() == 3
              and all(x in find_txt for x in ("스포애니", "68.8%p", "Gemini 24/32 (75.0%)", "네이버 AI탭 2/32 (6.2%)",
                                              "KT", "LG유플러스", "100.0%", "103 ÷ 합집합 103",
                                              "컴포즈커피", "4.4배", "194.1점 ÷ 44.4점", "6계단"))
              and page.locator("#home-findings .gr-link").count() == 7
              and page.locator("#home-findings .gr-link").first.get_attribute("href") == "https://www.genrank.com/ko-kr/e/%EC%8A%A4%ED%8F%AC%EC%95%A0%EB%8B%88",
              find_txt[:200])
        check("v15 desktop home: rival practice log + weak-question review list quietly at home bottom (empty state)",
              "맞대결 기록 없음" in page.inner_text("#rival-log-summary") and page.locator("#rival-weak-list .rweak").count() == 0)
        tab_labels = [t.strip() for t in page.locator(".tabbar__btn span").all_inner_texts()]
        check("v14 tabbar: 4 fixed tabs 홈 / 회사 / 발견 / 내 기록 + thin-stroke inline SVG icons, 홈 active with top line",
              tab_labels == ["홈", "회사", "발견", "내 기록"] and page.locator(".tabbar svg").count() == 4
              and page.locator("#tab-home.is-active").count() == 1 and page.get_attribute("#tab-home", "aria-current") == "page"
              and page.evaluate("getComputedStyle(document.querySelector('#tab-home'), '::before').content") != "none", tab_labels)
        check("v15 desktop home: E-ink tokens — paper #f4f2ec, primary ink CTA #1f1f1d, outline voice CTA card #fbf9f4, zero shadows, zero blue/gradient",
              page.evaluate("getComputedStyle(document.querySelector('.ewrap')).backgroundColor") == "rgb(244, 242, 236)"
              and page.evaluate("getComputedStyle(document.querySelector('#btn-rival-start')).backgroundColor") == "rgb(31, 31, 29)"
              and page.evaluate("getComputedStyle(document.querySelector('#btn-voice-start')).backgroundColor") == "rgb(251, 249, 244)"
              and page.evaluate("getComputedStyle(document.querySelector('.efind-item')).boxShadow") == "none"
              and page.evaluate("getComputedStyle(document.querySelector('#btn-rival-start')).boxShadow") == "none")
        # inline date picker → D-4
        page.click("#hero-dday-btn")
        page.wait_for_timeout(120)
        check("v14 desktop home: 면접일 정하기 opens inline date input (#dday-quick-date ≥44px)",
              page.locator("#dday-quick-date").is_visible()
              and page.eval_on_selector("#dday-quick-date", "e => e.getBoundingClientRect().height") >= 44)
        page.fill("#dday-quick-date", "2026-12-26")
        page.dispatch_event("#dday-quick-date", "change")
        page.wait_for_timeout(250)
        check(f"v14 desktop home: 2026-12-26 → giant {dday_text('2026-12-26')} + 2026년 12월 26일 면접 + stored activity.examDate",
              page.inner_text("#hero-dday").strip() == dday_text("2026-12-26")
              and page.inner_text("#hero-dday-btn").strip() == "2026년 12월 26일 면접"
              and page.evaluate("JSON.parse(localStorage.getItem('ai-interview-quiz:v5:store')).activity.examDate") == "2026-12-26")
        check("v14 desktop home: date picker collapses after picking a date", not page.locator("#dday-quick-date").is_visible())

        # ---- v14: 1-click 예시 답변 채점 미리보기 → instant report
        page.click("#btn-demo-grade")
        page.wait_for_selector("#vreport-view:not([hidden])")
        page.wait_for_timeout(200)
        demo_score = int(page.inner_text("#vf-score").strip())
        check("v14 demo 1-click: report shows verdict 합격권 · score 70–80 · 첫 시도 delta · SK하이닉스",
              70 <= demo_score <= 80 and page.inner_text("#vf-verdict").strip() == "합격권"
              and "첫 시도" in page.inner_text("#vf-delta") and page.inner_text("#vf-title").strip() == "SK하이닉스",
              (demo_score, page.inner_text("#vf-verdict")))
        check("v14 report keyword table: 4 rows — 회사명 / 경쟁사 비교 / 주제·도메인 키워드 / 실측 지표 with 말함 ✓ ×3 and 빠짐 ✗ ×1 (metric)",
              page.locator("#vf-kw-list .kw").count() == 4
              and page.locator("#vf-kw-list .kw.is-hit").count() == 3 and page.locator("#vf-kw-list .kw.is-miss").count() == 1
              and page.get_attribute("#vf-kw-list .kw.is-miss", "data-kw") == "metric"
              and "Samsung Electronics" in page.inner_text("#vf-kw-list .kw[data-kw='rival']")
              and "D램 · HBM · 낸드" in page.inner_text("#vf-kw-list .kw[data-kw='domain']"),
              page.inner_text("#vf-kw-list"))
        check("v14 report keyword table: each row carries its own GenRank 실측 evidence + clickable GenRank 원본 ↗ link (4 rows)",
              page.locator("#vf-kw-list .kw .kw__link").count() == 4
              and all((page.locator("#vf-kw-list .kw .kw__link").nth(i).get_attribute("href") or "").startswith("https://www.genrank.com/") for i in range(4))
              and all(page.locator("#vf-kw-list .kw .kw__link").nth(i).inner_text().strip() == "GenRank 원본 ↗" for i in range(4))
              and page.get_attribute("#vf-kw-list .kw[data-kw='rival'] .kw__link", "href") == sk["co_top"]["gr_url"],
              page.locator("#vf-kw-list .kw .kw__link").first.get_attribute("href"))
        spm_txt = page.inner_text(".vhabit--spm")
        filler_txt = page.inner_text(".vhabit--filler")
        cliche_txt = page.inner_text(".vhabit--cliche")
        time_txt = page.inner_text(".vhabit--time")
        check("v14 report 말하기 습관 분석: SPM 269자/분 안정적 · 시간 25초/60초 · 군더더기 1회(음) · 추상 빈말 1개(열심히 하겠습니다)",
              "269자/분" in spm_txt and "안정적" in spm_txt and "240–320" in spm_txt
              and "25초 / 60초" in time_txt and "10/10점" in time_txt
              and "1회" in filler_txt and "‘음’ 1회" in filler_txt
              and "1개" in cliche_txt and "열심히 하겠습니다" in cliche_txt,
              (spm_txt, time_txt, filler_txt, cliche_txt))
        check("v14 report cliché swap advice: ‘열심히 하겠습니다’ → SK하이닉스 1위·160.1점·Samsung Electronics 묶임 61.9% 문장",
              "‘열심히 하겠습니다’ →" in page.inner_text("#vf-cliche-advice")
              and "SK하이닉스" in page.inner_text("#vf-cliche-advice") and "61.9%" in page.inner_text("#vf-cliche-advice"))
        check("v14 report follow-up question: targets missed 실측 지표 (1위·160.1점) + GenRank 원본 ↗ evidence link",
              "1위 · 160.1점" in page.inner_text("#vf-followup-q") and "15초" in page.inner_text("#vf-followup-q")
              and page.get_attribute("#vf-followup-ev a", "href") == sk["gr_url"] and page.inner_text("#vf-followup-ev a").strip() == "GenRank 원본 ↗",
              page.inner_text("#vf-followup-q"))
        drafts = [t.strip() for t in page.locator("#vf-draft-list li").all_inner_texts()]
        check("v14 report 3-sentence improved draft: 실측 수치 + Samsung Electronics 39건 61.9% + D램·HBM 역량 (no 열심히 cliché)",
              len(drafts) == 3 and "이번 주 1위 · 160.1점" in drafts[0] and "Samsung Electronics" in drafts[1]
              and "61.9%" in drafts[1] and "D램·HBM" in drafts[2] and "열심히" not in " ".join(drafts), drafts)
        check("v14 report next-action bar: 같은 질문 60초 다시 도전 (primary ink) · 꼬리질문 바로 연습 · .ics · PNG 1080×1350 · 개선 답변 복사 · 50문제+/3턴/홈",
              page.inner_text("#vf-btn-retry").strip() == "같은 질문 60초 다시 도전"
              and page.evaluate("getComputedStyle(document.querySelector('#vf-btn-retry')).backgroundColor") == "rgb(31, 31, 29)"
              and page.inner_text("#vf-btn-followup").strip() == "꼬리질문 바로 연습"
              and "복습 일정 .ics 저장" in page.inner_text("#vf-btn-ics")
              and "결과 카드 PNG 저장 (1080×1350)" in page.inner_text("#vf-btn-png")
              and "개선 답변 복사" in page.inner_text("#vf-btn-copy")
              and page.inner_text("#vf-btn-drill").strip() == "50문제+ 심화 훈련"
              and page.inner_text("#vf-btn-turns").strip() == "3턴 훈련" and page.inner_text("#vf-btn-home").strip() == "홈으로")
        check("v14 report source line + GenRank 원본 ↗ link (#vf-src-gr → gr_url)",
              "출처: GenRank.com" in page.inner_text("#vf-src") and page.get_attribute("#vf-src-gr", "href") == sk["gr_url"])
        s1 = page.evaluate("JSON.parse(localStorage.getItem('ai-interview-quiz:v5:store')).voice")
        check("v14 localStorage: demo attempt stored in voice.attempts (score · hits 3/4 · SPM 269 · filler 1 · cliche 1)",
              len(s1["attempts"]) == 1 and s1["attempts"][0]["score"] == demo_score and s1["attempts"][0]["hits"] == 3
              and s1["attempts"][0]["spm"] == 269 and s1["attempts"][0]["fillerCount"] == 1 and s1["attempts"][0]["clicheCount"] == 1, s1)
        # next action: result card PNG 1080×1350
        with page.expect_download(timeout=15000) as dl_vcard:
            page.click("#vf-btn-png")
        vc_path = Path(tempfile.mkdtemp(prefix="abd-vcard-")) / "vcard.png"
        dl_vcard.value.save_as(str(vc_path))
        vc_raw = vc_path.read_bytes()
        check("v14 next action: 결과 카드 PNG 1080×1350 downloads (interview-voice_sk-hynix.png · valid PNG)",
              dl_vcard.value.suggested_filename == "interview-voice_sk-hynix.png" and vc_raw[:8] == b"\x89PNG\r\n\x1a\n"
              and unpack(">II", vc_raw[16:24]) == (1080, 1350),
              (dl_vcard.value.suggested_filename, unpack(">II", vc_raw[16:24]) if len(vc_raw) > 24 else None))
        # next action: improved draft copy
        page.click("#vf-btn-copy")
        page.wait_for_timeout(200)
        clip = page.evaluate("navigator.clipboard.readText()")
        check("v14 next action: 개선 답변 복사 → 3-sentence draft on clipboard + #vf-msg confirmation",
              clip == " ".join(drafts) and "복사" in page.inner_text("#vf-msg"), (clip[:80], page.inner_text("#vf-msg")))
        # next action: 4 VEVENT .ics
        with page.expect_download(timeout=15000) as dl_vics:
            page.click("#vf-btn-ics")
        vi_path = Path(tempfile.mkdtemp(prefix="abd-vics-")) / "v.ics"
        dl_vics.value.save_as(str(vi_path))
        vi_raw = vi_path.read_bytes()
        vi_txt = vi_raw.decode("utf-8")
        check("v14 next action: 복습 일정 .ics 저장 → 4 VEVENT milestones (D-7 · D-3 · D-1 · 당일 · sk-hynix · 2026-12-26 · CRLF folded)",
              dl_vics.value.suggested_filename == "interview-milestones_sk-hynix_2026-12-26.ics" and vi_txt.count("BEGIN:VEVENT") == 4
              and "D-7 경쟁사 차별화 — SK하이닉스" in vi_txt.replace("\r\n ", "") and not [l for l in vi_raw.split(b"\r\n") if len(l) > 75],
              dl_vics.value.suggested_filename)
        # next action: 같은 질문 60초 다시 도전 → live countdown + better answer → before/after delta
        page.click("#vf-btn-retry")
        page.wait_for_selector("#voice-view:not([hidden])")
        page.wait_for_timeout(150)
        q_retry = page.inner_text("#voice-question")
        cnt0 = float(page.inner_text("#voice-count"))
        page.wait_for_timeout(450)
        cnt1 = float(page.inner_text("#voice-count"))
        check("v14 retry: 같은 질문 60초 다시 도전 opens the SAME question + live 60.0s countdown ticking + progress bar moving",
              q_retry.startswith("‘SK하이닉스’") and "Samsung Electronics" in q_retry
              and 58.5 <= cnt0 <= 60.1 and cnt1 < cnt0 and cnt1 >= cnt0 - 1.2
              and page.eval_on_selector("#voice-bar-fill", "e => parseFloat(e.style.width)") > 0,
              (cnt0, cnt1, q_retry[:60]))
        check("v14 voice session: GenRank 실측 tag + question data line + GenRank 원본 ↗ link (#voice-gr-link → gr_url)",
              "압박 질문" in page.inner_text(".vq__eyebrow") and "GenRank 실측" in page.inner_text(".vq__eyebrow")
              and "이번 주 1위 · 160.1점" in page.inner_text("#voice-data") and "묶임 61.9%" in page.inner_text("#voice-data")
              and page.get_attribute("#voice-gr-link", "href") == sk["gr_url"])
        page.evaluate("window.__abd.voice.toType('user')")  # same fallback the error handlers call
        page.wait_for_timeout(100)
        page.fill("#voice-textarea", "SK하이닉스는 D램과 HBM을 만드는 메모리 반도체 회사입니다. 이번 주 1위 160.1점이고 Samsung Electronics와 묶임 지수 61.9%로 가장 자주 비교되지만, 저는 반도체 공정 이해로 차별화하겠습니다.")
        page.evaluate("window.__abd.voice.state.startedAt -= 30000")
        page.click("#voice-stop")
        page.wait_for_selector("#vreport-view:not([hidden])")
        page.wait_for_timeout(200)
        retry_score = int(page.inner_text("#vf-score").strip())
        check("v14 retry: stronger answer yields 이전 시도 대비 +N점 (demo → retry) and 4/4 keyword hits",
              retry_score > demo_score and f"이전 시도 대비 +{retry_score - demo_score}점 ({demo_score} → {retry_score})" in page.inner_text("#vf-delta")
              and page.locator("#vf-kw-list .kw.is-hit").count() == 4 and page.locator("#vf-kw-list .kw.is-miss").count() == 0,
              (retry_score, page.inner_text("#vf-delta")))
        s2 = page.evaluate("JSON.parse(localStorage.getItem('ai-interview-quiz:v5:store')).voice")
        check("v14 localStorage: second attempt appended (attempts=2, newest retry score first) + voice.last qid sk-hynix",
              len(s2["attempts"]) == 2 and s2["attempts"][0]["score"] == retry_score and s2["attempts"][1]["score"] == demo_score
              and s2["last"]["qid"] == "sk-hynix", s2.get("last"))
        # next action: 꼬리질문 바로 연습 → follow-up question of the report
        page.click("#vf-btn-followup")
        page.wait_for_selector("#voice-view:not([hidden])")
        page.wait_for_timeout(150)
        check("v14 next action: 꼬리질문 바로 연습 → mode tag 꼬리질문 · 60초 and a different follow-up prompt carried over",
              "꼬리질문" in page.inner_text("#voice-mode-tag") and len(page.inner_text("#voice-question")) > 10
              and page.inner_text("#voice-question") != q_retry, page.inner_text("#voice-question")[:70])
        # voice session auto-finish at 0s (skip to 0.25s) → report rendered automatically
        page.evaluate("window.__abd.voice.skip(0.25)")
        page.wait_for_selector("#vreport-view:not([hidden])", timeout=4000)
        page.wait_for_timeout(150)
        check("v14 voice session: auto-finish at 0s renders report (꼬리질문 · score clamped 0–100)",
              0 <= int(page.inner_text("#vf-score").strip()) <= 100 and "꼬리질문" in page.inner_text("#vf-verdict"),
              (page.inner_text("#vf-score"), page.inner_text("#vf-verdict")))
        page.click("#vf-btn-home")
        page.wait_for_selector("#view-home:not([hidden])")
        page.wait_for_timeout(250)
        check("v15 home after voice attempts: ledger updated — 실전 답변 3회 · 평균 키워드 적중 58%",
              page.inner_text("#stat-answers").strip() == "3" and page.inner_text("#stat-hit").strip() == "58%",
              (page.inner_text("#stat-answers"), page.inner_text("#stat-hit")))
        check("v14 desktop home: zero JS errors after voice flow", not errors, errors)

        # ---- Tab 2: 회사 — 144 brands / 18 topics, search + topic pills, tap → 3-turn training
        page.click("#tab-companies")
        page.wait_for_timeout(150)
        check("v13e 회사 tab: 144 company rows across 18 topics + 19 filter pills (전체 + 18) + count line",
              page.locator("#view-companies:not([hidden])").count() == 1 and page.locator("#tab-companies.is-active").count() == 1
              and page.locator("#company-list .company-row").count() == 144
              and page.locator("#topic-pills .filterpill").count() == 19
              and page.inner_text("#company-count").strip().startswith("144개 브랜드 · 18개 주제")
              and page.locator("#company-list .company-voice").count() == 144 and page.locator("#company-list .gr-mini").count() == 144)
        first_row = page.locator("#company-list .company-row").first
        check("v13e 회사 tab: first row SK하이닉스 — monogram SK + 묶임 61.9% · 안정형 + › chevron",
              "SK하이닉스" in first_row.inner_text() and first_row.locator(".monogram").inner_text().strip() == "SK"
              and "묶임 61.9% · 안정형" in first_row.inner_text() and first_row.locator(".company-row__chev").inner_text().strip() == "›",
              first_row.inner_text())
        check("v13e 회사 tab: 18 topic links (#topics .topic) kept for SEO", page.locator("#topics .topic").count() == 18)
        page.fill("#company-search", "하이닉스")
        page.wait_for_timeout(120)
        vis_rows = page.eval_on_selector_all("#company-list .company-row", "els => els.filter(e => !e.hidden).map(e => e.querySelector('.company-row__name').textContent)")
        check("v13e 회사 tab: live search '하이닉스' narrows to SK하이닉스 only", vis_rows == ["SK하이닉스"], vis_rows[:5])
        page.fill("#company-search", "")
        page.dispatch_event("#company-search", "input")
        page.click('#topic-pills .filterpill[data-topic="software-ai-assistants"]')
        page.wait_for_timeout(120)
        vis_ai = page.eval_on_selector_all("#company-list .company-row", "els => els.filter(e => !e.hidden).length")
        check("v13e 회사 tab: topic pill 'AI 어시스턴트' filters to its 8 brands",
              vis_ai == 8 and page.locator("#topic-pills .filterpill.is-active").get_attribute("data-topic") == "software-ai-assistants", vis_ai)
        page.click('#topic-pills .filterpill[data-topic="services-fitness-gyms"]')
        page.wait_for_timeout(120)
        gym_row = page.locator("#company-list .company-row:not([hidden])").first
        gym_name = gym_row.locator(".company-row__name").inner_text().strip()
        gym_row.click()
        page.wait_for_selector("#quiz-question", timeout=8000)
        check("v13e 회사 tab: tapping a brand in a non-embedded topic (헬스장) resolves the cached snapshot and starts 3-turn training",
              page.inner_text("#quiz-count") == "1 / 3" and gym_name in page.inner_text("#quiz-context"),
              (gym_name, page.inner_text("#quiz-context")))
        page.click("#btn-quit")
        page.wait_for_selector("#home-view:not([hidden])")
        page.wait_for_timeout(200)
        check("v13e 회사 tab: quitting training returns to the 회사 tab (returnTab)",
              page.locator("#view-companies:not([hidden])").count() == 1 and page.locator("#tab-companies.is-active").count() == 1)
        page.click('#topic-pills .filterpill[data-topic="all"]')
        page.wait_for_timeout(120)
        page.click('#topic-pills .filterpill[data-topic="orgs-companies"]')
        page.wait_for_timeout(100)
        page.click('#topic-pills .filterpill[data-topic="all"]')
        page.wait_for_timeout(100)

        # ---- Tab 3: 발견 — 3 computed cross-brand discoveries + monochrome 2-axis Position Matrix
        page.click("#tab-discoveries")
        page.wait_for_timeout(200)
        disc_cards = page.locator("#discoveries .disc-card")
        check("v13e 발견 tab: 3 computed discovery cards (데이터가 먼저 찾아낸 의외의 패턴 3가지)",
              page.locator("#view-discoveries:not([hidden])").count() == 1 and page.locator("#tab-discoveries.is-active").count() == 1
              and disc_cards.count() == 3 and "데이터가 먼저 찾아낸 의외의 패턴 3가지" in page.inner_text("#discoveries"))
        d_txt = page.inner_text("#discoveries")
        check("v13e 발견 tab: discovery #1 치지직 82.5% · +43.1%p · 80 ÷ 합집합 97 (94 + 83 − 80) · SOOP",
              "발견 01 · 의외의 경쟁사 고착도" in d_txt and "치지직" in d_txt and "82.5%" in d_txt and "+43.1%p" in d_txt
              and "함께 언급 80 ÷ 합집합 97 (94 + 83 − 80)" in d_txt and "SOOP" in d_txt, d_txt[:400])
        check("v13e 발견 tab: discovery #2 애니타임 피트니스 28.7% · -18.9%p · 27 ÷ 합집합 94 (39 + 82 − 27)",
              "발견 02 · 의외의 독립 포지션" in d_txt and "애니타임 피트니스" in d_txt and "28.7%" in d_txt and "-18.9%p" in d_txt
              and "함께 언급 27 ÷ 합집합 94 (39 + 82 − 27)" in d_txt and "스포애니" in d_txt)
        check("v13e 발견 tab: discovery #3 Microsoft Copilot +571.0% (9.1 → 61.0) · 변동폭 152.7% vs ChatGPT +4.5% · 변동폭 4.5%",
              "발견 03 · 4주 변동폭 최대 vs 최저" in d_txt and "Microsoft Copilot (Microsoft 365용)" in d_txt
              and "+571.0%" in d_txt and "152.7%" in d_txt and "9.1 → 61.0점" in d_txt
              and "(61.0 − 9.1) ÷ 9.1 = +571.0%" in d_txt and "ChatGPT" in d_txt and "+4.5%" in d_txt and "4.5%" in d_txt)
        check("v13e 발견 tab: each card has 3분 훈련 시작 + GenRank 원본 ↗ + 회사 페이지 link",
              page.locator("#discoveries .disc-go").count() == 3
              and page.locator("#discoveries a[href*='genrank.com']").count() >= 4
              and page.locator("#discoveries a.disc-card__link", has_text="회사 페이지").count() == 3)
        check("v13e 발견 tab: monochrome 2-axis Position Matrix (경쟁사 묶임 × 4주 변동) with brand + median dots + real numbers",
              page.locator("#discoveries-position #disc-position-svg .pm__brand").count() == 1
              and page.locator("#discoveries-position #disc-position-svg .pm__median").count() == 1
              and page.locator("#discoveries-position #disc-position-svg .pm__axis").count() == 2
              and "61.9%" in (page.get_attribute("#disc-position-svg", "aria-label") or "")
              and "경쟁사 묶임" in page.inner_text("#discoveries-position"),
              page.get_attribute("#disc-position-svg", "aria-label"))
        disc0_href = page.locator("#discoveries .disc-go").first.get_attribute("data-category")
        page.locator("#discoveries .disc-go").first.click()
        page.wait_for_selector("#quiz-question")
        check("v13e 발견 tab: discovery card CTA opens that brand's 3-minute training (치지직 · 라이브 스트리밍)",
              disc0_href == "software-entertainment-live" and "치지직" in page.inner_text("#quiz-context")
              and page.inner_text("#quiz-count") == "1 / 3", page.inner_text("#quiz-context"))
        page.click("#btn-quit")
        page.wait_for_selector("#home-view:not([hidden])")
        page.wait_for_timeout(150)
        check("v13e 발견 tab: quitting returns to the 발견 tab", page.locator("#view-discoveries:not([hidden])").count() == 1)
        check("v13e: no dashboard bloat (AI 반전 발견 / 리허설 코스 absent)",
              "AI 반전 발견" not in page.inner_text("body") and "리허설 코스" not in page.inner_text("body"))

        # ---- Tab 4: 내 기록 — D-day milestones + 4 VEVENT .ics, draft, A4 cheatsheet, PNG, source note
        page.click("#tab-records")
        page.wait_for_timeout(200)
        check("v13e 내 기록 tab: D-day 4 milestones (D-7 · D-3 · D-1 · 당일) + 4 VEVENT .ics button",
              page.locator("#view-records:not([hidden])").count() == 1 and page.locator("#tab-records.is-active").count() == 1
              and page.locator("#rec-miles .mile").count() == 4
              and page.locator("#rec-miles .mile__code").all_inner_texts() == ["D-7", "D-3", "D-1", "당일"]
              and page.locator("#rec-btn-ics").is_visible() and "4 VEVENT" in page.inner_text("#rec-btn-ics"))
        rec_txt = page.inner_text("#view-records")
        check("v13e 내 기록 tab: saved 1분 답변 초안 · 복습할 오답(비활성) · 50문제+ 심화 훈련 · A4 1장 치트시트 · 1080×1350 PNG · 출처 GenRank.com",
              "SK하이닉스" in page.inner_text("#rec-draft") and "1분 답변 초안" in rec_txt
              and page.locator("#rec-btn-review").is_disabled()
              and not page.locator("#rec-btn-drill").is_disabled() and page.locator("#rec-btn-cheatsheet").is_visible()
              and page.locator("#rec-btn-png").is_visible()
              and "출처: GenRank.com" in page.inner_text("#rec-source") and "측정 주 2026-12-20" in page.inner_text("#rec-source")
              and "1080×1350" in rec_txt, rec_txt[:400])
        with page.expect_download(timeout=15000) as dl_recics:
            page.click("#rec-btn-ics")
        rec_ics_path = Path(tempfile.mkdtemp(prefix="abd-recics-")) / "rec-milestones.ics"
        dl_recics.value.save_as(str(rec_ics_path))
        rec_ics = rec_ics_path.read_bytes().decode("utf-8")
        check("v13e 내 기록 tab: #rec-btn-ics downloads the 4 VEVENT milestones .ics (sk-hynix · 2026-12-26)",
              dl_recics.value.suggested_filename == "interview-milestones_sk-hynix_2026-12-26.ics"
              and rec_ics.count("BEGIN:VEVENT") == 4 and "D-7 경쟁사 차별화 — SK하이닉스" in rec_ics.replace("\r\n ", ""),
              dl_recics.value.suggested_filename)
        page.click("#tab-home")
        page.wait_for_timeout(120)

        # ---- start SK하이닉스 from the 회사 tab
        page.click("#tab-companies")
        page.wait_for_timeout(150)
        page.click('button.company-row[data-company-id="sk-hynix"]')
        page.wait_for_selector("#quiz-question")
        check("SK: Turn 1 kicker 면접관 · 1턴", page.inner_text("#quiz-kicker").strip() == "면접관 · 1턴", page.inner_text("#quiz-kicker"))
        check("SK: Turn 1 question = 우리 회사 경쟁사, 어디라고 생각하세요?",
              page.inner_text("#quiz-question").strip() == "우리 회사 경쟁사, 어디라고 생각하세요?")
        check("SK: Turn 1 context names SK하이닉스 + 같은 카테고리 4곳",
              "SK하이닉스" in page.inner_text("#quiz-context") and "같은 카테고리 4곳" in page.inner_text("#quiz-context"))
        t1_texts = choice_texts(page)
        check("SK: Turn 1 has 4 choices and includes the real co_top Samsung Electronics",
              len(t1_texts) == 4 and "Samsung Electronics" in t1_texts, t1_texts)
        check("SK: progress count 1 / 3 & progressbar 33%",
              page.inner_text("#quiz-count") == "1 / 3" and "33%" in page.get_attribute("#progress-fill", "style"))

        # wrong pick on purpose → interviewer reveals real co_top framing (경쟁사 차별화 답변 포인트)
        pick1 = click_wrong_choice(page, sam["name"])
        page.wait_for_selector("#quiz-feedback:not([hidden])")
        fb1 = page.inner_text("#feedback-title")
        fb1x = page.inner_text("#feedback-text")
        check("SK Turn 1 (wrong): 경쟁사 차별화 답변 포인트 — Samsung Electronics · 39건 · 1분 답변",
              "흥미롭네요" in fb1 and "실제 면접에서 자주 함께 비교되는 경쟁사는 Samsung Electronics입니다" in fb1
              and "SK하이닉스 × Samsung Electronics · 39건 동반 언급" in fb1 and "1분 답변" in fb1, fb1)
        check("SK Turn 1: reveals real GenRank co-mention numbers (답변 39건 · surfaces 8 · questions 4 · 측정 주)",
              "답변 39건" in fb1x and "surfaces 8" in fb1x and "questions 4" in fb1x and "2026-12-20" in fb1x, fb1x)
        link1 = page.locator("#feedback-gr-link")
        check("SK Turn 1: GenRank 원본 link points to Samsung Electronics entity",
              link1.count() == 1 and "genrank.com" in link1.get_attribute("href") and "samsung-electronics" in link1.get_attribute("href"),
              link1.get_attribute("href") if link1.count() else None)
        page.click("#btn-next")
        page.wait_for_selector("#quiz-question")

        # ---- Turn 2 핵심 사실 체크 (profile Q1 + GenRank 실측 근거)
        check("SK: Turn 2 kicker 면접관 · 2턴", page.inner_text("#quiz-kicker").strip() == "면접관 · 2턴")
        check("SK: Turn 2 question = profile Q1 핵심 사업·특징",
              page.inner_text("#quiz-question").strip() == sk_p["q1"]["question"], page.inner_text("#quiz-question"))
        t2ctx = page.inner_text("#quiz-context")
        check("SK: Turn 2 context labelled 공개 정보 기반 · 핵심 사업·특징",
              "공개 정보 기반" in t2ctx and "핵심 사업·특징" in t2ctx and "SK하이닉스" in t2ctx, t2ctx)
        t2_texts = choice_texts(page)
        q1_correct = turn2_correct(cats["orgs-companies"], sk, sk_p)
        check("SK: Turn 2 has 4 choices incl. profile Q1 answer",
              len(t2_texts) == 4 and q1_correct in t2_texts, t2_texts)
        click_choice_text(page, q1_correct)
        page.wait_for_selector("#quiz-feedback:not([hidden])")
        fb2 = page.inner_text("#feedback-title")
        fb2x = page.inner_text("#feedback-text")
        check("SK Turn 2 correct: 정확해요! 핵심 사업을 정확히 짚었어요 + 공개 정보 기반 + GenRank 실측",
              "정확해요! 핵심 사업을 정확히 짚었어요" in fb2 and "공개 정보 기반 참고" in fb2x and "GenRank 실측" in fb2x, (fb2, fb2x))
        ev = page.eval_on_selector_all("#feedback-evidence .evidence__cell",
                                       "els => els.map(e => e.innerText.replace(/\\n/g, ' '))")
        check("SK Turn 2: 3-cell GenRank 실측 supporting evidence strip (1위·160.1점 / ▼ 3.3점 / AI 6곳 중 6곳·46/144회)",
              len(ev) == 3 and "이번 주 순위" in ev[0] and "1위 · 160.1점" in ev[0] and "지난주 대비" in ev[1]
              and "▼ 3.3점" in ev[1] and "언급 지표" in ev[2] and "AI 6곳 중 6곳" in ev[2] and "46/144회" in ev[2], ev)
        check("SK Turn 2: no AI-vs-AI bias bars shown", page.locator("#bias-bars").count() == 0)
        link2 = page.locator("#feedback-gr-link")
        check("SK Turn 2: GenRank 원본 link is SK하이닉스 entity", link2.count() == 1 and link2.get_attribute("href") == sk["gr_url"])
        page.click("#btn-next")
        page.wait_for_selector("#quiz-question")

        # ---- Turn 3 실전 질문 답변 체크 (profile Q4)
        q3 = page.inner_text("#quiz-question")
        check("SK: Turn 3 kicker 면접관 · 3턴", page.inner_text("#quiz-kicker").strip() == "면접관 · 3턴")
        expected_q3 = sk_p["q4"]["question"].replace("{rival}", sk["co_top"]["name"])
        check("SK: Turn 3 uses profile Q4 interview question with rival substituted", q3.strip() == expected_q3, q3)
        check("SK: Turn 3 context labelled 공개 정보 기반", "공개 정보 기반" in page.inner_text("#quiz-context"))
        q3_correct = turn3_correct(sk, sk_p)
        check("SK: Turn 3 has 4 choices incl. profile answer", len(choice_texts(page)) == 4 and q3_correct in choice_texts(page))
        click_choice_text(page, q3_correct)
        page.wait_for_selector("#quiz-feedback:not([hidden])")
        check("SK Turn 3 correct: 정확해요 + 공개 정보 기반 explanation",
              "정확해요! 실전 질문 답변을 정확히 골랐어요" in page.inner_text("#feedback-title") and "공개 정보 기반" in page.inner_text("#feedback-text"), page.inner_text("#feedback-text"))
        # secondary drill entry visible on the company (quiz) screen
        check("SK quiz screen: optional 심화 50문제+ secondary button visible", page.locator("#btn-open-drill").is_visible() and "심화 50문제+" in page.inner_text("#btn-open-drill"))
        page.click("#btn-next")
        page.wait_for_selector("#receipt-card")
        page.wait_for_timeout(200)

        # ---- 내 면접 피드백 리포트
        check("SK report: 내 면접 준비도 67% + 2 / 3 완료", page.inner_text("#result-sync").startswith("67%") and "2 / 3 완료" in page.inner_text("#result-turns"),
              (page.inner_text("#result-sync"), page.inner_text("#result-turns")))
        check("SK report: 면접 패스 · INTERVIEW PASS kicker + serial NO. 0249 · 2026-W52 + PASS stamp",
              "면접 패스 · INTERVIEW PASS" in page.inner_text("#receipt-card") and page.inner_text("#result-serial").strip() == "NO. 0249 · 2026-W52"
              and "PASS" in page.inner_text("#receipt-card .receipt__stamp"))
        check("SK report: 독자 계산 — 경쟁사 묶임 지수 61.9% · 비교 집중형 · 39답변 ÷ 합집합 63답변 (50 + 52 − 39)",
              page.inner_text("#lock-pct").strip() == "61.9%" and page.inner_text("#lock-type").strip() == "비교 집중형"
              and "39답변 ÷ 합집합 63답변 (50 + 52 − 39)" in page.inner_text("#lock-formula")
              and "4주 창 2026-11-29~2026-12-20" in page.inner_text("#lock-formula"), page.inner_text("#lock-card"))
        check("SK report: 카테고리 중앙값 57.9% 대비 +4.0%p · 8곳 중 1위 + 4주 흐름 안정형 +3.4%",
              "57.9% 대비 +4.0%p" in page.inner_text("#lock-median") and "8곳 중 공동 1위" in page.inner_text("#lock-median")
              and "안정형" in page.inner_text("#momentum-line") and "+3.4%" in page.inner_text("#momentum-line"), page.inner_text("#lock-card"))
        check("SK report: lock advice = 다른 지원자와 달리 ‘Samsung Electronics’과 직접 비교하는 질문",
              "다른 지원자와 달리 ‘Samsung Electronics’과 직접 비교하는 질문이 나올 가능성이 높아요" in page.inner_text("#lock-advice"))
        # ---- v13: 2-axis 포지션 매트릭스 (경쟁사 묶임 × 4주 흐름) + D-day 4단계 milestones
        pm_aria = page.get_attribute("#position-matrix svg", "aria-label") or ""
        check("v13 SK report: 2-axis 포지션 매트릭스 SVG (brand dot + category median dot, pure inline SVG)",
              page.locator("#position-matrix svg").count() == 1
              and page.locator("#position-matrix svg .pm__brand").count() == 1
              and page.locator("#position-matrix svg .pm__median").count() == 1
              and page.locator("#position-matrix svg .pm__axis").count() == 2
              and page.locator("#position-matrix svg .pm__guide").count() == 2, pm_aria)
        check("v13 SK report: 포지션 매트릭스 aria-label + caption carry real numbers (묶임 61.9% · 중앙값 57.9% · 변동폭 10.1% · 18.0%)",
              "61.9%" in pm_aria and "57.9%" in pm_aria and "10.1%" in pm_aria and "18.0%" in pm_aria
              and "경쟁사 묶임" in page.inner_text("#position-matrix") and "4주 변동폭" in page.inner_text("#position-matrix"),
              (pm_aria, page.inner_text("#position-matrix")))
        check("v13 SK report: D-day 복습 4단계 milestones (D-7 경쟁사 차별화 · D-3 답변 조립기 다듬기 · D-1 50문제+ 취약 복습 · 당일 A4 1장)",
              page.locator("#result-miles .mile").count() == 4
              and page.locator("#result-miles .mile__code").all_inner_texts() == ["D-7", "D-3", "D-1", "당일"]
              and "경쟁사 차별화" in page.inner_text("#result-miles") and "답변 조립기 다듬기" in page.inner_text("#result-miles")
              and "50문제+ 취약 복습" in page.inner_text("#result-miles") and "A4 1장 치트시트" in page.inner_text("#result-miles"))
        check("v13 SK report: 3단계 복습 일정 한 번에 .ics button visible next to milestones",
              page.locator("#btn-ics-milestones").count() == 1 and page.locator("#btn-ics-milestones").is_visible()
              and "3단계 복습 일정 한 번에 .ics" in page.inner_text("#btn-ics-milestones"))
        check("SK report: 1분 답변 조립기 — 9 chips (3 groups × 3) + 3-sentence draft",
              page.locator("#answer-builder .abchip").count() == 9 and page.locator("#answer-draft .abdraft__sent").count() == 3)
        d0 = page.inner_text("#answer-draft")
        check("SK draft default: D램 · HBM · 낸드 / Samsung Electronics 4주 답변 62% 공동 언급 / 데이터 기반 문제 해결",
              "D램 · HBM · 낸드를 핵심 강점으로 봅니다" in d0 and "4주 답변 62% 공동 언급 부분을 차별화 포인트로 강조하겠습니다" in d0
              and "데이터 기반 문제 해결 역량으로 ‘SK하이닉스’의 반도체 · 메모리 현장에 바로 기여하겠습니다" in d0, d0)
        page.click('#answer-builder .abchip[data-group="s"][data-idx="1"]')
        page.wait_for_timeout(120)
        d1 = page.inner_text("#answer-draft")
        check("SK draft chip swap: AI 6곳 모두에서 언급되는 존재감을 → live 3-sentence update",
              "AI 6곳 모두에서 언급되는 존재감을 핵심 강점으로 봅니다" in d1 and d1 != d0, d1)
        check("SK draft selection persists in localStorage drafts['sk-hynix'].s == 1",
              (store_of(page).get("drafts", {}).get("sk-hynix") or {}).get("s") == 1, store_of(page).get("drafts"))
        page.click("#btn-answer-copy")
        page.wait_for_timeout(150)
        try:
            ans_clip = page.evaluate("() => navigator.clipboard.readText()")
        except Exception:
            ans_clip = ""
        check("SK 1분 답변 초안 복사: clipboard holds 3 sentences + 복사했어요 message",
              "핵심 강점으로 봅니다" in ans_clip and "차별화 포인트로 강조하겠습니다" in ans_clip and "바로 기여하겠습니다" in ans_clip
              and "복사했어요" in page.inner_text("#answer-draft-msg"), (ans_clip[:80], page.inner_text("#answer-draft-msg")))
        page.click('#answer-builder .abchip[data-group="s"][data-idx="0"]')
        page.wait_for_timeout(120)
        check("SK report: verdict 잘했어요 + 보완 포인트", "잘했어요" in page.inner_text("#result-comment") and "보완 포인트" in page.inner_text("#result-comment"))
        rows = [page.locator(f"#receipt-turn-{i}").get_attribute("data-correct") for i in (1, 2, 3)]
        check("SK report: 3 turn rows marked wrong/correct/correct", rows == ["0", "1", "1"], rows)
        r1 = page.inner_text("#receipt-turn-1")
        check("SK report row 1: 내 선택 → 정답 + 경쟁사 차별화 포인트 (39건 · surfaces 8 · questions 4)",
              "정답: Samsung Electronics" in r1 and "면접 차별화 포인트: Samsung Electronics" in r1
              and "답변 39건" in r1 and "surfaces 8" in r1 and "questions 4" in r1, r1)
        r2 = page.inner_text("#receipt-turn-2")
        check("SK report row 2: 공개 정보 기반 핵심 사업 summary",
              "공개 정보 기반 핵심 사업" in r2 and "정답:" in r2, r2)
        kw = page.locator("#receipt-keywords-list .chip").all_inner_texts()
        check("SK report: 1분 답변 핵심 키워드 3개 = profile keywords [D램, HBM, 낸드]",
              len(kw) == 3 and kw == sk_p["keywords"][:3], kw)
        riv = page.inner_text("#receipt-rival")
        check("SK report: 경쟁사 차별화 메모 — Samsung Electronics · 39건 · 1분 답변 + 면접 답변 포인트",
              "경쟁사 차별화 메모" in riv and "실제 면접에서 자주 함께 비교되는 경쟁사는 Samsung Electronics입니다" in riv
              and "동반 언급 답변 39건" in riv and "면접 답변 포인트:" in riv, riv)
        check("SK report: rival memo GenRank 원본 link = brand gr_url",
              page.locator("#receipt-rival-link").get_attribute("href") == sk["gr_url"])
        tips = page.inner_text("#receipt-tips")
        check("SK report: 보완 포인트 — 1턴 경쟁사 차별화 정답 + 시장 관심도 한 줄 + 언급 지표 한 줄",
              "보완 포인트" in tips and "1턴 경쟁사 차별화" in tips and "정답은 ‘Samsung Electronics’" in tips
              and "시장 관심도 한 줄" in tips and "언급 지표 한 줄" in tips and "46/144회" in tips, tips)
        s1 = page.inner_text("#summary-rank")
        s2 = page.inner_text("#summary-rival")
        s3 = page.inner_text("#summary-delta")
        check("SK report summary 3 cells: 1위·160.1점 / Samsung Electronics 39개 / ▼ 3.3점",
              "1위 · 160.1점" in s1 and "AI 6곳 모두 언급" in s1 and "Samsung Electronics" in s2 and "답변 39개" in s2
              and "▼ 3.3점" in s3 and "1위 유지" in s3, (s1, s2, s3))
        for bid in ("#btn-challenge", "#btn-png", "#btn-ics", "#btn-copy-cheatsheet", "#btn-print-cheatsheet",
                    "#btn-review-wrong", "#btn-other", "#btn-again", "#btn-drill"):
            check(f"SK report action present: {bid}", page.locator(bid).count() == 1 and page.locator(bid).is_visible())
        check("SK report actions say 면접 패스 PNG 저장 · 면접 복습 일정 .ics · A4 1장 치트시트 인쇄 · 선택형 심화 50문제+",
              "면접 패스 PNG 저장" in page.inner_text("#btn-png") and ".ics" in page.inner_text("#btn-ics")
              and "A4 1장 치트시트 인쇄" in page.inner_text("#btn-print-cheatsheet") and "선택형 심화 50문제+" in page.inner_text("#btn-drill"))

        # ---- challenge link copy
        page.click("#btn-challenge")
        page.wait_for_timeout(150)
        msg_ch = page.inner_text("#result-msg")
        check("SK report: 도전장 link includes challenge=sk-hynix & sync=67 & turns=2",
              "challenge=sk-hynix" in msg_ch and "sync=67" in msg_ch and "turns=2" in msg_ch, msg_ch)
        try:
            clip = page.evaluate("() => navigator.clipboard.readText()")
        except Exception:
            clip = ""
        check("SK report: clipboard holds the challenge URL", "challenge=sk-hynix" in clip and "sync=67" in clip and "turns=2" in clip, clip)

        # ---- feedback card PNG 1080×1350
        with page.expect_download(timeout=15000) as dl_png:
            page.click("#btn-png")
        png_path = Path(tempfile.mkdtemp(prefix="abd-png-")) / "card.png"
        dl_png.value.save_as(str(png_path))
        head = png_path.read_bytes()[:24]
        dims = unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else None
        check("SK report PNG: download interview-pass_sk-hynix.png 1080×1350 (non-trivial printable ticket)",
              dims == (1080, 1350) and dl_png.value.suggested_filename == "interview-pass_sk-hynix.png" and png_path.stat().st_size > 80000,
              (dims, dl_png.value.suggested_filename, png_path.stat().st_size))

        # ---- .ics
        with page.expect_download(timeout=15000) as dl_ics:
            page.click("#btn-ics")
        ics_path = Path(tempfile.mkdtemp(prefix="abd-ics-")) / "review.ics"
        dl_ics.value.save_as(str(ics_path))
        ics_raw = ics_path.read_bytes()
        ics = ics_raw.decode("utf-8")
        ics_unfold = ics.replace("\r\n ", "")
        ics_long = [len(l) for l in ics_raw.split(b"\r\n") if len(l) > 75]
        check("SK .ics: RFC 5545 VCALENDAR/VEVENT, CRLF, folded ≤75 octets", ics.startswith("BEGIN:VCALENDAR") and "BEGIN:VEVENT" in ics and "\r\n" in ics and not ics_long, ics_long[:3])
        check("SK .ics: [면접 패스] SK하이닉스 3분 훈련", "SUMMARY:[면접 패스] SK하이닉스 3분 훈련" in ics_unfold, ics_unfold[:300])
        check("SK .ics DESCRIPTION: 경쟁사 묶임 지수 61.9% + 1분 답변 초안 + 1턴 경쟁사 39건 + 2턴 핵심 사실 + 3턴 실전 답변 + 언급 지표 + 출처 GenRank.com",
              "경쟁사 묶임 지수: 61.9% (비교 집중형) = 함께 언급 39 ÷ 합집합 63" in ics_unfold and "1분 답변 초안: 저는 ‘SK하이닉스’의 D램 · HBM · 낸드를" in ics_unfold
              and "Samsung Electronics" in ics_unfold and "동반 언급 답변 39건" in ics_unfold and "2턴 핵심 사실" in ics_unfold
              and "3턴 실전 답변" in ics_unfold and "언급 지표" in ics_unfold and "11/24" in ics_unfold and "5/24" in ics_unfold
              and "출처: GenRank.com" in ics_unfold and "c/orgs-companies/sk-hynix/" in ics_unfold, ics_unfold[:600])

        # ---- cheatsheet copy
        page.click("#btn-copy-cheatsheet")
        page.wait_for_timeout(150)
        try:
            sheet_clip = page.evaluate("() => navigator.clipboard.readText()")
        except Exception:
            sheet_clip = ""
        check("SK cheatsheet copy: includes 면접 패스 title, 경쟁사 묶임 지수 61.9%, 1분 답변 초안, 언급 지표 (11/24 · 5/24)",
              "[면접 패스 · 면접 전날 1장 치트시트] SK하이닉스" in sheet_clip and "경쟁사 묶임 지수: 61.9%" in sheet_clip
              and "1분 답변 초안: 저는 ‘SK하이닉스’의 D램 · HBM · 낸드를" in sheet_clip
              and "언급 지표" in sheet_clip and "11/24" in sheet_clip and "5/24" in sheet_clip, sheet_clip[:260])

        # ---- print sheet (A4 print media)
        page.emulate_media(media="print")
        page.set_viewport_size({"width": 794, "height": 1123})
        page.wait_for_timeout(200)
        ps = page.evaluate("() => { const el = document.querySelector('#print-sheet'); const r = el.getBoundingClientRect(); return {h: r.height, disp: getComputedStyle(el).display, text: el.innerText.slice(0, 160)}; }")
        check("SK print media: A4 1-page cheatsheet visible with 경쟁사 차별화 · 언급 지표",
              ps["disp"] == "block" and ps["h"] <= 1123 and "SK하이닉스" in ps["text"] and "경쟁사" in ps["text"] and "언급 지표" in ps["text"], ps)
        page.set_viewport_size({"width": 1280, "height": 800})
        page.emulate_media(media="screen")
        page.wait_for_timeout(150)

        # ---- localStorage: prep save + D-day + checklist + memo
        page.fill("#prep-date", "2026-12-26")
        page.dispatch_event("#prep-date", "change")
        page.wait_for_timeout(150)
        check(f"SK prep: D-day computed from interview date 2026-12-26 (면접 {dday_text('2026-12-26')} · KST today)",
              page.inner_text("#prep-dday").strip() == f"면접 {dday_text('2026-12-26')}", page.inner_text("#prep-dday"))
        page.check("#prep-chk-core")
        page.wait_for_timeout(120)
        page.fill("#prep-note", "D램·HBM에 집중하고, 종합 전자인 경쟁사와의 차별점으로 답한다")
        page.wait_for_timeout(450)
        page.click("#btn-save-prep")
        page.wait_for_timeout(200)
        st = store_of(page)
        att = (st.get("attempts", {}).get("sk-hynix") or [{}])[-1]
        check("localStorage: attempt stored syncPct 67 · correct 2 · total 3 · flags [false,true,true]",
              att.get("syncPct") == 67 and att.get("correct") == 2 and att.get("total") == 3 and att.get("flags") == [False, True, True], att)
        check("localStorage: prep saved with examDate 2026-12-26 + checklist.core + 1-line memo",
              st["prep"]["sk-hynix"]["examDate"] == "2026-12-26" and st["prep"]["sk-hynix"]["checklist"]["core"] is True
              and st["notes"]["sk-hynix"]["text"].startswith("D램·HBM"), st.get("prep"))
        check("localStorage: wrong queue has exactly the missed Turn 1",
              len(st.get("wrong", {})) == 1 and next(iter(st["wrong"].values()))["turnIndex"] == 0, st.get("wrong"))
        check("SK result: prep-progress 1 / 3 & prep-status saved",
              "1 / 3" in page.inner_text("#prep-progress") and "저장됨" in page.inner_text("#prep-status"))

        # ---- v13 multi-milestone .ics (D-7 · D-3 · D-1 · 당일 in one file)
        with page.expect_download(timeout=15000) as dl_mics:
            page.click("#btn-ics-milestones")
        mics_path = Path(tempfile.mkdtemp(prefix="abd-mics-")) / "milestones.ics"
        dl_mics.value.save_as(str(mics_path))
        mics_raw = mics_path.read_bytes()
        mics = mics_raw.decode("utf-8")
        mics_unfold = mics.replace("\r\n ", "").replace("\r\n\t", "")
        mics_long = [len(l) for l in mics_raw.split(b"\r\n") if len(l) > 75]
        check("v13 SK milestones .ics: interview-milestones_sk-hynix_2026-12-26.ics · RFC 5545 · CRLF · folded ≤75 octets · PRODID v13",
              dl_mics.value.suggested_filename == "interview-milestones_sk-hynix_2026-12-26.ics"
              and mics.startswith("BEGIN:VCALENDAR") and "PRODID:-//Interview Pass v13//KO" in mics
              and "\r\n" in mics and not mics_long, (dl_mics.value.suggested_filename, mics_long[:3]))
        check("v13 SK milestones .ics: 4 VEVENTs — D-7 경쟁사 차별화 · D-3 1분 답변 조립기 다듬기 · D-1 심화 50문제+ 취약 복습 · 당일 A4 1장 치트시트",
              mics.count("BEGIN:VEVENT") == 4 and mics.count("END:VEVENT") == 4
              and "SUMMARY:[면접 패스] D-7 경쟁사 차별화 — SK하이닉스" in mics_unfold
              and "SUMMARY:[면접 패스] D-3 1분 답변 조립기 다듬기 — SK하이닉스" in mics_unfold
              and "SUMMARY:[면접 패스] D-1 심화 50문제+ 취약 복습 — SK하이닉스" in mics_unfold
              and "SUMMARY:[면접 패스] 당일 A4 1장 치트시트 — SK하이닉스" in mics_unfold, mics_unfold[:400])
        check("v13 SK milestones .ics: dates from exam 2026-12-26 — D-7 12-19 19:00 KST · D-3 12-23 19:00 · D-1 12-25 19:00 · 당일 12-26 07:30 KST",
              "DTSTART:20261219T100000Z" in mics_unfold and "DTSTART:20261223T100000Z" in mics_unfold
              and "DTSTART:20261225T100000Z" in mics_unfold and "DTSTART:20261225T223000Z" in mics_unfold
              and "경쟁사 묶임 지수: 61.9% (비교 집중형)" in mics_unfold
              and "1분 답변 초안: 저는 ‘SK하이닉스’의 D램 · HBM · 낸드를" in mics_unfold
              and "출처: GenRank.com" in mics_unfold)
        check("v13 SK milestones .ics: legacy single-event #btn-ics still works alongside (1 VEVENT)",
              ics.count("BEGIN:VEVENT") == 1)
        check("v13 SK report: milestones ics button gives feedback message + date change refreshes milestones",
              "4개 일정" in page.inner_text("#action-msg") and page.locator("#result-miles .mile").count() == 4,
              page.inner_text("#action-msg"))

        # ---- v13-e: returning home after reload — giant D-4 · tiles · focus 67% · 내 기록 hub
        page.goto(base + "/index.html", wait_until="networkidle")
        page.wait_for_timeout(250)
        check(f"v14 returning home: giant {dday_text('2026-12-26')} + 2026년 12월 26일 면접 subtitle",
              page.inner_text("#hero-dday").strip() == dday_text("2026-12-26") and page.inner_text("#hero-dday-btn").strip() == "2026년 12월 26일 면접",
              (page.inner_text("#hero-dday"), page.inner_text("#hero-dday-btn")))
        ret_vals = [page.inner_text(s).strip() for s in ("#stat-streak", "#stat-answers", "#stat-hit")]
        check("v15 returning home: ledger — 연속 훈련일 1 · 실전 답변 3회 · 평균 키워드 적중 58%",
              ret_vals == ["1", "3", "58%"], ret_vals)
        check("v15 returning home: focus block SK하이닉스 · GenRank 실측 line · GenRank 원본 ↗ · 경쟁사 맞대결 1분 압박 시작 + 1분 음성 답변 시작 CTAs",
              page.inner_text("#focus-name").strip() == "SK하이닉스"
              and "묶임 61.9%" in page.inner_text("#focus-ev-text")
              and page.get_attribute("#focus-gr", "href") == sk["gr_url"]
              and page.inner_text("#btn-rival-start").strip() == "경쟁사 맞대결 1분 압박 시작"
              and page.inner_text("#btn-voice-start").strip() == "1분 음성 답변 시작", page.inner_text("#focus-company"))
        rvh = page.locator("#view-home").bounding_box(); rtb = page.locator("#tabbar").bounding_box()
        check("v13e returning home: still ONE serene screen above the tab bar (bottom ≤ tabbar top)",
              rvh is not None and rvh["y"] + rvh["height"] <= rtb["y"] + 1, (rvh, rtb))
        # 내 기록 tab: draft + memo + wrong retry + 4-event .ics + cheatsheet / PNG + source note
        page.click("#tab-records")
        page.wait_for_timeout(220)
        rdraft = page.inner_text("#rec-draft")
        check("v13e 내 기록: saved 1분 답변 초안 for SK하이닉스 (67% · D램 · HBM · 낸드 · Samsung Electronics) + memo",
              "SK하이닉스" in rdraft and "67%" in rdraft and "D램 · HBM · 낸드" in rdraft
              and "Samsung Electronics" in rdraft and "D램·HBM에 집중하고" in rdraft, rdraft[:320])
        check("v13e 내 기록: 복습할 오답 1개 다시 풀기 enabled + SK하이닉스 50문제+ 심화 훈련 enabled",
              not page.locator("#rec-btn-review").is_disabled() and "복습할 오답 1개" in page.inner_text("#rec-btn-review")
              and not page.locator("#rec-btn-drill").is_disabled() and "SK하이닉스 50문제+ 심화 훈련" in page.inner_text("#rec-btn-drill"),
              (page.inner_text("#rec-btn-review"), page.inner_text("#rec-btn-drill")))
        check("v13e 내 기록: A4 1장 치트시트 preview + print sheet (recp- prefix, no id clash) carry SK하이닉스 · 묶임 61.9%",
              page.locator("#rec-cheatsheet-host .cheatsheet").count() == 1 and "SK하이닉스" in page.inner_text("#rec-cheatsheet-host")
              and "61.9%" in page.inner_text("#rec-cheatsheet-host") and page.locator("#rec-print-sheet .print-sheet").count() == 1)
        page.evaluate("() => { window.__printed = 0; window.print = () => { window.__printed += 1; window.__hadPrintClass = document.body.classList.contains('records-print'); }; }")
        page.click("#rec-btn-cheatsheet")
        page.wait_for_timeout(100)
        check("v13e 내 기록: A4 1장 치트시트 인쇄 → window.print() with body.records-print",
              page.evaluate("window.__printed === 1 && window.__hadPrintClass === true"))
        with page.expect_download(timeout=15000) as dl_recpng:
            page.click("#rec-btn-png")
        rpng_path = Path(tempfile.mkdtemp(prefix="abd-recpng-")) / "rec-card.png"
        dl_recpng.value.save_as(str(rpng_path))
        rp_raw = rpng_path.read_bytes()
        check("v13e 내 기록: 1080×1350 E-ink monochrome PNG card downloads (interview-pass_sk-hynix.png)",
              dl_recpng.value.suggested_filename == "interview-pass_sk-hynix.png"
              and rp_raw[:8] == b"\x89PNG\r\n\x1a\n" and unpack(">II", rp_raw[16:24]) == (1080, 1350),
              (dl_recpng.value.suggested_filename, unpack(">II", rp_raw[16:24]) if len(rp_raw) > 24 else None))
        with page.expect_download(timeout=15000) as dl_hmics:
            page.click("#rec-btn-ics")
        hm_path = Path(tempfile.mkdtemp(prefix="abd-hmics-")) / "home-milestones.ics"
        dl_hmics.value.save_as(str(hm_path))
        hm_txt = hm_path.read_bytes().decode("utf-8")
        check("v13e 내 기록: #rec-btn-ics downloads 4 VEVENT milestones .ics (sk-hynix · 2026-12-26)",
              dl_hmics.value.suggested_filename == "interview-milestones_sk-hynix_2026-12-26.ics"
              and hm_txt.count("BEGIN:VEVENT") == 4 and "D-7 경쟁사 차별화 — SK하이닉스" in hm_txt.replace("\r\n ", ""),
              dl_hmics.value.suggested_filename)
        page.click("#tab-records")
        page.wait_for_timeout(150)
        page.click("#rec-btn-open-prep")
        page.wait_for_selector("#receipt-card")
        check("openPrep restores saved report (via 내 기록 #rec-btn-open-prep): 67% + restored note",
              page.inner_text("#result-sync").startswith("67%") and "저장된 결과를 다시 보고 있어요" in page.inner_text("#prep-prev"),
              page.inner_text("#prep-prev"))

        # ---- wrong-turn review flow
        page.click("#btn-review-wrong")
        page.wait_for_selector("#quiz-question")
        check("review mode: 1 / 1 and 오답 복습 kicker",
              page.inner_text("#quiz-count") == "1 / 1" and "오답 복습" in page.inner_text("#quiz-kicker"), (page.inner_text("#quiz-count"), page.inner_text("#quiz-kicker")))
        check("review mode: replays Turn 1 question", page.inner_text("#quiz-question") == "우리 회사 경쟁사, 어디라고 생각하세요?")
        click_choice_text(page, sam["name"])
        page.wait_for_timeout(150)
        page.click("#btn-next")
        page.wait_for_selector("#review-summary")
        check("review result: answered correctly → wrong queue cleared",
              "모두 지웠어요" in page.inner_text("#result-comment") and not store_of(page).get("wrong"), page.inner_text("#result-comment"))
        page.click("#btn-review-home-go")
        page.wait_for_selector("#home-view:not([hidden])")
        page.wait_for_timeout(200)
        page.wait_for_timeout(150)
        check("v14 home after clearing wrong queue: store.wrong empty + 내 기록 review button disabled (복습할 오답 없음)",
              not store_of(page).get("wrong") and page.evaluate("(() => { const b = document.querySelector('#rec-btn-review'); return b.disabled && /복습할 오답 없음/.test(b.textContent); })()"))

        # ---- rival shortcut (from the 회사 tab)
        page.click("#tab-companies")
        page.wait_for_timeout(150)
        page.click('button.company-row[data-company-id="sk-hynix"]')
        page.wait_for_selector("#quiz-question")
        click_wrong_choice(page, sam["name"])
        page.click("#btn-next")
        page.wait_for_selector("#quiz-question")
        click_choice_text(page, turn2_correct(cats["orgs-companies"], sk, sk_p))
        page.click("#btn-next")
        page.wait_for_selector("#quiz-question")
        click_choice_text(page, turn3_correct(sk, sk_p))
        page.click("#btn-next")
        page.wait_for_selector("#receipt-card")
        check("replay: second SK attempt stored (attempts length 2)", len(store_of(page)["attempts"]["sk-hynix"]) == 2, len(store_of(page)["attempts"]["sk-hynix"]))
        check("replay: prep-prev compares previous 준비도 67% → 67%",
              "지난 도전" in page.inner_text("#prep-prev") and "67%" in page.inner_text("#prep-prev") and "준비도 같음" in page.inner_text("#prep-prev"), page.inner_text("#prep-prev"))
        rid = page.get_attribute("#btn-rival-0", "data-brand-slug")
        page.click("#btn-rival-0")
        page.wait_for_selector("#quiz-question")
        check("rival 1턴 shortcut: opens Samsung Electronics interview",
              "Samsung Electronics" in page.inner_text("#quiz-context"), page.inner_text("#quiz-context"))
        check("desktop SK flow: zero JS errors", not errors, errors)
        ctx.close()

        # =============================================================
        # B. edge flows: perfect 3/3 (엔비디아), wrong 0/3 (애플), non-profile raw data turns (버거킹),
        #    profile Q1/Q4 (알파벳), no co_top fallback (샐러디)
        # =============================================================
        ectx = browser.new_context(viewport={"width": 1280, "height": 800})
        ep = ectx.new_page()
        eerrs: list[str] = []
        ep.on("pageerror", lambda e: eerrs.append(str(e)))
        ep.on("console", lambda m: eerrs.append(m.text) if m.type == "error" else None)
        org_cat = cats["orgs-companies"]
        res_cat = cats["services-restaurant-brands"]

        # ---- nvidia perfect 3/3
        ep.goto(base + "/index.html?company=nvidia", wait_until="networkidle")
        ep.wait_for_selector("#quiz-question")
        click_choice_text(ep, nv["co_top"]["name"])  # 애플
        ep.wait_for_selector("#quiz-feedback:not([hidden])")
        check("엔비디아 Turn 1 (correct): 정확해요 + 29건 + 애플",
              "정확해요" in ep.inner_text("#feedback-title") and "29건" in ep.inner_text("#feedback-title") and "애플" in ep.inner_text("#feedback-title"), ep.inner_text("#feedback-title"))
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        check("엔비디아 Turn 2 = profile Q1 핵심 사업 질문", ep.inner_text("#quiz-question").strip() == nv_p["q1"]["question"], ep.inner_text("#quiz-question"))
        click_choice_text(ep, turn2_correct(org_cat, nv, nv_p))
        ep.wait_for_selector("#feedback-evidence")
        check("엔비디아 Turn 2 evidence strip: 4위 · 84.1점 + 29/144회",
              "4위 · 84.1점" in ep.inner_text("#feedback-evidence") and "29/144회" in ep.inner_text("#feedback-evidence"), ep.inner_text("#feedback-evidence"))
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        click_choice_text(ep, turn3_correct(nv, nv_p))
        ep.click("#btn-next")
        ep.wait_for_selector("#receipt-card")
        check("엔비디아 perfect run: 면접 준비도 100% · 3 / 3 완료 · ALL IN stamp · 훈련 완료",
              ep.inner_text("#result-sync").startswith("100%") and "3 / 3 완료" in ep.inner_text("#result-turns")
              and ep.locator(".receipt__stamp.is-perfect").count() == 1 and "훈련 완료" in ep.inner_text("#result-comment"),
              (ep.inner_text("#result-sync"), ep.inner_text("#result-turns"), ep.inner_text("#result-comment")))
        nv_kw = ep.locator("#receipt-keywords-list .chip").all_inner_texts()
        check("엔비디아 perfect run: 1분 답변 핵심 키워드 3개 = profile keywords", nv_kw == nv_p["keywords"][:3], nv_kw)
        nv_tips = ep.inner_text("#receipt-tips")
        check("엔비디아 perfect run: 보완 포인트 still gives 시장 관심도·언급 지표·핵심 사업 lines",
              "시장 관심도 한 줄" in nv_tips and "언급 지표 한 줄" in nv_tips and "핵심 사업 한 줄" in nv_tips, nv_tips)
        check("엔비디아 perfect run: no wrong-turn retry (button disabled)", ep.locator("#btn-review-wrong").is_disabled())

        # ---- apple 0/3 wrong run
        ep.goto(base + "/index.html?company=apple", wait_until="networkidle")
        ep.wait_for_selector("#quiz-question")
        click_wrong_choice(ep, apple["co_top"]["name"])  # not 알파벳
        ep.wait_for_selector("#quiz-feedback:not([hidden])")
        check("애플 Turn 1 (wrong): 흥미롭네요 + 30건 + 알파벳",
              "흥미롭네요" in ep.inner_text("#feedback-title") and "30건" in ep.inner_text("#feedback-title") and "알파벳" in ep.inner_text("#feedback-title"), ep.inner_text("#feedback-title"))
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        check("애플 Turn 2 = profile Q1 핵심 사업 질문", ep.inner_text("#quiz-question").strip() == apple_p["q1"]["question"])
        click_wrong_choice(ep, turn2_correct(org_cat, apple, apple_p))
        ep.wait_for_selector("#quiz-feedback:not([hidden])")
        fb2a = ep.inner_text("#feedback-title")
        fb2ax = ep.inner_text("#feedback-text")
        check("애플 Turn 2 wrong: 아쉬워요 — 정답은 ‘...’ + 공개 정보 기반 참고",
              "아쉬워요 — 정답은 ‘" in fb2a and "공개 정보 기반 참고" in fb2ax, (fb2a, fb2ax))
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        click_wrong_choice(ep, turn3_correct(apple, apple_p))
        ep.click("#btn-next")
        ep.wait_for_selector("#receipt-card")
        check("애플 0/3 run: 면접 준비도 0% · 0 / 3 완료 · 괜찮아요 verdict",
              ep.inner_text("#result-sync").startswith("0%") and "0 / 3 완료" in ep.inner_text("#result-turns") and "괜찮아요" in ep.inner_text("#result-comment"),
              (ep.inner_text("#result-sync"), ep.inner_text("#result-comment")))
        check("애플 0/3 run: all 3 report rows marked wrong", [ep.locator(f"#receipt-turn-{i}").get_attribute("data-correct") for i in (1, 2, 3)] == ["0", "0", "0"])
        check("애플 0/3 run: wrong queue has 3 turns", len(store_of(ep).get("wrong", {})) == 3, len(store_of(ep).get("wrong", {})))
        ap_tips = ep.inner_text("#receipt-tips")
        check("애플 0/3 run: 보완 포인트 lists all 3 missed turns",
              "1턴 경쟁사 차별화" in ap_tips and "2턴 핵심 사실" in ap_tips and "3턴 실전 답변" in ap_tips, ap_tips)

        # ---- 버거킹: non-profile Turn 2 순위·변동 + Turn 3 같은 카테고리 내 위치
        ep.goto(base + "/index.html?company=" + quote("버거킹"), wait_until="networkidle")
        ep.wait_for_selector("#quiz-question")
        click_choice_text(ep, burger["co_top"]["name"])
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        q2b = ep.inner_text("#quiz-question")
        t2b = ep.inner_text("#quiz-context")
        t2b_choices = choice_texts(ep)
        check("버거킹 Turn 2 (non-profile): 시장 관심도 체크 — 이번 주 순위·변동 (GenRank 실측)",
              "시장 관심도 체크" in q2b and "버거킹" in q2b and "GenRank 실측" in t2b, (q2b, t2b))
        b2 = turn2_correct(res_cat, burger, None)
        check("버거킹 Turn 2 answer = 3위 · 지난주 대비 1계단 하락", b2 == "3위 · 지난주 대비 1계단 하락" and b2 in t2b_choices, (b2, t2b_choices))
        click_choice_text(ep, b2)
        ep.wait_for_selector("#feedback-evidence")
        check("버거킹 Turn 2 reveal: 정확해요! 시장 관심도를 정확히 짚었어요 + GenRank.com + evidence (24/192회)",
              "정확해요! 시장 관심도를 정확히 짚었어요" in ep.inner_text("#feedback-title")
              and "GenRank.com" in ep.inner_text("#feedback-text") and "24/192회" in ep.inner_text("#feedback-evidence"),
              (ep.inner_text("#feedback-title"), ep.inner_text("#feedback-evidence")))
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        q3b = ep.inner_text("#quiz-question")
        check("버거킹 Turn 3 (non-profile): 면접 준비 체크 — 같은 카테고리 8곳 중 순위가 높은 회사 수",
              "면접 준비 체크" in q3b and "같은 카테고리 8곳 중" in q3b and "버거킹" in q3b, q3b)
        b3 = turn3_correct(burger, None, res_cat)
        check("버거킹 Turn 3 answer = 2곳", b3 == "2곳" and b3 in choice_texts(ep), (b3, choice_texts(ep)))
        click_choice_text(ep, b3)
        ep.wait_for_selector("#quiz-feedback:not([hidden])")
        check("버거킹 Turn 3 reveal: 정확해요 + 맘스터치(1위)·샐러디(2위) explanation",
              "정확해요! 같은 카테고리 내 위치를 정확히 짚었어요" in ep.inner_text("#feedback-title")
              and "맘스터치(1위)" in ep.inner_text("#feedback-text") and "샐러디(2위)" in ep.inner_text("#feedback-text"), ep.inner_text("#feedback-text"))
        ep.click("#btn-next")
        ep.wait_for_selector("#receipt-card")
        bk_kw = ep.locator("#receipt-keywords-list .chip").all_inner_texts()
        check("버거킹 report: 3 keywords include 맘스터치 · 외식 프랜차이즈 · 이번 주 3위",
              len(bk_kw) == 3 and "맘스터치" in bk_kw and "외식 프랜차이즈" in bk_kw and "이번 주 3위" in bk_kw, bk_kw)
        check("버거킹 report: rival memo — 실제 면접에서 자주 함께 비교되는 경쟁사는 맘스터치입니다",
              "경쟁사 차별화 메모" in ep.inner_text("#receipt-rival") and "실제 면접에서 자주 함께 비교되는 경쟁사는 맘스터치입니다" in ep.inner_text("#receipt-rival"), ep.inner_text("#receipt-rival"))

        # ---- 알파벳: profile Q1/Q4 (zero-mention surface still in data)
        ep.goto(base + "/index.html?company=alphabet", wait_until="networkidle")
        ep.wait_for_selector("#quiz-question")
        click_choice_text(ep, alphabet["co_top"]["name"])  # 애플
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        check("알파벳 Turn 2 = profile Q1 핵심 사업 질문", ep.inner_text("#quiz-question").strip() == alphabet_p["q1"]["question"])
        click_choice_text(ep, turn2_correct(org_cat, alphabet, alphabet_p))
        ep.wait_for_selector("#feedback-evidence")
        al_ev = ep.inner_text("#feedback-evidence")
        check("알파벳 Turn 2 evidence: AI 6곳 중 5곳 언급 (네이버 AI 브리핑 0회 포함) · 29/144회",
              "AI 6곳 중 5곳" in al_ev and "29/144회" in al_ev, al_ev)
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        click_choice_text(ep, turn3_correct(alphabet, alphabet_p))
        ep.click("#btn-next")
        ep.wait_for_selector("#receipt-card")
        al_kw = ep.locator("#receipt-keywords-list .chip").all_inner_texts()
        check("알파벳 report: keywords = profile keywords", al_kw == alphabet_p["keywords"][:3], al_kw)

        # ---- 샐러디: no co_top fallback + non-profile Turn 2/3
        ep.goto(base + "/index.html?company=" + quote("샐러디"), wait_until="networkidle")
        ep.wait_for_selector("#quiz-question", timeout=10000)
        check("샐러디: fallback state loads via snapshot fetch (no embedded brand)", "샐러디" in ep.inner_text("#quiz-context"))
        click_choice_text(ep, "버거킹")
        ep.wait_for_selector("#quiz-feedback:not([hidden])")
        fb1s = ep.inner_text("#feedback-title")
        fb1sx = ep.inner_text("#feedback-text")
        check("샐러디 Turn 1 fallback: honest 동반 언급 1위 기록 없음 → 순위 이웃 버거킹이에요",
              "동반 언급 1위 기록은 없" in fb1s and "순위 이웃은 ‘버거킹’이에요" in fb1s and "정확해요" in fb1s, fb1s)
        check("샐러디 Turn 1 fallback: text says 동반 언급 기록 없음(0건) + 순위 이웃 기준",
              "동반 언급 기록 없음(0건)" in fb1sx and "순위 이웃 기준 3위" in fb1sx, fb1sx)
        check("샐러디 Turn 1 fallback: GenRank link present", ep.locator("#feedback-gr-link").count() == 1)
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        q2s = ep.inner_text("#quiz-question")
        s2 = turn2_correct(res_cat, salady, None)
        check("샐러디 Turn 2 (non-profile): 시장 관심도 체크 + answer 2위 · 지난주 대비 2계단 상승",
              "시장 관심도 체크" in q2s and "샐러디" in q2s and s2 == "2위 · 지난주 대비 2계단 상승" and s2 in choice_texts(ep), (q2s, s2))
        click_choice_text(ep, s2)
        ep.wait_for_selector("#feedback-evidence")
        check("샐러디 Turn 2 reveal: 정확해요 + GenRank.com + evidence (22/192회)",
              "정확해요! 시장 관심도를 정확히 짚었어요" in ep.inner_text("#feedback-title")
              and "GenRank.com" in ep.inner_text("#feedback-text") and "22/192회" in ep.inner_text("#feedback-evidence"), ep.inner_text("#feedback-evidence"))
        ep.click("#btn-next")
        ep.wait_for_selector("#quiz-question")
        q3s = ep.inner_text("#quiz-question")
        check("샐러디 Turn 3 (non-profile): 면접 준비 체크 — 같은 카테고리 내 위치",
              "면접 준비 체크" in q3s and "샐러디" in q3s and "GenRank 실측" in ep.inner_text("#quiz-context"), (q3s, ep.inner_text("#quiz-context")))
        s3_correct = turn3_correct(salady, None, res_cat)
        check("샐러디 Turn 3 answer = 1곳", s3_correct == "1곳" and s3_correct in choice_texts(ep), (s3_correct, choice_texts(ep)))
        click_choice_text(ep, s3_correct)
        ep.wait_for_selector("#quiz-feedback:not([hidden])")
        check("샐러디 Turn 3 correct feedback: 정확해요 + 맘스터치(1위) explanation",
              "정확해요! 같은 카테고리 내 위치를 정확히 짚었어요" in ep.inner_text("#feedback-title") and "맘스터치(1위)" in ep.inner_text("#feedback-text"), ep.inner_text("#feedback-text"))
        ep.click("#btn-next")
        ep.wait_for_selector("#receipt-card")
        check("샐러디 report row 1 brief: 동반 언급 1위 기록 없음 → 순위 이웃 기준",
              "동반 언급 1위 기록 없음" in ep.inner_text("#receipt-turn-1") and "순위 이웃" in ep.inner_text("#receipt-turn-1"), ep.inner_text("#receipt-turn-1"))
        check("샐러디 report rival memo: 순위 이웃 맘스터치(1위) 기준",
              "순위 이웃은 맘스터치(1위)입니다" in ep.inner_text("#receipt-rival"), ep.inner_text("#receipt-rival"))
        check("edge flows: zero JS errors", not eerrs, eerrs)
        ectx.close()

        # =============================================================
        # C. ?challenge= duel mode
        # =============================================================
        cctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                                   permissions=["clipboard-read", "clipboard-write"])
        cp = cctx.new_page()
        cerrs: list[str] = []
        cp.on("pageerror", lambda e: cerrs.append(str(e)))
        cp.goto(base + "/index.html?challenge=sk-hynix&sync=67&turns=2", wait_until="networkidle")
        cp.wait_for_selector("#challenge-banner")
        ban = cp.inner_text("#challenge-banner")
        check("challenge link (?challenge=sk-hynix&sync=67&turns=2): banner shows 친구의 훈련 점수 67% (2/3 완료) · SK하이닉스 · 같은 회사 3분 훈련에 도전해 보세요",
              "친구의 훈련 점수" in ban and "67%" in ban and "2/3 완료" in ban and "SK하이닉스" in ban and "같은 회사 3분 훈련에 도전해 보세요" in ban, ban)
        cp.wait_for_selector("#quiz-question")
        check("challenge link auto-starts the challenged company interview",
              "SK하이닉스" in cp.inner_text("#quiz-context") and cp.inner_text("#quiz-count") == "1 / 3")
        play_interview(cp, sam["name"], turn2_correct(org_cat, sk, sk_p), turn3_correct(sk, sk_p), "correct")
        duel = cp.inner_text("#receipt-duel")
        check("challenge duel win: 친구 67% vs 나 100% — 내가 이겼어요!",
              "친구 67% vs 나 100%" in duel and "내가 이겼어요" in duel, duel)
        cp.click("#btn-challenge")
        cp.wait_for_timeout(150)
        cmsg = cp.inner_text("#result-msg")
        check("challenge re-share link updated to sync=100&turns=3",
              "challenge=sk-hynix" in cmsg and "sync=100" in cmsg and "turns=3" in cmsg, cmsg)
        cp.click("#challenge-close")
        check("challenge banner can be dismissed", cp.locator("#challenge-banner").count() == 0)

        # brand page challenge (loses)
        slug = slug_map[("orgs-companies", sk["id"])]
        cp.goto(base + f"/c/orgs-companies/{slug}/?challenge=sk-hynix&sync=100&turns=3", wait_until="networkidle")
        cp.wait_for_selector("#quiz-question")
        check("brand page challenge: banner visible + auto-start interview",
              cp.locator("#challenge-banner").count() == 1 and "100%" in cp.inner_text("#challenge-banner") and cp.inner_text("#quiz-count") == "1 / 3")
        play_interview(cp, sam["name"], turn2_correct(org_cat, sk, sk_p), turn3_correct(sk, sk_p), "wrong")
        duel2 = cp.inner_text("#receipt-duel")
        check("brand page challenge duel: 친구가 앞서요 (0/3 vs 100%)",
              "친구 100% vs 나 0%" in duel2 and "친구가 앞서요" in duel2, duel2)
        check("challenge flows: zero JS errors", not cerrs, cerrs)
        cctx.close()

        # =============================================================
        # D. 심화 50문제+ : per-brand question bank (all 144 brands) + UI flow
        # =============================================================
        dctx = browser.new_context(viewport={"width": 1280, "height": 800}, permissions=["clipboard-read", "clipboard-write"])
        dp = dctx.new_page()
        derrs: list[str] = []
        dp.on("pageerror", lambda e: derrs.append(str(e)))
        dp.on("console", lambda m: derrs.append(m.text) if m.type == "error" else None)
        bank_rows = []
        for c in snapshot["categories"]:
            dp.goto(base + f"/c/{c['key']}/index.html", wait_until="domcontentloaded")
            dp.wait_for_function("() => !!window.__abd")
            rows = dp.evaluate("""() => {
              const payload = JSON.parse(document.getElementById('abd-page-data').textContent);
              const c = payload.categories[0], profiles = payload.profiles || {};
              const out = [];
              for (const b of c.pool) {
                const prof = Object.values(profiles).find(p => p.category === c.key && p.name === b.name) || null;
                const d = window.__abd.buildDrill(c, b, prof);
                const qs = d.questions; const seen = new Set(); let dup = 0, bad = 0, profileQs = 0; const topics = {};
                const allowed = {bias:1, rival:1, compare:1, weekly:1, core:1};
                let forbidden = 0;
                for (const q of qs) {
                  if (seen.has(q.question)) dup++;
                  seen.add(q.question);
                  if (q.choices.filter(x => x.correct).length !== 1) bad++;
                  if (new Set(q.choices.map(x => x.text)).size !== q.choices.length) bad++;
                  if (!allowed[q.topic]) bad++;
                  if (!['genrank','profile'].includes(q.source)) bad++;
                  if (q.source === 'profile') profileQs++;
                  topics[q.topic] = (topics[q.topic] || 0) + 1;
                  const alltext = q.question + ' ' + q.choices.map(x => x.text).join(' ') + ' ' + (q.explain || '');
                  if (alltext.includes('blog.naver.com') || alltext.includes('더 자주 ' + '추천')) forbidden++;
                }
                out.push({name: b.name, n: qs.length, dup, bad, profileQs, forbidden, topics});
              }
              return out;
            }""")
            bank_rows.extend(rows)
        counts = [r["n"] for r in bank_rows]
        check("drill bank: evaluated all 144 brands across 18 category pages", len(bank_rows) == 144, len(bank_rows))
        check(f"drill bank: every brand has ≥50 questions (min {min(counts)}, max {max(counts)})", min(counts) >= 50 and max(counts) <= 99, sorted(counts)[:5])
        check("drill bank: zero duplicate prompts across all 144 brands", all(r["dup"] == 0 for r in bank_rows), [r for r in bank_rows if r["dup"]][:3])
        check("drill bank: exactly one correct answer + unique choice texts in every question", all(r["bad"] == 0 for r in bank_rows), [r for r in bank_rows if r["bad"]][:3])
        check("drill bank: zero forbidden copy (blog.naver / 더 자주 추천) in any question", all(r["forbidden"] == 0 for r in bank_rows))
        check("drill bank: all 5 topics present per brand (언급 지표 / 경쟁사 / 카테고리 비교 / 주간 흐름 / 면접 핵심)",
              all(len(r["topics"]) == 5 for r in bank_rows), [r["name"] for r in bank_rows if len(r["topics"]) != 5][:4])
        prof_rows = [r for r in bank_rows if r["profileQs"] > 0]
        check("drill bank: all 18 profiled companies include 공개 정보 기반 core questions",
              len(prof_rows) == 18, (len(prof_rows), [r["name"] for r in bank_rows if r["name"] in ("SK하이닉스", "애플", "Samsung Electronics", "엔비디아") and r["profileQs"] == 0]))
        sk_row = next(r for r in bank_rows if r["name"] == "SK하이닉스")
        check(f"drill bank SK하이닉스: {sk_row['n']} questions incl. 언급 지표 {sk_row['topics'].get('bias')} · 경쟁사 {sk_row['topics'].get('rival')} · 비교 {sk_row['topics'].get('compare')} · 주간 {sk_row['topics'].get('weekly')} · 핵심 {sk_row['topics'].get('core')}",
              sk_row["n"] >= 50 and sk_row["profileQs"] >= 4 and sk_row["topics"].get("bias", 0) >= 15, sk_row)

        # ---- drill UI flow (fresh context: SK하이닉스 from quiz screen)
        dp.goto(base + "/index.html?company=sk-hynix", wait_until="networkidle")
        dp.wait_for_selector("#quiz-question")
        dp.click("#btn-open-drill")
        dp.wait_for_selector("#drill-question")
        first_count = dp.inner_text("#drill-count")
        check(f"drill UI: counter 문항 1 / {sk_row['n']} (exact generated count)", first_count == f"문항 1 / {sk_row['n']}", first_count)
        check("drill UI: 5 topic chips rendered, first topic 언급 지표 active",
              dp.locator("#drill-topics .drilltopic").count() == 5 and "is-active" in dp.locator("#drill-topics .drilltopic").first.get_attribute("class")
              and dp.locator("#drill-topics .drilltopic").first.inner_text() == "언급 지표")
        check("drill UI: source badge GenRank 실측 on first 언급 지표 question",
              dp.inner_text("#drill-source-badge") == "GenRank 실측")
        check("drill UI: first question asks 언급 횟수가 더 많은 AI는? (no old framing words)",
              "언급 횟수가 더 많은 AI는?" in dp.inner_text("#drill-question") and "언급 지표" in dp.inner_text("#drill-context"),
              (dp.inner_text("#drill-question"), dp.inner_text("#drill-context")))
        check("drill UI: jump select has all questions", dp.locator("#drill-jump option").count() == sk_row["n"])
        check("drill UI: feedback locked until 10 answered (message on early click)",
              dp.locator("#btn-drill-feedback").is_visible())
        dp.click("#btn-drill-feedback")
        dp.wait_for_timeout(100)
        check("drill UI: <10 answered → 최소 10문항 message shown, no feedback view",
              "최소 10문항" in dp.inner_text("#drill-msg") and dp.locator("#drill-feedback-view").count() == 0, dp.inner_text("#drill-msg"))
        # answer 1 wrong, next; jump to 40; prev; quit-save
        answer_drill(dp, False)
        dp.wait_for_timeout(120)
        check("drill UI: wrong answer shows feedback + correct text",
              "아쉬워요" in dp.inner_text("#drill-feedback-title") and "정답은" in dp.inner_text("#drill-feedback-title"))
        dp.click("#drill-next")
        dp.wait_for_timeout(120)
        check("drill UI: after 1 answer → 문항 2 / N & progress note 1문항 완료",
              dp.inner_text("#drill-count") == f"문항 2 / {sk_row['n']}" and "1문항 완료" in dp.inner_text("#drill-progress-note"),
              (dp.inner_text("#drill-count"), dp.inner_text("#drill-progress-note")))
        dp.select_option("#drill-jump", "39")
        dp.wait_for_timeout(150)
        check("drill UI: quick jump select → 문항 40 / N", dp.inner_text("#drill-count") == f"문항 40 / {sk_row['n']}", dp.inner_text("#drill-count"))
        dp.click("#drill-prev")
        dp.wait_for_timeout(120)
        check("drill UI: prev button → 문항 39 / N", dp.inner_text("#drill-count") == f"문항 39 / {sk_row['n']}")
        # find a 공개 정보 기반 profile question via jump: iterate jump options to locate core topic
        found_profile = False
        for idx in range(sk_row["n"]):
            dp.select_option("#drill-jump", str(idx))
            dp.wait_for_timeout(30)
            if dp.inner_text("#drill-source-badge") == "공개 정보 기반":
                found_profile = True
                qtxt = dp.inner_text("#drill-question")
                check("drill UI: profile question labelled 공개 정보 기반 (면접 핵심)", "공개 정보 기반" in dp.inner_text("#drill-context") or "면접" in qtxt, qtxt)
                break
        check("drill UI: SK하이닉스 has 공개 정보 기반 questions in the bank", found_profile)
        # quit & save → back to quiz; re-enter resumes at first unanswered (문항 2)
        dp.click("#btn-drill-quit")
        dp.wait_for_selector("#quiz-view:not([hidden])")
        check("drill UI: quit returns to the company interview screen (quiz)", dp.locator("#quiz-question").count() == 1)
        dp.click("#btn-open-drill")
        dp.wait_for_selector("#drill-question")
        check("drill UI: re-entry resumes at first unanswered 문항 2 / N with saved-progress note",
              dp.inner_text("#drill-count") == f"문항 2 / {sk_row['n']}" and "저장된 진행을 이어서" in dp.inner_text("#drill-progress-note"),
              (dp.inner_text("#drill-count"), dp.inner_text("#drill-progress-note")))
        # localStorage drill answers persisted
        dst = store_of(dp).get("drills", {}).get("sk-hynix", {})
        check("drill localStorage: 1 answer saved under drills['sk-hynix'].answers", len(dst.get("answers", {})) == 1, dst.keys())

        # reload → resume via brand page drill button
        dp.reload(wait_until="networkidle")
        dp.wait_for_selector("#quiz-question")
        dp.click("#btn-open-drill")
        dp.wait_for_selector("#drill-question")
        check("drill resume after reload: still 문항 2 / N", dp.inner_text("#drill-count") == f"문항 2 / {sk_row['n']}", dp.inner_text("#drill-count"))
        # answer up to 10 total answered: currently 1 answered; answer questions 2..10 (9 more)
        for k in range(9):
            answer_drill(dp, k % 3 != 2)
            dp.click("#drill-next")
            dp.wait_for_timeout(40)
            if dp.locator("#drill-feedback-view").count():
                break
        # if the 9th answer ended on last list item? no (total ~68). We should be at 문항 11 now.
        check("drill UI: 10 answers → 문항 11 / N", dp.inner_text("#drill-count").startswith("문항 11 /"), dp.inner_text("#drill-count"))
        dp.click("#btn-drill-feedback")
        dp.wait_for_selector("#drill-feedback-view")
        fb_cov = dp.inner_text("#drill-feedback-coverage")
        check("drill feedback unlocks at 10 answers: 10 / N문항 완료 + 정답률 %",
              f"10 / {sk_row['n']}문항 완료" in fb_cov and "정답률" in fb_cov and "%" in fb_cov, fb_cov)
        check("drill feedback: big score badge matches coverage %",
              dp.inner_text("#drill-feedback-score").strip().endswith("%") and dp.inner_text("#drill-feedback-score").strip()[:-1].isdigit())
        tbars = dp.eval_on_selector_all("#drill-topic-bars .topicbar", "els => els.map(e => [e.dataset.topic, e.dataset.pct, e.innerText.replace(/\\n/g,' ')])")
        check("drill feedback: 5 topic bars (언급 지표 answered, others 미응답)",
              len(tbars) == 5 and tbars[0][0] == "bias" and tbars[0][1].isdigit() and all(t[1] == "" and "미응답" in t[2] for t in tbars[1:]), tbars)
        sw = dp.inner_text("#drill-strongest-weakest")
        check("drill feedback: strongest vs weakest area line", "가장 강한 영역:" in sw and "가장 약한 영역:" in sw, sw)
        an = dp.locator("#drill-analysis .analysisline").all_inner_texts()
        check("drill feedback: vulnerable-pattern analysis cites 언급 지표 numbers (11/24 · 5/24 · 11회 vs 5회)",
              len(an) >= 1 and "언급 지표 문항 정답률" in an[0] and "11/24" in an[0] and "5/24" in an[0] and "11회 vs 5회" in an[0], an[:1])
        preds = dp.locator("#drill-predicted .predq").all_inner_texts()
        badges = dp.locator("#drill-predicted .predq .srcbadge").all_inner_texts()
        check("drill feedback: 3 predicted interview questions with GenRank 실측 / 공개 정보 기반 badges",
              len(preds) == 3 and len(badges) == 3 and all(b.strip() in ("GenRank 실측", "공개 정보 기반") for b in badges), (preds, badges))
        check("drill feedback: predicted questions grounded in real company data",
              any("구글 AI 개요" in p and "11/24" in p for p in preds) and any("Samsung Electronics" in p and "39개" in p for p in preds), preds)
        for bid in ("#btn-drill-retry-wrong", "#btn-drill-continue", "#btn-drill-back3", "#btn-drill-copy", "#btn-drill-print"):
            check(f"drill feedback action present: {bid}", dp.locator(bid).count() == 1)
        dp.click("#btn-drill-copy")
        dp.wait_for_timeout(150)
        try:
            dclip = dp.evaluate("() => navigator.clipboard.readText()")
        except Exception:
            dclip = ""
        check("drill feedback copy: summary text includes title, topic lines, 예상 질문 3선",
              "[심화 50문제+ 최종 모의면접 피드백] SK하이닉스" in dclip and "모의면접 예상 질문 3선" in dclip and "정답률" in dclip, dclip[:180])
        # retry wrong only
        dp.click("#btn-drill-retry-wrong")
        dp.wait_for_selector("#drill-question")
        check("drill retry wrong: starts 오답 재도전 list with wrong question count",
              "오답 재도전" in dp.inner_text("#drill-count"), dp.inner_text("#drill-count"))
        wrong_n = int(re.search(r"/ (\d+)", dp.inner_text("#drill-count")).group(1))
        check("drill retry wrong: list smaller than full bank", 1 <= wrong_n < sk_row["n"], wrong_n)
        # answer the wrong one right → label becomes 정답이에요
        answer_drill(dp, True)
        dp.wait_for_timeout(120)
        check("drill retry wrong: re-answering correctly shows 정답이에요", "정답이에요" in dp.inner_text("#drill-feedback-title"))
        # back to 3-turn: finish review list? If only 1 wrong, top of wrong list is last question; click next → open feedback (since review list end)
        dp.click("#drill-next")
        dp.wait_for_timeout(200)
        if dp.locator("#drill-feedback-view").count() == 0:
            # still items left in wrong list — keep answering until feedback
            for _ in range(20):
                if dp.locator("#drill-feedback-view").count():
                    break
                if dp.locator("#drill-question").count() == 0:
                    break
                answer_drill(dp, True)
                dp.click("#drill-next")
                dp.wait_for_timeout(120)
        check("drill retry wrong: completing review lands on feedback", dp.locator("#drill-feedback-view").count() == 1)
        dp.click("#btn-drill-back3")
        dp.wait_for_selector("#quiz-view:not([hidden])")
        check("drill feedback: 3턴 실전 훈련으로 돌아가기 works", dp.locator("#quiz-question").count() == 1)
        check("drill flow: zero JS errors", not derrs, derrs)
        dctx.close()

        # =============================================================
        # E. states: unknown company, snapshot failure, storage disabled, 404, subpath, brand pages
        # =============================================================
        sctx = browser.new_context(viewport={"width": 1280, "height": 800})
        sp = sctx.new_page()
        sp.goto(base + "/index.html?company=unknown", wait_until="networkidle")
        sp.wait_for_selector("#picker-state.statepanel--error")
        txt = sp.inner_text("#picker-state")
        check("?company=unknown: error panel with 다시 시도 / 홈으로",
              "회사를 찾지 못했어요" in txt and "unknown" in txt and sp.locator("#picker-retry").count() == 1 and sp.locator("#picker-home").count() == 1, txt)
        sp.click("#picker-retry")
        sp.wait_for_timeout(300)
        check("?company=unknown: 다시 시도 keeps error panel (still unknown)", sp.locator("#picker-state.statepanel--error").count() == 1)
        # snapshot fetch failure → notice error, interview still works
        fctx = browser.new_context(viewport={"width": 1280, "height": 800})
        fp = fctx.new_page()
        fp.route("**/data/snapshot.json", lambda route: route.abort())
        fp.goto(base + "/index.html", wait_until="domcontentloaded")
        fp.wait_for_selector(".notice--error", timeout=8000)
        check("snapshot fetch failure: friendly notice (최신 스냅샷 확인 실패) with 다시 시도",
              "최신 스냅샷 확인 실패" in fp.inner_text(".notice--error") and "다시 시도" in fp.inner_text(".notice--error"), fp.inner_text(".notice--error"))
        check("v13 offline banner: .notice--offline + 오프라인 상태예요 + embedded 2026-12-20 data line + 다시 시도 / 홈으로",
              fp.locator("#offline-banner.notice--offline").count() == 1
              and "오프라인 상태예요" in fp.inner_text("#offline-banner")
              and "2026-12-20 데이터로 면접은 그대로 진행됩니다" in fp.inner_text("#offline-banner")
              and "다시 시도" in fp.inner_text("#offline-banner") and "홈으로" in fp.inner_text("#offline-banner"),
              fp.inner_text("#offline-banner"))
        # retry recovers once the network is back
        fp.unroute("**/data/snapshot.json")
        fp.click("#offline-banner .notice__action")
        fp.wait_for_timeout(500)
        check("v13 offline banner: 다시 시도 re-checks the snapshot and clears the banner", fp.locator("#offline-banner").count() == 0)
        fp.click("#tab-companies")
        fp.wait_for_timeout(150)
        fp.click('button.company-row[data-company-id="sk-hynix"]')
        fp.wait_for_selector("#quiz-question")
        check("snapshot fetch failure: interview still starts with embedded data", "SK하이닉스" in fp.inner_text("#quiz-context"))
        fctx.close()

        # ---- v13: slow-response loading skeleton (0.9s delayed snapshot server)
        skctx = browser.new_context(viewport={"width": 1280, "height": 800})
        skp = skctx.new_page()
        skp.goto(base_slow + "/index.html", wait_until="domcontentloaded")
        skp.wait_for_timeout(380)
        check("v13 slow response: visible loading skeleton #snapshot-loading with 2 .skel__bar while snapshot is in flight",
              skp.locator("#snapshot-loading").count() == 1 and skp.locator("#snapshot-loading .skel__bar").count() == 2
              and "최신 스냅샷을 확인하는 중이에요" in skp.inner_text("#snapshot-loading"), skp.locator("#snapshot-loading").count())
        skp.wait_for_timeout(1000)
        check("v13 slow response: skeleton clears automatically after the snapshot resolves", skp.locator("#snapshot-loading").count() == 0)
        skctx.close()

        # ---- v13: 8s AbortController timeout fallback (fetch hangs forever)
        tctx = browser.new_context(viewport={"width": 1280, "height": 800})
        tctx.add_init_script("""(() => {
          const orig = window.fetch;
          window.fetch = function (u, o) {
            if (String(u).indexOf('data/snapshot.json') !== -1) return new Promise(function () {});
            return orig.apply(this, arguments);
          };
        })();""")
        tp = tctx.new_page()
        tp.goto(base + "/index.html", wait_until="domcontentloaded")
        tp.wait_for_timeout(400)
        check("v13 timeout: loading skeleton visible while the hung fetch waits", tp.locator("#snapshot-loading").count() == 1)
        t0 = time.time()
        tp.wait_for_selector("#offline-banner", timeout=13000)
        elapsed = time.time() - t0
        tt = tp.inner_text("#offline-banner")
        check("v13 8s AbortController timeout: fires after ~8s with 응답이 8초 안에 오지 않았습니다 + 오프라인 상태예요 + 다시 시도",
              6.5 <= elapsed <= 10.5 and "응답이 8초 안에 오지 않았습니다" in tt and "오프라인 상태예요" in tt and "다시 시도" in tt,
              (round(elapsed, 2), tt[:160]))
        tctx.close()

        # ---- v13: seeded returning visitor → D-X · 복습할 오답 N개 · 지난 방문 대비 준비도 +X%p · streak · 오늘의 1분 복습 시작
        rctx = browser.new_context(viewport={"width": 1280, "height": 800})
        seed_store = {
            "v": 5,
            "wrong": {"seed-x": {"seedId": "seed-x", "qid": "sk-hynix", "catKey": "orgs-companies", "brandId": sk["id"],
                                  "brandName": "SK하이닉스", "turnIndex": 0, "question": "우리 회사 경쟁사, 어디라고 생각하세요?", "at": 1}},
            "prep": {"sk-hynix": {"qid": "sk-hynix", "catKey": "orgs-companies", "brandId": sk["id"], "brandName": "SK하이닉스",
                                  "savedAt": 1766400000000, "examDate": "2026-12-26", "checklist": {"core": False, "rival": False, "answer": False}}},
            "attempts": {"sk-hynix": [{"at": "2026-12-21T10:00:00.000Z", "weekStart": "2026-12-20", "rank": 1, "score": 160.1026,
                                        "syncPct": 67, "correct": 2, "total": 3, "flags": [False, True, True], "picks": []}]},
            "notes": {}, "drills": {}, "drafts": {},
            "activity": {"days": {}, "lastPct": 33, "lastAt": 1766400000000, "examDate": "2026-12-26"},
        }
        rctx.add_init_script("""(() => {
          var st = %s;
          var d = new Date(Date.now() + 9 * 3600 * 1000 - 86400000);
          var y = d.getUTCFullYear() + '-' + String(d.getUTCMonth() + 1).padStart(2, '0') + '-' + String(d.getUTCDate()).padStart(2, '0');
          st.activity.days[y] = true;
          localStorage.setItem('ai-interview-quiz:v5:store', JSON.stringify(st));
        })();""" % json.dumps(seed_store, ensure_ascii=False))
        rp = rctx.new_page()
        rp.goto(base + "/index.html", wait_until="networkidle")
        rp.wait_for_timeout(250)
        rb = rp.locator("#view-home").bounding_box()
        rtb2 = rp.locator("#tabbar").bounding_box()
        check("v13e seeded returning home: serene single screen above tab bar (bottom ≤ tabbar top)",
              rb is not None and rb["y"] + rb["height"] <= rtb2["y"] + 1, (rb, rtb2))
        check(f"v15 seeded returning home: giant {dday_text('2026-12-26')} · SK하이닉스 · 연속 훈련일 2 · 실전 답변 0회 · rival + voice CTAs",
              rp.inner_text("#hero-dday").strip() == dday_text("2026-12-26") and rp.inner_text("#hero-dday-btn").strip() == "2026년 12월 26일 면접"
              and rp.inner_text("#focus-name").strip() == "SK하이닉스" and rp.inner_text("#stat-answers").strip() == "0"
              and rp.inner_text("#stat-hit").strip() == "0%" and rp.inner_text("#stat-streak").strip() == "2"
              and rp.inner_text("#btn-rival-start").strip() == "경쟁사 맞대결 1분 압박 시작"
              and rp.inner_text("#btn-voice-start").strip() == "1분 음성 답변 시작",
              rp.inner_text("#view-home")[:300])
        rp.click("#tab-records")
        rp.wait_for_timeout(200)
        check("v13e seeded returning visitor: 내 기록 milestones (D-7 · D-3 · D-1 · 당일) present",
              rp.locator("#rec-miles .mile").count() == 4 and rp.locator("#rec-miles .mile__code").all_inner_texts() == ["D-7", "D-3", "D-1", "당일"])
        rp.click("#rec-btn-review")
        rp.wait_for_selector("#quiz-question")
        check("v13e seeded returning visitor: 내 기록 복습할 오답 1개 다시 풀기 → opens wrong-turn review (1 / 1)",
              rp.inner_text("#quiz-count") == "1 / 1" and "오답 복습" in rp.inner_text("#quiz-kicker"),
              (rp.inner_text("#quiz-count"), rp.inner_text("#quiz-kicker")))
        rctx.close()
        # localStorage disabled
        lctx = browser.new_context(viewport={"width": 1280, "height": 800})
        lctx.add_init_script("Storage.prototype.setItem = function(){ throw new Error('storage blocked'); };")
        lp = lctx.new_page()
        lp.goto(base + "/index.html", wait_until="networkidle")
        lp.wait_for_selector("#storage-state.statepanel--error")
        check("localStorage disabled: dedicated error panel + interview still works",
              "저장 기능을 쓸 수 없어요" in lp.inner_text("#storage-state") and lp.locator("#storage-retry").count() == 1)
        lp.click("#tab-companies")
        lp.wait_for_timeout(150)
        lp.click('button.company-row[data-company-id="sk-hynix"]')
        lp.wait_for_selector("#quiz-question")
        play_interview(lp, sam["name"], turn2_correct(org_cat, sk, sk_p), turn3_correct(sk, sk_p), "correct")
        check("localStorage disabled: report still computed (3 / 3 = 100%)",
              lp.inner_text("#result-sync").startswith("100%") and "3 / 3 완료" in lp.inner_text("#result-turns"), lp.inner_text("#result-sync"))
        lctx.close()
        # 404
        sp.goto(base + "/404.html", wait_until="load")
        check("404.html: message + 18 category links + home link",
              "이 회사는 목록에 없습니다" in sp.inner_text("body") and sp.locator(".cats a").count() == 18 and sp.locator("#home-link").count() == 1)
        # subpath GitHub Pages shape
        sub_reqs: list[str] = []
        sp.on("response", lambda r: sub_reqs.append(f"{r.status} {r.url}") if r.status >= 400 else None)
        sp.goto(base_sub + "/", wait_until="networkidle")
        sp.wait_for_timeout(200)
        check("subpath /ai-blind-draft/: E-ink home loads (D-day hero + 4-tab bar + 144 company rows), no 4xx",
              sp.inner_text("#hero-dday").strip() == "D-day" and sp.locator("#tabbar .tabbar__btn").count() == 4
              and sp.locator("#company-list .company-row").count() == 144 and not sub_reqs, sub_reqs[:4])
        sp.click("#tab-companies")
        sp.wait_for_timeout(150)
        sp.click('button.company-row[data-company-id="sk-hynix"]')
        sp.wait_for_selector("#quiz-question")
        check("subpath: interview starts (1턴 question)", sp.inner_text("#quiz-question") == "우리 회사 경쟁사, 어디라고 생각하세요?")
        sctx.close()

        # brand pages auto-start for 6 sampled brands (profile / generic / fallback / tie / zero)
        bctx = browser.new_context(viewport={"width": 1280, "height": 800})
        bp = bctx.new_page()
        berrs: list[str] = []
        bp.on("pageerror", lambda e: berrs.append(str(e)))
        samples = [
            ("orgs-companies", "SK하이닉스", sk),
            ("orgs-companies", "애플", apple),
            ("services-restaurant-brands", "샐러디", salady),
            ("services-restaurant-brands", "버거킹", burger),
            ("orgs-companies", "알파벳", alphabet),
            ("services-restaurant-brands", "맘스터치", brand_of(snapshot, "services-restaurant-brands", "맘스터치")),
        ]
        ok_samples = []
        for ckey, name, b in samples:
            sl = slug_map[(ckey, b["id"])]
            bp.goto(base + f"/c/{ckey}/{sl}/", wait_until="networkidle")
            bp.wait_for_selector("#quiz-question", timeout=8000)
            ctx_txt = bp.inner_text("#quiz-context")
            ok_samples.append((name, name in ctx_txt and bp.inner_text("#quiz-count") == "1 / 3", ctx_txt))
        check("6 sampled brand pages auto-start Turn 1 for their own brand", all(x[1] for x in ok_samples), [x for x in ok_samples if not x[1]])
        check("brand pages: zero JS errors", not berrs, berrs)
        # v12 SSR: brand page shows computed 경쟁사 묶임 지수 + 4주 흐름 성향
        bp0 = bctx.new_page()
        bp0.goto(base + "/c/orgs-companies/sk-hynix/", wait_until="domcontentloaded")
        bp0.wait_for_timeout(150)
        svtxt = bp0.locator("#brand-facts").text_content() or ""
        check("brand page: 경쟁사 묶임 지수 61.9% · 비교 집중형 · 39답변 ÷ 합집합 63답변 + 4주 흐름 성향 안정형",
              "경쟁사 묶임 지수" in svtxt and "61.9%" in svtxt and "비교 집중형" in svtxt
              and "39답변" in svtxt and "합집합 63답변" in svtxt and "4주 흐름 성향" in svtxt and "안정형" in svtxt, svtxt[:200])
        check("v13 brand page SSR: 포지션 매트릭스 inline SVG (#brand-position · #brand-position-svg) with brand dot + category median dot + numbers",
              bp0.locator("#brand-position #brand-position-svg").count() == 1
              and bp0.locator("#brand-position-svg .pm__brand").count() == 1
              and bp0.locator("#brand-position-svg .pm__median").count() == 1
              and "61.9%" in (bp0.get_attribute("#brand-position-svg", "aria-label") or "")
              and "10.1%" in (bp0.get_attribute("#brand-position-svg", "aria-label") or ""),
              bp0.get_attribute("#brand-position-svg", "aria-label"))
        bp0.close()
        bctx.close()

        # =============================================================
        # F. mobile 390×844
        # =============================================================
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True)
        mp = mctx.new_page()
        merrs: list[str] = []
        mp.on("pageerror", lambda e: merrs.append(str(e)))
        mp.on("console", lambda m: merrs.append(m.text) if m.type == "error" else None)
        mp.goto(base + "/index.html", wait_until="networkidle")
        mp.wait_for_timeout(200)
        assert_no_overflow(mp, "mobile home")
        # ---- v13-e mobile home: ONE serene screen with generous paper space, everything above the tab bar
        mvh = mp.locator("#view-home").bounding_box()
        mtb = mp.locator("#tabbar").bounding_box()
        check("v15 mobile home: first screen (390×844, scrollY 0) — scrollable editorial page, no horizontal overflow, both CTAs visible above the tab bar",
              mp.evaluate("document.documentElement.scrollWidth") <= 390 and mp.evaluate("window.scrollY") == 0
              and mp.evaluate("document.documentElement.scrollHeight") > 844, (mvh, mtb))
        blocks = mp.eval_on_selector_all("#view-home .statusbar, #hero-dday, #home-ledger, #focus-company, #btn-rival-start, #btn-voice-start",
                                         "els => els.map(e => { const r = e.getBoundingClientRect(); return [Math.round(r.top), Math.round(r.bottom), Math.round(r.height)]; })")
        check("v15 mobile home: status bar · giant D-day · ledger · focus block · 경쟁사 맞대결 CTA · 1분 음성 CTA all visible in the 390×844 first screen",
              len(blocks) == 6 and all(0 <= b[0] and b[1] <= 778 and b[2] > 0 for b in blocks) and blocks[1][2] >= 70, blocks)
        check("v15 mobile home: zero KPI tiles, zero 🎙 — ledger line + focus SK하이닉스 GenRank 실측 line + GenRank 원본 ↗ + two CTAs",
              mp.locator(".etile").count() == 0 and "🎙" not in mp.inner_text("#view-home")
              and " ".join(mp.inner_text("#home-ledger").split()).startswith("연속 훈련일")
              and mp.inner_text("#focus-name").strip() == "SK하이닉스"
              and "이번 주 1위 · 160.1점" in mp.inner_text("#focus-ev-text") and "61.9%" in mp.inner_text("#focus-ev-text")
              and mp.inner_text("#focus-gr").strip() == "GenRank 원본 ↗"
              and mp.inner_text("#btn-rival-start").strip() == "경쟁사 맞대결 1분 압박 시작"
              and mp.inner_text("#btn-voice-start").strip() == "1분 음성 답변 시작")
        tap_bad = mp.eval_on_selector_all(".tabbar__btn, #btn-rival-start, #btn-voice-start, #hero-dday-btn, #btn-type-start, #btn-demo-grade", "els => els.filter(e => e.offsetParent && e.getBoundingClientRect().height < 40).map(e => e.textContent.trim().slice(0,20))")
        check("v15 mobile home: primary controls ≥40/44px touch target (two CTAs 50px · tabbar 48px+)", not tap_bad, tap_bad)
        check("v13e mobile home: 4-tab bar labels 홈 / 회사 / 발견 / 내 기록 with thin SVG icons",
              [t.strip() for t in mp.locator(".tabbar__btn span").all_inner_texts()] == ["홈", "회사", "발견", "내 기록"]
              and mp.locator(".tabbar svg").count() == 4)
        # inline date picker → D-4 (mobile)
        mp.click("#hero-dday-btn")
        mp.wait_for_timeout(120)
        check("v13e mobile home: 면접일 정하기 opens a ≥48px date input",
              mp.locator("#dday-quick-date").is_visible()
              and mp.eval_on_selector("#dday-quick-date", "e => e.getBoundingClientRect().height") >= 48)
        mp.fill("#dday-quick-date", "2026-12-26")
        mp.dispatch_event("#dday-quick-date", "change")
        mp.wait_for_timeout(250)
        check(f"v14 mobile home: date → giant {dday_text('2026-12-26')} + 2026년 12월 26일 면접",
              mp.inner_text("#hero-dday").strip() == dday_text("2026-12-26") and mp.inner_text("#hero-dday-btn").strip() == "2026년 12월 26일 면접")
        # Tab 2 회사 on mobile
        mp.click("#tab-companies")
        mp.wait_for_timeout(150)
        assert_no_overflow(mp, "mobile companies tab")
        check("v13e mobile 회사 tab: 144 rows + search + 18 topic pills (scrollable strip)",
              mp.locator("#view-companies:not([hidden])").count() == 1 and mp.locator("#company-list .company-row").count() == 144
              and mp.locator("#company-search").is_visible() and mp.locator("#topic-pills .filterpill").count() == 19)
        check("v13e mobile 회사 tab: rows are ≥56px touch targets",
              mp.eval_on_selector("#company-list .company-row", "e => e.getBoundingClientRect().height") >= 56)
        # Tab 3 발견 on mobile: stacked cards (not a cramped horizontal rail) + monochrome matrix
        mp.click("#tab-discoveries")
        mp.wait_for_timeout(200)
        assert_no_overflow(mp, "mobile discoveries tab")
        rail = mp.eval_on_selector("#discoveries-rail", "e => ({sw: e.scrollWidth, cw: e.clientWidth, cards: e.querySelectorAll('.disc-card').length, cols: getComputedStyle(e).gridTemplateColumns.split(' ').length})")
        check("v13e mobile 발견 tab: 3 discovery cards stack in ONE calm column (no horizontal overflow) + CTA ≥48px + GenRank links",
              rail["cards"] == 3 and rail["sw"] <= rail["cw"] + 1 and rail["cols"] == 1
              and mp.eval_on_selector("#discoveries .disc-go", "e => e.getBoundingClientRect().height") >= 48
              and mp.locator("#discoveries a[href*='genrank.com']").count() >= 4, rail)
        check("v13e mobile 발견 tab: monochrome 2-axis Position Matrix visible with 2 dots",
              mp.locator("#discoveries-position #disc-position-svg .pm__brand").count() == 1
              and mp.locator("#discoveries-position #disc-position-svg .pm__median").count() == 1)
        # Tab 4 내 기록 on mobile
        mp.click("#tab-records")
        mp.wait_for_timeout(200)
        assert_no_overflow(mp, "mobile records tab")
        check("v13e mobile 내 기록 tab: 4 milestones in 2-col grid + ≥48px .ics / 치트시트 / PNG buttons + source note",
              mp.locator("#rec-miles .mile").count() == 4
              and mp.eval_on_selector("#rec-btn-ics", "e => e.getBoundingClientRect().height") >= 48
              and mp.eval_on_selector("#rec-btn-cheatsheet", "e => e.getBoundingClientRect().height") >= 48
              and mp.eval_on_selector("#rec-btn-png", "e => e.getBoundingClientRect().height") >= 48
              and "출처: GenRank.com" in mp.inner_text("#rec-source"))
        # back to 홈 tab → 회사 tab row starts SK하이닉스 3-turn training (v14 keeps it as the secondary path)
        mp.click("#tab-home")
        mp.wait_for_timeout(120)
        mp.click("#tab-companies")
        mp.wait_for_timeout(150)
        mp.click('button.company-row[data-company-id="sk-hynix"]')
        mp.wait_for_selector("#quiz-question")
        assert_no_overflow(mp, "mobile Turn 1")
        check("mobile Turn 1: sticky bottom progress pill visible (턴 1 / 3 + disabled mobile-next)",
              mp.locator("#mobilebar").is_visible() and "턴 1 / 3" in mp.inner_text("#mobilebar")
              and mp.locator("#mobile-next").is_disabled() and mp.locator("#mobilebar .mbdot").count() == 3,
              mp.inner_text("#mobilebar") if mp.locator("#mobilebar").count() else "no mobilebar")
        mb_h = mp.eval_on_selector("#mobile-next", "e => e.getBoundingClientRect().height")
        check("mobile mobilebar button ≥48px touch target", mb_h >= 48, mb_h)
        click_wrong_choice(mp, sam["name"])
        mp.wait_for_selector("#quiz-feedback:not([hidden])")
        assert_no_overflow(mp, "mobile Turn 1 feedback")
        check("mobile Turn 1 after answer: mobile-next enabled with 다음 턴 →",
              not mp.locator("#mobile-next").is_disabled() and "다음 턴 →" in mp.inner_text("#mobile-next"))
        mp.click("#mobile-next")
        mp.wait_for_selector("#quiz-question")
        click_choice_text(mp, turn2_correct(org_cat, sk, sk_p))
        mp.wait_for_selector("#feedback-evidence")
        assert_no_overflow(mp, "mobile Turn 2 feedback (3-cell evidence strip)")
        check("mobile Turn 2: 3-cell GenRank evidence strip visible, no bias bars",
              mp.locator("#feedback-evidence .evidence__cell").count() == 3 and "46/144회" in mp.inner_text("#feedback-evidence")
              and mp.locator("#bias-bars").count() == 0)
        mp.click("#btn-next")
        mp.wait_for_selector("#quiz-question")
        click_choice_text(mp, turn3_correct(sk, sk_p))
        mp.click("#btn-next")
        mp.wait_for_selector("#receipt-card")
        mp.wait_for_timeout(200)
        assert_no_overflow(mp, "mobile feedback report")
        check("mobile report: 면접 준비도 67% · 2 / 3 완료 · 3 turn rows · 3-cell summary · keywords",
              mp.inner_text("#result-sync").startswith("67%") and "2 / 3 완료" in mp.inner_text("#result-turns")
              and mp.locator("#receipt-turns .rturn").count() == 3 and mp.locator("#result-summary .sumcell").count() == 3
              and mp.locator("#receipt-keywords-list .chip").count() == 3)
        small = mp.eval_on_selector_all("#receipt-actions button, #receipt-actions-sub button, #btn-challenge, #btn-png", "els => els.filter(e => e.offsetParent && e.getBoundingClientRect().height < 44).map(e => e.textContent.trim())")
        check("mobile report: all action buttons ≥44px", not small, small)
        check("mobile report: 면접 패스 ticket + lock card 61.9% + 1분 답변 조립기 3-sentence draft",
              "면접 패스 · INTERVIEW PASS" in mp.inner_text("#receipt-card") and mp.inner_text("#lock-pct").strip() == "61.9%"
              and mp.locator("#answer-draft .abdraft__sent").count() == 3 and mp.locator("#answer-builder .abchip").count() == 9)
        chip_h = mp.eval_on_selector_all("#answer-builder .abchip", "els => els.map(e => e.getBoundingClientRect().height)")
        check("mobile 1분 답변 조립기 chips ≥48px touch target", len(chip_h) == 9 and min(chip_h) >= 48, chip_h)
        pm_w = mp.eval_on_selector("#position-matrix svg", "e => e.getBoundingClientRect().width")
        check("v13 mobile report: 포지션 매트릭스 SVG visible, fits 390px width with 2 dots",
              pm_w > 200 and pm_w <= 390 and mp.locator("#position-matrix svg .pm__brand").count() == 1
              and mp.locator("#position-matrix svg .pm__median").count() == 1, pm_w)
        check("v13 mobile report: D-day 4 milestones in 2-col grid + 3단계 복습 일정 한 번에 .ics ≥48px",
              mp.locator("#result-miles .mile").count() == 4
              and mp.eval_on_selector("#btn-ics-milestones", "e => e.getBoundingClientRect().height") >= 48)
        check("mobile report: sticky action pill (답변 복사 · 패스 PNG · 도전장) visible",
              mp.locator("#mobilebar").is_visible() and mp.locator("#mobile-copy-answer").count() == 1
              and mp.locator("#mobile-png").count() == 1 and mp.locator("#mobile-challenge").count() == 1,
              mp.inner_text("#mobilebar") if mp.locator("#mobilebar").count() else "no mobilebar")
        mb_btn_h = mp.eval_on_selector_all("#mobilebar .mobilebar__btn", "els => els.map(e => e.getBoundingClientRect().height)")
        check("mobile report: mobilebar buttons ≥48px", len(mb_btn_h) == 3 and min(mb_btn_h) >= 48, mb_btn_h)
        # drill on mobile: 10 answers → feedback
        mp.evaluate("() => document.querySelector('#btn-drill').scrollIntoView({block:'center'})")
        mp.wait_for_timeout(120)
        mp.click("#btn-drill")
        mp.wait_for_selector("#drill-question")
        assert_no_overflow(mp, "mobile drill question")
        for k in range(10):
            answer_drill(mp, k % 3 != 2)
            mp.click("#drill-next")
            mp.wait_for_timeout(30)
        mp.click("#btn-drill-feedback")
        mp.wait_for_selector("#drill-feedback-view")
        mp.wait_for_timeout(200)
        assert_no_overflow(mp, "mobile drill feedback")
        check("mobile drill feedback: score + 5 topic bars + analysis + 3 predicted",
              mp.locator("#drill-topic-bars .topicbar").count() == 5 and mp.locator("#drill-analysis .analysisline").count() >= 1
              and mp.locator("#drill-predicted .predq").count() == 3)
        small_d = mp.eval_on_selector_all("#drill-feedback-actions button", "els => els.filter(e => e.offsetParent && e.getBoundingClientRect().height < 44).map(e => e.textContent.trim())")
        check("mobile drill feedback: action buttons ≥44px", not small_d, small_d)
        # mobile challenge banner no overflow
        mp.goto(base + "/index.html?challenge=sk-hynix&sync=67&turns=2", wait_until="networkidle")
        mp.wait_for_selector("#quiz-question")
        assert_no_overflow(mp, "mobile challenge banner + interview")
        check("mobile: challenge banner visible", mp.locator("#challenge-banner").count() == 1 and "67%" in mp.inner_text("#challenge-banner") and "친구의 훈련 점수" in mp.inner_text("#challenge-banner"))
        check("mobile flow: zero JS errors", not merrs, merrs)
        mctx.close()

        # =============================================================
        # E. v14 — 1분 음성 압박 면접관: fake SpeechRecognition · typing fallback · error paths · GenRank link audit
        # =============================================================
        FAKE_SR_JS = """
        class FakeSR {
          constructor() { this.lang=''; this.interimResults=false; this.continuous=false; this.maxAlternatives=1; window.__sr=this; window.__srCount=(window.__srCount||0)+1; }
          start() { window.__srStarted=(window.__srStarted||0)+1; if (this.onstart) this.onstart(); }
          stop() { if (this.onend) this.onend(); }
          emit(results) { if (this.onresult) this.onresult({ resultIndex: 0, results: results }); }
          fail(code) { if (this.onerror) this.onerror({ error: code }); }
        }
        window.SpeechRecognition = FakeSR; window.webkitSpeechRecognition = FakeSR;
        """
        chijijik = brand_of(snapshot, "software-entertainment-live", "치지직")
        vctx = browser.new_context(viewport={"width": 390, "height": 844}, permissions=["clipboard-read", "clipboard-write"])
        vctx.add_init_script(FAKE_SR_JS)
        vp = vctx.new_page()
        verrs: list[str] = []
        vp.on("pageerror", lambda e: verrs.append("pageerror: " + str(e)))
        vp.on("console", lambda m: verrs.append("console: " + m.text) if m.type == "error" else None)
        vp.goto(base + "/index.html", wait_until="networkidle")
        vp.wait_for_timeout(200)

        # ---- 회사 tab: 144 voice buttons + GenRank 원본 link per row
        vp.click("#tab-companies")
        vp.wait_for_timeout(150)
        check("v15 회사 tab: every one of 144 rows has 1분 음성 button (zero 🎙) + GenRank 원본 ↗ link to that brand's gr_url",
              vp.locator("#company-list .company-voice").count() == 144 and vp.locator("#company-list .gr-mini").count() == 144
              and vp.locator("#company-list .gr-mini").first.get_attribute("href") == sk["gr_url"]
              and vp.locator("#company-list .gr-mini").first.inner_text().strip() == "GenRank 원본 ↗"
              and vp.locator("#company-list .company-voice").first.inner_text().strip() == "1분 음성"
              and "🎙" not in vp.inner_text("#view-companies"))
        vp.locator('#company-list .company-voice[data-company-id="sk-hynix"]').first.click()
        vp.wait_for_selector("#voice-view:not([hidden])")
        vp.wait_for_timeout(200)
        assert_no_overflow(vp, "mobile v14 voice session")
        check("v15 회사 tab: 1분 음성 button starts that company's 60s voice session (SK하이닉스 question · ko-KR · interim · continuous)",
              "SK하이닉스" in vp.inner_text("#voice-question") and "Samsung Electronics" in vp.inner_text("#voice-question")
              and vp.evaluate("window.__sr.lang") == "ko-KR" and vp.evaluate("window.__sr.interimResults") is True
              and vp.evaluate("window.__sr.continuous") is True and vp.inner_text("#voice-mode-tag").startswith("질문 · 음성 모드"),
              (vp.inner_text("#voice-question")[:60], vp.evaluate("window.__sr.lang")))
        # live interim → final transcript
        vp.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: 'SK하이닉스는 HBM과 ' }], { isFinal: false })
        ])""")
        vp.wait_for_timeout(100)
        inter_txt = vp.inner_text("#voice-transcript")
        check("v14 Web Speech API: interim result appears live in #voice-transcript (.vtranscript__interim) + stats update",
              "SK하이닉스는 HBM과" in inter_txt and vp.locator("#voice-transcript .vtranscript__interim").count() == 1
              and "자 ·" in vp.inner_text("#voice-stats"), inter_txt)
        vp.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: 'SK하이닉스는 HBM과 D램을 만드는 회사입니다.' }], { isFinal: true }),
            Object.assign([{ transcript: ' Samsung Electronics와' }], { isFinal: false })
        ])""")
        vp.wait_for_timeout(100)
        check("v14 Web Speech API: final result committed (.vtranscript__final) + interim tail kept apart",
              "SK하이닉스는 HBM과 D램을 만드는 회사입니다." in vp.inner_text("#voice-transcript .vtranscript__final")
              and "Samsung Electronics와" in vp.inner_text("#voice-transcript .vtranscript__interim"),
              vp.inner_text("#voice-transcript"))
        # stop early with the spoken transcript → report uses the voice text
        vp.evaluate("window.__abd.voice.state.startedAt -= 12000")
        vp.click("#voice-stop")
        vp.wait_for_selector("#vreport-view:not([hidden])")
        vp.wait_for_timeout(200)
        assert_no_overflow(vp, "mobile v14 voice report")
        check("v14 voice report: uses the speech transcript (회사명 ✓ · 경쟁사 ✓ · 지표 ✗) + label 음성 답변 + follow-up targets missing 지표",
              "음성 답변" in vp.inner_text("#vf-meta") and vp.locator("#vf-kw-list .kw[data-kw='company'].is-hit").count() == 1
              and vp.locator("#vf-kw-list .kw[data-kw='rival'].is-hit").count() == 1 and vp.locator("#vf-kw-list .kw[data-kw='metric'].is-miss").count() == 1
              and "1위 · 160.1점" in vp.inner_text("#vf-followup-q"))
        # ---- follow-up session → not-allowed → mic-denied fallback → mic retry → network fallback → empty guard
        follow_q = vp.inner_text("#vf-followup-q")
        vp.click("#vf-btn-followup")
        vp.wait_for_selector("#voice-view:not([hidden])")
        vp.wait_for_timeout(150)
        check("v14 꼬리질문 바로 연습: next session carries the report's follow-up prompt + 꼬리질문 tag",
              vp.inner_text("#voice-question") == follow_q and "꼬리질문" in vp.inner_text("#voice-mode-tag"))
        cnt_a = float(vp.inner_text("#voice-count"))
        vp.evaluate("window.__sr.fail('not-allowed')")
        vp.wait_for_timeout(250)
        cnt_b = float(vp.inner_text("#voice-count"))
        check("v14 mic denied (not-allowed): clear Korean instruction + same-timer 타이핑 60초 모드 auto-switch + #voice-error-mic",
              vp.get_attribute("#voice-error", "data-code") == "mic-denied" and "마이크 권한이 거부됐어요" in vp.inner_text("#voice-error")
              and "타이핑 60초 모드" in vp.inner_text("#voice-mode-tag") and vp.locator("#voice-textarea").is_visible()
              and vp.locator("#voice-error-mic").count() == 1 and cnt_b < cnt_a and "초 남음" in vp.inner_text("#voice-stats"),
              (vp.inner_text("#voice-error")[:100], cnt_a, cnt_b))
        vp.click("#voice-error-mic")
        vp.wait_for_timeout(300)
        check("v14 마이크 다시 켜기: returns to 음성 모드 with the SAME running timer (no reset)",
              "음성 모드" in vp.inner_text("#voice-mode-tag") and not vp.locator("#voice-textarea").is_visible()
              and float(vp.inner_text("#voice-count")) < cnt_b)
        vp.evaluate("window.__sr.fail('network')")
        vp.wait_for_timeout(200)
        check("v14 network error: auto-switch to 타이핑 60초 모드 with 안내 (음성 인식 서버에 연결하지 못했어요)",
              vp.get_attribute("#voice-error", "data-code") == "network" and "음성 인식 서버에 연결하지 못했어요" in vp.inner_text("#voice-error")
              and "타이핑 60초 모드" in vp.inner_text("#voice-mode-tag") and vp.locator("#voice-textarea").is_visible())
        vp.click("#voice-stop")
        vp.wait_for_timeout(120)
        check("v14 empty answer: 즉시 채점 guard shows 아직 답변이 비어 있어요 and keeps the session on #voice-view",
              vp.get_attribute("#voice-error", "data-code") == "empty" and "아직 답변이 비어 있어요" in vp.inner_text("#voice-error")
              and vp.locator("#voice-view").is_visible())
        vp.click("#voice-back")
        vp.wait_for_timeout(200)
        check("v14 voice-back returns to the tab you came from (회사 tab)",
              vp.locator("#view-companies:not([hidden])").count() == 1 and vp.locator("#tabbar").is_visible())
        vp.click("#tab-home")
        vp.wait_for_timeout(150)

        # ---- no-speech path → switch button → typing 60s mode → same timer & scorer
        vp.click("#btn-voice-start")
        vp.wait_for_selector("#voice-view:not([hidden])")
        vp.wait_for_timeout(150)
        vp.evaluate("window.__sr.fail('no-speech')")
        vp.wait_for_timeout(150)
        check("v14 no-speech: keeps 음성 모드 and shows guidance + '타이핑 60초 모드로 전환' button",
              vp.get_attribute("#voice-error", "data-code") == "no-speech" and "아직 말소리가 잡히지 않았어요" in vp.inner_text("#voice-error")
              and "음성 모드" in vp.inner_text("#voice-mode-tag") and vp.locator("#voice-error-switch").count() == 1)
        vp.click("#voice-error-switch")
        vp.wait_for_timeout(150)
        check("v14 no-speech → button switches to 타이핑 60초 모드 with textarea visible",
              "타이핑 60초 모드" in vp.inner_text("#voice-mode-tag") and vp.locator("#voice-textarea").is_visible())
        vp.fill("#voice-textarea", "SK하이닉스는 D램 HBM 반도체 회사이고, 1위 160.1점이며 Samsung Electronics와 묶임 61.9%입니다. 반도체 공정 이해로 기여하겠습니다.")
        vp.evaluate("window.__abd.voice.state.startedAt -= 18000")
        vp.click("#voice-stop")
        vp.wait_for_selector("#vreport-view:not([hidden])")
        vp.wait_for_timeout(200)
        check("v14 typing fallback: same timer & same scorer → 4/4 keyword hits · 타이핑 답변 label · 0 fillers · 0 clichés",
              vp.locator("#vf-kw-list .kw.is-hit").count() == 4 and "타이핑 답변" in vp.inner_text("#vf-meta")
              and "0회" in vp.inner_text(".vhabit--filler") and "0개" in vp.inner_text(".vhabit--cliche"),
              (vp.inner_text("#vf-kw-list"), vp.inner_text(".vhabit--filler")))
        vp.click("#vf-btn-home")
        vp.wait_for_selector("#view-home:not([hidden])")
        vp.wait_for_timeout(150)

        # ---- 발견 tab: 이 수치로 1분 답변 연습하기 → 치지직 voice session
        vp.click("#tab-discoveries")
        vp.wait_for_timeout(200)
        check("v15 발견 tab: 4× 이 수치로 1분 답변 연습하기 (zero 🎙) + matrix GenRank 실측 line with GenRank 원본 ↗ (focus company gr_url)",
              vp.locator("#view-discoveries .disc-voice-link").count() == 4
              and vp.get_attribute("#disc-pm-link", "href") == sk["gr_url"]
              and "이번 주 1위 · 160.1점" in vp.inner_text("#disc-pos-ev") and "GenRank 원본 ↗" == vp.inner_text("#disc-pm-link").strip())
        vp.locator("#discoveries .disc-voice-link").first.click()
        vp.wait_for_selector("#voice-view:not([hidden])")
        vp.wait_for_timeout(200)
        check("v14 발견 tab: 이 수치로 1분 답변 연습하기 → 치지직 60초 voice session with its GenRank 실측 data + GenRank 원본 ↗ (치지직 gr_url)",
              "치지직" in vp.inner_text("#voice-question") and "SOOP" in vp.inner_text("#voice-question")
              and "82.5%" in vp.inner_text("#voice-data") and vp.get_attribute("#voice-gr-link", "href") == chijijik["gr_url"],
              (vp.inner_text("#voice-question")[:70], vp.get_attribute("#voice-gr-link", "href")))
        vp.click("#voice-back")
        vp.wait_for_timeout(200)
        vp.click("#tab-home")
        vp.wait_for_timeout(150)

        # ---- 내 기록 tab: voice attempts log + GenRank link + 🎙 다시 시작 (focus now 치지직)
        vp.click("#tab-records")
        vp.wait_for_timeout(200)
        assert_no_overflow(vp, "mobile v14 records tab")
        vlog_txt = vp.inner_text("#rec-voice-log")
        check("v14 내 기록: voice log lists attempts (score 점 · 키워드 N/4 · 말 빠르기 자/분 · 군더더기 · 빈말) + #rec-gr-link GenRank 원본 ↗ + #rec-btn-voice",
              vp.locator("#rec-voice-log .rec-vrow").count() >= 2 and "점" in vlog_txt and "키워드" in vlog_txt and "자/분" in vlog_txt
              and vp.get_attribute("#rec-gr-link", "href") == chijijik["gr_url"] and vp.locator("#rec-btn-voice").is_visible(),
              vlog_txt[:200])
        vp.click("#rec-btn-voice")
        vp.wait_for_selector("#voice-view:not([hidden])")
        vp.wait_for_timeout(150)
        check("v15 내 기록: 1분 음성 답변 시작 resumes with the current focus company (치지직)",
              "치지직" in vp.inner_text("#voice-question"), vp.inner_text("#voice-question")[:60])
        vp.click("#voice-back")
        vp.wait_for_timeout(150)
        check("v14 v14 flow: zero JS errors (fake SpeechRecognition · typing fallback · report)", not verrs, verrs)
        vctx.close()

        # ---- unsupported browser (no SpeechRecognition at all) → automatic typing 60s mode + same timer & scorer
        uctx = browser.new_context(viewport={"width": 390, "height": 844})
        uctx.add_init_script("delete window.SpeechRecognition; window.SpeechRecognition = undefined; window.webkitSpeechRecognition = undefined;")
        up = uctx.new_page()
        uerrs: list[str] = []
        up.on("pageerror", lambda e: uerrs.append(str(e)))
        up.goto(base + "/index.html", wait_until="networkidle")
        up.wait_for_timeout(200)
        up.click("#btn-voice-start")
        up.wait_for_selector("#voice-view:not([hidden])")
        up.wait_for_timeout(250)
        uc0 = float(up.inner_text("#voice-count"))
        up.wait_for_timeout(350)
        uc1 = float(up.inner_text("#voice-count"))
        check("v14 unsupported browser: instant 타이핑 60초 모드 + 안내 + textarea visible + timer still running",
              up.get_attribute("#voice-error", "data-code") == "unsupported"
              and "이 브라우저는 음성 인식(Web Speech API)을 지원하지 않아요" in up.inner_text("#voice-error")
              and "타이핑 60초 모드" in up.inner_text("#voice-mode-tag") and up.locator("#voice-textarea").is_visible()
              and uc1 < uc0, (uc0, uc1, up.inner_text("#voice-error")[:80]))
        up.click("#voice-sample")
        up.wait_for_selector("#vreport-view:not([hidden])")
        up.wait_for_timeout(200)
        check("v14 unsupported browser: 1-click 예시 답변 넣어 보기 still grades (same scorer · 70–80 · 3/4 hits)",
              70 <= int(up.inner_text("#vf-score").strip()) <= 80 and up.locator("#vf-kw-list .kw.is-hit").count() == 3
              and up.locator("#vf-kw-list .kw.is-miss").count() == 1 and not uerrs, uerrs)
        uctx.close()

        # ---- v14 static: 163 pages · zero API key prefix · CI-safe verify when downloads/ absent
        index_pages = list(DIST.rglob("index.html"))
        check("v14 static build: 163 HTML pages (home 1 + topics 18 + brands 144)", len(index_pages) == 163, len(index_pages))
        key_prefix = "gr" + "k_"
        key_hits = []
        for f in list(DIST.rglob("*")) + [ROOT / "src" / "app.js", ROOT / "data" / "snapshot.json"]:
            if f.is_file() and f.suffix.lower() in (".html", ".js", ".css", ".json", ".xml", ".txt"):
                try:
                    if key_prefix in f.read_text(encoding="utf-8", errors="ignore"):
                        key_hits.append(str(f))
                except Exception:
                    pass
        check("v14 zero API key prefix exposure across dist/ + src/app.js + data/snapshot.json", not key_hits, key_hits[:3])
        app_js_src = (ROOT / "src" / "app.js").read_text(encoding="utf-8")
        vsrc = (ROOT / "scripts" / "verify_site.py").read_text(encoding="utf-8")
        check("v14 CI-safe: verify_site skips downloads/ checks when absent + zero new GenRank API calls in app.js",
              "if DOWNLOADS.is_dir():" in vsrc and "downloads/" not in app_js_src
              and "api.genrank.com" not in app_js_src and "/api/v2/" not in app_js_src)

        # =============================================================
        # H. v15 — 경쟁사 맞대결 1분 압박 모드 · 실측 발견 3건 · 오류 대체 입력 · 약점 질문
        # =============================================================
        spo = brand_of(snapshot, "services-fitness-gyms", "스포애니")
        kt = brand_of(snapshot, "services-telecom-mobile", "KT")
        lgu = brand_of(snapshot, "services-telecom-mobile", "LG유플러스")
        comp = brand_of(snapshot, "places-cafes", "컴포즈커피")
        cats_gr = {c["key"]: c["gr_url"] for c in snapshot["categories"]}
        xctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR",
                                   permissions=["clipboard-read", "clipboard-write"])
        xctx.add_init_script(FAKE_SR_JS)
        xp = xctx.new_page()
        xerrs: list[str] = []
        xp.on("pageerror", lambda e: xerrs.append("pageerror: " + str(e)))
        xp.on("console", lambda m: xerrs.append("console: " + m.text) if m.type == "error" else None)
        xp.goto(base + "/index.html", wait_until="networkidle")
        xp.wait_for_timeout(250)

        # ---- findings visible on home (no tab click) ----
        m1 = xp.locator("#finding-model_gap")
        m2 = xp.locator("#finding-co_lock")
        m3 = xp.locator("#finding-topic_gap")
        check("v15 home findings: #home-findings visible on load (not a hidden tab) — 3 facts with 2/2/3 = 7 GenRank 원본 ↗ links to the exact brand/category pages",
              xp.locator("#home-findings").is_visible() and xp.locator(".efind-item").count() == 3
              and m1.locator(".gr-link").count() == 2 and m2.locator(".gr-link").count() == 2 and m3.locator(".gr-link").count() == 3
              and m1.locator(".gr-link").first.get_attribute("href") == spo["gr_url"]
              and m1.locator(".gr-link").nth(1).get_attribute("href") == cats_gr["services-fitness-gyms"]
              and m2.locator(".gr-link").first.get_attribute("href") == kt["gr_url"]
              and m2.locator(".gr-link").nth(1).get_attribute("href") == lgu["gr_url"]
              and m3.locator(".gr-link").first.get_attribute("href") == comp["gr_url"]
              and m3.locator(".gr-link").nth(1).get_attribute("href") == cats_gr["places-cafes"]
              and m3.locator(".gr-link").nth(2).get_attribute("href") == cats_gr["products-food-coffee"],
              (m1.inner_text()[:120], m2.inner_text()[:120], m3.inner_text()[:120]))
        f1 = " ".join(m1.inner_text().split())
        f2 = " ".join(m2.inner_text().split())
        f3 = " ".join(m3.inner_text().split())
        check("v15 home findings: exact real numbers & formulas — 스포애니 68.8%p (Gemini 24/32 75.0% − 네이버 AI탭 2/32 6.2%, 5곳 1위, 네이버 AI탭 4위) · KT/LG유플러스 100.0% (103 ÷ 103 (103+103−103), 중앙값 94.7% +5.3%p) · 컴포즈커피 4.4배 (194.1 ÷ 44.4, 1위↔7위 6계단)",
              all(x in f1 for x in ("68.8%p", "Gemini 24/32 (75.0%)", "네이버 AI탭 2/32 (6.2%)", "5곳에서 1위", "4위(6.2%)", "헬스장 1위"))
              and all(x in f2 for x in ("100.0%", "함께 언급 103 ÷ 합집합 103 (103 + 103 − 103)", "중앙값 94.7% 대비 +5.3%p", "단독으로 나오지 않았습니다"))
              and all(x in f3 for x in ("4.4배", "194.1점 ÷ 44.4점", "순위 차 1위 ↔ 7위 = 6계단", "카페 및 베이커리", "커피")), (f1, f2, f3))

        # ---- rival briefing ----
        xp.click("#btn-rival-start")
        xp.wait_for_selector("#rival-view:not([hidden])")
        xp.wait_for_timeout(250)
        check("v15 rival briefing: question = SK하이닉스 지원자님, Samsung Electronics 말고 꼭 SK하이닉스여야 하는 이유를 60초 안에 말씀해 보세요. + 실측 data line + GenRank 원본 ↗",
              xp.inner_text("#rival-question").strip() == "SK하이닉스 지원자님, Samsung Electronics 말고 꼭 SK하이닉스여야 하는 이유를 60초 안에 말씀해 보세요."
              and "이번 주 기업 1위 · 160.1점 · ‘Samsung Electronics’와 함께 언급 39답변(묶임 61.9%) · 최근 4주 +3.4% 안정형" in xp.inner_text("#rival-data")
              and xp.get_attribute("#rival-gr-link", "href") == sk["gr_url"]
              and xp.inner_text("#rival-mode-tag").strip() == "경쟁사 맞대결 · Samsung Electronics"
              and "왜 거기 말고 우리죠?" in xp.inner_text("#rival-view"),
              xp.inner_text("#rival-question"))
        rows_txt = {}
        for rk in ("index", "momentum", "top_model", "solo", "shared", "total"):
            rows_txt[rk] = " ".join(xp.inner_text(f'#rival-table tbody tr[data-row="{rk}"]').split())
        check("v15 rival table: 6 real comparison rows with winner marks — index 1위 160.1점(우리 우위) vs 3위 127.1점 / momentum 안정형 +3.4% vs 급상승형 +35.1%(경쟁사 우위) / top_model 구글 AI 개요 11/24 45.8% vs 13/24 54.2%",
              xp.locator("#rival-table tbody tr").count() == 6
              and "1위 · 160.1점" in rows_txt["index"] and "3위 · 127.1점" in rows_txt["index"] and "우리 우위" in rows_txt["index"]
              and "안정형 +3.4%" in rows_txt["momentum"] and "급상승형 +35.1%" in rows_txt["momentum"] and "경쟁사 우위" in rows_txt["momentum"]
              and "구글 AI 개요 11/24 (45.8%)" in rows_txt["top_model"] and "구글 AI 개요 13/24 (54.2%)" in rows_txt["top_model"] and "경쟁사 우위" in rows_txt["top_model"],
              rows_txt)
        check("v15 rival table: solo 11답변 단독 vs 13답변 단독 (경쟁사 우위) · shared 39/63답변 61.9% (공통) · total 46/144 31.9% vs 48/144 33.3% · each row has its own GenRank 원본 ↗ (6 + 2 header = 8)",
              "11답변 단독" in rows_txt["solo"] and "13답변 단독" in rows_txt["solo"] and "경쟁사 우위" in rows_txt["solo"]
              and "39/63답변 · 61.9%" in rows_txt["shared"] and "공통" in rows_txt["shared"]
              and "46/144 (31.9%)" in rows_txt["total"] and "48/144 (33.3%)" in rows_txt["total"]
              and xp.locator("#rival-table tbody tr .rcmp__link").count() == 6
              and xp.locator("#rival-table thead .rcmp__link").count() == 2
              and xp.locator("#rival-table tbody tr .rcmp__link").first.get_attribute("href") == sk["gr_url"]
              and xp.get_attribute("#rival-table tbody tr[data-row='shared'] .rcmp__link", "href") == sam["gr_url"]
              and "묶임 지수 61.9% = 함께 언급 39 ÷ 합집합 63 (50 + 52 − 39)" in " ".join(xp.inner_text("#rival-table-host").split()),
              rows_txt)
        check("v15 rival briefing: actions 60초 말하기 시작 (primary) · 타이핑으로 답하기 · 예시 답변으로 채점 미리보기; no horizontal overflow on desktop",
              xp.inner_text("#rival-start-voice").strip() == "60초 말하기 시작"
              and xp.inner_text("#rival-start-type").strip() == "타이핑으로 답하기"
              and xp.inner_text("#rival-demo").strip() == "예시 답변으로 채점 미리보기"
              and xp.evaluate("document.documentElement.scrollWidth") <= 1280
              and "🎙" not in xp.inner_text("#rival-view"))

        # ---- rival demo → report 90 · 맞대결 압승 ----
        xp.click("#rival-demo")
        xp.wait_for_selector("#rival-report-view:not([hidden])")
        xp.wait_for_timeout(300)
        check("v15 rival demo: 90점 · 맞대결 압승 · 첫 시도 · SK하이닉스 vs Samsung Electronics · 음성/예시 label",
              xp.inner_text("#rf-title").strip() == "SK하이닉스 vs Samsung Electronics"
              and xp.inner_text("#rf-score").strip() == "90" and xp.inner_text("#rf-verdict").strip() == "맞대결 압승"
              and "첫 시도" in xp.inner_text("#rf-delta") and "예시 답변" in xp.inner_text("#rf-meta"),
              (xp.inner_text("#rf-score"), xp.inner_text("#rf-verdict"), xp.inner_text("#rf-delta")))
        check("v15 rival report: 5/5 내 회사 고유 실측 키워드 적중 (회사명 8 · 순위·점수 12 · 4주 흐름 10 · 강세 모델 10 · 단독 언급·묶임 15) each with 실측 evidence + GenRank 원본 ↗; 뻔한 답변 0개",
              xp.locator("#rf-kw-list .kw").count() == 5 and xp.locator("#rf-kw-list .kw.is-hit").count() == 5
              and xp.locator("#rf-kw-list .kw.is-miss").count() == 0
              and all(x in xp.inner_text("#rf-kw-list") for x in ("회사명 · 8점", "순위·점수 · 12점", "4주 흐름 · 10점", "강세 모델 · 10점", "단독 언급·묶임 · 15점"))
              and all(x in xp.inner_text("#rf-kw-list") for x in ("SK하이닉스", "1위 · 160.1점", "안정형 +3.4%", "구글 AI 개요 11/24 (45.8%)", "단독 11답변 · 묶임 61.9%"))
              and xp.locator("#rf-kw-list .kw .kw__link").count() == 5
              and xp.locator("#rf-kw-list .kw .kw__link").first.get_attribute("href") == sk["gr_url"]
              and "뻔한 답변 0개" in xp.inner_text("#rf-generic-body"))
        check("v15 rival report: follow-up question + 3-sentence differentiation draft + next actions (retry primary / voice / weak / copy / home) + source GenRank 원본 ↗",
              "한 가지만 더 말해 보세요" in xp.inner_text("#rf-followup-q")
              and xp.locator("#rf-draft-list li").count() == 3
              and "Samsung Electronics" in xp.inner_text("#rf-draft-list") and "SK하이닉스" in xp.inner_text("#rf-draft-list")
              and all(xp.locator(sel).is_visible() for sel in ("#rf-btn-retry", "#rf-btn-voice", "#rf-btn-weak", "#rf-btn-copy", "#rf-btn-home"))
              and xp.inner_text("#rf-btn-retry").strip() == "같은 맞대결 60초 다시 도전"
              and xp.get_attribute("#rf-src-gr", "href") == sk["gr_url"])
        rv_store = xp.evaluate(f"() => JSON.parse(localStorage.getItem('{STORE_KEY}')).rival")
        check("v15 localStorage: demo rival attempt stored in rival.attempts (score 90 · hits 5 · ownEvidenceHits 4 · mode demo) and rival.weak stays empty",
              len(rv_store["attempts"]) == 1 and rv_store["attempts"][0]["score"] == 90 and rv_store["attempts"][0]["hits"] == 5
              and rv_store["attempts"][0]["ownEvidenceHits"] == 4 and rv_store["attempts"][0]["mode"] == "demo"
              and rv_store["attempts"][0]["rivalName"] == "Samsung Electronics" and len(rv_store["weak"]) == 0, rv_store)

        # ---- retry → rival voice session with live transcript ----
        xp.click("#rf-btn-retry")
        xp.wait_for_selector("#voice-view:not([hidden])")
        xp.wait_for_timeout(300)
        check("v15 rival voice session: tag 맞대결 · 음성 모드 · 60초 + eyebrow 경쟁사 맞대결 질문 + same rival question + facts line (5 real numbers)",
              xp.inner_text("#voice-mode-tag").strip().startswith("맞대결 · 음성 모드 · 60초")
              and xp.inner_text("#voice-eyebrow-label").strip() == "경쟁사 맞대결 질문"
              and xp.inner_text("#voice-question").strip() == "SK하이닉스 지원자님, Samsung Electronics 말고 꼭 SK하이닉스여야 하는 이유를 60초 안에 말씀해 보세요."
              and xp.locator("#voice-rival-facts").is_visible()
              and all(x in xp.inner_text("#voice-rival-facts") for x in ("1위 · 160.1점", "최근 4주 +3.4% 안정형", "구글 AI 개요 11/24 (45.8%)", "단독 11답변 (묶임 39/63답변 · 61.9%)")),
              xp.inner_text("#voice-rival-facts"))
        xp.evaluate("""() => window.__sr.emit([
            Object.assign([{ transcript: '저는 업계 1위 기업 SK하이닉스를 선택했습니다. 이번 주 1위이고 160.1점입니다. ' }], { isFinal: true }),
            Object.assign([{ transcript: '구글 AI 개요에서 11/24, 45.8%로 언급됐고 단독 언급도 11답변입니다. ' }], { isFinal: true }),
            Object.assign([{ transcript: '삼성전자 말고 SK하이닉스여야 하는 이유는 이 수치 때문이고, 복지가 좋은 회사라고 생각합니다. 그래서 지원했습니다.' }], { isFinal: true })
        ])""")
        xp.wait_for_timeout(120)
        xp.evaluate("window.__abd.voice.skip(33)")
        xp.wait_for_timeout(120)
        xp.click("#voice-stop")
        xp.wait_for_selector("#rival-report-view:not([hidden])")
        xp.wait_for_timeout(300)
        gen_txt = " ".join(xp.inner_text("#rf-generic-body").split())
        check("v15 rival voice answer: 75점 · 차별화 통함 · 4/5 hits (4주 흐름 miss) · 뻔한 답변 3개(업계 1위·복지가 좋다·좋은 회사) −15점 · delta −15 (90 → 75)",
              xp.inner_text("#rf-score").strip() == "75" and xp.inner_text("#rf-verdict").strip() == "차별화 통함"
              and xp.locator("#rf-kw-list .kw.is-hit").count() == 4 and xp.locator("#rf-kw-list .kw.is-miss").count() == 1
              and "4주 흐름" in xp.locator("#rf-kw-list .kw.is-miss").inner_text()
              and all(x in gen_txt for x in ("업계 1위", "복지가 좋다", "좋은 회사", "뻔한 답변 감점 −15점"))
              and "이전 시도 대비 -15점 (90 → 75)" in xp.inner_text("#rf-delta")
              and "최근 4주" in xp.inner_text("#rf-followup-q"),
              (xp.inner_text("#rf-score"), xp.inner_text("#rf-verdict"), xp.inner_text("#rf-delta"), gen_txt[:120]))
        rv_store2 = xp.evaluate(f"() => JSON.parse(localStorage.getItem('{STORE_KEY}')).rival")
        check("v15 localStorage: voice rival attempt appended (attempts=2, newest 75 first, mode voice, sec 27) · weak stays 0 (75 ≥ 70, evidence ≥ 2, contrast)",
              len(rv_store2["attempts"]) == 2 and rv_store2["attempts"][0]["score"] == 75 and rv_store2["attempts"][0]["mode"] == "voice"
              and rv_store2["attempts"][0]["sec"] == 27 and len(rv_store2["weak"]) == 0, rv_store2)

        # ---- copy draft ----
        xp.click("#rf-btn-copy")
        xp.wait_for_timeout(200)
        clip = xp.evaluate("() => navigator.clipboard.readText()")
        check("v15 rival report: 차별화 초안 복사 puts the 3-sentence draft on the clipboard + #rf-msg confirmation",
              "SK하이닉스" in clip and "Samsung Electronics" in clip and "실측" in clip or ("SK하이닉스" in clip and "차별화" in clip)
              and "복사했어요" in xp.inner_text("#rf-msg"), clip[:120])

        # ---- low answer → weak question saved → home log ----
        xp.click("#rf-btn-retry")
        xp.wait_for_selector("#voice-view:not([hidden])")
        xp.wait_for_timeout(250)
        xp.evaluate("window.__abd.voice.toType('user')")
        xp.wait_for_timeout(150)
        xp.fill("#voice-textarea", "저는 SK하이닉스를 선택했습니다. 복지가 좋은 회사라고 생각합니다.")
        xp.wait_for_timeout(120)
        xp.click("#voice-stop")
        xp.wait_for_selector("#rival-report-view:not([hidden])")
        xp.wait_for_timeout(250)
        low_score = int(xp.inner_text("#rf-score").strip())
        low_store = xp.evaluate(f"() => JSON.parse(localStorage.getItem('{STORE_KEY}')).rival")
        check("v15 weak question: a low rival answer (cliché + missing evidence) is auto-saved to rival.weak with lastScore/bestScore/missing",
              low_score < 70 and len(low_store["weak"]) == 1
              and low_store["weak"][0]["brandName"] == "SK하이닉스" and low_store["weak"][0]["rivalName"] == "Samsung Electronics"
              and low_store["weak"][0]["lastScore"] == low_score and low_store["weak"][0]["bestScore"] == low_score
              and len(low_store["weak"][0]["missing"]) >= 1, (low_score, low_store["weak"]))
        xp.click("#rf-btn-weak")
        xp.wait_for_timeout(150)
        check("v15 weak question: #rf-btn-weak reports it is already saved in the weak list", "이미 약점 질문에 저장" in xp.inner_text("#rf-msg"), xp.inner_text("#rf-msg"))
        xp.click("#rf-btn-home")
        xp.wait_for_selector("#view-home:not([hidden])")
        xp.wait_for_timeout(250)
        log_txt = xp.inner_text("#rival-log-summary")
        check("v15 home rival log: 맞대결 연습 3회 · 최고 90점 · 약점 질문 1개 · 기록한 날 1일 + 1 weak row (SK하이닉스 vs Samsung Electronics · 이 질문 다시 도전 →)",
              "맞대결 연습 3회" in log_txt and "최고 90점" in log_txt and "약점 질문 1개" in log_txt and "기록한 날 1일" in log_txt
              and xp.locator("#rival-weak-list .rweak").count() == 1
              and "SK하이닉스 vs Samsung Electronics" in xp.inner_text("#rival-weak-list .rweak")
              and "이 질문 다시 도전" in xp.inner_text("#rival-weak-list .rweak__btn"), log_txt)
        xp.click("#rival-weak-list .rweak__btn")
        xp.wait_for_selector("#rival-view:not([hidden])")
        xp.wait_for_timeout(200)
        check("v15 weak question retry: 이 질문 다시 도전 → opens the same rival briefing (SK하이닉스 question) in rival view",
              "SK하이닉스 지원자님, Samsung Electronics 말고" in xp.inner_text("#rival-question")
              and xp.locator("#rival-table tbody tr").count() == 6)

        # ---- no-lock fallback rival (unit via exposed __abd.rival) ----
        fb = xp.evaluate(r"""() => {
          function mk(id, name, ms, rank, score) {
            return { id: id, name: name, rank: rank, score: score, mentions_total: ms[0] + ms[1], trials_total: 48,
              gr_url: 'https://www.genrank.com/ko-kr/e/' + id, co_top: null, ai_surfaces: 2, ai_surfaces_total: 2,
              top_surface: { model_id: 'm1', label: 'Model1', mentions: ms[0], trials: 24 },
              momentum: { label: '안정형', change_pct: 1.0, range_pct: 2.0 },
              surfaces: [{ model_id: 'm1', label: 'Model1', mentions: ms[0], trials: 24 }, { model_id: 'm2', label: 'Model2', mentions: ms[1], trials: 24 }] };
          }
          const cat = { key: 'x', name: '테스트', gr_url: 'https://www.genrank.com/ko-kr/c/x', pool: [mk('a', 'Alpha', [12, 12], 1, 100), mk('b', 'Beta', [11, 11], 2, 90), mk('c', 'Gamma', [2, 2], 3, 20)] };
          const rv = window.__abd.rival.forBrand(cat, cat.pool[0]);
          const rows = window.__abd.rival.rows(cat, cat.pool[0]);
          const q = window.__abd.rival.question(cat, cat.pool[0]);
          return { name: rv.name, fallback: rv.fallback, hasLock: rv.hasLock, keys: rows.map(r => r.key), q: q.question,
                   data: q.evidence };
        }""")
        check("v15 rival fallback: brand without co_top → same-topic nearest mention-rate profile (Alpha → Beta, fallback true, hasLock false), 4 rows only (no solo/shared), honest auto-match data line",
              fb["name"] == "Beta" and fb["fallback"] is True and fb["hasLock"] is False
              and fb["keys"] == ["index", "momentum", "top_model", "total"]
              and fb["q"] == "Alpha 지원자님, Beta 말고 꼭 Alpha여야 하는 이유를 60초 안에 말씀해 보세요."
              and "가장 비슷한 ‘Beta’를 자동 매칭" in fb["data"], fb)

        # ---- mic denied inside rival mode → guidance + typing fallback (same timer) ----
        xp.click("#rival-start-voice")
        xp.wait_for_selector("#voice-view:not([hidden])")
        xp.wait_for_timeout(300)
        xp.evaluate("window.__sr.fail('not-allowed')")
        xp.wait_for_timeout(300)
        c0 = float(xp.inner_text("#voice-count"))
        xp.wait_for_timeout(300)
        c1 = float(xp.inner_text("#voice-count"))
        check("v15 rival mic denied (not-allowed): Korean guidance + same-timer 타이핑 60초 모드 auto-switch + textarea visible + 마이크 다시 켜기 button + countdown still ticking",
              xp.get_attribute("#voice-error", "data-code") == "mic-denied"
              and "마이크 권한이 거부됐어요" in xp.inner_text("#voice-error")
              and "타이핑 60초 모드" in xp.inner_text("#voice-mode-tag") and xp.locator("#voice-textarea").is_visible()
              and xp.locator("#voice-error-mic").is_visible() and c1 < c0, (c0, c1, xp.inner_text("#voice-error")[:80]))
        xp.click("#voice-error-mic")
        xp.wait_for_timeout(200)
        check("v15 rival 마이크 다시 켜기: back to 맞대결 · 음성 모드 with facts line intact, error box hidden, same timer running",
              xp.inner_text("#voice-mode-tag").strip().startswith("맞대결 · 음성 모드") and xp.locator("#voice-error").is_hidden()
              and xp.locator("#voice-rival-facts").is_visible() and float(xp.inner_text("#voice-count")) < 60.0)
        check("v15 desktop rival flow: zero JS errors", not xerrs, xerrs[:4])
        xctx.close()

        # ---- mobile 390×844 rival flow: overflow 0 on brief + table + report ----
        xmctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=1, is_mobile=True, has_touch=True,
                                    permissions=["microphone"], locale="ko-KR")
        xmctx.add_init_script(FAKE_SR_JS)
        xm = xmctx.new_page()
        xmerrs: list[str] = []
        xm.on("pageerror", lambda e: xmerrs.append("pageerror: " + str(e)))
        xm.on("console", lambda m: xmerrs.append("console: " + m.text) if m.type == "error" else None)
        xm.goto(base + "/index.html", wait_until="networkidle")
        xm.wait_for_timeout(250)
        assert_no_overflow(xm, "mobile v15 home")
        check("v15 mobile home: 3 findings appear below the first screen inside #home-findings with formulas and GenRank 원본 ↗ (scroll to #home-findings)",
              xm.locator("#home-findings .efind-item").count() == 3
              and xm.locator("#home-findings .gr-link").count() == 7
              and xm.locator("#home-findings .efind-item__formula").first.is_visible())
        xm.click("#btn-rival-start")
        xm.wait_for_selector("#rival-view:not([hidden])")
        xm.wait_for_timeout(250)
        assert_no_overflow(xm, "mobile v15 rival briefing")
        tbl_box = xm.locator("#rival-table").bounding_box()
        check("v15 mobile rival briefing: table fits 390px (width ≤ 358 · 6 rows · each row GenRank 원본 ↗) and CTAs visible",
              tbl_box is not None and tbl_box["width"] <= 358 and xm.locator("#rival-table tbody tr").count() == 6
              and xm.locator("#rival-table tbody tr .rcmp__link").count() == 6
              and xm.locator("#rival-start-voice").is_visible() and xm.locator("#rival-start-type").is_visible(),
              tbl_box)
        xm.click("#rival-start-voice")
        xm.wait_for_selector("#voice-view:not([hidden])")
        xm.wait_for_timeout(300)
        assert_no_overflow(xm, "mobile v15 rival voice session")
        xm.evaluate("""() => window.__sr.emit([Object.assign([{ transcript: '저는 SK하이닉스를 선택했습니다. 이번 주 1위이고 160.1점입니다. ' }], { isFinal: true })])""")
        xm.wait_for_timeout(120)
        xm.evaluate("window.__abd.voice.skip(33)")
        xm.wait_for_timeout(120)
        xm.click("#voice-stop")
        xm.wait_for_selector("#rival-report-view:not([hidden])")
        xm.wait_for_timeout(300)
        assert_no_overflow(xm, "mobile v15 rival report")
        check("v15 mobile rival result: report renders all blocks (5 kw rows · 뻔한 답변 감점 · 꼬리질문 · 3문장 초안 · 5 action buttons) with label 음성 답변, zero JS errors",
              xm.locator("#rf-kw-list .kw").count() == 5 and "음성 답변" in xm.inner_text("#rf-meta")
              and xm.locator("#rf-draft-list li").count() == 3
              and all(xm.locator(s).is_visible() for s in ("#rf-btn-retry", "#rf-btn-voice", "#rf-btn-weak", "#rf-btn-copy", "#rf-btn-home"))
              and not xmerrs, xmerrs[:3])
        xmctx.close()

        browser.close()
    httpd_root.shutdown()
    httpd_sub.shutdown()
    httpd_slow.shutdown()

    passed = sum(1 for _, ok, _ in results if ok)
    failed = [(n, d) for n, ok, d in results if not ok]
    print(f"\n=== test_playwright v15: {passed}/{len(results)} checks passed ===")
    if failed:
        print("FAILED:")
        for n, d in failed:
            print(f"  - {n}  -> {d}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
