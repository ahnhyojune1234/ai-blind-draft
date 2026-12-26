#!/usr/bin/env python3
"""Static site builder for 「반씩 살기」 v16 (GenRank 개발 트랙 0249).

Builds dist/ from:
  data/snapshot.json   GenRank.com API v2 real measurements (6 life-conflict categories, week 2026-12-20)
  src/content.json    8 life-conflict questions, rules, presets (no real-data claims)
  src/app.js, src/styles.css

Pages:
  index.html                       interactive 3-minute agreement app + static content
  situations/<area>.html           8 life-conflict situation pages (unique title/description/FAQ/JSON-LD)
  c/<category>.html                6 GenRank measured category pages
  c/<category>/<brand>.html        48 GenRank brand detail pages
  guide/how-it-works.html          how it works + privacy
  404.html, sitemap.xml, robots.txt, og/*.png, favicon.svg, .nojekyll
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import urllib.parse
from pathlib import Path
from urllib.parse import quote, urlparse

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
DATA = ROOT / "data"
DIST = ROOT / "dist"

sys_path_ok = True
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
import og_images  # noqa: E402

SITE = {
    "name": "반씩 살기",
    "base_url": "https://ahnhyojune1234.github.io/ai-blind-draft/",
    "repo_url": "https://github.com/ahnhyojune1234/ai-blind-draft",
    "contest_name": "GenRank.com 개발·영상 공모전 2027",
    "contest_url": "https://www.genrank.com/ko-kr/contest",
    "track": "개발 트랙",
    "participant": "0249",
    "maker": "안효준",
}


def esc(s) -> str:
    return html.escape(str(s), quote=True)


def q(path: str) -> str:
    return quote(path, safe="/")


def load_inputs():
    snapshot = json.loads((DATA / "snapshot.json").read_text(encoding="utf-8"))
    content = json.loads((SRC / "content.json").read_text(encoding="utf-8"))
    cfg_path = ROOT / "site.config.json"
    if cfg_path.exists():
        cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
        SITE.update({k: v for k, v in cfg.items() if v})
    return snapshot, content


def safe_name(s: str) -> str:
    s = str(s).strip().lower()
    s = re.sub(r"\s+", "-", s)
    s = re.sub(r"[^0-9a-z가-힣-]", "-", s)
    s = re.sub(r"-+", "-", s).strip("-")
    return s


def build_brand_files(snapshot: dict) -> dict:
    files: dict = {}
    for c in snapshot["categories"]:
        used = {"index", "brands"}
        for b in c["brands"]:
            base = safe_name(b["slug"]) or f"brand-{b['rank']}"
            if len(base) > 48 or base in used:
                base = f"brand-{b['rank']:02d}"
            name = base
            n = 2
            while name in used:
                name = f"{base}-{n}"
                n += 1
            used.add(name)
            files[(c["key"], b["rank"])] = name + ".html"
    return files


def change_short(b: dict) -> str:
    if b.get("is_new") or b.get("previous_rank") is None:
        return "새 진입"
    ch = b.get("rank_change") or 0
    if ch > 0:
        return f"{ch}계단 상승"
    if ch < 0:
        return f"{-ch}계단 하락"
    return "순위 유지"


def change_long(b: dict) -> str:
    prev = b.get("previous_rank")
    if prev is None:
        return f"이번 주 새 진입 · {b['rank']}위"
    if b["rank_change"] > 0:
        return f"지난주 {prev}위 → 이번 주 {b['rank']}위 ({b['rank_change']}계단 상승)"
    if b["rank_change"] < 0:
        return f"지난주 {prev}위 → 이번 주 {b['rank']}위 ({-b['rank_change']}계단 하락)"
    return f"지난주 {b['rank']}위 유지"


def fmt_score(x) -> str:
    return f"{x:.1f}"


# ---------------------------------------------------------------- conflict math (mirrors src/app.js)
def _round_half_up(x: float) -> int:
    return int(x + 0.5)


def _fmt_hours(d: float) -> str:
    h = int(d + 1e-9)
    m = int(round((d - h) * 60))
    return f"{h}시간 {m}분" if m else f"{h}시간"


def pair_line(area: dict, ia: int, ib: int) -> str:
    sa = area["options"][ia]["short"]
    sb = area["options"][ib]["short"]
    if ia == ib:
        return f"{area['title']} — 둘 다 '{sa}'로 같아요"
    if area["id"] == "sleep":
        d = abs(area["options"][ia]["axis"] - area["options"][ib]["axis"])
        return f"취침 시간 {_fmt_hours(d)} 차 — '{sa}' vs '{sb}'"
    if area["id"] == "temp":
        dt = _round_half_up(abs(area["options"][ia]["axis"] - area["options"][ib]["axis"]))
        return f"희망 온도 {dt}°C 차 — {sa} vs {sb}"
    return f"{area['title']} — '{sa}' vs '{sb}'"


def compute_pair(content: dict, a_arr: list, b_arr: list) -> dict:
    areas = content["areas"]
    weights = content["weights"]
    items = []
    for k, area in enumerate(areas):
        ia = (a_arr[k] or 1) - 1
        ib = (b_arr[k] or 1) - 1
        axes = [o["axis"] for o in area["options"]]
        mn, mx = min(axes), max(axes)
        dist = 0 if mx == mn else _round_half_up(abs(axes[ia] - axes[ib]) / (mx - mn) * 100)
        w = weights.get(area["id"], 1)
        items.append({"area": area, "idx": k, "dist": dist, "ia": ia, "ib": ib,
                      "line": pair_line(area, ia, ib), "weighted": dist * w})
    wsum = sum(weights.get(it["area"]["id"], 1) for it in items)
    score = _round_half_up(sum(it["weighted"] for it in items) / wsum)
    ordered = sorted(items, key=lambda it: (-it["weighted"], it["idx"]))
    if score <= 15:
        band = "거의 똑같아요 — 규칙 없이도 잘 맞는 사이"
    elif score <= 35:
        band = "조금만 맞추면 편한 사이"
    elif score <= 60:
        band = "규칙이 필요한 사이"
    else:
        band = "합의서가 꼭 필요한 사이"
    return {"score": score, "band": band, "items": items, "top": ordered[:3]}


def summary_li(it: dict) -> str:
    strong = it["dist"] >= 50
    cls = "is-strong" if strong else "is-mild"
    tag = "tag tag-hot" if strong else "tag tag-mute"
    return (f'<li class="{cls}"><span class="{tag}">{esc(it["area"]["nav"])}</span>'
            f'<span class="sum-line">{esc(it["line"])}</span></li>')


def floor_plan_svg(hot_ids=None) -> str:
    """Hand-drawn SVG floor plan of a two-person room. Each conflict area is a <g data-zone>
    group that app.js toggles with .is-hot (stamp red #B03A2E). hot_ids bakes the initial
    highlighted zones into the static HTML (for the default sample roommate)."""
    svg = """<svg class="plan" viewBox="0 0 440 330" role="img" aria-label="우리 방 평면도 — 부딪히는 구역 3곳을 붉은색으로 표시">
<title>우리 방 평면도</title>
<path class="plan-wall" d="M100 306 H24 V24 H416 V306 H54"/>
<line class="plan-wall" x1="54" y1="306" x2="54" y2="264"/>
<path class="plan-door" d="M54 264 A42 42 0 0 1 96 306"/>
<g class="zone" data-zone="temp">
  <rect class="zone-bg" x="96" y="24" width="316" height="46"/>
  <rect class="plan-obj" x="112" y="18" width="80" height="10"/>
  <line class="plan-thin" x1="112" y1="23" x2="192" y2="23"/>
  <text class="plan-caption" x="152" y="46" text-anchor="middle">창문</text>
  <rect class="plan-obj" x="308" y="30" width="84" height="22"/>
  <path class="plan-thin" d="M318 58 q6 -4 12 0 t12 0 M344 58 q6 -4 12 0 t12 0 M370 58 q6 -4 12 0 t12 0"/>
  <text class="plan-caption" x="350" y="45" text-anchor="middle">에어컨</text>
  <g class="zone-tag"><rect x="204" y="36" width="58" height="18"/><text x="233" y="49.5">냉난방</text></g>
</g>
<g class="zone" data-zone="sleep">
  <rect class="zone-bg" x="30" y="72" width="104" height="126"/>
  <rect class="zone-bg" x="306" y="72" width="104" height="126"/>
  <rect class="plan-obj" x="34" y="96" width="72" height="96"/>
  <rect class="plan-obj" x="38" y="100" width="64" height="22"/>
  <line class="plan-thin" x1="34" y1="130" x2="106" y2="130"/>
  <text class="plan-caption" x="70" y="172" text-anchor="middle">침대 1</text>
  <circle class="plan-obj" cx="122" cy="108" r="7"/>
  <line class="plan-thin" x1="114" y1="122" x2="130" y2="122"/>
  <rect class="plan-obj" x="334" y="96" width="72" height="96"/>
  <rect class="plan-obj" x="338" y="100" width="64" height="22"/>
  <line class="plan-thin" x1="334" y1="130" x2="406" y2="130"/>
  <text class="plan-caption" x="370" y="172" text-anchor="middle">침대 2</text>
  <circle class="plan-obj" cx="318" cy="108" r="7"/>
  <line class="plan-thin" x1="310" y1="122" x2="326" y2="122"/>
  <g class="zone-tag"><rect x="34" y="76" width="68" height="18"/><text x="68" y="89.5">수면·조명</text></g>
</g>
<g class="zone" data-zone="budget">
  <rect class="zone-bg" x="170" y="72" width="100" height="60"/>
  <rect class="plan-obj" x="178" y="98" width="84" height="26"/>
  <line class="plan-thin" x1="178" y1="111" x2="262" y2="111"/>
  <text class="plan-caption" x="220" y="115" text-anchor="middle">공용 선반</text>
  <g class="zone-tag"><rect x="178" y="76" width="44" height="18"/><text x="200" y="89.5">예산</text></g>
</g>
<g class="zone" data-zone="clean">
  <rect class="zone-bg" x="138" y="134" width="164" height="64"/>
  <text class="plan-ghost" x="220" y="172" text-anchor="middle">공용 바닥</text>
  <g class="zone-tag"><rect x="142" y="137" width="44" height="18"/><text x="164" y="150.5">청소</text></g>
</g>
<g class="zone" data-zone="noise">
  <rect class="zone-bg" x="30" y="204" width="104" height="48"/>
  <rect class="plan-obj" x="38" y="228" width="80" height="18"/>
  <rect class="plan-obj" x="46" y="230" width="14" height="14"/>
  <circle class="plan-thin" cx="53" cy="237" r="4"/>
  <path class="plan-thin" d="M66 232 q5 5 0 10 M71 229 q8 8 0 16"/>
  <g class="zone-tag"><rect x="34" y="207" width="44" height="18"/><text x="56" y="220.5">소음</text></g>
</g>
<g class="zone" data-zone="chores">
  <rect class="zone-bg" x="146" y="204" width="164" height="68"/>
  <rect class="plan-obj" x="168" y="228" width="28" height="20"/>
  <line class="plan-thin" x1="164" y1="228" x2="200" y2="228"/>
  <rect class="plan-obj" x="260" y="228" width="28" height="20"/>
  <line class="plan-thin" x1="261" y1="229" x2="287" y2="247"/>
  <line class="plan-thin" x1="287" y1="229" x2="261" y2="247"/>
  <text class="plan-caption" x="182" y="262" text-anchor="middle">쓰레기통</text>
  <text class="plan-caption" x="274" y="262" text-anchor="middle">빨래 바구니</text>
  <g class="zone-tag"><rect x="150" y="207" width="80" height="18"/><text x="190" y="220.5">빨래·쓰레기</text></g>
</g>
<g class="zone" data-zone="food">
  <rect class="zone-bg" x="322" y="204" width="88" height="68"/>
  <rect class="plan-obj" x="334" y="228" width="64" height="20"/>
  <rect class="plan-obj" x="356" y="214" width="16" height="12"/>
  <path class="plan-thin" d="M359 214 q5 -6 10 0"/>
  <text class="plan-caption" x="366" y="262" text-anchor="middle">배달 탁자</text>
  <g class="zone-tag"><rect x="326" y="207" width="44" height="18"/><text x="348" y="220.5">야식</text></g>
</g>
<g class="zone" data-zone="guest">
  <rect class="zone-bg" x="30" y="256" width="104" height="46"/>
  <rect class="plan-obj plan-mat" x="44" y="282" width="76" height="14"/>
  <g class="zone-tag"><rect x="34" y="259" width="66" height="18"/><text x="67" y="272.5">손님·귀가</text></g>
</g>
</svg>"""
    for zid in (hot_ids or []):
        svg = svg.replace(f'<g class="zone" data-zone="{zid}">', f'<g class="zone is-hot" data-zone="{zid}">')
    return svg


class Site:
    def __init__(self, snapshot: dict, content: dict):
        self.snapshot = snapshot
        self.content = content
        self.base_url = SITE["base_url"].rstrip("/") + "/"
        self.base_path = urlparse(self.base_url).path or "/"
        self.week = snapshot["week_start"]
        self.edition = snapshot["edition"]
        self.method = snapshot["methodology_version"]
        self.areas = content["areas"]
        self.area_by_id = {a["id"]: a for a in self.areas}
        self.cats = {c["key"]: c for c in snapshot["categories"]}
        self.brand_files = build_brand_files(snapshot)
        self.og: dict = {}
        self.pages: list[dict] = []

    # ---------------------------------------------------------------- helpers
    def abs_url(self, rel: str) -> str:
        return self.base_url + q(rel)

    def area_category(self, area: dict) -> dict | None:
        key = area.get("category")
        return self.cats.get(key) if key else None

    def area_brand_link(self, area: dict, brand: dict, prefix: str) -> str:
        key = area["category"]
        return f"{prefix}c/{q(key)}/{q(self.brand_files[(key, brand['rank'])])}"

    # ---------------------------------------------------------------- chrome
    def head(self, *, rel: str, title: str, desc: str, og_rel: str, prefix: str, extra: str = "") -> str:
        url = self.abs_url(rel)
        og_url = self.base_url + q(og_rel)
        return f"""<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="반씩 살기">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(og_url)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og_url)}">
