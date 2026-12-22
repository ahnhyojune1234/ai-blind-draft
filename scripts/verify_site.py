#!/usr/bin/env python3
"""Static checks for the 「면접 패스 — 3분 기업 훈련 & 1분 답변 조립기」 v13 build (clean consumer-app UI).

    python3 scripts/verify_site.py

Covers (exit code 1 if anything fails):
  * no API key prefix / no GENRANK_API_KEY value in any dist or repo text file
  * zero old AI-bias / comparison framing copy in every dist/repo text file, app.js and README
    (the exact phrases are assembled at runtime in BANNED_FRAMING so this file stays clean)
  * zero leftover old report wording (see BANNED_FRAMING_SUB)
  * data/snapshot.json valid & complete (18 categories × 8 brands, 6 AI surfaces each),
    real GenRank values (SK하이닉스 1위 160.1점, 구글 AI 개요 11/24 vs 네이버 AI 브리핑 5/24 = 2.2배,
    co_top Samsung Electronics 39답변 · surfaces 8 · questions 4 …)
  * src/company_profiles.json valid (18 profiles, 4-choice Q1/Q4, co_top rival)
  * 163 static HTML pages (홈 1 + 주제 18 + 브랜드 144) with unique <title>,
    <meta name="description">, OG tags, canonical, JSON-LD, lang=ko, viewport
  * every page renders: wordmark 면접 전날 3분 훈련 · 출처 GenRank.com · 측정 주 · 방법론 v7.2 ·
    #challenge-root · #drill-view · #prep-hub · #quiz-view · #result-view
  * every internal link/asset resolves inside dist/, sitemap has all 163 URLs, robots, 404
  * zero "더 자주 추천" copy, zero blog.naver.com anywhere
  * homepage: hero 면접 전날, 3분 실전 훈련 / 핵심 3턴 훈련 → 1분 답변 피드백 → D-day 복습(.ics) · 6 기업 + 12 AI·테크 picks ·
    18 topic links · #interview-intro · #btn-random-quiz · first-pick GenRank 원본 ↗
  * category pages: 8 picks + category · questions · 8 brand source links
  * brand pages: SSR facts (rank/score/AI 6곳 언급 분포/최근 4주/경쟁사/핵심 1줄) · 3턴 실전 훈련 CTA ·
    심화 50문제+ button · same-category 8 brand pills
  * src/app.js v11 markers (3-turn training builders, mentionOneLiner, buildDrill, challenge link, feedback card PNG,
    error/empty-state handlers, drill feedback, DRILL_MIN_FEEDBACK=10, no remote API calls)
  * src/styles.css v11 markers (.receipt, .biasbar, .drill, .srcbadge, .evidence, .tipslist, @media print drill)
  * README v11 section: title, 9 API v2 paths, error-handler table, .ics sample path,
    v11 screenshot embeds, 심화 50문제+ description
  * downloads/v11-*.png exist with exact dimensions; downloads/v11-sample-review.ics valid RFC 5545
  * WCAG AA contrast for the core text colour tokens
"""
from __future__ import annotations

import datetime as dt
import json
import re
import struct
import sys
import xml.etree.ElementTree as ET
from collections import Counter
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
SNAP_PATH = ROOT / "data" / "snapshot.json"
PROFILES_PATH = ROOT / "src" / "company_profiles.json"
CONFIG_PATH = ROOT / "site.config.json"
WORKSPACE = ROOT.parents[1]
DOWNLOADS = WORKSPACE / "downloads"
README = ROOT / "README.md"

FORBIDDEN_PREFIX = "gr" + "k_"          # built at runtime so this file never contains the literal
EXPECTED_CATEGORIES = 18
EXPECTED_COMPANY_PICKS = ["SK하이닉스", "애플", "Samsung Electronics", "엔비디아", "아마존", "알파벳"]
EXPECTED_TECH_PICKS = [
    "ChatGPT", "Google Gemini", "Claude", "Perplexity AI",
    "SK텔레콤", "KT", "LG유플러스",
    "카카오뱅크", "토스뱅크", "KB국민은행", "신한은행", "하나은행",
]
BANNED_TERMS = ("필립모리스", "kt&g", "bat", "담배")
FORBIDDEN_COPY = ("더 자주 " + "추천",)
def _fw(*codes):
    return "".join(chr(c) for c in codes)


# Old framing phrases assembled from code points (this file itself stays literal-clean).
BANNED_FRAMING = (
    "AI " + _fw(0xD3B8, 0xD5A5), "AI 인식 " + _fw(0xD3B8, 0xD5A5),
    _fw(0xBD88, 0xC77C, 0xCE58), _fw(0xD569, 0xC758),
    "6곳 " + _fw(0xBE44, 0xAD50), "더 많이 " + _fw(0xB5A0, 0xC62C),
    _fw(0xBE44, 0xAD50) + " 대시보드", _fw(0xBA74, 0xC811, 0xAD00) + " vs 나",
    _fw(0xBE14, 0xB77C, 0xC778, 0xB4DC), _fw(0xC2F1, 0xD06C, 0xB85C, 0xC728),
)
BANNED_FRAMING_SUB = (_fw(0xD3B8, 0xD5A5), _fw(0xC601, 0xC218, 0xC99D), _fw(0xC801, 0xC911))
EXPECTED_API_PATHS = [
    "/api/v2/runs", "/api/v2/methodology", "/api/v2/models", "/api/v2/categories",
    "/api/v2/categories/{key}/rankings", "/api/v2/categories/{key}/history",
    "/api/v2/categories/{key}/matrix", "/api/v2/categories/{key}/graph",
    "/api/v2/categories/{key}/questions",
]
V13_DOWNLOADS = {
    "v13e-home-mobile.png": (390, 844),
    "v13e-home-desktop.png": (1280, 800),
    "v13e-companies-mobile.png": (390, 844),
    "v13e-discoveries-mobile.png": (390, 844),
    "v13e-records-mobile.png": (390, 844),
    "v13e-result-mobile.png": (390, 844),
    "v13e-card-1080x1350.png": (1080, 1350),
}
V13_DOCS_SCREENSHOTS = [
    "v13e-home-desktop.png", "v13e-home-mobile.png", "v13e-companies-mobile.png",
    "v13e-discoveries-mobile.png", "v13e-records-mobile.png", "v13e-result-mobile.png",
    "v13e-result-desktop.png", "v13e-quiz-desktop.png", "v13e-card-1080x1350.png",
    "v13e-error-state.png", "v13e-loading-state.png", "v13e-home-mobile-returning.png",
]

results: list[tuple[str, bool, str]] = []


def check(name: str, ok: bool, detail: str = "") -> bool:
    results.append((name, bool(ok), "" if ok else str(detail)[:300]))
    return bool(ok)


class PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.metas: dict[str, str] = {}
        self.links: list[dict] = []
        self.anchors: list[dict] = []
        self.scripts: list[dict] = []
        self.titles: list[str] = []
        self.h1: list[str] = []
        self.text: list[str] = []
        self.tags: Counter = Counter()
        self.ids: set[str] = set()
        self._in_title = False
        self._in_h1 = False
        self._in_script: dict | None = None
        self._in_style = False

    def handle_starttag(self, tag, attrs):
        d = {k.lower(): (v or "") for k, v in attrs}
        self.tags[tag] += 1
        if d.get("id"):
            self.ids.add(d["id"])
        if tag == "meta":
            if "charset" in d:
                self.metas["charset"] = d.get("charset", "")
            key = d.get("name") or d.get("property") or ""
            if key:
                self.metas[key.lower()] = d.get("content", "")
        elif tag == "link":
            self.links.append(d)
        elif tag == "a":
            self.anchors.append(d)
        elif tag == "title":
            self._in_title = True
        elif tag == "h1":
            self._in_h1 = True
        elif tag == "script":
            self._in_script = {"attrs": d, "body": ""}
        elif tag == "style":
            self._in_style = True

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._in_h1 = False
        elif tag == "script" and self._in_script is not None:
            self.scripts.append(self._in_script)
            self._in_script = None
        elif tag == "style":
            self._in_style = False

    def handle_data(self, data):
        if self._in_title:
            self.titles.append(data)
        if self._in_h1:
            self.h1.append(data)
        if self._in_script is not None:
            self._in_script["body"] += data
        elif self._in_style:
            pass
        else:
            self.text.append(data)

    @property
    def title(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.titles)).strip()

    @property
    def h1_text(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.h1)).strip()

    @property
    def visible_text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.text))

    @property
    def payload(self) -> dict | None:
        for s in self.scripts:
            if s["attrs"].get("id") == "abd-page-data":
                try:
                    return json.loads(s["body"])
                except Exception:
                    return None
        return None

    def jsonld(self) -> list[dict]:
        out = []
        for s in self.scripts:
            if s["attrs"].get("type") == "application/ld+json":
                try:
                    out.append(json.loads(s["body"]))
                except Exception:
                    pass
        return out


