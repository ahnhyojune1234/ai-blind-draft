#!/usr/bin/env python3
"""Playwright interaction + visual checks for 「AI 면접 퀴즈」 v4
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
        check("desktop index: subtitle is 지원할 회사를 고르면 4문제로 핵심 특징·경쟁사·면접 질문을 외울 수 있어요.",
              page.inner_text("#hero-sub").strip() == "지원할 회사를 고르면 4문제로 핵심 특징·경쟁사·면접 질문을 외울 수 있어요.",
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
        browser.close()

    httpd_root.shutdown()
    httpd_sub.shutdown()
    shutil.rmtree(sub_root, ignore_errors=True)
    shutil.rmtree(tmp_out, ignore_errors=True)

    failed = [r for r in results if not r[1]]
    print(f"\ntest_playwright: {len(results) - len(failed)}/{len(results)} checks passed, {len(failed)} failed")
    return 1 if failed else 0


def lane_ok(classes: list[str], texts: list[str], correct_text: str) -> bool:
    for c, t in zip(classes, texts):
        if t == correct_text:
            return "is-correct" in c
    return False


if __name__ == "__main__":
    raise SystemExit(main())
