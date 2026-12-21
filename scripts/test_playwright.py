#!/usr/bin/env python3
"""Playwright interaction + visual checks for 「AI 면접 퀴즈」 v5
(면접 전날, 우리 회사 30초 퀴즈).

Run (needs playwright + chromium):
    python3 scripts/test_playwright.py

Covers:
  * desktop 1280x800 company picker (6 기업 + 12 AI·테크 tabs, above the fold,
    zero tobacco brands, 주제별 데이터 둘러보기 18 links)
  * full 4-question flow from company pick -> Q1 wrong + Q2-Q4 right -> summary card
    (score 3/4, rival, GenRank AI status, practice question, transparent note)
  * instant feedback (green correct / red wrong), progress bar, 다음 문제 -> 결과 카드 보기
  * 면접 카드 PNG download 1080x1350, 공유 URL, 질문 복사, 다시 풀기, 다른 회사 풀기
  * ?company= deep link (nvidia 4/4, chatgpt, ?company=missing error panel)
  * generic category entity quiz (맘스터치: GenRank-derived Q1-Q4) + no co_top (샐러디)
  * 404.html, snapshot failure notice, all 18 category pages (8 picks each)
  * root server AND /ai-blind-draft/ subpath (GitHub Pages shape)
  * mobile 390x844 (2-col picker, no overflow, full 4/4 flow)
  * v5: 데이터로 찾은 면접 포인트 (exact numbers derived from snapshot + comparison bars),
    localStorage 내 면접 준비함 (save / D-day / checklist / memo / previous record),
    복습할 오답 queue + 틀린 문제 다시 풀기 + 경쟁사 바로 도전, home GenRank 원본 ↗ links,
    loading skeleton / error states / localStorage-disabled state, mobile overflow 0
  * v6: first-visit revisit hint bar (and its swap to the saved prep card), cross-model
    insight (AI 6곳 언급 편차 + 최근 4주 점수 추세 inline SVG sparkline) matched against
    the snapshot, silent omission when data is missing, mobile 390×844 labels/touch targets
  * v7: 144 individual brand pages (/c/{category}/{slug}/), brand-page auto quiz
    start, clean brand share URL + result brand-page link, no-JS static facts, all 144
    brand URLs open Q1, mobile 390×844 brand links/result polish
  * v8: home 「오늘 밤 3분 리허설 코스」 3 steps + 「랜덤 실전 질문 1개 먼저 보기」
    (v7 findings removed), result 「면접 전날 실전 액션」: RFC 5545 .ics download
    (SUMMARY/DESCRIPTION/DTSTART/escaping/folding + D-day date & tomorrow default),
    cheatsheet copy, window.print(), emulate_media(media='print') A4 1-page sheet,
    mobile 390×844 rehearsal course + action buttons/cheatsheet overflow 0
  * v9: first-fold home on desktop 1280×800 & mobile 390×844 (1-line subtitle,
    all 6 company cards inside the first viewport, rehearsal course below the grid),
    result top 「이 회사에서 확인한 GenRank 실측 요약」 3-cell strip (snapshot-derived,
    recomputed for another brand), ?company=unknown error-state screenshot capture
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

try:
    from playwright.sync_api import sync_playwright
except Exception as exc:  # pragma: no cover
    print("Playwright가 필요합니다: pip install playwright && python3 -m playwright install chromium", file=sys.stderr)
    raise SystemExit(2) from exc

results: list[tuple[str, bool, str]] = []

COMPANY_PICKS = ["SK하이닉스", "애플", "Samsung Electronics", "엔비디아", "아마존", "알파벳"]
TECH_PICKS = ["ChatGPT", "Google Gemini", "Claude", "Perplexity AI", "SK텔레콤", "KT", "LG유플러스",
              "카카오뱅크", "토스뱅크", "KB국민은행", "신한은행", "하나은행"]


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


def assert_no_overflow(page, label: str):
    m = page.evaluate("() => ({sw: document.documentElement.scrollWidth, iw: window.innerWidth})")
    check(f"{label}: no horizontal overflow", m["sw"] <= m["iw"] + 1, m)


def choice_texts(page) -> list[str]:
    return page.locator("#quiz-choices .choice__text").all_inner_texts()


def choice_classes(page) -> list[str]:
    return page.eval_on_selector_all("#quiz-choices .choice", "els => els.map(e => e.className)")


def click_choice(page, text: str) -> None:
    btns = page.locator("#quiz-choices .choice")
    for i in range(btns.count()):
        t = btns.nth(i).locator(".choice__text").inner_text().strip()
        if t == text:
            btns.nth(i).click()
            return
    raise RuntimeError(f"choice not found: {text!r} in {choice_texts(page)}")


def trend_option(brand: dict) -> str:
    """Correct Q3 option: this week's exact rank + movement vs last week (GenRank real data)."""
    prev = brand.get("previous_rank")
    rank = brand["rank"]
    if prev is None:
        return f"{rank}위 · 신규 진입"
    if rank == prev:
        return f"{rank}위 · 지난주와 유지"
    if rank < prev:
        return f"{rank}위 · 지난주 대비 {prev - rank}계단 상승"
    return f"{rank}위 · 지난주 대비 {rank - prev}계단 하락"


def brand_of(snapshot: dict, cat_key: str, name: str) -> dict:
    cat = next(c for c in snapshot["categories"] if c["key"] == cat_key)
    return next(b for b in cat["pool"] if b["name"] == name)


def play_profile(page, profile: dict, rival: str, trend: str) -> None:
    """Answer all 4 questions correctly for a curated company (stops before clicking the final button)."""
    click_choice(page, profile["q1"]["choices"][profile["q1"]["answer"]])
    page.click("#btn-next")
    click_choice(page, rival)
    page.click("#btn-next")
    click_choice(page, trend)
    page.click("#btn-next")
    click_choice(page, profile["q4"]["choices"][profile["q4"]["answer"]])


