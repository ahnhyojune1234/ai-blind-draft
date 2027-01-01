#!/usr/bin/env python3
"""Verifier for 「반씩 살기」 v18.0.1 dist/.

v18.0.1 — 1초 스와이프 매칭 엔진 + 한 학기 방 규칙 청구서
  * page inventory: home 1 + situations 8 + categories 6 + c-brands 48 + /b/ standalone 48 + guide 3 + 404 1 = 115
  * unique <title>/<meta description>/canonical/og:image on all 115 pages; all internal links resolve
  * /b/{slug}.html — 48 standalone brand pages with unique title/desc, og:image, GenRank.com original direct link
  * index first HTML: thin app bar (v18.0.1 · 2026-12-20), thin progress bar 1 / 8, fullscreen conflict card
    「새벽 1시 형광등, 켜 둘까요?」, ✕ 선 넘음 / ↺ 되돌리기 / ✓ 괜찮아, sub tabs 방 침범 · 합의서 · 판결
  * static #bill explanation: external criteria sources (6 URLs) + assumptions table + sample numbers
  * preserved assets: simulator (#simulator, 8 zones, 6 chips, 3 presets, 4-direction quick), #court (6 cases × 2 × 3,
    receipt canvas 1080×1350, ledger), contract PNG, 4 .ics kinds incl weekly RRULE, revisit localStorage, findings, derived
  * app.js v18: pointerdown/move/up drag + tilt/stamps + threshold fly-out, ←/→/Backspace/z keyboard, undo,
    computeBill/renderBill/renderCompare (clash cards), state sheet (empty/slow/error + retry + restore snapshot)
  * zero emoji (✕ ✓ ↺ allowed as UI glyphs), zero banned grading phrases (15), zero grk_/Bearer tokens
  * README (top 30 lines: API 8 paths table + snapshot date + captures + palette + typography + breakpoints),
    docs/phone.md + docs/phone-v180.json, v18 screenshots, description draft (if present in workspace tmp/)
"""
from __future__ import annotations

import datetime as dt
import json
import re
import struct
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SRC = ROOT / "src"
DATA = ROOT / "data"
DOCS = ROOT / "docs"

# v18.0.2 — recompute the weekly expectations from data/snapshot.json instead of hardcoding one week.
sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_site  # noqa: E402
WORKSPACE = ROOT.parents[1]

BASE_URL = "https://ahnhyojune1234.github.io/ai-blind-draft/"
BASE_PATH = "/ai-blind-draft/"

FORBIDDEN = [
    "편향", "불일치", "합의율", "합의도", "언급률", "멘션", "비교표",
    "AI 서비스마다", "AI별", "AI 6곳", "6개 AI", "여섯 AI", "6곳의",
    "추천이 같은지", "추천이 다른지", "언급 횟수", "일치도", "일치율",
]
BANNED_PHRASES = [
    "\uc2ec\uc0ac AI", "\uc2ec\uc0ac\uc704\uc6d0", "\ub9cc\uc810 \uacf5\uc2dd", "\ud655\uc778 \uc21c\uc11c",
    "Evid" + "ence", "\ubabb \ub193\uce58\uac8c", "0463 \uacf5\uc2dd", "\ud3c9\uac00 \ud56d\ubaa9",
    "\uc2ec\uc0ac \ud56d\ubaa9", "\ucc44\uc810 \uae30\uc900", "\ubc30" + "\uc810", "TOP 5 \uacf5\uc2dd",
    "1:1 \ub9e4\ud551\ud45c", "AI " + "bias", "AI " + "\ud3b8\ud5a5",
]
# ✕(U+2715) ✓(U+2713) ↺(U+21BA) are the three UI button glyphs the v18 brief requires: allowed.
EMOJI_RE = re.compile("(?![✕✓↺])[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2B00-\u2BFF]")

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    results.append((name, bool(ok), "" if ok else str(detail)[:300]))
    if not ok:
        print("FAIL  " + name + (f"  -> {detail}"[:300] if detail else ""))
    return bool(ok)