<link rel="icon" href="{prefix}favicon.svg" type="image/svg+xml">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Hahmlet:wght@600;700;800;900&amp;display=swap">
<link rel="stylesheet" href="{prefix}assets/styles.css">
{extra}"""

    def header(self, prefix: str) -> str:
        return f"""<a class="skip" href="#main">본문으로 건너뛰기</a>
<header class="site-head">
  <div class="wrap head-in">
    <a class="brand" href="{prefix}index.html">반씩 살기</a>
    <nav class="head-nav" aria-label="주요 메뉴">
      <a href="{prefix}index.html#start">3분 합의서</a>
      <a href="{prefix}index.html#situations">상황별 규칙</a>
      <a href="{prefix}index.html#data">실측 카테고리</a>
      <a href="{prefix}guide/how-it-works.html">사용 안내</a>
    </nav>
  </div>
</header>"""

    def footer(self, prefix: str) -> str:
        method_url = self.snapshot.get("methodology_url", "https://www.genrank.com/methodology?hl=ko")
        return f"""<footer class="site-foot">
  <div class="wrap foot-in">
    <p class="foot-brand">반씩 살기 — 기숙사·자취 첫 입주 전날 밤, 둘이 3분 만에 쓰는 방 규칙 합의서</p>
    <p class="small">GenRank 실측 데이터: GenRank.com API v2 · 측정 주 {esc(self.week)} (제{esc(self.edition)}주) · 측정 방법 v{esc(self.method)} · <a href="{esc(method_url)}" target="_blank" rel="noopener">방법론</a> · 출처: GenRank.com</p>
    <p class="small">순위와 지수는 GenRank.com이 매주 측정한 값이고, 금액은 사용자가 직접 넣는 참고용 값이에요. 응답은 서버로 보내지 않고 링크에만 담겨요.</p>
    <p class="small"><a href="{prefix}guide/how-it-works.html">사용 안내와 개인정보</a></p>
  </div>