def main() -> int:
    snapshot = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    profiles = json.loads((ROOT / "src" / "company_profiles.json").read_text(encoding="utf-8"))["profiles"]
    cats = {c["key"]: c for c in snapshot["categories"]}
    sk = brand_of(snapshot, "orgs-companies", "SK하이닉스")
    nv = brand_of(snapshot, "orgs-companies", "엔비디아")
    apple = brand_of(snapshot, "orgs-companies", "애플")
    mams = brand_of(snapshot, "services-restaurant-brands", "맘스터치")
    salady = brand_of(snapshot, "services-restaurant-brands", "샐러디")

    sub_root = Path(tempfile.mkdtemp(prefix="abd-subpath-"))
    shutil.copytree(DIST, sub_root / "ai-blind-draft")
    httpd_root, port_root = serve(DIST)
    httpd_sub, port_sub = serve(sub_root)
    base = f"http://127.0.0.1:{port_root}"
    base_sub = f"http://127.0.0.1:{port_sub}/ai-blind-draft"
    tmp_out = Path(tempfile.mkdtemp(prefix="abd-pw-"))

    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ================================================== desktop 1280x800
        ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                                  permissions=["clipboard-read", "clipboard-write"])
        page = ctx.new_page()
        errors: list[str] = []
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" else None)
        page.goto(base + "/index.html", wait_until="networkidle")

        check("desktop index: no JS errors on load", not errors, errors)
        check("desktop index: title has AI 면접 퀴즈 + 면접 전날, 우리 회사 30초 퀴즈",
              "AI 면접 퀴즈" in page.title() and "면접 전날, 우리 회사 30초 퀴즈" in page.title(), page.title())
        check("desktop index: top bar is one tiny line (AI 면접 퀴즈 + 출처 GenRank · 12.20)",
              page.inner_text(".topbar .wordmark").strip() == "AI 면접 퀴즈"
              and "출처" in page.inner_text(".topbar__meta") and "GenRank" in page.inner_text(".topbar__meta")
              and "12.20" in page.inner_text(".topbar__meta"), page.inner_text(".topbar"))
        check("desktop index: headline is 면접 전날, 우리 회사 30초 퀴즈",
              page.inner_text("#hero-title").strip() == "면접 전날, 우리 회사 30초 퀴즈", page.inner_text("#hero-title"))
        check("desktop index: subtitle is the v9 one-line sentence 회사를 고르면 4문제 30초 — 핵심 사업·경쟁사·면접 포인트.",
              page.inner_text("#hero-sub").strip() == "회사를 고르면 4문제 30초 — 핵심 사업·경쟁사·면접 포인트.",
              page.inner_text("#hero-sub"))
        check("desktop index: tabs are 기업 / AI·테크 / 전체 18개 주제",
              [t.strip() for t in page.locator(".tabs .tab").all_inner_texts()] == ["기업", "AI·테크", "전체 18개 주제 ↓"],
              page.locator(".tabs .tab").all_inner_texts())

        comp_cards = page.locator("#panel-company .pick")
        comp_names = comp_cards.locator(".pick__name").all_inner_texts()
        check("desktop index: 기업 tab shows the 6 featured companies", comp_names == COMPANY_PICKS, comp_names)
        check("desktop index: every pick card has ONLY name + sector + 시작하기 →",
              comp_cards.count() == 6 and all(
                  comp_cards.nth(i).locator(".pick__go").inner_text().strip() == "시작하기 →"
                  and comp_cards.nth(i).locator(".pick__sector").inner_text().strip() for i in range(6)),
              [comp_cards.nth(i).inner_text() for i in range(2)])
        check("desktop index: picker has zero tobacco/adult brands",
              not any(any(t in n.lower() for t in ("필립모리스", "kt&g", "bat", "담배")) for n in comp_names), comp_names)
        rects = page.evaluate("""() => Array.from(document.querySelectorAll('#panel-company .pick')).map(c => {
            const r = c.getBoundingClientRect(); return {top: r.top, bottom: r.bottom};
        })""")
        check("desktop index: all 6 company picks sit above the fold (bottom <= 800)",
              len(rects) == 6 and all(r["bottom"] <= 800 for r in rects), rects)
        check("desktop index: company picks form a 3-column x 2-row grid",
              len({round(r["top"]) for r in rects}) == 2, rects)

        # tabs
        page.click('#tab-tech')
        page.wait_for_timeout(150)
        tech_names = page.locator("#panel-tech .pick__name").all_inner_texts()
        check("desktop index: AI·테크 tab shows the 12 tech companies",
              tech_names == TECH_PICKS and page.is_visible("#panel-tech") and page.is_hidden("#panel-company"), tech_names)
        page.click('#tab-company')
        page.wait_for_timeout(150)
        check("desktop index: switching back to 기업 shows the 6 companies again",
              page.is_visible("#panel-company") and page.is_hidden("#panel-tech"))

        # secondary topics section
        topics = page.locator("#topics .topic")
        topics_hrefs = page.eval_on_selector_all("#topics .topic", "els => els.map(e => e.getAttribute('href'))")
        check("desktop index: secondary section 주제별 데이터 둘러보기 lists all 18 categories",
              page.inner_text("#topics h2").strip() == "주제별 데이터 둘러보기"
              and topics.count() == 18
              and all((h.startswith("c/") or h.startswith("./c/")) and h.endswith("/") for h in topics_hrefs), topics_hrefs[:3])

        # ---- start SK하이닉스 quiz
        page.click('button.pick[data-company-id="sk-hynix"]')
        page.wait_for_selector("#quiz-question")
        check("desktop quiz: picker hides, quiz card shows 1 / 4 with progress 25%",
              page.is_hidden("#home-view") and page.is_visible("#quiz-view")
              and page.inner_text("#quiz-count").strip() == "1 / 4"
              and "25%" in (page.get_attribute("#progress-fill", "style") or ""), page.inner_text("#quiz-count"))
        check("desktop quiz: URL gets ?company=sk-hynix", "company=sk-hynix" in page.url, page.url)
        check("desktop quiz Q1: kicker 1번 · 핵심 사업·특징 + curated question",
              page.inner_text("#quiz-kicker").strip() == "1번 · 핵심 사업·특징"
              and page.inner_text("#quiz-question").strip() == profiles["sk-hynix"]["q1"]["question"],
              page.inner_text("#quiz-kicker"))
        q1_choices = choice_texts(page)
        q1_correct_text = profiles["sk-hynix"]["q1"]["choices"][profiles["sk-hynix"]["q1"]["answer"]]
        check("desktop quiz Q1: 4 clean choices, shuffled so the right answer is not always A",
              len(q1_choices) == 4 and set(q1_choices) == set(profiles["sk-hynix"]["q1"]["choices"])
              and q1_choices.index(q1_correct_text) != 0, q1_choices)
        check("desktop quiz: 다음 문제 is disabled before answering",
              page.is_disabled("#btn-next") and page.is_hidden("#quiz-feedback"))

        # Q1 wrong -> instant red feedback + correct answer highlighted
        wrong_text = next(t for t in q1_choices if t != q1_correct_text)
        click_choice(page, wrong_text)
        page.wait_for_timeout(150)
        q1_cls = choice_classes(page)
        fb_title = page.inner_text("#feedback-title")
        check("desktop quiz Q1 wrong: instant '아쉬워요' feedback names the correct answer",
              page.is_visible("#quiz-feedback") and "아쉬워요" in fb_title and q1_correct_text in fb_title, fb_title)
        check("desktop quiz Q1 wrong: picked choice is red, correct choice is green, all locked",
              any("is-wrong" in c for c in q1_cls) and lane_ok(q1_cls, q1_choices, q1_correct_text) and all("is-locked" in c for c in q1_cls), q1_cls)
        check("desktop quiz Q1 wrong: explanation mentions SK하이닉스 + D램·HBM",
              "SK하이닉스" in page.inner_text("#feedback-text") and "D램" in page.inner_text("#feedback-text"),
              page.inner_text("#feedback-text"))
        check("desktop quiz Q1: 다음 문제 becomes enabled after answering",
              page.is_enabled("#btn-next") and page.inner_text("#btn-next").strip() == "다음 문제")
        page.click("#btn-next")
        page.wait_for_timeout(150)

        # Q2 co-mention (real GenRank co_top)
        check("desktop quiz Q2: 2 / 4 · 함께 언급되는 경쟁사 · progress 50%",
              page.inner_text("#quiz-count").strip() == "2 / 4"
              and page.inner_text("#quiz-kicker").strip() == "2번 · 함께 언급되는 경쟁사"
              and "50%" in (page.get_attribute("#progress-fill", "style") or ""),
              (page.inner_text("#quiz-count"), page.inner_text("#quiz-kicker")))
        q2_choices = choice_texts(page)
        check("desktop quiz Q2: question asks SK하이닉스's top co-mentioned rival; 4 choices incl. Samsung Electronics",
              "SK하이닉스와 가장 자주 함께 언급되는 경쟁사" in page.inner_text("#quiz-question")
              and len(q2_choices) == 4 and "Samsung Electronics" in q2_choices, q2_choices)
        check("desktop quiz Q2: distractors are real same-category names, zero tobacco brand",
              not any("필립모리스" in t for t in q2_choices) and all(t in [b["name"] for b in cats["orgs-companies"]["pool"]] for t in q2_choices), q2_choices)
        check("desktop quiz Q2: distractors are SK하이닉스's closest ranked neighbors (애플·엔비디아·아마존)",
              sorted(q2_choices) == sorted(["Samsung Electronics", "애플", "엔비디아", "아마존"]), q2_choices)
        click_choice(page, "Samsung Electronics")
        page.wait_for_timeout(150)
        q2_fb = page.inner_text("#feedback-text")
        check("desktop quiz Q2 correct: green feedback cites GenRank answers 39 + Samsung Electronics",
              page.inner_text("#feedback-title").strip() == "정답이에요!" and "39개" in q2_fb and "Samsung Electronics" in q2_fb
              and "feedback--ok" in (page.get_attribute("#quiz-feedback", "class") or ""), q2_fb)
        page.click("#btn-next")
        page.wait_for_timeout(150)

        # Q3 weekly trend (real history)
        check("desktop quiz Q3: 3 / 4 · 최근 AI 언급 추세 · 75%",
              page.inner_text("#quiz-count").strip() == "3 / 4"
              and page.inner_text("#quiz-kicker").strip() == "3번 · 최근 AI 언급 추세"
              and "75%" in (page.get_attribute("#progress-fill", "style") or ""))
        q3_choices = choice_texts(page)
        q3_pattern = re.compile(r"^\d+위 · (지난주와 유지|신규 진입|지난주 대비 \d+계단 (상승|하락))$")
        check("desktop quiz Q3: 4 hard choices = exact rank + movement (not the old 3-way 상승/유지/하락)",
              len(q3_choices) == 4 and len(set(q3_choices)) == 4
              and all(q3_pattern.match(t) for t in q3_choices)
              and trend_option(sk) == "1위 · 지난주와 유지" and "1위 · 지난주와 유지" in q3_choices, q3_choices)
        check("desktop quiz Q3: only one choice names the real 이번 주 rank (1위), distractors are distinct ranks",
              sum(1 for t in q3_choices if t.split(" · ")[0] == "1위") == 1
              and len({t.split(" · ")[0] for t in q3_choices}) == 4, q3_choices)
        click_choice(page, trend_option(sk))
        page.wait_for_timeout(150)
        q3_fb = page.inner_text("#feedback-text")
        check("desktop quiz Q3 correct: feedback shows real last-week -> this-week rank and score 160.1",
              "지난주와 같은 1위" in q3_fb and "160.1" in q3_fb and "2026-12-20" in q3_fb, q3_fb)
        page.click("#btn-next")
        page.wait_for_timeout(150)

        # Q4 practice interview question (curated, tied to real co_top rival)
        check("desktop quiz Q4: 4 / 4 · 면접 실전 포인트 · 100%",
              page.inner_text("#quiz-count").strip() == "4 / 4"
              and page.inner_text("#quiz-kicker").strip() == "4번 · 면접 실전 포인트"
              and "100%" in (page.get_attribute("#progress-fill", "style") or ""))
        q4_q = page.inner_text("#quiz-question")
        q4_choices = choice_texts(page)
        check("desktop quiz Q4: realistic interview question uses real rival Samsung Electronics",
              "SK하이닉스와 Samsung Electronics의 가장 큰 차이점" in q4_q and len(q4_choices) == 4, q4_q)
        q4_correct = profiles["sk-hynix"]["q4"]["choices"][profiles["sk-hynix"]["q4"]["answer"]]
        click_choice(page, q4_correct)
        page.wait_for_timeout(150)
        check("desktop quiz Q4 correct: tip explains the contrast; final button says 결과 카드 보기",
              "메모리 반도체" in page.inner_text("#feedback-text")
              and page.inner_text("#btn-next").strip() == "결과 카드 보기", page.inner_text("#btn-next"))
        page.click("#btn-next")
        page.wait_for_selector("#result-view .scorebadge")
        page.wait_for_timeout(300)

        # ---- result screen
        check("desktop reveal: no JS errors", not errors, errors)
        check("desktop reveal: 3 / 4 score badge + friendly line + company name",
              page.inner_text("#result-score").strip() == "3 / 4"
              and "좋아요" in page.inner_text("#result-comment")
              and page.inner_text("#result-company").strip() == "SK하이닉스",
              (page.inner_text("#result-score"), page.inner_text("#result-comment")))
        core = page.inner_text("#block-core")
        check("desktop result: 핵심 사업·키워드 block is labeled 공개 정보 기반 and lists D램/HBM/낸드",
              "핵심 사업·키워드" in core and "공개 정보 기반" in core and "D램" in core and "HBM" in core and "낸드" in core, core)
        rivals_txt = page.inner_text("#block-rivals")
        check("desktop result: 함께 언급되는 경쟁사 = Samsung Electronics (답변 39개, GenRank 실측)",
              "함께 언급되는 경쟁사" in rivals_txt and "Samsung Electronics" in rivals_txt
              and "답변 39개" in rivals_txt and "GenRank 실측" in rivals_txt, rivals_txt)
        ai_txt = page.inner_text("#block-ai")
        check("desktop result: 이번 주 AI 언급 현황 = 1위 · 160.1점 · 유지 + 지난주와 같은 1위 유지",
              "1위" in ai_txt and "160.1점" in ai_txt and "유지" in ai_txt
              and "지난주와 같은 1위 유지" in ai_txt and "AI 6곳 모두 언급" in ai_txt, ai_txt)
        prac_txt = page.inner_text("#block-practice")
        check("desktop result: 모의 면접 연습 질문 1개 with recommended keywords + tip + 공개 정보 기반 참고",
              "모의 면접 연습 질문 1개" in prac_txt and "공개 정보 기반 참고" in prac_txt
              and "SK하이닉스와 Samsung Electronics의 가장 큰 차이점" in prac_txt
              and "추천 답변 키워드" in prac_txt and q4_correct in prac_txt, prac_txt)
        check("desktop result: GenRank original link points to /ko-kr/e/ for SK하이닉스",
              page.get_attribute("#result-gr-link", "href") == sk["gr_url"]
              and page.get_attribute("#result-gr-link", "target") == "_blank",
              page.get_attribute("#result-gr-link", "href"))
        note = page.inner_text("#result-note")
        check("desktop result: transparent footer note (GenRank 실측 주 · 방법론 v7.2 + 참고용 문구)",
              note.strip() == "AI 언급 순위·경쟁사는 GenRank.com API 실측(측정 주 2026-12-20 · 방법론 v7.2)이며, 핵심 사업·연습 질문은 공개 정보 기반 참고용입니다.",
              note)
        res_text = page.inner_text("#result-view")
        check("desktop result: zero blog.naver.com and zero '더 자주 추천' on the result card",
              "blog.naver.com" not in res_text and "더 자주 추천" not in res_text)
        acts = page.inner_text("#result-view .result__actions")
        check("desktop result: buttons are 면접 카드 이미지 저장 / 공유 / 다른 회사 풀기 / 다시 풀기",
              all(t in acts for t in ("면접 카드 이미지 저장", "공유", "다른 회사 풀기", "다시 풀기")), acts)

        # 질문 복사
        page.click("#btn-copy-q")
        page.wait_for_timeout(200)
        try:
            clip = page.evaluate("() => navigator.clipboard.readText()")
        except Exception:
            clip = ""
        check("desktop result: 질문 복사 copies the practice question + keywords",
              "질문을 복사했어요" in page.inner_text("#result-msg") and "가장 큰 차이점" in clip and "추천 답변 키워드" in clip,
              (page.inner_text("#result-msg"), clip))

        # PNG download 1080x1350
        with page.expect_download(timeout=15000) as dl:
            page.click("#btn-png")
        png_path = tmp_out / "result-card.png"
        dl.value.save_as(str(png_path))
        head = png_path.read_bytes()[:24]
        png_dims = unpack(">II", head[16:24]) if head[:8] == b"\x89PNG\r\n\x1a\n" else None
        check("desktop result: 면접 카드 PNG download is 1080x1350", png_dims == (1080, 1350), png_dims)
        check("desktop result: PNG filename uses interview-card_ prefix",
              dl.value.suggested_filename.startswith("interview-card_") and dl.value.suggested_filename.endswith(".png"),
              dl.value.suggested_filename)
        check("desktop result: PNG save message shown", "면접 카드 PNG를 저장했어요" in page.inner_text("#result-msg"),
              page.inner_text("#result-msg"))

        # 공유
        page.click("#btn-copy")
        page.wait_for_timeout(200)
        share_msg = page.inner_text("#result-msg")
        try:
            share_clip = page.evaluate("() => navigator.clipboard.readText()")
        except Exception:
            share_clip = ""
        check("desktop result: 공유 copies the ?company=sk-hynix share URL",
              "공유할 링크를 복사했어요" in share_msg and "company=sk-hynix" in share_clip, (share_msg, share_clip))

        # 다시 풀기 -> same company from Q1
        page.click("#btn-again")
        page.wait_for_selector("#quiz-question")
        check("desktop 다시 풀기: back to 1 / 4 for SK하이닉스, feedback hidden, 다음 문제 disabled",
              page.is_visible("#quiz-view") and page.is_hidden("#result-view")
              and page.inner_text("#quiz-count").strip() == "1 / 4"
              and page.inner_text("#quiz-question").strip() == profiles["sk-hynix"]["q1"]["question"]
              and page.is_disabled("#btn-next"), page.inner_text("#quiz-count"))

        # 다른 회사 풀기 -> home picker
        page.click("#btn-quit")
        page.wait_for_timeout(200)
        check("desktop 다른 회사 풀기: home picker returns and ?company= is removed",
              page.is_visible("#home-view") and page.is_hidden("#quiz-view")
              and "company=" not in page.url
              and page.locator("#panel-company .pick").count() == 6, page.url)

        # ---- ?company=nvidia deep link -> 4/4 full flow
        page.goto(base + "/index.html?company=nvidia", wait_until="networkidle")
        page.wait_for_selector("#quiz-question")
        check("desktop ?company=nvidia: quiz opens directly for 엔비디아 at 1 / 4",
              page.is_hidden("#home-view") and page.inner_text(".quiz__co").strip() == "엔비디아"
              and page.inner_text("#quiz-question").strip() == profiles["nvidia"]["q1"]["question"],
              page.inner_text(".quiz__co"))
        play_profile(page, profiles["nvidia"], nv["co_top"]["name"], trend_option(nv))
        page.click("#btn-next")
        page.wait_for_selector("#result-view .scorebadge")
        page.wait_for_timeout(200)
        check("desktop nvidia: 4 / 4 perfect score + 완벽해요 comment + GPU/CUDA core block",
              page.inner_text("#result-score").strip() == "4 / 4"
              and "완벽해요" in page.inner_text("#result-comment")
              and "GPU" in page.inner_text("#block-core")
              and "애플" in page.inner_text("#block-rivals"), page.inner_text("#result-comment"))
        check("desktop nvidia: practice question uses nvidia's real co_top rival 애플",
              "엔비디아와 애플의 가장 큰 차이점" in page.inner_text("#result-practice-q"),
              page.inner_text("#result-practice-q"))

        # ---- ?company=chatgpt (AI·테크 profile)
        page.goto(base + "/index.html?company=chatgpt", wait_until="networkidle")
        page.wait_for_selector("#quiz-question")
        check("desktop ?company=chatgpt: quiz opens for ChatGPT with 오픈AI question",
              page.inner_text(".quiz__co").strip() == "ChatGPT"
              and page.inner_text("#quiz-question").strip() == profiles["chatgpt"]["q1"]["question"]
              and any("오픈AI(OpenAI)" in t for t in choice_texts(page)), choice_texts(page))
        click_choice(page, profiles["chatgpt"]["q1"]["choices"][profiles["chatgpt"]["q1"]["answer"]])
        page.click("#btn-next")
        page.wait_for_timeout(150)
        check("desktop chatgpt Q2: co-mentioned rival choices include Claude (real GenRank co_top)",
              "Claude" in choice_texts(page) and "함께 언급되는 경쟁사" in page.inner_text("#quiz-kicker"), choice_texts(page))

        # ---- apple Q2 distractors never include tobacco brand
        page.goto(base + "/index.html?company=apple", wait_until="networkidle")
        page.wait_for_selector("#quiz-question")
        click_choice(page, profiles["apple"]["q1"]["choices"][profiles["apple"]["q1"]["answer"]])
        page.click("#btn-next")
        page.wait_for_timeout(150)
        apple_q2 = choice_texts(page)
        check("desktop apple Q2: choices include real rival 알파벳 and zero tobacco brand",
              "알파벳" in apple_q2 and not any("필립모리스" in t for t in apple_q2) and len(apple_q2) == 4, apple_q2)

        # ---- ?company=missing error panel
        page.goto(base + "/index.html?company=nope-nope", wait_until="networkidle")
        page.wait_for_selector("#picker-state", timeout=5000)
        check("desktop ?company=missing shows a clear '회사를 찾지 못했어요' panel",
              "찾지 못했어요" in page.inner_text("#picker-state") and page.is_visible("#home-view"),
              page.inner_text("#picker-state"))

        # ---- 404 fallback
        page.goto(base + "/404.html", wait_until="domcontentloaded")
        links404 = page.eval_on_selector_all("a[data-path]", "els => els.length")
        check("404.html lists all 18 category links, brand AI 면접 퀴즈 and shows requested path",
              links404 == 18 and "AI 면접 퀴즈" in page.inner_text(".topbar")
              and page.inner_text("#notfound-path").startswith("/404.html"),
              (links404, page.inner_text("#notfound-path")))

        # ---- snapshot fetch failure -> notice, embedded quiz still works
        p2 = ctx.new_page()
        p2.route("**/data/snapshot.json", lambda route: route.abort())
        p2.goto(base + "/index.html", wait_until="domcontentloaded")
        p2.wait_for_selector("#notice-root .notice", timeout=5000)
        notice = p2.inner_text("#notice-root")
        p2.click('button.pick[data-company-id="sk-hynix"]')
        p2.wait_for_selector("#quiz-question", timeout=5000)
        check("network failure: notice shown, embedded 2026-12-20 quiz still starts offline",
              "최신 스냅샷 확인 실패" in notice and p2.inner_text("#quiz-count").strip() == "1 / 4", notice)
        p2.close()

        # ---- generic category page: 맘스터치 (no curated profile -> GenRank-derived Q1-Q4)
        page.goto(base + "/c/services-restaurant-brands/", wait_until="networkidle")
        check("desktop category page: 8 SSR entity picks + hero title 외식 프랜차이즈",
              page.locator("#picker-view .pick").count() == 8 and page.inner_text("#hero-title").strip() == "외식 프랜차이즈"
              and page.inner_text("#morecats summary").startswith("다른 주제도 해 보기 (17개)"))
        page.click('button.pick[data-entity-id="%s"]' % mams["id"])
        page.wait_for_selector("#quiz-question")
        check("desktop generic quiz Q1: GenRank 순위 question derived from real data",
              page.inner_text("#quiz-kicker").strip() == "1번 · GenRank 순위"
              and "외식 프랜차이즈" in page.inner_text("#quiz-question") and "맘스터치" in page.inner_text("#quiz-question")
              and "이번 주 순위는?" in page.inner_text("#quiz-question"), page.inner_text("#quiz-question"))
        m1 = choice_texts(page)
        check("desktop generic quiz Q1: 4 rank choices incl. real 1위", len(m1) == 4 and "1위" in m1, m1)
        click_choice(page, f"{mams['rank']}위")
        page.wait_for_timeout(120)
        check("desktop generic quiz Q1 correct: feedback cites real rank + score 111.0",
              "1위" in page.inner_text("#feedback-text") and "111.0" in page.inner_text("#feedback-text"),
              page.inner_text("#feedback-text"))
        page.click("#btn-next")
        page.wait_for_timeout(150)
        m2 = choice_texts(page)
        check("desktop generic quiz Q2: real co-mention question with rival 버거킹",
              "함께 언급되는 경쟁사" in page.inner_text("#quiz-kicker") and mams["co_top"]["name"] in m2, m2)
        click_choice(page, mams["co_top"]["name"])
        page.wait_for_timeout(120)
        check("desktop generic quiz Q2 correct: feedback mentions 답변 25개",
              "25개" in page.inner_text("#feedback-text"), page.inner_text("#feedback-text"))
        page.click("#btn-next")
        page.wait_for_timeout(150)
        m3 = choice_texts(page)
        check("desktop generic quiz Q3: 4 rank + movement choices from real history (1위 · 지난주와 유지)",
              len(m3) == 4 and len(set(m3)) == 4 and trend_option(mams) in m3
              and all(q3_pattern.match(t) for t in m3), m3)
        click_choice(page, trend_option(mams))
        page.wait_for_timeout(120)
        check("desktop generic quiz Q3 correct: feedback states last week -> this week rank, GenRank score and week",
              "지난주 1위 → 이번 주 1위" in page.inner_text("#feedback-text") and "111.0" in page.inner_text("#feedback-text")
              and "2026-12-20" in page.inner_text("#feedback-text"), page.inner_text("#feedback-text"))
        page.click("#btn-next")
        page.wait_for_timeout(150)
        q4g = page.inner_text("#quiz-question")
        q4g_correct = f"이번 주 {mams['rank']}위 · AI {mams['ai_surfaces_total']}곳 중 {mams['ai_surfaces']}곳 언급"
        check("desktop generic quiz Q4: interview question framed with GenRank-real statement",
              "면접에서" in q4g and "GenRank.com 실측" in q4g and q4g_correct in choice_texts(page), choice_texts(page))
        click_choice(page, q4g_correct)
        page.wait_for_timeout(120)
        page.click("#btn-next")
        page.wait_for_selector("#result-view .scorebadge")
        page.wait_for_timeout(200)
        res_g = page.inner_text("#result-view")
        check("desktop generic result: 4 / 4 + honest GenRank 실측 요약 block (no invented profile facts)",
              page.inner_text("#result-score").strip() == "4 / 4"
              and "GenRank 실측 요약" in page.inner_text("#block-core")
              and "공개 정보 기반" not in page.inner_text("#block-core")
              and "GenRank 실측" in page.inner_text("#block-practice")
              and "AI 6곳" in res_g and "1위" in page.inner_text("#block-ai"), page.inner_text("#block-core"))
        check("desktop generic result: rival 버거킹 + GenRank link + transparent note",
              "버거킹" in page.inner_text("#block-rivals") and "GenRank.com API 실측(측정 주 2026-12-20 · 방법론 v7.2)" in page.inner_text("#result-note")
              and page.get_attribute("#result-gr-link", "href") == mams["gr_url"])

        # ---- entity with NO co_top (샐러디) -> graceful AI 언급 범위 fallback
        page.goto(base + "/c/services-restaurant-brands/?company=" + "%EC%83%90%EB%9F%AC%EB%94%94", wait_until="networkidle")
        page.wait_for_selector("#quiz-question")
        check("desktop no-co_top entity (샐러디): quiz still starts via ?company= slug",
              page.inner_text(".quiz__co").strip() == "샐러디" and page.inner_text("#quiz-count").strip() == "1 / 4",
              page.inner_text(".quiz__co"))
        click_choice(page, f"{salady['rank']}위")
        page.click("#btn-next")
        page.wait_for_timeout(150)
        check("desktop no-co_top entity Q2: graceful 'AI 언급 범위' fallback instead of a fabricated rival",
              "AI 언급 범위" in page.inner_text("#quiz-kicker") and "몇 곳일까요" in page.inner_text("#quiz-question"),
              (page.inner_text("#quiz-kicker"), page.inner_text("#quiz-question")))
        check("desktop category share: URL query keeps category page path",
              "/c/services-restaurant-brands/" in page.url, page.url)
        page.close()
        ctx.close()

        # ================================================== subpath (/ai-blind-draft/)
        sctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                                   permissions=["clipboard-read", "clipboard-write"])
        sp = sctx.new_page()
        serrors: list[str] = []
        sp.on("pageerror", lambda e: serrors.append(str(e)))
        sp.goto(base_sub + "/index.html", wait_until="networkidle")
        check("subpath: /ai-blind-draft/index.html loads without errors and CSS applies (#FAFAFA)",
              not serrors and sp.evaluate("getComputedStyle(document.body).backgroundColor") == "rgb(250, 250, 250)", serrors)
        check("subpath: 18 picker cards rendered (6 company + 12 tech)", sp.locator(".pick").count() == 18)
        sp.click('button.pick[data-company-id="apple"]')
        sp.wait_for_selector("#quiz-question")
        play_profile(sp, profiles["apple"], apple["co_top"]["name"], trend_option(apple))
        sp.click("#btn-next")
        sp.wait_for_selector("#result-view .scorebadge")
        check("subpath: full flow gives 4 / 4 for 애플", sp.inner_text("#result-score").strip() == "4 / 4")
        check("subpath: asset + snapshot requests stayed under /ai-blind-draft/",
              sp.evaluate("performance.getEntriesByType('resource').filter(r => /\\/assets\\/|\\/data\\//.test(r.name)).every(r => r.name.includes('/ai-blind-draft/'))"))
        sp.click("#btn-copy")
        sp.wait_for_timeout(200)
        sub_share = sp.inner_text("#result-msg")
        check("subpath: share URL keeps /ai-blind-draft/?company=apple",
              "/ai-blind-draft/?company=apple" in sub_share, sub_share)
        sp.goto(base_sub + "/c/services-financial-banks/", wait_until="networkidle")
        check("subpath: category page loads with 8 picks", sp.locator("#picker-view .pick").count() == 8)
        sp.close()
        sctx.close()

        # ================================================== mobile 390x844
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
        mp = mctx.new_page()
        merrors: list[str] = []
        mp.on("pageerror", lambda e: merrors.append(str(e)))
        mp.goto(base + "/index.html", wait_until="networkidle")
        check("mobile: no JS errors on load", not merrors, merrors)
        assert_no_overflow(mp, "mobile index")
        check("mobile: headline/subtitle + 6 company picks visible on first screen",
              mp.inner_text("#hero-title").strip() == "면접 전날, 우리 회사 30초 퀴즈"
              and mp.locator("#panel-company .pick").count() == 6
              and mp.evaluate("() => document.querySelector('#panel-company .pick').getBoundingClientRect().top < 844"))
        mrects = mp.evaluate("""() => Array.from(document.querySelectorAll('#panel-company .pick')).map(c => {
            const r = c.getBoundingClientRect(); return {top: r.top, left: r.left};
        })""")
        check("mobile: picker is a clean 2-column grid",
              len({round(r["left"]) for r in mrects}) == 2 and len({round(r["top"]) for r in mrects}) == 3, mrects)
        mp.click('button.pick[data-company-id="sk-hynix"]')
        mp.wait_for_selector("#quiz-question")
        assert_no_overflow(mp, "mobile quiz")
        check("mobile quiz: 1 / 4 with 4 big tappable choices",
              mp.inner_text("#quiz-count").strip() == "1 / 4" and mp.locator("#quiz-choices .choice").count() == 4)
        click_choice(mp, profiles["sk-hynix"]["q1"]["choices"][profiles["sk-hynix"]["q1"]["answer"]])
        mp.click("#btn-next")
        click_choice(mp, sk["co_top"]["name"])
        mp.click("#btn-next")
        click_choice(mp, trend_option(sk))
        mp.click("#btn-next")
        click_choice(mp, profiles["sk-hynix"]["q4"]["choices"][profiles["sk-hynix"]["q4"]["answer"]])
        mp.click("#btn-next")
        mp.wait_for_selector("#result-view .scorebadge")
        mp.wait_for_timeout(200)
        assert_no_overflow(mp, "mobile reveal")
        check("mobile reveal: 4 / 4 + core/rivals/AI/practice blocks + action buttons",
              mp.inner_text("#result-score").strip() == "4 / 4"
              and "완벽해요" in mp.inner_text("#result-comment")
              and mp.locator("#block-core").count() == 1 and mp.locator("#block-rivals").count() == 1
              and mp.locator("#block-ai").count() == 1 and mp.locator("#block-practice").count() == 1
              and mp.locator("#btn-png").is_visible())
        mp.close()
        mctx.close()

        # ================================================== all 18 category pages
        actx = browser.new_context(viewport={"width": 1280, "height": 800})
        ap = actx.new_page()
        acerr: list[str] = []
        ap.on("pageerror", lambda e: acerr.append(str(e)))
        bad_cats = []
        for key, c in cats.items():
            ap.goto(f"{base}/c/{key}/", wait_until="domcontentloaded")
            if ap.locator("#picker-view .pick").count() != 8 or ap.inner_text("#hero-title").strip() != c["name"]:
                bad_cats.append(key)
        check("all 18 category pages render 8 SSR entity picks with matching h1", not bad_cats and not acerr, (bad_cats, acerr[:2]))
        actx.close()

        # ================================================== v5 feature tests
        run_v5_tests(browser, base, snapshot, profiles, cats)
        # ================================================== v6 feature tests
        run_v6_tests(browser, base, snapshot, profiles, cats)
        # ================================================== v7 feature tests
        run_v7_tests(browser, base, snapshot, profiles, cats)
        # ================================================== v8 feature tests
        run_v8_tests(browser, base, snapshot, profiles, cats)
        # ================================================== v9 feature tests
        run_v9_tests(browser, base, snapshot, profiles, cats)
        browser.close()

    httpd_root.shutdown()
    httpd_sub.shutdown()
    shutil.rmtree(sub_root, ignore_errors=True)
    shutil.rmtree(tmp_out, ignore_errors=True)

    failed = [r for r in results if not r[1]]
    print(f"\ntest_playwright: {len(results) - len(failed)}/{len(results)} checks passed, {len(failed)} failed")
    return 1 if failed else 0


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s or "").strip()