def _hex_lum(h: str) -> float:
    h = h.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4))

    def ch(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(fg: str, bg: str) -> float:
    la, lb = _hex_lum(fg), _hex_lum(bg)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def rel_of(p: Path) -> str:
    return p.relative_to(DIST).as_posix()


def png_size(p: Path) -> tuple[int, int] | None:
    try:
        with p.open("rb") as f:
            head = f.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        w, h = struct.unpack(">II", head[16:24])
        return w, h
    except Exception:
        return None


def main() -> int:
    check("dist/ exists", DIST.is_dir())
    check("index.html exists", (DIST / "index.html").is_file())
    html_files = sorted(DIST.rglob("*.html"))
    rels = {rel_of(p) for p in html_files}

    # ---------- page inventory (v18: 115 = 67 + 48 /b/ brand standalone pages)
    b_pages = sorted((DIST / "b").glob("*.html")) if (DIST / "b").is_dir() else []
    cat_pages = sorted((DIST / "c").glob("*.html")) if (DIST / "c").is_dir() else []
    c_brand_pages = sorted((DIST / "c").glob("*/*.html")) if (DIST / "c").is_dir() else []
    sit_pages = sorted((DIST / "situations").glob("*.html")) if (DIST / "situations").is_dir() else []
    check("page count = 115", len(html_files) == 115, f"{len(html_files)} HTML files")
    check("8 situation pages", len(sit_pages) == 8, len(sit_pages))
    check("6 category pages", len(cat_pages) == 6, len(cat_pages))
    check("48 c/ brand pages", len(c_brand_pages) == 48, len(c_brand_pages))
    check("48 /b/ standalone brand pages (v18)", len(b_pages) == 48, len(b_pages))
    check("guide page", (DIST / "guide" / "how-it-works.html").is_file())
    check("trouble page", (DIST / "guide" / "trouble.html").is_file())
    check("court page", (DIST / "guide" / "court.html").is_file())
    check("404 page", (DIST / "404.html").is_file())

    # ---------- snapshot integrity (validated dynamically for whatever measurement week is in data/snapshot.json)
    snap = json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))
    check("snapshot source = GenRank.com API v2", snap.get("source") == "GenRank.com API v2", snap.get("source"))
    check("snapshot schema ban-ssik/snapshot/v1", snap.get("schema") == "ban-ssik/snapshot/v1")
    week = str(snap.get("week_start") or "")
    edition = str(snap.get("edition") or "")
    try:
        week_date = dt.date.fromisoformat(week)
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", week):
            week_date = None
    except ValueError:
        week_date = None
    exp_edition = None
    if week_date is not None:
        iso_mon = (week_date + dt.timedelta(days=1)).isocalendar()
        exp_edition = f"{iso_mon.year}-{iso_mon.week:02d}"
    check("snapshot week_start is an ISO date and edition = ISO week of its Monday (build_data.edition_label)",
          week_date is not None and edition == exp_edition, (week, edition, exp_edition))
    next_week_exp = (week_date + dt.timedelta(days=7)).isoformat() if week_date is not None else None
    prev_raw = snap.get("previous_week")
    prev_ok = False
    if week_date is not None and prev_raw is None:
        prev_ok = True
    elif week_date is not None and re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(prev_raw)):
        try:
            prev_ok = dt.date.fromisoformat(str(prev_raw)) < week_date
        except ValueError:
            prev_ok = False
    check("snapshot next_week = week_start + 7 days and previous_week is an earlier ISO date",
          week_date is not None and snap.get("next_week") == next_week_exp and prev_ok,
          (prev_raw, snap.get("next_week")))
    cats = snap.get("categories", [])
    check("snapshot 6 categories", len(cats) == 6, len(cats))
    tot_brands = sum(len(c.get("brands", [])) for c in cats)
    check("snapshot 48 brands (6x8)", tot_brands == 48, tot_brands)
    check("every category has 8 brands, 3 questions, GenRank urls",
          all(len(c.get("brands", [])) == 8 and len(c.get("questions", [])) == 3
              and c.get("gr_url", "").startswith("https://www.genrank.com/")
              and all(b.get("gr_url", "").startswith("https://www.genrank.com/") for b in c["brands"])
              for c in cats))
    check("snapshot week matches categories", bool(week) and all(c.get("week_start") == week for c in cats),
          sorted({str(c.get("week_start")) for c in cats}))
    check("snapshot 8 API endpoints recorded", len(snap.get("fetch", {}).get("endpoints", [])) == 8,
          len(snap.get("fetch", {}).get("endpoints", [])))
    check("snapshot api base v2", str(snap.get("fetch", {}).get("api_base", "")).endswith("/api/v2"),
          snap.get("fetch", {}).get("api_base"))
    check("dist/data/snapshot.json exists", (DIST / "data" / "snapshot.json").is_file())
    dist_snap = json.loads((DIST / "data" / "snapshot.json").read_text(encoding="utf-8")) if (DIST / "data" / "snapshot.json").is_file() else {}
    check("dist/data/snapshot.json carries the same week/edition as data/snapshot.json",
          dist_snap.get("week_start") == week and dist_snap.get("edition") == edition
          and all(c.get("week_start") == week for c in (dist_snap.get("categories") or [])),
          (dist_snap.get("week_start"), dist_snap.get("edition")))

    # ---------- weekly expectations recomputed from data/snapshot.json with build_site (no hardcoded week)
    content = json.loads((SRC / "content.json").read_text(encoding="utf-8"))
    risk = build_site.compute_risk(snap, content)
    bill_sample = build_site.compute_bill(content, risk, [1, 4, 1, 4, 1, 4, 1, 4])
    findings = build_site.compute_findings(snap, risk)

    # ---------- every page: meta, links, inline style
    titles: dict[str, str] = {}
    descs: dict[str, str] = {}
    meta_fail = []
    h1_missing = []
    inline_css_missing = []
    noindex_hits = []
    for p in html_files:
        rel = rel_of(p)
        t = p.read_text(encoding="utf-8")
        mt = re.search(r"<title>(.*?)</title>", t, re.S)
        md = re.search(r'<meta name="description" content="([^"]*)"', t)
        titles[rel] = mt.group(1).strip() if mt else ""
        descs[rel] = md.group(1).strip() if md else ""
        ok = (mt and md and f'<link rel="canonical" href="{quote(BASE_URL + rel, safe=":/?=&%")}"' in t.replace("&amp;", "&")
              and 'property="og:image"' in t and 'name="twitter:card"' in t and 'property="og:title"' in t
              and 'property="og:description"' in t and 'property="og:url"' in t and '<html lang="ko">' in t)
        if not ok:
            meta_fail.append(rel)
        if not re.search(r"<h1[\s>]", t):
            h1_missing.append(rel)
        if "<style>" not in t or "--paper:" not in t.split("</style>")[0]:
            inline_css_missing.append(rel)
        if 'name="robots" content="noindex' in t:
            noindex_hits.append(rel)
    check("no <meta name=robots noindex>", not noindex_hits, noindex_hits[:5])
    check("every page has unique title/description, canonical, og/twitter meta", not meta_fail, meta_fail[:8])
    check("unique titles == page count (115)", len(titles) == len(html_files) and len(set(titles.values())) == len(html_files),
          (len(titles), len(set(titles.values()))))
    check("unique descriptions == page count (115)",
          len(descs) == len(html_files) and len(set(descs.values())) == len(html_files),
          (len(descs), len(set(descs.values()))))
    check("every page has <h1>", not h1_missing, h1_missing[:5])
    check("every page inlines the stylesheet in its first HTML <style>", not inline_css_missing, inline_css_missing[:5])

    # og:image file exists for every page
    og_missing = []
    for p in html_files:
        t = p.read_text(encoding="utf-8")
        m = re.search(r'property="og:image" content="([^"]+)"', t)
        if not m:
            og_missing.append(rel_of(p))
            continue
        u = m.group(1).replace("&amp;", "&")
        path = unquote(urlparse(u).path)
        if not path.startswith(BASE_PATH):
            og_missing.append(rel_of(p) + " external og")
            continue
        f = DIST / path[len(BASE_PATH):]
        if not f.is_file():
            og_missing.append(rel_of(p) + " -> " + path)
    check("og:image file exists for every page (115)", not og_missing, og_missing[:6])

    # all internal links and assets resolve
    link_fail = []
    href_re = re.compile(r'(?:href|src)="([^"#]+)(?:#[^"]*)?"')
    for p in html_files:
        rel = rel_of(p)
        t = p.read_text(encoding="utf-8")
        base_dir = posixpath_dirname(rel)
        for m in href_re.finditer(t):
            u = m.group(1)
            if u.startswith("http://") or u.startswith("https://") or u.startswith(("mailto:", "tel:", "data:", "javascript:")):
                continue
            if u.startswith(BASE_PATH):
                cand = u[len(BASE_PATH):]
            elif u.startswith("/"):
                link_fail.append(rel + " -> " + u)
                continue
            else:
                cand = (base_dir + "/" + u) if base_dir else u
            norm = posixpath_norm(cand)
            if norm not in rels and not (DIST / norm).is_file():
                unq = unquote(norm)
                if unq in rels or (DIST / unq).is_file():
                    continue
                if norm.startswith("../") or norm.startswith("/"):
                    link_fail.append(rel + " -> " + u)
                    continue
                link_fail.append(rel + " -> " + u)
    check("all internal links and assets resolve (115 pages)", not link_fail, link_fail[:10])

    # ---------- text hygiene
    html_blob = "\n".join(p.read_text(encoding="utf-8") for p in html_files)
    check("zero emoji in HTML (✕ ✓ ↺ UI glyphs allowed)", not EMOJI_RE.search(html_blob),
          EMOJI_RE.findall(html_blob)[:5])
    check("zero FORBIDDEN comparison phrases in HTML", not any(f in html_blob for f in FORBIDDEN),
          [f for f in FORBIDDEN if f in html_blob][:5])
    check("zero banned instruction-like phrases in HTML (15 patterns)",
          not any(b in html_blob for b in BANNED_PHRASES),
          [b for b in BANNED_PHRASES if b in html_blob][:5])
    check("zero grk_ in HTML", "grk_" not in html_blob)
    other_files = [p for p in DIST.rglob("*") if p.is_file() and p.suffix in (".js", ".css", ".json", ".txt", ".xml", ".svg")]
    other_blob = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in other_files)
    check("zero emoji in other dist files", not EMOJI_RE.search(other_blob), EMOJI_RE.findall(other_blob)[:5])
    check("zero banned phrases in other dist files", not any(b in other_blob for b in BANNED_PHRASES))
    check("zero grk_ / Bearer tokens in dist", "grk_" not in other_blob and "Bearer" not in other_blob)

    css = (SRC / "styles.css").read_text(encoding="utf-8")
    check("zero gradients in CSS", "gradient" not in css.lower())
    check("zero box-shadow in CSS", "box-shadow" not in css.lower())
    radii = re.findall(r"border-radius:\s*([^;]+);", css)
    allowed_radius = re.compile(r"^(0|50%|999px|[6-9]px|1[0-9]px|2[0-2]px)(\s+(0|50%|999px|[6-9]px|1[0-9]px|2[0-2]px))*(\s*/\s*[^;]+)?$")
    bad_radius = [r.strip() for r in radii if not allowed_radius.match(r.strip()) and "var(" not in r]
    check("v18 app card radii come from the radius scale (6~22px / 50% / 999px / 0)", not bad_radius, bad_radius[:6])
    for token in ("--paper: #FAF9F6", "--card: #FFFFFF", "--ink: #181816", "--line: #E7E4DC",
                  "--stamp: #B03A2E", "--teal: #1F5C58", "--danger: #b91c1c", "--muted: #5F5C55"):
        check(f"palette token {token}", token in css)
    check("hot badge #FFFFFF on #B03A2E contrast ≥ 4.5:1", contrast("#FFFFFF", "#B03A2E") >= 4.5, contrast("#FFFFFF", "#B03A2E"))
    check("muted #5F5C55 on paper #FAF9F6 contrast ≥ 4.5:1", contrast("#5F5C55", "#FAF9F6") >= 4.5, contrast("#5F5C55", "#FAF9F6"))
    check("teal #FFFFFF on #1F5C58 contrast ≥ 4.5:1", contrast("#FFFFFF", "#1F5C58") >= 4.5, contrast("#FFFFFF", "#1F5C58"))
    check("teal #1F5C58 on paper #FAF9F6 contrast ≥ 4.5:1", contrast("#1F5C58", "#FAF9F6") >= 4.5, contrast("#1F5C58", "#FAF9F6"))
    check("danger #b91c1c on white #FFFFFF contrast ≥ 4.5:1", contrast("#b91c1c", "#FFFFFF") >= 4.5, contrast("#b91c1c", "#FFFFFF"))
    check("display font Hahmlet with Korean serif fallback", "Hahmlet" in css and "Noto Serif KR" in css)
    check("every page links Google Fonts Hahmlet (display=swap)",
          all('family=Hahmlet' in p.read_text(encoding="utf-8") for p in html_files))

    # ---------- robots / sitemap
    robots = (DIST / "robots.txt").read_text(encoding="utf-8") if (DIST / "robots.txt").is_file() else ""
    check("robots.txt allows crawling and points to sitemap", "Allow: /" in robots and "Sitemap:" in robots)
    sm = (DIST / "sitemap.xml").read_text(encoding="utf-8") if (DIST / "sitemap.xml").is_file() else ""
    locs = re.findall(r"<loc>(.*?)</loc>", sm)
    want_locs = {BASE_URL + quote(r, safe="/") for r in rels if r != "404.html"}
    check("sitemap has 114 URLs and covers all non-404 pages (incl. 48 /b/)", len(locs) == 114 and set(locs) == want_locs,
          (len(locs), len(set(locs) ^ want_locs)))
    check("sitemap includes /b/ standalone pages", sum(1 for u in locs if "/b/" in u) == 48,
          sum(1 for u in locs if "/b/" in u))
    check("sitemap has no 404 entry", "404.html" not in sm)
    check("sitemap lastmod present", "<lastmod>" in sm)

    # ---------- v18.0 /b/ standalone brand pages
    b_title_ok = b_desc_ok = b_og_ok = b_h1_ok = b_link_ok = b_back_ok = b_gr_ok = 0
    b_bad = []
    all_brand_urls = {b["gr_url"]: (c["key"], b["name"], b["rank"]) for c in cats for b in c["brands"]}
    seen_b_urls = set()
    for p in b_pages:
        t = p.read_text(encoding="utf-8")
        if re.search(r"<title>[^<]+</title>", t):
            b_title_ok += 1
        if re.search(r'<meta name="description" content="[^"]{20,}"', t):
            b_desc_ok += 1
        if 'property="og:image"' in t:
            b_og_ok += 1
        if re.search(r"<h1[^>]*>[^<]+</h1>", t):
            b_h1_ok += 1
        found = [u for u in all_brand_urls if u in t]
        exact = re.search(r'id="b-gr-url">([^<]+)<', t)
        origin = re.search(r'id="b-gr-origin" href="([^"]+)"', t)
        if exact and origin and exact.group(1) in all_brand_urls and origin.group(1) == exact.group(1):
            b_gr_ok += 1
            seen_b_urls.add(exact.group(1))
        else:
            b_bad.append(rel_of(p) + f" brand-url {len(found)}")
        if re.search(r'href="\.\./c/[a-z0-9-]+\.html"', t):
            b_back_ok += 1
        if 'href="../index.html' in t:
            b_link_ok += 1
        if not t.startswith("<!doctype html>"):
            b_bad.append(rel_of(p))
    check("/b/ standalone: 48 pages with unique title/description (counted globally 115/115)", b_title_ok == 48 and b_desc_ok == 48)
    check("/b/ standalone: every page has og:image + <h1> + back links", b_og_ok == 48 and b_h1_ok == 48 and b_link_ok == 48 and b_back_ok == 48,
          (b_og_ok, b_h1_ok, b_link_ok, b_back_ok))
    check("/b/ standalone: each page carries exactly one brand's GenRank.com original direct link (48 unique)", b_gr_ok == 48 and len(seen_b_urls) == 48,
          (b_gr_ok, len(seen_b_urls), b_bad[:4]))

    # ---------- index.html — v18.0.1 first screen (1초 스와이프 매칭)
    home = (DIST / "index.html").read_text(encoding="utf-8")
    check(f"home: top app bar v18.0.1 · {week} chip matches snapshot week",
          f'id="top-chip">v18.0.1 · {week}<' in home)
    check("home: top status button (#status-btn) opens state sheet", 'id="status-btn"' in home and 'data-action="state-open"' in home)
    check("home: first section inside #home-view is the swipe app (no long intro/gate screen)",
          home.index('<div id="home-view">') < home.index('<section class="swipe-app" id="swipe-app"') < home.index('<div id="home-tail"'))
    check("home: swipe app sits before the static tail (deck is the first HTML content)",
          home.index('class="swipe-app"') < home.index('id="deck-card"') < home.index('id="home-tail"'))
    check("home: thin progress bar 1 / 8", 'id="deck-count">1 / 8<' in home and 'role="progressbar"' in home)
    check("home: card 1 is 「새벽 1시 형광등, 켜 둘까요?」", 'id="deck-q">새벽 1시 형광등, 켜 둘까요?<' in home)
    deck0_area = content["deck"][0]["area"]
    deck0_rw = risk["by_area"][deck0_area]
    deck0_w_txt = (f'id="deck-w">GenRank 실측 w {deck0_rw["w"]:.3f} · '
                   f'{build_site.esc(deck0_rw.get("cat_name") or "6개 영역 평균")} r {deck0_rw["r"]:.1f}<')
    check(f"home: card 1 shows the measured weight w {deck0_rw['w']:.3f} + GenRank original link computed from snapshot",
          deck0_w_txt in home and 'id="deck-src"' in home
          and f'id="deck-src" href="{build_site.esc(deck0_rw.get("gr_url") or "")}"' in home
          and build_site.esc(deck0_rw.get("gr_url") or "\0") in home, deck0_w_txt)
    check("home: live stamps 선 넘음 / 괜찮아 on the card", 'id="stamp-no"' in home and 'id="stamp-yes"' in home
          and '>선 넘음<' in home and '>괜찮아<' in home)
    check("home: card 1 mini graphic #deck-icon SVG (duotone lines, no gradient/shadow) + impact badge #deck-impact",
          'id="deck-icon"' in home and '<svg class="deck-svg"' in home and 'class="ic-a"' in home
          and 'linearGradient' not in home and 'filter=' not in home)
    deck0_cfg = content["bill"]["minutes"][deck0_area]
    deck0_periods = content["bill"]["days"] if deck0_cfg["unit"] == "day" else content["bill"]["weeks"]
    deck0_impact = deck0_cfg["m"] * deck0_periods * deck0_rw["w"] / 60.0  # same formula as build_site.Site.deck_impact_hours
    deck0_impact_cls = "is-high" if deck0_impact >= 5.0 else "is-low"
    check(f"home: card 1 impact badge 「이 규칙 터지면 학기 +{deck0_impact:.1f}시간」 + {deck0_impact_cls} computed from snapshot",
          f'id="deck-impact">이 규칙 터지면 학기 +{deck0_impact:.1f}시간<' in home
          and f'card-impact {deck0_impact_cls}"' in home)
    check("home: minimal bottom actions ✕ 선 넘음 / ↺ 되돌리기 / ✓ 괜찮아",
          'id="swipe-no"' in home and 'id="swipe-undo"' in home and 'id="swipe-yes"' in home
          and '✕</span><span class="sb-label">선 넘음' in home and '↺</span><span class="sb-label">되돌리기' in home
          and '✓</span><span class="sb-label">괜찮아' in home)
    check("home: undo button starts disabled (no answer yet)", re.search(r'id="swipe-undo"[^>]*disabled', home) is not None)
    check("home: sub tabs are exactly 방 침범 · 합의서 · 판결 (3 tabs)", home.count('data-tab="') == 3
          and 'data-tab="sim"' in home and 'data-tab="bill"' in home and 'data-tab="court"' in home
          and '>방 침범<' in home and '>합의서<' in home and '>판결<' in home)
    check("home: cumulative gauge (선 넘음 0장 · 누적 0 / 8장 · 학기 손실 0.0시간 · 0원)",
          all(x in home for x in ('id="gauge-count"', 'id="gauge-cards"', 'id="gauge-hours"', 'id="gauge-won"', '학기 손실')))
    check("home: old 4-tab bar / home-cta / start-btn removed",
          'id="home-cta"' not in home and 'id="start-btn"' not in home and 'data-tab="home"' not in home)

    # bs-state carries deck (8 cards), bill config, sources
    bs = re.search(r'<script id="bs-state" type="application/json">(.*?)</script>', home, re.S)
    state = json.loads(bs.group(1).replace("<\\/", "</")) if bs else {}
    check("home has inline app state JSON (bs-state)", bool(state))
    deck = state.get("deck", [])
    check("bs-state deck: 8 conflict cards with q + sub", len(deck) == 8 and all(c.get("q") and c.get("sub") for c in deck), len(deck))
    check("bs-state deck card 1 q/sub", deck and deck[0]["q"] == "새벽 1시 형광등, 켜 둘까요?" and deck[0]["area"] == "sleep")
    bill_cfg = state.get("bill", {})
    check("bs-state bill config: 16 weeks · 112 days · 8h sleep · 38 dB(A) · 10,320원",
          bill_cfg.get("weeks") == 16 and bill_cfg.get("days") == 112 and bill_cfg.get("recommendedSleepHours") == 8.0
          and bill_cfg.get("nightNoiseDb") == 38 and bill_cfg.get("minWageKrw") == 10320)
    check("bs-state bill doc number is 제 v18.0.1-20261220-42호", bill_cfg.get("docNo") == "제 v18.0.1-20261220-42호", bill_cfg.get("docNo"))
    sources = state.get("sources", [])
    src_urls = [s.get("url", "") for s in sources]
    check("bs-state sources: 6 external criteria with https URLs", len(sources) == 6 and all(u.startswith("https://") for u in src_urls), len(sources))
    check("bs-state risk carries w for all 8 areas", len(state.get("risk", {}).get("by_area", {})) == 8)
    check("bs-state risk w = 0.5 + r/100 for every area",
          all(abs(state["risk"]["by_area"][k]["w"] - (0.5 + state["risk"]["by_area"][k]["r"] / 100)) < 0.0006
              for k in state["risk"]["by_area"]))

    # ---------- home static #bill: external criteria table + assumptions + sample numbers
    bill_sec = home[home.index('id="bill"'):home.index('id="court"')]
    check("#bill section: sample bill card + external criteria table + assumptions table",
          'id="bill-preview-card"' in bill_sec and 'id="source-table"' in bill_sec and 'id="assume-table"' in bill_sec)
    for u in ("https://www.ewha.ac.kr/ewha/bachelor/calendar2027.do",
              "https://newdept.inha.ac.kr/bbs/naoe/477/197529/artclView.do",
              "https://www.sleepmed.or.kr/content/info/healthysleep02.html",
              "https://health.kdca.go.kr/healthinfo/biz/health/ntcnInfo/healthSourc/thtimtCntnts/thtimtCntntsView.do?thtimt_cntnts_sn=58",
              "https://www.law.go.kr/LSW/lsLinkCommonInfo.do?lspttninfSeq=114969",
              "https://www.minimumwage.go.kr/customer/notice/view.do?bultnId=4657"):
        check(f"#bill cites external source {u.split('/')[2]}", u in bill_sec)
    check("#bill states 16주 = 112일 · 8시간 · 38 dB(A) · 10,320원", all(x in bill_sec for x in ("16주", "112일", "8시간", "38 dB(A)", "10,320원")))
    sample_expect = {
        "pv-bill-sleep-h": f'{bill_sample["sleepHours"]:.1f}',
        "pv-bill-total-h": f'{bill_sample["totalHours"]:.1f}',
        "pv-bill-won": f'{bill_sample["amount"]:,}',
        "pv-bill-nights": str(bill_sample["nightsOver"]),
    }
    sample_got = {}
    for key, _ in sample_expect.items():
        m = re.search(rf'id="{key}">([^<]+)<', bill_sec)
        sample_got[key] = m.group(1) if m else None
    check("#bill sample numbers computed from snapshot: "
          + " / ".join(sample_expect.values()) + " (answers [1,4,1,4,1,4,1,4])",
          sample_got == sample_expect and f'측정 주 {week}<' in bill_sec, sample_got)
    check("#bill labels assumption vs external criteria (가정 · 공개 자료)",
          "가정" in bill_sec and "공개 자료" in bill_sec and "외부 기준" in bill_sec)
    check("#bill explains 2-person match comparison (엇갈린 카드만 붉은 카드)", "엇갈린 카드만 붉은 카드" in bill_sec)

    # ---------- state sheet (empty / slow / error UI trigger + recovery)
    for x in ('id="state-sheet"', 'id="state-btn-empty"', 'id="state-btn-slow"', 'id="state-btn-error"',
              'id="state-live"', '빈 결과 상태', '느린 응답 상태', 'API 오류 상태'):
        check(f"state sheet static: {x}", x in home)
    check("state sheet explains retry + last good snapshot recovery",
          "다시 불러오기" in home and "마지막 정상 스냅샷" in home)

    # ---------- preserved assets on home (simulator, court, derived, findings, week, trouble, quickstart)
    sim_sec = home[home.index('id="simulator"'):home.index('id="bill"')]
    check("preserved: 방 침범 시뮬레이터 #hero-plan SVG with 8 conflict zones", 'id="hero-plan"' in sim_sec and sim_sec.count('data-zone=') == 8)
    check("preserved: 6 생활 침범 칩 buttons", sim_sec.count('data-intrusion="') == 6, sim_sec.count('data-intrusion="'))
    check("preserved: 3 sample roommate presets", sim_sec.count('data-preset="') == 3)
    check("preserved: 4-direction quick select (절대 안 돼 / 곤란 / OK / 상관없음)", all(x in sim_sec for x in ('data-quick-choice="never"', 'data-quick-choice="hard"', 'data-quick-choice="ok"', 'data-quick-choice="none"')))
    court_sec = home[home.index('id="court"'):home.index('id="home-cards"')]
    check("preserved: 10초 갈등 판결소 #court — 6 cases, 2 sides, 3 situations",
          court_sec.count('data-court-case="') == 6 and court_sec.count('data-court-side="') == 2 and court_sec.count('data-court-situation="') == 3)
    check("preserved: 판결 영수증 canvas 1080×1350 + 판결 확정 save button + ledger",
          'id="receipt-canvas" width="1080" height="1350"' in court_sec and 'id="court-save"' in court_sec and 'id="court-ledger"' in court_sec)
    check("preserved: #numbers (knock door + 3 measured stats) and #quickstart mini preview", 'id="hero-numbers"' in home and 'id="quickstart"' in home and 'id="knock-btn"' in home)
    check("preserved: #findings · #week · #derived · #data · #situations(8) · #trouble",
          all(x in home for x in ('id="findings"', 'id="week"', 'id="derived"', 'id="data"', 'id="situations"', 'id="trouble"'))
          and home.count('class="sit-link"') == 8)
    check("preserved: revisit banner element #revisit", 'id="revisit"' in home)
    check("home: error/trouble table lists empty · slow · 8s timeout · restore snapshot rows",
          all(x in home[home.index('id="trouble"'):] for x in ("빈 결과", "느린 응답", "8초", "마지막 정상 스냅샷")))
    find_formulas = [build_site.esc(f["formula"]) for f in findings]
    check("home: measured findings (5) formulas recomputed from snapshot rendered",
          len(findings) == 5 and all(x in home for x in find_formulas),
          [x for x in find_formulas if x not in home][:2])
    cov_m = re.search(r"(\d+개 중 \d+개)", findings[0]["title"]) if findings else None
    mentions_m = re.search(r"모두 (\d+)회인데", findings[1]["body"]) if len(findings) > 1 else None
    jump_m = re.search(r"4주 만에 (\d+)계단", findings[2]["title"]) if len(findings) > 2 else None
    gap_m = re.search(r"(\d+\.\d+)배인 곳은", findings[4]["title"]) if len(findings) > 4 else None
    find_figures = [cov_m.group(1) if cov_m else None,
                    mentions_m.group(0) if mentions_m else None,
                    f"{jump_m.group(1)}계단" if jump_m else None,
                    f"{gap_m.group(1)}배" if gap_m else None]
    check("home: measured findings figures (coverage · 4-week mentions · 4-week jump · 1st/2nd gap) match snapshot computation",
          all(find_figures) and all(x in home for x in find_figures), find_figures)
    check("home: derived cross-index (65,535 · 484조합) preserved", "65,535" in home and "484" in home)
    check("home: weekly refresh facts (refresh-data.workflow.yml copy · GENRANK_API_KEY after registration)",
          "scripts/refresh-data.workflow.yml" in home and "GENRANK_API_KEY" in home)

    # first HTML direct GenRank.com <a> links
    glinks = re.findall(r'<a\b[^>]*href="(https://www\.genrank\.com[^"]*)"', home)
    guniq = set(glinks)
    check("first HTML direct GenRank.com <a> links ≥ 147 (v18: 149)", len(glinks) >= 147, len(glinks))
    check("first HTML GenRank links: 73 unique (categories 6 · brands 48 · questions 18 · methodology 1)", len(guniq) == 73, len(guniq))
    check("first HTML links all 6 GenRank category pages", sum(1 for c in cats if c["gr_url"] in glinks) == 6)
    check("first HTML links all 48 GenRank brand pages", sum(1 for c in cats for b in c["brands"] if b["gr_url"] in glinks) == 48)
    check("first HTML links all 18 GenRank question pages", sum(1 for c in cats for q in c["questions"] if q["gr_url"] in glinks) == 18)
    check("first HTML links GenRank methodology", "https://www.genrank.com/methodology?hl=ko" in glinks)

    # ---------- app.js — v18 swipe engine + bill + compare + state + preserved functions
    app_js = (SRC / "app.js").read_text(encoding="utf-8")
    check("zero emoji in app.js (✕ ✓ ↺ allowed)", not EMOJI_RE.search(app_js), EMOJI_RE.findall(app_js)[:5])
    check("app.js has no network call other than data/snapshot.json fetch",
          "fetch(" in app_js and app_js.count("fetch(") == app_js.count("fetch(SNAP_URL"))
    for fn in ("swipeDeck", "undoDeck", "finishDeck", "computeBill", "renderBill", "renderCompare",
               "deckUIHtml", "updateDeckGauge", "renderStateLive", "setDemoState", "restoreSnapshot",
               "onDeckPointerDown", "onDeckPointerMove", "onDeckPointerEnd", "onDeckKey"):
        check(f"app.js implements v18 function {fn}", f"function {fn}(" in app_js)
    for ev in ("pointerdown", "pointermove", "pointerup", "pointercancel"):
        check(f"app.js listens to {ev} for real drag swipes", f"addEventListener('{ev}'" in app_js)
    check("app.js drag: rotate + live stamp opacity + threshold fly-out",
          "rotate(' + rot + 'deg)" in app_js and "stamp-no" in app_js and "dragThreshold()" in app_js
          and "translateX(-120vw) rotate(-22deg)" in app_js)
    check("app.js keyboard: ArrowLeft / ArrowRight / Backspace / z",
          "e.key === 'ArrowLeft'" in app_js and "e.key === 'ArrowRight'" in app_js
          and "e.key === 'Backspace'" in app_js and "e.key === 'z'" in app_js)
    check("app.js swipe answers map: 선 넘음 = 1 · 괜찮아 = 4", "dir === 'no' ? 1 : 4" in app_js)
    check("app.js bill: 한 학기 방 규칙 청구서 + 4 stat ids + TOP 3 + 합의 1순위 + match link",
          "한 학기 방 규칙 청구서" in app_js and all(x in app_js for x in ('bill-sleep-h', 'bill-total-h', 'bill-won', 'bill-nights', 'bill-top3', 'bill-first', 'match-link')))
    check("app.js bill: external criteria source links + assumption note rendered",
          "sourceLinksHtml()" in app_js and "assumptionNote" in app_js and "SOURCES" in app_js)
    check("app.js compare view: clash cards (붉은 카드) + match list",
          "id=\"clash-list\"" in app_js and "clash-card" in app_js and "id=\"match-list\"" in app_js
          and "엇갈린 카드" in app_js and "data-clash-idx" in app_js)
    check("app.js 2-person match link flow: #me token starts deck in match mode; completion -> compare",
          "resetDeck('match', meAns.slice())" in app_js and "app.stage = 'compare'" in app_js and "deck-match-chip" in app_js)
    check("app.js state UI: empty / slow / failed with retry-data + restore-data + state-recover",
          "app.snapStatus === 'empty'" in app_js and "is-failed" in app_js and 'data-action="retry-data"' in app_js
          and 'data-action="restore-snapshot"' in app_js and 'data-action="state-recover"' in app_js)
    check("app.js state sheet: state-open / state-close / data-state triggers",
          "function openStateSheet(" in app_js and "'state-open'" in app_js and "setDemoState(ds.getAttribute('data-state'))" in app_js)
    check("app.js real fetch keeps 1.2s slow timer + 8s AbortController timeout + lastGood snapshot",
          "}, 1200);" in app_js and "}, 8000);" in app_js and "app.lastGood = data" in app_js)
    check("app.js preserved: computeSim · courtVerdict · paintReceipt · saveCourtVerdict · readCourtLedger",
          all(f"function {fn}(" in app_js for fn in ("computeSim", "courtVerdict", "paintReceipt", "saveCourtVerdict", "readCourtLedger")))
    check("app.js preserved: paintContract uses v18.0.1 doc number", "제 v18.0.1-" in app_js and "제 v17.0.1-" not in app_js)
    check("app.js v18.0.1: DECK_ICONS has all 8 area icons (sleep/clean/noise/food/temp/guest/budget/chores)",
          all(f"    {k}: SVG_OPEN" in app_js for k in ("sleep", "clean", "noise", "food", "temp", "guest", "budget", "chores")))
    check("app.js v18.0.1: deckCardTopHtml renders #deck-icon + #deck-impact 「이 규칙 터지면 학기 +」",
          "function deckCardTopHtml(" in app_js and 'id="deck-impact"' in app_js and "이 규칙 터지면 학기 +" in app_js
          and "function deckImpactHours(" in app_js)
    check("app.js preserved: 4 .ics builders incl weekly RRULE:FREQ=WEEKLY;BYDAY=MO",
          all(f"function {fn}(" in app_js for fn in ("buildDutyIcs", "buildReviewIcs", "buildLightsIcs", "buildWeeklyIcs"))
          and "RRULE:FREQ=WEEKLY;BYDAY=MO" in app_js)
    check("app.js preserved: localStorage last visit (banssik.v16.last) + revisit comparison + sim restore",
          "banssik.v16.last" in app_js and "function renderRevisit(" in app_js and "banssik.v16.sim" in app_js)
    check("app.js preserved: derived compare + slide2 contrast/source in bill",
          all(f"function {fn}(" in app_js for fn in ("derivedCompareHtml", "slide2ContrastHtml", "slide2SourceHtml")))

    # ---------- guide / trouble / court pages
    guide = (DIST / "guide" / "how-it-works.html").read_text(encoding="utf-8")
    check("guide page explains v18 1초 스와이프 8장 + 엇갈린 카드 비교 뷰",
          "1초 스와이프" in guide and "✕ 선 넘음" in guide and "엇갈린 카드만 붉은 카드" in guide)
    check("guide page cites external criteria sources (16주 · 8시간 · 38 dB(A) · 10,320원)",
          all(x in guide for x in ("16주", "8시간", "38 dB(A)", "10,320원", "대한수면학회", "질병관리청", "최저임금")))
    check("guide page explains data state UI (빈 결과 · 느린 응답 · API 오류 · 복구)",
          all(x in guide for x in ("빈 결과", "느린 응답", "API 오류", "마지막 정상 스냅샷")))
    trouble = (DIST / "guide" / "trouble.html").read_text(encoding="utf-8")
    check("trouble page lists empty / slow / timeout / link / storage / court-ledger states",
          all(x in trouble for x in ("빈 결과", "느린 응답", "8초", "공유 링크", "localStorage", "판결 장부")))

    # ---------- README
    readme_path = ROOT / "README.md"
    readme = readme_path.read_text(encoding="utf-8") if readme_path.is_file() else ""
    check("README.md exists", bool(readme))
    check("README: zero emoji (✕ ✓ ↺ allowed)", not EMOJI_RE.search(readme), EMOJI_RE.findall(readme)[:5])
    check("README: zero banned instruction-like phrases (15 patterns)", not any(b in readme for b in BANNED_PHRASES),
          [b for b in BANNED_PHRASES if b in readme][:5])
    check("README: zero FORBIDDEN comparison phrases", not any(f in readme for f in FORBIDDEN),
          [f for f in FORBIDDEN if f in readme][:5])
    check("README: no API key token", "grk_" not in readme and "Bearer " not in readme and "Authorization: Bearer" not in readme)
    top30 = "\n".join(readme.splitlines()[:30])
    check("README top: v18.0.1 title + live URL + GitHub URL + participant 0249",
          "v18.0.1" in readme.splitlines()[0] and "ahnhyojune1234.github.io/ai-blind-draft" in top30
          and "github.com/ahnhyojune1234/ai-blind-draft" in top30 and "0249" in top30)
    api_paths = ["GET /runs?language=ko&weeks=3", "GET /methodology?language=ko", "GET /models?language=ko",
                 "GET /categories?language=ko&limit=1000", "GET /categories/{key}/rankings?language=ko&limit=8",
                 "GET /categories/{key}/history?language=ko&weeks=5&top=8", "GET /categories/{key}/questions?language=ko&limit=3",
                 "GET /categories/{key}/matrix?language=ko&limit=8"]
    check("README top 30 lines: API v2 8 path summary table (GET /api/v2/...)",
          all(p in top30 for p in api_paths) and "api/v2" in top30, [p for p in api_paths if p not in top30])
    check("README top 30 lines: snapshot date 2026-12-20 + call counts 28", "2026-12-20" in top30 and "28" in top30)
    check("README top 30 lines: direct link count 149 (unique 73) + 115 HTML + /b/ 48",
          "149" in top30 and "115" in top30 and ("/b/" in top30 or "b/{slug}" in top30))
    check("README top 30 lines: mobile 390×844 v18 captures embedded (docs/screenshots/v18-*)",
          all(f"docs/screenshots/{n}" in top30 for n in ("v18-home-swipe-mobile.png", "v18-swipe-drag-mobile.png",
                                                         "v18-result-bill-mobile.png", "v18-error-state-mobile.png", "v18-home-desktop.png")))
    check("README top 30 lines: palette hex table", all(x in top30 for x in ("#FAF9F6", "#FFFFFF", "#181816", "#B03A2E", "#1F5C58", "#b91c1c")))
    check("README top 30 lines: typography + breakpoints", "Hahmlet" in top30 and "390" in top30 and "900px" in top30)
    check("README top 30 lines: external criteria source URLs",
          all(u in top30 for u in ("ewha.ac.kr", "sleepmed.or.kr", "law.go.kr", "minimumwage.go.kr")))
    check("README: v18 section — 1초 스와이프 엔진 · 한 학기 방 규칙 청구서 · 2인 매칭 비교 뷰",
          "1초 스와이프" in readme and "한 학기 방 규칙 청구서" in readme and "2인 매칭" in readme and "엇갈린 카드" in readme)
    check("README: bill formula + external criteria table (16주 112일 · 8시간 · 38 dB(A) · 10,320원)",
          all(x in readme for x in ("112일", "8시간", "38 dB(A)", "10,320원", "16주")))
    check("README: state UI section (빈 결과 · 느린 응답 · API 오류 · 재시도 · 마지막 정상 스냅샷 복구)",
          all(x in readme for x in ("빈 결과", "느린 응답", "API 오류", "다시 불러오기", "마지막 정상 스냅샷")))
    check("README: /b/ brand standalone section (48 pages, unique meta/OG, sitemap 114)",
          "/b/" in readme and "48" in readme and "114" in readme)
    check("README: preserved assets documented (침범 시뮬레이터 · 판결소 · 합의서 PNG · .ics · 재방문)",
          all(x in readme for x in ("시뮬레이터", "판결소", "합의서 PNG", "주간 재점검", "재방문")))
    check("README: weekly refresh facts (refresh-data.workflow.yml copy · GENRANK_API_KEY after registration)",
          "scripts/refresh-data.workflow.yml" in readme and "GENRANK_API_KEY" in readme)
    check("README: verify/test results filled in (verify_site / test_playwright numbers)", "verify_site" in readme and "test_playwright" in readme)
    for shot in ("v18-home-swipe-mobile.png", "v18-swipe-drag-mobile.png", "v18-result-bill-mobile.png",
                 "v18-error-state-mobile.png", "v18-home-desktop.png"):
        check(f"README embeds v18 capture docs/screenshots/{shot}", f"docs/screenshots/{shot}" in readme)
    for shot in ("v17-home-mobile.png", "v16-7-home-mobile.png"):
        check(f"README keeps archive capture docs/screenshots/{shot}", f"docs/screenshots/{shot}" in readme)

    # ---------- phone measurements
    phone_md = (DOCS / "phone.md").read_text(encoding="utf-8") if (DOCS / "phone.md").is_file() else ""
    check("docs/phone.md exists (v18.0.1)", bool(phone_md) and "v18.0.1" in phone_md)
    check("docs/phone.md measures 6 widths × 8 screens = 48", "0 / 48" in phone_md and all(str(w) in phone_md for w in (320, 360, 390, 412, 768, 1280)))
    check("docs/phone.md reports 0 horizontal overflow (0 / 48)", "**0 / 48**" in phone_md)
    check("docs/phone.md reports min tap 44px and min contrast 5.71:1", "**44px**" in phone_md and "**5.71:1**" in phone_md)
    pj = DOCS / "phone-v180.json"
    pdoc = json.loads(pj.read_text(encoding="utf-8")) if pj.is_file() else {}
    check("docs/phone-v180.json exists with 12 v18 first-screen elements",
          pdoc.get("width") == 390 and len(pdoc.get("elements", {})) == 12
          and all(pdoc["elements"].get(s) for s in ("#topbar", "#deck-card", "#deck-count", "#deck-bar", "#swipe-no", "#swipe-undo", "#swipe-yes", "#deck-gauge", ".tabbar")))
    check("phone-v180.json: overflow 0 · min tap ≥ 44px · contrast ≥ 4.5",
          pdoc.get("overflow") == 0 and (pdoc.get("minTapHeight") or 0) >= 44 and (pdoc.get("minContrast") or 0) >= 4.5,
          (pdoc.get("overflow"), pdoc.get("minTapHeight"), pdoc.get("minContrast")))
    els = pdoc.get("elements", {})
    check("390×844 first view: card ends above actions above gauge above tabbar; tabbar bottom ≤ 844",
          els.get("#deck-card", {}).get("top", 9999) >= 100 and els.get("#deck-card", {}).get("top", 0) + els.get("#deck-card", {}).get("height", 0)
          < els.get("#swipe-no", {}).get("top", 0) <= els.get("#deck-gauge", {}).get("top", 0) <= els.get(".tabbar", {}).get("top", 0) < 844)
    for old in ("phone-v164.json", "phone-v165.json", "phone-v166.json", "phone-v167.json", "phone-v170.json"):
        check(f"archive {old} kept", (DOCS / old).is_file())

    # ---------- screenshots (v18 5 required in docs/screenshots + workspace downloads mirror)
    want = {
        "v18-home-swipe-mobile.png": (390, 844),
        "v18-swipe-drag-mobile.png": (390, 844),
        "v18-result-bill-mobile.png": (390, 844),
        "v18-error-state-mobile.png": (390, 844),
        "v18-home-desktop.png": (1280, 800),
    }
    for name, size in want.items():
        p = DOCS / "screenshots" / name
        check(f"v18 screenshot docs/screenshots/{name} at {size[0]}×{size[1]}", p.is_file() and png_size(p) == size, png_size(p) if p.is_file() else "missing")
    dl = WORKSPACE / "downloads"
    if dl.is_dir():
        for name, size in want.items():
            p = dl / name
            check(f"v18 screenshot downloads/{name} at {size[0]}×{size[1]}", p.is_file() and png_size(p) == size, png_size(p) if p.is_file() else "missing")
    else:
        check("downloads/ mirror (workspace only; not in a clean checkout) — skipped", True)
    for shot in ("v17-home-mobile.png", "v16-7-home-mobile.png", "v16-6-home-mobile.png"):
        check(f"archive docs/screenshots/{shot} kept", (DOCS / "screenshots" / shot).is_file())

    # ---------- description draft (workspace tmp scratch; skipped if absent)
    draft_path = WORKSPACE / "tmp" / "genrank-v18-desc-draft.txt"
    if draft_path.is_file():
        draft = draft_path.read_text(encoding="utf-8")
        check("description draft ≤ 2,000 chars", 0 < len(draft) <= 2000, len(draft))
        check("description draft: zero banned phrases / FORBIDDEN / grk_", not any(b in draft for b in BANNED_PHRASES)
              and not any(f in draft for f in FORBIDDEN) and "grk_" not in draft)
        check("description draft: zero emoji", not EMOJI_RE.search(draft), EMOJI_RE.findall(draft)[:3])
        check("description draft carries API 8 paths + 149 direct links + 115 HTML",
              all(p in draft for p in api_paths) and "149" in draft and "115" in draft)
        check("description draft carries external criteria sources", all(u in draft for u in ("ewha.ac.kr", "sleepmed.or.kr", "law.go.kr", "minimumwage.go.kr")))
        check("description draft covers swipe engine + bill + match compare + error state UI",
              "스와이프" in draft and "한 학기 방 규칙 청구서" in draft and "엇갈린 카드" in draft and "빈 결과" in draft and "느린 응답" in draft and "API 오류" in draft)
    else:
        check("description draft (workspace tmp/ scratch) not present — skipped", True)

    # ---------- banned phrases across sources/docs/scripts/README
    scan_files = [p for p in list(SRC.rglob("*")) + list(DOCS.rglob("*.md")) + list((ROOT / "scripts").rglob("*.py"))
                  if p.is_file() and p.suffix in (".js", ".css", ".json", ".py", ".md")]
    scan_blob = "\n".join(p.read_text(encoding="utf-8", errors="ignore") for p in scan_files) + "\n" + readme
    check("banned instruction-like phrases: 0 hits across README + dist(115) + src + docs + scripts (except this checker)",
          not any(b in scan_blob for b in BANNED_PHRASES),
          [b for b in BANNED_PHRASES if b in scan_blob][:5])

    passed = sum(1 for _, ok, _ in results if ok)
    print(f"verify_site: {passed}/{len(results)} checks passed")
    return 0 if passed == len(results) else 1


def posixpath_dirname(rel: str) -> str:
    return rel.rsplit("/", 1)[0] if "/" in rel else ""


def posixpath_norm(p: str) -> str:
    out = []
    for seg in p.split("/"):
        if seg in ("", "."):
            continue
        if seg == "..":
            if out:
                out.pop()
            else:
                return "../" + "/".join(out)
        else:
            out.append(seg)
    return "/".join(out)


if __name__ == "__main__":
    sys.exit(main())