</footer>"""

    def page(self, *, rel: str, title: str, desc: str, og_rel: str, body: str, prefix: str,
             extra_head: str = "", body_class: str = "", script: str = "") -> str:
        self.pages.append({"rel": rel, "title": title, "desc": desc})
        return f"""<!doctype html>
<html lang="ko">
<head>
{self.head(rel=rel, title=title, desc=desc, og_rel=og_rel, prefix=prefix, extra=extra_head)}
</head>
<body class="{body_class}">
{self.header(prefix)}
<main id="main">
{body}
</main>
{self.footer(prefix)}
{script}
</body>
</html>
"""

    # ---------------------------------------------------------------- home
    def build_home_og(self) -> str:
        return self.og["home"]

    def home_body(self) -> str:
        c = self.content
        brand = c["brand"]
        presets = c["presets"]
        hero_preset = next((p for p in presets if p["id"] == "owl"), presets[0])
        hero_pair = compute_pair(c, c["baseline"]["answers"], hero_preset["answers"])
        preset_buttons = []
        for p in presets:
            on = p["id"] == hero_preset["id"]
            preset_buttons.append(
                f'<button type="button" class="preset{" is-active" if on else ""}" id="preset-{esc(p["id"])}" '
                f'data-preset="{esc(p["id"])}" aria-pressed="{"true" if on else "false"}">'
                f'<span class="preset-tag">{esc(p["tag"])}</span>'
                f'<span class="preset-name">{esc(p["name"])}</span></button>'
            )
        hero_summary = "".join(summary_li(it) for it in hero_pair["top"])
        plan = floor_plan_svg([it["area"]["id"] for it in hero_pair["top"]])
        sit_html = []
        for a in self.areas:
            sit_html.append(
                f'<li><a class="sit-link" href="situations/{esc(a["id"])}.html">'
                f'<span class="sit-name">{esc(a["title"])}</span>'
                f'<span class="sit-hint">{esc(a["hint"])}</span></a></li>'
            )
        data_html = []
        for cat in self.snapshot["categories"]:
            top3 = ", ".join(b["name"] for b in cat["brands"][:3])
            data_html.append(
                f'<li><a class="cat-link" href="c/{esc(cat["key"])}.html">'
                f'<span class="cat-name">{esc(cat["name"])}</span>'
                f'<span class="cat-top">1위 {esc(cat["brands"][0]["name"])} · 상위 {len(cat["brands"])}개: {esc(top3)}</span>'
                f'<span class="cat-meta">GenRank 실측 · {esc(cat["week_start"])} 측정</span></a></li>'
            )
        app_state = {
            "brand": brand,
            "weights": c["weights"],
            "areas": [
                {k: a[k] for k in ("id", "title", "nav", "question", "hint", "category",
                                   "options", "rules", "budgetDefault", "demoPreset") if k in a}
                | ({"noCategoryNote": a["noCategoryNote"]} if a.get("noCategoryNote") else {})
                for a in self.areas
            ],
            "presets": c["presets"],
            "baseline": c["baseline"],
            "planSvg": floor_plan_svg(),
            "meta": {"week": self.week, "edition": self.edition, "methodology": self.method,
                     "snapshotUrl": "data/snapshot.json", "basePath": self.base_path},
        }
        inline = json.dumps(app_state, ensure_ascii=False).replace("</", "<\\/")
        return f"""<div id="home-view">
