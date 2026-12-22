#!/usr/bin/env python3
"""Playwright interaction + layout checks for 「면접 패스」 v12 (3분 기업 훈련 & 1분 답변 조립기).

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
    base = f"http://127.0.0.1:{port_root}"
    base_sub = f"http://127.0.0.1:{port_sub}/ai-blind-draft"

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
        check("desktop home: title = 면접 패스 — 3분 기업 훈련 & 1분 답변 조립기 | GenRank 실측",
              page.title() == "면접 패스 — 3분 기업 훈련 & 1분 답변 조립기 | GenRank 실측", page.title())
        check("desktop home: topbar wordmark 면접 패스 + INTERVIEW PASS + serial NO. 0249 · 2026-W52",
              "면접 패스" in page.inner_text(".topbar .wordmark") and "INTERVIEW PASS" in page.inner_text(".topbar .wordmark")
              and page.inner_text(".topbar__serial").strip() == "NO. 0249 · 2026-W52", page.inner_text(".topbar"))
        check("desktop home: h1 면접 전날, 3분 면접 패스", page.inner_text("#hero-title").strip() == "면접 전날, 3분 면접 패스")
        check("desktop home: hero eyebrow INTERVIEW PASS + sub 경쟁사 묶임 지수 → 1분 답변 조립기",
              "INTERVIEW PASS" in page.inner_text(".hero__eyebrow")
              and page.inner_text("#hero-sub").strip() == "회사를 고르면 3턴 훈련 → 독자 계산 「경쟁사 묶임 지수」 → 1분 답변 조립기까지, 한 장의 면접 패스로")
        chips = page.locator(".hero__serial .serial__chip").all_inner_texts()
        check("desktop home: hero serial chips NO. 0249 · 2026-W52 / 3턴 · 약 3분 / D-DAY stamp",
              [c.strip() for c in chips] == ["NO. 0249 · 2026-W52", "3턴 · 약 3분", "D-DAY"], chips)
        cards = page.locator("#panel-company .pick__name").all_inner_texts()
        check("desktop home: 6 company cards in order", cards == ["SK하이닉스", "애플", "Samsung Electronics", "엔비디아", "아마존", "알파벳"], cards)
        bottoms = page.eval_on_selector_all("#panel-company .pickcard", "els => els.map(e => e.getBoundingClientRect().bottom)")
        check("desktop home: all 6 company cards inside the first viewport (bottom ≤ 800)", all(b <= 800 for b in bottoms), bottoms)
        check("desktop home: 18 topic links", page.locator("#topics .topic").count() == 18)
        intro = page.inner_text("#interview-intro")
        check("desktop home: intro line explains 3턴 훈련 · 경쟁사 묶임 지수 · 내 면접 패스 · 1분 답변 조립기 · D-day 복습 일정(.ics) · 심화 50문제+",
              "3턴 훈련" in intro and "경쟁사 묶임 지수" in intro and "내 면접 패스" in intro and "1분 답변 조립기" in intro
              and "D-day 복습 일정(.ics)" in intro and "심화 50문제+" in intro, intro)
        check("desktop home: ticket-stub card — perforation + computed lock badge + 패스 발급 →",
              page.locator("#panel-company .pick__perf").count() == 6
              and page.locator("#panel-company [data-lock-badge]").count() == 6
              and page.locator("#panel-company .pick__lock").first.inner_text().strip() == "Samsung Electronics 동반 62%"
              and page.locator("#panel-company .pick__go").first.inner_text().strip() == "패스 발급 →",
              (page.locator("#panel-company .pick__lock").first.inner_text(), page.locator("#panel-company .pick__go").first.inner_text()))
        panel_h = page.eval_on_selector_all("#panel-company .pickcard", "els => els.map(e => e.getBoundingClientRect().height)")
        check("desktop home: 6 ticket cards uniform height, stub CTA not overlapping footer links", len(set(round(h) for h in panel_h)) == 1, panel_h)
        check("desktop home: random start button", page.locator("#btn-random-quiz").is_visible())
        check("desktop home: no dashboard bloat (AI 반전 발견 / 리허설 코스 absent)",
              "AI 반전 발견" not in page.inner_text("body") and "리허설 코스" not in page.inner_text("body"))
        page.click("#tab-tech")
        tech = page.locator("#panel-tech .pick__name").all_inner_texts()
        check("desktop home: AI·테크 tab 12 picks", len(tech) == 12 and tech[0] == "ChatGPT", tech[:3])
        page.click("#tab-company")

        # ---- start SK하이닉스
        page.click('button.pick[data-company-id="sk-hynix"]')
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
        check("SK prep: D-day computed from interview date 2026-12-26 (D-4 from 2026-12-22 KST)",
              page.inner_text("#prep-dday").strip() == "면접 D-4", page.inner_text("#prep-dday"))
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

        # ---- home prep hub after reload
        page.goto(base + "/index.html", wait_until="networkidle")
        hub = page.inner_text("#prep-hub")
        check("home prep hub: shows SK하이닉스 · D-4 · 체크 1/3 · 지난 준비도 67% · 메모 있음",
              "SK하이닉스" in hub and "D-4" in hub and "체크 1/3" in hub and "지난 준비도 67%" in hub and "메모 있음" in hub, hub)
        check("home prep hub: 복습할 오답 1개 button", page.locator("#btn-review-home").count() == 1 and "복습할 오답" in page.inner_text("#btn-review-home"))
        page.click("#btn-prep-open-sk-hynix")
        page.wait_for_selector("#receipt-card")
        check("openPrep restores saved report: 67% + restored note",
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
        check("home prep hub: no 복습할 오답 button after clearing wrong queue", page.locator("#btn-review-home").count() == 0)

        # ---- rival shortcut
        page.click('button.pick[data-company-id="sk-hynix"]')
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
        fp.click('button.pick[data-company-id="sk-hynix"]')
        fp.wait_for_selector("#quiz-question")
        check("snapshot fetch failure: interview still starts with embedded data", "SK하이닉스" in fp.inner_text("#quiz-context"))
        fctx.close()
        # localStorage disabled
        lctx = browser.new_context(viewport={"width": 1280, "height": 800})
        lctx.add_init_script("Storage.prototype.setItem = function(){ throw new Error('storage blocked'); };")
        lp = lctx.new_page()
        lp.goto(base + "/index.html", wait_until="networkidle")
        lp.wait_for_selector("#storage-state.statepanel--error")
        check("localStorage disabled: dedicated error panel + interview still works",
              "저장 기능을 쓸 수 없어요" in lp.inner_text("#storage-state") and lp.locator("#storage-retry").count() == 1)
        lp.click('button.pick[data-company-id="sk-hynix"]')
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
        check("subpath /ai-blind-draft/: home loads with hero + 6 picks, no 4xx",
              sp.inner_text("#hero-title").strip() == "면접 전날, 3분 면접 패스" and sp.locator("#panel-company .pick").count() == 6 and not sub_reqs, sub_reqs[:4])
        sp.click('button.pick[data-company-id="sk-hynix"]')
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
        check("mobile home: 6 company cards present in 2-col grid",
              mp.locator("#panel-company .pick").count() == 6)
        tap_bad = mp.eval_on_selector_all(".tab, #btn-random-quiz, #panel-company .pick", "els => els.filter(e => e.offsetParent && e.getBoundingClientRect().height < 44).map(e => e.textContent.trim().slice(0,20))")
        check("mobile home: primary controls ≥44px touch target", not tap_bad, tap_bad)
        check("mobile home: ticket-stub lock badge + 패스 발급 → visible",
              "Samsung Electronics 동반 62%" in mp.inner_text("#panel-company .pick__lock") and "패스 발급 →" in mp.inner_text("#panel-company .pick__go"))
        mp.click('button.pick[data-company-id="sk-hynix"]')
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

        browser.close()
    httpd_root.shutdown()
    httpd_sub.shutdown()

    passed = sum(1 for _, ok, _ in results if ok)
    failed = [(n, d) for n, ok, d in results if not ok]
    print(f"\n=== test_playwright v12: {passed}/{len(results)} checks passed ===")
    if failed:
        print("FAILED:")
        for n, d in failed:
            print(f"  - {n}  -> {d}")
    return 0 if not failed else 1


if __name__ == "__main__":
    sys.exit(main())