def lane_ok(classes: list[str], texts: list[str], correct_text: str) -> bool:
    for c, t in zip(classes, texts):
        if t == correct_text:
            return "is-correct" in c
    return False


def expected_insight(snapshot: dict, cat_key: str, brand_name: str) -> dict:
    """Recompute the v5 data-derived insight in Python from the cached snapshot."""
    cats = {c["key"]: c for c in snapshot["categories"]}
    cat = cats[cat_key]
    pool = cat["pool"]
    brand = next(b for b in pool if b["name"] == brand_name)
    max_score = max(b["score"] for b in pool)
    banned = ("필립모리스", "kt&g", "bat", "담배")

    def is_banned(n):
        return any(w in n.lower() for w in banned)

    ct = brand.get("co_top")
    rival = next((b for b in pool if ct and b["name"] == ct["name"]), None)
    if rival and (rival["name"] == brand["name"] or is_banned(rival["name"])):
        rival = None
    above = next((b for b in pool if b["rank"] == brand["rank"] - 1), None)
    below = next((b for b in pool if b["rank"] == brand["rank"] + 1), None)
    if above and is_banned(above["name"]):
        above = None
    if below and is_banned(below["name"]):
        below = None
    if rival:
        peer, relation, answers = rival, "co", ct["answers"]
    elif above:
        peer, relation, answers = above, "near", 0
    elif below:
        peer, relation, answers = below, "near", 0
    else:
        peer, relation, answers = None, "none", 0
    gap = brand["score"] - peer["score"] if peer else 0
    pct = (gap / peer["score"] * 100) if peer and peer["score"] else 0
    if peer:
        other = {c["model_id"]: c["mentions"] for c in peer["surfaces"]}
        both = sum(1 for c in brand["surfaces"] if c["mentions"] > 0 and other.get(c["model_id"], 0) > 0)
    else:
        both = 0
    hist = brand["history"]
    sd = hist[-1]["score"] - hist[-2]["score"] if len(hist) >= 2 else None
    prev = brand.get("previous_rank")
    if prev is None:
        trend = "신규"
    elif brand["rank"] < prev:
        trend = "상승"
    elif brand["rank"] > prev:
        trend = "하락"
    else:
        trend = "유지"
    rows = [{"name": brand["name"], "score": brand["score"], "self": True}]
    if peer:
        rows.append({"name": peer["name"], "score": peer["score"], "self": False})
    extra = None
    if above and (not peer or above["name"] != peer["name"]):
        extra = above
    elif below and (not peer or below["name"] != peer["name"]):
        extra = below
    if extra and extra["name"] != brand["name"]:
        rows.append({"name": extra["name"], "score": extra["score"], "self": False})
    rows.sort(key=lambda r: (-r["score"], 0 if r["self"] else 1))
    for r in rows:
        r["width"] = max(5, min(100, round(r["score"] / max_score * 100)))
    gap_abs = f"{abs(gap):.1f}"
    pct_abs = f"{abs(pct):.1f}"
    if relation == "co":
        if gap >= 0:
            line = (f"‘{brand['name']}’와 ‘{peer['name']}’가 AI 답변 {answers}개에서 함께 언급됐어요. "
                    f"점수는 {gap_abs}점({pct_abs}%) 앞서요. 면접에서 ‘{peer['name']}’ 대비 차별점을 준비하세요.")
        else:
            line = (f"‘{brand['name']}’와 ‘{peer['name']}’가 AI 답변 {answers}개에서 함께 언급됐어요. "
                    f"점수는 ‘{peer['name']}’가 {gap_abs}점({pct_abs}%) 앞서요. 면접에서 ‘왜 우리가 아닌지’에 답할 차별점을 준비하세요.")
    elif relation == "near":
        line = (f"같은 카테고리 순위 이웃 ‘{peer['name']}’({peer['rank']}위) 대비 점수 차 {gap_abs}점({pct_abs}%). "
                f"이번 주 {brand['rank']}위 · {brand['score']:.1f}점({trend}). 면접에서 ‘{peer['name']}’ 대비 차별점을 준비하세요.")
    else:
        line = f"이 카테고리에서 이번 주 {brand['rank']}위 · {brand['score']:.1f}점 · {trend}."
    if sd is None:
        sd_text = "—"
    elif sd > 0.05:
        sd_text = f"▲ {sd:.1f}점"
    elif sd < -0.05:
        sd_text = f"▼ {abs(sd):.1f}점"
    else:
        sd_text = "유지 0.0점"
    return {
        "brand": brand, "peer": peer, "relation": relation, "answers": answers, "gap": gap, "pct": pct,
        "both": both, "sd_text": sd_text, "trend": trend, "rows": rows, "line": line, "extra": extra,
    }