<section class="hero">
  <div class="wrap hero-grid">
    <div class="hero-copy">
      <p class="kicker">기숙사 · 자취 첫 입주 전날 밤</p>
      <h1 class="hero-title">반씩 살기</h1>
      <p class="hero-sub">입주 전날 밤, 둘이 3분 만에 끝내는 방 규칙 합의서</p>
      <p class="hero-line">{esc(brand["oneLiner"])}</p>
      <div class="hero-actions">
        <a class="btn btn-primary" id="start-btn" href="#start">내 답 고르기 시작 · 3분</a>
        <a class="btn" href="#board">이번 달 체크판</a>
      </div>
      <p class="hero-note">로그인 없이, 답은 링크에만 담겨요.</p>
    </div>
    <div class="hero-demo" id="hero-demo">
      <p class="kicker hero-demo-kicker">혼자 10초 만에 체험하기 — 샘플 룸메를 눌러 보세요</p>
      <div class="hero-plan" id="hero-plan">{plan}</div>
      <div class="hero-presets" role="group" aria-label="샘플 룸메 고르기">{''.join(preset_buttons)}</div>
      <div class="hero-readout" aria-live="polite">
        <p class="hero-score-row"><span class="hero-score" id="hero-score">{hero_pair["score"]}</span><span class="hero-score-den"> / 100</span><span class="hero-band" id="hero-band">{esc(hero_pair["band"])}</span></p>
        <ol class="hero-summary" id="hero-summary">{hero_summary}</ol>
        <p class="hero-open"><a class="btn btn-primary" id="agree-open" href="#demo={esc(hero_preset["id"])}">이 룸메와 합의서 열기</a></p>
      </div>
    </div>
  </div>
</section>

<section class="block" id="how">
  <div class="wrap">
    <h2>이렇게 3분이면 끝나요</h2>
    <ol class="steps">
      <li><span class="step-no">1</span><div><strong>내 답 8개 고르기</strong><p>수면·청소·소음·야식·냉난방·손님·예산·당번을 4지선다로 고릅니다. 30초면 돼요.</p></div></li>
      <li><span class="step-no">2</span><div><strong>링크를 복사해 룸메에게 보내기</strong><p>고른 답은 서버가 아니라 링크 안에만 담겨요. 룸메가 링크를 열면 내 답이 그대로 보여요.</p></div></li>
      <li><span class="step-no">3</span><div><strong>룸메가 답하면 합의서 완성</strong><p>부딪히는 3곳과 충돌 점수, GenRank 실측 타협 후보, 규칙 선택, 서명란 있는 합의서 PNG, 당번·재점검 캘린더(.ics), 이번 달 체크판까지 한 번에 나와요.</p></div></li>
    </ol>
  </div>
</section>

<section class="block" id="situations">
  <div class="wrap">
    <h2>어디서 부딪히나요 — 상황별 방 규칙 8가지</h2>
    <p class="lead">각 상황 페이지에서 흔한 갈등과 바로 쓸 수 있는 타협 규칙, GenRank 실측 후보를 볼 수 있어요.</p>
    <ul class="sit-list">{''.join(sit_html)}</ul>
  </div>
</section>

<section class="block" id="data">
  <div class="wrap">
    <h2>GenRank.com 실측 생활 카테고리</h2>
    <p class="lead">GenRank.com API v2에서 {esc(self.week)} 측정 주(제{esc(self.edition)}주) 순위를 그대로 가져왔어요. 생활 갈등과 이어지는 6개 카테고리의 상위 8개 브랜드를 타협 후보로 보여 드려요.</p>
    <ul class="cat-list">{''.join(data_html)}</ul>
    <p class="small">출처: GenRank.com · 측정 방법 v{esc(self.method)} · 각 카테고리 페이지에서 전체 순위와 5주 추이를 볼 수 있어요.</p>
  </div>
</section>

<section class="block block-guide">
  <div class="wrap">
    <h2>처음 보셨나요?</h2>
    <p class="lead">링크·합의서·캘린더 파일이 어떻게 만들어지는지, 답이 어디에 저장되는지 <a href="guide/how-it-works.html">사용 안내</a>에서 확인하세요.</p>
  </div>
</section>
</div>

