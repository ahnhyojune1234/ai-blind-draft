#!/usr/bin/env python3
"""Playwright E2E tests for 「반씩 살기」 v18.0.1 (desktop 1280×800 + mobile 390×844).

Run:
    python3 scripts/test_playwright.py

Covers the v18.0.1 brief:
  * first screen = fullscreen 1-second swipe deck (thin app bar v18.0.1 · 2026-12-20, thin progress bar 1 / 8,
    card 1 「새벽 1시 형광등, 켜 둘까요?」, minimal ✕ 선 넘음 / ↺ 되돌리기 / ✓ 괜찮아, sub tabs 방 침범 · 합의서 · 판결)
  * real pointer drag swipes: pointerdown/move/up with live tilt + red/teal stamp opacity, threshold fly-out,
    release below threshold snaps back
  * keyboard ← / → / Backspace / z and the three buttons, including ↺ 되돌리기
  * 8 cards → 한 학기 방 규칙 청구서 (4 stats, TOP 3, 합의 1순위, 외부 기준 출처 links, match link, PNG, weekly .ics)
  * 2-person matching link (#me=) → partner swipes the same 8 cards → matching comparison view filters only
    mismatched cards as red clash cards (and direct #me=&b= links open the comparison immediately)
  * state UI: status button opens the sheet with empty / slow / API error states + [다시 불러오기] +
    [마지막 정상 스냅샷으로 복구]; real fetch failure shows the failed banner with retry that recovers
  * brand standalone pages /b/{slug}.html: all 48 answer HTTP 200 with their own GenRank.com original link
  * preserved assets: 방 침범 시뮬레이터 chips, 10초 갈등 판결소 receipt canvas, contract PNG, daily/weekly .ics,
    revisit comparison (localStorage), derived section
  * desktop 1280×800: deck centered, sub tabs visible, keyboard flow to bill, zero JS errors, no overflow
"""
from __future__ import annotations

import io
import json
import re
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from screenshots_v16 import browser_env, serve  # noqa: E402

try:
    from playwright.sync_api import sync_playwright
except Exception as exc:  # pragma: no cover
    print("Playwright가 필요합니다: pip install playwright && python3 -m playwright install chromium", file=sys.stderr)
    raise SystemExit(2) from exc

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail="") -> bool:
    results.append((name, bool(ok), "" if ok else str(detail)[:400]))
    if len(results) % 10 == 0:
        print(f"... {len(results)} checks so far", flush=True)
    if not ok:
        print("FAIL  " + name + ("  -> " + str(detail)[:400] if detail != "" else ""))
    return bool(ok)


def overflow(page) -> int:
    return page.evaluate("document.documentElement.scrollWidth - window.innerWidth")


def attach_errors(page) -> list[str]:
    errs: list[str] = []
    page.on("pageerror", lambda e: errs.append("pageerror: " + str(e)))
    page.on("console", lambda m: errs.append("console: " + m.text) if m.type == "error" else None)
    return errs


def fresh(page, url: str, wait_until: str = "networkidle") -> None:
    page.goto("about:blank")
    page.goto(url, wait_until=wait_until)


def swipe_click(page, times: list[str], wait_ms: int = 300) -> None:
    """times: list of 'no' | 'yes' → clicks the matching button once per card."""
    for d in times:
        btn = "#swipe-no" if d == "no" else "#swipe-yes"
        page.locator(btn).click()
        page.wait_for_timeout(wait_ms)


def drag(page, dx: int, release: bool = True, steps: int = 8) -> None:
    box = page.locator("#deck-card").bounding_box()
    cx = box["x"] + box["width"] / 2
    cy = box["y"] + box["height"] / 2
    page.mouse.move(cx, cy)
    page.mouse.down()
    page.mouse.move(cx + dx, cy, steps=steps)
    page.wait_for_timeout(70)
    if release:
        page.mouse.up()
        page.wait_for_timeout(360)