def run_v5_tests(browser, base: str, snapshot: dict, profiles: dict, cats: dict) -> None:
    """v5: data insight card, localStorage 준비함/오답 복습/D-day/체크리스트/메모, home GenRank links,
    loading + error + storage-disabled states, mobile overflow 0."""
    STORE_KEY = "ai-interview-quiz:v5:store"
    sk = brand_of(snapshot, "orgs-companies", "SK하이닉스")
    sam = brand_of(snapshot, "orgs-companies", "Samsung Electronics")
    ins = expected_insight(snapshot, "orgs-companies", "SK하이닉스")

    # ---------------------------------------------- A. fresh home: GenRank 원본 links
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                              permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/index.html", wait_until="networkidle")
    page.wait_for_timeout(200)
    ext = page.eval_on_selector_all(".pick__ext", "els => els.map(e => ({href:e.getAttribute('href'), target:e.getAttribute('target'), rel:e.getAttribute('rel'), text:e.innerText.trim(), inButton: !!e.closest('button')}))")
    expect_home = []
    for pid in profiles.keys():
        p = profiles[pid]
        expect_home.append(brand_of(snapshot, p["category"], p["name"])["gr_url"])
    page.click("#tab-tech")
    page.wait_for_timeout(100)
    ext_all = page.eval_on_selector_all(".pick__ext", "els => els.map(e => ({href:e.getAttribute('href'), target:e.getAttribute('target'), rel:e.getAttribute('rel'), text:e.innerText.trim(), inButton: !!e.closest('button')}))")
    page.click("#tab-company")
    check("v5 home: all 18 company cards have a clean 'GenRank 원본 ↗' link (real gr_url, _blank noopener, not inside the button)",
          len(ext_all) == 18 and sorted(e["href"] for e in ext_all) == sorted(expect_home)
          and all(e["text"] == "GenRank 원본 ↗" and e["target"] == "_blank" and "noopener" in (e["rel"] or "") and not e["inButton"] for e in ext_all),
          ext_all[:3])
    check("v5 home fresh visit: prep hub shows the slim empty hint (no clutter, 6 cards still above the fold)",
          page.is_visible("#prephub-empty") and "내 면접 준비함" in page.inner_text("#prep-hub")
          and page.locator("#btn-review-home").count() == 0
          and page.evaluate("() => Array.from(document.querySelectorAll('#panel-company .pick')).every(c => c.getBoundingClientRect().bottom <= 800)"))
    overlap = page.evaluate("""() => Array.from(document.querySelectorAll('.pickcard')).slice(0, 6).map(card => {
        const ext = card.querySelector('.pick__ext').getBoundingClientRect();
        const go = card.querySelector('.pick__go').getBoundingClientRect();
        const box = card.getBoundingClientRect();
        const inter = !(ext.right <= go.left || ext.left >= go.right || ext.bottom <= go.top || ext.top >= go.bottom);
        return inter || ext.right > box.right + 1 || ext.bottom > box.bottom + 1 || ext.left < box.left;
    })""")
    check("v5 home: 'GenRank 원본 ↗' link sits cleanly inside each card without overlapping '시작하기 →'",
          len(overlap) == 6 and not any(overlap), overlap)

    # ---------------------------------------------- B. SK하이닉스 full v5 flow
    page.click('button.pick[data-company-id="sk-hynix"]')
    page.wait_for_selector("#quiz-question")
    page.mouse.move(640, 8)
    q1_correct = profiles["sk-hynix"]["q1"]["choices"][profiles["sk-hynix"]["q1"]["answer"]]
    q1_texts = choice_texts(page)
    click_choice(page, next(t for t in q1_texts if t != q1_correct))
    page.wait_for_timeout(120)
    page.click("#btn-next")
    page.wait_for_timeout(120)
    click_choice(page, sam["name"])
    page.click("#btn-next")
    page.wait_for_timeout(120)
    click_choice(page, trend_option(sk))
    page.click("#btn-next")
    page.wait_for_timeout(120)
    click_choice(page, profiles["sk-hynix"]["q4"]["choices"][profiles["sk-hynix"]["q4"]["answer"]])
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(300)

    insight_txt = page.inner_text("#block-insight")
    check("v5 result: 데이터로 찾은 면접 포인트 block labeled GenRank 실측 + exact one-liner from snapshot (39개 · 33.0점 · 26.0%)",
          "데이터로 찾은 면접 포인트" in insight_txt and "GenRank 실측" in insight_txt
          and page.inner_text("#insight-line").strip() == ins["line"], page.inner_text("#insight-line"))
    bars = page.eval_on_selector_all("#insight-bars .cmpbar", "els => els.map(e => ({name: e.querySelector('.cmpbar__name').innerText, val: e.querySelector('.cmpbar__val').innerText, w: e.querySelector('.cmpbar__fill').style.width, self: e.classList.contains('is-self'), bg: getComputedStyle(e.querySelector('.cmpbar__fill')).backgroundColor}))")
    check("v5 result: inline comparison bars (self coral + 2 peers) match the snapshot scores & widths",
          len(bars) == 3 and [b["val"] for b in bars] == [f"{r['score']:.1f}점" for r in ins["rows"]]
          and [b["w"] for b in bars] == [f"{r['width']}%" for r in ins["rows"]]
          and [b["name"].replace(" (내 지원)", "") for b in bars] == [r["name"] for r in ins["rows"]]
          and bars[0]["self"] and bars[0]["bg"] == "rgb(224, 90, 43)" and not bars[1]["self"] and bars[1]["bg"] != "rgb(224, 90, 43)", bars)
    chips = page.eval_on_selector_all("#insight-evidence .evchip", "els => els.map(e => e.innerText.trim())")
    expect_chips = [
        f"지난주 대비 {ins['sd_text']}",
        f"이번 주 1위 · {ins['trend']}",
        "‘Samsung Electronics’ 답변 39개 동반 언급",
        f"AI 6곳 중 {ins['both']}곳이 두 회사 모두 언급",
        "2위 ‘애플’와 9.1점 차",
    ]
    check("v5 result: evidence chips show WoW ▲/▼/유지, co-mention answers, AI 6곳 동시 언급 수, neighbor gap",
          chips == expect_chips, chips)
    sub = page.inner_text("#block-insight .insight__sub")
    check("v5 result: insight footnote says computed from GenRank 실측 측정 주 2026-12-20 with 새 API 호출 없음",
          "측정 주 2026-12-20" in sub and "새 API 호출 없음" in sub, sub)

    # next steps
    check("v5 result next steps: ① 틀린 문제 1개 다시 풀기 button + ② Samsung Electronics 퀴즈 button + ③ 1줄 메모 textarea",
          page.inner_text("#btn-review-wrong").strip() == "틀린 문제 1개 다시 풀기 →"
          and page.locator("#next-rival .rival-challenge").count() >= 1
          and page.inner_text("#btn-rival-0").strip() == "Samsung Electronics 퀴즈 →"
          and page.get_attribute("#btn-rival-0", "data-brand-id") == sam["id"]
          and page.is_visible("#prep-note"))

    # memo auto-save
    memo = "D램·HBM에 집중하고, 종합 전자인 경쟁사와 차별점으로 답한다"
    page.fill("#prep-note", memo)
    page.wait_for_timeout(500)
    note_status = page.inner_text("#note-status")
    stored = page.evaluate(f"() => JSON.parse(localStorage.getItem('{STORE_KEY}') || '{{}}')")
    check("v5 memo: textarea input auto-saves to localStorage (notes.sk-hynix) and shows 저장됨 토스트/status",
          "저장됨" in note_status and stored.get("notes", {}).get("sk-hynix", {}).get("text") == memo
          and page.inner_text("#toast").strip() == "메모 저장됨", (note_status, stored.get("notes")))

    # prep save + D-day + checklist
    page.click("#btn-save-prep")
    page.wait_for_timeout(200)
    check("v5 prep: [내 준비함에 저장] saves prep item and toggles to 저장됨 ✓ status",
          "내 준비함에 저장됨 ✓" in page.inner_text("#btn-save-prep") and "저장됨" in page.inner_text("#prep-status")
          and "sk-hynix" in page.evaluate(f"() => JSON.parse(localStorage.getItem('{STORE_KEY}') || '{{}}').prep || {{}}") )
    exam = page.evaluate("""() => { const d = new Date(Date.now() + 9*3600*1000 + 5*86400000);
        const y = d.getUTCFullYear(), m = String(d.getUTCMonth() + 1).padStart(2, '0'), dd = String(d.getUTCDate()).padStart(2, '0');
        return `${y}-${m}-${dd}`; }""")
    page.fill("#prep-date", exam)
    page.dispatch_event("#prep-date", "change")
    page.wait_for_timeout(200)
    check("v5 prep: interview date input computes D-day (오늘+5일 → 면접 D-5) and saves examDate",
          norm(page.inner_text("#prep-dday")) == "면접 D-5"
          and page.evaluate(f"() => JSON.parse(localStorage.getItem('{STORE_KEY}')).prep['sk-hynix'].examDate") == exam,
          page.inner_text("#prep-dday"))
    labels = page.eval_on_selector_all("#prep-checklist .prep__check span", "els => els.map(e => e.innerText.trim())")
    check("v5 prep: checklist has the 3 saved items (핵심 사업 암기 / 경쟁사 차별점 정리 / 모의 질문 답변 작성)",
          labels == ["핵심 사업 암기", "경쟁사 차별점 정리", "모의 질문 답변 작성"], labels)
    page.check("#prep-chk-core")
    page.wait_for_timeout(120)
    p1 = page.inner_text("#prep-progress")
    page.check("#prep-chk-rival")
    page.check("#prep-chk-answer")
    page.wait_for_timeout(120)
    p3 = page.inner_text("#prep-progress")
    page.uncheck("#prep-chk-answer")
    page.wait_for_timeout(120)
    p2 = page.inner_text("#prep-progress")
    chk = page.evaluate(f"() => JSON.parse(localStorage.getItem('{STORE_KEY}')).prep['sk-hynix'].checklist")
    check("v5 prep: checklist check state persists (1/3 → 3/3 준비 완료! → 2/3) in localStorage",
          "1 / 3" in p1 and "3 / 3 — 준비 완료!" in p3 and "2 / 3" in p2 and chk == {"core": True, "rival": True, "answer": False}, (p1, p3, p2, chk))
    check("v5 prep: first attempt shows '첫 풀이 기록이에요' previous-record note",
          "첫 풀이 기록이에요" in page.inner_text("#prep-prev"), page.inner_text("#prep-prev"))

    # back home: hub shows 이어하기 + 복습할 오답 badge
    page.click("#btn-other")
    page.wait_for_timeout(250)
    hub = page.inner_text("#prep-hub")
    check("v5 home (return visit): prep hub shows saved company, D-5 chip, 체크 2/3, 지난 기록 3/4, 메모 있음 + 이어서 준비",
          "내 면접 준비함" in hub and "SK하이닉스" in hub and norm(page.inner_text("#hub-dday-sk-hynix")) == "면접 D-5"
          and "체크 2/3" in hub and "지난 기록 3/4" in hub and "메모 있음" in hub and page.is_visible("#btn-prep-open-sk-hynix"), hub)
    check("v5 home: '복습할 오답 N개' badge/button is visible at the top (1 wrong answer saved)",
          page.is_visible("#btn-review-home") and "복습할 오답 1개 →" in norm(page.inner_text("#btn-review-home")), page.inner_text("#btn-review-home"))

    # reload: localStorage persists
    page.reload(wait_until="networkidle")
    page.wait_for_timeout(250)
    check("v5 localStorage: after reload the hub still shows the same saved prep + 오답 badge",
          "SK하이닉스" in page.inner_text("#prep-hub") and norm(page.inner_text("#hub-dday-sk-hynix")) == "면접 D-5"
          and "복습할 오답 1개 →" in norm(page.inner_text("#btn-review-home")))

    # 이어서 준비 -> restored result with memo/date/checklist
    page.click("#btn-prep-open-sk-hynix")
    page.wait_for_selector("#result-view .scorebadge", timeout=6000)
    page.wait_for_timeout(250)
    check("v5 이어서 준비: restores the saved result card (3/4) with memo, interview date, checklist state and restored note",
          page.inner_text("#result-score").strip() == "3 / 4" and page.input_value("#prep-note") == memo
          and page.input_value("#prep-date") == exam and page.is_checked("#prep-chk-core") and page.is_checked("#prep-chk-rival")
          and not page.is_checked("#prep-chk-answer") and "저장된 결과를 다시 보고 있어요" in page.inner_text("#prep-prev"), page.inner_text("#prep-prev"))

    # 다시 풀기 → 4/4 with previous record comparison + 0 wrong emphasises rival challenge
    page.click("#btn-again")
    page.wait_for_selector("#quiz-question")
    click_choice(page, q1_correct)
    page.click("#btn-next")
    page.wait_for_timeout(100)
    click_choice(page, sam["name"])
    page.click("#btn-next")
    page.wait_for_timeout(100)
    click_choice(page, trend_option(sk))
    page.click("#btn-next")
    page.wait_for_timeout(100)
    click_choice(page, profiles["sk-hynix"]["q4"]["choices"][profiles["sk-hynix"]["q4"]["answer"]])
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(300)
    prev_txt = page.inner_text("#prep-prev")
    check("v5 previous record comparison: 지난 풀이(측정 주 2026-12-20) 3/4 → 이번 4/4 (+1문제) · 순위 유지",
          "지난 풀이(측정 주 2026-12-20): 3/4" in prev_txt and "이번: 4/4 (+1문제)" in prev_txt and "1위 유지" in prev_txt, prev_txt)
    check("v5 0 wrong: shows '경쟁사 퀴즈로 이동' emphasis — #next-wrong-empty + primary rival challenge button",
          page.is_visible("#next-wrong-empty") and "경쟁사 퀴즈로 이동" in page.inner_text("#next-wrong-empty")
          and page.locator("#btn-review-wrong").count() == 0
          and "btn--primary" in (page.get_attribute("#btn-rival-0", "class") or "")
          and page.inner_text("#btn-rival-0").strip() == "경쟁사 퀴즈로 이동: Samsung Electronics 퀴즈 →",
          (page.inner_text("#next-wrong-empty"), page.inner_text("#btn-rival-0")))

    # 경쟁사 바로 도전 → Samsung Electronics quiz starts immediately
    page.click("#btn-rival-0")
    page.wait_for_selector("#quiz-question")
    check("v5 경쟁사 바로 도전: clicking Samsung Electronics 퀴즈 starts that rival's quiz immediately (1 / 4)",
          page.inner_text(".quiz__co").strip() == "Samsung Electronics" and page.inner_text("#quiz-count").strip() == "1 / 4"
          and "company=samsung-electronics" in page.url, (page.inner_text(".quiz__co"), page.url))

    # Samsung Electronics: Q1 wrong → 틀린 문제만 바로 다시 풀기 → review → wrong cleared
    sam_prof = profiles["samsung-electronics"]
    sam_q1_correct = sam_prof["q1"]["choices"][sam_prof["q1"]["answer"]]
    sam_q1_texts = choice_texts(page)
    click_choice(page, next(t for t in sam_q1_texts if t != sam_q1_correct))
    page.wait_for_timeout(120)
    page.click("#btn-next")
    page.wait_for_timeout(120)
    click_choice(page, sam["co_top"]["name"])
    page.click("#btn-next")
    page.wait_for_timeout(120)
    click_choice(page, trend_option(sam))
    page.click("#btn-next")
    page.wait_for_timeout(120)
    click_choice(page, sam_prof["q4"]["choices"][sam_prof["q4"]["answer"]])
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(250)
    check("v5 Samsung Electronics result: 3/4, insight one-liner says SK하이닉스가 33.0점(20.6%) 앞서요 (behind case)",
          "‘SK하이닉스’가 33.0점(20.6%) 앞서요" in page.inner_text("#insight-line"), page.inner_text("#insight-line"))
    page.click("#btn-review-wrong")
    page.wait_for_selector("#quiz-question")
    check("v5 틀린 문제만 바로 다시 풀기: opens a 1 / 1 오답 복습 quiz for the wrong question",
          page.inner_text("#quiz-count").strip() == "1 / 1" and "오답 복습" in page.inner_text(".quiz__co")
          and "오답 복습 ·" in page.inner_text("#quiz-kicker")
          and page.inner_text("#quiz-question").strip() == sam_prof["q1"]["question"]
          and page.inner_text("#btn-next").strip() == "다음 문제", (page.inner_text("#quiz-count"), page.inner_text("#quiz-kicker")))
    click_choice(page, sam_q1_correct)
    page.wait_for_timeout(150)
    check("v5 오답 복습: correct answer unlocks '복습 결과 보기'", page.inner_text("#btn-next").strip() == "복습 결과 보기")
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(200)
    check("v5 오답 복습 완료: 1 / 1 + 복습할 오답을 모두 지웠어요 + 홈으로; wrong queue is empty in localStorage",
          page.inner_text("#result-score").strip() == "1 / 1" and "오답 복습 완료" in page.inner_text("#result-view")
          and "복습할 오답을 모두 지웠어요!" in page.inner_text("#result-comment")
          and page.is_visible("#btn-review-home-go")
          and page.evaluate(f"() => Object.keys(JSON.parse(localStorage.getItem('{STORE_KEY}')).wrong || {{}}).length") == 0)
    page.click("#btn-review-home-go")
    page.wait_for_timeout(200)
    check("v5 home after review: 오답 badge disappears (0 wrong), hub still lists SK하이닉스; Samsung 3/4 attempt kept in localStorage",
          page.locator("#btn-review-home").count() == 0 and "SK하이닉스" in page.inner_text("#prep-hub")
          and page.evaluate(f"() => JSON.parse(localStorage.getItem('{STORE_KEY}')).attempts['samsung-electronics'][0].quizScore") == 3)
    check("v5 desktop v5 flow: no JS errors", not errors, errors)
    page.close()
    ctx.close()

    # ---------------------------------------------- C. home wrong-review queue (quit mid-quiz) + generic/salady insight
    ctx2 = browser.new_context(viewport={"width": 1280, "height": 800})
    p2 = ctx2.new_page()
    e2: list[str] = []
    p2.on("pageerror", lambda e: e2.append(str(e)))
    p2.goto(base + "/index.html", wait_until="networkidle")
    p2.click('button.pick[data-company-id="sk-hynix"]')
    p2.wait_for_selector("#quiz-question")
    click_choice(p2, next(t for t in choice_texts(p2) if t != q1_correct))
    p2.wait_for_timeout(100)
    p2.click("#btn-quit")
    p2.wait_for_timeout(200)
    check("v5 wrong queue: a wrong answer is saved immediately (even quitting mid-quiz) → home shows '복습할 오답 1개'",
          p2.is_visible("#btn-review-home") and "복습할 오답 1개 →" in norm(p2.inner_text("#btn-review-home")), p2.inner_text("#btn-review-home"))
    p2.click("#btn-review-home")
    p2.wait_for_selector("#quiz-question", timeout=6000)
    check("v5 home 오답 복습: loads the wrong question from localStorage at 1 / 1",
          p2.inner_text("#quiz-count").strip() == "1 / 1" and p2.inner_text("#quiz-question").strip() == profiles["sk-hynix"]["q1"]["question"])
    click_choice(p2, q1_correct)
    p2.wait_for_timeout(120)
    p2.click("#btn-next")
    p2.wait_for_selector("#result-view .scorebadge")
    p2.wait_for_timeout(150)
    check("v5 home 오답 복습: answering correctly clears the queue (복습할 오답을 모두 지웠어요!)",
          "복습할 오답을 모두 지웠어요!" in p2.inner_text("#result-comment")
          and p2.evaluate(f"() => Object.keys(JSON.parse(localStorage.getItem('{STORE_KEY}') || '{{}}').wrong || {{}}).length") == 0)

    # generic entity without co_top: 샐러디 (순위 이웃 fallback insight, no fabricated rival)
    salad = brand_of(snapshot, "services-restaurant-brands", "샐러디")
    s_ins = expected_insight(snapshot, "services-restaurant-brands", "샐러디")
    p2.goto(base + "/c/services-restaurant-brands/?company=" + salad["id"], wait_until="networkidle")
    p2.wait_for_selector("#quiz-question")
    for _ in range(4):
        p2.locator("#quiz-choices .choice").first.click()
        p2.wait_for_timeout(70)
        p2.click("#btn-next")
        p2.wait_for_timeout(100)
    p2.wait_for_selector("#result-view .scorebadge")
    p2.wait_for_timeout(250)
    check("v5 generic no-co_top entity (샐러디): insight falls back to 순위 이웃 with real numbers (no fabricated rival)",
          "같은 카테고리 순위 이웃" in p2.inner_text("#insight-line") and p2.inner_text("#insight-line").strip() == s_ins["line"]
          and "순위 이웃" in p2.inner_text("#next-rival")
          and p2.locator("#insight-bars .cmpbar").count() >= 2, p2.inner_text("#insight-line"))
    check("v5 generic flow: no JS errors", not e2, e2)
    p2.close()
    ctx2.close()

    # ---------------------------------------------- D. error / loading / offline / localStorage-disabled UI
    ctx3 = browser.new_context(viewport={"width": 1280, "height": 800})
    p3 = ctx3.new_page()
    e3: list[str] = []
    p3.on("pageerror", lambda e: e3.append(str(e)))
    p3.goto(base + "/index.html?company=invalid-xyz", wait_until="networkidle")
    p3.wait_for_selector("#picker-state.statepanel--error", timeout=6000)
    check("v5 invalid company: friendly error panel with [다시 시도] / [홈으로] buttons",
          "회사를 찾지 못했어요" in p3.inner_text("#picker-state") and "invalid-xyz" in p3.inner_text("#picker-state")
          and p3.inner_text("#picker-retry").strip() == "다시 시도" and p3.inner_text("#picker-home").strip() == "홈으로",
          p3.inner_text("#picker-state"))
    p3.click("#picker-home")
    p3.wait_for_timeout(200)
    check("v5 invalid company [홈으로]: clears the error panel and the ?company= query",
          p3.locator("#picker-state").count() == 0 and "company=" not in p3.url, p3.url)
    p3.close()

    # loading skeleton while snapshot is slow
    pl = ctx3.new_page()
    el: list[str] = []
    pl.on("pageerror", lambda e: el.append(str(e)))

    def slow_handler(route):
        import time as _t
        _t.sleep(0.9)
        route.continue_()

    pl.route("**/data/snapshot.json", slow_handler)
    pl.goto(base + "/index.html", wait_until="domcontentloaded")
    pl.wait_for_selector("#notice-root .notice--loading", timeout=3000)
    load_txt = pl.inner_text("#notice-root .notice--loading")
    pl.wait_for_timeout(1300)
    check("v5 loading state: slow snapshot shows a clean '확인하는 중' spinner notice, then clears once loaded",
          "확인하는 중" in load_txt and pl.locator("#notice-root .notice--loading").count() == 0 and not el, (load_txt, el))
    pl.close()

    # deep link not on this page -> loading skeleton -> quiz starts
    pd = ctx3.new_page()
    ed: list[str] = []
    pd.on("pageerror", lambda e: ed.append(str(e)))
    held: list = []
    pd.route("**/data/snapshot.json", lambda route: held.append(route))
    pd.goto(base + "/index.html?company=%EB%B2%84%EA%B1%B0%ED%82%B9", wait_until="domcontentloaded")
    pd.wait_for_selector("#picker-state.statepanel--loading", timeout=3000)
    has_skel = pd.locator("#picker-state .skel__bar").count() >= 2 and "찾는 중" in pd.inner_text("#picker-state")
    if held:
        held[0].continue_()
    pd.wait_for_selector("#quiz-question", timeout=6000)
    check("v5 loading skeleton: ?company=버거킹 (not embedded on home) shows skeleton, then resolves from snapshot and starts quiz",
          has_skel and pd.inner_text(".quiz__co").strip() == "버거킹" and not ed, (has_skel, ed))
    pd.close()

    # snapshot fetch failure + 다시 시도 / 홈으로, quiz still works offline
    pf = ctx3.new_page()
    ef: list[str] = []
    pf.on("pageerror", lambda e: ef.append(str(e)))
    pf.route("**/data/snapshot.json", lambda route: route.abort())
    pf.goto(base + "/index.html", wait_until="domcontentloaded")
    pf.wait_for_selector("#notice-root .notice--error", timeout=6000)
    err_txt = pf.inner_text("#notice-root .notice--error")
    err_btns = pf.eval_on_selector_all("#notice-root .notice__action", "els => els.map(e => e.innerText.trim())")
    pf.click('button.pick[data-company-id="sk-hynix"]')
    pf.wait_for_selector("#quiz-question", timeout=4000)
    check("v5 snapshot fetch failure: error notice with [다시 시도] / [홈으로]; embedded data still starts the quiz offline",
          "최신 스냅샷 확인 실패" in err_txt and err_btns[:2] == ["다시 시도", "홈으로"]
          and pf.inner_text("#quiz-count").strip() == "1 / 4" and not ef, (err_txt, err_btns, ef))
    pf.close()

    # snapshot parse error (bad JSON)
    pj = ctx3.new_page()
    pj.route("**/data/snapshot.json", lambda route: route.fulfill(status=200, content_type="application/json", body="{not json"))
    pj.goto(base + "/index.html", wait_until="domcontentloaded")
    pj.wait_for_selector("#notice-root .notice--error", timeout=6000)
    j_txt = pj.inner_text("#notice-root .notice--error")
    j_btns = pj.eval_on_selector_all("#notice-root .notice__action", "els => els.map(e => e.innerText.trim())")
    check("v5 snapshot parse error: friendly JSON-error notice with [다시 시도] / [홈으로]",
          "JSON" in j_txt and j_btns[:2] == ["다시 시도", "홈으로"], (j_txt, j_btns))
    pj.close()
    ctx3.close()

    # localStorage disabled -> no crash, friendly notice with 다시 시도/홈으로, quiz still works
    ctx4 = browser.new_context(viewport={"width": 1280, "height": 800})
    ctx4.add_init_script("try { Storage.prototype.setItem = function () { throw new DOMException('denied', 'SecurityError'); }; } catch (e) {}")
    ps = ctx4.new_page()
    es: list[str] = []
    ps.on("pageerror", lambda e: es.append(str(e)))
    ps.goto(base + "/index.html", wait_until="networkidle")
    ps.wait_for_timeout(250)
    st_txt = ps.inner_text("#storage-state")
    check("v5 localStorage disabled: friendly error panel with [다시 시도] / [홈으로], no JS errors",
          "저장 기능을 쓸 수 없어요" in st_txt and "localStorage" in st_txt
          and ps.inner_text("#storage-retry").strip() == "다시 시도" and ps.inner_text("#storage-home").strip() == "홈으로"
          and not es, (st_txt[:120], es))
    check("v5 localStorage disabled: prep hub explains storage is off instead of breaking",
          "저장 기능(localStorage)을 쓸 수 없어" in ps.inner_text("#prep-hub"))
    ps.click('button.pick[data-company-id="sk-hynix"]')
    ps.wait_for_selector("#quiz-question")
    for _ in range(4):
        ps.locator("#quiz-choices .choice").first.click()
        ps.wait_for_timeout(70)
        ps.click("#btn-next")
        ps.wait_for_timeout(100)
    ps.wait_for_selector("#result-view .scorebadge")
    ps.wait_for_timeout(250)
    ps.fill("#prep-note", "저장소 꺼진 상태 메모")
    ps.wait_for_timeout(450)
    ps.click("#btn-save-prep")
    ps.wait_for_timeout(150)
    check("v5 localStorage disabled: quiz → result → insight/next/prep blocks still render; save explains it could not persist",
          ps.is_visible("#block-insight") and ps.is_visible("#block-next") and ps.is_visible("#block-prep")
          and "저장하지 못했어요" in ps.inner_text("#prep-status") and "저장하지 못했어요" in ps.inner_text("#note-status")
          and not es, (ps.inner_text("#prep-status"), ps.inner_text("#note-status"), es))
    ps.click("#btn-other")
    ps.wait_for_timeout(200)
    check("v5 localStorage disabled: returning home keeps app alive (no JS errors, panel still explains)",
          ps.is_visible("#home-view") and "저장 기능을 쓸 수 없어요" in ps.inner_text("#storage-state") and not es, es)
    ps.close()
    ctx4.close()

    # ---------------------------------------------- E. mobile 390x844: v5 hub + result blocks overflow 0
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = mctx.new_page()
    me: list[str] = []
    mp.on("pageerror", lambda e: me.append(str(e)))
    mp.goto(base + "/index.html", wait_until="networkidle")
    assert_no_overflow(mp, "v5 mobile home (fresh)")
    mext = mp.evaluate("""() => Array.from(document.querySelectorAll('#panel-company .pickcard')).map(card => {
        const ext = card.querySelector('.pick__ext').getBoundingClientRect();
        const box = card.getBoundingClientRect();
        return ext.right <= box.right + 1 && ext.left >= box.left && ext.bottom <= box.bottom + 1;
    })""")
    check("v5 mobile home: 6 company cards include 'GenRank 원본 ↗' fully inside the card (no overflow)",
          mp.locator("#panel-company .pick__ext").count() == 6 and all(mext), mext)
    mp.click('button.pick[data-company-id="sk-hynix"]')
    mp.wait_for_selector("#quiz-question")
    profile = profiles["sk-hynix"]
    click_choice(mp, profile["q1"]["choices"][profile["q1"]["answer"]])
    mp.click("#btn-next")
    mp.wait_for_timeout(100)
    click_choice(mp, sam["name"])
    mp.click("#btn-next")
    mp.wait_for_timeout(100)
    click_choice(mp, trend_option(sk))
    mp.click("#btn-next")
    mp.wait_for_timeout(100)
    click_choice(mp, profile["q4"]["choices"][profile["q4"]["answer"]])
    mp.click("#btn-next")
    mp.wait_for_selector("#result-view .scorebadge")
    mp.wait_for_timeout(400)
    assert_no_overflow(mp, "v5 mobile result (insight/next/prep blocks)")
    check("v5 mobile result: 4/4 + insight block, comparison bars (3), next steps (3), prep block all visible with no overflow",
          mp.inner_text("#result-score").strip() == "4 / 4" and mp.is_visible("#block-insight")
          and mp.locator("#insight-bars .cmpbar").count() == 3 and mp.locator("#nextlist .nextitem, .nextlist .nextitem").count() == 3
          and mp.is_visible("#block-prep") and mp.is_visible("#prep-note"))
    mp.fill("#prep-date", "2026-12-26")
    mp.dispatch_event("#prep-date", "change")
    mp.check("#prep-chk-core")
    mp.fill("#prep-note", "모바일 메모")
    mp.wait_for_timeout(450)
    mp.click("#btn-save-prep")
    mp.wait_for_timeout(200)
    mp.click("#btn-other")
    mp.wait_for_timeout(300)
    assert_no_overflow(mp, "v5 mobile home (prep hub)")
    check("v5 mobile home: prep hub with saved company + D-day + checklist + 이어서 준비 renders with no overflow",
          mp.is_visible("#prep-hub") and "SK하이닉스" in mp.inner_text("#prep-hub") and "면접 D-5" in mp.inner_text("#prep-hub")
          and "체크 1/3" in mp.inner_text("#prep-hub") and mp.is_visible("#btn-prep-open-sk-hynix")
          and not me, me)
    mp.close()
    mctx.close()