<div id="app" class="app" hidden></div>
<script id="bs-state" type="application/json">{inline}</script>
<script src="assets/app.js" defer></script>
"""

    def build_home(self) -> None:
        body = self.home_body()
        title = "반씩 살기 — 기숙사·자취 첫 입주 전날 밤, 3분 방 규칙 합의서"
        desc = "서로 다른 생활 패턴 8가지를 고르면 부딪히는 3곳, 타협 규칙, 서명란 있는 방 규칙 합의서 PNG, 청소·쓰레기 당번 캘린더(.ics), 이번 달 체크판까지 3분 만에 만들어 드려요. GenRank.com 실측 생활 카테고리 후보 포함."
        out = self.page(rel="index.html", title=title, desc=desc, og_rel=self.og["home"],
                        body=body, prefix="", body_class="page-home")
        (DIST / "index.html").write_text(out, encoding="utf-8")

    # ---------------------------------------------------------------- situations
    def build_situations(self) -> None:
        for i, area in enumerate(self.areas):
            rel = f"situations/{area['id']}.html"
            prefix = "../"
            cat = self.area_category(area)
            og_rel = self.og[f"situation:{area['id']}"]
            intro = "\n".join(f"      <p>{esc(p)}</p>" for p in area["intro"])
            conflicts = "\n".join(f"      <li>{esc(x)}</li>" for x in area["commonConflicts"])
            rules = "\n".join(f"      <li>{esc(x)}</li>" for x in area["rules"])
            faq_items = "\n".join(
                f'      <details class="faq"><summary>{esc(f["q"])}</summary><p>{esc(f["a"])}</p></details>'
                for f in area["faq"]
            )
            if cat:
                cand = []
                for b in cat["brands"][:3]:
                    cand.append(
                        f'<li class="rank-row"><a class="rank-name" href="{prefix}c/{esc(cat["key"])}/{q(self.brand_files[(cat["key"], b["rank"])])}">{esc(b["name"])}</a>'
                        f'<span class="rank-meta">{b["rank"]}위 · 지수 {fmt_score(b["score"])} · {esc(change_short(b))}</span>'
                        f'<a class="src-link" href="{esc(b["gr_url"])}" target="_blank" rel="noopener">GenRank.com 원본 ↗</a></li>'
                    )
                data_block = f"""  <section class="data-block" id="genrank">
    <h2>GenRank 실측 — {esc(cat["name"])} (측정 주 {esc(cat["week_start"])})</h2>
    <p>{esc(cat["tagline"])}. 아래는 이번 주 상위 3개 브랜드예요. 실제 가격이 아닌 참고 후보로만 봐 주세요.</p>
    <ol class="rank-list">{''.join(cand)}</ol>
    <p class="small">출처: GenRank.com · 측정 주 {esc(cat["week_start"])} (제{esc(self.edition)}주) · <a href="{prefix}c/{esc(cat["key"])}.html">{esc(cat["name"])} 상위 {len(cat["brands"])}개 전체 순위 보기</a></p>
  </section>
"""
            else:
                data_block = f"""  <section class="data-block" id="genrank">
    <h2>예산은 규칙과 반반 분담으로</h2>
    <p>{esc(area.get("noCategoryNote", ""))} 금액은 사용자가 직접 넣는 참고용 값이에요.</p>
  </section>
"""
            others = "\n".join(
                f'<li><a href="{esc(o["id"])}.html">{esc(o["title"])}</a></li>'
                for o in self.areas if o["id"] != area["id"]
            )
            ld = {
                "@context": "https://schema.org",
                "@graph": [
                    {
                        "@type": "FAQPage",
                        "mainEntity": [
                            {"@type": "Question", "name": f["q"],
                             "acceptedAnswer": {"@type": "Answer", "text": f["a"]}}
                            for f in area["faq"]
                        ],
                    },
                    {
                        "@type": "BreadcrumbList",
                        "itemListElement": [
                            {"@type": "ListItem", "position": 1, "name": "반씩 살기", "item": self.abs_url("index.html")},
                            {"@type": "ListItem", "position": 2, "name": area["title"], "item": self.abs_url(rel)},
                        ],
                    },
                ],
            }
            extra = f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>\n'
            body = f"""<div class="wrap doc">
  <nav class="crumb" aria-label="위치"><a href="../index.html">반씩 살기</a><span>/</span><span>상황별 방 규칙</span><span>/</span><span>{esc(area["title"])}</span></nav>
  <article>
    <p class="kicker">상황별 방 규칙</p>
    <h1>{esc(area["title"])}</h1>
    <div class="lead">{intro}</div>

    <section>
      <h2>이런 순간에 부딪혀요</h2>
      <ul class="conflict-list">
{conflicts}
      </ul>
    </section>

    <section>
      <h2>3분 합의서에 넣을 타협 규칙 3가지</h2>
      <ol class="rule-list">
{rules}
      </ol>
      <p class="cta-inline"><a class="btn btn-primary" href="../index.html#demo={esc(area.get("demoPreset", "owl"))}">이 상황을 샘플 룸메로 10초 만에 체험하기</a></p>
    </section>

{data_block}
    <section>
      <h2>자주 묻는 질문</h2>
{faq_items}
    </section>

    <section class="cta-box">
      <h2>우리 방 규칙도 3분 만에 정해 보세요</h2>
      <p>8개 질문에 답하면 부딪히는 3곳, 타협 규칙, 서명란 있는 방 규칙 합의서 PNG, 청소·쓰레기 당번과 1개월 뒤 재점검 캘린더(.ics)를 바로 만들어 드려요.</p>
      <a class="btn btn-primary" href="../index.html#start">내 답 고르기 시작</a>
    </section>

    <nav class="others" aria-label="다른 상황">
      <h2>다른 생활 갈등 상황</h2>
      <ul>{others}</ul>
    </nav>
  </article>
