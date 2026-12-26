#!/usr/bin/env python3
"""Verifier for 「반씩 살기」 v16 dist/.

Checks
  * page inventory (home 1 + situations 8 + categories 6 + brands 48 + guide 1 + 404 1)
  * unique <title>, <meta description>, canonical, og/twitter meta, og:image file exists
  * lang=ko, charset, viewport, no noindex
  * every internal link / asset resolves inside dist/
  * zero `grk_` API keys, zero Bearer tokens, zero forbidden GenRank-grading phrases
  * zero emoji, zero CSS gradients
  * sitemap.xml completeness + robots.txt
  * snapshot structure (GenRank.com API v2, 2026-12-20 week, 6 categories x 8 brands x 3 questions)
  * v16.1 design: 2-column interactive hero + floor plan SVG (8 zones, 3 stamp-red hot zones), 3 sample
    roommate switcher buttons, print-menu CSS (paper/ink/stamp/teal, 0 shadow, 0 rounded card, Hahmlet)
"""
from __future__ import annotations

import html as htmlmod
import json
import re
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlparse

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SRC = ROOT / "src"
DATA = ROOT / "data"

BASE_URL = "https://ahnhyojune1234.github.io/ai-blind-draft/"
BASE_PATH = "/ai-blind-draft/"

FORBIDDEN = [
    "편향", "불일치", "합의율", "합의도", "언급률", "멘션", "비교표",
    "AI 서비스마다", "AI별", "AI 6곳", "6개 AI", "여섯 AI", "6곳의",
    "추천이 같은지", "추천이 다른지", "언급 횟수", "일치도", "일치율", "AI 편향",
]
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2B00-\u2BFF]"
)

results: list[tuple[str, bool, str]] = []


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


def check(name: str, ok: bool, detail: str = "") -> bool:
    results.append((name, bool(ok), "" if ok else str(detail)[:300]))
    if not ok:
        print("FAIL  " + name + (f"  -> {detail}"[:300] if detail else ""))
    return bool(ok)


def rel_of(p: Path) -> str:
    return p.relative_to(DIST).as_posix()