def expected_cross(snapshot: dict, cat_key: str, brand_name: str) -> dict:
    """Recompute the v6 cross insights (AI 6곳 언급 편차 + 최근 4주 점수 추세) from the snapshot."""
    cats = {c["key"]: c for c in snapshot["categories"]}
    brand = next(b for b in cats[cat_key]["pool"] if b["name"] == brand_name)
    out: dict = {}
    surfs = [s for s in brand.get("surfaces", []) if s.get("label") and isinstance(s.get("mentions"), (int, float))]
    if len(surfs) >= 2:
        total = sum(s["mentions"] for s in surfs)
        avg = total / len(surfs)
        mx, mn = surfs[0], surfs[0]
        for s in surfs:
            if s["mentions"] > mx["mentions"]:
                mx = s
            if s["mentions"] < mn["mentions"]:
                mn = s
        active = sum(1 for s in surfs if s["mentions"] >= avg)
        spread = mx["mentions"] - mn["mentions"]
        out["ai"] = {
            "total": len(surfs), "active": active, "low": len(surfs) - active, "spread": spread, "max": mx, "min": mn,
            "line": (f"AI {len(surfs)}곳 중 {active}곳은 적극 언급, {len(surfs) - active}곳은 상대적으로 낮음 (편차 {spread}건)"
                     if spread else f"AI {len(surfs)}곳 모두 {mx['mentions']}회 언급 (편차 0건)"),
            "detail": (f"가장 많이 {mx['label']} {mx['mentions']}회 · 가장 적게 {mn['label']} {mn['mentions']}회"
                       if spread else "AI별 언급 횟수가 같아 편차가 없어요."),
        }
    hist = [p for p in brand.get("history", []) if p.get("week_start") and isinstance(p.get("score"), (int, float))]
    if len(hist) >= 2:
        pts = hist[-4:]
        first, last = pts[0], pts[-1]
        delta = last["score"] - first["score"]
        delta_txt = f"+{delta:.1f}점" if delta > 0.05 else (f"-{abs(delta):.1f}점" if delta < -0.05 else "0.0점")

        def mmdd(ws: str) -> str:
            parts = ws.split("-")
            d = int(parts[2])
            return f"{int(parts[1])}.{d:02d}"

        scores = [p["score"] for p in pts]
        lo, hi = min(scores), max(scores)
        span = hi - lo
        coords = []
        for i, s in enumerate(scores):
            x = 10 + (240 * i) / (len(pts) - 1)
            y = 12 + 32 * (1 - (s - lo) / span) if span > 0.0001 else 12 + 16
            coords.append((round(x * 10) / 10, round(y * 10) / 10))
        weeks = [mmdd(p["week_start"]) for p in pts]
        out["trend4"] = {
            "points": pts, "first": first, "last": last, "delta": delta, "delta_text": delta_txt,
            "range": f"{first['score']:.1f} → {last['score']:.1f}", "weeks": weeks, "coords": coords,
            "aria": "최근 4주 점수 추세: " + " → ".join(f"{w} {p['score']:.1f}점" for w, p in zip(weeks, pts)) + f" ({delta_txt})",
        }
    return out


def run_v6_tests(browser, base: str, snapshot: dict, profiles: dict, cats: dict) -> None:
    """v6: first-visit revisit bar, AI 6곳 언급 편차, 4-week sparkline SVG, silent omission, mobile polish."""
    STORE_KEY = "ai-interview-quiz:v5:store"
    sk = brand_of(snapshot, "orgs-companies", "SK하이닉스")
    sam = brand_of(snapshot, "orgs-companies", "Samsung Electronics")
    cross = expected_cross(snapshot, "orgs-companies", "SK하이닉스")
    ai, t4 = cross["ai"], cross["trend4"]

    # ---------------------------------------------- A. fresh home: revisit hint bar -> saved prep card
    ctx = browser.new_context(viewport={"width": 1280, "height": 800})
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/index.html", wait_until="networkidle")
    page.wait_for_timeout(250)
    rev = page.evaluate("""() => { const e = document.querySelector('#prephub-revisit'); if (!e) return null;
        const b = e.getBoundingClientRect(); const hub = document.querySelector('#prep-hub').getBoundingClientRect();
        const tabs = document.querySelector('.tabs').getBoundingClientRect();
        const cards = Array.from(document.querySelectorAll('#panel-company .pick')).map(c => c.getBoundingClientRect().bottom);
        return { text: e.innerText.trim(), visible: !!(e.offsetWidth || e.offsetHeight),
                 insideHub: b.top >= hub.top && b.bottom <= hub.bottom, aboveTabs: b.bottom <= tabs.top + 1,
                 maxCardBottom: Math.round(Math.max(...cards)) }; }""")
    check("v6 home fresh visit: slim 1-line revisit hint bar (틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics) above the cards",
          rev is not None and rev["visible"] and rev["text"] == "틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics"
          and rev["insideHub"] and rev["aboveTabs"] and rev["maxCardBottom"] <= 800 and not errors, (rev, errors))
    check("v6 home fresh visit: prep hub visible with the revisit line while no prep is saved",
          page.is_visible("#prep-hub") and page.locator("#btn-review-home").count() == 0 and page.locator(".prepitem").count() == 0)

    page.click('button.pick[data-company-id="sk-hynix"]')
    page.wait_for_selector("#quiz-question")
    play_profile(page, profiles["sk-hynix"], sam["name"], trend_option(sk))
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(350)

    # ---------------------------------------------- B. cross-model insight
    ai_txt = norm(page.inner_text("#insight-ai-spread"))
    check("v6 result: AI 6곳 언급 편차 card matches snapshot (active/low/spread + max/min AI) and adds the interview tip",
          page.inner_text("#ai-spread-line").strip() == ai["line"] and page.inner_text("#ai-spread-detail").strip() == ai["detail"]
          and "면접 전 공식 보도·기술 블로그 요약으로 낮은 AI 언급을 보완해 두세요." in ai_txt,
          (page.inner_text("#ai-spread-line"), page.inner_text("#ai-spread-detail")))
    tr_txt = norm(page.inner_text("#insight-trend4"))
    check("v6 result: 최근 4주 점수 추세 card shows exact range + delta from brand.history[] (last 4 weeks)",
          "최근 4주 점수 추세" in tr_txt and t4["range"] in tr_txt and t4["delta_text"] in tr_txt, tr_txt)
    spark = page.evaluate("""() => { const wrap = document.querySelector('#insight-spark'); if (!wrap) return null;
        const svg = wrap.querySelector('svg'); if (!svg) return null;
        const line = svg.querySelector('polyline.spark__line');
        const dots = Array.from(svg.querySelectorAll('circle.spark__dot'));
        const cs = line ? getComputedStyle(line) : null;
        return { vb: svg.getAttribute('viewBox'), role: svg.getAttribute('role'), aria: svg.getAttribute('aria-label'),
                 pts: line ? line.getAttribute('points') : '', stroke: cs ? cs.stroke : '', fill: cs ? cs.fill : '',
                 dots: dots.length, lastDot: dots.length ? dots[dots.length - 1].classList.contains('is-last') : false,
                 weeks: Array.from(document.querySelectorAll('#spark-weeks span')).map(s => s.innerText.trim()) }; }""")
    got_pts = [tuple(float(v) for v in pair.split(",")) for pair in spark["pts"].split()]
    pts_ok = len(got_pts) == len(t4["coords"]) and all(
        abs(g[0] - e[0]) <= 0.15 and abs(g[1] - e[1]) <= 0.15 for g, e in zip(got_pts, t4["coords"]))
    check("v6 result: inline SVG sparkline is 1-color coral, 4 plotted history points at the exact scaled positions, last dot filled",
          spark is not None and spark["vb"] == "0 0 260 54" and spark["role"] == "img" and pts_ok
          and spark["stroke"] == "rgb(224, 90, 43)" and spark["fill"] == "none" and spark["dots"] == len(t4["points"])
          and spark["lastDot"] and spark["weeks"] == t4["weeks"], (spark, t4["coords"]))
    check("v6 result: sparkline has an accessible aria-label with all 4 weeks + scores + delta",
          spark is not None and spark["aria"] == t4["aria"], spark["aria"] if spark else None)
    order = page.evaluate("""() => { const ins = document.querySelector('#block-insight');
        const cross = document.querySelector('#insight-cross'); const ev = document.querySelector('#insight-evidence');
        return { crossInInsight: !!cross && ins.contains(cross), beforeEv: !!(cross && ev && (cross.compareDocumentPosition(ev) & Node.DOCUMENT_POSITION_FOLLOWING)),
                 inCards: Array.from(document.querySelectorAll('#insight-cross .crosscard')).map(c => c.id) }; }""")
    check("v6 result: both cross cards sit inside 「데이터로 찾은 면접 포인트」 between the bars and the evidence chips",
          order["crossInInsight"] and order["beforeEv"] and order["inCards"] == ["insight-ai-spread", "insight-trend4"], order)

    # saving swaps the revisit bar for the prep card
    page.click("#btn-save-prep")
    page.wait_for_timeout(200)
    page.click("#btn-other")
    page.wait_for_timeout(250)
    check("v6 home after save: revisit hint bar gives way to the saved 내 면접 준비함 card",
          page.locator("#prephub-revisit").count() == 0 and page.locator("#prephub-empty").count() == 0
          and "SK하이닉스" in page.inner_text("#prep-hub") and page.is_visible("#btn-prep-open-sk-hynix"), page.inner_text("#prep-hub")[:120])
    check("v6 desktop flow: no JS errors", not errors, errors)
    page.close()
    ctx.close()

    # ---------------------------------------------- C. different brand (no hardcoding) + silent omission
    ctx2 = browser.new_context(viewport={"width": 1280, "height": 800})
    p2 = ctx2.new_page()
    e2: list[str] = []
    p2.on("pageerror", lambda e: e2.append(str(e)))
    salad = brand_of(snapshot, "services-restaurant-brands", "샐러디")
    s_cross = expected_cross(snapshot, "services-restaurant-brands", "샐러디")
    p2.goto(base + "/c/services-restaurant-brands/?company=" + salad["id"], wait_until="networkidle")
    p2.wait_for_selector("#quiz-question")
    for _ in range(4):
        p2.locator("#quiz-choices .choice").first.click()
        p2.wait_for_timeout(70)
        p2.click("#btn-next")
        p2.wait_for_timeout(100)
    p2.wait_for_selector("#result-view .scorebadge")
    p2.wait_for_timeout(250)
    s_ai, s_t4 = s_cross.get("ai"), s_cross.get("trend4")
    check("v6 generic brand (샐러디): cross insights recompute from its own snapshot row (not hardcoded SK하이닉스 numbers)",
          (s_ai is None or p2.inner_text("#ai-spread-line").strip() == s_ai["line"])
          and (s_t4 is None or (s_t4["range"] in p2.inner_text("#insight-trend4") and s_t4["delta_text"] in p2.inner_text("#insight-trend4")))
          and p2.locator("#insight-ai-spread").count() == (1 if s_ai else 0)
          and p2.locator("#insight-trend4").count() == (1 if s_t4 else 0) and not e2,
          (p2.inner_text("#block-insight")[:200], s_cross))
    p2.close()
    ctx2.close()

    ctx3 = browser.new_context(viewport={"width": 1280, "height": 800})
    p3 = ctx3.new_page()
    e3: list[str] = []
    p3.on("pageerror", lambda e: e3.append(str(e)))
    routed = json.loads(json.dumps(snapshot))
    for c in routed["categories"]:
        for b in c["pool"]:
            if b["name"] == "버거킹":
                b["surfaces"] = []
                b["history"] = []
    p3.route("**/data/snapshot.json", lambda route: route.fulfill(status=200, content_type="application/json", body=json.dumps(routed, ensure_ascii=False)))
    p3.goto(base + "/index.html?company=" + quote("버거킹"), wait_until="domcontentloaded")
    p3.wait_for_selector("#quiz-question", timeout=6000)
    for _ in range(4):
        p3.locator("#quiz-choices .choice").first.click()
        p3.wait_for_timeout(70)
        p3.click("#btn-next")
        p3.wait_for_timeout(100)
    p3.wait_for_selector("#result-view .scorebadge", timeout=6000)
    p3.wait_for_timeout(250)
    check("v6 missing data: brand without surfaces/history quietly omits both cross cards (insight line still renders, no errors)",
          p3.locator("#insight-cross").count() == 0 and p3.locator("#insight-ai-spread").count() == 0
          and p3.locator("#insight-trend4").count() == 0 and p3.is_visible("#insight-line") and not e3,
          (p3.locator("#insight-cross").count(), e3))
    p3.close()
    ctx3.close()

    # ---------------------------------------------- D. mobile 390x844 polish
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = mctx.new_page()
    me: list[str] = []
    mp.on("pageerror", lambda e: me.append(str(e)))
    mp.goto(base + "/index.html", wait_until="networkidle")
    mp.wait_for_timeout(300)
    assert_no_overflow(mp, "v6 mobile home (fresh)")
    mm = mp.evaluate("""() => {
        const box = s => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {t: Math.round(b.top), b: Math.round(b.bottom), l: Math.round(b.left), r: Math.round(b.right), w: Math.round(b.width), h: Math.round(b.height)}; };
        const cards = Array.from(document.querySelectorAll('#panel-company .pick'));
        const ext = document.querySelector('#panel-company .pick__ext').getBoundingClientRect();
        const card = document.querySelector('#panel-company .pickcard').getBoundingClientRect();
        const go = document.querySelector('#panel-company .pick__go').getBoundingClientRect();
        const overlap = !(ext.right <= go.left || ext.left >= go.right || ext.bottom <= go.top || ext.top >= go.bottom);
        return { cards: cards.map(c => { const b = c.getBoundingClientRect(); return {t: Math.round(b.top), l: Math.round(b.left), w: Math.round(b.width)}; }),
                 tab: box('.tab'), revisit: box('#prephub-revisit'), extH: Math.round(ext.height), extInCard: ext.left >= card.left && ext.right <= card.right + 1 && ext.bottom <= card.bottom + 1 && ext.top >= card.top,
                 extGoOverlap: overlap, revisitTxt: document.querySelector('#prephub-revisit').innerText.trim() }; }""")
    cols_ok = len(mm["cards"]) == 6 and mm["cards"][0]["t"] == mm["cards"][1]["t"] and mm["cards"][0]["l"] != mm["cards"][1]["l"] \
        and mm["cards"][2]["t"] > mm["cards"][0]["t"]
    check("v6 mobile home: 2-column company card grid, tabs ≥44px tall, revisit bar visible in 1 line",
          cols_ok and mm["tab"]["h"] >= 44 and mm["revisit"] is not None and mm["revisit"]["h"] <= 24
          and mm["revisitTxt"] == "틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics", mm)
    check("v6 mobile home: 'GenRank 원본 ↗' link has a comfortable hit area (≥28px) and never overlaps '시작하기 →'",
          mm["extH"] >= 28 and mm["extInCard"] and not mm["extGoOverlap"], mm)

    mp.click('button.pick[data-company-id="sk-hynix"]')
    mp.wait_for_selector("#quiz-question")
    mp.wait_for_timeout(150)
    quiz_m = mp.evaluate("""() => ({ choice: Math.min(...Array.from(document.querySelectorAll('#quiz-choices .choice')).map(e => e.getBoundingClientRect().height)),
        cta: document.querySelector('#btn-next').getBoundingClientRect().height,
        quit: document.querySelector('#btn-quit').getBoundingClientRect().height }) """)
    check("v6 mobile quiz: every choice button is a ≥44px tall touch target (plus CTA and quit links)",
          quiz_m["choice"] >= 44 and quiz_m["cta"] >= 44 and quiz_m["quit"] >= 44, quiz_m)
    play_profile(mp, profiles["sk-hynix"], sam["name"], trend_option(sk))
    mp.click("#btn-next")
    mp.wait_for_selector("#result-view .scorebadge")
    mp.wait_for_timeout(400)
    assert_no_overflow(mp, "v6 mobile result (cross insight + sparkline)")
    mp.evaluate("document.querySelector('#block-insight').scrollIntoView({block:'start'})")
    mp.wait_for_timeout(250)
    mob = mp.evaluate("""() => {
        const names = Array.from(document.querySelectorAll('#insight-bars .cmpbar__name')).map(e => ({ t: e.innerText.trim(), clipped: e.scrollWidth > e.clientWidth + 1, wrap: getComputedStyle(e).whiteSpace }));
        const svg = document.querySelector('#insight-spark svg'); const sb = svg ? svg.getBoundingClientRect() : null;
        const cards = Array.from(document.querySelectorAll('#insight-cross .crosscard')).map(c => { const b = c.getBoundingClientRect(); return { id: c.id, l: Math.round(b.left), r: Math.round(b.right), t: Math.round(b.top), b: Math.round(b.bottom) }; });
        const res = document.querySelector('#result-view').getBoundingClientRect();
        return { names, svg: sb ? { l: Math.round(sb.left), r: Math.round(sb.right), w: Math.round(sb.width), h: Math.round(sb.height) } : null,
                 cards, res: { l: Math.round(res.left), r: Math.round(res.right) },
                 weeks: Array.from(document.querySelectorAll('#spark-weeks span')).map(e => ({ t: e.innerText.trim(), r: Math.round(e.getBoundingClientRect().right) })) }; }""")
    check("v6 mobile result: comparison bar labels are fully shown (no ellipsis clipping) with value on the right",
          [n["t"] for n in mob["names"]] == ["SK하이닉스 (내 지원)", "애플", "Samsung Electronics"]
          and not any(n["clipped"] for n in mob["names"]) and all(n["wrap"] == "normal" for n in mob["names"]), mob["names"])
    check("v6 mobile result: sparkline SVG + both cross cards stay inside the result card and viewport",
          mob["svg"] is not None and mob["svg"]["l"] >= mob["res"]["l"] and mob["svg"]["r"] <= mob["res"]["r"] and mob["svg"]["w"] > 240
          and len(mob["cards"]) == 2 and all(c["l"] >= mob["res"]["l"] and c["r"] <= mob["res"]["r"] for c in mob["cards"])
          and mob["cards"][1]["t"] > mob["cards"][0]["b"]
          and [w["t"] for w in mob["weeks"]] == t4["weeks"] and all(w["r"] <= mob["res"]["r"] for w in mob["weeks"]),
          (mob["svg"], mob["cards"], mob["weeks"]))
    check("v6 mobile flow: no JS errors", not me, me)
    mp.close()
    mctx.close()