def parse(path: Path) -> PageParser:
    p = PageParser()
    p.feed(path.read_text(encoding="utf-8"))
    return p


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        with path.open("rb") as f:
            head = f.read(24)
        if head[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        w, h = struct.unpack(">II", head[16:24])
        return int(w), int(h)
    except Exception:
        return None


def _rel_lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    vals = [int(h[i:i + 2], 16) / 255.0 for i in (0, 2, 4)]
    lin = [v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in vals]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast_ratio(a: str, b: str) -> float:
    la, lb = _rel_lum(a), _rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def is_external(href: str) -> bool:
    return bool(re.match(r"^(https?:)?//", href) or href.startswith(("mailto:", "tel:", "javascript:", "data:", "#")))


def resolve_internal(page_path: Path, href: str) -> Path | None:
    if not href or is_external(href):
        return None
    clean = unquote(href.split("#")[0].split("?")[0])
    if not clean:
        return None
    if clean.startswith("/ai-blind-draft/"):
        clean = clean[len("/ai-blind-draft/"):]
        target = DIST / clean
    elif clean.startswith("/"):
        return None
    else:
        target = (page_path.parent / clean).resolve()
    if href.split("#")[0].endswith("/") or clean == "":
        target = target / "index.html"
    return target


def panel_slice(html_text: str, start_marker: str, end_marker: str) -> str:
    i = html_text.find(start_marker)
    if i < 0:
        return ""
    j = html_text.find(end_marker, i + len(start_marker))
    return html_text[i:] if j < 0 else html_text[i:j]


def check_secrets() -> None:
    hits = []
    framing_hits = []
    sub_hits = []
    scanned = 0
    for base in (ROOT, DIST):
        for f in base.rglob("*"):
            if not f.is_file():
                continue
            rel = f.relative_to(ROOT) if ROOT in f.parents else f
            if any(part in (".git", "node_modules", "__pycache__", "data") for part in f.parts):
                continue
            if f.suffix.lower() not in (".py", ".js", ".css", ".json", ".html", ".md", ".txt", ".xml", ".yml", ".yaml", ".ics", ""):
                continue
            try:
                txt = f.read_text(encoding="utf-8", errors="ignore")
            except Exception:
                continue
            scanned += 1
            if FORBIDDEN_PREFIX in txt:
                hits.append(str(rel))
            if re.search(r"GENRANK_API_KEY\s*=\s*['\"][^'\"]{8,}", txt):
                hits.append(str(rel) + " (assigned key)")
            for bad in BANNED_FRAMING:
                if bad in txt:
                    framing_hits.append(f"{rel}:{bad}")
            for bad in BANNED_FRAMING_SUB:
                if bad in txt:
                    sub_hits.append(f"{rel}:{bad}")
    check(f"no API key prefix or key value in {scanned} repo/dist text files", not hits, hits[:5])
    check("no old AI-bias framing copy anywhere in repo/dist text files", not framing_hits, framing_hits[:8])
    check("no leftover old report wording (see BANNED_FRAMING_SUB) in repo/dist text files", not sub_hits, sub_hits[:8])
    appjs = (ROOT / "src" / "app.js").read_text(encoding="utf-8")
    check("app.js contains zero key-prefix occurrences", FORBIDDEN_PREFIX not in appjs)
    check("app.js makes no GenRank API calls (only PAGE.dataPath snapshot fetch)", "api.genrank.com" not in appjs and "/api/v2/" not in appjs)
    check("app.js never writes 'blog.naver.com'", "blog.naver.com" not in appjs)


def check_data(snapshot: dict, profiles_data: dict) -> None:
    check("snapshot schema", snapshot.get("schema") == "ai-blind-draft/snapshot/v1", snapshot.get("schema"))
    check("snapshot source GenRank.com API v2", snapshot.get("source") == "GenRank.com API v2")
    check("snapshot week_start 2026-12-20", snapshot.get("week_start") == "2026-12-20", snapshot.get("week_start"))
    check("snapshot methodology 7.2", snapshot.get("methodology_version") == "7.2")
    check("snapshot panel has 6 AI surfaces", len(snapshot.get("panel", [])) == 6, len(snapshot.get("panel", [])))
    cats = snapshot.get("categories", [])
    check("snapshot has 18 categories", len(cats) == 18, len(cats))
    total_brands = sum(len(c.get("pool", [])) for c in cats)
    check("snapshot has 144 pool brands (18×8)", total_brands == 144, total_brands)
    bad_pool = [c["key"] for c in cats if len(c.get("pool", [])) != 8]
    check("every category pool has 8 brands", not bad_pool, bad_pool)
    bad_surf = [b["name"] for c in cats for b in c["pool"] if len(b.get("surfaces", [])) != 6]
    check("every brand has 6 AI surface cells", not bad_surf, bad_surf[:5])
    bad_pos = [b["name"] for c in cats for b in c["pool"] if len([s for s in b["surfaces"] if (s.get("trials") or 0) > 0]) < 2]
    check("every brand has ≥2 measured AI surfaces", not bad_pos, bad_pos[:5])
    missing_top = [b["name"] for c in cats for b in c["pool"] if not b.get("top_surface")]
    check("every brand has top_surface", not missing_top, missing_top[:5])

    by = {c["key"]: c for c in cats}

    def brand(cat_key: str, name: str) -> dict | None:
        for b in by[cat_key]["pool"]:
            if b["name"] == name:
                return b
        return None

    sk = brand("orgs-companies", "SK하이닉스")
    check("SK하이닉스 exists on orgs-companies", sk is not None)
    if sk:
        check("SK하이닉스 1위 · 160.1점", sk["rank"] == 1 and abs(sk["score"] - 160.1026) < 1e-4, (sk["rank"], sk["score"]))
        check("SK하이닉스 co_top = Samsung Electronics · answers 39 · surfaces 8 · questions 4",
              sk["co_top"]["name"] == "Samsung Electronics" and sk["co_top"]["answers"] == 39
              and sk["co_top"]["surfaces"] == 8 and sk["co_top"]["questions"] == 4, sk["co_top"])
        surf = {s["label"]: s["mentions"] for s in sk["surfaces"]}
        check("SK하이닉스 구글 AI 개요 11/24 vs 네이버 AI 브리핑 5/24 (2.2배)",
              surf.get("구글 AI 개요") == 11 and surf.get("네이버 AI 브리핑") == 5
              and all(s["trials"] == 24 for s in sk["surfaces"]), surf)
    apple = brand("orgs-companies", "애플")
    check("애플 co_top 알파벳 30답변 · 4개 AI 8회 공동 최고 · 네이버 AI 브리핑 5회",
          apple and apple["co_top"]["name"] == "알파벳" and apple["co_top"]["answers"] == 30
          and sorted(s["mentions"] for s in apple["surfaces"]) == [5, 7, 8, 8, 8, 8], apple and apple["surfaces"])
    sam = brand("orgs-companies", "Samsung Electronics")
    check("Samsung Electronics co_top SK하이닉스 39답변 · 구글 AI 개요 13회 최고",
          sam and sam["co_top"]["name"] == "SK하이닉스" and sam["co_top"]["answers"] == 39
          and max(s["mentions"] for s in sam["surfaces"]) == 13, sam and sam["surfaces"])
    nv = brand("orgs-companies", "엔비디아")
    check("엔비디아 co_top 애플 29답변 · Claude 9회 vs ChatGPT 1회",
          nv and nv["co_top"]["name"] == "애플" and nv["co_top"]["answers"] == 29
          and {s["label"]: s["mentions"] for s in nv["surfaces"]}.get("Claude") == 9
          and {s["label"]: s["mentions"] for s in nv["surfaces"]}.get("ChatGPT") == 1)
    alphabet = brand("orgs-companies", "알파벳")
    check("알파벳 zero-mention surface: 네이버 AI 브리핑 0/24",
          alphabet and {s["label"]: s["mentions"] for s in alphabet["surfaces"]}.get("네이버 AI 브리핑") == 0)
    burger = brand("services-restaurant-brands", "버거킹")
    check("버거킹 all-equal AI surfaces (4회 × 6곳)", burger and all(s["mentions"] == 4 for s in burger["surfaces"]))
    salady = brand("services-restaurant-brands", "샐러디")
    check("샐러디 no co_top record (fallback case exists)", salady is not None and not salady.get("co_top"))
    no_co = [b["name"] for c in cats for b in c["pool"] if not b.get("co_top")]
    check("3 brands without co_top are handled as fallback", len(no_co) == 3, no_co)

    prof = profiles_data.get("profiles", {})
    check("18 curated company profiles", len(prof) == 18, len(prof))
    tabs = profiles_data.get("tabs", {})
    check("tabs: 6 company + 12 tech picks",
          tabs.get("company", {}).get("ids") == ["sk-hynix", "apple", "samsung-electronics", "nvidia", "amazon", "alphabet"]
          and len(tabs.get("tech", {}).get("ids", [])) == 12)
    bad_prof = []
    for pid, p in prof.items():
        c = by.get(p.get("category"))
        b = next((x for x in (c or {}).get("pool", []) if x["name"] == p["name"]), None)
        if not c or not b:
            bad_prof.append(pid + ":missing-brand")
            continue
        if not p.get("q1") or len(p["q1"].get("choices", [])) != 4 or not (0 <= p["q1"].get("answer", -1) < 4):
            bad_prof.append(pid + ":q1")
        if not p.get("q4") or len(p["q4"].get("choices", [])) != 4 or not (0 <= p["q4"].get("answer", -1) < 4):
            bad_prof.append(pid + ":q4")
        if not b.get("co_top") or p["q4"].get("rival") != b["co_top"]["name"]:
            bad_prof.append(pid + ":rival")
        if not p.get("summary") or not p.get("sector") or not p.get("keywords"):
            bad_prof.append(pid + ":fields")
    check("profiles: valid 4-choice Q1/Q4, co_top rival match, summary/sector/keywords", not bad_prof, bad_prof[:6])


def check_pages(snapshot: dict, config: dict) -> None:
    base = config["base_url"]
    index_files = sorted(DIST.rglob("index.html"))
    check("dist has exactly 163 static HTML pages (1 + 18 + 144)", len(index_files) == 163, len(index_files))
    home = DIST / "index.html"
    category_dirs = sorted([d for d in (DIST / "c").iterdir() if d.is_dir()])
    check("18 category directories", len(category_dirs) == 18, len(category_dirs))
    brand_pages = [p for p in index_files if p.parent.parent.parent == DIST / "c"]
    check("144 brand pages", len(brand_pages) == 144, len(brand_pages))

    titles, descs, canonicals = [], [], []
    bad = []
    for f in index_files:
        p = parse(f)
        rel = f.relative_to(DIST)
        titles.append(p.title)
        descs.append(p.metas.get("description", ""))
        canonicals.append(p.metas.get("og:url", ""))
        if not p.title or len(p.title) < 8:
            bad.append(f"{rel}:title")
        if not p.metas.get("description") or len(p.metas["description"]) < 20:
            bad.append(f"{rel}:desc")
        if not p.metas.get("og:title") or not p.metas.get("og:description") or not p.metas.get("og:image"):
            bad.append(f"{rel}:og")
        if not p.metas.get("og:url", "").startswith(base):
            bad.append(f"{rel}:og:url")
        can = next((l.get("href", "") for l in p.links if l.get("rel") == "canonical"), "")
        if not can.startswith(base):
            bad.append(f"{rel}:canonical")
        if p.metas.get("charset") != "utf-8" or "viewport" not in p.metas:
            bad.append(f"{rel}:meta")
        lds = p.jsonld()
        if not lds or not any("@graph" in x for x in lds):
            bad.append(f"{rel}:jsonld")
        need_ids = ["challenge-root", "drill-view", "quiz-view", "result-view", "notice-root", "mobilebar"]
        if rel == Path("index.html"):
            need_ids += ["tabbar", "view-home", "view-companies", "view-discoveries", "view-records"]
        else:
            need_ids += ["prep-hub"]
        for need in need_ids:
            if need not in p.ids:
                bad.append(f"{rel}:missing#{need}")
        txt = p.visible_text
        if "면접 패스" not in txt or "NO. 0249 · 2026-W52" not in txt:
            bad.append(f"{rel}:wordmark")
        if "출처 GenRank" not in txt and "출처: GenRank.com" not in txt:
            bad.append(f"{rel}:source")
        if "2026-12-20" not in txt:
            bad.append(f"{rel}:week")
        if "v7.2" not in txt:
            bad.append(f"{rel}:methodology")
        if any(bad_copy in txt for bad_copy in FORBIDDEN_COPY) or "blog.naver.com" in txt:
            bad.append(f"{rel}:forbidden-copy")
        for bad_frame in BANNED_FRAMING:
            if bad_frame in txt:
                bad.append(f"{rel}:framing:{bad_frame}")
                break
        for bad_sub in BANNED_FRAMING_SUB:
            if bad_sub in txt:
                bad.append(f"{rel}:framing-word:{bad_sub}")
                break
        if any(t.lower() in p.metas.get("description", "").lower() for t in BANNED_TERMS) and "pilripmoriseu" not in str(rel):
            bad.append(f"{rel}:banned-desc")
    check("all 163 pages: title/desc/OG/canonical/JSON-LD/meta valid + zero banned framing", not bad, bad[:8])
    check("163 unique <title> tags", len(set(titles)) == 163, [t for t, n in Counter(titles).items() if n > 1][:3])
    check("163 unique meta descriptions", len(set(descs)) == 163, len(set(descs)))
    check("163 unique canonical URLs", len(set(canonicals)) == 163 and all(c.endswith("/") for c in canonicals), len(set(canonicals)))

    # ---- internal links & assets across all pages
    broken = []
    for f in index_files:
        p = parse(f)
        for l in p.links:
            href = l.get("href", "")
            if l.get("rel") in ("stylesheet", "icon"):
                tgt = resolve_internal(f, href)
                if not tgt or not tgt.exists():
                    broken.append(f"{f.relative_to(DIST)} -> {href}")
        for a in p.anchors:
            href = a.get("href", "")
            if not href or is_external(href):
                continue
            tgt = resolve_internal(f, href)
            if tgt is None:
                continue
            if href.split("#")[0].endswith("/") and not tgt.exists():
                broken.append(f"{f.relative_to(DIST)} -> {href}")
            elif not href.split("#")[0].endswith("/") and not tgt.exists() and not (tgt / "index.html").exists():
                broken.append(f"{f.relative_to(DIST)} -> {href}")
    check("all internal links/assets resolve inside dist/", not broken, broken[:8])

    # ---- homepage (v13-e E-ink reader 4-tab shell)
    hp = parse(home)
    htxt = hp.visible_text
    home_html = home.read_text(encoding="utf-8")
    check("home title = 면접 패스 — 3분 기업 훈련 & 1분 답변 조립기", "면접 패스" in hp.title and "3분 기업 훈련" in hp.title and "1분 답변 조립기" in hp.title, hp.title)
    check("v13e home: micro status bar 면접 준비 · 2026-W52 + giant D-day hero + 면접일 정하기 › + inline #dday-quick-date",
          'class="statusbar"' in home_html and "면접 준비" in htxt and 'id="status-week"' in home_html and "2026-W52" in htxt
          and 'id="hero-dday"' in home_html and ">D-day<" in home_html and "면접일 정하기 ›" in htxt
          and 'id="dday-quick-date"' in home_html)
    check("v13e home: 3 flat stat tiles — 연속 준비일 / 완료한 회사 / 복습할 오답 + ids stat-streak/stat-done/stat-wrong",
          home_html.count('class="etile"') == 3 and all(x in htxt for x in ("연속 준비일", "완료한 회사", "복습할 오답"))
          and all(x in home_html for x in ('id="stat-streak"', 'id="stat-done"', 'id="stat-wrong"')))
    check("v13e home: one focus block 지금 준비 중인 회사 · SK하이닉스 · 기업 · 경쟁사 Samsung Electronics · 묶임 61.9% (비교 집중형) · 최근 4주 +3.4% · 안정형 · 약 3분 소요 · #btn-focus-start",
          'id="focus-company"' in home_html and "지금 준비 중인 회사" in htxt and "SK하이닉스" in htxt
          and "기업 · 경쟁사 Samsung Electronics" in htxt and "묶임 지수 61.9% (비교 집중형)" in htxt
          and "최근 4주 +3.4% · 안정형" in htxt and "약 3분 소요" in htxt
          and 'id="focus-fill"' in home_html and 'id="focus-pct"' in home_html and 'id="btn-focus-start"' in home_html)
    check("v13e home: fixed bottom #tabbar with 4 tabs 홈 · 회사 · 발견 · 내 기록 (thin-stroke inline SVG icons + top line indicator)",
          'id="tabbar"' in home_html and re.findall(r'<span>(홈|회사|발견|내 기록)</span>', home_html) == ["홈", "회사", "발견", "내 기록"]
          and home_html.count('<svg viewBox="0 0 24 24"') >= 4 and "tabbar__btn" in home_html and 'id="tab-home"' in home_html
          and 'id="view-home"' in home_html)
    check("v13e home: zero old ticket/hero clutter (no hero--pass / interview-intro / panel-company / dday-bar / prep-hub on index)",
          all(x not in home_html for x in ('class="hero hero--pass"', 'id="interview-intro"', 'id="panel-company"', 'id="dday-bar"', 'id="prep-hub"')))

    # ---- Tab 2: 회사
    comp_slice = panel_slice(home_html, 'id="view-companies"', 'id="view-discoveries"')
    check("v13e 회사 tab: search input + 19 filter pills (전체 + 18 topics) + 144 company rows across 18 topics + count line",
          'id="company-search"' in comp_slice and comp_slice.count('class="filterpill') == 19 and comp_slice.count('class="company-row"') == 144
          and 'id="company-count"' in comp_slice and "144개 브랜드 · 18개 주제" in comp_slice)
    check("v13e 회사 tab: first row SK하이닉스 — monogram SK + 묶임 61.9% · 안정형 + › chevron",
          '<span class="monogram" aria-hidden="true">SK</span>' in comp_slice and "묶임 61.9% · 안정형" in comp_slice
          and 'company-row__chev' in comp_slice and 'data-company-id="sk-hynix"' in comp_slice)
    topic_keys = set(re.findall(r'class="company-row"[^>]*data-topic="([^"]+)"', comp_slice))
    check("v13e 회사 tab: all 18 category topics present in rows + pills", len(topic_keys) == 18, len(topic_keys))
    check("v13e 회사 tab: 18 topic links (#topics .topic) kept for SEO", len(re.findall(r'<a class="topic" href="\./c/([^/]+)/"', comp_slice)) == 18)
    check("v13e 회사 tab: feature picker tabs removed (no #panel-company / #panel-tech / .pickcard)", 'id="panel-company"' not in comp_slice and 'id="panel-tech"' not in comp_slice and 'pickcard' not in comp_slice)

    # ---- Tab 3: 발견
    disc_slice = panel_slice(home_html, 'id="view-discoveries"', 'id="view-records"')
    check("v13e 발견 tab: 3 discovery cards + 3 disc-go buttons + GenRank 원본 links + 3 회사 페이지 links",
          disc_slice.count('class="disc-card"') == 3 and disc_slice.count('class="btn btn--sm btn--primary disc-go"') == 3
          and disc_slice.count("GenRank 원본 ↗") >= 4 and disc_slice.count("회사 페이지") == 3 and 'id="discoveries"' in disc_slice)
    disc_ok = ("82.5%" in htxt and "+43.1%p" in htxt and "80 ÷ 합집합 97" in htxt and "치지직" in htxt and "SOOP" in htxt
               and "28.7%" in htxt and "-18.9%p" in htxt and "27 ÷ 합집합 94" in htxt and "애니타임 피트니스" in htxt
               and "+571.0%" in htxt and "152.7%" in htxt and "9.1 → 61.0" in htxt and "ChatGPT" in htxt)
    check("v13e 발견 tab: REAL verified discovery numbers (치지직 82.5% +43.1%p · 애니타임 28.7% -18.9%p · Copilot +571.0% vs ChatGPT +4.5%)", disc_ok)
    check("v13e 발견 tab eyebrow = 데이터가 먼저 찾아낸 의외의 패턴 3가지", "데이터가 먼저 찾아낸 의외의 패턴 3가지" in htxt and "144개 브랜드를 4주 그래프로 전수 계산해 보니" in htxt)
    check("v13e 발견 tab: monochrome 2-axis Position Matrix (#disc-position-svg · pmsvg · pm__brand · pm__median · 경쟁사 묶임 × 4주 변동)",
          'id="discoveries-position"' in disc_slice and 'id="disc-position-svg"' in disc_slice and 'class="pmsvg"' in disc_slice
          and 'class="pm__brand"' in disc_slice and 'class="pm__median"' in disc_slice
          and "포지션 매트릭스" in htxt and "경쟁사 묶임" in htxt and "4주 변동폭" in htxt)

    # ---- Tab 4: 내 기록
    rec_slice = panel_slice(home_html, 'id="view-records"', '<section class="quiz"')
    check("v13e 내 기록 tab: 4 milestones D-7 / D-3 / D-1 / 당일 + #rec-btn-ics (4 VEVENT)",
          'id="rec-miles"' in rec_slice and rec_slice.count('class="mile"') == 4
          and all(x in rec_slice for x in ("D-7", "D-3", "D-1", "당일", "경쟁사 차별화", "답변 조립기 다듬기", "50문제+ 취약 복습", "A4 1장 치트시트"))
          and 'id="rec-btn-ics"' in rec_slice and "4 VEVENT" in rec_slice)
    check("v13e 내 기록 tab: 저장한 1분 답변 초안 + 복습할 오답 + 50문제+ 심화 훈련 + A4 1장 치트시트 + 1080×1350 PNG + 출처: GenRank.com · 측정 주 2026-12-20",
          'id="rec-draft"' in rec_slice and "1분 답변 초안" in rec_slice and 'id="rec-btn-review"' in rec_slice
          and 'id="rec-btn-drill"' in rec_slice and 'id="rec-btn-cheatsheet"' in rec_slice and 'id="rec-btn-png"' in rec_slice
          and "1080×1350" in rec_slice and "출처: GenRank.com · 측정 주 2026-12-20" in htxt)
    check("v13e 내 기록 tab: internal-only storage note + #rec-source + footer source GenRank",
          "이 브라우저에만 저장" in htxt and 'id="rec-source"' in rec_slice and "출처: GenRank.com" in htxt)

    # ---- category pages
    cat_bad = []
    for c in snapshot["categories"]:
        cf = DIST / "c" / c["key"] / "index.html"
        if not cf.exists():
            cat_bad.append(c["key"] + ":missing")
            continue
        cp = parse(cf)
        html = cf.read_text(encoding="utf-8")
        picks = re.findall(r'<button type="button" class="pick"', html)
        if len(picks) != 8:
            cat_bad.append(c["key"] + f":picks={len(picks)}")
        for must in (c["gr_url"], c["questions"][0]["gr_url"], c["pool"][0]["gr_url"], "GenRank 원본 ↗"):
            if must not in html:
                cat_bad.append(c["key"] + ":link")
                break
        if "면접 패스" not in cp.visible_text or "패스 발급" not in cp.visible_text or "data-lock-badge" not in html:
            cat_bad.append(c["key"] + ":copy")
    check("18 category pages: 8 picks + category/question/brand GenRank links", not cat_bad, cat_bad[:6])

    # ---- brand pages
    brand_bad = []
    for c in snapshot["categories"]:
        for b in c["pool"]:
            pages = list((DIST / "c" / c["key"]).glob("*/index.html"))
            slug = None
            for f in pages:
                txt = f.read_text(encoding="utf-8")
                if f'data-brand="{f.parent.name}"' in txt and b["gr_url"] in txt and b["name"] in txt:
                    if f'<h1 id="hero-title">{b["name"]}</h1>' in txt or f'<h1 id="hero-title">{b["name"].replace("&", "&amp;")}</h1>' in txt:
                        slug = f.parent.name
                        break
            if slug is None:
                brand_bad.append(f'{c["key"]}/{b["name"]}:not-found')
                continue
            f = DIST / "c" / c["key"] / slug / "index.html"
            bp = parse(f)
            txt = f.read_text(encoding="utf-8")
            vtxt = bp.visible_text
            if f"{b['rank']}위" not in vtxt or f"{b['score']:.1f}점" not in vtxt:
                brand_bad.append(slug + ":rank-score")
            if "AI 6곳 언급 분포" not in vtxt and "AI 6곳" not in vtxt:
                brand_bad.append(slug + ":ai-spread")
            if "최근 4주 점수 추세" not in vtxt:
                brand_bad.append(slug + ":trend4")
            if "면접 패스 발급 — 3턴 훈련 시작" not in vtxt or "심화 50문제+ 연습" not in vtxt:
                brand_bad.append(slug + ":cta")
            if "경쟁사 묶임 지수" not in vtxt or "4주 흐름 성향" not in vtxt or 'id="brand-lock"' not in txt:
                brand_bad.append(slug + ":lock-ssr")
            if 'id="brand-position"' not in txt or "pmsvg" not in txt or "포지션 매트릭스" not in vtxt:
                brand_bad.append(slug + ":position-matrix")
            elif txt.count('class="pm__median"') < 1 and txt.count('class="pm__brand') < 1:
                brand_bad.append(slug + ":position-dots")
            if "GenRank 원본 ↗" not in txt or "challenge-root" not in bp.ids or "drill-view" not in bp.ids:
                brand_bad.append(slug + ":ids")
            if len(re.findall(r'class="brandpill', txt)) < 7:
                brand_bad.append(slug + ":peers")
            if any(bad_t.lower() in bp.h1_text.lower() for bad_t in BANNED_TERMS) and not any(bad_t.lower() in b["name"].lower() for bad_t in BANNED_TERMS):
                brand_bad.append(slug + ":banned-hero")
    check("144 brand pages: SSR facts + 경쟁사 묶임 지수/4주 흐름 + 면접 패스 CTA + 심화 button + peer pills", not brand_bad, brand_bad[:8])

    # ---- sitemap / robots / 404 / payload
    sm = ET.fromstring((DIST / "sitemap.xml").read_text(encoding="utf-8"))
    ns = {"s": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    locs = [e.text for e in sm.findall(".//s:loc", ns)]
    check("sitemap.xml lists 163 unique URLs", len(locs) == 163 and len(set(locs)) == 163, len(locs))
    check("sitemap URLs all start with base_url and end with /", all(u.startswith(base) and u.endswith("/") for u in locs))
    check("robots.txt points to sitemap", "Sitemap: " + base + "sitemap.xml" in (DIST / "robots.txt").read_text(encoding="utf-8"))
    p404 = parse(DIST / "404.html")
    check("404.html: noindex + 18 category links + home link", "noindex" in p404.metas.get("robots", "") and "이 회사는 목록에 없습니다" in p404.visible_text and (DIST / "404.html").read_text(encoding="utf-8").count('class="cat"') == 18)
    check("dist has favicon.svg + assets/styles.css + assets/app.js",
          (DIST / "favicon.svg").exists() and (DIST / "assets" / "styles.css").exists() and (DIST / "assets" / "app.js").exists())
    check("dist has data/snapshot.json + data/company_profiles.json",
          (DIST / "data" / "snapshot.json").exists() and (DIST / "data" / "company_profiles.json").exists())
    check("dist embeds snapshot payload in home page (categories + profiles + 3 v13 discoveries)", bool(hp.payload and len(hp.payload.get("categories", [])) == 4 and len(hp.payload.get("profiles", {})) == 18 and len(hp.payload.get("discoveries", [])) == 3))
    og = DIST / "og" / "home.png"
    check("OG home.png exists 1200×630", og.exists() and png_size(og) == (1200, 630), png_size(og) if og.exists() else None)
    og_bad = [c["key"] for c in snapshot["categories"] if not (DIST / "og" / f"{c['key']}.png").exists() or png_size(DIST / "og" / f"{c['key']}.png") != (1200, 630)]
    check("18 category OG images exist 1200×630", not og_bad, og_bad[:4])


def check_app_and_css() -> None:
    app = (ROOT / "src" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "src" / "styles.css").read_text(encoding="utf-8")
    markers = [
        "buildTurn1", "buildTurn2", "buildTurn3", "biasInfo", "mentionOneLiner", "evidenceCells", "buildDrill",
        "DRILL_TOPICS", "DRILL_MIN_FEEDBACK = 10", "renderDrillQuestion", "renderDrillFeedback",
        "drillAnalysisLines", "drillPredictedQuestions", "challengeUrl", "copyChallenge",
        "renderChallengeBanner", "drawReceiptCard", "savePng", "receipt-card",
        "우리 회사 경쟁사, 어디라고 생각하세요?", "시장 관심도 체크", "실전 질문 답변",
        "1분 답변 핵심 키워드 3개", "경쟁사 차별화 메모", "보완 포인트", "내 면접 준비도",
        "친구에게 도전장 보내기", "면접 패스 PNG 저장",
        # v12 markers: computed rival lock, 1-minute answer builder, mobile bar, ticket pass
        "rivalLockInfo", "lockTypeLabel", "lockAdvice", "lockBadgeText", "serialNo", "momentumText",
        "answerBuilderOptions", "assembleAnswer", "draftSelFor", "buildAnswerBuilder",
        "renderMobileBar", "mobile-next", "mobile-copy-answer", "answer-draft", "answer-builder",
        "경쟁사 묶임 지수", "1분 자기소개 답변 조립기", "면접 패스 · INTERVIEW PASS",
        "비교 집중형", "독립 인지도형", "기록 없음",
        "showCompanyNotFoundPanel", "showSnapshotFailureNotice", "showSnapshotFormatErrorNotice",
        "showStorageDisabledPanel", "showEmptyRivalsBlock", "showLoadingNotice", "showCompanyLoadingPanel",
        "window.__abd = { buildDrill: buildDrill",
        # v13 markers: D-day home bar, streak/visit baseline, milestones .ics, position matrix, discoveries, 8s timeout/offline
        "renderDdayBar", "ddayTarget", "recommendedToday", "deltaBaseline", "streakDays", "touchVisit",
        "VISIT_BASELINE", "dday-quick-date", "btn-dday-review", "btn-dday-ics", "btn-dday-today",
        "buildMilestonesIcs", "addDaysIso", "milestonesDom", "btn-ics-milestones", "result-miles",
        "positionMatrixSvg", "position-matrix-svg", "pm__brand", "pm__median", "momentum_stats",
        "disc-go", "FETCH_TIMEOUT_MS = 8000", "new AbortController()", "snapshot-loading", "notice--offline",
        "offline-banner", "다시 시도", "skel__bar",
        # v13-e markers: E-ink 4-tab shell, serene home, directory, records hub, monochrome PNG
        "initEinkTabs", "showTabview", "renderEinkHome", "renderRecords", "renderDiscoveriesMatrix",
        "focusCompany", "monogramOf", "dirShortOf", "withFocusRecord", "prefixIds", "doneCount",
        "rec-btn-ics", "rec-btn-cheatsheet", "rec-btn-png", "rec-btn-review", "rec-btn-drill",
        "company-search", "topic-pills", "hero-dday", "hero-dday-btn", "dday-quick-date",
        "tabbar__btn", "btn-focus-start", "stat-streak", "stat-done", "stat-wrong",
        "focus-cover", "focus-lock", "focus-trend", "records-print", "#F4F2EC", "#1F1F1D",
    ]
    missing = [m for m in markers if m not in app]
    check("src/app.js contains all v13 markers (D-day bar · milestones .ics · position matrix · discoveries · 8s timeout/offline skeleton)", not missing, missing[:8])
    check("app.js has no misleading '더 자주 추천' copy", ("더 자주 " + "추천") not in app)
    check("app.js has zero banned framing copy", not [b for b in BANNED_FRAMING + BANNED_FRAMING_SUB if b in app], [b for b in BANNED_FRAMING + BANNED_FRAMING_SUB if b in app])
    check("app.js localStorage key stays stable v5 store (+drills +drafts +activity)", "ai-interview-quiz:v5:store" in app and "o.drills" in app and "o.drafts" in app and "store.drafts" in app and "o.activity" in app)
    check("app.js uses AbortController 8s timeout + retry for snapshot fetch (fetchJsonWithTimeout)", "var FETCH_TIMEOUT_MS = 8000" in app and "ctrl.abort()" in app and "code: 'timeout'" in app and "code: 'http'" in app and "function showLoadingNotice" in app)
    css_markers = [".receipt__score", ".biasbars", ".biasbar.is-high", ".challenge {", ".drill {", ".topicbar", ".srcbadge--genrank",
                   ".srcbadge--profile", "body.drill-print", ".asker__avatar", ".rturn", ".evidence", ".tipslist", ".receipt__chips",
                   ".pickcard--ticket", ".receipt--pass", ".receipt__stamp", ".lockcard", ".lockcard__num", ".lockcard__momentum",
                   ".abuilder", ".abchip", ".abchip.is-on", ".abdraft", ".abdraft__sent", ".mobilebar", ".mbdot",
                   ".fact--lock", ".locktype--focus",
                   # v13-e E-ink reader tokens + components
                   "--bg: #f4f2ec", "--card: #fbf9f4", "--tile: #e2e0d8", "--ink: #1f1f1d", "--ink-2: #52514c",
                   "--muted: #66655f", "--line: #d5d2c9", "--accent: #1f1f1d",
                   ".statusbar", ".ehero", ".ehero__dday", ".ehero__sub", ".ehero__date",
                   ".etiles", ".etile", ".etile__num", ".etile__label",
                   ".efocus", ".efocus__cover", ".efocus__name", ".efocus__meta", ".pbar", ".pbar__track", ".pbar__fill", ".pbar__pct", ".efocus__lines", ".efocus__cta",
                   ".tabbar", ".tabbar__btn", ".tabbar__btn.is-active", ".tabbar__btn svg",
                   ".searchbox__input", ".topicpills", ".filterpill", ".company-list", ".company-row", ".monogram", ".company-row__chev",
                   ".disc-pos", ".rec-block", ".rec-actions", ".rec-draft", ".rec-source", "body.records-print",
                   ".discoveries__rail", ".disc-card", ".disc-card__metric", ".disc-card__formula",
                   ".pmsvg", ".pm__axis", ".pm__guide", ".pm__brand", ".pm__median", ".pmcard",
                   ".pick__perf { display: none; }", ".perf { display: none; }"]
    missing_css = [m for m in css_markers if m not in css]
    check("src/styles.css contains all v13-e E-ink tokens/components + legacy drill print rules", not missing_css, missing_css[:8])
    check("styles.css has zero banned framing copy", not [b for b in BANNED_FRAMING + BANNED_FRAMING_SUB if b in css], [b for b in BANNED_FRAMING + BANNED_FRAMING_SUB if b in css])
    check("styles.css uses the v13-e E-ink palette tokens (bg #f4f2ec, card #fbf9f4, tile #e2e0d8, ink #1f1f1d, ink-2 #52514c, muted #66655f, line #d5d2c9, accent #1f1f1d)",
          "--bg: #f4f2ec" in css and "--card: #fbf9f4" in css and "--tile: #e2e0d8" in css and "--ink: #1f1f1d" in css
          and "--ink-2: #52514c" in css and "--muted: #66655f" in css and "--muted-2: #5d5c56" in css
          and "--line: #d5d2c9" in css and "--accent: #1f1f1d" in css and "--accent-soft: #e2e0d8" in css
          and "--mono:" in css)
    check("styles.css removed the old blue/ticket palette (no #2563eb / #1d4ed8 / #c7dbfe / #eaf2fe / #f6f3ec / #1b4332 / #c84b31 left)",
          all(x not in css.lower() for x in ("#2563eb", "#1d4ed8", "#c7dbfe", "#eaf2fe", "#f6f3ec", "#fffefb", "#1b4332", "#c84b31")))
    check("styles.css has zero AI purple/neon accents, zero gradients, zero drop shadows",
          "#7c3aed" not in css.lower() and "#8b5cf6" not in css.lower() and "gradient(" not in css.lower()
          and not re.findall(r"box-shadow:(?!\s*none\b)[^;]+;", css))
    # WCAG AA contrast for v13-e E-ink text colour tokens
    pairs = [("#1f1f1d", "#f4f2ec", "ink on paper canvas"), ("#1f1f1d", "#fbf9f4", "ink on card"), ("#1f1f1d", "#e2e0d8", "ink on tile"),
             ("#1f1f1d", "#eceae3", "ink on panel"), ("#52514c", "#f4f2ec", "ink-2 on canvas"), ("#52514c", "#fbf9f4", "ink-2 on card"),
             ("#52514c", "#e2e0d8", "ink-2 on tile"), ("#52514c", "#eceae3", "ink-2 on panel"),
             ("#66655f", "#f4f2ec", "muted on canvas"), ("#66655f", "#fbf9f4", "muted on card"), ("#66655f", "#eceae3", "muted on panel"),
             ("#5d5c56", "#e2e0d8", "muted-2 on tile"), ("#f4f2ec", "#1f1f1d", "paper text on ink button"),
             ("#f4f2ec", "#2b2b28", "paper text on progress fill")]
    lowc = [(a, b, round(contrast_ratio(a, b), 2)) for a, b, _ in pairs if contrast_ratio(a, b) < 4.5]
    check("WCAG AA (≥4.5:1) for every v13-e E-ink text colour pair (14 pairs)", not lowc, lowc)
    check("mobile media query covers 390×844 touch targets (44/48px) + e-ink tabbar + mobilebar + discoveries",
          "@media (max-width: 599px)" in css and "min-height: 48px" in css and ".mobilebar {" in css
          and ".mbdot" in css and "body.has-mobilebar" in css and ".tabbar {" in css and ".tabbar__btn {" in css
          and ".efocus__cover {" in css and ".company-row {" in css and ".discoveries__rail" in css)
    check("print media query has A4 1-page cheatsheet (result + records-print) and drill feedback print sheet",
          "@page { size: A4 portrait" in css and "#drill-print-sheet" in css and "body.drill-print" in css
          and "body.records-print #rec-print-sheet" in css)


def check_lock_indices() -> None:
    """v12 computed insight: 경쟁사 묶임 지수 (Jaccard 4-week co-mention) + 4주 흐름 성향 honesty & bounds."""
    dist_snap = DIST / "data" / "snapshot.json"
    if not dist_snap.exists():
        check("dist/data/snapshot.json exists for lock index checks", False)
        return
    ds = json.loads(dist_snap.read_text(encoding="utf-8"))
    cats = ds["categories"]
    bad = []
    n_lock = n_none = 0
    pcts = []
    types = Counter()
    moms = Counter()
    for c in cats:
        for b in c["pool"]:
            if not isinstance(b.get("graph_answers"), int) or b["graph_answers"] < 0:
                bad.append(f"{b['name']}:graph_answers")
            ct = b.get("co_top") or {}
            lk = ct.get("lock")
            m = b.get("momentum") or {}
            moms[m.get("label")] += 1
            if lk:
                n_lock += 1
                types[lk.get("type")] += 1
                pcts.append(lk["pct"])
                shared, self_a, rival_a, union = lk["shared"], lk["self"], lk["rival"], lk["union"]
                if union != self_a + rival_a - shared:
                    bad.append(f"{b['name']}:union")
                if not (0 <= shared <= min(self_a, rival_a)):
                    bad.append(f"{b['name']}:bounds")
                expect = round(shared / union * 100.0, 1)
                if abs(lk["pct"] - expect) > 0.05:
                    bad.append(f"{b['name']}:pct {lk['pct']} != {expect}")
                if not (0.0 <= lk["pct"] <= 100.0):
                    bad.append(f"{b['name']}:range {lk['pct']}")
                if (lk["type"] == "focus") != (lk["pct"] >= 50.0):
                    bad.append(f"{b['name']}:type")
                if lk.get("median") is None or lk.get("rank") is None or lk.get("n") != (c.get("lock_stats") or {}).get("n"):
                    bad.append(f"{b['name']}:stats")
                if b.get("lock_type") != lk["type"]:
                    bad.append(f"{b['name']}:lock_type")
            else:
                n_none += 1
                if ct.get("name") or b.get("lock_type") != "none":
                    bad.append(f"{b['name']}:none-mismatch")
            if m.get("label") not in ("안정형", "급상승형", "변동형", "기록 없음"):
                bad.append(f"{b['name']}:momentum-label")
    check("v12 rival-lock derivation: 141 brands with lock, 3 without co_top marked 기록 없음, 0 out-of-range or >100%",
          n_lock == 141 and n_none == 3 and not bad and max(pcts) <= 100.0 and min(pcts) >= 0.0, [n_lock, n_none, max(pcts), bad[:4]])
    # exact SK하이닉스 example: 39 ÷ (50 + 52 − 39) = 39 / 63 = 61.9%
    sk = next((b for c in cats if c["key"] == "orgs-companies" for b in c["pool"] if b["name"] == "SK하이닉스"), None)
    lk = ((sk or {}).get("co_top") or {}).get("lock") or {}
    check("SK하이닉스 lock = 61.9% (39 ÷ (50 + 52 − 39) = 63답변 중 39) · 비교 집중형 · 중앙값 57.9% 대비 +4.0%p · 안정형 +3.4%",
          lk.get("pct") == 61.9 and lk.get("shared") == 39 and lk.get("self") == 50 and lk.get("rival") == 52
          and lk.get("union") == 63 and lk.get("type") == "focus" and lk.get("median") == 57.9
          and lk.get("delta") == 4.0 and (sk.get("momentum") or {}).get("label") == "안정형"
          and (sk.get("momentum") or {}).get("change_pct") == 3.4,
          [lk, (sk or {}).get("momentum")])
    # the rejected one-week denominator must never be stored as lock
    check("lock never divides 4-week edge answers by one-week mentions_total (no >100% ratio)",
          all(isinstance(lk.get("pct"), (int, float)) and lk["pct"] <= 100.0 for c in cats for b in c["pool"]
              if (lk := ((b.get("co_top") or {}).get("lock")))))
    check("lock type distribution: 비교 집중형 77 / 독립 인지도형 64 / 기록 없음 3 + momentum 안정형 75 · 급상승형 35 · 변동형 34",
          types.get("focus") == 77 and types.get("broad") == 64 and n_none == 3
          and moms.get("안정형") == 75 and moms.get("급상승형") == 35 and moms.get("변동형") == 34, [dict(types), dict(moms)])
    check("every category carries lock_stats median/n/window (18)",
          all((c.get("lock_stats") or {}).get("median") is not None and (c.get("lock_stats") or {}).get("n", 0) >= 6 for c in cats)
          and sum(1 for c in cats if c.get("lock_stats")) == 18)

    # ---- v13: cross-brand discoveries (deterministic over ALL 144 brands) + momentum_stats
    check("every category carries momentum_stats range_median/range_max (18)",
          all((c.get("momentum_stats") or {}).get("range_median") is not None and (c.get("momentum_stats") or {}).get("range_max", 0) > 0 for c in cats)
          and sum(1 for c in cats if c.get("momentum_stats")) == 18)
    discs = ds.get("discoveries") or []
    check("dist snapshot carries exactly 3 v13 discoveries (rival_lock / standalone / momentum)",
          len(discs) == 3 and [d.get("id") for d in discs] == ["rival_lock", "standalone", "momentum"], [d.get("id") for d in discs])
    if len(discs) == 3:
        # recompute independently from all 144 brands to prove the published numbers are the real argmax/argmin
        rows = []
        for c in cats:
            for b in c["pool"]:
                lk = (b.get("co_top") or {}).get("lock")
                m = b.get("momentum") or {}
                rows.append({"cat": c, "brand": b, "lk": lk, "m": m})
        top3 = [r for r in rows if r["lk"] and r["brand"]["rank"] <= 3]
        exp_tight = max(top3, key=lambda r: (r["lk"]["delta"], -r["brand"]["rank"], r["brand"]["name"]))
        exp_alone = min(top3, key=lambda r: (r["lk"]["delta"], r["brand"]["rank"], r["brand"]["name"]))
        moving = [r for r in rows if r["m"].get("change_pct") is not None]
        exp_swing = max(moving, key=lambda r: (abs(r["m"]["change_pct"]), -r["brand"]["rank"], r["brand"]["name"]))
        d1, d2, d3 = discs
        check("v13 discovery #1 recomputed: 치지직 (software-entertainment-live 1위) lock 82.5% = 80 ÷ 97 (94 + 83 − 80) · median 39.4% · +43.1%p · rival SOOP",
              exp_tight["brand"]["name"] == "치지직" and d1["brand_name"] == "치지직" and d1["cat_key"] == "software-entertainment-live"
              and d1["pct"] == 82.5 and d1["median"] == 39.4 and d1["delta"] == 43.1
              and d1["shared"] == 80 and d1["self"] == 94 and d1["rival_answers"] == 83 and d1["union"] == 97
              and d1["rival"] == "SOOP" and d1["gr_url"] == exp_tight["brand"]["gr_url"], d1)
        check("v13 discovery #2 recomputed: 애니타임 피트니스 (services-fitness-gyms 3위) lock 28.7% = 27 ÷ 94 (39 + 82 − 27) · median 47.6% · -18.9%p · rival 스포애니",
              exp_alone["brand"]["name"] == "애니타임 피트니스" and d2["brand_name"] == "애니타임 피트니스" and d2["cat_key"] == "services-fitness-gyms"
              and d2["pct"] == 28.7 and d2["median"] == 47.6 and d2["delta"] == -18.9
              and d2["shared"] == 27 and d2["self"] == 39 and d2["rival_answers"] == 82 and d2["union"] == 94
              and d2["rival"] == "스포애니" and d2["gr_url"] == exp_alone["brand"]["gr_url"], d2)
        cmp = d3.get("compare") or {}
        check("v13 discovery #3 recomputed: Microsoft Copilot (Microsoft 365용) +571.0% (9.1 → 61.0, 4측정주) · 변동폭 152.7% vs 같은 주제 ChatGPT +4.5% · 변동폭 4.5%",
              exp_swing["brand"]["name"] == "Microsoft Copilot (Microsoft 365용)"
              and d3["brand_name"] == "Microsoft Copilot (Microsoft 365용)" and d3["cat_key"] == "software-ai-assistants"
              and d3["change_pct"] == 571.0 and d3["range_pct"] == 152.7 and d3["points"] == 4
              and d3["first_score"] == 9.1 and d3["last_score"] == 61.0 and d3["label"] == "급상승형"
              and cmp.get("brand_name") == "ChatGPT" and cmp.get("change_pct") == 4.5 and cmp.get("range_pct") == 4.5
              and cmp.get("label") == "안정형", d3)
        # every discovery card in home HTML matches exact formula strings
        hp_txt = (DIST / "index.html").read_text(encoding="utf-8")
        check("v13 home HTML renders exact formulas: 80 ÷ 97 (94 + 83 − 80) · 27 ÷ 94 (39 + 82 − 27) · (61.0 − 9.1) ÷ 9.1 = +571.0%",
              "함께 언급 80 ÷ 합집합 97 (94 + 83 − 80) = 82.5%" in hp_txt
              and "함께 언급 27 ÷ 합집합 94 (39 + 82 − 27) = 28.7%" in hp_txt
              and "(61.0 − 9.1) ÷ 9.1 = +571.0%" in hp_txt
              and "변동폭 (최대−최소)÷평균 = 152.7%" in hp_txt)


def check_readme_and_assets() -> None:
    if not README.exists():
        check("README.md exists", False)
        return
    rd = README.read_text(encoding="utf-8")
    head = "\n".join(rd.splitlines()[:90])
    check("README title/top describes v13-e E-ink reader ultra-simple UI + D-day + 발견 + 포지션 매트릭스 + 1분 답변 조립기 + 경쟁사 묶임 지수",
          "v13-e" in head and "E-ink" in head and "면접 패스" in head and "D-day" in head
          and "포지션 매트릭스" in head and "발견" in head and "1분 답변 조립기" in head and "경쟁사 묶임 지수" in head)
    check("README explains the E-ink design rationale (reference photo proportions · warm monochrome tokens · zero blue/gradient/shadow · no brand assets copied)",
          "E-ink" in rd and "전자책" in rd and "#f4f2ec" in rd.lower() and "#e2e0d8" in rd.lower()
          and "#1f1f1d" in rd.lower() and "#d5d2c9" in rd.lower() and "그림자" in rd and "그라데이션" in rd and "로고" in rd)
    check("README documents the 4-tab IA 홈 · 회사 · 발견 · 내 기록 + one-screen home",
          all(x in rd for x in ("홈 · 회사 · 발견 · 내 기록", "tabbar", "144개", "지금 준비 중인 회사", "내 기록", "4탭")))
    check("README lists all 9 verified GenRank API v2 paths", all(p in rd for p in EXPECTED_API_PATHS),
          [p for p in EXPECTED_API_PATHS if p not in rd])
    check("README documents v13 discovery numbers (치지직 82.5% +43.1%p · 애니타임 28.7% -18.9%p · Copilot +571.0% vs ChatGPT +4.5%)",
          "82.5%" in rd and "+43.1%p" in rd and "치지직" in rd and "SOOP" in rd
          and "28.7%" in rd and "-18.9%p" in rd and "애니타임 피트니스" in rd
          and "+571.0%" in rd and "152.7%" in rd and "Microsoft Copilot" in rd)
    check("README has error/empty-state handler table (10 functions incl. v13 offline banner + skeleton)",
          all(fn in rd for fn in ("showLoadingNotice", "showCompanyLoadingPanel", "showCompanyNotFoundPanel",
                                  "showSnapshotFailureNotice", "showSnapshotFormatErrorNotice",
                                  "showStorageDisabledPanel", "showEmptyRivalsBlock")))
    check("README embeds verbatim src/app.js 8s timeout + AbortController + HTTP error + retry + skeleton/offline handler code",
          "function fetchJsonWithTimeout(" in rd and "var FETCH_TIMEOUT_MS = 8000" in rd
          and "new AbortController()" in rd and "ctrl.abort()" in rd and "code: 'http'" in rd
          and "function showLoadingNotice(" in rd and "snapshot-loading" in rd and "skel__bar" in rd
          and "function showSnapshotFailureNotice(" in rd and "notice--offline" in rd
          and "다시 시도" in rd and "function showStorageDisabledPanel(" in rd and "statepanel--error" in rd)
    check("README embeds verbatim v13-e mobile @media (max-width: 599px) CSS (tabbar home · focus cover · company rows · 48px targets · mobilebar)",
          "@media (max-width: 599px)" in rd and ".mobilebar {" in rd and "min-height: 48px" in rd
          and "body.has-mobilebar" in rd and ".abchip" in rd and ".tabbar {" in rd and ".tabbar__btn.is-active::before" in rd
          and ".efocus__cover {" in rd and ".company-row {" in rd and "body[data-page=\"index\"] .wrap.ewrap" in rd)
    check("README embeds verbatim rival_lock_pct (Jaccard) + v13 outlier/discovery computation code (honest bounds)",
          "union = self_a + rival_a - shared" in rd and "shared / union * 100.0" in rd
          and "def compute_discoveries(" in rd and "mentions_total" in rd and "100%" in rd and "change >= 20.0" in rd)
    check("README documents 심화 50문제+ → 최종 모의면접 피드백 (GenRank 실측/공개 정보 기반 badges, 10문항 min, localStorage resume)",
          "심화 50문제+" in rd and "최종 모의면접 피드백" in rd and "10문항" in rd and "공개 정보 기반" in rd)
    check("README documents ?challenge= duel link and v13 clean 면접 패스 PNG 1080×1350",
          "?challenge=" in rd and "1080×1350" in rd and "면접 준비도" in rd)
    check("README embeds v13-e E-ink screenshots (home mobile/desktop, companies, discoveries, records, result, quiz, answer-builder, card, error/loading, returning)",
          all(("docs/screenshots/" + n) in rd for n in (
              "v13e-home-desktop.png", "v13e-home-mobile.png", "v13e-companies-mobile.png", "v13e-discoveries-mobile.png",
              "v13e-records-mobile.png", "v13e-result-desktop.png", "v13e-result-mobile.png", "v13e-quiz-desktop.png",
              "v13e-answer-builder-mobile.png", "v13e-card-1080x1350.png", "v13e-error-state.png",
              "v13e-loading-state.png", "v13e-home-mobile-returning.png")))
    check("README mentions real .ics samples (downloads/v13e-sample-review.ics + v13e-sample-milestones.ics)",
          "v13e-sample-review.ics" in rd and "v13e-sample-milestones.ics" in rd)
    check("README does not advertise blog.naver.com or '더 자주 추천' or banned framing",
          "blog.naver.com" not in rd and ("더 자주 " + "추천") not in rd
          and not [b for b in BANNED_FRAMING + BANNED_FRAMING_SUB if b in rd],
          [b for b in BANNED_FRAMING + BANNED_FRAMING_SUB if b in rd])

    # docs screenshots
    miss = [n for n in V13_DOCS_SCREENSHOTS if not (ROOT / "docs" / "screenshots" / n).exists()]
    check("docs/screenshots has all v13-e screenshots", not miss, miss)
    # downloads (workspace-only delivery folder — not committed to git, so absent in CI)
    if DOWNLOADS.is_dir():
        dl_bad = []
        for name, dim in V13_DOWNLOADS.items():
            f = DOWNLOADS / name
            if not f.exists():
                dl_bad.append(name + ":missing")
            elif png_size(f) != dim:
                dl_bad.append(f"{name}:{png_size(f)}!={dim}")
        check("downloads/v13e-*.png exist with exact dimensions (incl. 면접 패스 1080×1350)", not dl_bad, dl_bad)
        ics_path = DOWNLOADS / "v13e-sample-review.ics"
        if ics_path.exists():
            raw = ics_path.read_bytes()
            txt = raw.decode("utf-8")
            unfolded = txt.replace("\r\n ", "").replace("\r\n\t", "")
            long_lines = [len(l) for l in raw.split(b"\r\n") if len(l) > 75]
            check("v13e-sample-review.ics: valid RFC 5545 single-event calendar (CRLF, folded ≤75 octets)",
                  b"\r\n" in raw and not long_lines and txt.startswith("BEGIN:VCALENDAR") and "END:VCALENDAR" in txt
                  and txt.count("BEGIN:VEVENT") == 1, long_lines[:3])
            check("v13e-sample-review.ics: [면접 패스] SK하이닉스 3분 훈련 + 경쟁사 묶임 지수 + 1분 답변 초안 + 출처 GenRank.com",
                  "SUMMARY:[면접 패스] SK하이닉스 3분 훈련" in unfolded and "경쟁사 묶임 지수: 61.9%" in unfolded
                  and "1분 답변 초안:" in unfolded and "1턴 경쟁사(동반 언급)" in unfolded
                  and "39건" in unfolded and "출처: GenRank.com" in unfolded
                  and "DTSTART:" in unfolded and "DTEND:" in unfolded and "URL:" in unfolded)
        else:
            check("downloads/v13e-sample-review.ics exists", False)
        mics = DOWNLOADS / "v13e-sample-milestones.ics"
        if mics.exists():
            raw = mics.read_bytes()
            txt = raw.decode("utf-8")
            unfolded = txt.replace("\r\n ", "").replace("\r\n\t", "")
            long_lines = [len(l) for l in raw.split(b"\r\n") if len(l) > 75]
            check("v13e-sample-milestones.ics: RFC 5545 multi-event calendar with 4 VEVENTs (D-7 · D-3 · D-1 · 당일), CRLF folded ≤75 octets",
                  b"\r\n" in raw and not long_lines and txt.startswith("BEGIN:VCALENDAR")
                  and txt.count("BEGIN:VEVENT") == 4 and txt.count("END:VEVENT") == 4
                  and "PRODID:-//Interview Pass v13//KO" in unfolded, long_lines[:3])
            check("v13e-sample-milestones.ics: D-7 경쟁사 차별화 · D-3 1분 답변 조립기 다듬기 · D-1 심화 50문제+ 취약 복습 · 당일 A4 1장 치트시트",
                  "SUMMARY:[면접 패스] D-7 경쟁사 차별화 — SK하이닉스" in unfolded
                  and "SUMMARY:[면접 패스] D-3 1분 답변 조립기 다듬기 — SK하이닉스" in unfolded
                  and "SUMMARY:[면접 패스] D-1 심화 50문제+ 취약 복습 — SK하이닉스" in unfolded
                  and "SUMMARY:[면접 패스] 당일 A4 1장 치트시트 — SK하이닉스" in unfolded
                  and "DTSTART:" in unfolded and "출처: GenRank.com" in unfolded and "URL:" in unfolded)
        else:
            check("downloads/v13e-sample-milestones.ics exists", False)
    else:
        check("downloads/v13e-*.png + v13e-sample-review.ics + v13e-sample-milestones.ics: skipped outside workspace (CI checkout has no downloads/)", True)


def print_report() -> int:
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    failed = [(n, d) for n, ok, d in results if not ok]
    print(f"\n=== verify_site v13-e: {passed}/{total} checks passed ===")
    if failed:
        print("FAILED:")
        for n, d in failed:
            print(f"  - {n}  -> {d}")
    return 0 if not failed else 1


def main() -> int:
    snapshot = json.loads(SNAP_PATH.read_text(encoding="utf-8"))
    profiles_data = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    check_secrets()
    check_data(snapshot, profiles_data)
    check_lock_indices()
    check_pages(snapshot, config)
    check_app_and_css()
    check_readme_and_assets()
    return print_report()


if __name__ == "__main__":
    sys.exit(main())