</div>
"""
            out = self.page(rel=rel, title=f"{area['seoTitle']} | 반씩 살기", desc=area["seoDescription"],
                            og_rel=og_rel, body=body, prefix=prefix, extra_head=extra,
                            body_class="page-doc")
            p = DIST / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(out, encoding="utf-8")

    # ---------------------------------------------------------------- categories
    def build_categories(self) -> None:
        prefix = "../"
        for cat in self.snapshot["categories"]:
            rel = f"c/{cat['key']}.html"
            key = cat["key"]
            og_rel = self.og[f"cat:{key}"]
            rows = []
            for b in cat["brands"]:
                bfile = self.brand_files[(key, b["rank"])]
                rows.append(
                    f'<li class="rank-row"><span class="rank-no">{b["rank"]}</span>'
                    f'<a class="rank-name" href="{prefix}c/{esc(key)}/{q(bfile)}">{esc(b["name"])}</a>'
                    f'<span class="rank-meta">지수 {fmt_score(b["score"])} · {esc(change_short(b))}</span>'
                    f'<a class="src-link" href="{esc(b["gr_url"])}" target="_blank" rel="noopener">GenRank.com 원본 ↗</a></li>'
                )
            qs = "".join(
                f'<li><a href="{esc(qq["gr_url"])}" target="_blank" rel="noopener">{esc(qq["text"])}</a></li>'
                for qq in cat["questions"]
            )
            area_links = "".join(
                f'<li><a href="{prefix}situations/{esc(a["id"])}.html">{esc(a["title"])}</a></li>'
                for a in self.areas if a.get("category") == key
            )
            by_week = cat["history_weeks"]
            head_cells = "".join(f"<th>{esc(w[5:].replace('-', '.'))}</th>" for w in by_week)
            trs = []
            for b in cat["brands"][:8]:
                cells = "".join(
                    f"<td>{h['rank'] if h['rank'] is not None else '-'}</td>" for h in b["history"]
                )
                trs.append(f'<tr><th scope="row">{esc(b["name"])}</th>{cells}</tr>')
            top = cat["brands"][0]
            body = f"""<div class="wrap doc">
  <nav class="crumb" aria-label="위치"><a href="../index.html">반씩 살기</a><span>/</span><span>GenRank 실측</span><span>/</span><span>{esc(cat["name"])}</span></nav>
  <article>
    <p class="kicker">GenRank 실측 · 측정 주 {esc(cat["week_start"])} (제{esc(self.edition)}주)</p>
    <h1>{esc(cat["name"])} GenRank 실측 순위</h1>
    <p class="lead">{esc(cat["tagline"])}. GenRank.com API v2가 {esc(cat["week_start"])} 측정 주에 집계한 <strong>{esc(cat["name"])}</strong> 카테고리 상위 {len(cat["brands"])}개 브랜드예요. 전체 {cat["ranked_total"]}개 중 상위권만 추렸어요.</p>
    <p class="small">출처: GenRank.com · 측정 방법 v{esc(str(cat["methodology_version"]))} · 지난 측정 주 {esc(str(cat["previous_week"]))} · <a href="{esc(cat["gr_url"])}" target="_blank" rel="noopener">GenRank.com 카테고리 원본 ↗</a></p>

    <section>
      <h2>이번 주 상위 {len(cat["brands"])}개</h2>
      <ol class="rank-list">{''.join(rows)}</ol>
      <p class="small">1위 {esc(top["name"])} (지수 {fmt_score(top["score"])}) — {esc(change_long(top))}. 지수는 GenRank.com이 매주 산출하는 순위 점수예요.</p>
    </section>

    <section>
      <h2>5주 순위 추이</h2>
      <div class="table-wrap">
      <table class="rank-table">
        <thead><tr><th>브랜드</th>{head_cells}</tr></thead>
        <tbody>{''.join(trs)}</tbody>
      </table>
      </div>
      <p class="small">각 칸은 해당 측정 주의 순위예요. '-'는 그 주에 상위 8위 밖이었던 경우예요.</p>
    </section>

    <section>
      <h2>사람들이 AI에게 묻는 질문</h2>
      <ul class="q-list">{qs}</ul>
      <p class="small">GenRank.com에 공개된 질문 원문이에요. 질문을 누르면 GenRank.com 페이지로 이동해요.</p>
    </section>

    <section>
      <h2>이 카테고리가 쓰이는 생활 갈등</h2>
      <ul class="link-list">{area_links}</ul>
    </section>

    <section class="cta-box">
      <h2>이 후보를 우리 방 타협안에 넣어 보세요</h2>
      <p>8개 질문에 답하면 부딪히는 3곳을 골라, 이 카테고리의 상위 브랜드를 공용 구매·서비스 후보로 보여 드리고 반반 분담 예산까지 계산해 드려요.</p>
      <a class="btn btn-primary" href="../index.html#start">내 답 고르기 시작</a>
    </section>
  </article>
</div>
"""
            title = f"{cat['name']} GenRank 실측 순위 ({self.week}) — 룸메 생활 갈등 후보 | 반씩 살기"
            desc = f"{cat['name']} GenRank 실측 {self.week} 측정 주 상위 {len(cat['brands'])}개 브랜드. 1위 {top['name']}부터 5주 순위 추이와 사람들이 묻는 질문까지. 기숙사·자취 룸메의 생활 갈등을 3분 합의서로 정리해 보세요."
            out = self.page(rel=rel, title=title, desc=desc, og_rel=og_rel, body=body, prefix=prefix,
                            body_class="page-doc")
            p = DIST / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(out, encoding="utf-8")

            # brand pages
            for b in cat["brands"]:
                self.build_brand(cat, b)

    def build_brand(self, cat: dict, b: dict) -> None:
        key = cat["key"]
        prefix = "../../"
        bfile = self.brand_files[(key, b["rank"])]
        rel = f"c/{key}/{bfile}"
        og_rel = self.og[f"brand:{key}:{b['rank']}"]
        areas = [a for a in self.areas if a.get("category") == key]
        area_names = " · ".join(a["title"] for a in areas) if areas else cat["name"]
        hist_rows = "".join(
            f'<tr><th scope="row">{esc(h["week_start"])}</th><td>{h["rank"] if h["rank"] is not None else "-"}</td>'
            f'<td>{fmt_score(h["score"]) if h["score"] is not None else "-"}</td></tr>'
            for h in b["history"]
        )
        area_links = "".join(
            f'<li><a href="{prefix}situations/{esc(a["id"])}.html">{esc(a["title"])} — 타협 규칙 보기</a></li>'
            for a in areas
        )
        prev_b = next((x for x in cat["brands"] if x["rank"] == b["rank"] - 1), None)
        next_b = next((x for x in cat["brands"] if x["rank"] == b["rank"] + 1), None)
        nav_links = []
        if prev_b:
            nav_links.append(f'<a href="{prefix}c/{esc(key)}/{q(self.brand_files[(key, prev_b["rank"])])}">← {prev_b["rank"]}위 {esc(prev_b["name"])}</a>')
        if next_b:
            nav_links.append(f'<a href="{prefix}c/{esc(key)}/{q(self.brand_files[(key, next_b["rank"])])}">{next_b["rank"]}위 {esc(next_b["name"])} →</a>')
        body = f"""<div class="wrap doc">
  <nav class="crumb" aria-label="위치"><a href="../../index.html">반씩 살기</a><span>/</span><a href="../../index.html#data">GenRank 실측</a><span>/</span><a href="../{esc(key)}.html">{esc(cat["name"])}</a><span>/</span><span>{esc(b["name"])}</span></nav>
  <article>
    <p class="kicker">GenRank 실측 · {esc(cat["name"])} · 측정 주 {esc(cat["week_start"])}</p>
    <h1>{esc(b["name"])}</h1>
    <p class="lead"><strong>{esc(cat["name"])}</strong> 카테고리 GenRank 실측 {b["rank"]}위 · 지수 {fmt_score(b["score"])} · {esc(change_long(b))}. 이번 주 {esc(self.week)} 측정 주(제{esc(self.edition)}주) 기준이에요.</p>

    <dl class="facts">
      <div><dt>이번 주 순위</dt><dd>{b["rank"]}위 / 전체 {cat["ranked_total"]}개</dd></div>
      <div><dt>지수</dt><dd>{fmt_score(b["score"])}</dd></div>
      <div><dt>지난주</dt><dd>{esc(change_long(b))}</dd></div>
      <div><dt>측정 주</dt><dd>{esc(b["history"][-1]["week_start"])} (제{esc(self.edition)}주)</dd></div>
    </dl>
    <p class="small">출처: GenRank.com · <a href="{esc(b["gr_url"])}" target="_blank" rel="noopener">GenRank.com 원본 페이지 보기 ↗</a> · <a href="../{esc(key)}.html">{esc(cat["name"])} 전체 순위</a></p>

    <section>
      <h2>5주 순위 추이</h2>
      <div class="table-wrap">
      <table class="rank-table">
        <thead><tr><th>측정 주</th><th>순위</th><th>지수</th></tr></thead>
        <tbody>{hist_rows}</tbody>
      </table>
      </div>
    </section>

    <section>
      <h2>우리 방 타협 후보로 쓰려면</h2>
      <p>{esc(b["name"])}은(는) GenRank.com이 {esc(cat["week_start"])} 측정 주에 집계한 <strong>{esc(cat["name"])}</strong> 상위 브랜드예요. {esc(area_names)} 갈등이 있을 때 공용 구매·서비스 후보로 올려 두고, 반반 분담 예산에서 1인 부담 금액을 확인해 보세요.</p>
      <ul class="link-list">{area_links}</ul>
      <p class="small">이 페이지의 순위·지수는 GenRank.com 실측 값이고, 가격 정보는 포함되어 있지 않아요. 금액은 사용자가 직접 넣는 참고용 값이에요.</p>
    </section>

    <section class="cta-box">
      <h2>이 후보를 우리 방 합의서에 넣어 보세요</h2>
      <p>8개 질문에 답하면 부딪히는 3곳, 타협 규칙, 서명란 있는 합의서 PNG와 당번 캘린더(.ics)까지 바로 만들어 드려요.</p>
      <a class="btn btn-primary" href="../../index.html#start">내 답 고르기 시작</a>
    </section>

    <nav class="rank-nav" aria-label="이웃 순위">{' '.join(nav_links)}</nav>
  </article>