def run_v7_tests(browser, base: str, snapshot: dict, profiles: dict, cats: dict) -> None:
    """v7: 144 individual brand pages, brand-page quiz auto start, no-JS facts, mobile polish."""
    import build_site as bs

    slug_map = bs.build_slug_map(snapshot, {"profiles": profiles, "tabs": json.loads((ROOT / "src" / "company_profiles.json").read_text(encoding="utf-8"))["tabs"]})
    brand_rows = [(c, b, slug_map[(c["key"], b["id"])]) for c in snapshot["categories"] for b in c["pool"]]
    sk = brand_of(snapshot, "orgs-companies", "SK하이닉스")
    sam = brand_of(snapshot, "orgs-companies", "Samsung Electronics")
    trend_sk = trend_option(sk)
    sk_slug = slug_map[("orgs-companies", sk["id"])]
    sk_path = f"/c/orgs-companies/{sk_slug}/"

    # ---------------------------------------------- A. fresh desktop home: 18 brand page links
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                              permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(base + "/index.html", wait_until="networkidle")
    page.wait_for_timeout(250)
    exp_home_pages = [f"./c/{profiles[pid]['category']}/{slug_map[(profiles[pid]['category'], next(b['id'] for b in cats[profiles[pid]['category']]['pool'] if b['name'] == profiles[pid]['name']))]}/" for pid in list(json.loads((ROOT / "src" / "company_profiles.json").read_text(encoding="utf-8"))["tabs"]["company"]["ids"]) + list(json.loads((ROOT / "src" / "company_profiles.json").read_text(encoding="utf-8"))["tabs"]["tech"]["ids"])]
    page_links = page.eval_on_selector_all(".pick__page", "els => els.map(a => ({ href: a.getAttribute('href'), text: a.innerText.trim(), h: Math.round(a.getBoundingClientRect().height) }))")
    check("v7 home: all 18 featured picker cards carry a clean '회사 페이지' link to the individual brand URL",
          len(page_links) == 18 and all(p["text"] == "회사 페이지" for p in page_links)
          and [p["href"] for p in page_links] == exp_home_pages and all(p["h"] >= 12 for p in page_links[:6]),
          (len(page_links), [p["href"] for p in page_links[:2]]))

    # click SK하이닉스 '회사 페이지' -> clean URL + auto quiz
    page.click('#panel-company .pickcard[data-card="sk-hynix"] .pick__page')
    page.wait_for_selector("#quiz-question")
    page.wait_for_timeout(120)
    check("v7 home card '회사 페이지' click: opens /c/orgs-companies/sk-hynix/ and starts SK하이닉스 Q1 (1 / 4) with no ?company=",
          sk_path in page.url and "company=" not in page.url and page.inner_text(".quiz__co").strip() == "SK하이닉스"
          and page.inner_text("#quiz-count").strip() == "1 / 4" and page.inner_text("#quiz-question").strip() == profiles["sk-hynix"]["q1"]["question"],
          (page.url, page.inner_text(".quiz__co")))

    # ---------------------------------------------- B. brand page full flow: SK하이닉스
    page.goto(base + sk_path, wait_until="networkidle")
    page.wait_for_selector("#quiz-question")
    page.wait_for_timeout(150)
    check("v7 brand page /c/orgs-companies/sk-hynix/: JS on hides SSR landing and starts Q1 immediately (1 / 4)",
          page.is_hidden("#picker-wrap") and page.is_visible("#quiz-view") and page.inner_text("#quiz-count").strip() == "1 / 4"
          and "company=" not in page.url and not errors, (page.url, errors))
    play_profile(page, profiles["sk-hynix"], sam["name"], trend_sk)
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(300)
    brand_page_res = page.evaluate("""() => {
        const a = document.querySelector('#result-brand-page');
        const l = document.querySelector('#result-gr-link');
        return { pageHref: a ? a.getAttribute('href') : null, pageTxt: a ? a.innerText : '',
                 grHref: l ? l.getAttribute('href') : null,
                 score: document.querySelector('#result-score').innerText.trim(),
                 cross: Array.from(document.querySelectorAll('#insight-cross .crosscard')).map(c => c.id),
                 url: location.href };
    }""")
    check("v7 brand page result: 4 / 4 + insight blocks + cross cards + link back to the brand page (no ?company= keeps URL clean)",
          brand_page_res["score"] == "4 / 4" and brand_page_res["cross"] == ["insight-ai-spread", "insight-trend4"]
          and brand_page_res["pageHref"] == f"../../../c/orgs-companies/{sk_slug}/" and "전용 페이지" in brand_page_res["pageTxt"]
          and brand_page_res["grHref"] == sk["gr_url"] and "company=" not in brand_page_res["url"]
          and page.url.endswith(sk_path), brand_page_res)
    page.click("#btn-copy")
    page.wait_for_timeout(200)
    share_txt = page.inner_text("#result-msg")
    try:
        clip = page.evaluate("() => navigator.clipboard.readText()")
    except Exception:
        clip = ""
    check("v7 brand page 공유: copies the clean individual URL ending /c/orgs-companies/sk-hynix/ (no ?company=)",
          "공유할 링크를 복사했어요" in share_txt and clip.endswith(sk_path) and "company=" not in clip, (share_txt, clip))
    # 다시 풀기 keeps the clean brand URL; 다른 회사 풀기 returns to the site home
    page.click("#btn-again")
    page.wait_for_selector("#quiz-question")
    check("v7 brand page 다시 풀기: back to 1 / 4, URL still the clean brand page URL",
          page.inner_text("#quiz-count").strip() == "1 / 4" and "company=" not in page.url and page.url.endswith(sk_path), page.url)
    page.click("#btn-quit")
    page.wait_for_url("**/index.html", timeout=5000)
    check("v7 brand page 다른 회사 고르기: navigates to the site home picker", page.locator("#panel-company .pick").count() == 6, page.url)

    # ---------------------------------------------- C. non-profile brand page: Genshin Impact generic 4-question quiz
    gen = next(b for c in snapshot["categories"] if c["key"] == "content-gaming-mobile" for b in c["pool"] if b["name"] == "Genshin Impact")
    gen_slug = slug_map[("content-gaming-mobile", gen["id"])]
    page.goto(f"{base}/c/content-gaming-mobile/{gen_slug}/", wait_until="networkidle")
    page.wait_for_selector("#quiz-question")
    check("v7 non-profile brand page (Genshin Impact): auto-starts GenRank-derived Q1 (no invented profile facts)",
          page.inner_text(".quiz__co").strip() == "Genshin Impact" and page.inner_text("#quiz-kicker").strip() == "1번 · GenRank 순위"
          and f"{gen['rank']}위" in page.inner_text("#quiz-choices"), (page.inner_text("#quiz-kicker"), page.inner_text("#quiz-question")))
    for qi in range(4):
        page.locator("#quiz-choices .choice").first.click()
        page.wait_for_timeout(70)
        page.click("#btn-next")
        page.wait_for_timeout(110)
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(200)
    gen_res = page.inner_text("#result-view")
    check("v7 non-profile brand result: honest GenRank 실측 요약 block + insight line matches snapshot (no profile claim)",
          "GenRank 실측 요약" in page.inner_text("#block-core") and "공개 정보 기반" not in page.inner_text("#block-core")
          and bs.data_insight(next(c for c in snapshot["categories"] if c["key"] == "content-gaming-mobile"), gen)["line"] in re.sub(r"\s+", " ", gen_res)
          and page.get_attribute("#result-brand-page", "href") == f"../../../c/content-gaming-mobile/{gen_slug}/", page.inner_text("#block-core"))
    check("v7 brand desktop flow: no JS errors so far", not errors, errors)
    page.close()
    ctx.close()

    # ---------------------------------------------- D. no-JS static facts on brand pages (profile + generic)
    nctx = browser.new_context(viewport={"width": 1280, "height": 800}, java_script_enabled=False)
    np = nctx.new_page()
    np.goto(base + sk_path, wait_until="load")
    nojs = np.evaluate("""() => ({
        h1: document.querySelector('#hero-title').innerText.trim(),
        facts: document.querySelector('#brand-facts').innerText.replace(/\\s+/g, ' '),
        ref: document.querySelectorAll('#core-ref').length, gen: document.querySelectorAll('#core-genrank').length,
        quizHidden: document.querySelector('#quiz-view').hidden,
        grHref: document.querySelector('#brand-gr-link').getAttribute('href'), grTxt: document.querySelector('#brand-gr-link').innerText.trim(),
        start: document.querySelector('#brand-start').innerText.trim(),
        canonical: document.querySelector('link[rel=canonical]').getAttribute('href'),
        desc: document.querySelector('meta[name=description]').getAttribute('content'),
        others: Array.from(document.querySelectorAll('#brand-others a.brandpill')).map(a => a.getAttribute('href')),
        cur: document.querySelector('#brand-others .brandpill.is-current') ? document.querySelector('#brand-others .brandpill.is-current').innerText.trim() : ''
    })""")
    sp_sk = bs.ai_spread_of(sk)
    t4_sk = bs.trend4_of(sk)
    ins_sk = bs.data_insight(next(c for c in snapshot["categories"] if c["key"] == "orgs-companies"), sk)
    check("v7 no-JS brand page: SSR facts visible (rank/score/지난주/week/AI spread/4-week trend/rival gap/both source labels) and quiz stays hidden",
          nojs["h1"] == "SK하이닉스" and nojs["quizHidden"] and nojs["ref"] == 1 and nojs["gen"] == 1
          and all(x in nojs["facts"] for x in ("1위", "160.1점", "지난주 1위 → 이번 주 1위 (유지)", "2026-12-20", sp_sk["line"], sp_sk["detail"], t4_sk["range"], t4_sk["delta_text"],
                                               "11.29 152.4점 → 12.06 147.7점 → 12.13 163.4점 → 12.20 160.1점", "Samsung Electronics", "33.0점", "26.0%", "GenRank 실측", "공개 정보 기반 참고"))
          and nojs["grHref"] == sk["gr_url"] and nojs["grTxt"] == "GenRank 원본 ↗" and "4문제 퀴즈" in nojs["start"]
          and nojs["canonical"] == f"https://ahnhyojune1234.github.io/ai-blind-draft{sk_path}"
          and "1위" in nojs["desc"] and "2026-12-20" in nojs["desc"] and len(nojs["others"]) == 7 and "SK하이닉스" in nojs["cur"], nojs)
    np.goto(base + "/c/services-fitness-gyms/seupoaeni/", wait_until="load")
    nojs_g = np.evaluate("""() => ({
        facts: document.querySelector('#brand-facts').innerText.replace(/\\s+/g, ' '),
        ref: document.querySelectorAll('#core-ref').length, gen: document.querySelectorAll('#core-genrank').length,
        refClass: document.querySelectorAll('#brand-facts .src--ref').length
    })""")
    check("v7 no-JS non-profile brand page (스포애니): only GenRank 실측 core line, no invented 공개 정보 기반 profile card",
          nojs_g["ref"] == 0 and nojs_g["gen"] == 1 and nojs_g["refClass"] == 0 and "AI 6곳" in nojs_g["facts"] and "면접 핵심 1줄" in nojs_g["facts"]
          and "스포애니" in nojs_g["facts"], nojs_g)
    nctx.close()

    # ---------------------------------------------- E. category page brand-page links
    cctx = browser.new_context(viewport={"width": 1280, "height": 800})
    cp = cctx.new_page()
    cerr: list[str] = []
    cp.on("pageerror", lambda e: cerr.append(str(e)))
    cp.goto(base + "/c/services-fitness-gyms/", wait_until="networkidle")
    cat_links = cp.eval_on_selector_all("#picker-view .pick__page", "els => els.map(e => ({href:e.getAttribute('href'), text:e.innerText.trim()}))")
    gym_cat = next(c for c in snapshot["categories"] if c["key"] == "services-fitness-gyms")
    exp_cat_links = [f"../../c/services-fitness-gyms/{slug_map[('services-fitness-gyms', b['id'])]}/" for b in gym_cat["pool"]]
    check("v7 category page: all 8 cards have '회사 페이지' links to ../../c/{key}/{slug}/ in rank order",
          len(cat_links) == 8 and [x["href"] for x in cat_links] == exp_cat_links and all(x["text"] == "회사 페이지" for x in cat_links),
          [x["href"] for x in cat_links[:3]])
    with cp.expect_navigation(wait_until="domcontentloaded"):
        cp.click('#picker-view .pickcard:first-child .pick__page')
    cp.wait_for_selector("#quiz-question")
    check("v7 category card '회사 페이지' click: opens 스포애니 brand page and immediately starts its quiz",
          cp.inner_text(".quiz__co").strip() == gym_cat["pool"][0]["name"] and f"/c/services-fitness-gyms/{exp_cat_links[0].split('/')[-2]}/" in cp.url
          and cp.inner_text("#quiz-count").strip() == "1 / 4" and not cerr, (cp.url, cerr))
    cctx.close()

    # ---------------------------------------------- F. all 144 brand URLs open their own Q1
    allctx = browser.new_context(viewport={"width": 1280, "height": 800})
    ap = allctx.new_page()
    aerr: list[str] = []
    ap.on("pageerror", lambda e: aerr.append(str(e)))
    bad_brands: list[str] = []
    for c, b, slug in brand_rows:
        ap.goto(f"{base}/c/{c['key']}/{slug}/", wait_until="domcontentloaded")
        try:
            ap.wait_for_selector("#quiz-question", timeout=4000)
        except Exception:
            bad_brands.append((c["key"], slug, "no quiz"))
            continue
        if ap.inner_text(".quiz__co").strip() != b["name"] or ap.inner_text("#quiz-count").strip() != "1 / 4":
            bad_brands.append((c["key"], slug, ap.inner_text(".quiz__co").strip()))
    check("v7 all 144 individual brand URLs load and auto-start their own 4-question quiz at 1 / 4 (zero JS errors)",
          not bad_brands and len(brand_rows) == 144 and not aerr, (bad_brands[:5], aerr[:3]))
    allctx.close()

    # ---------------------------------------------- G. mobile 390×844 polish
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = mctx.new_page()
    me: list[str] = []
    mp.on("pageerror", lambda e: me.append(str(e)))
    mp.goto(base + "/index.html", wait_until="networkidle")
    mp.wait_for_timeout(250)
    assert_no_overflow(mp, "v7 mobile home (brand links)")
    mm = mp.evaluate("""() => {
        const short = Array.from(document.querySelectorAll('#panel-company .pickcard')).map(c => {
            const pb = c.querySelector('.pick__page').getBoundingClientRect();
            const ex = c.querySelector('.pick__ext').getBoundingClientRect();
            const box = c.getBoundingClientRect();
            const overlap = !(pb.right <= ex.left || pb.left >= ex.right || pb.bottom <= ex.top || pb.top >= ex.bottom);
            return { overlap, ph: pb.height, eh: ex.height, inCard: pb.left >= box.left && ex.right <= box.right + 1 && pb.bottom <= box.bottom + 1 && ex.bottom <= box.bottom + 1,
                     gap: ex.left - pb.right, ptxt: c.querySelector('.pick__page').innerText.trim(), etxt: c.querySelector('.pick__ext').innerText.trim() };
        });
        const cards = Array.from(document.querySelectorAll('#panel-company .pick'));
        return { short, cols: { t0: Math.round(cards[0].getBoundingClientRect().top), t1: Math.round(cards[1].getBoundingClientRect().top), l0: Math.round(cards[0].getBoundingClientRect().left), l1: Math.round(cards[1].getBoundingClientRect().left) } };
    }""")
    check("v7 mobile home: '회사 페이지' + 'GenRank 원본 ↗' links both fit inside every card (≥28px tall, no overlap) and keep the 2-column grid",
          len(mm["short"]) == 6 and all((not s["overlap"]) and s["ph"] >= 28 and s["eh"] >= 28 and s["inCard"] and s["ptxt"] == "회사 페이지" and s["etxt"] == "GenRank 원본 ↗" for s in mm["short"])
          and mm["cols"]["t0"] == mm["cols"]["t1"] and mm["cols"]["l0"] != mm["cols"]["l1"], mm["short"][:2])

    # mobile non-profile brand page (Genshin Impact) opens its quiz directly
    mp.goto(f"{base}/c/content-gaming-mobile/{gen_slug}/", wait_until="networkidle")
    mp.wait_for_selector("#quiz-question")
    mp.wait_for_timeout(120)
    assert_no_overflow(mp, "v7 mobile brand quiz")
    check("v7 mobile brand page: Genshin Impact opens its quiz (1 / 4) without horizontal overflow",
          mp.inner_text(".quiz__co").strip() == "Genshin Impact" and mp.inner_text("#quiz-count").strip() == "1 / 4" and "company=" not in mp.url, mp.url)
    mp.click("#btn-quit")
    mp.wait_for_url("**/index.html", timeout=5000)
    mp.wait_for_timeout(200)
    mp.click('button.pick[data-company-id="sk-hynix"]')
    mp.wait_for_selector("#quiz-question")
    play_profile(mp, profiles["sk-hynix"], sam["name"], trend_sk)
    mp.click("#btn-next")
    mp.wait_for_selector("#result-view .scorebadge")
    mp.wait_for_timeout(350)
    assert_no_overflow(mp, "v7 mobile result (brand page link + cross insight)")
    mp.evaluate("() => { const el = document.querySelector('#block-insight'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 8, behavior: 'instant' }); }")
    mp.wait_for_timeout(250)
    mob_res = mp.evaluate("""() => {
        const names = Array.from(document.querySelectorAll('#insight-bars .cmpbar__name')).map(e => ({ t: e.innerText.trim(), clipped: e.scrollWidth > e.clientWidth + 1 }));
        const svg = document.querySelector('#insight-spark svg'); const sb = svg ? svg.getBoundingClientRect() : null;
        const cross = Array.from(document.querySelectorAll('#insight-cross .crosscard')).map(c => { const b = c.getBoundingClientRect(); return { id: c.id, l: b.left, r: b.right, t: b.top, b: b.bottom }; });
        const link = document.querySelector('#result-brand-page'); const lb = link ? link.getBoundingClientRect() : null;
        const res = document.querySelector('#result-view').getBoundingClientRect();
        return { names, svg: sb ? { l: sb.left, r: sb.right, w: sb.width } : null, cross,
                 res: { l: res.left, r: res.right }, link: lb ? { l: lb.left, r: lb.right, h: lb.height } : null };
    }""")
    check("v7 mobile result: 2-line comparison bars (no clipped labels) + sparkline + both cross cards inside the result card",
          [n["t"] for n in mob_res["names"]] == ["SK하이닉스 (내 지원)", "애플", "Samsung Electronics"] and not any(n["clipped"] for n in mob_res["names"])
          and mob_res["svg"] is not None and mob_res["svg"]["w"] > 240 and mob_res["svg"]["l"] >= mob_res["res"]["l"] and mob_res["svg"]["r"] <= mob_res["res"]["r"]
          and [c["id"] for c in mob_res["cross"]] == ["insight-ai-spread", "insight-trend4"]
          and all(c["l"] >= mob_res["res"]["l"] and c["r"] <= mob_res["res"]["r"] for c in mob_res["cross"])
          and mob_res["cross"][1]["t"] > mob_res["cross"][0]["b"], (mob_res["svg"], mob_res["cross"][:1]))
    check("v7 mobile result: '전용 페이지' link stays inside the mobile card",
          mob_res["link"] is not None and mob_res["link"]["l"] >= mob_res["res"]["l"] and mob_res["link"]["r"] <= mob_res["res"]["r"], mob_res["link"])
    check("v7 mobile flow: no JS errors", not me, me)
    mp.close()
    mctx.close()