def main() -> int:
    check("dist/ exists", DIST.is_dir())
    check("index.html exists", (DIST / "index.html").is_file())
    html_files = sorted(DIST.rglob("*.html"))
    rels = {rel_of(p) for p in html_files}

    # ---------- page inventory
    expected = {"index.html", "404.html", "guide/how-it-works.html"}
    expected |= {f"situations/{p.stem}.html" for p in (DIST / "situations").glob("*.html")} if (DIST / "situations").is_dir() else set()
    check("page count = 65", len(html_files) == 65, f"{len(html_files)} HTML files")
    check("8 situation pages", len(list((DIST / "situations").glob("*.html"))) == 8)
    cat_pages = [p for p in (DIST / "c").glob("*.html")]
    check("6 category pages", len(cat_pages) == 6, len(cat_pages))
    brand_pages = [p for p in (DIST / "c").glob("*/*.html")]
    check("48 brand pages", len(brand_pages) == 48, len(brand_pages))
    check("guide page", (DIST / "guide" / "how-it-works.html").is_file())
    check("404 page", (DIST / "404.html").is_file())

    # ---------- snapshot
    snap = json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))
    check("snapshot source = GenRank.com API v2", snap.get("source") == "GenRank.com API v2", snap.get("source"))
    check("snapshot schema ban-ssik/snapshot/v1", snap.get("schema") == "ban-ssik/snapshot/v1")
    check("snapshot week 2026-12-20 / 2026-52", snap.get("week_start") == "2026-12-20" and snap.get("edition") == "2026-52",
          (snap.get("week_start"), snap.get("edition")))
    cats = snap.get("categories", [])
    check("snapshot 6 categories", len(cats) == 6, len(cats))
    tot_brands = sum(len(c.get("brands", [])) for c in cats)
    check("snapshot 48 brands (6x8)", tot_brands == 48, tot_brands)
    check("every category has 8 brands, 3 questions, GenRank urls",
          all(len(c.get("brands", [])) == 8 and len(c.get("questions", [])) == 3
              and c.get("gr_url", "").startswith("https://www.genrank.com/")
              and all(b.get("gr_url", "").startswith("https://www.genrank.com/") for b in c["brands"])
              for c in cats))
    check("snapshot week matches categories", all(c.get("week_start") == "2026-12-20" for c in cats))
    cat_keys = {c["key"] for c in cats}
    check("snapshot category keys",
          cat_keys == {"products-health-sleep", "products-home-cleaning", "services-food",
                       "places-study-cafes", "software-entertainment-videostreaming", "products-home-air"},
          cat_keys)

    dist_snap_path = DIST / "data" / "snapshot.json"
    check("dist/data/snapshot.json exists", dist_snap_path.is_file())
    if dist_snap_path.is_file():
        dist_snap = json.loads(dist_snap_path.read_text(encoding="utf-8"))
        check("dist snapshot brands have page path for candidate links",
              all(b.get("page", "").startswith("c/") for c in dist_snap["categories"] for b in c["brands"]))

    # ---------- per HTML page meta
    titles: dict[str, str] = {}
    descs: dict[str, str] = {}
    og_images: set[str] = set()
    noindex_hits = []
    meta_fail = []
    link_fail = []
    emoji_hits = []
    forbidden_hits = []
    key_hits = []
    h1_missing = []

    attr_re = re.compile(r'\b(?:href|src)\s*=\s*"([^"]+)"')
    for p in html_files:
        rel = rel_of(p)
        text = p.read_text(encoding="utf-8")
        if re.search(r'name=["\']robots["\'][^>]*noindex', text, re.I):
            noindex_hits.append(rel)
        m_t = re.search(r"<title>(.*?)</title>", text, re.S)
        m_d = re.search(r'<meta name="description" content="([^"]*)"', text)
        m_c = re.search(r'<link rel="canonical" href="([^"]*)"', text)
        m_oi = re.search(r'<meta property="og:image" content="([^"]*)"', text)
        m_ot = re.search(r'<meta property="og:title" content="([^"]*)"', text)
        m_od = re.search(r'<meta property="og:description" content="([^"]*)"', text)
        m_ou = re.search(r'<meta property="og:url" content="([^"]*)"', text)
        m_tw = re.search(r'<meta name="twitter:card" content="summary_large_image"', text)
        t = htmlmod.unescape(m_t.group(1)).strip() if m_t else ""
        d = htmlmod.unescape(m_d.group(1)).strip() if m_d else ""
        if not t or not d or not m_c or not m_oi or not m_ot or not m_od or not m_ou or not m_tw:
            meta_fail.append((rel, "missing meta"))
            continue
        if t in titles:
            meta_fail.append((rel, f"duplicate title with {titles[t]}"))
        titles[t] = rel
        if d in descs:
            meta_fail.append((rel, f"duplicate description with {descs[d]}"))
        descs[d] = rel
        want_canon = BASE_URL + quote(rel)
        if m_c.group(1) != want_canon:
            meta_fail.append((rel, f"canonical {m_c.group(1)} != {want_canon}"))
        if m_ou.group(1) != want_canon:
            meta_fail.append((rel, "og:url != canonical"))
        og_rel = m_oi.group(1).replace(BASE_URL, "")
        og_images.add(og_rel)
        if not (DIST / unquote(og_rel)).is_file():
            meta_fail.append((rel, f"og:image missing {og_rel}"))
        if 'lang="ko"' not in text or 'charset="utf-8"' not in text or 'name="viewport"' not in text:
            meta_fail.append((rel, "lang/charset/viewport missing"))
        if not re.search(r"<h1[\s>]", text):
            h1_missing.append(rel)
        if "<main" not in text:
            meta_fail.append((rel, "no <main>"))

        # links
        for href in attr_re.findall(text):
            h = htmlmod.unescape(href).strip()
            if not h or h.startswith(("#", "http://", "https://", "mailto:", "tel:", "data:", "javascript:")):
                continue
            path_part = h.split("#", 1)[0].split("?", 1)[0]
            if not path_part:
                continue
            if path_part.startswith("/"):
                if not path_part.startswith(BASE_PATH):
                    link_fail.append((rel, h, "absolute outside base path"))
                    continue
                target = DIST / unquote(path_part[len(BASE_PATH):])
            else:
                target = (p.parent / unquote(path_part)).resolve()
            if str(target).endswith("/") or target.is_dir():
                target = target / "index.html"
            try:
                target.relative_to(DIST.resolve())
            except ValueError:
                link_fail.append((rel, h, "escapes dist"))
                continue
            if not target.is_file():
                link_fail.append((rel, h, "missing"))

        # emoji / forbidden / key
        em = EMOJI_RE.findall(text)
        if em:
            emoji_hits.append((rel, em[:5]))
        for f in FORBIDDEN:
            if f in text:
                forbidden_hits.append((rel, f))
        if "grk_" in text:
            key_hits.append((rel, "grk_"))

    check("no <meta name=robots noindex>", not noindex_hits, noindex_hits[:5])
    check("every page has unique title/description, canonical, og/twitter meta, og:image file", not meta_fail, meta_fail[:8])
    check("unique titles == page count", len(titles) == len(html_files), (len(titles), len(html_files)))
    check("unique descriptions == page count", len(descs) == len(html_files), (len(descs), len(html_files)))
    check("every page has <h1>", not h1_missing, h1_missing[:5])
    check("all internal links and assets resolve", not link_fail, link_fail[:10])
    check("zero emoji in HTML", not emoji_hits, emoji_hits[:5])
    check("zero forbidden phrases in HTML", not forbidden_hits, forbidden_hits[:5])
    check("zero grk_ in HTML", not key_hits, key_hits[:5])

    # ---------- other files
    other_files = [p for p in DIST.rglob("*") if p.is_file() and p.suffix in (".js", ".css", ".json", ".txt", ".xml", ".svg")]
    other_emoji = []
    other_forbidden = []
    other_key = []
    other_bearer = []
    for p in other_files:
        text = p.read_text(encoding="utf-8", errors="replace")
        if EMOJI_RE.search(text):
            other_emoji.append(rel_of(p))
        for f in FORBIDDEN:
            if f in text:
                other_forbidden.append((rel_of(p), f))
        if "grk_" in text:
            other_key.append(rel_of(p))
        if re.search(r"Bearer\s+[A-Za-z0-9_\-\.]{8,}", text):
            other_bearer.append(rel_of(p))
    check("zero emoji in JS/CSS/JSON/txt/xml", not other_emoji, other_emoji[:5])
    check("zero forbidden phrases in other dist files", not other_forbidden, other_forbidden[:5])
    check("zero grk_ in other dist files", not other_key, other_key[:5])
    check("zero Bearer tokens in dist", not other_bearer, other_bearer[:5])

    css = (DIST / "assets" / "styles.css").read_text(encoding="utf-8")
    check("zero gradients in CSS", "gradient" not in css.lower())
    check("zero box-shadow in CSS", "box-shadow" not in css.lower())
    radii = re.findall(r"border-radius:\s*([^;]+);", css)
    check("no rounded card corners (border-radius 0 only)",
          len(radii) > 0 and all(v.strip() in ("0", "0px") for v in radii), radii[:5])
    check("v16.1 palette tokens (paper/ink/stamp/teal)",
          all(tok in css for tok in ["--paper: #FAF9F6", "--ink: #181816", "--stamp: #B03A2E", "--teal: #1F5C58"]))
    hot_rule = re.search(r"\.tag-hot\s*\{([^}]*)\}", css)
    check("hot conflict badge text is #FFFFFF on stamp red",
          bool(hot_rule) and "color: #FFFFFF" in hot_rule.group(1) and "background: var(--stamp)" in hot_rule.group(1),
          hot_rule.group(1) if hot_rule else "no .tag-hot rule")
    check("hot badge #FFFFFF on #B03A2E contrast ≥ 4.5:1", contrast("#FFFFFF", "#B03A2E") >= 4.5, contrast("#FFFFFF", "#B03A2E"))
    check("mild grey badge #5F5C55 on paper #FAF9F6 contrast ≥ 4.5:1", contrast("#5F5C55", "#FAF9F6") >= 4.5, contrast("#5F5C55", "#FAF9F6"))
    check("no bare .area-rank color override (v16.1 muted-on-red bug guard)",
          re.search(r"(?<![\w.-])\.area-rank\s*\{", css) is None and ".area-rank.tag-mute" in css)
    check("display font Hahmlet with Korean serif fallback",
          '"Hahmlet", "Noto Serif KR"' in css and '"Noto Serif CJK KR"' in css)
    check("every page links Google Fonts Hahmlet (display=swap)",
          all("fonts.googleapis.com/css2?family=Hahmlet" in p.read_text(encoding="utf-8")
              and "display=swap" in p.read_text(encoding="utf-8") for p in html_files))
    check("floor plan zone styling: stamp-red .zone.is-hot states",
          ".zone.is-hot .zone-bg" in css and ".zone.is-hot .zone-tag rect" in css)
    app_js = (DIST / "assets" / "app.js").read_text(encoding="utf-8")
    check("zero emoji in app.js", not EMOJI_RE.search(app_js))
    check("app.js has no network call other than data/snapshot.json fetch",
          app_js.count("fetch(") == 1 and "data/snapshot.json" in app_js)

    # source scans
    for label, path in [("src/app.js", SRC / "app.js"), ("src/styles.css", SRC / "styles.css"), ("src/content.json", SRC / "content.json")]:
        t = path.read_text(encoding="utf-8")
        check(f"zero emoji/forbidden/grk_ in {label}", not EMOJI_RE.search(t) and "grk_" not in t and not any(f in t for f in FORBIDDEN))
    for label, path in [("scripts/build_data.py", ROOT / "scripts" / "build_data.py"),
                        ("scripts/build_site.py", ROOT / "scripts" / "build_site.py"),
                        ("scripts/og_images.py", ROOT / "scripts" / "og_images.py"),
                        ("scripts/verify_site.py", ROOT / "scripts" / "verify_site.py"),
                        ("site.config.json", ROOT / "site.config.json")]:
        t = path.read_text(encoding="utf-8")
        # an actual key value looks like grk_ followed by 8+ token characters; the bare prefix is fine
        ok = re.search(r"grk_[A-Za-z0-9_\-]{8,}", t) is None
        check(f"no hardcoded API key in {label}", ok)
    for p in [DATA / "snapshot.json"]:
        t = p.read_text(encoding="utf-8")
        check("no grk_ in data/snapshot.json", "grk_" not in t and "Bearer" not in t)

    # ---------- robots / sitemap
    robots = (DIST / "robots.txt").read_text(encoding="utf-8") if (DIST / "robots.txt").is_file() else ""
    check("robots.txt allows crawling and points to sitemap",
          "User-agent: *" in robots and "Allow: /" in robots and "Disallow: /" not in robots
          and f"Sitemap: {BASE_URL}sitemap.xml" in robots, robots)
    sm_path = DIST / "sitemap.xml"
    check("sitemap.xml exists", sm_path.is_file())
    if sm_path.is_file():
        sm = sm_path.read_text(encoding="utf-8")
        locs = re.findall(r"<loc>(.*?)</loc>", sm)
        want = {BASE_URL + quote(rel) for rel in rels if rel != "404.html"}
        check("sitemap has 64 URLs and all non-404 pages", len(locs) == 64 and set(locs) == want,
              (len(locs), len(want), len(set(locs) ^ want)))
        check("sitemap has no 404 entry", "404.html" not in sm)
        check("sitemap lastmod present", sm.count("<lastmod>") == 64)

    # ---------- required content
    home = (DIST / "index.html").read_text(encoding="utf-8")
    for needle in ["반씩 살기", "둘이 3분 만에 쓰는 방 규칙 합의서", "혼자 10초 만에 체험하기",
                   "야행성 룸메", "깔끔주의 룸메", "배달파 룸메", "preset-owl", "preset-clean", "preset-delivery",
                   "내 답 고르기 시작", "이번 달 체크판", "GenRank.com", "2026-12-20", "상황별 방 규칙 8가지",
                   "GenRank.com API v2"]:
        check(f"home contains: {needle}", needle in home)
    check("home is static content (no JS required): hero + 8 situations + 6 categories in HTML",
          home.count("sit-link") == 8 and home.count("cat-link") == 6)
    check("home has inline app state JSON (bs-state)", 'id="bs-state"' in home)
    check("home has inline app state with planSvg template", '"planSvg"' in home.split('<script id="bs-state"')[1])

    # ---------- v16.1 interactive hero (static HTML, before the bs-state JSON)
    hero = home.split('<script id="bs-state"')[0]
    check("hero subtitle v16.1 copy", "입주 전날 밤, 둘이 3분 만에 끝내는 방 규칙 합의서" in hero)
    check("hero floor plan SVG with 8 conflict zones", 'id="hero-plan"' in hero and hero.count("data-zone=") == 8)
    hero_hot = re.findall(r'class="zone is-hot" data-zone="([a-z]+)"', hero)
    check("hero plan statically highlights the default sample (sleep, noise, guest)",
          hero_hot == ["sleep", "noise", "guest"], hero_hot)
    check("hero has 3 sample roommate switcher buttons",
          hero.count("data-preset=") == 3 and all(f'id="preset-{pid}"' in hero for pid in ("owl", "clean", "delivery")))
    check("hero readout shows default score 44 / 100 + band + 3-line summary",
          'id="hero-score">44<' in hero and 'id="hero-band"' in hero
          and hero.count('<li class=') == 3 and 'id="hero-summary"' in hero)
    check("hero has one-tap 합의서 열기 link to #demo=owl", 'id="agree-open"' in hero and 'href="#demo=owl"' in hero)
    check("hero keeps both primary actions (내 답 고르기 시작 / 이번 달 체크판)",
          'id="start-btn"' in hero and 'href="#board"' in hero)
    check("hero plan contains all 8 area zone labels",
          all(lbl in hero for lbl in ["냉난방", "수면·조명", "예산", "청소", "소음", "빨래·쓰레기", "야식", "손님·귀가"]))

    sit = (DIST / "situations" / "sleep.html").read_text(encoding="utf-8")
    check("situation page has FAQ JSON-LD", '"@type": "FAQPage"' in sit and "application/ld+json" in sit)
    check("situation page has GenRank source link + week", "GenRank.com 원본 ↗" in sit and "측정 주 2026-12-20" in sit)
    cat = (DIST / "c" / "products-health-sleep.html").read_text(encoding="utf-8")
    check("category page has 8 ranked brands + week + source links",
          cat.count('class="rank-row"') == 8 and "2026-12-20" in cat and cat.count("GenRank.com 원본 ↗") == 8)
    check("category page has 5-week history table", "5주 순위 추이" in cat and "rank-table" in cat)
    brand_files = sorted((DIST / "c" / "products-health-sleep").glob("*.html"))
    check("sleep category has 8 brand pages", len(brand_files) == 8, len(brand_files))
    bp = brand_files[0].read_text(encoding="utf-8")
    check("brand page has rank/week/GenRank link/back links",
          "GenRank 실측" in bp and "GenRank.com 원본 페이지 보기 ↗" in bp and "측정 주" in bp and "../products-health-sleep.html" in bp)
    check("guide page distinguishes GenRank 실측 vs 사용자 입력",
          "GenRank 실측" in (DIST / "guide" / "how-it-works.html").read_text(encoding="utf-8")
          and "사용자 입력" in (DIST / "guide" / "how-it-works.html").read_text(encoding="utf-8"))
    e404 = (DIST / "404.html").read_text(encoding="utf-8")
    check("404 page links home via base path", f'href="{BASE_PATH}index.html"' in e404)

    # ---------- README + screenshots
    readme_p = ROOT / "README.md"
    check("README.md exists", readme_p.is_file())
    if readme_p.is_file():
        rt = readme_p.read_text(encoding="utf-8")
        check("README: zero emoji", not EMOJI_RE.search(rt), EMOJI_RE.findall(rt)[:3])
        check("README: no API key token", re.search(r"grk_[A-Za-z0-9_\-]{8,}", rt) is None)
        for needle in ["서비스 요약표", "`GenRank 실측` vs `사용자 입력`", "호출한 GenRank API", "오류 처리 코드 스니펫",
                       "verify_site.py` **111/111", "test_playwright.py` **177/177"]:
            check(f"README contains: {needle}", needle in rt)
        for shot in ["v16-1-home-desktop.png", "v16-1-home-mobile.png", "v16-1-result-agreement.png",
                     "v16-1-exported-contract.png", "v16-1-error-fallback.png",
                     "v16-home-desktop.png", "v16-home-mobile.png", "v16-result-agreement.png",
                     "v16-exported-contract.png", "v16-error-fallback.png"]:
            check(f"README embeds docs/screenshots/{shot}",
                  f"docs/screenshots/{shot}" in rt and (ROOT / "docs" / "screenshots" / shot).is_file())

    # ---------- summary
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"verify_site: {passed}/{total} checks passed")
    if passed != total:
        print("FAILED CHECKS:")
        for name, ok, detail in results:
            if not ok:
                print(f" - {name}: {detail}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
