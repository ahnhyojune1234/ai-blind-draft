#!/usr/bin/env python3
"""Lightweight checks for the 「AI 면접 퀴즈」 v5 build (면접 전날, 우리 회사 30초 퀴즈).

    python3 scripts/verify_site.py

Checks (exit code 1 if anything fails):
  * no API key prefix / no GENRANK_API_KEY value in any dist or repo file
  * data/snapshot.json is valid and complete (real GenRank values, 18 categories)
  * src/company_profiles.json is valid (18 profiles, 4 choices each, real co_top rival)
  * every static category page exists with unique title, description, og:*, canonical, JSON-LD
  * 출처: GenRank.com + 측정 주 + methodology version on every page
  * homepage featured picker: 6 기업 + 12 AI·테크 companies, zero tobacco brands
  * every category page has 8 SSR pick buttons + GenRank.com category/question/8-brand links
  * all internal relative links and assets resolve inside dist/
  * zero "더 자주 추천" copy, zero blog.naver.com on visible result cards
  * OG PNGs are 1200x630, sitemap + robots are consistent, 404 falls back
  * workflow template, README and v4 screenshots exist
  * v5: home/category cards expose GenRank 원본 ↗ links, prep-hub placeholder on every page,
    v5 app.js features (data insight, localStorage 준비함/복습, loading/error states, no new API calls),
    README documents every /api/v2/... path called by scripts/build_data.py + v5 features
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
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

FORBIDDEN_PREFIX = "gr" + "k_"          # built at runtime so this file never contains the literal
EXPECTED_CATEGORIES = 18

EXPECTED_COMPANY_PICKS = ["SK하이닉스", "애플", "Samsung Electronics", "엔비디아", "아마존", "알파벳"]
EXPECTED_TECH_PICKS = [
    "ChatGPT", "Google Gemini", "Claude", "Perplexity AI",
    "SK텔레콤", "KT", "LG유플러스",
    "카카오뱅크", "토스뱅크", "KB국민은행", "신한은행", "하나은행",
]
EXPECTED_SECTORS = [
    "반도체 · 메모리", "스마트폰 · 소프트웨어", "종합 전자 · 반도체", "반도체 · AI GPU", "클라우드 · 커머스", "인터넷 · AI",
    "AI 챗봇 · 대화형 AI", "AI 챗봇 · 구글", "AI 챗봇 · 안전성", "AI 검색 · 답변 엔진",
    "이동통신 · AI", "이동통신 · 유선 인터넷", "이동통신 · 생활 서비스",
    "인터넷 전문은행", "인터넷 전문은행", "시중은행 · 금융", "시중은행 · 금융", "시중은행 · 금융",
]
BANNED_TERMS = ("필립모리스", "kt&g", "bat", "담배")
V3_REMNANTS = ("AI 블라인드 드래프트", "코인 6개", "3곳을 골라 주세요", "면접 전날 3줄 암기카드", "암기카드 이미지 저장")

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
        self._in_title = False
        self._in_h1 = False
        self._in_script: dict | None = None

    def handle_starttag(self, tag, attrs):
        d = {k.lower(): (v or "") for k, v in attrs}
        self.tags[tag] += 1
        if tag == "meta":
            key = d.get("name") or d.get("property") or d.get("charset") or ""
            self.metas[key.lower()] = d.get("content", d.get("charset", ""))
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

    def handle_endtag(self, tag):
        if tag == "title":
            self._in_title = False
        elif tag == "h1":
            self._in_h1 = False
        elif tag == "script" and self._in_script is not None:
            self.scripts.append(self._in_script)
            self._in_script = None

    def handle_data(self, data):
        if self._in_title:
            self.titles.append(data)
        if self._in_h1:
            self.h1.append(data)
        if self._in_script is not None:
            self._in_script["body"] += data
        else:
            self.text.append(data)

    @property
    def title(self) -> str:
        return "".join(self.titles).strip()

    @property
    def h1_text(self) -> str:
        return re.sub(r"\s+", " ", "".join(self.h1)).strip()

    @property
    def visible_text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self.text))


def parse(path: Path) -> PageParser:
    p = PageParser()
    p.feed(path.read_text(encoding="utf-8"))
    p.close()
    return p


def text_files() -> list[Path]:
    skip_dirs = {".git", "node_modules", "__pycache__", ".venv", "venv", ".pytest_cache"}
    skip_globs = ("*.png", "*.jpg", "*.jpeg", "*.gif", "*.webp", "*.woff", "*.woff2", "*.ttf", "*.otf", "*.pdf", "*.zip")
    out = []
    for base in (DIST, ROOT / "scripts", ROOT / "src", ROOT / "data"):
        if not base.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(base):
            dirnames[:] = [d for d in dirnames if d not in skip_dirs and not d.startswith(".")]
            for fn in filenames:
                fp = Path(dirpath) / fn
                if any(fp.match(g) for g in skip_globs):
                    continue
                try:
                    if fp.stat().st_size > 5_000_000:
                        continue
                except OSError:
                    continue
                out.append(fp)
    for fp in (ROOT / "README.md", ROOT / ".gitignore", ROOT / "requirements.txt", ROOT / "site.config.json"):
        if fp.exists():
            out.append(fp)
    return sorted(set(out))


def png_size(path: Path) -> tuple[int, int] | None:
    try:
        with open(path, "rb") as f:
            sig = f.read(24)
        if sig[:8] != b"\x89PNG\r\n\x1a\n":
            return None
        w, h = struct.unpack(">II", sig[16:24])
        return w, h
    except Exception:
        return None


def _rel_lum(hex_color: str) -> float:
    h = hex_color.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))

    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4

    return 0.2126 * lin(r) + 0.7152 * lin(g) + 0.0722 * lin(b)


def contrast_ratio(a: str, b: str) -> float:
    la, lb = _rel_lum(a), _rel_lum(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


def is_external(href: str) -> bool:
    h = href.strip()
    return (h.startswith(("http://", "https://", "//", "mailto:", "tel:", "prompt:", "data:", "javascript:"))
            or h == "" or h.startswith("#"))


def resolve_internal(page_path: Path, href: str) -> Path | None:
    raw = href.split("#", 1)[0].split("?", 1)[0]
    if not raw:
        return page_path
    raw = unquote(raw)
    target = (page_path.parent / raw).resolve()
    try:
        target.relative_to(DIST.resolve())
    except ValueError:
        return None
    if raw.endswith("/") or target.is_dir():
        target = target / "index.html"
    return target


def parse_picks(block: str) -> list[dict]:
    out = []
    for m in re.finditer(r'<button[^>]*class="pick"[^>]*>(.*?)</button>', block, re.S):
        btn = m.group(0)
        body = m.group(1)
        cid = re.search(r'data-company-id="([^"]*)"', btn)
        cat = re.search(r'data-category="([^"]*)"', btn)
        name = re.search(r'<span class="pick__name">([^<]+)</span>', body)
        sector = re.search(r'<span class="pick__sector">([^<]+)</span>', body)
        go = re.search(r'<span class="pick__go">([^<]+)</span>', body)
        out.append({
            "id": cid.group(1) if cid else "",
            "cat": cat.group(1) if cat else "",
            "name": name.group(1) if name else "",
            "sector": sector.group(1) if sector else "",
            "go": go.group(1) if go else "",
        })
    return out


def parse_pick_exts(block: str) -> list[dict]:
    """v5: <a class="pick__ext" href="..." target="_blank" rel="noopener">GenRank 원본 ↗</a>"""
    out = []
    for m in re.finditer(r'<a\b[^>]*class="pick__ext"[^>]*>([^<]*)</a>', block):
        tag = m.group(0)
        href = re.search(r'href="([^"]*)"', tag)
        target = re.search(r'target="([^"]*)"', tag)
        rel = re.search(r'rel="([^"]*)"', tag)
        out.append({
            "href": href.group(1) if href else "",
            "target": target.group(1) if target else "",
            "rel": rel.group(1) if rel else "",
            "text": m.group(1).strip(),
        })
    return out


def panel_slice(html_text: str, start_marker: str, end_marker: str) -> str:
    i = html_text.find(start_marker)
    if i == -1:
        return ""
    j = html_text.find(end_marker, i + len(start_marker))
    return html_text[i:j if j != -1 else len(html_text)]


def main() -> int:
    # ------------------------------------------------------------------ secrets
    key_val = os.environ.get("GENRANK_API_KEY", "").strip()
    files = text_files()
    hits = []
    for fp in files:
        try:
            txt = fp.read_text(encoding="utf-8", errors="ignore")
        except Exception:
            continue
        if FORBIDDEN_PREFIX in txt:
            hits.append(f"{fp.relative_to(ROOT)} (key prefix)")
        if key_val and len(key_val) > 8 and key_val in txt:
            hits.append(f"{fp.relative_to(ROOT)} (GENRANK_API_KEY value)")
    check(f"no API key prefix or key value in {len(files)} scanned text files", not hits, hits)

    bd = (ROOT / "scripts" / "build_data.py").read_text(encoding="utf-8")
    check("build_data.py reads GENRANK_API_KEY from environment only",
          'os.environ.get("GENRANK_API_KEY"' in bd and "Bearer " in bd and not re.search(r"Bearer\s+[A-Za-z0-9]{12,}", bd))

    # ------------------------------------------------------------------ config
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    base = config["base_url"]
    check("base_url is the GitHub Pages project URL", base == "https://ahnhyojune1234.github.io/ai-blind-draft/", base)
    check("repo_url points at ahnhyojune1234/ai-blind-draft", config.get("repo_url") == "https://github.com/ahnhyojune1234/ai-blind-draft", config.get("repo_url"))
    check("site_name is AI 면접 퀴즈", config.get("site_name") == "AI 면접 퀴즈", config.get("site_name"))

    # ------------------------------------------------------------------ snapshot
    try:
        snap = json.loads(SNAP_PATH.read_text(encoding="utf-8"))
    except Exception as e:
        check("data/snapshot.json is valid JSON", False, e)
        print_report()
        return 1
    check("data/snapshot.json is valid JSON", True)
    ws = snap.get("week_start", "")
    mv = snap.get("methodology_version", "")
    try:
        d = dt.date.fromisoformat(ws)
        sunday = d.weekday() == 6
        iso = (d + dt.timedelta(days=1)).isocalendar()
        edition_ok = snap.get("edition") == f"{iso.year}-{iso.week:02d}"
    except Exception:
        sunday = edition_ok = False
    check("snapshot has week_start on a Sunday (KST week start)", sunday, ws)
    check("snapshot edition label matches ISO week", edition_ok, snap.get("edition"))
    check("snapshot carries methodology_version", bool(mv), mv)
    check("snapshot has 6 AI panel surfaces", len(snap.get("panel", [])) == 6, len(snap.get("panel", [])))
    cats = snap.get("categories", [])
    cats_by_key = {c["key"]: c for c in cats}
    check(f"snapshot has {EXPECTED_CATEGORIES} categories", len(cats) == EXPECTED_CATEGORIES, len(cats))
    themes = {t["id"] for t in snap.get("themes", [])}
    keys = [c["key"] for c in cats]
    check("category keys unique and themes valid", len(set(keys)) == len(keys) and all(c.get("theme") in themes for c in cats))

    snap_problems = []
    for c in cats:
        k = c["key"]
        pool = c.get("pool", [])
        if len(pool) != 8:
            snap_problems.append(f"{k}: pool {len(pool)}")
            continue
        if [b["rank"] for b in pool] != list(range(1, 9)):
            snap_problems.append(f"{k}: ranks not 1..8")
        if len({b["id"] for b in pool}) != 8:
            snap_problems.append(f"{k}: duplicate ids")
        for b in pool:
            if not (isinstance(b.get("score"), (int, float)) and b["score"] > 0):
                snap_problems.append(f"{k}/{b.get('name')}: bad score")
            hist = b.get("history", [])
            if len(hist) != 5:
                snap_problems.append(f"{k}/{b['name']}: history {len(hist)}")
            elif hist[-1].get("rank") != b["rank"] or abs((hist[-1].get("score") or 0) - b["score"]) > 0.01:
                snap_problems.append(f"{k}/{b['name']}: history tail mismatch")
            if len(b.get("surfaces", [])) != 6:
                snap_problems.append(f"{k}/{b['name']}: surfaces != 6")
            if not str(b.get("gr_url", "")).startswith("https://www.genrank.com/ko-kr/e/"):
                snap_problems.append(f"{k}/{b['name']}: bad entity url")
        if c.get("week_start") != ws:
            snap_problems.append(f"{k}: week_start differs")
        if not str(c.get("gr_url", "")).startswith("https://www.genrank.com/ko-kr/c/" + k):
            snap_problems.append(f"{k}: bad category url")
        if not c.get("questions") or not str(c["questions"][0].get("gr_url", "")).startswith("https://www.genrank.com/ko-kr/q/"):
            snap_problems.append(f"{k}: missing question link")
        if len(c.get("surfaces", [])) != 6:
            snap_problems.append(f"{k}: category surfaces != 6")
        for need in ("name", "tagline", "ranked_total", "methodology_version"):
            if not c.get(need):
                snap_problems.append(f"{k}: missing {need}")
    check("every category has 8 ranked brands, 5-week history, 6 surfaces, GenRank links", not snap_problems, snap_problems[:6])

    # dist == src data
    dist_snap = DIST / "data" / "snapshot.json"
    same = dist_snap.exists() and hashlib.sha256(dist_snap.read_bytes()).hexdigest() == hashlib.sha256(SNAP_PATH.read_bytes()).hexdigest()
    check("dist/data/snapshot.json matches data/snapshot.json", same)
    dist_prof = DIST / "data" / "company_profiles.json"
    same_prof = dist_prof.exists() and hashlib.sha256(dist_prof.read_bytes()).hexdigest() == hashlib.sha256(PROFILES_PATH.read_bytes()).hexdigest()
    check("dist/data/company_profiles.json matches src/company_profiles.json", same_prof)

    # ------------------------------------------------------------------ profiles
    try:
        prof_data = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    except Exception as e:
        check("src/company_profiles.json is valid JSON", False, e)
        print_report()
        return 1
    check("src/company_profiles.json is valid JSON", True)
    check("profiles schema is ai-interview-quiz/company-profiles/v1",
          prof_data.get("schema") == "ai-interview-quiz/company-profiles/v1", prof_data.get("schema"))
    profiles = prof_data.get("profiles", {})
    tabs_data = prof_data.get("tabs", {})
    prof_issues = []
    if len(profiles) != 18:
        prof_issues.append(f"expected 18 profiles, got {len(profiles)}")
    if tabs_data.get("company", {}).get("ids", []) is None or len(tabs_data.get("company", {}).get("ids", [])) != 6:
        prof_issues.append("company tab must list 6 ids")
    if len(tabs_data.get("tech", {}).get("ids", [])) != 12:
        prof_issues.append("tech tab must list 12 ids")
    all_ids = tabs_data.get("company", {}).get("ids", []) + tabs_data.get("tech", {}).get("ids", [])
    if len(all_ids) != 18 or set(all_ids) != set(profiles.keys()):
        prof_issues.append("tab ids must match the 18 profiles exactly")
    for pid, p in profiles.items():
        cat = cats_by_key.get(p.get("category"))
        if not cat:
            prof_issues.append(f"{pid}: unknown category")
            continue
        brand = next((b for b in cat["pool"] if b["name"] == p.get("name")), None)
        if not brand:
            prof_issues.append(f"{pid}: name {p.get('name')} not in pool")
            continue
        if any(t in p["name"].lower() for t in BANNED_TERMS):
            prof_issues.append(f"{pid}: banned name")
        if not p.get("sector") or not p.get("summary") or not p.get("keywords"):
            prof_issues.append(f"{pid}: missing sector/summary/keywords")
        for qk in ("q1", "q4"):
            q = p.get(qk, {})
            if len(q.get("choices", [])) != 4 or len(set(q.get("choices", []))) != 4:
                prof_issues.append(f"{pid}/{qk}: needs 4 distinct choices")
            if not isinstance(q.get("answer"), int) or not (0 <= q["answer"] < 4):
                prof_issues.append(f"{pid}/{qk}: bad answer index")
            if not q.get("question") or not q.get("explain"):
                prof_issues.append(f"{pid}/{qk}: missing question/explain")
        ct = brand.get("co_top") or {}
        if p.get("q4", {}).get("rival") != ct.get("name"):
            prof_issues.append(f"{pid}: q4 rival {p.get('q4', {}).get('rival')!r} != co_top {ct.get('name')!r}")
        if "{rival}" not in p.get("q4", {}).get("question", ""):
            prof_issues.append(f"{pid}: q4 question missing {{rival}}")
        blob = json.dumps(p, ensure_ascii=False)
        if "더 자주 추천" in blob or "blog.naver.com" in blob:
            prof_issues.append(f"{pid}: forbidden copy/domain")
    check("18 curated profiles: 6 기업 + 12 AI·테크, 4 choices each, real co_top rival, clean copy",
          not prof_issues, prof_issues[:6])
    check("every profile's q4 rival matches the snapshot co_top for that brand",
          all(p.get("q4", {}).get("rival") == ((next((b for b in cats_by_key[p["category"]]["pool"] if b["name"] == p["name"]), {}) or {}).get("co_top") or {}).get("name")
              for p in profiles.values()))

    # ------------------------------------------------------------------ pages
    index_path = DIST / "index.html"
    check("dist/index.html exists", index_path.exists())
    if not index_path.exists():
        print_report()
        return 1
    idx = parse(index_path)
    idx_html = index_path.read_text(encoding="utf-8")
    all_titles: list[str] = []

    def common_page_checks(label: str, path: Path, page: PageParser, expect_cat: dict | None) -> None:
        vt = page.visible_text
        pretty_title = page.title
        all_titles.append(pretty_title)
        check(f"{label}: non-empty unique-ready <title>", len(pretty_title) >= 10, pretty_title)
        desc = page.metas.get("description", "")
        check(f"{label}: meta description present", 40 <= len(desc) <= 400, len(desc))
        check(f"{label}: no noindex meta", "noindex" not in page.metas.get("robots", ""), page.metas.get("robots"))
        check(f"{label}: canonical link present", any(l.get("rel") == "canonical" and l.get("href") for l in page.links))
        check(f"{label}: og:title/og:description/og:image/og:url present",
              all(page.metas.get(k) for k in ("og:title", "og:description", "og:image", "og:url", "og:type")))
        check(f"{label}: twitter card present", page.metas.get("twitter:card") == "summary_large_image")
        check(f"{label}: stylesheet + app.js referenced",
              any(l.get("rel") == "stylesheet" and l.get("href", "").endswith("assets/styles.css") for l in page.links)
              and any(s["attrs"].get("src", "").endswith("assets/app.js") for s in page.scripts))
        ld_ok = False
        ld_types = []
        for s in page.scripts:
            if s["attrs"].get("type") == "application/ld+json":
                try:
                    data = json.loads(s["body"])
                    graph = data.get("@graph", [data])
                    ld_types += [n.get("@type") for n in graph]
                    ld_ok = True
                except Exception:
                    ld_ok = False
        check(f"{label}: JSON-LD parses with WebApplication", ld_ok and "WebApplication" in ld_types, ld_types)
        payload_ok = False
        for s in page.scripts:
            if s["attrs"].get("id") == "abd-page-data":
                try:
                    pd = json.loads(s["body"])
                    payload_ok = bool(pd.get("categories") and pd.get("page", {}).get("mode"))
                except Exception:
                    payload_ok = False
        check(f"{label}: embedded abd-page-data JSON valid", payload_ok)
        check(f"{label}: visible 출처: GenRank.com", "출처: GenRank.com" in vt)
        check(f"{label}: visible 측정 주 {ws}", ws in vt and "측정 주" in vt)
        check(f"{label}: visible methodology v{mv}", f"방법론 v{mv}" in vt)
        check(f"{label}: no '불러오는 중' placeholder", "불러오는 중" not in vt and "불러오는 중" not in path.read_text(encoding="utf-8"))
        check(f"{label}: disclaimer text present", "AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다" in vt)
        check(f"{label}: no misleading '더 자주 추천' copy", "더 자주 추천" not in vt and "더 자주 추천" not in path.read_text(encoding="utf-8"))
        check(f"{label}: no blog.naver.com in visible content", "blog.naver.com" not in vt)
        broken = []
        for a in page.anchors + page.links:
            href = a.get("href") or a.get("src") or ""
            if is_external(href):
                continue
            t = resolve_internal(path, href)
            if t is None or not t.exists():
                broken.append(href)
        for s in page.scripts:
            src = s["attrs"].get("src", "")
            if src and not is_external(src):
                t = resolve_internal(path, src)
                if t is None or not t.exists():
                    broken.append(src)
        check(f"{label}: all internal relative links resolve", not broken, broken[:5])

    # index
    check("index canonical is base_url", any(l.get("rel") == "canonical" and l.get("href") == base for l in idx.links),
          [l.get("href") for l in idx.links if l.get("rel") == "canonical"])
    check("index og:image is absolute base URL", idx.metas.get("og:image") == base + "og/home.png", idx.metas.get("og:image"))
    common_page_checks("index", index_path, idx, None)

    # category pages
    canon_bad, meta_bad, genrank_bad = [], [], []
    for c in cats:
        k = c["key"]
        p = DIST / "c" / k / "index.html"
        if not p.exists():
            meta_bad.append(f"{k}: missing file")
            continue
        pg = parse(p)
        raw = p.read_text(encoding="utf-8")
        canon = [l.get("href") for l in pg.links if l.get("rel") == "canonical"]
        if canon != [base + f"c/{k}/"]:
            canon_bad.append((k, canon))
        if pg.metas.get("og:url") != base + f"c/{k}/":
            canon_bad.append((k, "og:url", pg.metas.get("og:url")))
        if pg.metas.get("og:image") != base + f"og/{k}.png":
            meta_bad.append((k, "og:image", pg.metas.get("og:image")))
        if pg.metas.get("og:title") != f"{c['name']} · AI 면접 퀴즈":
            meta_bad.append((k, "og:title", pg.metas.get("og:title")))
        if c["name"] not in pg.title or ws not in pg.title:
            meta_bad.append((k, "title", pg.title))
        if c["name"] not in pg.h1_text:
            meta_bad.append((k, "h1", pg.h1_text))
        m = re.search(r'<div class="picker picker--cat" id="panel-[^"]+">(.*?)</div>\s*</section>', raw, re.S)
        picks = parse_picks(m.group(1)) if m else []
        if len(picks) != 8 or [x["name"] for x in picks] != [b["name"] for b in c["pool"]]:
            meta_bad.append((k, "8 picks", [x["name"] for x in picks]))
        if any(x["go"] != "시작하기 →" or not x["id"] or x["cat"] != k for x in picks):
            meta_bad.append((k, "pick card structure"))
        anchors = {a.get("href", "") for a in pg.anchors}
        if c["gr_url"] not in anchors:
            genrank_bad.append((k, "category link"))
        if not any("/ko-kr/q/" in h for h in anchors):
            genrank_bad.append((k, "question link"))
        missing_brands = [b["name"] for b in c["pool"] if b["gr_url"] not in anchors]
        if missing_brands:
            genrank_bad.append((k, "brand links", missing_brands))
        if c["questions"][0]["text"] not in pg.visible_text:
            genrank_bad.append((k, "question text"))
        common_page_checks(f"c/{k}", p, pg, c)
    check("every category page has its own canonical + og:url", not canon_bad, canon_bad[:4])
    check("every category page has category-specific title/description/og:title/og:image + 8 SSR entity picks",
          not meta_bad, meta_bad[:4])
    check("every category page links to GenRank.com category, questions and all 8 brands", not genrank_bad, genrank_bad[:5])
    check("all page titles unique (19)", len(all_titles) == len(set(all_titles)) and len(all_titles) == len(cats) + 1,
          [t for t, n in Counter(all_titles).items() if n > 1])

    check("index links to every category page (18 topic links in 주제별 데이터 둘러보기)",
          all(any(resolve_internal(index_path, a.get("href", "")) == (DIST / "c" / k / "index.html").resolve() for a in idx.anchors) for k in keys))

    # ------------------------------------------------------------------ OG
    og_bad = []
    for stem in ["home"] + keys:
        png = DIST / "og" / f"{stem}.png"
        svg = DIST / "og" / f"{stem}.svg"
        sz = png_size(png) if png.exists() else None
        if sz != (1200, 630) or not svg.exists():
            og_bad.append((stem, sz, svg.exists()))
    check("OG PNG (1200x630) + SVG exist for home and all 18 categories", not og_bad, og_bad[:4])

    # ------------------------------------------------------------------ sitemap / robots / 404
    try:
        root = ET.fromstring((DIST / "sitemap.xml").read_text(encoding="utf-8"))
        locs = [el.text for el in root.iter() if el.tag.endswith("loc")]
        sys.path.insert(0, str(ROOT / "scripts"))
        import build_site as _bs_v7
        _slug_map_v7 = _bs_v7.build_slug_map(snap, prof_data)
        expect_locs = [base] + [base + f"c/{k}/" for k in keys] + [
            base + f"c/{c['key']}/{_slug_map_v7[(c['key'], b['id'])]}/" for c in cats for b in c["pool"]]
        check("sitemap.xml has 163 URLs (base + 18 categories + 144 brand pages) in deterministic order",
              locs == expect_locs and len(locs) == 163 and len(set(locs)) == 163,
              (len(locs), len(set(locs)), locs[-2:]))
        check("sitemap URLs are full base URLs", all(l.startswith(base) for l in locs))
    except Exception as e:
        check("sitemap.xml parses", False, e)
    robots = (DIST / "robots.txt").read_text(encoding="utf-8")
    check("robots.txt allows crawling and points to sitemap",
          "Allow: /" in robots and "Disallow: /\n" not in robots and f"Sitemap: {base}sitemap.xml" in robots, robots)
    p404 = DIST / "404.html"
    ok404 = p404.exists() and "notfound-path" in p404.read_text(encoding="utf-8")
    if ok404:
        pg404 = parse(p404)
        ok404 = (len([a for a in pg404.anchors if "/c/" in a.get("href", "") or "c/" in a.get("href", "")]) >= EXPECTED_CATEGORIES
                 and "AI 면접 퀴즈" in pg404.visible_text)
    check("dist/404.html is a self-contained fallback with 18 category links", ok404)

    # ------------------------------------------------------------------ workflows / docs
    wf = ROOT / "scripts" / "weekly-snapshot.yml"
    wf_txt = wf.read_text(encoding="utf-8") if wf.exists() else ""
    check("scripts/weekly-snapshot.yml exists", wf.exists())
    check("weekly workflow uses secrets.GENRANK_API_KEY (no literal key)",
          "secrets.GENRANK_API_KEY" in wf_txt and FORBIDDEN_PREFIX not in wf_txt)
    check("weekly workflow is scheduled Monday morning KST (cron Sunday 18:00 UTC)",
          re.search(r"cron:\s*['\"]0 18 \* \* 0['\"]", wf_txt) is not None, wf_txt[:200])
    check("weekly workflow builds data, site and verifies", all(x in wf_txt for x in ("build_data.py", "build_site.py", "verify_site.py")))
    dp = ROOT / "scripts" / "deploy-pages.yml"
    check("scripts/deploy-pages.yml template exists for GitHub Pages", dp.exists() and "actions/deploy-pages" in dp.read_text(encoding="utf-8"))

    readme = (ROOT / "README.md").read_text(encoding="utf-8") if (ROOT / "README.md").exists() else ""
    check("README.md exists and is substantial", len(readme) > 2500, len(readme))
    readme_needs = {
        "local run command": "python3 -m http.server 8000 -d dist",
        "refresh command": "python3 scripts/build_data.py",
        "env var name": "GENRANK_API_KEY",
        "api docs url": "https://www.genrank.com/api/v2/docs.md",
        "rankings endpoint": "/categories/{key}/rankings",
        "history endpoint": "/categories/{key}/history",
        "matrix endpoint": "/categories/{key}/matrix",
        "graph endpoint": "/categories/{key}/graph",
        "questions endpoint": "/categories/{key}/questions",
        "pages base url": base,
        "ai disclosure": "Pickle",
        "desktop screenshot": "docs/screenshots/desktop-1280x800.png",
        "quiz screenshot": "docs/screenshots/desktop-quiz-1280x800.png",
        "reveal screenshot": "docs/screenshots/desktop-reveal-1280x800.png",
        "mobile screenshot": "docs/screenshots/mobile-390x844.png",
        "result card screenshot": "docs/screenshots/result-card-1080x1350.png",
        "design rationale": "디자인",
        "attribution": "출처: GenRank.com",
    }
    missing_docs = [k for k, needle in readme_needs.items() if needle not in readme]
    check("README covers what/how/endpoints/screenshots/AI disclosure/design", not missing_docs, missing_docs)
    for shot in ("desktop-1280x800.png", "desktop-quiz-1280x800.png", "desktop-reveal-1280x800.png",
                 "mobile-390x844.png", "result-card-1080x1350.png"):
        check(f"docs/screenshots/{shot} exists", (ROOT / "docs" / "screenshots" / shot).exists())
    card_shot = ROOT / "docs" / "screenshots" / "result-card-1080x1350.png"
    check("docs/screenshots/result-card-1080x1350.png is 1080x1350", png_size(card_shot) == (1080, 1350), png_size(card_shot))

    # ------------------------------------------------------------------ v4 checks
    idx_vt = idx.visible_text
    check("v4 homepage headline: 면접 전날, 우리 회사 30초 퀴즈", "면접 전날, 우리 회사 30초 퀴즈" in idx_vt)
    check("v4/v9 homepage subtitle: one-line compressed sentence 회사를 고르면 4문제 30초 — 핵심 사업·경쟁사·면접 포인트.",
          "회사를 고르면 4문제 30초 — 핵심 사업·경쟁사·면접 포인트." in idx_vt)
    check("v4 top bar is one tiny line (AI 면접 퀴즈 + 출처 GenRank · 12.20)",
          'class="topbar"' in idx_html and "AI 면접 퀴즈" in idx_vt and "출처" in idx_vt and "GenRank" in idx_vt and "12.20" in idx_vt)
    check("v4 homepage data-page=index", 'data-page="index"' in idx_html)
    check("v4 picker tabs: 기업 / AI·테크 / 전체 18개 주제",
          all(t in idx_html for t in ('data-tab="company"', 'data-tab="tech"', 'href="#topics"'))
          and ">기업<" in idx_html and ">AI·테크<" in idx_html and "전체 18개 주제" in idx_html)

    panel_company = panel_slice(idx_html, '<div class="picker" id="panel-company"', '<div class="picker" id="panel-tech"')
    panel_tech = panel_slice(idx_html, '<div class="picker" id="panel-tech"', '</section>')
    company_picks = parse_picks(panel_company)
    tech_picks = parse_picks(panel_tech)
    check("v4 homepage 기업 tab: 6 featured companies in order (SK하이닉스·애플·Samsung Electronics·엔비디아·아마존·알파벳)",
          [x["name"] for x in company_picks] == EXPECTED_COMPANY_PICKS, [x["name"] for x in company_picks])
    check("v4 homepage AI·테크 tab: 12 companies in order (AI 4 + 통신 3 + 은행 5)",
          [x["name"] for x in tech_picks] == EXPECTED_TECH_PICKS, [x["name"] for x in tech_picks])
    all_picks = company_picks + tech_picks
    check("v4 picker cards show ONLY name + sector + 시작하기 → (ids unique, clean data attrs)",
          len(all_picks) == 18 and len({x["id"] for x in all_picks}) == 18
          and all(x["sector"] and x["go"] == "시작하기 →" and x["cat"] for x in all_picks),
          [(x["id"], x["sector"], x["go"]) for x in all_picks[:3]])
    check("v4 homepage picker sectors match the curated one-liners",
          [x["sector"] for x in all_picks] == EXPECTED_SECTORS, [x["sector"] for x in all_picks])
    check("v4 homepage featured company picker excludes tobacco brand 한국필립모리스",
          not any(any(t in x["name"].lower() for t in BANNED_TERMS) for x in all_picks)
          and "필립모리스" not in re.sub(r"<script.*?</script>", "", idx_html, flags=re.S),
          [x["name"] for x in all_picks if any(t in x["name"].lower() for t in BANNED_TERMS)])
    check("v4 snapshot keeps all 8 real rankings per category untouched (incl. 한국필립모리스 at rank 8)",
          all(len(c["pool"]) == 8 for c in cats)
          and any(b["name"] == "한국필립모리스" for b in cats_by_key["orgs-companies"]["pool"]))

    # secondary topics section
    i_topics = idx_html.find('<section class="topics" id="topics"')
    check("v4 secondary section '주제별 데이터 둘러보기' exists below quiz/result", i_topics > idx_html.find('id="result-view"'))
    check("v4 secondary section lists all 18 categories as topic links",
          i_topics != -1 and len(re.findall(r'<a class="topic" href="(?:\./)?c/[^"]+/">', idx_html[i_topics:])) == 18)
    check("v4 category pages preserve other-topic pills (17) + GenRank source list",
          all('id="morecats"' in (DIST / "c" / k / "index.html").read_text(encoding="utf-8")
              and 'class="srclist"' in (DIST / "c" / k / "index.html").read_text(encoding="utf-8") for k in keys))

    # v3 remnants gone
    remnant_hits = []
    for label, p in [("index", index_path)] + [(f"c/{k}", DIST / "c" / k / "index.html") for k in keys]:
        raw = p.read_text(encoding="utf-8")
        for bad in V3_REMNANTS:
            if bad in raw:
                remnant_hits.append((label, bad))
    for bad in V3_REMNANTS + ("코인",):
        if bad in (ROOT / "src" / "app.js").read_text(encoding="utf-8"):
            remnant_hits.append(("app.js", bad))
    check("v4 v3 game remnants removed (no 블라인드 드래프트/코인/3곳 암기카드 copy)", not remnant_hits, remnant_hits[:6])

    js = (ROOT / "src" / "app.js").read_text(encoding="utf-8")
    css = (ROOT / "src" / "styles.css").read_text(encoding="utf-8")
    check("v4 app.js implements the 4-question quiz builders + instant feedback + result card",
          all(t in js for t in ("핵심 사업·특징", "함께 언급되는 경쟁사", "최근 AI 언급 추세", "면접 실전 포인트",
                                "다음 문제", "결과 카드 보기", "정답이에요!", "아쉬워요", "q1Profile", "q1Generic",
                                "q2CoMention", "q2Coverage", "q3(", "q4Profile", "q4Generic", "coMentionsFor")))
    check("v4 app.js result actions + required transparent footer + summary fields",
          all(t in js for t in ("면접 카드 이미지 저장", "공유", "다른 회사 풀기", "다시 풀기", "면접 전날 요약 카드",
                                "핵심 사업·키워드", "이번 주 AI 언급 현황", "모의 면접 연습 질문 1개", "질문 복사",
                                "GenRank.com API 실측", "핵심 사업·연습 질문은 공개 정보 기반 참고용입니다",
                                "AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다")))
    check("v4 app.js canvas summary card is 1080x1350 sans-only (Noto Sans CJK KR, no serif/mono)",
          "1080" in js and "1350" in js and "drawShareCard" in js and "wrapLines" in js
          and "Noto Sans CJK KR" in js and "Noto Serif CJK KR" not in js and "Noto Sans Mono" not in js)
    check("v4 app.js never renders cited domains / blog.naver.com and never says '더 자주 추천'",
          "blog.naver.com" not in js and "cited_domains" not in js and "더 자주 추천" not in js)

    css_lower = css.lower()
    css_needs = ["#fafafa", "#ffffff", "#e5e7eb", "#111827", "#e05a2b", "#6b7280",
                 "pretendard", "noto sans cjk kr", ".topbar", ".tabs", ".tab", ".pick", ".pick__name",
                 ".pick__sector", ".pick__go", ".quiz", ".progress", ".progress__fill", ".choice",
                 ".choice.is-correct", ".choice.is-wrong", ".feedback", ".btn-cta", ".btn-reset",
                 ".result", ".scorebadge", ".block", ".chip", ".statline", ".practice__q", ".topic",
                 ".dirpill", ".statepanel"]
    missing_css = [n for n in css_needs if n not in css_lower]
    check("v4 styles.css keeps the clean v3 palette + sans-only typography + v4 classes", not missing_css, missing_css)
    css_code = re.sub(r"/\*.*?\*/", "", css, flags=re.S).lower()
    check("v4 styles.css drops serif/mono cosplay, dashed boxes and hard offset shadows",
          "noto serif" not in css_code and "noto sans mono" not in css_code
          and "3px 3px 0" not in css_code and "5px 5px 0" not in css_code and "dashed" not in css_code)

    # forbidden copy across source + README
    forbidden_hits = []
    for fp in [ROOT / "src" / "app.js", ROOT / "src" / "company_profiles.json", ROOT / "README.md", ROOT / "scripts" / "build_site.py"]:
        if fp.exists() and "더 자주 추천" in fp.read_text(encoding="utf-8"):
            forbidden_hits.append(fp.name)
    check("zero '더 자주 추천' copy in source, profiles, build script and README", not forbidden_hits, forbidden_hits)

    # ------------------------------------------------------------------ v5 checks
    v5_js_needs = [
        "ai-interview-quiz:v5:store", "localStorage", "데이터로 찾은 면접 포인트", "바로 이어서 할 일",
        "내 면접 준비함", "복습할 오답", "복습할 오답 ", "면접일 미입력", "D-DAY",
        "핵심 사업 암기", "경쟁사 차별점 정리", "모의 질문 답변 작성",
        "다시 시도", "홈으로", "저장됨 ✓", "새 API 호출 없음", "statepanel--loading", "notice--loading",
        "dataInsight", "bothSurfaces", "scoreDeltaOf", "rivalChallengeList", "ddayInfo",
        "renderPrepHub", "startReviewFromStore", "finishReview", "startRestored", "storageUsable",
        "block-insight", "block-next", "block-prep", "btn-review-wrong", "btn-rival-", "prep-note",
        "prep-date", "prep-chk-", "prep-dday", "prep-prev",
        "insight-line", "insight-bars", "cmpbar", "btn-save-prep", "btn-review-home",
    ]
    missing_v5_js = [n for n in v5_js_needs if n not in js]
    check("v5 app.js implements data insight, localStorage 준비함/오답 복습/D-day/체크리스트/메모, next steps, error+loading states",
          not missing_v5_js, missing_v5_js)
    check("v5 app.js data insight values are derived from the snapshot (no hardcoded sample numbers or brand names)",
          not any(x in js for x in ("33.0", "160.1", "26.0%", "Samsung Electronics", "SK하이닉스", "2026-12-20")))
    check("v5 app.js makes zero new API calls (no api/v2 or genrank API URL; only PAGE.dataPath fetch)",
          "api/v2" not in js and "genrank.com/api" not in js and js.count("fetch(") == 1 and "PAGE.dataPath" in js,
          js.count("fetch("))
    check("v5 app.js never renders cited domains / blog.naver.com and never says '더 자주 추천'",
          "blog.naver.com" not in js and "cited_domains" not in js and "더 자주 추천" not in js)

    v5_css_needs = [".prephub", ".prephub__reviewbtn", ".prepitem", ".dday", ".pickcard", ".pick__ext",
                    ".cmpbars", ".cmpbar", ".cmpbar__fill", ".cmpbar.is-self", ".evchip", ".insight__line",
                    ".nextitem", ".nextitem--go", ".prep__check", ".prep__date", ".prep__prev",
                    ".statepanel--loading", ".skel", ".skel__bar", ".spinner", ".toast"]
    missing_v5_css = [n for n in v5_css_needs if n not in css_lower]
    check("v5 styles.css adds prep hub, comparison bars, next steps, prep block, loading skeleton and toast (same palette)",
          not missing_v5_css, missing_v5_css)

    # v5 home + category GenRank 원본 ↗ links use the real snapshot gr_url
    all_brand_urls = {}
    for c in cats:
        for b in c["pool"]:
            all_brand_urls[(c["key"], b["name"])] = b["gr_url"]
    home_exts = parse_pick_exts(panel_company) + parse_pick_exts(panel_tech)
    home_expect = []
    for tab_key in ("company", "tech"):
        for pid in tabs_data[tab_key]["ids"]:
            p = profiles[pid]
            home_expect.append(all_brand_urls[(p["category"], p["name"])])
    check("v5 home: all 18 company cards expose a small 'GenRank 원본 ↗' link to the real brand gr_url (new tab, noopener)",
          len(home_exts) == 18 and [e["href"] for e in home_exts] == home_expect
          and all(e["text"] == "GenRank 원본 ↗" and e["target"] == "_blank" and "noopener" in e["rel"] for e in home_exts),
          [(e["href"], e["text"]) for e in home_exts[:3]])
    cat_ext_bad = []
    for c in cats:
        raw_c = (DIST / "c" / c["key"] / "index.html").read_text(encoding="utf-8")
        exts = parse_pick_exts(raw_c)
        expect = [b["gr_url"] for b in c["pool"]]
        if [e["href"] for e in exts] != expect or not all(e["text"] == "GenRank 원본 ↗" and e["target"] == "_blank" for e in exts):
            cat_ext_bad.append(c["key"])
    check("v5 category pages: all 8 brand cards expose 'GenRank 원본 ↗' with the real brand gr_url", not cat_ext_bad, cat_ext_bad[:5])

    hub_missing = []
    if 'id="prep-hub"' not in idx_html:
        hub_missing.append("index")
    for k in keys:
        if 'id="prep-hub"' not in (DIST / "c" / k / "index.html").read_text(encoding="utf-8"):
            hub_missing.append(k)
    check("v5 every page has the #prep-hub (내 면접 준비함) placeholder right under the hero", not hub_missing, hub_missing[:5])
    check("v5 index prep-hub sits inside #home-view right after .hero (before tabs)",
          idx_html.find('id="prep-hub"') > idx_html.find('id="hero-title"') and idx_html.find('id="prep-hub"') < idx_html.find('data-tab="company"'))

    readme_v5_needs = {
        "v5 title": "v5에서",
        "data insight": "데이터로 찾은 면접 포인트",
        "prep hub": "내 면접 준비함",
        "wrong review": "복습할 오답",
        "localStorage": "localStorage",
        "dday": "D-day",
        "checklist": "경쟁사 차별점 정리",
        "memo": "1줄 면접 답변 메모",
        "error states": "다시 시도",
        "api base": "https://www.genrank.com/api/v2",
        "api runs": "/api/v2/runs",
        "api methodology": "/api/v2/methodology",
        "api models": "/api/v2/models",
        "api categories": "/api/v2/categories",
        "api rankings": "/api/v2/categories/{key}/rankings",
        "api history": "/api/v2/categories/{key}/history",
        "api matrix": "/api/v2/categories/{key}/matrix",
        "api graph": "/api/v2/categories/{key}/graph",
        "api questions": "/api/v2/categories/{key}/questions",
        "v5 insight screenshot": "desktop-insight-1280x800.png",
        "v5 next screenshot": "desktop-next-1280x800.png",
    }
    missing_readme_v5 = [k for k, needle in readme_v5_needs.items() if needle not in readme]
    check("v5 README documents data insight, 준비함/오답/D-day/체크리스트/메모, error states and full /api/v2/... paths",
          not missing_readme_v5, missing_readme_v5)

    # every API path actually called in scripts/build_data.py must appear in README as /api/v2/...
    bd_calls = re.findall(r'api\.get\([^,]+,\s*(f?"(?:/[^"?]+)")', bd)
    bd_paths = []
    for raw_path in bd_calls:
        pth = raw_path.strip('f"')
        pth = pth.replace("{", "{").replace("}", "}")
        bd_paths.append("/api/v2" + pth)
    missing_api_docs = [p for p in sorted(set(bd_paths)) if p not in readme]
    check("v5 README lists every GenRank API v2 path actually called by scripts/build_data.py (no guessed paths)",
          len(bd_paths) == 9 and not missing_api_docs, (len(bd_paths), missing_api_docs))

    for shot in ("desktop-insight-1280x800.png", "desktop-next-1280x800.png", "desktop-prep-1280x800.png",
                 "desktop-quiz-q4-feedback-1280x800.png"):
        check(f"docs/screenshots/{shot} exists", (ROOT / "docs" / "screenshots" / shot).exists())

    # ------------------------------------------------------------------ v6 checks
    v6_js_needs = [
        "aiSpreadOf", "trend4Of", "delta4Text", "sparkSvg", "sparkGeometry", "insight-cross",
        "insight-ai-spread", "insight-trend4", "insight-spark", "ai-spread-line", "ai-spread-detail",
        "spark-weeks", "spark__line", "spark__dot", "spark__weeks", "spark__delta",
        "적극 언급", "상대적으로 낮음", "편차 ", "최근 4주 점수 추세",
        "면접 전 공식 보도·기술 블로그 요약으로 낮은 AI 언급을 보완해 두세요.",
        "prephub-revisit", "틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics",
    ]
    missing_v6_js = [n for n in v6_js_needs if n not in js]
    check("v6 app.js adds cross-model insight (AI 6곳 언급 편차 + 4-week sparkline SVG) and the first-visit revisit bar",
          not missing_v6_js, missing_v6_js)
    check("v6 app.js cross-insight values are derived from the snapshot only (no hardcoded numbers/brands, zero new API calls)",
          not any(x in js for x in ("152.4", "160.1", "+7.7", "구글 AI 개요 11회", "네이버 AI 브리핑 5회",
                                    "SK하이닉스", "Samsung Electronics", "2026-12-20"))
          and "api/v2" not in js and js.count("fetch(") == 1, js.count("fetch("))
    check("v6 app.js omits each cross-insight card silently when the brand lacks surfaces/history data",
          "if (list.length < 2) return null;" in js and "if (h.length < 2) return null;" in js
          and "if (sp || t4) {" in js and "if (sp) {" in js and "if (t4) {" in js, "guards missing")

    v6_css_needs = ["--accent-ink: #b8431b", "--ink-3: #4b5563", "--muted: #5f6775", "--muted-2: #6b7280",
                    ".spark", ".spark__line", ".spark__dot", ".spark__weeks", ".spark__delta",
                    ".crossgrid", ".crosscard", ".prephub__revisit", "grid-template-areas",
                    "tabular-nums", "@media (max-width: 599px)", "min-height: 44px"]
    missing_v6_css = [n for n in v6_css_needs if n not in css]
    check("v6 styles.css adds sparkline/cross cards, revisit bar, accessible coral ink token and 44px mobile touch targets",
          not missing_v6_css, missing_v6_css)

    contrasts = [
        ("ok feedback text", "#15803d", "#ecfdf5"), ("bad feedback text", "#b91c1c", "#fef2f2"),
        ("accent ink on white", "#b8431b", "#ffffff"), ("accent ink on paper", "#b8431b", "#fafafa"),
        ("white on accent ink", "#ffffff", "#b8431b"), ("muted on paper", "#5f6775", "#fafafa"),
        ("muted-2 on paper", "#6b7280", "#fafafa"),
    ]
    low_contrast = [(n, round(contrast_ratio(a, b), 2)) for n, a, b in contrasts if contrast_ratio(a, b) < 4.5]
    check("v6 WCAG AA text contrast (>=4.5:1): correct/wrong feedback, coral text/buttons, muted text",
          not low_contrast, low_contrast)

    readme_v6_needs = {
        "v6 title": "v6에서",
        "v6 gallery heading": "v6 스크린샷 갤러리",
        "gallery home desktop": "docs/screenshots/v6-home-desktop.png",
        "gallery home mobile": "docs/screenshots/v6-home-mobile.png",
        "gallery quiz feedback": "docs/screenshots/v6-quiz-feedback-1280x800.png",
        "gallery result insight": "docs/screenshots/v6-result-insight-1280x800.png",
        "gallery result mobile": "docs/screenshots/v6-result-mobile.png",
        "gallery result card": "docs/screenshots/v6-result-card-1080x1350.png",
        "design system heading": "디자인 시스템",
        "token bg": "#FAFAFA", "token card": "#FFFFFF", "token line": "#E5E7EB", "token ink": "#111827",
        "token ink3": "#4B5563", "token accent": "#E05A2B",
        "font pretendard": "Pretendard", "font noto": "Noto Sans KR",
        "mobile touch": "44px", "mobile size": "390×844",
        "avoided cliches": "의도적으로 피한",
        "cross insight": "AI 6곳 언급 편차", "sparkline": "최근 4주 점수 추세",
        "revisit bar": "틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics",
    }
    missing_readme_v6 = [k for k, needle in readme_v6_needs.items() if needle not in readme]
    check("v6 README: top screenshot gallery (6 v6 images) + 디자인 시스템 table + v6 features",
          not missing_readme_v6, missing_readme_v6)
    i_summary = readme.find("## 3초 요약")
    i_gal = readme.find("docs/screenshots/v6-home-desktop.png")
    i_feat = readme.find("## 화면에서 직접 확인 가능한 기능")
    i_design = readme.find("디자인 시스템", i_gal)
    check("v6 README gallery sits right under H1 + 3초 요약, before the feature table, followed by the design system table",
          readme.startswith("# ") and "v6 스크린샷 갤러리" in readme and i_summary != -1 and i_gal > i_summary
          and i_feat != -1 and i_gal < i_feat and i_design != -1 and i_gal < i_design < i_feat,
          (i_summary, i_gal, i_design, i_feat))
    v6_shots = {
        "v6-home-desktop.png": (1280, 800),
        "v6-home-mobile.png": (390, 844),
        "v6-quiz-feedback-1280x800.png": (1280, 800),
        "v6-result-insight-1280x800.png": (1280, 800),
        "v6-result-mobile.png": (390, 844),
        "v6-result-card-1080x1350.png": (1080, 1350),
    }
    shot_bad = []
    for fname, dims in v6_shots.items():
        fp = ROOT / "docs" / "screenshots" / fname
        sz = png_size(fp) if fp.exists() else None
        if sz != dims:
            shot_bad.append((fname, sz))
    check("v6 gallery screenshots exist at exact sizes (1280×800 desktop, 390×844 mobile, 1080×1350 card)",
          not shot_bad, shot_bad)

    # ------------------------------------------------------------------ v7 checks
    sys.path.insert(0, str(ROOT / "scripts"))
    import build_site as bs7  # noqa: E402
    slug_map = bs7.build_slug_map(snap, prof_data)
    slug_re = re.compile(r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
    brand_rows = [(c, b, slug_map[(c["key"], b["id"])]) for c in cats for b in c["pool"]]
    brand_files = [(c, b, s, DIST / "c" / c["key"] / s / "index.html") for c, b, s in brand_rows]

    check("v7 ASCII slugs: 144 brand paths are deterministic, lowercase ASCII, unique per category, and SK하이닉스 is c/orgs-companies/sk-hynix/",
          len(brand_rows) == 144 and len({(c["key"], s) for c, _b, s in brand_rows}) == 144
          and all(slug_re.match(s) for _c, _b, s in brand_rows)
          and slug_map[("orgs-companies", next(b["id"] for b in cats_by_key["orgs-companies"]["pool"] if b["name"] == "SK하이닉스"))] == "sk-hynix")
    all_index = sorted(DIST.rglob("index.html"))
    check("v7 page count: exactly 163 index.html pages (home 1 + categories 18 + brand pages 144)",
          len(all_index) == 163 and all(p.exists() for _c, _b, _s, p in brand_files), len(all_index))

    meta_issues, fact_issues, ai_issues, t4_issues, rival_issues, core_issues = [], [], [], [], [], []
    link_issues, common_issues = [], []
    brand_titles: list[str] = []
    brand_descs: list[str] = []
    brand_og_titles: list[str] = []
    brand_jsons: dict[str, dict] = {}
    home_expect_links = {}
    for c, b, slug, path in brand_files:
        if not path.exists():
            continue
        raw_p = path.read_text(encoding="utf-8")
        pg = parse(path)
        label = f"c/{c['key']}/{slug}"
        canon_exp = base + f"c/{c['key']}/{slug}/"
        brand_titles.append(pg.title)
        brand_descs.append(pg.metas.get("description", ""))
        brand_og_titles.append(pg.metas.get("og:title", ""))

        # -- head / metadata
        canon = [l.get("href") for l in pg.links if l.get("rel") == "canonical"]
        ld_ok = False
        ld_types: list[str] = []
        for s_ in pg.scripts:
            if s_["attrs"].get("type") == "application/ld+json":
                try:
                    dd = json.loads(s_["body"])
                    graph = dd.get("@graph", [dd])
                    ld_types += [n.get("@type") for n in graph]
                    ld_ok = True
                except Exception:
                    ld_ok = False
        payload_ok = False
        for s_ in pg.scripts:
            if s_["attrs"].get("id") == "abd-page-data":
                try:
                    pd_ = json.loads(s_["body"])
                    page_ = pd_.get("page", {})
                    brand_jsons[label] = page_
                    payload_ok = (page_.get("mode") == "brand" and page_.get("categoryKey") == c["key"]
                                  and page_.get("brandId") == b["id"] and page_.get("brandSlug") == slug
                                  and isinstance(pd_.get("brandPages"), dict) and b["id"] in pd_["brandPages"])
                except Exception:
                    payload_ok = False
        desc = pg.metas.get("description", "")
        if (not (10 <= len(pg.title) <= 140) or c["name"] not in pg.title or b["name"] not in pg.title
                or slug not in raw_p or canon != [canon_exp] or pg.metas.get("og:url") != canon_exp
                or not (all(pg.metas.get(k) for k in ("og:title", "og:description", "og:image", "og:url", "og:type")))
                or pg.metas.get("og:image") != base + f"og/{c['key']}.png"
                or not (40 <= len(desc) <= 400) or pg.metas.get("twitter:card") != "summary_large_image"
                or "noindex" in pg.metas.get("robots", "")
                or not any(l.get("rel") == "stylesheet" and l.get("href", "").endswith("../../../assets/styles.css") for l in pg.links)
                or not any(s_["attrs"].get("src", "").endswith("../../../assets/app.js") for s_ in pg.scripts)
                or not (ld_ok and "WebApplication" in ld_types) or not payload_ok or pg.h1_text != b["name"]
                or f'data-page="brand"' not in raw_p):
            meta_issues.append((label, pg.title[:40], canon))

        # -- SSR facts visible without JS
        vt = pg.visible_text
        tr_day = bs7.trend_info(b)
        sd_day = bs7.score_delta_of(b)
        sp_day = bs7.ai_spread_of(b)
        t4_day = bs7.trend4_of(b)
        ins_day = bs7.data_insight(c, b)
        has_profile = any(p.get("category") == c["key"] and p.get("name") == b["name"] for p in profiles.values())
        if not (b["name"] in vt and c["name"] in vt and f"{b['rank']}위" in vt and f"{bs7.fmt1(b['score'])}점" in vt
                and "지난주" in vt and tr_day["word"] in vt and ws in vt and f"방법론 v{mv}" in vt
                and "출처: GenRank.com" in vt and "AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다" in vt
                and "불러오는 중" not in vt and "더 자주 추천" not in vt and "blog.naver.com" not in vt
                and f'id="brand-facts"' in raw_p and f'id="brand-start"' in raw_p):
            fact_issues.append(label)

        # -- AI 6-surface spread facts (when data present)
        if sp_day:
            if sp_day["spread"] == 0:
                ok_sp = sp_day["line"] in vt and sp_day["detail"] in vt and "편차 0건" in vt
            else:
                ok_sp = (sp_day["line"] in vt and sp_day["detail"] in vt
                         and f"편차 {sp_day['spread']}건" in vt
                         and sp_day["max"]["label"] in vt and str(sp_day["max"]["mentions"]) in vt
                         and sp_day["min"]["label"] in vt and str(sp_day["min"]["mentions"]) in vt)
            if not ok_sp:
                ai_issues.append(label)

        # -- 4-week trend facts + static sparkline
        if t4_day:
            seq_ok = all(f"{bs7.mmdd(p['week_start'])} {bs7.fmt1(p['score'])}점" in vt for p in t4_day["points"])
            if not (t4_day["range"] in vt and t4_day["delta_text"] in vt and seq_ok and "<svg" in raw_p and "spark__line" in raw_p):
                t4_issues.append(label)

        # -- rival co-mention + score gap + interview core line source split
        if ins_day["peer"]:
            if not (ins_day["peer"]["name"] in vt and f"{ins_day['gapAbs']}점" in vt and f"{ins_day['pctAbs']}%" in vt):
                rival_issues.append(label)
        if ins_day["relation"] == "co" and f"답변 {ins_day['answers']}개" not in vt:
            rival_issues.append(label + " answers")
        core_block = panel_slice(raw_p, 'class="corelines"', '</div>\n      <p class="brandfacts__links"')
        core_text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", core_block))
        if not (f'id="core-genrank"' in core_block and "GenRank 실측" in core_text):
            core_issues.append(label + " genrank")
        if has_profile:
            prof_obj = next(p for p in profiles.values() if p.get("category") == c["key"] and p.get("name") == b["name"])
            if not (f'id="core-ref"' in core_block and "공개 정보 기반 참고" in core_text and prof_obj["summary"] in core_text):
                core_issues.append(label + " profile")
        elif f'id="core-ref"' in raw_p or 'class="src src--ref"' in raw_p:
            core_issues.append(label + " invented-profile")

        # -- GenRank original link, category/other-brand links, all internal links
        gr_anchor = [a for a in pg.anchors if a.get("id") == "brand-gr-link"]
        if not (gr_anchor and gr_anchor[0].get("href") == b["gr_url"] and gr_anchor[0].get("target") == "_blank"
                and "noopener" in (gr_anchor[0].get("rel") or "") and "GenRank 원본 ↗" in vt):
            link_issues.append((label, "gr-link"))
        other_block = panel_slice(raw_p, 'id="brand-others"', '</section>')
        if not other_block:
            link_issues.append((label, "other-brands missing"))
        else:
            for c2, b2, s2 in [(c, x, slug_map[(c["key"], x["id"])]) for x in c["pool"]]:
                if b2["id"] != b["id"]:
                    exp_href = f"../../../c/{c2['key']}/{s2}/"
                    if f'href="{exp_href}"' not in other_block:
                        link_issues.append((label, "missing other", b2["name"]))
            if "aria-current=\"page\"" not in other_block:
                link_issues.append((label, "no current pill"))
        if f'href="../../../c/{c["key"]}/"' not in raw_p or f'href="../../../index.html"' not in raw_p:
            link_issues.append((label, "crumb/category link"))
        broken_b = []
        for a in pg.anchors + pg.links:
            href = a.get("href") or a.get("src") or ""
            if is_external(href):
                continue
            tgt = resolve_internal(path, href)
            if tgt is None or not tgt.exists():
                broken_b.append(href)
        for s_ in pg.scripts:
            src = s_["attrs"].get("src", "")
            if src and not is_external(src):
                tgt = resolve_internal(path, src)
                if tgt is None or not tgt.exists():
                    broken_b.append(src)
        if broken_b:
            link_issues.append((label, broken_b[:3]))
        if any(bad in vt for bad in V3_REMNANTS):
            common_issues.append((label, "v3 remnant"))

        # home featured picker expected links
        if (c["key"], b["name"]) in {(profiles[pid]["category"], profiles[pid]["name"]) for pid in all_ids}:
            home_expect_links[b["name"]] = f"./c/{c['key']}/{slug}/"

    check("v7 all 144 brand pages: unique titles/descriptions/og:title, canonical + og:url + og:image, JSON-LD WebApplication, valid brand payload",
          not meta_issues and len(set(brand_titles)) == 144 and len(set(brand_descs)) == 144 and len(set(brand_og_titles)) == 144
          and len(brand_titles) == 144,
          (meta_issues[:4], len(set(brand_titles)), len(set(brand_descs))))
    check("v7 all 144 brand pages: SSR body shows name/category/rank/score/지난주 변동/측정 주/source/disclaimer without JS (no banned copy)",
          not fact_issues and not common_issues, (fact_issues[:5], common_issues[:3]))
    check("v7 all 144 brand pages: AI 6곳 언급 편차 facts (max AI/min AI/spread) match the snapshot",
          not ai_issues, ai_issues[:5])
    check("v7 all 144 brand pages: 최근 4주 점수 추세 numbers + static SVG sparkline match brand.history[]",
          not t4_issues, t4_issues[:5])
    check("v7 all 144 brand pages: 함께 언급된 1위 경쟁사/점수 격차 match the snapshot",
          not rival_issues, rival_issues[:5])
    check("v7 all 144 brand pages: 면접 핵심 1줄 honest source split (profile brands: 공개 정보 기반 참고 + GenRank 실측; others: GenRank 실측 only)",
          not core_issues, core_issues[:5])
    check("v7 all 144 brand pages: GenRank 원본 ↗ real link, category/home links and all 7 sibling brand-page links resolve",
          not link_issues, link_issues[:5])
    all_titles_v7 = [parse(DIST / "index.html").title] + [parse(DIST / "c" / k / "index.html").title for k in keys] + brand_titles
    check("v7 every one of the 163 index pages has a unique <title>", len(all_titles_v7) == 163 and len(set(all_titles_v7)) == 163,
          [t for t, n in Counter(all_titles_v7).items() if n > 1][:4])

    # -- v8 home: 「오늘 밤 3분 리허설 코스」 replaces the v7 cross-finding dashboard cards
    check("v8 home: v7 #weekly-twists / 「이번 주 AI 반전 발견」 dashboard cards are completely removed from index.html, app.js and styles.css",
          'weekly-twists' not in idx_html and '이번 주 AI 반전 발견' not in idx_html and 'class="finding"' not in idx_html
          and 'weekly-twists' not in js and '이번 주 AI 반전 발견' not in js
          and '.findings' not in css and '.finding' not in css,
          ("weekly-twists" in idx_html, "이번 주 AI 반전 발견" in idx_html, ".findings" in css, "weekly-twists" in js))
    course_block = panel_slice(idx_html, 'id="rehearsal-course"', '</section>')
    course_text = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", course_block))
    steps = re.findall(r'<li class="stepcard" data-step="(\d)">(.*?)</li>', course_block, re.S)
    step_titles = []
    for _n, body in steps:
        m_ = re.search(r'<strong class="stepcard__title">(.*?)</strong>', body, re.S)
        step_titles.append(m_.group(1) if m_ else "")
    check("v8 home: 「오늘 밤 3분 리허설 코스」 3-step section sits inside #home-view below pickers and above #quiz-view (JS-free HTML)",
          bool(course_block) and "오늘 밤 3분 리허설 코스" in course_block and len(steps) == 3
          and [n for n, _b in steps] == ["1", "2", "3"]
          and idx_html.find('id="rehearsal-course"') > idx_html.find('id="panel-tech"')
          and idx_html.find('id="rehearsal-course"') < idx_html.find('id="quiz-view"'),
          (len(steps), [n for n, _b in steps]))
    check("v8 home: 3 step cards are 1 지원 회사 고르기 → 2 4문제 30초 퀴즈 → 3 .ics 복습 일정 & 1장 치트시트",
          len(step_titles) == 3 and "지원 회사 고르기" in step_titles[0] and "4문제 30초 퀴즈" in step_titles[1]
          and ".ics 복습 일정" in step_titles[2] and "1장 치트시트" in step_titles[2]
          and 'href="#panel-company"' in steps[0][1], step_titles)
    check("v8 home: 「랜덤 실전 질문 1개 먼저 보기 →」 button (#btn-random-quiz) lives in the course card and is wired in app.js",
          'id="btn-random-quiz"' in course_block and "랜덤 실전 질문 1개 먼저 보기 →" in course_text
          and "btn-random-quiz" in js and "startRandomQuiz" in js
          and "if (rndBtn) rndBtn.addEventListener('click', startRandomQuiz);" in js)
    check("v8 home: course footnote states the 144-brand snapshot + measurement week + 출처: GenRank.com",
          f"스냅샷 144개 브랜드 실측(측정 주 {ws})" in course_text and "출처: GenRank.com" in course_text,
          course_text[:200])
    check("v8 revisit bar: first-visit prep hub hint says 틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics",
          "틀린 문제 자동 복습 · 면접 D-day · 복습 일정 .ics" in js
          and "틀린 문제 자동 복습 · 면접 D-day · 주간 순위 변동 비교" not in js)

    # -- home + category cards link to individual brand pages
    home_page_links = re.findall(r'<a class="pick__page" href="([^"]+)"', idx_html)
    exp_home_links = [f"./c/{profiles[pid]['category']}/{slug_map[(profiles[pid]['category'], next(b['id'] for b in cats_by_key[profiles[pid]['category']]['pool'] if b['name'] == profiles[pid]['name']))]}/" for pid in all_ids]
    check("v7 home: every one of the 18 featured picker cards links to its individual brand page (relative ./c/... path)",
          home_page_links == exp_home_links and all(resolve_internal(index_path, h) and resolve_internal(index_path, h).exists() for h in home_page_links),
          (len(home_page_links), home_page_links[:2]))
    cat_page_bad = []
    for c in cats:
        raw_c = (DIST / "c" / c["key"] / "index.html").read_text(encoding="utf-8")
        got = re.findall(r'<a class="pick__page" href="([^"]+)"', raw_c)
        exp = [f"../../c/{c['key']}/{slug_map[(c['key'], b['id'])]}/" for b in c["pool"]]
        pgp = DIST / "c" / c["key"] / "index.html"
        if got != exp or not all(resolve_internal(pgp, h) and resolve_internal(pgp, h).exists() for h in got):
            cat_page_bad.append((c["key"], got[:2]))
    check("v7 category pages: all 144 picker cards (18×8) link to their brand page via ../../c/{key}/{slug}/",
          not cat_page_bad, cat_page_bad[:4])

    # -- app.js + css v7 implementation checks
    v7_js_needs = ["PAGE.mode === 'brand'", "PAGE.brandPages", "PAGE.brandSlug", "result-brand-page", "전용 페이지 (이번 주 실측 요약)",
                   "categoryHref", "brandMode", "if (brandMode) shortUrl", "bcat && bbrand"]
    missing_v7_js = [n for n in v7_js_needs if n not in js]
    check("v7 app.js: brand-mode auto quiz start, clean brand share/PNG URL, result link to brand page, no ?company= on brand mode",
          not missing_v7_js and "if (PAGE && PAGE.mode === 'brand') return;" in js and "if (PAGE && PAGE.mode === 'brand') { location.href" in js,
          missing_v7_js)
    check("v7 app.js still derived from snapshot only (no hardcoded brand names/numbers, fetch( count unchanged)",
          not any(x in js for x in ("33.0", "160.1", "2026-12-20", "SK하이닉스", "Samsung Electronics", "스포애니", "Genshin Impact"))
          and "api/v2" not in js and js.count("fetch(") == 1, js.count("fetch("))
    v7_css_needs = [".pick__page",
                    ".brandhero", ".brandfacts", ".factgrid", ".fact__big", ".fact__weeks", ".src--gr", ".src--ref",
                    ".corelines", ".coreline", ".brandmore", ".brandpill"]
    missing_v7_css = [n for n in v7_css_needs if n not in css]
    check("v7 styles.css keeps pick__page link and brand page fact/core/sibling styles (same palette, no clichés)",
          not missing_v7_css, missing_v7_css)
    v8_js_needs = [
        "btn-random-quiz", "startRandomQuiz", "btn-ics", "btn-copy-cheatsheet", "btn-print-cheatsheet",
        "buildIcsText", "BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:", "BEGIN:VEVENT", "END:VEVENT", "END:VCALENDAR",
        "DTSTAMP:", "DTSTART:", "DTEND:", "SUMMARY:", "DESCRIPTION:", "UID:", "METHOD:PUBLISH", "SEQUENCE:",
        "STATUS:CONFIRMED", "icsEscape", "foldIcsLine", "[면접 복습] ", " 30초 리허설", "출처: GenRank.com",
        "cheatsheetText", "cheatsheetModel", "buildCheatsheetNode", "buildPrintSheet", "syncSheetMemo",
        "치트시트 복사", "1장 인쇄하기", "치트시트를 복사했어요", "window.print()", "print-sheet", "cheatsheet",
        "면접 복습 일정 .ics를 저장했어요", "복습 일정 .ics 저장", "면접 전날 1장 치트시트", "오답 복습 질문", "내 답변 메모",
        "chosenExamDate", "defaultExamDate", "icsKstBlock", "icsUtcStamp",
    ]
    missing_v8_js = [n for n in v8_js_needs if n not in js]
    check("v8 app.js: random quiz jump, RFC 5545 .ics generator (VCALENDAR/VEVENT/DTSTART/DTEND/SUMMARY/DESCRIPTION/escape/fold), cheatsheet copy + print sheet",
          not missing_v8_js, missing_v8_js)
    check("v8 app.js .ics uses real snapshot values + D-day input (default tomorrow) + individual brand URL + 출처: GenRank.com (zero hardcoded data)",
          "chosenExamDate()" in js and "defaultExamDate()" in js and "brandPageUrl(cat, brand)" in js
          and "state.profile.summary" in js and "ins.line" in js and "cat.week_start" in js
          and "cat.methodology_version" in js and "출처: GenRank.com" in js
          and not any(x in js for x in ("2026-12-20", "SK하이닉스", "Samsung Electronics", "160.1")))
    check("v8 app.js .ics escaping covers backslash/newline/semicolon/comma and folds lines at 75 octets with CRLF",
          ".replace(/\\\\/g, '\\\\\\\\')" in js and ".replace(/;/g, '\\\\;')" in js
          and ".replace(/,/g, '\\\\,')" in js and ".replace(/\\r\\n|\\r|\\n/g, '\\\\n')" in js
          and "limit = 75" in js and "limit = 74" in js and "var crlf = '\\r\\n';" in js,
          "escape/fold patterns")
    check("v8 app.js print button calls window.print() and print sheet carries only company/rank/rival/wrong questions/memo",
          "try { window.print(); } catch (e)" in js and "print-sheet-wrong" in js and "print-sheet-memo" in js
          and "print-sheet-rival" in js and "print-sheet__title" in js)
    v8_css_needs = [".rehearsal", ".rehearsal__steps", ".stepcard", ".stepcard__num", ".stepcard__title", ".stepcard__btn",
                    ".actionrow", ".action__note", ".action__msg", ".cheatsheet", ".cheatsheet__row", ".cheatsheet__ol",
                    ".print-sheet", "@media print", "@page", "size: A4", "#print-sheet", "#result-view > *:not(#print-sheet)",
                    ".print-sheet__head", ".print-sheet__memo", ".print-sheet__foot"]
    missing_v8_css = [n for n in v8_css_needs if n not in css]
    check("v8 styles.css adds rehearsal course, result action row/cheatsheet and the @media print A4 1-page layout",
          not missing_v8_css, missing_v8_css)
    css_code_v7 = re.sub(r"/\*.*?\*/", "", css, flags=re.S).lower()
    check("v7 styles.css keeps the minimal tone (no gradients / neon / glass / dashed / serif)",
          "gradient" not in css_code_v7 and "backdrop-filter" not in css_code_v7 and "dashed" not in css_code_v7
          and "noto serif" not in css_code_v7, "forbidden css found")

    readme_v8_needs = {
        "v8 title": "(v8)",
        "v8 gallery heading": "v8 스크린샷 갤러리",
        "v8 home": "docs/screenshots/v8-home-1280x800.png",
        "v8 result": "docs/screenshots/v8-result-1280x800.png",
        "v8 result mobile": "docs/screenshots/v8-result-mobile-390x844.png",
        "v8 print": "docs/screenshots/v8-print-a4-794x1123.png",
        "downloads home": "downloads/v8-home-desktop.png",
        "downloads result": "downloads/v8-result-desktop.png",
        "downloads result mobile": "downloads/v8-result-mobile.png",
        "section 163": "## 163개 정적 페이지와 3분 리허설 코스 (v8)",
        "163 pages": "163개 HTML",
        "163 urls": "163개 URL",
        "144 brands": "144개 브랜드",
        "brand path example": "/c/orgs-companies/sk-hynix/",
        "course title": "오늘 밤 3분 리허설 코스",
        "random button": "랜덤 실전 질문 1개 먼저 보기",
        "ics title": "[면접 복습]",
        "ics ext": ".ics",
        "ics fields": "DTSTART",
        "cheatsheet copy": "치트시트 복사",
        "print button": "1장 인쇄하기",
        "print media": "@media print",
        "A4": "A4",
        "card link": "회사 페이지",
        "v7 gallery kept": "v7 스크린샷 갤러리",
        "v6 gallery kept": "v6 스크린샷 갤러리",
        "local server": "python3 -m http.server 8000 -d dist",
        "api paths count": "API 경로 9개",
        "error 4 kinds": "오류 처리 4종",
        "AI disclosure": "Pickle",
        "attribution": "출처: GenRank.com",
        "weekly workflow": ".github/workflows/weekly-snapshot.yml",
        "weekly schedule": "매주 월요일 03:00 KST",
    }
    missing_readme_v8 = [k for k, needle in readme_v8_needs.items() if needle not in readme]
    check("v8 README: top summary + v8 gallery + 163 pages/rehearsal section + .ics/cheatsheet/A4 print + API 9 paths + weekly workflow",
          not missing_readme_v8, missing_readme_v8)
    top20 = "\n".join(readme.splitlines()[:20])
    top_needs = {
        "one-line definition": "면접 전날",
        "3분 리허설": "3분 리허설",
        "live url": "https://ahnhyojune1234.github.io/ai-blind-draft/",
        "run command": "python3 -m http.server 8000 -d dist",
        ".ics calendar": ".ics",
        "A4 cheatsheet": "치트시트",
        "163 urls": "163개",
        "weekly workflow": ".github/workflows/weekly-snapshot.yml",
        "weekly schedule": "매주 월요일 03:00 KST",
        "api count": "API 경로 9개",
        "api runs": "/api/v2/runs",
        "api methodology": "/api/v2/methodology",
        "api models": "/api/v2/models",
        "api categories": "/api/v2/categories",
        "api rankings": "/api/v2/categories/{key}/rankings",
        "api history": "/api/v2/categories/{key}/history",
        "api matrix": "/api/v2/categories/{key}/matrix",
        "api graph": "/api/v2/categories/{key}/graph",
        "api questions": "/api/v2/categories/{key}/questions",
        "attribution": "출처: GenRank.com",
    }
    missing_top = [k for k, needle in top_needs.items() if needle not in top20]
    check("v8 README top 20 lines: one-line definition, live URL, run command, API 9 paths one-line summary, .ics + A4 cheatsheet + 163 URLs + weekly workflow",
          not missing_top, missing_top)
    i_v8_gal = readme.find("docs/screenshots/v8-home-1280x800.png")
    i_v7_gal = readme.find("docs/screenshots/v7-home-1280x800.png")
    i_v6_gal = readme.find("docs/screenshots/v6-home-desktop.png")
    i_v8_sec = readme.find("## 163개 정적 페이지와 3분 리허설 코스 (v8)")
    check("v8 README layout: v8 summary + v8 gallery sit above v7/v6 galleries, design system and the feature table; 163-page v8 section sits before the feature table",
          readme.startswith("# ") and "(v8)" in readme[:120] and i_summary != -1
          and i_summary < i_v8_gal < i_v7_gal < i_v6_gal < i_design < i_feat and 0 < i_v8_sec < i_feat,
          (i_summary, i_v8_gal, i_v7_gal, i_v6_gal, i_design, i_feat, i_v8_sec))
    v8_shots = {
        "v8-home-1280x800.png": (1280, 800),
        "v8-result-1280x800.png": (1280, 800),
        "v8-result-mobile-390x844.png": (390, 844),
        "v8-print-a4-794x1123.png": (794, 1123),
    }
    v8_shot_bad = []
    for fname, dims in v8_shots.items():
        fp = ROOT / "docs" / "screenshots" / fname
        sz = png_size(fp) if fp.exists() else None
        if sz != dims:
            v8_shot_bad.append((fname, sz))
    ws_downloads = ROOT.parents[1] / "downloads"
    if ws_downloads.is_dir():
        # Workspace-only delivery folder (not committed): verify the v8 copies when present.
        for fname in ("v8-home-desktop.png", "v8-result-desktop.png", "v8-result-mobile.png"):
            fp = ws_downloads / fname
            if not fp.exists():
                v8_shot_bad.append(("downloads/" + fname, None))
    check("v8 screenshots exist at exact sizes in docs/screenshots (1280×800 desktop, 390×844 mobile, 794×1123 A4 print) + downloads/v8-*.png when in workspace",
          not v8_shot_bad, v8_shot_bad)
    check("v7 dist has 144 brand index pages + home + 18 categories and no leftover Korean/non-ASCII slug folders",
          sum(1 for _p in (DIST / "c").glob("*/*/index.html")) == 144
          and all(p.parent.name.isascii() for p in (DIST / "c").glob("*/*/index.html")), "brand folder count/slug")

    # ------------------------------------------------------------------ v9 checks
    # v9 ①: error / empty states are dedicated functions grouped in one clearly-commented
    # section of src/app.js — the README 「오류·빈 상태 처리 (실제 코드 위치)」 table maps 1:1.
    v9_js_handlers = [
        "v9: 오류·빈 상태 전용 핸들러",
        "function showLoadingNotice()",
        "function showCompanyLoadingPanel(q)",
        "function showCompanyNotFoundPanel(q)",
        "function showSnapshotFailureNotice(message)",
        "function showSnapshotFormatErrorNotice()",
        "function showStorageDisabledPanel()",
        "function showEmptyRivalsBlock(block)",
        "최신 스냅샷을 확인하는 중이에요…",
        "회사를 찾지 못했어요.",
        "최신 스냅샷 확인 실패 — ",
        "저장 기능을 쓸 수 없어요.",
        "이번 주에는 뚜렷한 동반 언급 상대가 없어요.",
        "if (!STORE_OK) showStorageDisabledPanel();",
        "showCompanyLoadingPanel(q);",
        "showCompanyNotFoundPanel(q);",
        "showLoadingNotice();",
        "showSnapshotFailureNotice((err && err.message)",
        "showSnapshotFormatErrorNotice();",
        "showEmptyRivalsBlock(b2);",
    ]
    missing_v9_handlers = [n for n in v9_js_handlers if n not in js]
    check("v9 app.js: 4 error/empty-state handlers are dedicated commented functions (로딩 showLoadingNotice/showCompanyLoadingPanel · 없는 회사 showCompanyNotFoundPanel · 스냅샷 실패 showSnapshotFailureNotice/showSnapshotFormatErrorNotice · localStorage showStorageDisabledPanel · 빈 상태 showEmptyRivalsBlock)",
          not missing_v9_handlers, missing_v9_handlers)
    check("v9 app.js error handlers stay snapshot-derived (no hardcoded data, fetch() still 1 PAGE.dataPath call)",
          not any(x in js for x in ("2026-12-20", "SK하이닉스", "Samsung Electronics", "160.1"))
          and js.count("fetch(") == 1 and "PAGE.dataPath" in js, js.count("fetch("))
    # v9 ②: result top 3-cell GenRank summary strip
    v9_summary_needs = [
        "result-summary", "summary3", "이 회사에서 확인한 GenRank 실측 요약",
        "이번 주 순위·점수", "1위 경쟁사 · 동반 언급", "지난주 대비 변동",
        "summary-rank", "summary-rival", "summary-delta", "sumcell__main",
        "dataInsight(cat, brand)", "sdText(ins.sd)", "tr.short", "resultEl.appendChild(sum)",
    ]
    missing_v9_sum = [n for n in v9_summary_needs if n not in js]
    i_sum_append = js.find("resultEl.appendChild(sum);")
    i_core = js.find("b1.id = 'block-core'")
    check("v9 app.js: result top 3-cell strip 「이 회사에서 확인한 GenRank 실측 요약」 (#result-summary: 이번 주 순위·점수 / 1위 경쟁사 · 동반 언급 / 지난주 대비 변동) from dataInsight + sdText + trendInfo, placed right after .result__head before #block-core",
          not missing_v9_sum and 0 < i_sum_append < i_core, (missing_v9_sum, i_sum_append, i_core))
    v9_css_needs = [".summary3", ".summary3__head", ".summary3__grid", ".sumcell", ".sumcell__label", ".sumcell__main", ".sumcell__sub", "#summary-rank"]
    missing_v9_css = [n for n in v9_css_needs if n not in css]
    check("v9 styles.css adds the 3-cell result summary (.summary3/.sumcell) with mobile 1+2 layout",
          not missing_v9_css, missing_v9_css)
    # v9 ③: crisp first-fold home (1-line subtitle, compact top spacing, cards stay above the rehearsal course)
    check("v9 home first fold: hero subtitle is the compressed 1-line sentence and the old long sentence is gone",
          "회사를 고르면 4문제 30초 — 핵심 사업·경쟁사·면접 포인트." in idx_vt
          and "지원할 회사를 고르면 4문제로 핵심 특징·경쟁사·면접 질문을 외울 수 있어요." not in idx_vt)
    check("v9 home first fold: compact top spacing CSS (topbar 12px · hero 18/12 · prep hub 10px · picker 8px) keeps the 6 company cards at the top of the first viewport; rehearsal course stays below the grid",
          ".topbar { padding-top: 12px; }" in css and ".hero { padding: 18px 0 12px; }" in css
          and "margin: 0 0 10px; padding: 9px 14px;" in css
          and idx_html.find('id="panel-company"') < idx_html.find('id="rehearsal-course"')
          and idx_html.find('id="rehearsal-course"') < idx_html.find('id="quiz-view"'))
    sitemap_v9 = (DIST / "sitemap.xml").read_text(encoding="utf-8")
    check("v9 build keeps 163 static HTML pages (home 1 + topics 18 + brands 144) + sitemap.xml 163 URLs",
          sum(1 for _p in DIST.rglob("index.html")) == 163 and sitemap_v9.count("<loc>") == 163,
          (sum(1 for _p in DIST.rglob("index.html")), sitemap_v9.count("<loc>")))

    # v9 README: error table with real code locations, .ics sample + print screenshot, v9 gallery
    readme_v9_needs = {
        "v9 version": "(v9)",
        "v9 gallery heading": "v9 스크린샷 갤러리",
        "v9 home": "docs/screenshots/v9-home-desktop.png",
        "v9 result desktop": "docs/screenshots/v9-result-desktop.png",
        "v9 result mobile": "docs/screenshots/v9-result-mobile.png",
        "v9 error state": "docs/screenshots/v9-error-state.png",
        "downloads v9 home": "downloads/v9-home-desktop.png",
        "downloads v9 result": "downloads/v9-result-desktop.png",
        "downloads v9 result mobile": "downloads/v9-result-mobile.png",
        "downloads v9 error state": "downloads/v9-error-state.png",
        "v9 error table heading": "## v9 오류·빈 상태 처리 (실제 코드 위치)",
        "fn loading": "showLoadingNotice()",
        "fn company loading": "showCompanyLoadingPanel(q)",
        "fn not found": "showCompanyNotFoundPanel(q)",
        "fn snapshot failure": "showSnapshotFailureNotice(message)",
        "fn snapshot format": "showSnapshotFormatErrorNotice()",
        "fn storage": "showStorageDisabledPanel()",
        "fn empty rivals": "showEmptyRivalsBlock(block)",
        "code file": "`src/app.js`",
        "loading text": "최신 스냅샷을 확인하는 중이에요…",
        "not found text": "회사를 찾지 못했어요.",
        "snapshot fail text": "최신 스냅샷 확인 실패",
        "storage text": "저장 기능을 쓸 수 없어요.",
        "playwright evidence": "test_playwright.py",
        "ics sample begin": "BEGIN:VCALENDAR",
        "ics sample summary": "SUMMARY:[면접 복습] SK하이닉스 30초 리허설",
        "ics sample dtstart": "DTSTART:20261225T223000Z",
        "ics sample desc": "DESCRIPTION:",
        "ics sample file": "downloads/v9-sample-review.ics",
        "print screenshot": "docs/screenshots/v8-print-a4-794x1123.png",
        "v9 summary title": "이 회사에서 확인한 GenRank 실측 요약",
        "v9 summary cell1": "이번 주 순위·점수",
        "v9 summary cell2": "1위 경쟁사 · 동반 언급",
        "v9 summary cell3": "지난주 대비 변동",
        "v9 first fold": "첫 뷰포트",
        "v9 section": "## v9에서 바꾼 것",
    }
    missing_readme_v9 = [k for k, needle in readme_v9_needs.items() if needle not in readme]
    check("v9 README: error/empty-state table (src/app.js function names + screen copy + Playwright evidence), real .ics 10-line sample + A4 print screenshot, v9 gallery + v9 changes",
          not missing_readme_v9, missing_readme_v9)
    i_v9_gal = readme.find("docs/screenshots/v9-home-desktop.png")
    i_v9_sec = readme.find("## v9 오류·빈 상태 처리 (실제 코드 위치)")
    i_v9_chg = readme.find("## v9에서 바꾼 것")
    check("v9 README layout: v9 gallery sits above the v8 gallery; v9 changes/error-table sections sit before the feature table",
          readme.startswith("# ") and "(v9)" in readme[:120] and i_summary < i_v9_gal < i_v8_gal
          and 0 < i_v9_chg < i_feat and 0 < i_v9_sec < i_feat,
          (i_summary, i_v9_gal, i_v8_gal, i_v9_chg, i_v9_sec, i_feat))
    v9_shots = {
        "v9-home-desktop.png": (1280, 800),
        "v9-result-desktop.png": (1280, 800),
        "v9-result-mobile.png": (390, 844),
        "v9-error-state.png": (1280, 800),
    }
    v9_shot_bad = []
    for fname, dims in v9_shots.items():
        fp = ROOT / "docs" / "screenshots" / fname
        sz = png_size(fp) if fp.exists() else None
        if sz != dims:
            v9_shot_bad.append((fname, sz))
    if ws_downloads.is_dir():
        for fname in ("v9-home-desktop.png", "v9-result-desktop.png", "v9-result-mobile.png", "v9-error-state.png"):
            fp = ws_downloads / fname
            if not fp.exists():
                v9_shot_bad.append(("downloads/" + fname, None))
    check("v9 screenshots exist at exact sizes in docs/screenshots (home 1280×800 · result desktop 1280×800 · result mobile 390×844 · error state 1280×800) + downloads/v9-*.png when in workspace",
          not v9_shot_bad, v9_shot_bad)

    return print_report()


def print_report() -> int:
    failed = [r for r in results if not r[1]]
    for name, ok, detail in results:
        if not ok:
            print(f"FAIL  {name}" + (f"  -> {detail}" if detail else ""))
    print(f"\nverify_site: {len(results) - len(failed)}/{len(results)} checks passed, {len(failed)} failed")
    if failed:
        return 1
    print("OK — dist/ is clean: no secrets, valid snapshot + profiles, 18 category quiz pages, OG 1200x630, sitemap/robots/404.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