def run_v8_tests(browser, base: str, snapshot: dict, profiles: dict, cats: dict) -> None:
    """v8: home 3분 리허설 코스 + random quiz, result .ics / cheatsheet copy / print, mobile polish."""
    import tempfile
    from datetime import datetime, timedelta, timezone

    sk = brand_of(snapshot, "orgs-companies", "SK하이닉스")
    sam = brand_of(snapshot, "orgs-companies", "Samsung Electronics")
    prof = profiles["sk-hynix"]
    trend_sk = trend_option(sk)
    featured_names = {p["name"] for p in profiles.values()}
    q1_correct_text = prof["q1"]["choices"][prof["q1"]["answer"]]
    tmpdir = Path(tempfile.mkdtemp(prefix="abd-v8-"))

    # ============================================== A. fresh desktop home: rehearsal course
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True,
                              permissions=["clipboard-read", "clipboard-write"])
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: errors.append("console:" + m.text) if m.type == "error" else None)
    page.goto(base + "/index.html", wait_until="networkidle")
    page.wait_for_timeout(250)
    home = page.evaluate("""() => {
        const sec = document.querySelector('#rehearsal-course');
        const steps = Array.from(document.querySelectorAll('#rehearsal-course .stepcard')).map(li => ({
            step: li.getAttribute('data-step'),
            title: li.querySelector('.stepcard__title').innerText.trim(),
            num: li.querySelector('.stepcard__num').innerText.trim(),
            h: Math.round(li.getBoundingClientRect().height),
            w: Math.round(li.getBoundingClientRect().width),
            display: getComputedStyle(li).display,
            bg: getComputedStyle(li).backgroundColor,
            border: getComputedStyle(li).borderTopWidth,
        }));
        const btn = document.querySelector('#btn-random-quiz');
        const quizEl = document.querySelector('#quiz-view');
        const gridBottom = document.querySelector('#panel-company').getBoundingClientRect().bottom;
        const secBox = sec ? sec.getBoundingClientRect() : null;
        const homeView = document.querySelector('#home-view');
        return {
            hasFindings: document.querySelectorAll('#weekly-twists, .finding, .findings').length,
            heading: sec ? document.querySelector('#rehearsal-title').innerText.trim() : '',
            steps, btnText: btn ? btn.innerText.trim() : '', btnVisible: !!(btn && (btn.offsetWidth || btn.offsetHeight)),
            btnH: btn ? Math.round(btn.getBoundingClientRect().height) : 0,
            btnType: btn ? btn.getAttribute('type') : '',
            inHome: !!(sec && homeView && homeView.contains(sec)),
            belowGrid: !!(secBox && secBox.top > gridBottom),
            aboveQuiz: !!(sec && (sec.compareDocumentPosition(quizEl) & Node.DOCUMENT_POSITION_FOLLOWING)),
            foot: sec ? sec.querySelector('.rehearsal__foot').innerText.trim() : '',
            revisit: document.querySelector('#prephub-revisit') ? document.querySelector('#prephub-revisit').innerText.trim() : '',
            overflow: document.documentElement.scrollWidth > window.innerWidth,
        };
    }""")
    check("v8 home: v7 finding cards completely gone; 「오늘 밤 3분 리허설 코스」 sits inside #home-view below pickers and above quiz (no overflow)",
          home["hasFindings"] == 0 and home["heading"] == "오늘 밤 3분 리허설 코스" and home["inHome"] and home["belowGrid"] and home["aboveQuiz"] and not home["overflow"],
          home)
    check("v8 home: 3 step cards render as clean hairline white cards (1 지원 회사 고르기 → 2 4문제 30초 퀴즈 → 3 .ics 복습 일정 & 1장 치트시트)",
          len(home["steps"]) == 3 and [x["step"] for x in home["steps"]] == ["1", "2", "3"]
          and "지원 회사 고르기" in home["steps"][0]["title"] and "4문제 30초 퀴즈" in home["steps"][1]["title"]
          and ".ics 복습 일정" in home["steps"][2]["title"] and "1장 치트시트" in home["steps"][2]["title"]
          and all(x["display"] == "flex" and x["bg"] == "rgb(255, 255, 255)" and x["border"] == "1px" and x["h"] >= 60 for x in home["steps"])
          and len({x["w"] for x in home["steps"]}) == 1, home["steps"])
    check("v8 home: 「랜덤 실전 질문 1개 먼저 보기 →」 button is visible, ≥44px tall and a real type=button",
          home["btnText"] == "랜덤 실전 질문 1개 먼저 보기 →" and home["btnVisible"] and home["btnType"] == "button" and home["btnH"] >= 44,
          (home["btnText"], home["btnH"]))
    check("v8 home: footnote states 144-brand snapshot · measurement week · 출처: GenRank.com; revisit bar ends with 복습 일정 .ics",
          "스냅샷 144개 브랜드 실측(측정 주 2026-12-20)" in home["foot"] and "출처: GenRank.com" in home["foot"]
          and home["revisit"] == "틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics", (home["foot"], home["revisit"]))

    # click the random quiz button -> one featured company's 1 / 4 quiz starts immediately
    page.click("#btn-random-quiz")
    page.wait_for_selector("#quiz-question")
    page.wait_for_timeout(150)
    rnd_co = page.inner_text(".quiz__co").strip()
    rnd_kick = page.inner_text("#quiz-kicker").strip()
    rnd_cnt = page.inner_text("#quiz-count").strip()
    check("v8 random button: jumps directly into one of the 18 featured companies' 4-question quiz at 1 / 4",
          rnd_co in featured_names and rnd_cnt == "1 / 4" and rnd_kick.startswith("1번 · ")
          and page.is_visible("#quiz-view") and page.is_hidden("#home-view") and "company=" in page.url and not errors,
          (rnd_co, rnd_cnt, rnd_kick))

    # ============================================== B. result screen: .ics / cheatsheet / print
    page.goto(base + "/index.html", wait_until="networkidle")
    page.click('button.pick[data-company-id="sk-hynix"]')
    page.wait_for_selector("#quiz-question")
    q1_choices = choice_texts(page)
    wrong_text = next(t for t in q1_choices if t != q1_correct_text)
    click_choice(page, wrong_text)
    page.click("#btn-next"); page.wait_for_timeout(120)
    click_choice(page, sam["name"])
    page.click("#btn-next"); page.wait_for_timeout(120)
    click_choice(page, trend_sk)
    page.click("#btn-next"); page.wait_for_timeout(120)
    click_choice(page, prof["q4"]["choices"][prof["q4"]["answer"]])
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(300)
    check("v8 result setup: 3 / 4 with one wrong Q1 recorded for the cheatsheet",
          page.inner_text("#result-score").strip() == "3 / 4", page.inner_text("#result-score"))

    act = page.evaluate("""() => {
        const blk = document.querySelector('#block-action');
        const btns = ['btn-ics', 'btn-copy-cheatsheet', 'btn-print-cheatsheet'].map(id => {
            const b = document.getElementById(id);
            return b ? { text: b.innerText.trim(), h: Math.round(b.getBoundingClientRect().height), visible: !!(b.offsetWidth || b.offsetHeight) } : null;
        });
        const sheet = document.querySelector('#cheatsheet');
        const printSheet = document.querySelector('#print-sheet');
        return {
            blockTitle: blk ? blk.querySelector('.block__label').innerText.trim() : '',
            btns, sheetText: sheet ? sheet.innerText.replace(/\\s+/g, ' ').trim() : '',
            note: document.querySelector('#action-note') ? document.querySelector('#action-note').innerText.trim() : '',
            printDisplay: printSheet ? getComputedStyle(printSheet).display : '',
            sheetInside: !!(blk && sheet && blk.contains(sheet)),
        };
    }""")
    check("v8 result: 「면접 전날 실전 액션」 block shows 3 buttons (복습 일정 .ics 저장 · 치트시트 복사 · 1장 인쇄하기) and the on-screen cheatsheet; print sheet hidden on screen",
          "면접 전날 실전 액션" in act["blockTitle"] and all(b and b["visible"] and b["h"] >= 38 for b in act["btns"])
          and [b["text"] for b in act["btns"]] == ["복습 일정 .ics 저장", "치트시트 복사", "1장 인쇄하기"]
          and act["sheetInside"] and act["printDisplay"] == "none", act["btns"])
    check("v8 result cheatsheet: company, rank/score, rival (39 answers), wrong Q1 + correct answer, and empty memo placeholder",
          all(x in act["sheetText"] for x in ("면접 전날 1장 치트시트", "SK하이닉스", "이번 주 1위 · 160.1점", "Samsung Electronics", "답변 39개",
                                               "오답 복습 질문", "SK하이닉스의 핵심 주력 사업으로 가장 알맞은 것은?", q1_correct_text, "아직 비어 있음")),
          act["sheetText"][:350])
    check("v8 result: with D-day empty the .ics note says default tomorrow (미입력 시 내일) · 07:30–08:00 KST",
          "미입력 시 내일" in act["note"] and "07:30–08:00 KST" in act["note"], act["note"])

    # set 면접 날짜 2026-12-26 -> D-5; note + cheatsheet/print footer follow
    page.fill("#prep-date", "2026-12-26")
    page.dispatch_event("#prep-date", "change")
    page.wait_for_timeout(200)
    dates = page.evaluate("""() => ({
        note: document.querySelector('#action-note').innerText.trim(),
        dday: document.querySelector('#prep-dday').innerText.trim(),
        sheetFoot: document.querySelector('#cheatsheet-foot').innerText.trim(),
        printFoot: document.querySelector('#print-sheet-foot').innerText.trim(),
    })""")
    check("v8 result: choosing 면접 날짜 2026-12-26 sets 면접 D-5 and updates the .ics note, cheatsheet footer and print footer to that date",
          "2026-12-26" in dates["note"] and "면접 D-5" in dates["note"] and dates["dday"] == "면접 D-5"
          and "2026-12-26" in dates["sheetFoot"] and "면접 D-5" in dates["sheetFoot"]
          and "2026-12-26" in dates["printFoot"] and "면접 D-5" in dates["printFoot"], dates)

    # ① .ics download
    with page.expect_download(timeout=15000) as dl:
        page.click("#btn-ics")
    ics_path = tmpdir / "v8-review.ics"
    dl.value.save_as(str(ics_path))
    ics_bytes = ics_path.read_bytes()
    ics_txt = ics_bytes.decode("utf-8")
    ics_lines = ics_txt.split("\r\n")
    unfolded = ics_txt.replace("\r\n ", "")
    check("v8 .ics: filename interview-review_sk-hynix_2026-12-26.ics · CRLF-only line breaks · every physical line ≤ 75 octets · folded with leading spaces",
          dl.value.suggested_filename == "interview-review_sk-hynix_2026-12-26.ics"
          and ics_bytes.count(b"\r\n") > 10 and b"\n" not in ics_bytes.replace(b"\r\n", b"")
          and all(len(l.encode("utf-8")) <= 75 for l in ics_lines) and any(l.startswith(" ") for l in ics_lines),
          (dl.value.suggested_filename, max(len(l.encode("utf-8")) for l in ics_lines)))
    check("v8 .ics: RFC 5545 VCALENDAR/VEVENT structure + SUMMARY [면접 복습] SK하이닉스 30초 리허설 + DTSTART 2026-12-26 07:30 KST (20261225T223000Z) + DTEND",
          all(x in ics_txt for x in ("BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:", "CALSCALE:GREGORIAN", "BEGIN:VEVENT", "UID:", "DTSTAMP:",
                                      "DTSTART:20261225T223000Z", "DTEND:20261225T230000Z", "SEQUENCE:", "STATUS:CONFIRMED", "END:VEVENT", "END:VCALENDAR"))
          and "SUMMARY:[면접 복습] SK하이닉스 30초 리허설" in unfolded, unfolded[:300])
    desc = next((l for l in unfolded.split("\r\n") if l.startswith("DESCRIPTION:")), "")
    check("v8 .ics DESCRIPTION: real GenRank summary (1위·160.1점·유지·Samsung Electronics·답변 39개·33.0점(26.0%)·측정 주 2026-12-20·방법론 v7.2) + 공개 정보 핵심 1줄 + brand URL + 출처: GenRank.com",
          all(x in desc for x in ("GenRank 실측", "이번 주 1위", "160.1점", "유지", "Samsung Electronics", "답변 39개", "점수 33.0점(26.0%) 앞섬",
                                  "측정 주 2026-12-20", "방법론 v7.2", "핵심 1줄(공개 정보 기반)", "D램",
                                  "https://ahnhyojune1234.github.io/ai-blind-draft/c/orgs-companies/sk-hynix/", "출처: GenRank.com"))
          and "URL:https://ahnhyojune1234.github.io/ai-blind-draft/c/orgs-companies/sk-hynix/" in unfolded, desc[:400])
    check("v8 .ics: action message confirms the saved date/time",
          "면접 복습 일정 .ics를 저장했어요 (2026-12-26 07:30 KST · [면접 복습] SK하이닉스 30초 리허설)." in page.inner_text("#action-msg"),
          page.inner_text("#action-msg"))

    # default tomorrow (KST) when the D-day input is empty
    page.fill("#prep-date", "")
    page.dispatch_event("#prep-date", "change")
    page.wait_for_timeout(150)
    tmr = (datetime.now(timezone(timedelta(hours=9))) + timedelta(days=1)).strftime("%Y-%m-%d")
    with page.expect_download(timeout=15000) as dl2:
        page.click("#btn-ics")
    check("v8 .ics default date: with the D-day input empty the file uses tomorrow (KST) automatically",
          dl2.value.suggested_filename == f"interview-review_sk-hynix_{tmr}.ics", (dl2.value.suggested_filename, tmr))
    page.fill("#prep-date", "2026-12-26")
    page.dispatch_event("#prep-date", "change")
    page.wait_for_timeout(150)

    # ② cheatsheet copy
    page.click("#btn-copy-cheatsheet")
    page.wait_for_timeout(250)
    try:
        sheet_txt = page.evaluate("() => navigator.clipboard.readText()")
    except Exception:
        sheet_txt = ""
    check("v8 cheatsheet copy: copies clean text (title, rank/score, rival, core 1-line, AI spread, 4-week trend, wrong Q + answer, memo placeholder, date, URL, source)",
          "[면접 전날 1장 치트시트] SK하이닉스" in sheet_txt
          and "이번 주: 1위 · 160.1점 · 유지" in sheet_txt and "경쟁사: Samsung Electronics" in sheet_txt
          and "핵심 1줄: D램" in sheet_txt and "AI 6곳 언급 편차:" in sheet_txt and "최근 4주 점수 추세:" in sheet_txt
          and "오답 복습 질문 (1개):" in sheet_txt and f"정답: {q1_correct_text}" in sheet_txt
          and "내 답변 메모: (아직 비어 있음)" in sheet_txt and "면접 날짜: 2026-12-26 (면접 D-5)" in sheet_txt
          and "https://ahnhyojune1234.github.io/ai-blind-draft/c/orgs-companies/sk-hynix/" in sheet_txt
          and "출처: GenRank.com" in sheet_txt
          and "치트시트를 복사했어요" in page.inner_text("#action-msg"), sheet_txt[:500])

    # memo sync into cheatsheet + print sheet
    memo_txt = "D램·HBM에 집중하고, 종합 전자인 경쟁사와의 차별점으로 답한다"
    page.fill("#prep-note", memo_txt)
    page.wait_for_timeout(450)
    check("v8 cheatsheet memo: ③ 1줄 면접 답변 메모 input syncs into the on-screen cheatsheet and the print sheet",
          memo_txt in page.inner_text("#cheatsheet-memo") and page.inner_text("#print-sheet-memo").strip() == memo_txt,
          (page.inner_text("#cheatsheet-memo"), page.inner_text("#print-sheet-memo")))

    # ③ print button + @media print emulation
    page.evaluate("() => { window.__printCalled = false; window.print = function () { window.__printCalled = true; }; }")
    page.click("#btn-print-cheatsheet")
    page.wait_for_timeout(150)
    check("v8 print button: 1장 인쇄하기 calls window.print() and explains the A4 1-page output",
          page.evaluate("() => window.__printCalled === true") and "A4 흑백 1장" in page.inner_text("#action-msg"),
          page.inner_text("#action-msg"))
    page.emulate_media(media="print")
    page.wait_for_timeout(150)
    pr = page.evaluate("""() => {
        const vis = s => { const e = document.querySelector(s); if (!e) return null; const cs = getComputedStyle(e); const b = e.getBoundingClientRect(); return { display: cs.display, w: Math.round(b.width), h: Math.round(b.height) }; };
        const sheet = document.querySelector('#print-sheet');
        return {
            sheet: vis('#print-sheet'),
            sheetText: sheet ? sheet.innerText.replace(/\\s+/g, ' ').trim() : '',
            topbar: vis('.topbar'), footer: vis('.sitefoot'), actions: vis('.result__actions'),
            insight: vis('#block-insight'), resultHead: vis('.result__head'), actionBlock: vis('#block-action'), home: vis('#home-view'),
            overflow: document.documentElement.scrollWidth > window.innerWidth,
            bg: getComputedStyle(document.body).backgroundColor, color: getComputedStyle(document.body).color,
        };
    }""")
    check("v8 @media print: only #print-sheet is shown; topbar/footer/actions/head/insight/action block hidden; white background + black text; no overflow",
          pr["sheet"] and pr["sheet"]["display"] == "block" and pr["sheet"]["h"] > 300 and not pr["overflow"]
          and pr["topbar"]["display"] == "none" and pr["footer"]["display"] == "none" and pr["actions"]["display"] == "none"
          and pr["insight"]["display"] == "none" and pr["resultHead"]["display"] == "none" and pr["actionBlock"]["display"] == "none"
          and pr["home"]["display"] == "none" and pr["bg"] == "rgb(255, 255, 255)" and pr["color"] == "rgb(0, 0, 0)", pr)
    check("v8 @media print: sheet carries only company/rank/rival/wrong Q+answer/memo (+ date/source footer) — no score badge or buttons",
          all(x in pr["sheetText"] for x in ("면접 전날 1장 치트시트", "SK하이닉스", "이번 주 1위 · 160.1점 · 유지 · 측정 주 2026-12-20 · GenRank 실측",
                                               "Samsung Electronics", "답변 39개에서 함께 언급", "오답 복습 질문", q1_correct_text,
                                               "내 답변 메모", memo_txt, "면접 D-5", "출처: GenRank.com"))
          and "3 / 4" not in pr["sheetText"] and "면접 카드 이미지 저장" not in pr["sheetText"], pr["sheetText"][:350])
    page.emulate_media(media="screen")
    page.wait_for_timeout(100)
    check("v8 desktop flow: no JS errors", not errors, errors)
    page.close()
    ctx.close()

    # ============================================== C. mobile 390×844: course + result actions + cheatsheet
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True,
                               permissions=["clipboard-read", "clipboard-write"])
    mp = mctx.new_page()
    me: list[str] = []
    mp.on("pageerror", lambda e: me.append(str(e)))
    mp.goto(base + "/index.html", wait_until="networkidle")
    mp.wait_for_timeout(250)
    assert_no_overflow(mp, "v8 mobile home (rehearsal course)")
    mh = mp.evaluate("""() => {
        const sec = document.querySelector('#rehearsal-course');
        const steps = Array.from(document.querySelectorAll('#rehearsal-course .stepcard')).map(li => { const b = li.getBoundingClientRect(); return { w: Math.round(b.width), t: Math.round(b.top), inside: b.left >= 0 && b.right <= window.innerWidth + 1 }; });
        const btn = document.querySelector('#btn-random-quiz').getBoundingClientRect();
        return { steps, btnH: Math.round(btn.height), btnInside: btn.left >= 0 && btn.right <= window.innerWidth + 1,
                 heading: document.querySelector('#rehearsal-title').innerText.trim(),
                 hasFindings: document.querySelectorAll('#weekly-twists, .finding').length };
    }""")
    check("v8 mobile home: 3-step rehearsal course stacks in 1 column inside 390px (no v7 finding cards), random button ≥44px, no clipping",
          mh["heading"] == "오늘 밤 3분 리허설 코스" and mh["hasFindings"] == 0 and len(mh["steps"]) == 3
          and all(x["inside"] and x["w"] <= 354 for x in mh["steps"])
          and mh["steps"][1]["t"] > mh["steps"][0]["t"] and mh["steps"][2]["t"] > mh["steps"][1]["t"]
          and mh["btnH"] >= 44 and mh["btnInside"], mh)
    mp.click('button.pick[data-company-id="sk-hynix"]')
    mp.wait_for_selector("#quiz-question")
    play_profile(mp, prof, sam["name"], trend_sk)
    mp.click("#btn-next")
    mp.wait_for_selector("#result-view .scorebadge")
    mp.wait_for_timeout(350)
    assert_no_overflow(mp, "v8 mobile result (action block + cheatsheet)")
    mp.evaluate("() => { const el = document.querySelector('#block-action'); window.scrollTo({ top: el.getBoundingClientRect().top + window.scrollY - 8, behavior: 'instant' }); }")
    mp.wait_for_timeout(250)
    mr = mp.evaluate("""() => {
        const res = document.querySelector('#result-view').getBoundingClientRect();
        const btns = ['btn-ics', 'btn-copy-cheatsheet', 'btn-print-cheatsheet'].map(id => { const b = document.getElementById(id).getBoundingClientRect(); return { l: b.left, r: b.right, h: b.height, w: b.width }; });
        const sheet = document.querySelector('#cheatsheet').getBoundingClientRect();
        return { res: { l: res.left, r: res.right }, btns, sheet: { l: sheet.left, r: sheet.right, w: sheet.width } };
    }""")
    check("v8 mobile result: 3 action buttons are ≥44px touch targets and the cheatsheet fits inside the result card (no overflow)",
          all(b["h"] >= 44 and b["l"] >= mr["res"]["l"] - 1 and b["r"] <= mr["res"]["r"] + 1 for b in mr["btns"])
          and mr["sheet"]["l"] >= mr["res"]["l"] - 1 and mr["sheet"]["r"] <= mr["res"]["r"] + 1 and mr["sheet"]["w"] > 250, mr)
    check("v8 mobile flow: no JS errors", not me, me)
    mp.close()
    mctx.close()


