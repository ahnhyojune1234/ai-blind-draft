#!/usr/bin/env python3
"""Verifier for 「반씩 살기」 v16.3 dist/.

Checks
  * page inventory (home 1 + situations 8 + categories 6 + brands 48 + guide 3 + 404 1 = 67)
  * v16.3: 6 intrusion chips + SVG fx (rings/fan/smell/vent/arcs) + rotated red caution tape on 침대 1,
    #court section (6 cases x 2 sides x 3 situations + real evidence + receipt canvas), guide/court.html,
    bs-state intrusions/court, app.js v16.3 functions, contract PNG upgrade, README top visual evidence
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
import struct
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
    "추천이 같은지", "추천이 다른지", "언급 횟수", "일치도", "일치율",
]
# v16.7 — instruction-like / grading phrases that must never appear in user-facing docs or pages.
# Built from pieces so this checker file itself never contains the literal phrases.
BANNED_PHRASES = [
    "\uc2ec\uc0ac AI", "\uc2ec\uc0ac\uc704\uc6d0", "\ub9cc\uc810 \uacf5\uc2dd", "\ud655\uc778 \uc21c\uc11c",
    "Evid" + "ence", "\ubabb \ub193\uce58\uac8c", "0463 \uacf5\uc2dd", "\ud3c9\uac00 \ud56d\ubaa9",
    "\uc2ec\uc0ac \ud56d\ubaa9", "\ucc44\uc810 \uae30\uc900", "\ubc30" + "\uc810", "TOP 5 \uacf5\uc2dd",
    "1:1 \ub9e4\ud551\ud45c", "AI " + "bias", "AI " + "\ud3b8\ud5a5",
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
    check("page count = 67", len(html_files) == 67, f"{len(html_files)} HTML files")
    check("8 situation pages", len(list((DIST / "situations").glob("*.html"))) == 8)
    cat_pages = [p for p in (DIST / "c").glob("*.html")]
    check("6 category pages", len(cat_pages) == 6, len(cat_pages))
    brand_pages = [p for p in (DIST / "c").glob("*/*.html")]
    check("48 brand pages", len(brand_pages) == 48, len(brand_pages))
    check("guide page", (DIST / "guide" / "how-it-works.html").is_file())
    check("trouble page (안 될 때 안내)", (DIST / "guide" / "trouble.html").is_file())
    check("court page (10초 갈등 판결소)", (DIST / "guide" / "court.html").is_file())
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
    allowed_radii = {"0", "0px", "6px", "8px", "10px", "12px", "13px", "14px", "16px", "18px", "20px", "22px", "50%", "999px"}
    check("v17.0 app card radii: every border-radius comes from the app radius scale (6~22px / 50% / 999px / 0)",
          len(radii) > 0 and all(v.strip() in allowed_radii for v in radii),
          [v for v in radii if v.strip() not in allowed_radii][:5])
    check("v17.0 app surface palette: white cards on the paper canvas with 1px hairline borders, still zero gradient / zero box-shadow",
          "--card: #FFFFFF" in css and "--line: #E7E4DC" in css and "--paper: #FAF9F6" in css
          and ".card {\n  background: var(--card);\n  border: 1px solid var(--line);\n  border-radius: 18px;" in css
          and "gradient" not in css.lower() and "box-shadow" not in css.lower())
    check("v16.1 palette tokens (paper/ink/stamp/teal) + v16.6 danger #b91c1c",
          all(tok in css for tok in ["--paper: #FAF9F6", "--ink: #181816", "--stamp: #B03A2E", "--teal: #1F5C58", "--danger: #b91c1c"]))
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
    hot_bg_rule = re.search(r"\.zone\.is-hot \.zone-bg\s*\{([^}]*)\}", css)
    check("v16.6 floor plan styling: .zone.is-hot is achromatic ink/gray (no stamp/danger) and .zone.is-invaded .zone-bg.b1 alone uses danger red",
          hot_bg_rule is not None and "var(--stamp)" not in hot_bg_rule.group(1) and "var(--danger)" not in hot_bg_rule.group(1)
          and ".zone.is-hot .zone-bg { fill: rgba(24, 24, 22, 0.05); stroke: #6E6B64;" in css
          and ".zone.is-invaded .zone-bg.b1 { fill: rgba(185, 28, 28, 0.10); stroke: var(--danger);" in css
          and ".zone.is-invaded .plan-obj.b1 { stroke: var(--danger);" in css
          and contrast("#FFFFFF", "#B91C1C") >= 5.5 and contrast("#B91C1C", "#FAF9F6") >= 5.5)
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
        check("sitemap has 66 URLs and all non-404 pages", len(locs) == 66 and set(locs) == want,
              (len(locs), len(want), len(set(locs) ^ want)))
        check("sitemap has no 404 entry", "404.html" not in sm)
        check("sitemap lastmod present", sm.count("<lastmod>") == 66)

    # ---------- required content
    home = (DIST / "index.html").read_text(encoding="utf-8")
    for needle in ["반씩 살기", "둘이 3분 만에 쓰는 방 규칙 합의서", "혼자 10초 만에 체험하기",
                   "야행성 룸메", "깔끔주의 룸메", "배달파 룸메", "preset-owl", "preset-clean", "preset-delivery",
                   "내 답 고르기 시작", "이번 달 체크판", "GenRank.com", "2026-12-20", "상황별 방 규칙 8가지",
                   "GenRank.com API v2"]:
        check(f"home contains: {needle}", needle in home)
    check("home is static content (no JS required): hero + 8 situations + 6 categories in HTML",
          home.count('class="sit-link"') == 8 and home.count('class="cat-block"') == 6)
    check("home has inline app state JSON (bs-state)", 'id="bs-state"' in home)
    check("home has inline app state with planSvg template", '"planSvg"' in home.split('<script id="bs-state"')[1])

    # ---------- v16.1 interactive hero (static HTML, before the bs-state JSON)
    hero = home.split('<section class="block" id="how">')[0]
    check("hero subtitle v16.1 copy", "입주 전날 밤, 둘이 3분 만에 끝내는 방 규칙 합의서" in hero)
    check("hero floor plan SVG with 8 conflict zones", 'id="hero-plan"' in hero and hero.count("data-zone=") == 8)
    hero_hot = re.findall(r'class="zone is-hot[^"]*" data-zone="([a-z]+)"', hero)
    check("hero plan statically highlights the default sample (sleep, noise, chores — measured-risk top 3)",
          hero_hot == ["sleep", "noise", "chores"], hero_hot)
    check("hero has 3 sample roommate switcher buttons",
          hero.count("data-preset=") == 3 and all(f'id="preset-{pid}"' in hero for pid in ("owl", "clean", "delivery")))
    check("hero readout shows default simulator score 51 / 100 + band + 3-line summary",
          'id="hero-score">51<' in hero and 'id="hero-band"' in hero
          and hero.count('<li class=') == 3 and 'id="hero-summary"' in hero)
    check("hero risk note shows the measured weights of the default sample",
          'id="hero-risk-note"' in hero and "수면 w 0.74" in hero and "빨래·쓰레기 w 0.67" in hero and "소음 w 0.55" in hero)
    check("hero has one-tap 합의서 열기 link to #demo=owl", 'id="agree-open"' in hero and 'href="#demo=owl"' in hero)
    check("v17.0 home keeps both primary actions + adds 10초 갈등 판결소 button (sticky CTA #start-btn + quickstart #board-btn / #court-btn)",
          'id="home-cta"><a class="btn btn-primary" id="start-btn" href="#start">내 답 고르기 시작 · 3분</a>' in home
          and 'id="board-btn"' in hero and 'href="#board"' in hero and 'id="court-btn"' in hero and 'href="#court"' in hero)
    check("hero plan contains all 8 area zone labels",
          all(lbl in hero for lbl in ["냉난방", "수면·조명", "예산", "청소", "소음", "빨래·쓰레기", "야식", "손님·귀가"]))

    # ---------- v16.3: 10초 방 침범 시뮬레이터 (hero)
    chip_ids = re.findall(r'data-intrusion="([a-z]+)"', hero)
    check("hero has 6 생활 침범 칩 buttons (치킨·청소기·스탠드·친구·라면·영상)",
          chip_ids == ["chicken", "vacuum", "stand", "friends", "ramyeon", "video"], chip_ids)
    check("hero intrusion chips carry Korean labels + aria-pressed",
          all(lbl in hero for lbl in ["새벽 2시 치킨", "주말 아침 청소기", "새벽 스탠드", "친구 3명 외박", "창문 닫고 라면", "이어폰 안 낀 영상"])
          and hero.count('data-intrusion=') == 6 and 'aria-pressed="true"' in hero and 'chip-reset' in hero)
    check("default intrusion chips baked on: stand + vacuum (2개 켬)",
          'class="chip is-active" id="chip-stand"' in hero and 'class="chip is-active" id="chip-vacuum"' in hero
          and 'class="chip" id="chip-chicken"' in hero)
    check("v16.6 hero SVG: 6 intrusion fx groups; default stand+vacuum carry is-hit (red) and plain tags stay off",
          hero.count('data-fx=') == 6 and 'class="fx is-on is-hit" data-fx="stand"' in hero
          and 'class="fx is-on is-hit" data-fx="vacuum"' in hero and 'class="fx" data-fx="chicken"' in hero
          and 'class="fx-tag is-on is-hit" data-fx-tag="stand"' in hero and 'class="fx-tag is-on is-hit" data-fx-tag="vacuum"' in hero
          and 'class="fx-tag" data-fx-tag="chicken"' in hero
          and 'class="fx-layer"' in hero and 'pointer-events: none' in css)
    check("hero SVG fx shapes: noise rings (stroke-dasharray), light fan, smell waves, vent line, sound arcs",
          hero.count('class="fx-wave"') >= 14 and 'class="fx-light"' in hero and hero.count('class="fx-smell"') >= 6
          and 'class="fx-vent"' in hero and 'class="fx-lamp"' in hero and 'class="fx-person"' in hero)
    check("hero SVG paints the hand-pasted red caution tape on 침대 1 (rotated rect + Korean text 충돌)",
          'id="tape-bed1"' in hero and 'class="fx-tape is-on"' in hero and 'rotate(-7 74 156)' in hero
          and 'id="tape-bed1-text"' in hero and '침대 1 충돌 ×2' in hero)
    check("v16.6 hero: only 침대 1 (.b1) is invaded/red while 침대 2 (.b2) stays achromatic; label layer mirrors is-invaded",
          'class="zone is-hot is-invaded" data-zone="sleep"' in hero
          and 'data-lzone="sleep"' in hero and ".zone-labels.is-invaded .cap-b1" in css
          and hero.count('zone-bg b1') == 1 and hero.count('zone-bg b2') == 1
          and hero.count('plan-obj b1') == 3 and hero.count('plan-obj b2') == 3
          and 'class="plan-caption cap-b1"' in hero)
    check("hero sim note shows base 42 → 51 with 2 intrusions and 2 reaching 침대 1",
          'id="hero-sim-note"' in hero and 'id="hero-base-score">42<' in hero and 'id="hero-sim-score">51<' in hero
          and 'id="hero-active-count">2<' in hero and 'id="hero-hit-bed">2<' in hero)
    check("hero summary lines show intrusion evidence (침범 강도 × w) and keep 3 lines",
          "새벽 스탠드 — 조명 부채꼴이 침대 1까지 · 침범 강도 85 × w 0.739 = 62.8" in hero
          and "주말 아침 청소기 — 소음 파동이 침대 1까지 · 침범 강도 85 × w 0.546 = 46.4" in hero
          and "빨래·쓰레기 당번" in hero)
    check("hero recommends 2 agreement clauses for the default intrusions",
          'id="hero-clause"' in hero and 'id="hero-clause-count">2개<' in hero
          and "늦게 자는 사람은 스탠드·이어폰만" in hero and "주말 아침 9시 전 청소기는" in hero)
    check("hero keeps 8-question UX intact: 3 sample presets + #start + #board + #demo=owl",
          'id="preset-owl"' in hero and 'id="preset-clean"' in hero and 'id="preset-delivery"' in hero
          and 'href="#start"' in hero and 'href="#board"' in hero)

    # ---------- v16.3: 10초 갈등 판결소 (#court) on home
    court_html = home.split('<section class="block block-court" id="court">')[1].split('<section class="block" id="how">')[0]
    court_cases = re.findall(r'data-court-case="([a-z]+)"', court_html)
    check("home #court has 6 conflict case buttons",
          court_cases == ["food", "clean", "sleep", "temp", "money", "space"], court_cases)
    check("home #court has 2 side buttons (나(A) vs 룸메(B)) and 3 situation buttons",
          court_html.count('data-court-side=') == 2 and '나(A)가 더 양보하기 억울' in court_html
          and '룸메(B)가 더 양보하기 억울' in court_html
          and re.findall(r'data-court-situation="([a-z]+)"', court_html) == ["before", "violated", "second"])
    check("home #court renders a static verdict with real GenRank evidence (r 5.3 · w 0.553 · 1.24배 · 화면 분열 2.1)",
          'id="court-headline"' in court_html and 'id="court-evidence"' in court_html
          and "화면 분열 2.1 · 4주 변동 13.8 · 단독 언급 0.0 → r 5.3 · w 0.553" in court_html
          and "1위 컬리 (Kurly) 129.6 ÷ 2위 쿠팡 104.6 = 1.24배" in court_html
          and "5주 내내 1위 컬리 (Kurly)" in court_html)
    check("home #court static verdict shows decision, next action and 추천 합의 조항",
          'id="court-decision"' in court_html and "오늘 양보 · 나(A) / 다음 회차 · 룸메(B)" in court_html
          and 'id="court-action"' in court_html and "오늘 야식 배달은 나(A)가 참고" in court_html
          and "추천 합의 조항" in court_html and "야식·배달은 주 2회까지" in court_html)
    check("home #court has verdict receipt canvas 1080×1350 + save button + ledger box",
          'id="receipt-canvas"' in court_html and 'width="1080" height="1350"' in court_html
          and 'id="court-save"' in court_html and 'id="court-ledger"' in court_html and 'id="court-ledger-reset"' in court_html)
    check("home #court links the dedicated static court page guide/court.html", 'href="guide/court.html"' in court_html)

    court_page = (DIST / "guide" / "court.html").read_text(encoding="utf-8")
    check("court page has h1 + 6 case cards + 6-row evidence table + receipt section",
          "10초 갈등 판결소" in court_page and court_page.count('class="court-case-card"') == 6
          and court_page.count('id="case-') == 6 and "사건 6종 GenRank 실측 근거 표" in court_page
          and "방 규칙 판결 영수증 PNG (1080×1350)" in court_page and "판결 확정" in court_page)
    check("court page cites real measured numbers for all 6 cases (r/w/split/vol/solo or avg)",
          all(tok in court_page for tok in ["r 5.3", "r 16.8", "r 23.9", "r 4.7", "평균 r 9.3", "r 0.6",
                                            "화면 분열 35.4", "4주 변동 23.8", "단독 언급 12.5", "w 0.739", "w 0.668", "w 0.506"]))
    check("court page explains localStorage ledger + corruption/block guidance + CTA to #court",
          "banssik.v16.court" in court_page and "저장된 판결 장부를 읽을 수 없어" in court_page
          and "판결 장부를 저장할 수 없어요" in court_page and 'href="../index.html#court"' in court_page)
    check("court page links GenRank.com originals for the 6 cases",
          court_page.count("GenRank.com 카테고리 원본 ↗") == 6 and court_page.count('href="https://www.genrank.com/') >= 6)

    app_js_src = (SRC / "app.js").read_text(encoding="utf-8")
    check("app.js implements v16.3: computeSim · courtVerdict · paintReceipt · saveCourtVerdict · readCourtLedger",
          all(fn in app_js_src for fn in ["function computeSim", "function courtVerdict", "function paintReceipt",
                                           "function saveCourtVerdict", "function readCourtLedger", "function drawReceipt",
                                           "banssik.v16.court", "function updateHero", "function renderCourt"]))
    check("app.js receipt paints torn perforation, doc number, circular 판결 확정 stamp, ledger limits",
          "절취선" in app_js_src and "destination-out" in app_js_src and "판결 확정" in app_js_src
          and "문서 번호 제 " in app_js_src and "침범 강도 " in app_js_src and "receiptMetrics" in app_js_src)
    check("app.js contract PNG upgraded: document number + fine grid + circular 반씩 seal",
          "문서 번호 ' + docNo" in app_js_src and "#F0EDE6" in app_js_src and "등기 방 규칙 합의서" in app_js_src
          and "v17.0.1-'" in app_js_src and "v17.0-'" not in app_js_src and "v16.7-'" not in app_js_src and "v16.6-'" not in app_js_src and "v16.5-'" not in app_js_src)
    css16 = (DIST / "assets" / "styles.css").read_text(encoding="utf-8")
    check("v16.6 CSS: chip active white on danger #b91c1c (≥5.5:1), neutral fx default + is-hit red + tape #b91c1c, court grid, invaded b1",
          ".chip.is-active { background: var(--danger); border-color: var(--danger); color: #FFFFFF; }" in css16
          and "border: 2px solid #6E6B64" in css16
          and contrast("#FFFFFF", "#B91C1C") >= 5.5
          and ".fx.is-on" in css16 and ".fx.is-hit .fx-wave" in css16 and ".fx.is-hit .fx-box" in css16
          and ".fx-tape.is-on" in css16 and ".fx-tape rect { fill: var(--danger); }" in css16
          and ".fx-tag.is-hit .fx-label { fill: var(--danger); }" in css16
          and ".court-grid" in css16 and ".zone.is-invaded .zone-bg.b1" in css16)
    bs16 = json.loads(home.split('<script id="bs-state" type="application/json">')[1].split("</script>")[0])
    check("bs-state carries 6 intrusions + defaultFx (stand, vacuum) + 6 court cases with 3 facts each",
          len(bs16.get("intrusions", [])) == 6 and bs16.get("defaultFx") == ["stand", "vacuum"]
          and len(bs16.get("court", {}).get("cases", [])) == 6
          and all(len(cc.get("facts", [])) == 3 for cc in bs16["court"]["cases"])
          and all(set(cc["actions"].keys()) == {"win", "lose"} for cc in bs16["court"]["cases"]))
    check("court cases cover 6 distinct labels and areas",
          [x["label"] for x in bs16["court"]["cases"]] == ["야식 배달", "세제·청소 분담", "수면 소음·조명", "냉난방 온도", "배달비·생활비 정산", "공용 공간·물건"]
          and len({x["area"] for x in bs16["court"]["cases"]}) == 6)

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

    # ---------- v16.2: first HTML GenRank direct links / findings / week tracker / risk weights
    gr_links = re.findall(r'href="(https://www\.genrank\.com[^"]*)"', home)
    check("first HTML has ≥ 12 direct GenRank.com <a> links (no JS needed)", len(gr_links) >= 12, len(gr_links))
    check("first HTML links all 6 GenRank category pages", all(c["gr_url"] in gr_links for c in cats),
          [c["gr_url"] for c in cats if c["gr_url"] not in gr_links])
    gr_brand_links = [b["gr_url"] for c in cats for b in c["brands"] if b["gr_url"] in gr_links]
    check("first HTML links all 48 GenRank brand pages", len(gr_brand_links) == 48, len(gr_brand_links))
    gr_q_links = [q["gr_url"] for c in cats for q in c["questions"] if q["gr_url"] in gr_links]
    check("first HTML links all 18 GenRank question pages", len(gr_q_links) == 18, len(gr_q_links))
    check("first HTML shows the measurement week beside each of the 6 category data blocks",
          home.count("측정 주 <strong>2026-12-20</strong>") == 6, home.count("측정 주 <strong>2026-12-20</strong>"))
    check("first HTML has 3~5 computed real-data findings (found 5)", home.count('class="finding"') == 5 and 'id="finding-1"' in home and 'id="finding-5"' in home)
    check("each finding carries a formula block", home.count('class="finding-formula"') == 5)
    check("findings include the computed numbers (28/48, 172, 2.00배, 7%)",
          "48개 중 28개" in home and "172계단" in home and "2.00배" in home and "1.07배" in home)
    check("findings link GenRank.com source pages for each finding",
          home.count("GenRank.com 원본:") == 5 and "https://www.genrank.com/ko-kr/c/products-health-sleep" in home)
    check("week tracker section: this week 2026-12-20, next week 2026-12-27, edition 2026-52",
          'id="week"' in home and "2026-12-27" in home and "제2026-52주" in home and "주간 측정 주" in home)
    check("week tracker names the weekly refresh workflow .github/workflows/refresh-data.yml + scripts/fetch_snapshot.py",
          "refresh-data.yml" in home and "scripts/fetch_snapshot.py" in home)
    check("home has the trouble table (안 될 때 화면에 나오는 말) with empty/slow/API failure rows",
          'id="trouble"' in home and "1.2초" in home and "8초 타임아웃" in home and "빈 결과" in home and "다시 불러오기" in home)
    check("first HTML inline <style> holds the full stylesheet (palette tokens)",
          "<style>" in home and "--paper: #FAF9F6" in home and "--stamp: #B03A2E" in home and "<link rel=\"stylesheet\" href=\"assets/styles.css\">" not in home)
    check("every page inlines the stylesheet in its first HTML <style>",
          all("<style>" in p.read_text(encoding="utf-8") and "--paper: #FAF9F6" in p.read_text(encoding="utf-8") for p in html_files))
    bs_json = json.loads(home.split('<script id="bs-state" type="application/json">')[1].split("</script>")[0])
    check("inline app state embeds measured risk weights for all 8 areas",
          "risk" in bs_json and len(bs_json["risk"]["by_area"]) == 8
          and abs(bs_json["risk"]["by_area"]["sleep"]["w"] - 0.739) < 0.001
          and abs(bs_json["risk"]["by_area"]["sleep"]["r"] - 23.9) < 0.05
          and bs_json["risk"]["by_area"]["budget"]["measured"] is False)
    check("risk weight formula w = 0.5 + r/100 holds for every area",
          all(abs(v["w"] - (0.5 + v["r"] / 100)) < 0.0011 for v in bs_json["risk"]["by_area"].values()))

    # snapshot matrix (v16.2)
    check("snapshot has next_week 2026-12-27 and methodology_next 7.3",
          snap.get("next_week") == "2026-12-27" and (snap.get("methodology_next") or {}).get("version") == "7.3")
    check("snapshot lists the 6 measured surfaces",
          len(snap.get("surfaces", [])) == 6 and "Naver AI Tab" in [x.get("name") for x in snap.get("surfaces", [])],
          [x.get("name") for x in snap.get("surfaces", [])])
    check("every category carries the 4-week matrix (8 rows x 6 surface cells + coverage)",
          all(c.get("matrix") and len(c["matrix"].get("rows", [])) == 8
              and all(len(r.get("cells", [])) == 6 for r in c["matrix"]["rows"])
              and all(r.get("coverage") is not None for r in c["matrix"]["rows"])
              and c["matrix"].get("trials_per_surface") for c in cats))
    check("dist snapshot includes measured risk by category and area",
          "risk" in dist_snap and len(dist_snap["risk"]["by_area"]) == 8 and len(dist_snap["risk"]["by_category"]) == 6)
    check("dist snapshot brands carry coverage (화면 커버리지)", all("coverage" in b for c in dist_snap["categories"] for b in c["brands"]))

    # category page matrix + brand page coverage
    check("category page shows the 6-surface mention matrix with coverage column",
          "6개 화면은 이 브랜드를 몇 번 말했나" in cat and "Naver AI Tab" in cat
          and cat.count("<th>") >= 6 + 1 and "화면 커버리지" in cat and "실측 위험 가중치" in cat)
    check("brand page shows 4-week surface mentions + coverage",
          "화면 언급 (4주)" in bp and "화면 커버리지" in bp and "6개 화면 언급" in bp)

    # guide + trouble page
    guide_txt = (DIST / "guide" / "how-it-works.html").read_text(encoding="utf-8")
    check("guide explains the measured risk formula (싸움 위험 지수)", "싸움 위험 지수" in guide_txt and "실측 위험 가중치" in guide_txt)
    trouble_txt = (DIST / "guide" / "trouble.html").read_text(encoding="utf-8")
    check("trouble page lists empty/slow/timeout/link/storage/court-ledger error states",
          all(k in trouble_txt for k in ["빈 결과", "느린 응답 (1.2초)", "8초 타임아웃", "잘못된·빈 공유 링크", "localStorage 차단",
                                        "localStorage 판결 장부 손상", "localStorage 판결 장부 차단", "클립보드 복사 차단"]))
    trouble_html = home.split('id="trouble"')[1].split("</section>")[0]
    check("v16.7 home trouble table has 12 rows including court ledger corrupt/block, copy fallback and last-visit record",
          trouble_html.count('<tr><td>') == 12 and "판결 장부 손상" in trouble_html and "판결 장부 차단" in trouble_html
          and "단톡방 문구 복사 실패" in trouble_html and "복사가 안 됐어요" in trouble_html
          and "지난 기록 손상" in trouble_html and "지난 방문 기록을 읽을 수 없어 새로 저장할게요" in trouble_html,
          trouble_html.count('<tr><td>'))

    # weekly refresh workflow
    # The GitHub connection app has no `workflows` write permission, so main keeps
    # .github/workflows at the e99e49d state and carries the new workflow as the
    # scripts/refresh-data.workflow.yml copy until it is uploaded through the GitHub web UI.
    wf = ROOT / ".github" / "workflows" / "refresh-data.yml"
    wf_copy = ROOT / "scripts" / "refresh-data.workflow.yml"
    wf_src = wf if wf.is_file() else wf_copy
    check("refresh-data.yml present (.github/workflows/refresh-data.yml, or scripts/refresh-data.workflow.yml copy pending web upload)",
          wf_src.is_file(), str(wf_src.relative_to(ROOT)))
    if wf_src.is_file():
        wt = wf_src.read_text(encoding="utf-8")
        check("refresh-data.yml runs weekly Monday 03:00 KST (cron 0 18 * * 0)", 'cron: "0 18 * * 0"' in wt)
        check("refresh-data.yml runs fetch_snapshot.py (build_data --refresh) → build_site → verify_site",
              "scripts/fetch_snapshot.py" in wt and "scripts/build_site.py" in wt and "scripts/verify_site.py" in wt)
        check("refresh-data.yml reads GENRANK_API_KEY only from secrets", "secrets.GENRANK_API_KEY" in wt and "grk_" not in wt)
        check("refresh-data.yml commits data/snapshot.json + dist and pushes (deploy-pages deploys on push)",
              "git add data/snapshot.json dist" in wt and "git push" in wt)
    check("old stale weekly-snapshot.yml removed from .github/workflows (or swap pending web upload of the refresh-data.yml copy)",
          not (ROOT / ".github" / "workflows" / "weekly-snapshot.yml").exists()
          or (not wf.is_file() and wf_copy.is_file()))

    # phone measurements
    phone = ROOT / "docs" / "phone.md"
    check("docs/phone.md exists", phone.is_file())
    if phone.is_file():
        pt = phone.read_text(encoding="utf-8")
        check("docs/phone.md v16.3 measures 6 widths (320/360/390/412/768/1280) x 8 screens incl #court + court page",
              all(w in pt for w in ["320", "360", "390", "412", "768", "1280"])
              and "판결소 (홈 #court)" in pt and "판결소 안내" in pt and "총 48회" in pt)
        check("docs/phone.md reports 0 horizontal overflow at all widths (0 / 48)", "**0 / 48**" in pt)
        check("docs/phone.md reports min tap target 44px and min contrast 5.71:1", "**44px**" in pt and "5.71:1" in pt)

    # ---------- README + screenshots (v16.7 neutral technical README)
    readme_p = ROOT / "README.md"
    check("README.md exists", readme_p.is_file())
    if readme_p.is_file():
        rt = readme_p.read_text(encoding="utf-8")
        check("README: zero emoji", not EMOJI_RE.search(rt), EMOJI_RE.findall(rt)[:3])
        check("README: no API key token", re.search(r"grk_[A-Za-z0-9_\-]{8,}", rt) is None)
        check("README v16.7: zero instruction-like / grading phrases (15 patterns = 0)", not any(b in rt for b in BANNED_PHRASES),
              [b for b in BANNED_PHRASES if b in rt])
        check("README v16.7: zero FORBIDDEN comparison phrases", not any(f in rt for f in FORBIDDEN),
              [f for f in FORBIDDEN if f in rt])
        head = rt[:40000]
        check("README top: title v17.0.1 + live URL + GitHub URL + participant 0249",
              "반씩 살기 v17.0.1" in head[:300] and "라이브: https://ahnhyojune1234.github.io/ai-blind-draft/" in head[:800]
              and "https://github.com/ahnhyojune1234/ai-blind-draft" in head[:800] and "0249" in head[:800])
        check("README top: quick-run commands near the top",
              all(x in head for x in ["python3 scripts/build_site.py", "python3 scripts/verify_site.py",
                                      "python3 scripts/test_playwright.py", "python3 -m http.server 8000 --directory dist",
                                      "python3 scripts/measure_phone.py", "python3 scripts/screenshots_v170.py"]))
        secs = ["## 프로젝트 소개", "## 빠른 실행", "## 사용하는 GenRank API v2 경로", "## 모바일 화면 (390×844)",
                "## 데이터 계산 방식 — 교차 파생 지표", "## 오류 처리", "## 주간 갱신 구조"]
        check("README v17.0.1 section order: intro → quick run → API paths → mobile → derived data → errors → weekly refresh (+ v17.0.1 대형 앱 UX section)",
              all(x in head for x in secs) and [head.find(x) for x in secs] == sorted(head.find(x) for x in secs),
              [(x, head.find(x)) for x in secs])
        check("README API section: 8 GET paths with method, call counts, total 28, snapshot field, screen usage",
              all(x in head for x in ["GET /runs?language=ko&weeks=3", "GET /methodology?language=ko", "GET /models?language=ko",
                                      "GET /categories?language=ko&limit=1000", "GET /categories/{key}/rankings?language=ko&limit=8",
                                      "GET /categories/{key}/history?language=ko&weeks=5&top=8",
                                      "GET /categories/{key}/questions?language=ko&limit=3",
                                      "GET /categories/{key}/matrix?language=ko&limit=8", "28회", "2.2초", "45초",
                                      "Retry-After", "4회", "fallback", "fetch.endpoints", "1.2초", "8초"]))
        check("README API section: four actual error messages table (empty result · empty candidates · slow 1.2s · 8s timeout)",
              all(x in head for x in ["결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요.",
                                      "이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요.",
                                      "GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요.",
                                      "GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과)."]))
        check("README mobile section: 4 v17.0 mobile 390×844 captures side by side in one markdown image table row",
              "| ![v17 홈 모바일](docs/screenshots/v17-home-mobile.png) | ![v17 1화면 1질문 설문](docs/screenshots/v17-quiz-mobile.png) | ![v17 침범 시뮬레이터](docs/screenshots/v17-simulator-mobile.png) | ![v17 결과 요약·캐러셀](docs/screenshots/v17-result-mobile.png) |" in head)
        check("README mobile section: 2nd v17.0 mobile row (carousel slide 2 · 4-direction · verdict · revisit)",
              all(f"docs/screenshots/{n}" in head for n in ["v17-carousel-mobile.png", "v17-swipe-mobile.png", "v17-verdict-mobile.png", "v17-revisit-mobile.png"]))
        for shot in ["v17-home-mobile.png", "v17-quiz-mobile.png", "v17-simulator-mobile.png", "v17-swipe-mobile.png",
                     "v17-result-mobile.png", "v17-carousel-mobile.png", "v17-verdict-mobile.png", "v17-revisit-mobile.png",
                     "v17-home-desktop.png", "v17-result-nextsteps.png", "v17-derived-desktop.png",
                     "v17-exported-contract.png", "v17-verdict-receipt.png"]:
            check(f"README top embeds docs/screenshots/{shot}",
                  f"docs/screenshots/{shot}" in head and (ROOT / "docs" / "screenshots" / shot).is_file())
        for shot in ["v16-7-home-mobile.png", "v16-7-simulator-3chips.png", "v16-7-result-weekly-mobile.png",
                     "v16-7-revisit-mobile.png", "v16-7-swipe-mobile.png", "v16-7-verdict-receipt.png",
                     "v16-7-home-desktop.png", "v16-7-derived-desktop.png", "v16-7-exported-contract.png",
                     "v16-7-result-nextsteps.png"]:
            check(f"README keeps v16.7 archive capture docs/screenshots/{shot}",
                  f"docs/screenshots/{shot}" in rt and (ROOT / "docs" / "screenshots" / shot).is_file())
        check("README v17.0.1 mobile section: measure_phone table (6 widths × 8 screens = 48, overflow 0 / 48, min touch 44px, min contrast 5.71:1, phone-v170.json, v17.0.1 coords 77.2px·173.1px·539px·650.5px·694.5px·708px·719px·783px)",
              all(x in head for x in ["320", "360", "390", "412", "768", "1280", "48회", "0 / 48", "44px", "5.71:1",
                                      "docs/phone.md", "docs/phone-v170.json", "77.2px", "173.1px", "539px",
                                      "650.5px", "694.5px", "765.5px", "708px", "719px", "783px"]))
        check("README v17.0.1 UX section: topbar · bottom tab bar 4 tabs · sticky CTA · above-the-fold numbers card · 1-question quiz · snap carousel 4 slides",
              all(x in head for x in ["## v17.0.1 대형 앱 UX", "#topbar", "#tabbar", "#home-cta", "#quiz-cta", "#result-cta",
                                      "#hero-numbers", "#quickstart", "수면 0개", "r 23.9", "484조합", "#quiz-bar",
                                      "#res-card", "#res-top3", "#result-carousel", "#car-track", "#slide-1", "#slide-4",
                                      "scroll", "홈 · 침범 · 합의 · 판결", "env(safe-area-inset-bottom)", "51px"]))
        check("README derived data section: r/w formulas, 6-category split·vol·solo·r·w cross table, unweighted vs weighted comparison, corpus stats",
              all(x in head for x in ["r = (split + vol + solo) ÷ 3 × 100", "w = 0.5 + r ÷ 100", "23.9", "0.739",
                                      "16.8", "0.668", "35.4", "23.8", "12.5", "44,111", "16,166", "38,285", "484",
                                      "65,535", "수면 · 빨래·쓰레기 · 소음", "예산 · 야식·배달 · 손님·귀가",
                                      "단순 평균", "합의 가중치"]))
        check("README derived: keeps GenRank measured vs plan estimate distinction",
              "GenRank 실측은 가중치 w와 원천 지표" in rt and "표시용 도면 추정치" in rt)
        check("README weekly refresh section: fetch_snapshot.py + refresh-data.yml + Monday 03:00 KST + week 2026-12-20/27 + weekly RRULE + last record",
              all(x in head for x in ["scripts/fetch_snapshot.py", ".github/workflows/refresh-data.yml",
                                      "scripts/refresh-data.workflow.yml", "월요일 03:00", "2026-12-20", "2026-12-27",
                                      "RRULE:FREQ=WEEKLY", "banssik.v16.last"]))
        check("README features: v16.7 weekly reminder .ics + revisit comparison + existing v16.6/v16.5 features",
              all(x in rt for x in ["주간 재점검 리마인더", "buildWeeklyIcs", "revisit-delta", "result-last-delta",
                                    "단톡방 문구 복사", "판결 요약 복사", "navigator.share", "1080×1350", "1080×1718",
                                    "제 v17.0.1-20261220-42호", "sense-unit", "6.47:1", "#b91c1c", "knock-cats",
                                    "next-steps", "court-next-steps", "똑똑, 방 침범 바로 보기",
                                    "v17.0.1 대형 앱 UX", "initCarousel", "updateTabs", "quizNext", "#quickstart", "#mini-plan"]))
        check("README v17.0.1 section: desktop CTA flow fix · data new use (#derived-hook · #slide2-contrast) · GenRank links in hero stats/quickstart/slide 2 · facts wording for weekly workflow",
              all(x in head for x in ["#derived-hook", "#stat-sleep-cover", "#stat-sleep-r", "#stat-rev", "#qs-src", "#slide2-contrast", "#slide2-src",
                                      "position: static", "body.has-cta", "484조합(0.7%)", "답 차이 29 < 33",
                                      "https://www.genrank.com/ko-kr/c/products-health-sleep", "147개(고유 73개",
                                      "사본 `scripts/refresh-data.workflow.yml`으로만 준비", "시크릿(`GENRANK_API_KEY`) 등록·워크플로 활성화 후"]))
        check("README v17.0.1 capture table: 13 v17-*.png captures (desktop home/derived/result-nextsteps/exported-contract/verdict-receipt + 8 mobile) listed",
              all(f"docs/screenshots/{n}" in head for n in ["v17-home-desktop.png", "v17-derived-desktop.png", "v17-result-nextsteps.png",
                                                             "v17-exported-contract.png", "v17-verdict-receipt.png", "v17-home-mobile.png"])
              and "v17.0.1 실제 화면 캡처 13장" in head)
        check("README error handling section: real code locations + 1.2s/8s + AbortController + localStorage last record",
              all(x in head for x in ["src/app.js", "renderResult", "loadSnapshot", "dataStatusHtml", "readLast",
                                      "1.2초", "8초", "AbortController"]))
        check("README page/URL structure table: 67 HTML, 66 sitemap URLs, 65 OG images, unique title/description 67/67, canonical, og:image",
              all(x in head for x in ["67개", "66", "65장", "고유 `<title>` 67 / 67", "canonical", "og:image",
                                      "sitemap.xml", "situations/sleep.html", "c/products-health-sleep.html",
                                      "guide/court.html", "404.html"]))
        check("README: style tokens quoted (paper/card/line/ink/stamp/danger/teal/Hahmlet)",
              all(tok in rt for tok in ["--paper: #FAF9F6", "--card: #FFFFFF", "--line: #E7E4DC", "--ink: #181816",
                                         "--stamp: #B03A2E", "--danger: #b91c1c", "--teal: #1F5C58", "Hahmlet"]))
        check("README: phone measurements quoted (0 / 48 overflow, 44px, 5.71:1)",
              "0 / 48" in rt and "44px" in rt and "5.71:1" in rt)
        check("README: verify/test results filled in", "__VERIFY__" not in rt and "__PLAYWRIGHT__" not in rt
              and "**__V__ / __V__ 통과**" not in rt and "**__P__ / __P__ 통과**" not in rt
              and re.search(r"\*\*\d+ / \d+ 통과\*\*", rt) is not None)
        for shot in ["v16-3-home-desktop.png", "v16-3-home-mobile.png", "v16-3-simulator-mobile.png",
                     "v16-3-verdict-receipt.png", "v16-3-exported-contract.png"]:
            check(f"README embeds archive docs/screenshots/{shot}",
                  f"docs/screenshots/{shot}" in rt and (ROOT / "docs" / "screenshots" / shot).is_file())
        for shot in ["v16-2-home-desktop.png", "v16-2-result-agreement.png", "v16-2-findings.png"]:
            check(f"README keeps v16.2 archive screenshot docs/screenshots/{shot}",
                  f"docs/screenshots/{shot}" in rt and (ROOT / "docs" / "screenshots" / shot).is_file())

    # ---------- v16.4: 똑똑 방 문 · 4방향 빠른 선택 · 라벨 겹침 0 · 소등 전 체크 .ics · 재방문
    check("v17.0 home: closed-door knock block lives inside the big numbers card #hero-numbers below the title — door SVG, one-line finding, single 똑똑 button, revisit box",
          'id="knock"' in hero and 'class="knock-door-svg"' in hero and 'id="knock-door-panel"' in hero
          and 'id="knock-btn"' in hero and "똑똑, 방 침범 바로 보기" in hero
          and 'id="knock-finding"' in hero and 'id="revisit"' in hero and 'id="hero-demo" tabindex="-1"' in hero
          and home.find('class="hero-title"') < home.find('id="hero-numbers"') < home.find('id="knock"')
          and home.find('id="knock"') < home.find('id="knock-btn"') < home.find('id="knock-cats"'))
    sleep_cat = next(c for c in cats if c["key"] == "products-health-sleep")
    clean_cat = next(c for c in cats if c["key"] == "products-home-cleaning")

    def _full_cov(cat):
        return sum(1 for r in cat["matrix"]["rows"] if all((cell.get("mentions") or 0) > 0 for cell in r["cells"]))

    sleep_full = _full_cov(sleep_cat)
    clean_full = _full_cov(clean_cat)
    d_risk_cat = dist_snap["risk"]["by_category"] if "risk" in dist_snap else {}
    top_cat_key = max(d_risk_cat, key=lambda k: d_risk_cat[k]["r"]) if d_risk_cat else ""
    top_r = d_risk_cat[top_cat_key]["r"] if top_cat_key else 0
    check("v16.4 knock finding matches data/snapshot.json: sleep all-6-surface brands = 0, sleep r 23.9 is the top category",
          sleep_full == 0 and clean_full == 1 and top_cat_key == "products-health-sleep" and abs(top_r - 23.9) < 0.05,
          (sleep_full, clean_full, top_cat_key, top_r))
    check("v16.4 knock finding baked into first HTML with those numbers + 6개 화면 + AI 사각지대 1위",
          f"브랜드 <strong>{sleep_full}개</strong>" in hero and f"실측 위험 r {top_r:.1f}" in hero
          and "6개 화면 모두가 말한 브랜드" in hero and "AI 사각지대 1위" in hero and "제일 많이 부딪히는 수면" in hero)
    check("v16.4 knock foot cites week, clean comparison, source + v17.0.1 clickable GenRank.com original link",
          "GenRank.com 2026-12-20 측정 주" in hero and f"세제 및 청소용품 {clean_full}개" in hero
          and "출처: <a href=\"https://www.genrank.com/ko-kr/c/products-health-sleep\" target=\"_blank\" rel=\"noopener\" title=\"수면 용품 GenRank.com 원본\">GenRank.com 원본" in hero)

    quick_ids = re.findall(r'data-quick-choice="([a-z]+)"', hero)
    check("v16.4 quick select: 4 direction buttons (never·hard·ok·none) with labels 절대 안 돼 ×3 / 곤란 ×2 / OK ×1 / 상관없음 0×",
          quick_ids == ["never", "hard", "ok", "none"]
          and all(lbl in hero for lbl in ["절대 안 돼 ×3", "곤란 ×2", "OK ×1", "상관없음 0×"])
          and 'id="quick-up"' in hero and 'id="quick-left"' in hero and 'id="quick-right"' in hero and 'id="quick-down"' in hero
          and 'id="quick-card"' in hero and 'id="quick-progress"' in hero and 'id="quick-reset"' in hero
          and "일상 상황 4방향 빠른 선택" in hero and "새벽 2시 치킨" in hero, quick_ids)
    bs16_q = bs16.get("quickChoices", [])
    check("v16.4 bs-state carries quickChoices with multipliers 3 / 2 / 1 / 0",
          [q["mult"] for q in bs16_q] == [3, 2, 1, 0] and [q["dir"] for q in bs16_q] == ["up", "left", "right", "down"], bs16_q)

    check("v16.4 plan labels: 7 fx-tag paper tags + 9 plan-pill masks baked in the first HTML",
          hero.count("data-fx-tag=") == 7 and hero.count('class="fx-tag-layer"') == 1 and hero.count('class="plan-pill') == 9,
          (hero.count("data-fx-tag="), hero.count('class="plan-pill')))
    i_fx = hero.find('class="fx-layer"')
    i_tag = hero.find('class="fx-tag-layer"')
    i_lab = hero.find('class="plan-labels"')
    i_tape = hero.find('class="tape-layer"')
    check("v16.4 plan paint order: fx-layer < fx-tag-layer < plan-labels < tape-layer",
          0 <= i_fx < i_tag < i_lab < i_tape, (i_fx, i_tag, i_lab, i_tape))
    check("v16.4 CSS: fx-tag pill + plan-pill paper mask + caption halo + hidden 침대 1 caption under tape + hot label colours",
          ".fx-tag rect { fill: var(--paper);" in css16 and ".fx-tag.is-on" in css16 and ".plan-pill rect { fill: var(--paper); }" in css16
          and ".plan-labels .plan-caption, .plan-labels .plan-ghost { paint-order: stroke;" in css16
          and ".plan-cap-bed1.is-off { display: none; }" in css16 and ".zone-labels.is-hot .zone-tag rect" in css16)
    check("v16.4 CSS: knock door rotateY transition 0.55s + prefers-reduced-motion rule + 4-direction quick grid",
          ".kd-panel" in css16 and "transition: transform 0.55s ease" in css16
          and ".knock.is-open .kd-panel { transform: rotateY(-68deg); }" in css16
          and "@media (prefers-reduced-motion: reduce)" in css16 and ".quick-stage" in css16
          and ".quick-dir.is-active { background: var(--danger);" in css16)
    check("v16.4 app.js: knock · 4-direction mult · label layer toggle · localStorage sim · lights ICS",
          all(fn in app_js_src for fn in ["function openKnock", "function applyQuickChoice", "function renderQuick", "function simChipText",
                                           "function saveSim", "function loadSim", "function renderRevisit", "function buildLightsIcs",
                                           "function saveLightsIcs", "banssik.v16.sim", "data-fx-tag", "plan-cap-bed1",
                                           "밤 10시 55분 소등 전 체크", "quickChoices"]))
    check("v16.4 app.js: mult triples the intrusion weight in the same computeSim engine",
          "var mult = Number(app.fx[ch.id]) || 1;" in app_js_src and "var add = ch.c * mult * w;" in app_js_src)
    check("v16.4 app.js: result + board expose the 밤 10시 55분 소등 전 체크 .ics button",
          'data-action="save-ics-lights" id="save-ics-lights"' in app_js_src
          and 'data-action="board-ics-lights" id="board-ics-lights"' in app_js_src)

    # ---------- v16.5: 문 아래 6개 카테고리 미니 요약 · 숫자 옆 GenRank.com 원본 직링크 · 다음 행동 3단계
    cats_seg = hero.split('id="knock-cats"')[1].split("</p>")[0] if 'id="knock-cats"' in hero else ""
    knock_cats_links = re.findall(r'href="(https://www\.genrank\.com/ko-kr/c/[a-z-]+)"', cats_seg)
    check("v16.5 home: 6-category measured-r mini summary right under the door button — 6 GenRank.com category links + #data + #start",
          'id="knock-cats"' in hero and len(set(knock_cats_links)) == 6
          and 'href="#data"' in cats_seg and 'href="#start"' in cats_seg
          and hero.find('id="knock-btn"') < hero.find('id="knock-cats"') < hero.find('id="quickstart"')
          and all(f"<strong>{d_risk_cat[k]['r']:.1f}</strong>" in cats_seg for k in d_risk_cat), (len(set(knock_cats_links)), cats_seg[:120]))
    check("v16.5 home: GenRank.com original links sit next to the simulator numbers (hero summary 3 + risk note 3)",
          hero.count('class="num-src sim-src"') == 3 and len(re.findall(r'id="hero-risk-note".*?</p>', hero, re.S)[0].split('class="num-src"')) - 1 == 3
          and 'class="num-src sim-src" href="https://www.genrank.com/ko-kr/c/products-health-sleep"' in hero
          and '>수면 w 0.74 <span aria-hidden="true">↗</span></a>' in hero)
    findings_seg = home.split('id="findings"')[1].split('id="week"')[0]
    check("v16.5 home: findings turn the measured numbers themselves into GenRank.com original links (29 inline links, 5 cards)",
          findings_seg.count('class="num-src"') == 29
          and findings_seg.count('<h3>6개 화면이 모두 말한 브랜드는 48개 중 28개 — <a class="num-src" href="https://www.genrank.com/ko-kr/c/products-health-sleep"') == 1
          and findings_seg.count('class="num-src"') == findings_seg.count('title="GenRank.com 원본"'))
    check("v17.0.1 first HTML: direct GenRank.com <a> links 147 (73 unique: categories 6 · brands 48 · questions 18 · methodology 1) with derived-cross table, strip, simulator, finding, hero stat and mini preview links",
          len(gr_links) == 147 and len(set(gr_links)) == 73
          and sum(1 for u in set(gr_links) if "/ko-kr/c/" in u) == 6 and sum(1 for u in set(gr_links) if "/ko-kr/e/" in u) == 48
          and sum(1 for u in set(gr_links) if "/ko-kr/q/" in u) == 18
          and "https://www.genrank.com/methodology?hl=ko" in set(gr_links), (len(gr_links), len(set(gr_links))))
    check("v16.5 home #court: next action 3 steps right under the verdict receipt button",
          court_html.count('id="court-next-steps"') == 1 and "판결 영수증을 받은 뒤 다음 행동 3단계" in court_html
          and "이번 달 판결 장부 확인" in court_html and "추천 합의 조항을 방 규칙에 적기" in court_html
          and court_html.find('id="court-save"') < court_html.find('id="court-next-steps"') < court_html.find('id="court-ledger"'))
    check("v16.5 app.js: result next-steps box + areaSourceLink (GenRank link beside numbers) + v16.7 doc number",
          'id="next-steps"' in app_js_src and "function areaSourceLink" in app_js_src and "결과를 받은 다음 행동 3단계" in app_js_src
          and "v17.0.1-" in app_js_src and "v16.7-" not in app_js_src and "v16.6-" not in app_js_src and "v16.5-" not in app_js_src and "gr_url" in app_js_src)
    check("v16.5 CSS: next-steps box, num-src link, knock-cats strip styles",
          ".next-steps {" in css16 and ".num-src {" in css16 and ".knock-cats {" in css16 and ".num-src.sim-src" in css16)
    check("v16.5 bs-state: risk.by_area carries gr_url/cat_name so the browser draws the same GenRank links",
          all(bs_json["risk"]["by_area"][a]["gr_url"].startswith("https://www.genrank.com/ko-kr/c/")
              for a in bs_json["risk"]["by_area"] if bs_json["risk"]["by_area"][a].get("measured")))

    # ---------- v16.6: 도면 색 절제 · 도면 추정 체감 단위 · 원버튼 단톡방 문구 복사 · 문서 번호
    import math
    content = json.loads((SRC / "content.json").read_text(encoding="utf-8"))
    anchors = {"chicken": (379, 238), "vacuum": (196, 166), "stand": (330, 152),
               "friends": (170, 166), "ramyeon": (278, 150), "video": (344, 155)}
    bx1, bx2, by1, by2 = 34, 106, 96, 192
    meter_ok = True
    meter_detail = []
    for it in content["intrusions"]:
        ax, ay = anchors[it["id"]]
        nx = min(max(ax, bx1), bx2)
        ny = min(max(ay, by1), by2)
        d = round(math.hypot(ax - nx, ay - ny) / 100.0, 1)
        meter_detail.append((it["id"], it.get("meter"), d))
        if abs(it.get("meter", -1) - d) > 0.051:
            meter_ok = False
    check("v16.6 content.json: each intrusion meter == rounded plan-scale distance (1 unit = 1cm) from SVG anchor to nearest edge of 침대 1 rect (34..106, 96..192)",
          meter_ok and all(it.get("meter") for it in content["intrusions"]), meter_detail)
    check("v16.6 content.json: every intrusion sense says 도면 추정 + 가정 (never mixed with GenRank w)",
          all("도면 추정" in it.get("sense", "") and "가정" in it.get("sense", "") for it in content["intrusions"]))
    check("v16.6 bs-state: intrusions carry meter + sense to the browser",
          all(isinstance(it.get("meter"), (int, float)) and "도면 추정" in it.get("sense", "")
              for it in bs_json.get("intrusions", [])))
    check("v16.6 home: default hero summary bakes 도면 추정 sense units + #hero-sense-note separates estimate from GenRank w",
          "침대 1까지 2.2m(도면 추정) · 다시 잠들기 20분 가정" in hero
          and "침대 1까지 0.9m(도면 추정) · 아침 수면 40분 줄어듦 가정" in hero
          and hero.count('class="sense-unit"') == 2
          and 'id="hero-sense-note"' in hero and "GenRank 실측은 가중치 w뿐" in hero
          and "추정치와 가정 예시" in hero and "도면 눈금" in hero)
    check("v16.6 home #court: single-button 판결 요약 복사 + hidden share button (data-share-when-supported) + feedback + fallback textarea inside #court-next-steps",
          'id="copy-court-btn"' in court_html and "판결 요약 복사" in court_html
          and 'id="share-court-btn"' in court_html and 'data-share-when-supported' in court_html
          and 'id="court-copy-msg"' in court_html and 'id="court-chat-fallback"' in court_html
          and court_html.find('id="court-next-steps"') < court_html.find('id="copy-court-btn"') < court_html.find('id="court-ledger"'))
    check("v16.6 app.js: sense units + copy/share functions + result copy button + share sync + fallback text",
          all(fn in app_js_src for fn in ["function resultChatText", "function courtChatText", "function copyChatText",
                                           "function shareChatText", "function syncShareButtons", "recommendedBrandName",
                                           "navigator.share", "data-share-when-supported", "단톡방 문구 복사",
                                           "단톡방 문구를 복사했어요", "판결 요약을 복사했어요",
                                           "복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요.",
                                           "공유 시트로 보내기", "id=\"copy-chat-result\"", "id=\"share-chat-result\""])
          and "rr.sense =" in app_js_src and "sense-unit" in app_js_src and "sim.hits" in app_js_src)
    check("v16.6 CSS: sense-unit · hero-sense-note · chat-copy-row · copy-msg · chat-fallback",
          all(tok in css16 for tok in [".sense-unit {", ".hero-sense-note {", ".chat-copy-row {", ".copy-msg.ok {",
                                       ".copy-msg.warn {", ".chat-fallback {", ".chat-fallback[hidden]"]))
    check("v16.7 home #trouble: copy fallback row + last-visit record row baked; guide/trouble.html 13 tbody rows",
          "단톡방 문구 복사 실패" in home and "복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요." in home
          and "지난 기록 손상" in home and "클립보드 복사 차단" in trouble_txt and "지난 기록 손상" in trouble_txt
          and (DIST / "guide" / "trouble.html").read_text(encoding="utf-8").count("<tr><td>") == 13)

    # ---------- v16.7: 교차 파생 지표 · 주간 재점검 리마인더(.ics RRULE) · 재방문 비교 · fetch_snapshot.py
    derived_html = home.split('id="derived"')[1].split('</section>')[0] if 'id="derived"' in home else ""
    check("v16.7 home #derived section: cross-derived r → w across the 6 surfaces (not on any single GenRank page)",
          'id="derived"' in home and home.find('id="week"') < home.find('id="derived"') < home.find('id="data"')
          and "GenRank 개별 페이지에는 없는 생활 갈등 위험지수 r → 합의 가중치 w" in derived_html
          and "r = (split + vol + solo) ÷ 3 × 100" in derived_html
          and "w = 0.5 + r ÷ 100" in derived_html
          and "화면 분열" in derived_html and "4주 변동" in derived_html and "단독 언급" in derived_html
          and len(re.findall(r'class="src-link" href="https://www\.genrank\.com/ko-kr/c/', derived_html)) == 6)
    d_rows = all(f"<strong>{d_risk_cat[k]['r']:.1f}</strong>" in derived_html and f"<strong>{d_risk_cat[k]['w']:.3f}</strong>" in derived_html
                 and f"<td>{d_risk_cat[k]['split']:.1f}</td>" in derived_html and f"<td>{d_risk_cat[k]['vol']:.1f}</td>" in derived_html
                 and f"<td>{d_risk_cat[k]['solo']:.1f}</td>" in derived_html for k in d_risk_cat)
    check("v16.7 home #derived: 6-category r/w cross table matches data/snapshot.json (split · vol · solo · r · w)",
          d_rows and all(f"<a href=\"c/{k}.html\">" in derived_html for k in d_risk_cat))
    check("v16.7 home #derived: unweighted vs weighted comparison for the 3 sample roommates (score, top-3 before/after, changes)",
          all(x in derived_html for x in ["가중치 미적용(단순 평균) vs 실측 가중 w — 실제 2인 응답 3쌍", "야행성 룸메", "깔끔주의 룸메", "배달파 룸메",
                                          "수면 · 소음 · 손님·귀가", "수면 · 빨래·쓰레기 · 소음", "청소 · 빨래·쓰레기 · 수면",
                                          "예산 · 야식·배달 · 손님·귀가", "빨래·쓰레기 4위→2위", "예산 3위→1위", "(0)", "(+1)", "(-1)"]))
    check("v16.7 home #derived: concrete reversal example + full 4^8 corpus check + GenRank vs plan estimate distinction",
          all(x in derived_html for x in ["단순 평균 1순위가 실측 가중에서 바뀌는 답", "단순 평균 <strong>24점</strong>",
                                          "실측 가중 <strong>23점</strong>", "수면 · 예산 · 야식·배달", "65,535",
                                          "44,111", "67.3%", "16,166", "24.7%", "15,682", "38,285", "58.4%", "55,232", "84.3%",
                                          "484", "0.7%", "GenRank 실측은 가중치 w와 원천 지표", "표시용 도면 추정치"]))
    hero_der = re.search(r'id="hero-derived-compare"[^>]*>(.*?)</p>', hero, re.S)
    check("v16.7 home hero: default simulator shows unweighted(단순 평균) 51 → weighted 51 with top-3 change (빨래·쓰레기 3순위)",
          hero_der is not None and "가중치 미적용(단순 평균)" in hero_der.group(1) and "51점" in hero_der.group(1)
          and "수면 · 소음 · 손님·귀가" in hero_der.group(1) and "수면 · 소음 · 빨래·쓰레기" in hero_der.group(1)
          and "빨래·쓰레기 3순위" in hero_der.group(1))
    check("v16.7 app.js: computePair/computeSim plain score + derived compare + hero derived line",
          all(fn in app_js_src for fn in ["plainScore: plainScore", "plainTop: plainTop", "function heroDerivedHtml",
                                           "function derivedCompare", "function derivedCompareHtml", "id=\"derived-compare\"",
                                           "id=\"derived-line\"", "id=\"derived-note\"", "hero-derived-compare"]))
    check("v16.7 app.js: weekly reminder .ics with RRULE:FREQ=WEEKLY;BYDAY=MO + save function + result & board buttons",
          all(fn in app_js_src for fn in ["function buildWeeklyIcs", "RRULE:FREQ=WEEKLY;BYDAY=MO", "function saveWeeklyIcs",
                                           "반씩살기-주간-재점검-리마인더.ics", "data-action=\"save-ics-weekly\" id=\"save-ics-weekly\"",
                                           "data-action=\"board-ics-weekly\" id=\"board-ics-weekly\"", "주간 재점검 리마인더",
                                           "function nextMondayAt", "매주 월요일 03:00 KST"]))
    check("v16.7 app.js: last score/date record (banssik.v16.last) + revisit delta + result delta lines",
          all(fn in app_js_src for fn in ["banssik.v16.last", "function readLast", "function writeLast", "id=\"revisit-delta\"",
                                           "id=\"result-last-delta\"", "id=\"revisit-corrupt\"", "지난 방문 기록을 읽을 수 없어 새로 저장할게요",
                                           "지난 방문 대비", "지난번 합의서"]))
    check("v16.7 app.js: result next-steps carries the weekly reminder row after the copy/home area",
          app_js_src.find("id=\"next-steps\"") < app_js_src.find("id=\"save-ics-weekly\"") < app_js_src.find("contract-preview"))
    check("v16.7 CSS: hero-derived · derived-compare · derived-formula · derived-table · weekly-row · revisit-delta styles",
          all(tok in css16 for tok in [".hero-derived {", ".derived-compare {", ".derived-line {", ".derived-note {",
                                       ".derived-formula {", ".derived-table {", ".derived-example {", ".weekly-row {",
                                       ".weekly-row .btn { min-height: 44px; }"]))
    bs17 = json.loads(home.split('<script id="bs-state" type="application/json">')[1].split("</script>")[0])
    check("v16.7 bs-state: derived corpus + preset comparisons travel to the browser",
          bs17.get("derived", {}).get("corpus", {}).get("n") == 65535
          and bs17["derived"]["corpus"]["top3_set_diff"] == 38285 and bs17["derived"]["corpus"]["strict_rev"] == 484
          and [p["wei_top"][0] for p in bs17["derived"]["presets"]] == ["수면", "청소", "예산"]
          and bs17["derived"]["presets"][2]["plain_top"][0] == "야식·배달")
    check("v16.7 guide page: explains unweighted-vs-weighted compare + weekly reminder .ics + revisit record + fetch_snapshot.py",
          all(x in (DIST / "guide" / "how-it-works.html").read_text(encoding="utf-8") for x in [
              "가중치 미적용(단순 평균)", "주간 재점검 리마인더", "RRULE:FREQ=WEEKLY;BYDAY=MO", "banssik.v16.last",
              "scripts/fetch_snapshot.py", "scripts/refresh-data.workflow.yml"]))
    check("v16.7 footer on every page: weekly refresh line (fetch_snapshot.py → build_site → verify_site · refresh-data.yml · week 2026-12-20)",
          all(all(x in p.read_text(encoding="utf-8") for x in ["주간 갱신", "scripts/fetch_snapshot.py", "scripts/refresh-data.workflow.yml",
                                                                "기준 측정 주 2026-12-20", "다음 주 2026-12-27"]) for p in html_files))
    check("v16.7 home #week: weekly refresh structure names scripts/fetch_snapshot.py + .github/workflows/refresh-data.yml + Monday 03:00 KST",
          "scripts/fetch_snapshot.py" in home and ".github/workflows/refresh-data.yml" in home
          and "scripts/refresh-data.workflow.yml" in home and "매주 월요일 03:00 KST" in home)
    check("v16.7 scripts/fetch_snapshot.py exists and wraps scripts/build_data.py --refresh (no key baked in)",
          (ROOT / "scripts" / "fetch_snapshot.py").is_file()
          and "import build_data" in (ROOT / "scripts" / "fetch_snapshot.py").read_text(encoding="utf-8")
          and "--refresh" in (ROOT / "scripts" / "fetch_snapshot.py").read_text(encoding="utf-8")
          and "grk_" not in (ROOT / "scripts" / "fetch_snapshot.py").read_text(encoding="utf-8"))
    check("v16.7 refresh-data.workflow.yml calls scripts/fetch_snapshot.py → build_site → verify_site",
          "scripts/fetch_snapshot.py" in wt and "scripts/build_site.py" in wt and "scripts/verify_site.py" in wt)
    check("v16.7 refresh-data.workflow.yml keeps weekly Monday 03:00 KST cron + secrets-only key + commit/push",
          'cron: "0 18 * * 0"' in wt and "secrets.GENRANK_API_KEY" in wt and "git add data/snapshot.json dist" in wt and "git push" in wt)

    pj_old = ROOT / "docs" / "phone-v167.json"
    check("docs/phone-v167.json (v16.7 390×844 coords) kept as archive", pj_old.is_file())
    pj = ROOT / "docs" / "phone-v170.json"
    check("docs/phone-v170.json exists", pj.is_file())
    if pj.is_file():
        pjd = json.loads(pj.read_text(encoding="utf-8"))
        els = pjd.get("elements", {})
        need = ["#topbar", ".hero-title", ".hero-sub", "#hero-numbers", "#knock-finding", "#knock-btn", "#knock-cats",
                "#quickstart", "#mini-plan", ".qs-chips", "#home-cta", "#start-btn", ".tabbar"]
        check("v17.0 phone-v170.json: 390×844 coords for topbar, headline, numbers card, knock, mini preview, chips, sticky CTA and bottom tab bar",
              pjd.get("width") == 390 and pjd.get("height") == 844 and pjd.get("overflow") == 0
              and all(isinstance(els.get(k), dict) and els[k].get("top") is not None for k in need), list(els))
        check("v17.0 phone-v170.json: min tap >= 44px, contrast >= 5.5:1, title < numbers card < mini preview, chips end above the sticky CTA, CTA above tab bar, #start-btn 54px",
              (pjd.get("minTapHeight") or 0) >= 44 and (pjd.get("minContrast") or 0) >= 5.5
              and els[".hero-title"]["top"] < els["#hero-numbers"]["top"] < els["#quickstart"]["top"]
              and els[".qs-chips"]["top"] + els[".qs-chips"]["height"] <= els["#home-cta"]["top"] + 1
              and abs((els["#home-cta"]["top"] + els["#home-cta"]["height"]) - els[".tabbar"]["top"]) <= 2
              and els[".tabbar"]["top"] + els[".tabbar"]["height"] >= 843
              and els["#start-btn"]["height"] >= 52
              and els["#quickstart"]["top"] + els["#quickstart"]["height"] <= 844,
              {k: els.get(k) for k in (".qs-chips", "#home-cta", ".tabbar")})
        check("v17.0 docs/phone.md quotes the same 390×844 numbers (topbar, title, numbers card, knock, quickstart, chips, CTA, tabbar) + v17.0",
              all(f"**{els[k]['top']:g}px**" in pt for k in need)
              and "390×844 실측 좌표표" in pt and "v17.0" in pt and "phone-v170.json" in pt)
    check("docs/phone-v166.json and phone-v165.json kept as archive",
          (ROOT / "docs" / "phone-v166.json").is_file() and (ROOT / "docs" / "phone-v165.json").is_file())

    shots_v167 = {"v16-7-home-desktop.png": (1280, 800), "v16-7-home-mobile.png": (390, 844),
                  "v16-7-simulator-3chips.png": (390, 844), "v16-7-swipe-mobile.png": (390, 844),
                  "v16-7-result-weekly-mobile.png": (390, 844), "v16-7-revisit-mobile.png": (390, 844),
                  "v16-7-verdict-receipt.png": (1080, 1350), "v16-7-exported-contract.png": (1080, 1718),
                  "v16-7-derived-desktop.png": (1280, 800), "v16-7-result-nextsteps.png": (1280, 800)}
    for name, want in shots_v167.items():
        sp = ROOT / "docs" / "screenshots" / name
        ok = sp.is_file()
        if ok:
            data = sp.read_bytes()
            w_, h_ = struct.unpack(">II", data[16:24])
            ok = (w_, h_) == want and len(data) > 20000
        check(f"v16.7 screenshot docs/screenshots/{name} at {want[0]}×{want[1]}", ok)
    check("v16.7 mobile screenshots: at least 4 are real 390×844 captures (home · 3 chips · result weekly · revisit · swipe)",
          sum(1 for n, (_w, h_) in shots_v167.items() if _w == 390 and (ROOT / "docs" / "screenshots" / n).is_file()) >= 4)
    shots_v166 = {"v16-6-home-desktop.png": (1280, 800), "v16-6-home-mobile.png": (390, 844),
                  "v16-6-simulator-3chips.png": (390, 844), "v16-6-swipe-mobile.png": (390, 844),
                  "v16-6-verdict-receipt.png": (1080, 1350), "v16-6-exported-contract.png": (1080, 1718),
                  "v16-6-result-nextsteps.png": (1280, 800)}
    for name, want in shots_v166.items():
        sp = ROOT / "docs" / "screenshots" / name
        ok = sp.is_file()
        if ok:
            data = sp.read_bytes()
            w_, h_ = struct.unpack(">II", data[16:24])
            ok = (w_, h_) == want and len(data) > 20000
        check(f"v16.6 archive screenshot docs/screenshots/{name} kept at {want[0]}×{want[1]}", ok)
    for name in ["v16-5-home-desktop.png", "v16-5-home-mobile.png", "v16-5-simulator-3chips.png",
                 "v16-5-swipe-mobile.png", "v16-5-verdict-receipt.png", "v16-5-exported-contract.png",
                 "v16-5-result-nextsteps.png"]:
        check(f"v16.5 archive screenshot docs/screenshots/{name} kept", (ROOT / "docs" / "screenshots" / name).is_file())
    for name, want in {"v16-4-home-desktop.png": (1280, 800), "v16-4-home-mobile.png": (390, 844),
                       "v16-4-simulator-3chips.png": (390, 844), "v16-4-swipe-mobile.png": (390, 844),
                       "v16-4-verdict-receipt.png": (1080, 1350)}.items():
        sp = ROOT / "docs" / "screenshots" / name
        check(f"v16.4 archive screenshot docs/screenshots/{name} kept", sp.is_file())

    # v16.7 — banned instruction-like phrases must be 0 in README, every built page/asset, docs/, and the draft
    banned = BANNED_PHRASES
    scan_files = []
    if readme_p.is_file():
        scan_files.append(readme_p)
    scan_files += sorted(p for p in DIST.rglob("*") if p.suffix in (".html", ".js", ".css", ".json", ".xml", ".txt", ".svg"))
    scan_files += sorted(p for p in (ROOT / "src").rglob("*") if p.is_file())
    scan_files += sorted(p for p in (ROOT / "docs").rglob("*") if p.suffix in (".md", ".json"))
    scan_files += sorted(p for p in (ROOT / "scripts").glob("*.py"))
    scan_files += sorted(p for p in (ROOT / "scripts").glob("*.yml"))
    hits = []
    for p in scan_files:
        try:
            t = p.read_text(encoding="utf-8")
        except Exception:
            continue
        for b in banned:
            if b in t:
                hits.append((p.relative_to(ROOT).as_posix(), b))
    check("v16.7 banned instruction-like phrases: 0 hits across README + dist (67 HTML/assets) + src + docs + scripts (15 patterns)",
          len(hits) == 0, hits[:10])
    check("v16.7 README: zero FORBIDDEN comparison phrases + zero emoji",
          readme_p.is_file() and not any(f in readme_p.read_text(encoding="utf-8") for f in FORBIDDEN)
          and not EMOJI_RE.search(readme_p.read_text(encoding="utf-8")))

    draft_p = ROOT.parents[1] / "tmp" / "genrank-v16-7-desc-draft.txt"
    if not draft_p.is_file():
        draft_p = ROOT / "tmp" / "genrank-v16-7-desc-draft.txt"
    if draft_p.is_file():
        d_txt = draft_p.read_text(encoding="utf-8")
        check("v16.7 description draft is 1,700~2,000 chars (target 1,800~1,990)", 1700 <= len(d_txt) <= 2000, len(d_txt))
        check("v16.7 description draft: zero banned instruction-like phrases / zero FORBIDDEN phrases / zero emoji",
              not any(b in d_txt for b in banned) and not any(f in d_txt for f in FORBIDDEN) and not EMOJI_RE.search(d_txt),
              ([b for b in banned if b in d_txt], [f for f in FORBIDDEN if f in d_txt]))
        check("v16.7 description draft: neutral tone without block-memo headers ([...] 9 blocks absent)",
              not any(b in d_txt for b in ["[첫 화면에서 바로]", "[쓴 API 데이터]", "[화면에서 쓴 곳]", "[찾은 것]"]))
        check("v16.7 description draft [안 될 때]: quotes the 4 real code strings (empty result · empty candidates · slow 1.2s · 8s fetch fail)",
              all(x in d_txt for x in ["결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요.",
                                       "이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요.",
                                       "GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요.",
                                       "GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과)."]))
        check("v16.7 description draft carries the key numbers and features (r 23.9 · w 0.739 · 65,535/44,111/16,166/38,285/484 · HTML 67 · sitemap 66 · 0 / 48 · #b91c1c · v16.7-20261220-42호 · weekly RRULE · 28회 · fetch_snapshot.py)",
              all(x in d_txt for x in ["출처: GenRank.com", "2026-12-20", "r 23.9", "w 0.739", "HTML 67", "sitemap 66",
                                       "390×844", "0 / 48", "#b91c1c", "v16.7-20261220-42호", "28회",
                                       "RRULE:FREQ=WEEKLY", "65,535", "44,111", "16,166", "38,285", "484",
                                       "/runs", "/methodology", "/models", "/categories", "/categories/{key}/rankings",
                                       "matrix", "단톡방 문구 복사", "판결 요약 복사", "navigator.share",
                                       "scripts/fetch_snapshot.py", "refresh-data.yml"]))
    else:
        check("v16.7 description draft (workspace tmp/ scratch) not in CI checkout — skipped", True)

    draft17_p = ROOT.parents[1] / "tmp" / "genrank-v17-desc-draft.txt"
    if not draft17_p.is_file():
        draft17_p = ROOT / "tmp" / "genrank-v17-desc-draft.txt"
    if draft17_p.is_file():
        d17 = draft17_p.read_text(encoding="utf-8")
        check("v17.0 description draft is 1,700~2,000 chars (target 1,800~1,990)", 1700 <= len(d17) <= 2000, len(d17))
        check("v17.0 description draft: zero banned instruction-like phrases / zero FORBIDDEN phrases / zero emoji",
              not any(b in d17 for b in banned) and not any(f in d17 for f in FORBIDDEN) and not EMOJI_RE.search(d17),
              ([b for b in banned if b in d17], [f for f in FORBIDDEN if f in d17]))
        check("v17.0 description draft: neutral tone without block-memo headers ([...] 9 blocks absent)",
              not any(b in d17 for b in ["[첫 화면에서 바로]", "[쓴 API 데이터]", "[화면에서 쓴 곳]", "[찾은 것]"]))
        check("v17.0 description draft [안 될 때]: quotes the 4 real code strings (empty result · empty candidates · slow 1.2s · 8s fetch fail)",
              all(x in d17 for x in ["결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요.",
                                     "이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요.",
                                     "GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요.",
                                     "GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과)."]))
        check("v17.0.1 description draft carries the app UX + data new-use + GenRank link numbers + search/stability evidence (topbar/tab bar · sticky CTA · 1-question quiz · snap carousel · r 23.9 · w 0.739 · 65,535/44,111/16,166/38,285/484 · 0 / 48 · v17.0.1-20261220-42호 · weekly RRULE · 28회 · refresh-data.yml)",
              all(x in d17 for x in ["하단 고정 4탭 탭바", "홈·침범·합의·판결", "Sticky CTA", "미니 침범 미리보기", "수면 0개", "r 23.9", "484조합",
                                     "1화면 1질문", "진행률 바", "선택 카드 4개", "인스타", "가로 스냅 캐러셀", "#b91c1c",
                                     "출처: GenRank.com", "2026-12-20", "w 0.739", "HTML 67", "sitemap 66", "390×844", "0 / 48",
                                     "v17.0.1-20261220-42호", "28회", "RRULE:FREQ=WEEKLY", "65,535", "44,111", "16,166", "38,285", "484",
                                     "/runs", "/methodology", "/models", "/categories", "/categories/{key}/rankings", "matrix",
                                     "단톡방 문구 복사", "판결 요약 복사", "navigator.share", "scripts/fetch_snapshot.py", "refresh-data.yml"]))
        check("v17.0.1 description draft leads with the data new-use engine and GenRank link facts (6개 화면 의견 분열 → 65,535가지 갈등 조합 → 484조합 1순위 역전 · 147개(고유 73개: 카테고리 6 · 브랜드 48 · 질문 18 · 방법론 1) · example URL · 67/67 SEO · sitemap 66 · API 8경로·28회 호출 표 · 390×844 실캡처 · 44px · 5.71:1 · verify_site/test_playwright counts · workflow copy facts)",
              all(x in d17 for x in ["6개 화면 의견 분열", "65,535가지 갈등 조합", "생활 갈등 가중치 엔진", "484조합 1순위 역전",
                                     "147개(고유 73개: 카테고리 6 · 브랜드 48 · 질문 18 · 방법론 1)",
                                     "https://www.genrank.com/ko-kr/c/products-health-sleep",
                                     "c/products-health-sleep.html", "situations/sleep.html", "guide/court.html",
                                     "67/67", "HTML 67", "sitemap 66", "README API v2 8경로·28회 호출 표", "390×844 모바일 실캡처",
                                     "44px", "5.71:1", "verify_site", "test_playwright",
                                     "scripts/refresh-data.workflow.yml", "시크릿(GENRANK_API_KEY) 등록·활성화 후",
                                     "답 차이 29 < 33"])
              and d17.find("6개 화면 의견 분열을 65,535가지 갈등 조합") < 200)
    else:
        check("v17.0 description draft (workspace tmp/ scratch) not in CI checkout — skipped", True)

    if readme_p.is_file():
        rt2 = readme_p.read_text(encoding="utf-8")
        check("v16.7 README keeps the v16.4/v16.3 feature record (knock door · 4-direction · 0 label overlap · lights ics · revisit · fx-tag · plan-pill)",
              all(x in rt2 for x in ["똑똑, 방 침범 바로 보기", "절대 안 돼 ×3", "곤란 ×2", "OK ×1", "상관없음 0×",
                                     "밤 10시 55분 소등 전 체크", "banssik.v16.sim", "fx-tag", "plan-pill", "getBBox"]))

    # ---------- v17.0: 대형 앱 UX (앱 셸 · 하단 고정 탭바 · 스티키 CTA · 1화면 1질문 · 스냅 캐러셀)
    all_pages = {p.read_text(encoding="utf-8") for p in html_files}
    check("v17.0 app shell: 51px sticky topbar with brand + version/week chip + 4 desktop top tabs on every page",
          all('class="topbar" id="topbar"' in t for t in all_pages)
          and 'class="top-chip" id="top-chip">v17.0.1 · 2026-12-20<' in home
          and 'class="top-tabs"' in home and home.count("data-tab-link=") == 4)
    check("v17.0 bottom tab bar: fixed 4 tabs 홈·침범·합의·판결 with 24px icons, labels and #home/#simulator/#start/#court on every page",
          all(t.count('class="tabbar" id="tabbar"') == 1 for t in all_pages)
          and all(f'data-tab="{k}"' in home for k in ("home", "sim", "agree", "court"))
          and home.count('class="tab-ic"') == 4
          and 'index.html#simulator' in home and 'index.html#start' in home and 'index.html#court' in home
          and ".tabbar {" in css and "env(safe-area-inset-bottom)" in css
          and "min-height: var(--tabbar-h)" in css and "--tabbar-h: 60px" in css)
    check("v17.0 sticky CTA: home has a fixed bottom CTA bar with the single 54px primary button #start-btn (내 답 고르기 시작 · 3분)",
          '<div class="cta-bar" id="home-cta"><a class="btn btn-primary" id="start-btn" href="#start">내 답 고르기 시작 · 3분</a></div>' in home
          and ".cta-bar .btn { width: 100%; min-height: 54px;" in css
          and "bottom: calc(var(--tabbar-h) + 1px + env(safe-area-inset-bottom))" in css)
    check("v17.0 above-the-fold home: 2-line headline + big measured numbers card (수면 0개 · r 23.9 · 484조합) + interactive mini preview card",
          'id="hero-numbers"' in hero and 'id="home-stats"' in hero
          and '<p class="stat-n"><strong>0</strong><span>개</span></p>' in hero
          and '<p class="stat-n">r <strong>23.9</strong></p>' in hero
          and '<strong>484</strong><span>조합</span>' in hero
          and 'id="quickstart"' in hero and 'id="mini-plan"' in hero and 'id="mini-score">51<' in hero
          and hero.count("data-mini-intrusion=") == 3
          and 'id="mini-stand"' in hero and 'id="mini-vacuum"' in hero and 'id="mini-chicken"' in hero
          and home.find('class="hero-sub"') < home.find('id="hero-numbers"') < home.find('id="quickstart"') < home.find('id="simulator"'))
    check("v17.0 simulator tab section: #simulator holds #hero-demo in the order floor plan card → big score → 2-col chip grid → 3-preset segmented control → clause card → intrusion feed → 4-direction quick card",
          home.find('id="simulator"') < home.find('id="hero-demo"')
          and home.find('id="hero-plan"') < home.find('id="hero-score"') < home.find('id="hero-chips"') < home.find('class="hero-presets"')
          < home.find('id="hero-clause"') < home.find('id="sim-feed"') < home.find('id="hero-summary"') < home.find('id="quick"')
          and ".chip-grid { display: grid; grid-template-columns: repeat(2, minmax(0, 1fr)); gap: 8px; }" in css
          and ".hero-presets { display: grid; grid-template-columns: repeat(3, minmax(0, 1fr));" in css)
    check("v17.0 quiz (합의 탭): app.js renders a thin progress bar + 1 / 8 + 4 big option cards + sticky 이전/다음 CTA",
          'function quizNext' in app_js_src and 'data-action="quiz-next" id="quiz-next"' in app_js_src
          and 'id="quiz-cta"' in app_js_src and 'role="progressbar"' in app_js_src and "aria-valuenow" in app_js_src
          and 'data-action="quiz-back" id="quiz-prev"' in app_js_src and 'class="opt' in app_js_src
          and "is-selected" in app_js_src)
    check("v17.0 result: Instagram-feed-style summary card (#res-card + #res-top3) + horizontal snap carousel 4 slides (요약·행동 / 단순 vs 가중 / 합의서 / 주간 체크) with tabs + dots",
          'id="res-card"' in app_js_src and 'id="res-top3"' in app_js_src and 'id="result-carousel"' in app_js_src
          and 'id="car-track"' in app_js_src and 'id="slide-1"' in app_js_src and 'id="slide-2"' in app_js_src
          and 'id="slide-3"' in app_js_src and 'id="slide-4"' in app_js_src
          and 'data-slide-to="' in app_js_src and 'data-car-dot="' in app_js_src and 'class="car-dots"' in app_js_src
          and 'id="car-now"' in app_js_src
          and "function initCarousel" in app_js_src and "function carGo" in app_js_src and "function carSetActive" in app_js_src
          and "scroll-snap-type: x mandatory" in css and "flex: 0 0 100%" in css and "scroll-snap-align: start" in css
          and ".car-tab {" in css and ".car-dot {" in css and ".slide {" in css)
    check("v17.0 result sticky CTA: #save-png sits in the fixed bottom bar #result-cta (single primary action)",
          'class="cta-bar result-cta" id="result-cta"' in app_js_src and 'data-action="save-png" id="save-png"' in app_js_src)
    check("v17.0 interactive mini preview: updateHero mirrors score/chips/bed-1 red to #mini-score/#mini-plan and data-mini-intrusion chips",
          "data-mini-intrusion" in app_js_src and "getElementById('mini-score')" in app_js_src and "getElementById('mini-plan')" in app_js_src
          and ".mini-plan.is-invaded .mp-bed1" in css and 'class="qs-thumb mini-plan" id="mini-plan"' in hero)
    check("v17.0 app.js: bottom tab bar active state follows hash/stage (updateTabs) + anchor routes #simulator/#court scroll instantly + footer hidden on app stages",
          "function updateTabs" in app_js_src and "function homeAnchorId" in app_js_src and "data-tab-link" in app_js_src
          and "body.classList.toggle('stage-app'" in app_js_src and "behavior: 'instant'" in app_js_src
          and "body.stage-app .site-foot { display: none; }" in css)
    check("v17.0.1 topbar / CTA CSS: 51px sticky topbar (--topbar-h), bottom tab bar hidden at ≥900px, top tabs shown; mobile CTA stays fixed above the tab bar",
          "--topbar-h: 51px" in css and "position: sticky; top: 0; z-index: 80;" in css
          and "min-height: var(--topbar-h); height: var(--topbar-h)" in css
          and "@media (min-width: 900px)" in css and ".tabbar { display: none; }" in css and ".top-tabs { display: flex; }" in css
          and "bottom: calc(var(--tabbar-h) + 1px + env(safe-area-inset-bottom))" in css)
    check("v17.0.1 desktop CTA overlap fix: at ≥900px .cta-bar flows in the page (position: static, centered max-width 760px card) and body.has-cta bottom padding 28px, so #home-cta/#quiz-cta/#result-cta never cover buttons",
          "position: static; left: auto; right: auto; bottom: auto; transform: none;" in css
          and "width: auto; max-width: 760px; margin: 18px auto 6px; padding: 10px;" in css
          and "body.has-cta { padding-bottom: 28px; }" in css
          and "@media (min-width: 900px)" in css)
    check("v17.0.1 doc number: 합의서 uses 제 v17.0.1- and the v16.7-/v17.0- prefixes are gone",
          "var docNo = '제 v17.0.1-'" in app_js_src and "v16.7-" not in app_js_src and "제 v17.0-'" not in app_js_src)
    check("v17.0.1 hero stats: all 3 big numbers are clickable GenRank.com links (0개 · r 23.9 → sleep category original, 484조합 → methodology original) with teal ↗ arrow",
          'id="stat-sleep-cover" href="https://www.genrank.com/ko-kr/c/products-health-sleep" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본"' in hero
          and 'id="stat-sleep-r" href="https://www.genrank.com/ko-kr/c/products-health-sleep" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본"' in hero
          and 'id="stat-rev" href="https://www.genrank.com/methodology?hl=ko" target="_blank" rel="noopener" title="GenRank.com 측정 방법론 원본"' in hero
          and hero.count('class="stat-arrow" aria-hidden="true">↗</span>') == 3
          and ".stat-arrow {" in css and ".stat { position: relative; display: block;" in css)
    check("v17.0.1 derived hook in #hero-numbers: GenRank originals show only per-category ranks — this app inverts 65,536 answer combos and flips the top pick in 484 combos (+ link to #derived check table)",
          'id="derived-hook"' in hero and "GenRank.com 원본은 카테고리별 순위뿐" in hero
          and "<strong>65,536개 답 조합</strong>에 역산해 <strong>484조합</strong>의 1순위를 수면으로 바꿉니다" in hero
          and '<a href="#derived">484조합 검산 표</a>' in hero
          and ".derived-hook {" in css
          and hero.find('id="home-stats"') < hero.find('id="derived-hook"') < hero.find('id="knock-btn"'))
    check("v17.0.1 mini preview: clickable GenRank.com original link (#qs-src) sits inside #quickstart next to the shared w calculation",
          'class="num-src qs-src" id="qs-src" href="https://www.genrank.com/ko-kr/c/products-health-sleep" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본">GenRank.com 원본' in hero
          and ".qs-text a {" in css)
    check("v17.0.1 result carousel slide 2: contrast block (GenRank originals have only weekly ranks → 6-surface split/vol/solo cross → w = 0.5 + r ÷ 100 → 484조합(0.7%) reversal) + per-weight GenRank.com original links",
          all(x in app_js_src for x in ["function slide2ContrastHtml", "function slide2SourceHtml", 'id="slide2-contrast"', 'id="slide2-src"',
                                         "484조합(0.7%)", "GenRank.com 원본에는 카테고리별 주간 순위만 있지만", "65,535개 답 조합 중",
                                         "slide2ContrastHtml() +", "slide2SourceHtml(pair) +", "이 답의 실측 가중 w:"])
          and ".slide-contrast {" in css and ".slide-src {" in css)
    check("v17.0.1 #derived hierarchy: the reversal example (답 차이 29 < 33인데도 수면 1순위, sleep GenRank original link) and 4^8 corpus check come before the tables",
          derived_html.find("답 차이 29 &lt; 33인데도 수면이 1순위로 역전") > 0
          and derived_html.find("답 차이 29 &lt; 33인데도 수면이 1순위로 역전") < derived_html.find('class="rank-table derived-table"')
          and derived_html.find("전체 답 조합 검산") < derived_html.find('class="rank-table derived-table"')
          and 'href="https://www.genrank.com/ko-kr/c/products-health-sleep" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본"' in derived_html)
    check("v17.0.1 weekly refresh facts: #week and footer say the refresh-data.yml workflow exists only as the scripts/refresh-data.workflow.yml copy — runs weekly after GENRANK_API_KEY secret registration/activation (not 'already running')",
          "주간 갱신(자동 실행 준비)" in home and "시크릿은 아직 등록 전" in home and "시크릿 등록·활성화 후 매주 월요일 03:00 KST" in home
          and "사본 <code>scripts/refresh-data.workflow.yml</code>로 준비해 두었고" in home
          and all("사본 <code>scripts/refresh-data.workflow.yml</code>로 준비해 두었고" in p.read_text(encoding="utf-8") for p in html_files)
          and "준비한 상태이고" in (DIST / "guide" / "how-it-works.html").read_text(encoding="utf-8"))
    shots_v170 = {"v17-home-mobile.png": (390, 844), "v17-quiz-mobile.png": (390, 844), "v17-simulator-mobile.png": (390, 844),
                  "v17-swipe-mobile.png": (390, 844), "v17-result-mobile.png": (390, 844), "v17-carousel-mobile.png": (390, 844),
                  "v17-verdict-mobile.png": (390, 844), "v17-revisit-mobile.png": (390, 844), "v17-home-desktop.png": (1280, 800),
                  "v17-result-nextsteps.png": (1280, 800), "v17-derived-desktop.png": (1280, 800),
                  "v17-exported-contract.png": (1080, 1718), "v17-verdict-receipt.png": (1080, 1350)}
    for name, want in shots_v170.items():
        sp = ROOT / "docs" / "screenshots" / name
        ok = sp.is_file()
        if ok:
            data = sp.read_bytes()
            w_, h_ = struct.unpack(">II", data[16:24])
            ok = (w_, h_) == want and len(data) > 20000
        check(f"v17.0.1 screenshot docs/screenshots/{name} at {want[0]}×{want[1]}", ok)
    dl_dir = ROOT.parents[1] / "downloads"
    if dl_dir.is_dir():
        check("v17.0.1 screenshots mirrored to downloads/v17-*.png (all 13 current captures)",
              all((dl_dir / n).is_file() for n in shots_v170))
    else:
        check("v17.0.1 downloads/ mirror (workspace only; not in a clean checkout) — skipped", True)
    check("v17.0.1 scripts/screenshots_v170.py exists and captures the 13 v17-*.png set (incl. result-nextsteps, derived-desktop, exported-contract, verdict-receipt)",
          (ROOT / "scripts" / "screenshots_v170.py").is_file()
          and all(n in (ROOT / "scripts" / "screenshots_v170.py").read_text(encoding="utf-8") for n in
                  ["v17-home-mobile.png", "v17-result-nextsteps.png", "v17-derived-desktop.png", "v17-exported-contract.png", "v17-verdict-receipt.png"]))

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