</div>
"""
        title = f"{b['name']} — {cat['name']} GenRank {b['rank']}위 ({cat['week_start']}) | 반씩 살기"
        desc = f"{b['name']}이(가) GenRank.com {cat['week_start']} 측정 주 {cat['name']} 카테고리에서 {b['rank']}위(지수 {fmt_score(b['score'])})를 기록했어요. 5주 순위 추이와 룸메 생활 갈등 타협 후보로 쓰는 방법을 확인하세요."
        out = self.page(rel=rel, title=title, desc=desc, og_rel=og_rel, body=body, prefix=prefix,
                        body_class="page-doc")
        p = DIST / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(out, encoding="utf-8")

    # ---------------------------------------------------------------- guide
    def build_guide(self) -> None:
        rel = "guide/how-it-works.html"
        prefix = "../"
        body = f"""<div class="wrap doc">
  <nav class="crumb" aria-label="위치"><a href="../index.html">반씩 살기</a><span>/</span><span>사용 안내</span></nav>
  <article>
    <p class="kicker">사용 안내</p>
    <h1>3분 합의서 쓰는 방법</h1>
    <p class="lead">반씩 살기는 기숙사·자취 첫 입주 전날 밤, 룸메 둘이 생활 패턴을 맞추는 방 규칙 합의서를 3분 만에 만드는 웹 도구예요. 로그인도, 서버 저장도 없어요.</p>

    <section>
      <h2>1. 내 답 8개 고르기</h2>
      <p>수면 시간과 조명, 청소 주기와 정리 기준, 소음·통화·알람, 야식·배달·요리, 냉난방 온도, 손님 초대와 귀가 시간, 공용 물건 예산 감각, 빨래·쓰레기 당번 선호 — 8가지 질문에 4지선다로 답해요.</p>
    </section>

    <section>
      <h2>2. 내 응답 링크를 룸메에게 보내기</h2>
      <p>답을 고르면 선택한 값이 링크 주소의 # 뒤에만 담겨요. 링크를 복사해 룸메에게 보내면, 룸메가 그 링크를 열었을 때 내 답이 그대로 불러와져요. 서버에 답을 저장하지 않아요.</p>
      <p>룸메 답이 도착하면 두 사람의 답을 합쳐 충돌 점수(0~100)와 가장 크게 부딪히는 3곳을 계산해요. 같은 기기에 같이 앉아서 이어서 답하는 방법도 있어요.</p>
    </section>

    <section>
      <h2>3. 결과 화면에서 나오는 것</h2>
      <ul class="link-list">
        <li>충돌 포인트 3줄 요약과 충돌 점수</li>
        <li>부딪히는 3개 영역의 타협 규칙 선택기 (영역마다 3가지 선택)</li>
        <li>GenRank.com 실측 카테고리의 공용 구매·서비스 후보 3개 (측정 주와 GenRank.com 원본 링크 포함)</li>
        <li>반반 분담 예산 계산기 — 금액은 사용자가 직접 넣는 참고용 값이에요</li>
        <li>서명란 있는 방 규칙 합의서 PNG 저장</li>
        <li>매주 청소·쓰레기 당번 캘린더 파일(.ics) 저장</li>
        <li>1개월 뒤 재점검 알림(.ics) 저장</li>
        <li>이번 달 당번·규칙 체크판 (이 기기의 저장소에 저장)</li>
      </ul>
    </section>

    <section>
      <h2>데이터 구분 — GenRank 실측과 사용자 입력</h2>
      <p><strong>GenRank 실측:</strong> {esc(self.week)} 측정 주(제{esc(self.edition)}주) GenRank.com API v2에서 받은 카테고리 순위·지수·주간 추이·질문 문구예요. 측정 방법 v{esc(self.method)} 기준이며, 6개 카테고리의 상위 8개 브랜드를 보여 드려요. 출처: GenRank.com.</p>
      <p><strong>사용자 입력:</strong> 8개 질문에 대한 두 사람의 답, 타협 규칙 선택, 이름, 반반 분담 예산 금액은 사용자가 직접 넣는 값이에요. 금액은 참고용 기본값일 뿐 실제 가격이 아니에요.</p>
    </section>

    <section>
      <h2>개인정보</h2>
      <p>답은 서버로 전송되지 않아요. 내 응답 링크에 담긴 값은 링크를 받은 사람이면 누구나 볼 수 있으니, 신뢰하는 룸메에게만 보내세요. 이번 달 체크판은 이 기기의 브라우저 저장소(localStorage)에만 남아요.</p>
    </section>

    <section class="cta-box">
      <h2>지금 시작해 보세요</h2>
      <p>질문에 답하지 않고 먼저 결과를 보고 싶다면 첫 화면의 샘플 룸메 3종을 눌러 보세요.</p>
      <a class="btn btn-primary" href="../index.html#start">내 답 고르기 시작</a>
      <a class="btn" href="../index.html#demo=owl">야행성 룸메로 체험하기</a>
    </section>
  </article>