def main() -> int:
    httpd, port = serve(DIST)
    base = f"http://127.0.0.1:{port}"
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"], env=browser_env())

        # ============================================================ MOBILE 390×844
        mctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
                                   locale="ko-KR", accept_downloads=True)
        mctx.grant_permissions(["clipboard-read", "clipboard-write"])
        mctx.set_default_timeout(8000)
        mp = mctx.new_page()
        mp.set_default_timeout(8000)
        m_errs = attach_errors(mp)
        fresh(mp, base + "/index.html")

        # ---------- first screen
        check("v18 mobile: zero JS errors on first load", not m_errs, m_errs[:3])
        check("v18 first screen: top bar v18.0.1 · 2026-12-20 + 상태 button",
              mp.locator("#top-chip").inner_text() == "v18.0.1 · 2026-12-20" and mp.locator("#status-btn").is_visible())
        check("v18.0.1 card 1: mini SVG icon #deck-icon (duotone, 2px lines) + impact badge 「이 규칙 터지면 학기 +27.6시간」",
              mp.locator("#deck-icon svg.deck-svg").count() == 1
              and mp.locator("#deck-icon svg rect.ic-a").count() == 1
              and mp.locator("#deck-icon svg").first.get_attribute("stroke-width") == "2"
              and mp.locator("#deck-impact").inner_text() == "이 규칙 터지면 학기 +27.6시간"
              and "is-high" in (mp.locator("#deck-impact").get_attribute("class") or ""))
        check("v18 first screen: thin progress bar shows 1 / 8", mp.locator("#deck-count").inner_text() == "1 / 8"
              and mp.locator("#deck-bar").get_attribute("role") == "progressbar")
        check("v18 first screen: card 1 is the 8:59 conflict card 「새벽 1시 형광등, 켜 둘까요?」",
              mp.locator("#deck-q").inner_text() == "새벽 1시 형광등, 켜 둘까요?"
              and "새벽 1시" in mp.locator("#deck-sub").inner_text())
        check("v18 first screen: card shows GenRank measured w + original link",
              "w 0.739" in mp.locator("#deck-w").inner_text()
              and mp.locator("#deck-src").get_attribute("href") == "https://www.genrank.com/ko-kr/c/products-health-sleep")
        check("v18 first screen: minimal actions ✕ 선 넘음 / ↺ 되돌리기 / ✓ 괜찮아",
              mp.locator("#swipe-no").inner_text().replace("\n", " ").strip().endswith("선 넘음")
              and "되돌리기" in mp.locator("#swipe-undo").inner_text()
              and "괜찮아" in mp.locator("#swipe-yes").inner_text())
        check("v18 first screen: 되돌리기 starts disabled", mp.locator("#swipe-undo").is_disabled())
        tabs = mp.locator("#tabbar .tab")
        check("v18 first screen: sub tabs are 방 침범 · 합의서 · 판결 (3 tabs)",
              tabs.count() == 3 and [tabs.nth(i).inner_text().strip().split("\n")[-1] for i in range(3)] == ["방 침범", "합의서", "판결"]
              and mp.locator("#tabbar .tab").first.get_attribute("href").endswith("index.html#simulator"))
        check("v18 first screen: no old long-intro gate (#home-cta, #start-btn, .hero-title absent)",
              mp.locator("#home-cta").count() == 0 and mp.locator("#start-btn").count() == 0 and mp.locator(".hero-title").count() == 0)
        check("v18 first screen: no horizontal overflow", overflow(mp) <= 1, overflow(mp))
        rects = mp.evaluate("""() => {
            const r = (s) => { const e = document.querySelector(s); if (!e) return null; const b = e.getBoundingClientRect(); return {top: b.top, bottom: b.bottom, h: b.height}; };
            return {card: r('#deck-card'), no: r('#swipe-no'), gauge: r('#deck-gauge'), tabs: r('.tabbar')};
        }""")
        check("v18 390×844: card + 3 actions + gauge + sub tabs all inside the first 844px viewport",
              rects["card"]["bottom"] < rects["no"]["top"] <= rects["gauge"]["top"] <= rects["tabs"]["top"] < 844
              and rects["card"]["h"] >= 300, rects)
        check("v18 first screen: touch targets ≥ 44px (swipe buttons ≥ 56px, status ≥ 44px, tabs ≥ 44px)",
              rects["no"]["h"] >= 56 and mp.evaluate("document.getElementById('status-btn').getBoundingClientRect().height") >= 44
              and rects["tabs"]["h"] >= 44, rects)

        # ---------- pointer drag: live tilt + stamp, below threshold snaps back
        box = mp.locator("#deck-card").bounding_box()
        cx, cy = box["x"] + box["width"] / 2, box["y"] + box["height"] / 2
        mp.mouse.move(cx, cy)
        mp.mouse.down()
        mp.mouse.move(cx - 66, cy, steps=8)
        mp.wait_for_timeout(80)
        mid = mp.evaluate("""() => {
            const c = document.getElementById('deck-card');
            return {t: c.style.transform, dragging: c.classList.contains('is-dragging'),
                    no: parseFloat(getComputedStyle(document.getElementById('stamp-no')).opacity),
                    yes: parseFloat(getComputedStyle(document.getElementById('stamp-yes')).opacity)};
        }""")
        check("v18 drag mid-gesture: card tilts (rotate) with translate and is-dragging class",
              "rotate(" in mid["t"] and "translate(" in mid["t"] and mid["dragging"], mid)
        check("v18 drag mid-gesture: 선 넘음 stamp opacity follows drag (0 < opacity < 1) and 괜찮아 stays 0",
              0.05 < mid["no"] < 1.0 and mid["yes"] == 0, mid)
        mp.screenshot(path="/tmp/_v18_drag_check.png")
        mp.mouse.up()
        mp.wait_for_timeout(260)
        check("v18 drag below threshold: card snaps back, still 1 / 8",
              mp.locator("#deck-count").inner_text() == "1 / 8"
              and mp.evaluate("document.getElementById('deck-card').style.transform") == ""
              and mp.evaluate("parseFloat(getComputedStyle(document.getElementById('stamp-no')).opacity)") == 0)

        # ---------- real pointer drag left (> threshold) → 선 넘음
        drag(mp, -200)
        check("v18 pointer drag left: card flies out → 2 / 8 (청소)",
              mp.locator("#deck-count").inner_text() == "2 / 8" and "청소" in mp.locator("#deck-area").inner_text())
        check("v18 drag left records 선 넘음: gauge 선 넘음 1장 · 누적 1 / 8장",
              mp.locator("#gauge-count").inner_text() == "1" and mp.locator("#gauge-cards").inner_text() == "1")
        check("v18 real-time reaction line mentions measured w after the swipe",
              "선 넘음" in mp.locator("#deck-react").inner_text() and "실측 w" in mp.locator("#deck-react").inner_text(),
              mp.locator("#deck-react").inner_text())

        # ---------- ↺ 되돌리기 button
        check("v18 undo button enabled after one answer", mp.locator("#swipe-undo").is_enabled())
        mp.locator("#swipe-undo").click()
        mp.wait_for_timeout(250)
        check("v18 ↺ 되돌리기: back to 1 / 8 and gauge reset (0장 · 0.0시간 · 0원)",
              mp.locator("#deck-count").inner_text() == "1 / 8" and mp.locator("#gauge-count").inner_text() == "0"
              and mp.locator("#gauge-hours").inner_text() == "0.0" and mp.locator("#gauge-won").inner_text() == "0원")

        # ---------- real pointer drag right (> threshold) → 괜찮아
        drag(mp, 200)
        check("v18 pointer drag right: card flies out → 2 / 8, 괜찮아 leaves 선 넘음 0장",
              mp.locator("#deck-count").inner_text() == "2 / 8" and mp.locator("#gauge-count").inner_text() == "0"
              and "괜찮아" in mp.locator("#deck-react").inner_text())
        mp.locator("#swipe-undo").click()
        mp.wait_for_timeout(250)
        drag(mp, -200)  # card 1 again → 선 넘음 so the final bill has sleep crossed
        check("v18 drag left again: card 1 recorded as 선 넘음 (2 / 8, 선 넘음 1장)",
              mp.locator("#deck-count").inner_text() == "2 / 8" and mp.locator("#gauge-count").inner_text() == "1")

        # ---------- keyboard ← / → / Backspace / z
        mp.keyboard.press("ArrowLeft")
        mp.wait_for_timeout(300)
        check("v18 keyboard ArrowLeft = 선 넘음 → 3 / 8, 선 넘음 2장",
              mp.locator("#deck-count").inner_text() == "3 / 8" and mp.locator("#gauge-count").inner_text() == "2")
        mp.keyboard.press("ArrowRight")
        mp.wait_for_timeout(300)
        check("v18 keyboard ArrowRight = 괜찮아 → 4 / 8", mp.locator("#deck-count").inner_text() == "4 / 8")
        mp.keyboard.press("Backspace")
        mp.wait_for_timeout(250)
        check("v18 keyboard Backspace = 되돌리기 → 3 / 8", mp.locator("#deck-count").inner_text() == "3 / 8")
        mp.keyboard.press("z")
        mp.wait_for_timeout(250)
        check("v18 keyboard z = 되돌리기 → 2 / 8, 선 넘음 1장", mp.locator("#deck-count").inner_text() == "2 / 8"
              and mp.locator("#gauge-count").inner_text() == "1")

        # ---------- buttons finish remaining 7 cards → answers [1,4,1,4,1,4,1,4]
        swipe_click(mp, ["yes", "no", "yes", "no", "yes", "no", "yes"])
        mp.wait_for_timeout(400)
        check("v18 8 cards complete: bill view replaces the deck (deck-card gone, #bill-title present)",
              mp.locator("#deck-card").count() == 0 and mp.locator("#bill-title").inner_text() == "한 학기 방 규칙 청구서")
        check("v18 bill: document number 제 v18.0.1-20261220-42호 + 2027학년도 1학기 16주 · 측정 주 2026-12-20",
              "제 v18.0.1-20261220-42호" in mp.locator("#bill-doc").inner_text()
              and "16주" in mp.locator("#bill-doc").inner_text() and "2026-12-20" in mp.locator("#bill-doc").inner_text())
        check("v18 bill: 4 semester stats (sleep · total · won · nights) computed for answers [1,4,1,4,1,4,1,4]",
              mp.locator("#bill-sleep-h").inner_text() == "42.9" and mp.locator("#bill-total-h").inner_text() == "53.9"
              and mp.locator("#bill-won").inner_text() == "556,028" and mp.locator("#bill-nights").inner_text() == "112",
              (mp.locator("#bill-sleep-h").inner_text(), mp.locator("#bill-total-h").inner_text(),
               mp.locator("#bill-won").inner_text(), mp.locator("#bill-nights").inner_text()))
        top3 = mp.locator("#bill-top3 li")
        check("v18 bill: 충돌 위험 TOP 3 ranked by measured w (1위 수면 · 2위 예산 · 3위 냉난방)",
              top3.count() == 3 and all(x in top3.nth(0).inner_text() for x in ("수면", "w 0.739", "73.9"))
              and "예산" in top3.nth(1).inner_text() and "냉난방" in top3.nth(2).inner_text(),
              [top3.nth(i).inner_text() for i in range(top3.count())])
        check("v18 bill: 합의 1순위 shows 수면 + measured w 0.739 + GenRank original link + candidate brand",
              "수면" in mp.locator("#bill-first").inner_text() and "w 0.739" in mp.locator("#bill-first").inner_text()
              and mp.locator("#bill-first a").first.get_attribute("href") == "https://www.genrank.com/ko-kr/c/products-health-sleep"
              and "합의 1순위 후보" in mp.locator("#bill-first").inner_text(), mp.locator("#bill-first").inner_text())
        src_links = mp.locator("#result-view .bill-src a")
        src_count = src_links.count()
        src_hrefs = [src_links.nth(i).get_attribute("href") for i in range(src_count)]
        check("v18 bill: external criteria 6 source links (학사일정 · 수면학회 · 질병관리청 · 소음 기준 · 최저임금)",
              src_count == 6 and any("ewha.ac.kr" in u for u in src_hrefs) and any("inha.ac.kr" in u for u in src_hrefs)
              and any("sleepmed.or.kr" in u for u in src_hrefs) and any("kdca.go.kr" in u for u in src_hrefs)
              and any("law.go.kr" in u for u in src_hrefs) and any("minimumwage.go.kr" in u for u in src_hrefs), src_hrefs)
        mlink = mp.locator("#match-link").input_value()
        check("v18 bill: 2-person matching link (#me=v1...) + copy button",
              "#me=v1." in mlink and mp.locator("#copy-match-link").is_visible())
        mp.locator("#copy-match-link").click()
        mp.wait_for_timeout(200)
        check("v18 bill: copy link button gives feedback", "복사" in mp.locator("#copy-msg").inner_text(), mp.locator("#copy-msg").inner_text())
        check("v18 bill: core buttons (합의서·청구서 PNG 저장 · 단톡방 문구 복사 · 주간 재점검 .ics · 상태 · 오류 화면 보기)",
              mp.locator("#save-png").is_visible() and mp.locator("#copy-chat-result").is_visible()
              and mp.locator("#save-ics-weekly").is_visible() and mp.locator("#bill-state-btn").is_visible())
        check("v18 bill: no horizontal overflow on bill view", overflow(mp) <= 1, overflow(mp))
        check("v18 bill: all visible buttons ≥ 44px on bill view",
              mp.evaluate("""() => { const els = [...document.querySelectorAll('#result-view button, #result-view input:not([type=radio]):not([type=checkbox]), #result-view a.btn')]; return els.filter(e => e.offsetParent !== null && e.getBoundingClientRect().height < 44).length; }""") == 0)

        # ---------- bill exports: contract PNG + weekly .ics (open the details block)
        mp.locator("#bill-more > summary").click()
        mp.wait_for_timeout(250)
        cv = mp.evaluate("(() => { const c = document.getElementById('contract-canvas'); return {w: c.width, h: c.height}; })()")
        check("v18 bill: contract canvas painted at 1080px width and ≥ 1400px height", cv["w"] == 1080 and cv["h"] >= 1400, cv)
        try:
            with mp.expect_download(timeout=8000) as dlinfo:
                mp.locator("#save-png").click()
            dl = dlinfo.value
            path = dl.path()
            data = Path(path).read_bytes()
            check("v18 bill: 합의서·청구서 PNG download (1080px PNG)", dl.suggested_filename.endswith(".png")
                  and data[:8] == b"\x89PNG\r\n\x1a\n" and int.from_bytes(data[16:20], "big") == 1080, dl.suggested_filename)
        except Exception as e:
            check("v18 bill: 합의서·청구서 PNG download (1080px PNG)", False, str(e)[:200])
        try:
            with mp.expect_download(timeout=8000) as dlinfo2:
                mp.locator("#save-ics-weekly").click()
            ics = Path(dlinfo2.value.path()).read_text(encoding="utf-8", errors="ignore")
            check("v18 bill: 주간 재점검 .ics download contains RRULE:FREQ=WEEKLY;BYDAY=MO",
                  dlinfo2.value.suggested_filename.endswith(".ics") and "RRULE:FREQ=WEEKLY;BYDAY=MO" in ics and "BEGIN:VCALENDAR" in ics,
                  dlinfo2.value.suggested_filename)
        except Exception as e:
            check("v18 bill: 주간 재점검 .ics download contains RRULE:FREQ=WEEKLY;BYDAY=MO", False, str(e)[:200])
        check("v18 bill details: derived compare + weekly tracker + rule picker present",
              mp.locator("#derived-compare").count() == 1 and mp.locator("#week-tracker").count() == 1
              and mp.locator("#res-feed .area-card").count() >= 3)

        # ---------- 2-person matching link → partner swipes 8 → mismatched cards only, red
        pctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
        pctx.set_default_timeout(8000)
        pp = pctx.new_page()
        pp.set_default_timeout(8000)
        p_errs = attach_errors(pp)
        fresh(pp, mlink)
        check("v18 match link: partner lands directly on card 1 / 8 with a match chip (no intro gate)",
              pp.locator("#deck-count").inner_text() == "1 / 8" and pp.locator("#deck-match-chip").is_visible()
              and "2인 매칭" in pp.locator("#deck-match-chip").inner_text())
        # partner: [1,4,1,4,1,1,4,1] vs mine [1,4,1,4,1,4,1,4] → mismatches at idx 5(guest), 6(budget), 7(chores)
        swipe_click(pp, ["no", "yes", "no", "yes", "no", "no", "yes", "no"])
        pp.wait_for_timeout(500)
        check("v18 match compare: comparison view appears immediately after the 8th card",
              pp.locator("#compare-view").is_visible() and "엇갈린 카드 3장" in pp.locator("#compare-title").inner_text(),
              pp.locator("#compare-title").inner_text() if pp.locator("#compare-title").count() else "no title")
        check("v18 match compare: only 3 mismatched cards are red clash cards in #clash-list (data-clash-idx 5,6,7)",
              pp.locator("#clash-list .clash-card").count() == 3
              and [pp.locator("#clash-list .clash-card").nth(i).get_attribute("data-clash-idx") for i in range(3)] == ["5", "6", "7"])
        clash_border = pp.evaluate("getComputedStyle(document.querySelector('#clash-list .clash-card')).borderTopColor")
        check("v18 match compare: clash card border is danger red rgb(185, 28, 28)", clash_border == "rgb(185, 28, 28)", clash_border)
        ctext = pp.locator("#clash-list .clash-card").nth(0).inner_text()
        check("v18 match compare: red card shows both answers (룸메 괜찮아 · 나 선 넘음)",
              "룸메" in ctext and "괜찮아" in ctext and "나" in ctext and "선 넘음" in ctext, ctext)
        check("v18 match compare: summary 8장 중 3장 엇갈림 · 5장 일치 + 싸움 위험 지수",
              "3장 엇갈림" in pp.locator("#compare-summary").inner_text() and "5장 일치" in pp.locator("#compare-summary").inner_text())
        check("v18 match compare: matched cards 5 kept separately in #match-list",
              pp.locator("#match-list .clash-card").count() == 5)
        check("v18 match compare: pair bill (TOP 3 · stats · 합의 1순위) shown below the comparison",
              pp.locator("#bill-top3 li").count() == 3 and pp.locator("#bill-title").inner_text() == "한 학기 방 규칙 청구서"
              and pp.locator("#result-view").get_attribute("data-mode") == "pair")
        pair_url = pp.url
        check("v18 match compare: zero JS errors during partner flow", not p_errs, p_errs[:3])
        # direct #me=&b= link (same URL) reopens comparison immediately without swiping
        pp2 = pctx.new_page()
        pp2.set_default_timeout(8000)
        fresh(pp2, pair_url)
        pp2.wait_for_timeout(250)
        check("v18 direct #me=&b= link opens the comparison view immediately (no swipe needed)",
              pp2.locator("#compare-view").is_visible() and pp2.locator("#clash-list .clash-card").count() == 3
              and pp2.locator("#deck-card").count() == 0)
        pp2.close()

        # ---------- revisit comparison (localStorage last bill score shows on next visit)
        fresh(mp, base + "/index.html")
        mp.wait_for_timeout(300)
        check("v18 revisit: next visit remembers last bill score in the deck toast (localStorage banssik.v16.last)",
              "지난 방문 청구서 점수" in mp.locator("#deck-react").inner_text(),
              mp.locator("#deck-react").inner_text())
        check("v18 revisit: localStorage banssik.v16.last carries billScore",
              mp.evaluate("JSON.parse(localStorage.getItem('banssik.v16.last') || '{}').billScore !== undefined"))

        # ---------- sample demo (#demo=owl) — pair bill for a sample roommate
        fresh(mp, base + "/index.html#demo=owl")
        mp.wait_for_timeout(300)
        check("v18 demo #demo=owl: opens the pair bill directly (data-mode=pair)",
              mp.locator("#bill-title").inner_text() == "한 학기 방 규칙 청구서"
              and mp.locator("#result-view").get_attribute("data-mode") == "pair"
              and mp.locator("#bill-top3 li").count() == 3)
        check("v18 demo: zero JS errors", not m_errs, m_errs[:3])

        # ---------- state sheet: empty / slow / error + retry + last-good snapshot recovery
        fresh(mp, base + "/index.html")
        mp.wait_for_timeout(250)
        mp.locator("#status-btn").click()
        mp.wait_for_timeout(150)
        check("v18 state UI: 상태 button opens the state sheet with 3 state triggers",
              mp.locator("#state-sheet").is_visible() and mp.locator("[data-state]").count() == 3)
        mp.locator("#state-btn-empty").click()
        mp.wait_for_timeout(150)
        check("v18 state UI: 빈 결과 state shows empty message + retry + recover buttons",
              "결과를 만들 답이 없어요" in mp.locator("#state-live-title").inner_text()
              and "다시 불러오기" in mp.locator("#state-retry").inner_text()
              and "마지막 정상 스냅샷" in mp.locator("#state-recover").inner_text())
        mp.locator("#state-btn-slow").click()
        mp.wait_for_timeout(150)
        check("v18 state UI: 느린 응답 state shows the 1.2s slow message",
              "시간이 걸리고" in mp.locator("#state-live-title").inner_text())
        mp.locator("#state-btn-error").click()
        mp.wait_for_timeout(150)
        check("v18 state UI: API 오류 state shows failed message + 8초 timeout + 2026-12-20 snapshot fallback",
              "불러오지 못했어요" in mp.locator("#state-live-title").inner_text()
              and "8초" in mp.locator("#state-live").inner_text() and "2026-12-20" in mp.locator("#state-live").inner_text())
        mp.locator("#state-recover").click()
        mp.wait_for_timeout(200)
        check("v18 state UI: [마지막 정상 스냅샷으로 복구] restores the normal state",
              "정상 상태" in mp.locator("#state-live-title").inner_text()
              and "복구" in mp.locator("#state-live-msg").inner_text())
        mp.locator("#state-close").click()
        mp.wait_for_timeout(120)
        check("v18 state UI: 닫기 hides the sheet", not mp.locator("#state-sheet").is_visible())

        # state applied on the bill view → #data-status banner + recovery there
        fresh(mp, base + "/index.html#demo=owl")
        mp.wait_for_timeout(300)
        mp.locator("#bill-state-btn").click()
        mp.wait_for_timeout(120)
        mp.locator("#state-btn-error").click()
        mp.wait_for_timeout(120)
        mp.locator("#state-close").click()
        mp.wait_for_timeout(150)
        check("v18 state UI on bill: API 오류 makes #data-status failed banner with 다시 불러오기 + 마지막 정상 스냅샷으로 복구",
              mp.locator("#data-status").is_visible() and "불러오지 못했어요" in mp.locator("#data-status").inner_text()
              and mp.locator("#retry-data").is_visible() and mp.locator("#restore-data").is_visible())
        mp.locator("#restore-data").click()
        mp.wait_for_timeout(250)
        check("v18 state UI on bill: [마지막 정상 스냅샷으로 복구] clears the failed banner and keeps the bill",
              mp.locator("#data-status").count() == 0 and mp.locator("#bill-title").inner_text() == "한 학기 방 규칙 청구서")

        # ---------- real fetch failure → failed banner → retry recovers
        fctx = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True, locale="ko-KR")
        fctx.set_default_timeout(8000)
        fp = fctx.new_page()
        fp.set_default_timeout(8000)
        fp.route("**/data/snapshot.json", lambda route: route.abort())
        fresh(fp, base + "/index.html#demo=owl", wait_until="domcontentloaded")
        fp.wait_for_timeout(900)
        check("v18 real API failure: aborted snapshot fetch → #data-status failed banner with retry",
              fp.locator("#data-status").count() == 1 and "불러오지 못했어요" in fp.locator("#data-status").inner_text()
              and fp.locator("#retry-data").is_visible())
        fp.unroute("**/data/snapshot.json")
        fp.locator("#retry-data").click()
        fp.wait_for_timeout(900)
        check("v18 real API failure: [다시 불러오기] reloads the snapshot and clears the banner",
              fp.locator("#data-status").count() == 0 and fp.locator("#bill-title").count() == 1)
        fctx.close()

        # ---------- preserved assets: simulator chips, court receipt, contract canvas, ics
        fresh(mp, base + "/index.html#simulator")
        mp.wait_for_timeout(300)
        before = mp.locator("#hero-score").inner_text()
        mp.locator("#chip-chicken").click()
        mp.wait_for_timeout(150)
        check("preserved: 방 침범 시뮬레이터 chip toggles score + aria-pressed",
              mp.locator("#hero-score").inner_text() != before and mp.locator("#chip-chicken").get_attribute("aria-pressed") == "true")
        fresh(mp, base + "/index.html#court")
        mp.wait_for_timeout(300)
        head0 = mp.locator("#court-headline").inner_text()
        mp.locator("#court-case-clean").click()
        mp.wait_for_timeout(150)
        check("preserved: 10초 갈등 판결소 case switch changes verdict + receipt canvas 1080×1350 present",
              mp.locator("#court-headline").inner_text() != head0
              and mp.evaluate("document.getElementById('receipt-canvas').width") == 1080
              and mp.evaluate("document.getElementById('receipt-canvas').height") == 1350)
        fresh(mp, base + "/index.html#how")
        mp.wait_for_timeout(200)
        check("preserved: #how · #findings · #week · #derived · #data · #situations · #trouble static sections in HTML",
              all(mp.locator(s).count() == 1 for s in ("#how", "#findings", "#week", "#derived", "#data", "#situations", "#trouble", "#numbers", "#quickstart")))

        # sub tab navigation on mobile: 방 침범 → #simulator, 판결 → #court
        fresh(mp, base + "/index.html")
        mp.wait_for_timeout(200)
        mp.locator('#tabbar .tab[data-tab="sim"]').click()
        mp.wait_for_timeout(600)
        sim_top = mp.evaluate("Math.round(document.getElementById('simulator').getBoundingClientRect().top)")
        check("v18 sub tab 방 침범 scrolls to #simulator and marks the tab active",
              mp.evaluate("location.hash") == "#simulator" and -5 <= sim_top <= 140
              and "is-active" in (mp.locator('#tabbar .tab[data-tab="sim"]').get_attribute("class") or ""), sim_top)
        mp.locator('#tabbar .tab[data-tab="court"]').click()
        mp.wait_for_timeout(600)
        court_top = mp.evaluate("Math.round(document.getElementById('court').getBoundingClientRect().top)")
        check("v18 sub tab 판결 scrolls to #court and marks the tab active",
              mp.evaluate("location.hash") == "#court" and -5 <= court_top <= 140
              and "is-active" in (mp.locator('#tabbar .tab[data-tab="court"]').get_attribute("class") or ""), court_top)
        check("v18 mobile flow: zero JS errors overall", not m_errs, m_errs[:4])
        mctx.close()
        pctx.close()

        # ============================================================ DESKTOP 1280×800
        dctx = browser.new_context(viewport={"width": 1280, "height": 800}, locale="ko-KR")
        dctx.set_default_timeout(8000)
        dp = dctx.new_page()
        dp.set_default_timeout(8000)
        d_errs = attach_errors(dp)
        fresh(dp, base + "/index.html")
        check("v18 desktop 1280×800: zero JS errors", not d_errs, d_errs[:3])
        check("v18 desktop: no horizontal overflow", overflow(dp) <= 1, overflow(dp))
        check("v18 desktop: deck card centered (560px wrap) and inside viewport",
              dp.locator("#deck-card").is_visible()
              and 300 <= dp.evaluate("document.getElementById('deck-card').getBoundingClientRect().left") <= 420
              and dp.evaluate("document.getElementById('deck-card').getBoundingClientRect().bottom") < 800)
        check("v18 desktop: sub tabs visible at bottom with 3 tabs (방 침범 · 합의서 · 판결)",
              dp.locator(".tabbar").is_visible() and dp.locator("#tabbar .tab").count() == 3
              and dp.evaluate("getComputedStyle(document.getElementById('tabbar')).display") != "none")
        check("v18 desktop: no overlap between deck actions and fixed sub tabs",
              dp.evaluate("document.getElementById('deck-gauge').getBoundingClientRect().bottom <= document.querySelector('.tabbar').getBoundingClientRect().top + 1"))
        # desktop keyboard flow through all 8 cards
        for i in range(8):
            dp.keyboard.press("ArrowLeft" if i % 2 == 0 else "ArrowRight")
            dp.wait_for_timeout(260)
        dp.wait_for_timeout(350)
        check("v18 desktop: 8 keyboard swipes → bill view (한 학기 방 규칙 청구서)",
              dp.locator("#bill-title").inner_text() == "한 학기 방 규칙 청구서" and dp.locator("#deck-card").count() == 0)
        check("v18 desktop: bill shows stats + TOP 3 + 2-col actions without overflow",
              dp.locator("#bill-top3 li").count() == 3 and overflow(dp) <= 1)
        dp.locator("#bill-more > summary").click()
        dp.wait_for_timeout(250)
        check("v18 desktop: details open shows contract canvas + area rule cards",
              dp.locator("#contract-canvas").is_visible() and dp.locator("#res-feed .area-card").count() >= 3)
        dp.locator('#tabbar .tab[data-tab="bill"]').click()
        dp.wait_for_timeout(300)
        check("v18 desktop: 합의서 sub tab keeps the bill view", dp.locator("#bill-title").is_visible())
        check("v18 desktop: zero JS errors after full flow", not d_errs, d_errs[:4])
        dctx.close()

        browser.close()

    # ============================================================ brand standalone pages /b/ (HTTP 200)
    snapshot = json.loads((ROOT / "data" / "snapshot.json").read_text(encoding="utf-8"))
    brand_urls = [b["gr_url"] for c in snapshot["categories"] for b in c["brands"]]
    bfiles = sorted(p.name for p in (DIST / "b").glob("*.html"))
    ok200 = 0
    ok_title = 0
    ok_brand = 0
    bad = []
    seen_titles = set()
    for name in bfiles:
        try:
            with urllib.request.urlopen(f"{base}/b/{urllib.parse.quote(name)}", timeout=10) as r:
                code = r.status
                body = r.read().decode("utf-8")
        except Exception as e:
            bad.append(f"{name}: {e}")
            continue
        if code == 200:
            ok200 += 1
        mt = re.search(r"<title>(.*?)</title>", body)
        if mt and mt.group(1) not in seen_titles:
            ok_title += 1
            seen_titles.add(mt.group(1))
        ident = re.search(r'id="b-gr-url">([^<]+)<', body)
        if ident and ident.group(1) in brand_urls and f'href="{ident.group(1)}"' in body and "<h1" in body:
            ok_brand += 1
    check("v18 /b/ standalone: all 48 brand pages answer HTTP 200", len(bfiles) == 48 and ok200 == 48, bad[:3])
    check("v18 /b/ standalone: 48 unique <title> values", ok_title == 48, ok_title)
    check("v18 /b/ standalone: every page carries its own GenRank.com original direct link (a href + #b-gr-url) and <h1>", ok_brand == 48, ok_brand)
    httpd.shutdown()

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


import urllib.parse  # noqa: E402

if __name__ == "__main__":
    sys.exit(main())