def run_v9_tests(browser, base: str, snapshot: dict, profiles: dict, cats: dict) -> None:
    """v9: crisp first-fold home (1-line subtitle + 6 company cards above the fold on
    desktop & mobile), result top 3-cell GenRank summary (snapshot-derived, not hardcoded),
    and the ?company=unknown error-state screenshot capture."""
    from struct import unpack

    sk = brand_of(snapshot, "orgs-companies", "SK하이닉스")
    sam = brand_of(snapshot, "orgs-companies", "Samsung Electronics")
    apple = brand_of(snapshot, "orgs-companies", "애플")
    prof = profiles["sk-hynix"]
    trend_sk = trend_option(sk)
    q1_correct_text = prof["q1"]["choices"][prof["q1"]["answer"]]
    new_sub = "회사를 고르면 4문제 30초 — 핵심 사업·경쟁사·면접 포인트."
    tmpdir = Path(tempfile.mkdtemp(prefix="abd-v9-"))

    # ============================================== A. desktop 1280×800 fresh home first fold
    ctx = browser.new_context(viewport={"width": 1280, "height": 800}, accept_downloads=True)
    page = ctx.new_page()
    errors: list[str] = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.goto(base + "/index.html", wait_until="networkidle")
    page.wait_for_timeout(250)
    fold = page.evaluate("""() => {
        const box = el => { const r = el.getBoundingClientRect(); return {t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height)}; };
        const sub = document.querySelector('#hero-sub');
        const cards = [...document.querySelectorAll('#panel-company .pick')].map(box);
        return {
            subText: sub.innerText.trim(),
            subLines: Math.round(sub.getBoundingClientRect().height / parseFloat(getComputedStyle(sub).lineHeight)),
            cards, grid: box(document.querySelector('#panel-company')),
            rehearsal: box(document.querySelector('#rehearsal-course')),
            overflow: document.documentElement.scrollWidth > window.innerWidth,
        };
    }""")
    check("v9 desktop first fold: hero subtitle is the 1-line compressed sentence",
          fold["subText"] == new_sub and fold["subLines"] == 1, (fold["subText"], fold["subLines"]))
    check("v9 desktop first fold: all 6 company cards sit in the top part of 1280×800 (bottom <= 620) and the 3-step rehearsal course stays cleanly below the grid",
          len(fold["cards"]) == 6 and max(c["b"] for c in fold["cards"]) <= 620
          and fold["rehearsal"]["t"] > fold["grid"]["b"] and not fold["overflow"], (fold["cards"], fold["rehearsal"], fold["overflow"]))

    # SK하이닉스 3/4 flow -> result top 3-cell summary
    page.click('button.pick[data-company-id="sk-hynix"]')
    page.wait_for_selector("#quiz-question")
    wrong_text = next(t for t in choice_texts(page) if t != q1_correct_text)
    click_choice(page, wrong_text)
    page.click("#btn-next"); page.wait_for_timeout(100)
    click_choice(page, sam["name"])
    page.click("#btn-next"); page.wait_for_timeout(100)
    click_choice(page, trend_sk)
    page.click("#btn-next"); page.wait_for_timeout(100)
    click_choice(page, prof["q4"]["choices"][prof["q4"]["answer"]])
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(300)
    s = page.evaluate("""() => {
        const box = el => { const r = el.getBoundingClientRect(); return {t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height), l: Math.round(r.left), r: Math.round(r.right), w: Math.round(r.width)}; };
        const sum = document.querySelector('#result-summary');
        const cells = [...document.querySelectorAll('#result-summary .sumcell')].map(c => ({
            id: c.id, ...box(c),
            label: c.querySelector('.sumcell__label').innerText.trim(),
            main: c.querySelector('.sumcell__main').innerText.trim(),
            sub: c.querySelector('.sumcell__sub').innerText.trim(),
        }));
        const res = box(document.querySelector('#result-view'));
        const head = document.querySelector('.result__head');
        const core = document.querySelector('#block-core');
        return {
            present: !!sum,
            title: sum ? sum.querySelector('.summary3__title').innerText.trim() : '',
            aria: sum ? sum.getAttribute('aria-label') : '',
            order: !!(head && sum && core && (head.compareDocumentPosition(sum) & Node.DOCUMENT_POSITION_FOLLOWING) && (sum.compareDocumentPosition(core) & Node.DOCUMENT_POSITION_FOLLOWING)),
            cells, res, sumBox: sum ? box(sum) : null,
            overflow: document.documentElement.scrollWidth > window.innerWidth,
        };
    }""")
    check("v9 result top: 「이 회사에서 확인한 GenRank 실측 요약」 3-cell strip sits right below .result__head and before #block-core (single row on desktop, no overflow)",
          s["present"] and s["title"] == "이 회사에서 확인한 GenRank 실측 요약"
          and s["aria"] == "이 회사에서 확인한 GenRank 실측 요약" and s["order"]
          and len(s["cells"]) == 3 and len({c["t"] for c in s["cells"]}) == 1
          and s["sumBox"]["l"] >= s["res"]["l"] - 1 and s["sumBox"]["r"] <= s["res"]["r"] + 1
          and not s["overflow"], (s["title"], s["order"], s["cells"]))
    c1, c2, c3 = s["cells"]
    check("v9 result summary cell 1 — 이번 주 순위·점수 = snapshot (1위 · 160.1점 · AI 6곳 모두 언급)",
          c1["id"] == "summary-rank" and c1["label"] == "이번 주 순위·점수"
          and c1["main"] == "1위 · 160.1점" and c1["sub"] == "AI 6곳 모두 언급", c1)
    check("v9 result summary cell 2 — 1위 경쟁사 · 동반 언급 = Samsung Electronics · 답변 39개에서 함께 언급",
          c2["id"] == "summary-rival" and c2["label"] == "1위 경쟁사 · 동반 언급"
          and c2["main"] == "Samsung Electronics" and c2["sub"] == "답변 39개에서 함께 언급", c2)
    check("v9 result summary cell 3 — 지난주 대비 변동 = ▼ 3.3점 · 지난주와 같은 1위 유지",
          c3["id"] == "summary-delta" and c3["label"] == "지난주 대비 변동"
          and c3["main"] == "▼ 3.3점" and c3["sub"] == "지난주와 같은 1위 유지", c3)
    check("v9 desktop result flow: no JS errors", not errors, errors)

    # ============================================== D. another brand (애플): summary recomputes from its own snapshot row
    page.goto(base + "/index.html?company=apple", wait_until="networkidle")
    page.wait_for_selector("#quiz-question")
    play_profile(page, profiles["apple"], apple["co_top"]["name"], trend_option(apple))
    page.click("#btn-next")
    page.wait_for_selector("#result-view .scorebadge")
    page.wait_for_timeout(250)
    ap = page.evaluate("""() => ({
        rank: document.querySelector('#summary-rank .sumcell__main').innerText.trim(),
        rival: document.querySelector('#summary-rival .sumcell__main').innerText.trim(),
        rivalSub: document.querySelector('#summary-rival .sumcell__sub').innerText.trim(),
        delta: document.querySelector('#summary-delta .sumcell__main').innerText.trim(),
    })""")
    a_ins = expected_insight(snapshot, "orgs-companies", "애플")
    check("v9 result summary recomputes for 애플 from snapshot (rank/score · co_top rival & answers · weekly delta — zero hardcoding)",
          ap["rank"] == f"{apple['rank']}위 · {apple['score']:.1f}점"
          and ap["rival"] == apple["co_top"]["name"]
          and ap["rivalSub"] == f"답변 {apple['co_top']['answers']}개에서 함께 언급"
          and ap["delta"] == a_ins["sd_text"], (ap, a_ins["sd_text"]))
    page.close()
    ctx.close()

    # ============================================== B. mobile 390×844 fresh home first fold
    mctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True)
    mp = mctx.new_page()
    me: list[str] = []
    mp.on("pageerror", lambda e: me.append(str(e)))
    mp.goto(base + "/index.html", wait_until="networkidle")
    mp.wait_for_timeout(300)
    assert_no_overflow(mp, "v9 mobile fresh home first fold")
    mf = mp.evaluate("""() => {
        const box = el => { const r = el.getBoundingClientRect(); return {t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height), l: Math.round(r.left), r: Math.round(r.right)}; };
        const sub = document.querySelector('#hero-sub');
        const h1 = document.querySelector('#hero-title');
        const cards = [...document.querySelectorAll('#panel-company .pick')].map(box);
        const rev = document.querySelector('#prephub-revisit').getBoundingClientRect();
        return {
            subText: sub.innerText.trim(),
            subLines: Math.round(sub.getBoundingClientRect().height / parseFloat(getComputedStyle(sub).lineHeight)),
            h1Lines: Math.round(h1.getBoundingClientRect().height / parseFloat(getComputedStyle(h1).lineHeight)),
            cards, revH: Math.round(rev.height),
            overflow: document.documentElement.scrollWidth > window.innerWidth,
        };
    }""")
    check("v9 mobile 390×844 first fold: 1-line subtitle + 1-line headline, all 6 company cards fully inside the first viewport (bottom <= 844) in a 2-column grid",
          mf["subText"] == new_sub and mf["subLines"] == 1 and mf["h1Lines"] == 1
          and len(mf["cards"]) == 6 and max(c["b"] for c in mf["cards"]) <= 844
          and mf["cards"][0]["t"] == mf["cards"][1]["t"] and mf["cards"][0]["l"] != mf["cards"][1]["l"]
          and mf["cards"][2]["t"] > mf["cards"][0]["t"] and mf["revH"] <= 24 and not mf["overflow"], mf)
    # mobile result top summary fits inside the result card (1 + 2 layout)
    mp.click('button.pick[data-company-id="sk-hynix"]')
    mp.wait_for_selector("#quiz-question")
    play_profile(mp, prof, sam["name"], trend_sk)
    mp.click("#btn-next")
    mp.wait_for_selector("#result-view .scorebadge")
    mp.wait_for_timeout(300)
    assert_no_overflow(mp, "v9 mobile result (summary strip)")
    ms = mp.evaluate("""() => {
        const res = document.querySelector('#result-view').getBoundingClientRect();
        const sum = document.querySelector('#result-summary').getBoundingClientRect();
        const cells = [...document.querySelectorAll('#result-summary .sumcell')].map(c => { const r = c.getBoundingClientRect(); return {id: c.id, l: r.left, r: r.right, t: r.top, b: r.bottom}; });
        return { res: {l: res.left, r: res.right}, sum: {l: sum.left, r: sum.right, t: sum.top, b: sum.bottom}, cells };
    }""")
    check("v9 mobile result top: 3-cell summary stacks as 1+2 inside the result card (rank full width, rival + delta side by side), no overflow",
          ms["sum"]["l"] >= ms["res"]["l"] - 1 and ms["sum"]["r"] <= ms["res"]["r"] + 1
          and len(ms["cells"]) == 3 and ms["cells"][0]["r"] > ms["cells"][1]["r"] - 1
          and ms["cells"][2]["t"] > ms["cells"][0]["t"] and abs(ms["cells"][2]["t"] - ms["cells"][1]["t"]) <= 1
          and all(c["l"] >= ms["res"]["l"] - 1 and c["r"] <= ms["res"]["r"] + 1 for c in ms["cells"]), ms)
    check("v9 mobile flow: no JS errors", not me, me)
    mp.close()
    mctx.close()

    # ============================================== E. error state capture: ?company=unknown
    ectx = browser.new_context(viewport={"width": 1280, "height": 800}, device_scale_factor=1)
    ep = ectx.new_page()
    ee: list[str] = []
    ep.on("pageerror", lambda e: ee.append(str(e)))
    ep.goto(base + "/index.html?company=unknown", wait_until="networkidle")
    ep.wait_for_selector("#picker-state.statepanel--error", timeout=6000)
    ep.wait_for_timeout(250)
    err_txt = ep.inner_text("#picker-state")
    ep.mouse.move(640, 8)
    cap = tmpdir / "v9-error-state.png"
    ep.screenshot(path=str(cap))
    cap_bytes = cap.read_bytes()
    cap_w, cap_h = unpack(">II", cap_bytes[16:24])
    geo = ep.evaluate("""() => {
        const box = el => { const r = el.getBoundingClientRect(); return {t: Math.round(r.top), b: Math.round(r.bottom), h: Math.round(r.height)}; };
        return { panel: box(document.querySelector('#picker-state')), hero: box(document.querySelector('.hero')),
                 tabs: box(document.querySelector('.tabs')), retry: document.querySelector('#picker-retry').innerText.trim(),
                 home: document.querySelector('#picker-home').innerText.trim(),
                 overflow: document.documentElement.scrollWidth > window.innerWidth };
    }""")
    check("v9 error state (?company=unknown): error panel appears right under the hero (above the tabs) with 회사를 찾지 못했어요. + unknown + [다시 시도] / [홈으로], no JS errors, no overflow",
          "회사를 찾지 못했어요." in err_txt and "unknown" in err_txt
          and geo["retry"] == "다시 시도" and geo["home"] == "홈으로"
          and geo["panel"]["t"] >= geo["hero"]["b"] - 1 and geo["panel"]["b"] <= geo["tabs"]["t"] + 1
          and not geo["overflow"] and not ee, (err_txt[:120], geo, ee))
    docs_err = ROOT / "docs" / "screenshots" / "v9-error-state.png"
    check("v9 error state capture: v9-error-state.png captured at 1280×800; docs/screenshots/v9-error-state.png exists at the same size",
          (cap_w, cap_h) == (1280, 800) and docs_err.exists()
          and unpack(">II", docs_err.read_bytes()[16:24]) == (1280, 800), (cap_w, cap_h))
    ep.click("#picker-home")
    ep.wait_for_timeout(200)
    check("v9 error state [홈으로]: clears the error panel and returns to the clean home URL",
          ep.locator("#picker-state").count() == 0 and "company=" not in ep.url and not ee, ep.url)
    ectx.close()
    shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    raise SystemExit(main())