</div>
"""
        out = self.page(rel=rel, title="사용 안내 — 링크·합의서·캘린더·개인정보 | 반씩 살기",
                        desc="반씩 살기의 3분 합의서 사용 방법. 8개 질문, 내 응답 링크에 답을 담는 방식, 합의서 PNG, .ics 당번·재점검 캘린더, 이번 달 체크판, GenRank 실측과 사용자 입력의 구분, 개인정보를 안내해요.",
                        og_rel=self.og["guide"], body=body, prefix=prefix, body_class="page-doc")
        p = DIST / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(out, encoding="utf-8")

    # ---------------------------------------------------------------- 404 / misc
    def build_404(self) -> None:
        bp = self.base_path
        body = f"""<div class="wrap doc doc-404">
  <p class="kicker">404</p>
  <h1>페이지를 찾을 수 없어요</h1>
  <p class="lead">주소가 바뀌었거나 잘못 입력된 것 같아요. 첫 화면으로 돌아가 다시 시작해 주세요.</p>
  <p class="cta-inline"><a class="btn btn-primary" href="{esc(bp)}index.html">첫 화면으로 가기</a> <a class="btn" href="{esc(bp)}index.html#start">3분 합의서 시작하기</a></p>
</div>
"""
        out = self.page(rel="404.html", title="페이지를 찾을 수 없어요 | 반씩 살기",
                        desc="찾으려는 페이지가 없어요. 반씩 살기 첫 화면에서 3분 방 규칙 합의서를 다시 시작해 보세요.",
                        og_rel=self.og["home"], body=body, prefix=bp, body_class="page-doc")
        (DIST / "404.html").write_text(out, encoding="utf-8")

    def build_misc(self) -> None:
        # favicon
        (DIST / "favicon.svg").write_text(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
            '<rect width="64" height="64" fill="#FAF9F6"/>'
            '<rect x="12" y="12" width="40" height="40" fill="none" stroke="#181816" stroke-width="3"/>'
            '<path d="M32 12 A20 20 0 0 0 32 52 Z" fill="#181816"/>'
            '</svg>\n', encoding="utf-8")
        # .nojekyll
        (DIST / ".nojekyll").write_text("", encoding="utf-8")
        # robots
        (DIST / "robots.txt").write_text(
            f"User-agent: *\nAllow: /\n\nSitemap: {self.base_url}sitemap.xml\n", encoding="utf-8")
        # sitemap
        today = dt.date.today().isoformat()
        rows = []
        for pg in self.pages:
            if pg["rel"] == "404.html":
                continue
            rows.append(
                f"  <url>\n    <loc>{esc(self.abs_url(pg['rel']))}</loc>\n"
                f"    <lastmod>{today}</lastmod>\n    <changefreq>weekly</changefreq>\n"
                f"    <priority>{'1.0' if pg['rel'] == 'index.html' else '0.7'}</priority>\n  </url>"
            )
        sitemap = (
            '<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
            + "\n".join(rows) + "\n</urlset>\n"
        )
        (DIST / "sitemap.xml").write_text(sitemap, encoding="utf-8")

    # ---------------------------------------------------------------- main build
    def build(self) -> None:
        if DIST.exists():
            for child in DIST.iterdir():
                if child.is_dir():
                    import shutil
                    shutil.rmtree(child)
                else:
                    child.unlink()
        DIST.mkdir(parents=True, exist_ok=True)
        # assets
        (DIST / "assets").mkdir(parents=True, exist_ok=True)
        (DIST / "assets" / "styles.css").write_text((SRC / "styles.css").read_text(encoding="utf-8"), encoding="utf-8")
        (DIST / "assets" / "app.js").write_text((SRC / "app.js").read_text(encoding="utf-8"), encoding="utf-8")
        # snapshot for client fetch (same data + brand page path for candidate links)
        client_snapshot = json.loads(json.dumps(self.snapshot))
        for c in client_snapshot["categories"]:
            for b in c["brands"]:
                b["page"] = f"c/{c['key']}/{quote(self.brand_files[(c['key'], b['rank'])])}"
        (DIST / "data").mkdir(parents=True, exist_ok=True)
        (DIST / "data" / "snapshot.json").write_text(
            json.dumps(client_snapshot, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

        # OG images
        self.og = og_images.render_all(self.snapshot, self.content, DIST, self.base_url, self.brand_files)

        self.build_home()
        self.build_situations()
        self.build_categories()
        self.build_guide()
        self.build_404()
        self.build_misc()


def main() -> int:
    snapshot, content = load_inputs()
    site = Site(snapshot, content)
    site.build()
    htm = len(list(DIST.rglob("*.html")))
    print(f"dist built: {htm} HTML pages, {len(list((DIST / 'og').glob('*.png')))} OG images")
    print(f"week {site.week} (제{site.edition}주) · {len(snapshot['categories'])} categories · "
          f"{sum(len(c['brands']) for c in snapshot['categories'])} brands")
    return 0


if __name__ == "__main__":
    sys.exit(main())
