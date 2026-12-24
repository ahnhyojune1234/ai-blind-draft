#!/usr/bin/env python3
"""Build the static site (dist/) for 「면접 전날, 3분 실전 훈련 — AI 면접 퀴즈」 v11
from data/snapshot.json (real GenRank.com API v2 data, 0 API calls at build time)
+ src/company_profiles.json (curated public company summaries and practice interview prompts).

v11 = v9/v10의 163개 정적 URL(홈 1 + 주제 18 + 브랜드 144)과 미니멀 UI를 그대로 유지하며,
체험을 「면접 전날, 3분 실전 훈련」으로 재정리:
  * 홈: 면접 전날, 3분 실전 훈련 · 회사를 고르면 핵심 3턴 훈련 → 나만의 1분 답변 피드백 → D-day 복습 일정(.ics)까지
  * 3턴 실전 훈련 (1턴 경쟁사 차별화 → 2턴 시장 관심도·핵심 사실 → 3턴 실전 질문 답변) + 내 면접 피드백 리포트(면접 준비도 %)
  * ?challenge={slug}&sync={pct}&turns={correct} 친구 도전장 · 1080×1350 피드백 카드 PNG
  * 선택 모드 「심화 50문제+ → 최종 모의면접 피드백」 (기본 3턴은 그대로 즉시 시작)

Outputs:
    dist/index.html                    homepage: company picker + 3분 실전 훈련 + 심화 50문제+
    dist/c/{key}/index.html            one interview page per category (18)
    dist/c/{key}/{slug}/index.html     one static fact + interview page per brand (144)
    dist/og/home.png|svg, {key}.png|svg
    dist/sitemap.xml (163 URLs), dist/robots.txt, dist/404.html, dist/favicon.svg
    dist/assets/styles.css, dist/assets/app.js
    dist/data/snapshot.json, dist/data/company_profiles.json

All internal links are relative so the build works both at
https://ahnhyojune1234.github.io/ai-blind-draft/ and with a local
`python3 -m http.server 8000 -d dist`.
"""
from __future__ import annotations

import datetime as dt
import html
import json
import re
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SNAPSHOT_PATH = ROOT / "data" / "snapshot.json"
PROFILES_PATH = ROOT / "src" / "company_profiles.json"
CONFIG_PATH = ROOT / "site.config.json"
SRC = ROOT / "src"
DIST = ROOT / "dist"

# Homepage tabs: 「기업」 = orgs-companies (without the tobacco brand),
# 「AI·테크」 = AI assistants + telcos + banks.
HOMEPAGE_CATEGORY_KEYS = [
    "orgs-companies",
    "software-ai-assistants",
    "services-telecom-mobile",
    "services-financial-banks",
]
BANNED_PICKER_KEYWORDS = ("필립모리스", "KT&G", "BAT", "담배")
FORBIDDEN_COPY = ("더 자주 " + "추천",)


def _fw(*codes):
    return "".join(chr(c) for c in codes)


# Old framing phrases kept as code points so this file never contains the literal copy.
FORBIDDEN_FRAMING = (
    "AI " + _fw(0xD3B8, 0xD5A5), "AI 인식 " + _fw(0xD3B8, 0xD5A5),
    _fw(0xBD88, 0xC77C, 0xCE58), _fw(0xD569, 0xC758),
    "6곳 " + _fw(0xBE44, 0xAD50), "더 많이 " + _fw(0xB5A0, 0xC62C),
    _fw(0xBE44, 0xAD50) + " 대시보드", _fw(0xBA74, 0xC811, 0xAD00) + " vs 나",
    _fw(0xBE14, 0xB77C, 0xC778, 0xB4DC), _fw(0xC2F1, 0xD06C, 0xB85C, 0xC728),
)
TAKEAWAY_DISCLAIMER = (
    "AI 언급 순위·경쟁사·언급 지표는 GenRank.com API 실측(측정 주 {week} · 방법론 v{ver})이며, "
    "핵심 사업·연습 질문은 공개 정보 기반 참고용입니다."
)

# Short clean labels for the 18 topic directory.
SHORT_NAMES = {
    "orgs-companies": "기업 및 회사",
    "activities-learning": "학습 및 스킬 개발",
    "software-ai-assistants": "AI 어시스턴트",
    "products-electronics-phones": "스마트폰",
    "services-telecom-mobile": "이동통신",
    "services-financial-banks": "은행",
    "software-entertainment-live": "라이브 스트리밍",
    "content-gaming-esports": "e스포츠",
    "content-gaming-mobile": "모바일 게임",
    "software-entertainment-videostreaming": "영상 스트리밍",
    "services-restaurant-brands": "외식 프랜차이즈",
    "places-cafes": "카페·베이커리",
    "products-food-coffee": "커피",
    "services-food": "음식 배달·밀키트",
    "services-travel-airlines": "항공사",
    "places-travel-attractions": "관광 명소",
    "services-fitness-gyms": "헬스장",
    "software-ecommerce-shopping": "쇼핑 앱",
}


def esc(value) -> str:
    return html.escape(str(value), quote=True)


def fmt1(x: float) -> str:
    return f"{x:.1f}"


def short_date(week_start: str) -> str:
    """2026-12-20 -> 12.20 (tiny top-bar source date)."""
    try:
        _, m, d = week_start.split("-")
        return f"{int(m)}.{int(d)}"
    except Exception:
        return week_start


def dir_label(cat: dict) -> str:
    return SHORT_NAMES.get(cat["key"], cat["name"])


def json_for_script(obj) -> str:
    return json.dumps(obj, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def has_batchim(word: str) -> bool:
    """Korean 은/는 particle helper (matches src/app.js parity helper)."""
    if not word:
        return False
    ch = word[-1]
    code = ord(ch)
    if 0xAC00 <= code <= 0xD7A3:
        return (code - 0xAC00) % 28 != 0
    return True


def with_particle(word: str, vowel_form: str, cons_form: str) -> str:
    return word + (cons_form if has_batchim(word) else vowel_form)


# --------------------------------------------------------------------------- #
# Snapshot helpers (MUST stay identical to src/app.js)
# --------------------------------------------------------------------------- #
def prev_rank_of(brand: dict):
    if brand.get("previous_rank") is not None:
        return brand["previous_rank"]
    for h in reversed(brand["history"][:-1]):
        if h.get("rank") is not None:
            return h["rank"]
    return None


def trend_word(brand: dict) -> str:
    prev = prev_rank_of(brand)
    if prev is None:
        return "신규"
    if brand["rank"] < prev:
        return "상승"
    if brand["rank"] > prev:
        return "하락"
    return "유지"


def co_mentions_for(cat: dict, brand: dict) -> list[dict]:
    """Top 1-2 real co-mentioned names from GenRank co_pairs (+ co_top fallback)."""
    out: list[dict] = []
    seen: set[str] = set()
    bid = brand["id"]
    pairs = []
    for e in cat.get("co_pairs", []):
        if e["a"] == bid:
            pairs.append((e["answers"], e["b_name"]))
        elif e["b"] == bid:
            pairs.append((e["answers"], e["a_name"]))
    pairs.sort(key=lambda x: (-x[0], x[1]))
    for answers, name in pairs:
        if name and name not in seen and name != brand["name"]:
            out.append({"name": name, "answers": answers})
            seen.add(name)
    ct = brand.get("co_top")
    if ct and ct.get("name") and ct["name"] not in seen:
        out.append({"name": ct["name"], "answers": ct.get("answers", 0)})
        seen.add(ct["name"])
    return out[:2]


# --------------------------------------------------------------------------- #
# v7 snapshot helpers — same math as src/app.js (data insight, spread, trend4)
# --------------------------------------------------------------------------- #
def mmdd(week_start: str) -> str:
    try:
        _, m, d = str(week_start).split("-")
        return f"{int(m)}.{int(d):02d}"
    except Exception:
        return str(week_start)


def trend_info(brand: dict) -> dict:
    prev = prev_rank_of(brand)
    rank = brand["rank"]
    if prev is None:
        return {"kind": "new", "word": "신규", "long": f"이번 주 {rank}위로 신규 진입"}
    if rank < prev:
        return {"kind": "up", "word": "상승", "long": f"지난주 {prev}위 → 이번 주 {rank}위 상승"}
    if rank > prev:
        return {"kind": "down", "word": "하락", "long": f"지난주 {prev}위 → 이번 주 {rank}위 하락"}
    return {"kind": "same", "word": "유지", "long": f"지난주와 같은 {rank}위 유지"}


def score_delta_of(brand: dict):
    h = brand.get("history") or []
    if len(h) < 2:
        return None
    cur, prev = h[-1], h[-2]
    if cur.get("score") is None or prev.get("score") is None:
        return None
    return {"delta": cur["score"] - prev["score"], "prev": prev["score"], "cur": cur["score"], "week": cur.get("week_start")}


def sd_text(sd) -> str:
    if not sd:
        return "—"
    if sd["delta"] > 0.05:
        return "▲ " + fmt1(sd["delta"]) + "점"
    if sd["delta"] < -0.05:
        return "▼ " + fmt1(abs(sd["delta"])) + "점"
    return "유지 0.0점"


def ai_spread_of(brand: dict):
    """AI 6곳 언급 분포 — matches src/app.js aiSpreadOf()."""
    lst = [s for s in (brand.get("surfaces") or [])
           if s and isinstance(s.get("mentions"), (int, float)) and s.get("label")]
    if len(lst) < 2:
        return None
    total = sum(s["mentions"] for s in lst)
    avg = total / len(lst)
    max_s, min_s = lst[0], lst[0]
    for s in lst:
        if s["mentions"] > max_s["mentions"]:
            max_s = s
        if s["mentions"] < min_s["mentions"]:
            min_s = s
    active = sum(1 for s in lst if s["mentions"] >= avg)
    spread = max_s["mentions"] - min_s["mentions"]
    line = (f"AI {len(lst)}곳 모두 {max_s['mentions']}회 언급 (차이 0건)" if spread == 0 else
            f"AI {len(lst)}곳 중 {active}곳은 적극 언급, {len(lst) - active}곳은 상대적으로 낮음 (격차 {spread}건)")
    detail = ("AI별 언급 횟수가 같아 차이가 없어요." if spread == 0 else
              f"가장 많이 {max_s['label']} {max_s['mentions']}회 · 가장 적게 {min_s['label']} {min_s['mentions']}회")
    return {"total": len(lst), "active": active, "low": len(lst) - active, "spread": spread,
            "max": max_s, "min": min_s, "avg": avg, "list": lst, "line": line, "detail": detail}


def delta4_text(d: float) -> str:
    if d > 0.05:
        return "+" + fmt1(d) + "점"
    if d < -0.05:
        return "-" + fmt1(abs(d)) + "점"
    return "0.0점"


def trend4_of(brand: dict):
    """Last 4 measured weeks of brand.history[] — matches src/app.js trend4Of()."""
    h = [p for p in (brand.get("history") or [])
         if p and isinstance(p.get("score"), (int, float)) and p.get("week_start")]
    if len(h) < 2:
        return None
    pts = h[-4:]
    first, last = pts[0], pts[-1]
    delta = last["score"] - first["score"]
    return {"points": pts, "first": first, "last": last, "delta": delta,
            "range": f"{fmt1(first['score'])} → {fmt1(last['score'])}",
            "delta_text": delta4_text(delta),
            "weeks": [mmdd(p["week_start"]) for p in pts],
            "seq": " → ".join(f"{mmdd(p['week_start'])} {fmt1(p['score'])}" for p in pts)}


def spark_geometry(pts: list[dict], W: int = 260, H: int = 54, pad_x: int = 10, pad_top: int = 12, pad_bottom: int = 10):
    scores = [p["score"] for p in pts]
    lo, hi = min(scores), max(scores)
    span = hi - lo
    inner_w = W - pad_x * 2
    inner_h = H - pad_top - pad_bottom
    coords = []
    for i, p in enumerate(pts):
        x = pad_x + inner_w / 2 if len(pts) <= 1 else pad_x + (inner_w * i) / (len(pts) - 1)
        y = pad_top + inner_h * (1 - (p["score"] - lo) / span) if span > 0.0001 else pad_top + inner_h / 2
        coords.append({"x": round(x, 1), "y": round(y, 1), "score": p["score"], "week": p["week_start"]})
    return {"W": W, "H": H, "padX": pad_x, "coords": coords, "min": lo, "max": hi}


def spark_svg_static(t4: dict) -> str:
    g = spark_geometry(t4["points"])
    aria = ("최근 4주 점수 추세: " + " → ".join(f"{mmdd(p['week_start'])} {fmt1(p['score'])}점" for p in t4["points"])
            + f" ({t4['delta_text']})")
    pts = " ".join(f"{c['x']},{c['y']}" for c in g["coords"])
    dot_parts = []
    last = len(g["coords"]) - 1
    for i, c in enumerate(g["coords"]):
        cls = "spark__dot is-last" if i == last else "spark__dot"
        r = 3.8 if i == last else 3
        dot_parts.append(
            f'<circle class="{cls}" cx="{c["x"]}" cy="{c["y"]}" r="{r}" stroke-width="2"></circle>')
    dots = "".join(dot_parts)
    return (f'<svg viewBox="0 0 {g["W"]} {g["H"]}" role="img" focusable="false" aria-label="{esc(aria)}">'
            f'<line class="spark__base" x1="{g["padX"]}" x2="{g["W"] - g["padX"]}" y1="{g["H"] - 6}" y2="{g["H"] - 6}" stroke-width="1"></line>'
            f'<polyline class="spark__line" fill="none" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round" points="{pts}"></polyline>'
            f'{dots}</svg>')


def find_pool_brand(cat: dict, name_or_id: str):
    for b in cat.get("pool", []):
        if b["name"] == name_or_id or b["id"] == name_or_id or b["slug"] == name_or_id:
            return b
    return None


def is_banned_name(name: str) -> bool:
    low = str(name or "").lower()
    return any(bad.lower() in low for bad in BANNED_PICKER_KEYWORDS)


def both_surfaces(a: dict, b: dict) -> dict:
    total = 0
    both = 0
    for cell in (a.get("surfaces") or []):
        total += 1
        other = next((c2 for c2 in (b.get("surfaces") or []) if c2.get("model_id") == cell.get("model_id")), None)
        if cell.get("mentions", 0) > 0 and other and other.get("mentions", 0) > 0:
            both += 1
    return {"both": both, "total": total or a.get("ai_surfaces_total") or 6}


def data_insight(cat: dict, brand: dict) -> dict:
    """Snapshot-only interview insight — matches src/app.js dataInsight()."""
    pool = cat.get("pool") or []
    max_score = max([b["score"] for b in pool] + [brand["score"] or 1])
    ct = brand.get("co_top") if brand.get("co_top") and brand.get("co_top", {}).get("name") else None
    rival = find_pool_brand(cat, ct["name"]) if ct else None
    if rival and (rival["name"] == brand["name"] or is_banned_name(rival["name"])):
        rival = None
    above = next((b for b in pool if b["rank"] == brand["rank"] - 1), None)
    below = next((b for b in pool if b["rank"] == brand["rank"] + 1), None)
    if above and is_banned_name(above["name"]):
        above = None
    if below and is_banned_name(below["name"]):
        below = None
    peer = None
    relation = "none"
    answers = 0
    if rival:
        peer, relation, answers = rival, "co", ct.get("answers") or 0
    elif above:
        peer, relation = above, "near"
    elif below:
        peer, relation = below, "near"
    gap = brand["score"] - peer["score"] if peer else 0
    pct = (gap / peer["score"] * 100) if peer and peer["score"] else 0
    both = both_surfaces(brand, peer) if peer else {"both": 0, "total": brand.get("ai_surfaces_total") or 6}
    sd = score_delta_of(brand)
    tr = trend_info(brand)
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
                f"이번 주 {brand['rank']}위 · {fmt1(brand['score'])}점({tr['word']}). 면접에서 ‘{peer['name']}’ 대비 차별점을 준비하세요.")
    else:
        line = (f"이 카테고리에서 이번 주 {brand['rank']}위 · {fmt1(brand['score'])}점 · {tr['word']}. "
                f"지난주 대비 변화와 AI {brand.get('ai_surfaces_total', 6)}곳 중 {brand.get('ai_surfaces', 0)}곳 언급을 면접 답변 근거로 준비하세요.")
    return {"peer": peer, "relation": relation, "answers": answers, "gap": gap, "pct": pct,
            "gapAbs": gap_abs, "pctAbs": pct_abs, "both": both, "sd": sd, "tr": tr,
            "line": line, "maxScore": max_score, "aiSpread": ai_spread_of(brand), "trend4": trend4_of(brand)}


# --------------------------------------------------------------------------- #
# v12: 독자 계산 인사이트 — 「경쟁사 묶임 지수」 + 「4주 흐름 성향」
#   캐시된 data/raw/{key}_graph.json (GenRank /categories/{key}/graph, 4주 창
#   2026-11-29~2026-12-20)의 node.answers(그 4주 동안 회사를 언급한 AI 답변 수)와
#   edge.answers(두 회사를 함께 언급한 답변 수)만으로 결정적으로 계산한다 (0 API calls).
#
#   경쟁사 묶임 지수(%) = shared ÷ (self + rival − shared) × 100
#     shared = 두 회사가 함께 언급된 답변 수 (co_top.answers, 4주)
#     self   = 이 회사를 언급한 답변 수 (graph node answers, 4주)
#     rival  = 1위 경쟁사를 언급한 답변 수 (graph node answers, 4주)
#     합집합(self + rival − shared) 중 함께 언급된 비율(Jaccard) → 항상 0~100%.
#     ※ 한 주 언급 수(mentions_total)와는 측정 창이 달라 분모로 쓰지 않는다.
#       (4주 edge answers ÷ 한 주 mentions_total 은 31개 브랜드에서 100%를 넘어 부적절)
#   ≥ 50% 「비교 집중형」 / < 50% 「독립 인지도형」 / co_top 없음 → 「기록 없음」.
#   4주 흐름 성향: 최근 5개 측정 주(4주 변화) 점수 변화율 ≥ +20% → 급상승형,
#     아니면서 변동폭(최대−최소)/평균 ≥ 15% → 변동형, 그 외 → 안정형.
# --------------------------------------------------------------------------- #
GRAPH_DIR = ROOT / "data" / "raw"
LOCK_FOCUS_PCT = 50.0
LOCK_TYPE_LABEL = {"focus": "비교 집중형", "broad": "독립 인지도형", "none": "기록 없음"}


def lock_type_label(kind: str) -> str:
    return LOCK_TYPE_LABEL.get(kind, "기록 없음")


def lock_advice(kind: str, rival_name: str) -> str:
    if kind == "focus":
        return (f"다른 지원자와 달리 ‘{rival_name}’과 직접 비교하는 질문이 나올 가능성이 높아요. "
                f"차별화 한 문장을 꼭 준비하세요.")
    if kind == "broad":
        return "단일 경쟁사보다 산업 전반의 역할과 최근 성과를 묻는 질문이 중심이 되기 쉬워요."
    return "이번 주 동반 언급 경쟁사 기록이 없어요. 산업 전반의 역할과 최근 성과를 묻는 질문이 중심이 되기 쉬워요."


def momentum_of(brand: dict) -> dict:
    hist = [h for h in (brand.get("history") or []) if isinstance(h.get("score"), (int, float))]
    pts = hist[-5:]
    if len(pts) < 2 or not pts[0]["score"]:
        return {"label": "기록 없음", "change_pct": None, "range_pct": None,
                "points": len(pts), "from_week": None, "to_week": None}
    sc = [float(p["score"]) for p in pts]
    mean = sum(sc) / len(sc)
    change = (sc[-1] - sc[0]) / sc[0] * 100.0
    rng = (max(sc) - min(sc)) / mean * 100.0 if mean else 0.0
    if change >= 20.0:
        label = "급상승형"
    elif rng >= 15.0:
        label = "변동형"
    else:
        label = "안정형"
    return {"label": label, "change_pct": round(change, 1), "range_pct": round(rng, 1),
            "points": len(pts), "from_week": pts[0]["week_start"], "to_week": pts[-1]["week_start"]}


def enrich_with_graph(snapshot: dict) -> dict:
    """v12: attach rival-lock + momentum derived fields to every brand (in memory + dist snapshot).
    Numbers come from data/raw/{key}_graph.json (cached GenRank /graph, 4-week window) when present;
    otherwise from graph_answers / co_top.rival_answers already stored in data/snapshot.json, so CI
    builds without the gitignored data/raw/ checkout reproduce exactly the same indices."""
    for cat in snapshot["categories"]:
        gp = GRAPH_DIR / f"{cat['key']}_graph.json"
        graph = json.loads(gp.read_text(encoding="utf-8")) if gp.exists() else None
        win = (graph.get("window") or {}) if graph else {
            "from_week": ((cat.get("history_weeks") or [])[-4]["week_start"]
                          if len(cat.get("history_weeks") or []) >= 4 else snapshot.get("previous_week") or "2026-11-29"),
            "to_week": snapshot.get("week_start"), "weeks": 4}
        nodes = {n["id"]: n for n in graph.get("nodes", [])} if graph else {}
        by_name = {n["name"]: n for n in graph.get("nodes", [])} if graph else {}
        lk_rows: list[tuple[str, float]] = []
        for b in cat["pool"]:
            node = nodes.get(b["id"])
            if node is not None and isinstance(node.get("answers"), (int, float)):
                b["graph_answers"] = int(node["answers"])
            if b.get("graph_answers") is None:
                raise SystemExit(f"missing graph_answers for {cat['key']} / {b['name']}: "
                                 f"data/raw graph is absent and snapshot has no graph_answers (run scripts/build_data.py)")
            ct = b.get("co_top")
            if ct and isinstance(ct.get("answers"), (int, float)):
                rn = by_name.get(ct.get("name"))
                if rn is not None and isinstance(rn.get("answers"), (int, float)):
                    ct["rival_answers"] = int(rn["answers"])
                rival_a = ct.get("rival_answers")
                shared = int(ct["answers"])
                self_a = int(b["graph_answers"])
                if isinstance(rival_a, (int, float)):
                    rival_a = int(rival_a)
                    union = self_a + rival_a - shared
                    if union > 0 and 0 <= shared <= min(self_a, rival_a):
                        pct = round(shared / union * 100.0, 1)
                        ct["lock"] = {"pct": pct, "shared": shared, "self": self_a, "rival": rival_a,
                                      "union": union, "window_from": win.get("from_week"),
                                      "window_to": win.get("to_week"), "weeks": win.get("weeks")}
                        lk_rows.append((b["id"], pct))
            b["momentum"] = momentum_of(b)
        if lk_rows:
            vals = sorted(v for _, v in lk_rows)
            n = len(vals)
            med = round((vals[(n - 1) // 2] + vals[n // 2]) / 2 if n % 2 == 0 else vals[n // 2], 1)
            for bid, pct in lk_rows:
                b = next(x for x in cat["pool"] if x["id"] == bid)
                lk = b["co_top"]["lock"]
                lk["median"] = med
                lk["delta"] = round(pct - med, 1)
                lk["rank"] = 1 + sum(1 for _, v in lk_rows if v > pct)
                lk["tied"] = sum(1 for _, v in lk_rows if v == pct) > 1
                lk["n"] = n
                lk["type"] = "focus" if pct >= LOCK_FOCUS_PCT else "broad"
            cat["lock_stats"] = {"median": med, "n": n,
                                 "focus_count": sum(1 for _, v in lk_rows if v >= LOCK_FOCUS_PCT),
                                 "window_from": win.get("from_week"), "window_to": win.get("to_week"),
                                 "weeks": win.get("weeks")}
        else:
            cat["lock_stats"] = None
        for b in cat["pool"]:
            lk = (b.get("co_top") or {}).get("lock")
            b["lock_type"] = lk["type"] if lk else "none"
        # v13: category momentum spread — used by the 2-axis 포지션 매트릭스 (x=묶임, y=4주 변동폭)
        ranges = sorted(float(b["momentum"]["range_pct"]) for b in cat["pool"]
                        if (b.get("momentum") or {}).get("range_pct") is not None)
        if ranges:
            rn = len(ranges)
            rmed = round((ranges[(rn - 1) // 2] + ranges[rn // 2]) / 2 if rn % 2 == 0 else ranges[rn // 2], 1)
            cat["momentum_stats"] = {"range_median": rmed, "range_max": max(ranges), "n": rn}
            if cat.get("lock_stats") is not None:
                cat["lock_stats"]["range_median"] = rmed
        else:
            cat["momentum_stats"] = None
    return snapshot


# --------------------------------------------------------------------------- #
# v13: 「데이터가 먼저 찾아낸 의외의 패턴 3가지」 — cross-brand deterministic
# discoveries computed over ALL 144 brands (18 categories × 8).
#   1) rival_lock   — 카테고리 3위 이내 중 (경쟁사 묶임 지수 − 카테고리 중앙값) 최대
#   2) standalone   — 카테고리 3위 이내 중 (경쟁사 묶임 지수 − 카테고리 중앙값) 최소
#   3) momentum     — 144개 전체에서 |4주 점수 변화율| 최대 ↔ 같은 카테고리 가장 잔잔한 브랜드
# Numbers are the same lock (Jaccard) + momentum values already derived above —
# nothing is fabricated, and every card links to the brand's GenRank page.
# --------------------------------------------------------------------------- #
DISCOVERY_META = {
    "rival_lock": {"num": "01", "kicker": "의외의 경쟁사 고착도", "tag": "Jaccard 4주"},
    "standalone": {"num": "02", "kicker": "의외의 독립 포지션", "tag": "중앙값 대비"},
    "momentum": {"num": "03", "kicker": "4주 변동폭 최대 vs 최저", "tag": "최근 5개 측정 주"},
}


def _momentum_pts(brand: dict) -> list[dict]:
    hist = [h for h in (brand.get("history") or []) if isinstance(h.get("score"), (int, float))]
    return hist[-5:]


def compute_discoveries(snapshot: dict) -> list[dict]:
    rows: list[dict] = []
    for c in snapshot["categories"]:
        for b in c["pool"]:
            rows.append({"cat": c, "brand": b, "lk": (b.get("co_top") or {}).get("lock"),
                         "m": b.get("momentum") or {}})
    top3 = [r for r in rows if r["lk"] and r["brand"]["rank"] <= 3]
    if not top3:
        return []
    tight = max(top3, key=lambda r: (r["lk"]["delta"], -r["brand"]["rank"], r["brand"]["name"]))
    standalone = min(top3, key=lambda r: (r["lk"]["delta"], r["brand"]["rank"], r["brand"]["name"]))
    moving = [r for r in rows if r["m"].get("change_pct") is not None]
    swing = max(moving, key=lambda r: (abs(r["m"]["change_pct"]), -r["brand"]["rank"], r["brand"]["name"]))
    peers = [r for r in moving if r["cat"]["key"] == swing["cat"]["key"] and r["brand"]["id"] != swing["brand"]["id"]]
    steady = min(peers, key=lambda r: (r["m"]["range_pct"], abs(r["m"]["change_pct"]), r["brand"]["name"])) if peers else None

    def base(kind: str, r: dict) -> dict:
        b, c = r["brand"], r["cat"]
        return {"id": kind, "num": DISCOVERY_META[kind]["num"], "kicker": DISCOVERY_META[kind]["kicker"],
                "tag": DISCOVERY_META[kind]["tag"], "cat_key": c["key"], "cat_name": c["name"],
                "brand_id": b["id"], "brand_name": b["name"], "brand_slug": b.get("slug"),
                "rank": b["rank"], "score": round(float(b["score"]), 1), "gr_url": b["gr_url"]}

    lock_t = base("rival_lock", tight)
    lk = tight["lk"]
    lock_t.update({
        "pct": lk["pct"], "median": lk["median"], "delta": lk["delta"], "shared": lk["shared"],
        "self": lk["self"], "rival_answers": lk["rival"], "union": lk["union"],
        "rival": (tight["brand"].get("co_top") or {}).get("name"),
        "window_from": lk["window_from"], "window_to": lk["window_to"], "n": lk["n"],
        "lock_rank": lk["rank"], "lock_tied": bool(lk.get("tied")),
    })

    lock_s = base("standalone", standalone)
    lk2 = standalone["lk"]
    m2 = standalone["m"]
    lock_s.update({
        "pct": lk2["pct"], "median": lk2["median"], "delta": lk2["delta"], "shared": lk2["shared"],
        "self": lk2["self"], "rival_answers": lk2["rival"], "union": lk2["union"],
        "rival": (standalone["brand"].get("co_top") or {}).get("name"),
        "window_from": lk2["window_from"], "window_to": lk2["window_to"], "n": lk2["n"],
        "momentum_label": m2.get("label"), "change_pct": m2.get("change_pct"), "range_pct": m2.get("range_pct"),
    })

    mom = base("momentum", swing)
    ms = swing["m"]
    spts = _momentum_pts(swing["brand"])
    mom.update({
        "change_pct": ms["change_pct"], "range_pct": ms["range_pct"], "label": ms["label"],
        "points": ms["points"], "from_week": ms["from_week"], "to_week": ms["to_week"],
        "first_score": round(float(spts[0]["score"]), 1) if spts else None,
        "last_score": round(float(spts[-1]["score"]), 1) if spts else None,
    })
    if steady:
        sb = steady["brand"]
        sm = steady["m"]
        mom["compare"] = {"brand_id": sb["id"], "brand_name": sb["name"], "brand_slug": sb.get("slug"),
                           "rank": sb["rank"], "gr_url": sb["gr_url"], "change_pct": sm["change_pct"],
                           "range_pct": sm["range_pct"], "label": sm["label"], "points": sm["points"]}
    else:
        mom["compare"] = None
    return [lock_t, lock_s, mom]


def _surface_rate(brand: dict, model_id: str):
    for s in brand.get("surfaces") or []:
        if s.get("model_id") == model_id and s.get("trials"):
            return s["mentions"] / s["trials"]
    return None


def _rank_on_surface(pool: list[dict], model_id: str, brand: dict) -> tuple[int, int]:
    vals = []
    for x in pool:
        r = _surface_rate(x, model_id)
        vals.append((x, -1.0 if r is None else r))
    vals.sort(key=lambda t: (-t[1], -t[0].get("mentions_total", 0), t[0]["name"]))
    for i, (x, _) in enumerate(vals, 1):
        if x["id"] == brand["id"]:
            return i, len(vals)
    return len(vals), len(vals)


def compute_v15_discoveries(snapshot: dict) -> list[dict]:
    """v15: three counter-intuitive facts computed over ALL 144 brands from the real snapshot.

    01 model_gap  — largest gap between a brand's best and worst AI surface mention rate.
    02 co_lock    — tightest 4-week co-mention Jaccard pair (100% ties broken by shared answers).
    03 topic_gap  — same brand appearing in two topics with the largest rank gap (and score ratio).
    0 API calls: only snapshot.json values. Every number is recomputed in verify_site.py.
    """
    cats = snapshot["categories"]
    week = snapshot["week_start"]

    # ---- 01 model_gap
    best_gap = None
    for c in cats:
        mids = [s["model_id"] for s in c.get("surfaces", [])]
        labels = {s["model_id"]: s["label"] for s in c.get("surfaces", [])}
        for b in c["pool"]:
            rates = [(mid, _surface_rate(b, mid)) for mid in mids]
            if not mids or any(r is None for _, r in rates):
                continue
            hi_mid, hi_rate = max(rates, key=lambda x: (x[1], labels[x[0]]))
            lo_mid, lo_rate = min(rates, key=lambda x: (x[1], labels[x[0]]))
            gap = round((hi_rate - lo_rate) * 100.0, 1)
            key = (gap, b.get("mentions_total", 0), -b["rank"], b["name"])
            if best_gap is None or key > best_gap[0]:
                best_gap = (key, c, b, hi_mid, hi_rate, lo_mid, lo_rate)
    _, c1, b1, hi_mid, hi_rate, lo_mid, lo_rate = best_gap
    mids1 = [s["model_id"] for s in c1["surfaces"]]
    labels1 = {s["model_id"]: s["label"] for s in c1["surfaces"]}
    hi_rank, n_pool = _rank_on_surface(c1["pool"], hi_mid, b1)
    lo_rank, _ = _rank_on_surface(c1["pool"], lo_mid, b1)
    first_count = sum(1 for mid in mids1 if _rank_on_surface(c1["pool"], mid, b1)[0] == 1)
    hi_s = next(s for s in b1["surfaces"] if s["model_id"] == hi_mid)
    lo_s = next(s for s in b1["surfaces"] if s["model_id"] == lo_mid)
    d1 = {
        "id": "model_gap", "num": "01", "kicker": "모델 편차 최대",
        "cat_key": c1["key"], "cat_name": c1["name"], "cat_gr_url": c1["gr_url"],
        "brand_id": b1["id"], "brand_name": b1["name"], "brand_slug": b1.get("slug"),
        "brand_rank": b1["rank"], "brand_score": round(float(b1["score"]), 1), "gr_url": b1["gr_url"],
        "hi_label": labels1[hi_mid], "hi_mentions": hi_s["mentions"], "hi_trials": hi_s["trials"],
        "hi_rate": round(hi_rate * 100.0, 1), "hi_rate_txt": f"{hi_rate * 100.0:.1f}", "hi_rank": hi_rank,
        "lo_label": labels1[lo_mid], "lo_mentions": lo_s["mentions"], "lo_trials": lo_s["trials"],
        "lo_rate": round(lo_rate * 100.0, 1), "lo_rate_txt": f"{lo_rate * 100.0:.1f}", "lo_rank": lo_rank,
        "gap_pp": round((hi_rate - lo_rate) * 100.0, 1), "gap_txt": f"{(hi_rate - lo_rate) * 100.0:.1f}",
        "n_models": len(mids1), "first_count": first_count, "pool_size": n_pool, "week_start": week,
    }

    # ---- 02 co_lock (Jaccard 100% ties broken by shared answers, union, -rank, name)
    best_lock = None
    for c in cats:
        for b in c["pool"]:
            ct = b.get("co_top") or {}
            lk = ct.get("lock")
            if not lk:
                continue
            key = (lk["pct"], lk["shared"], lk["union"], -b["rank"], b["name"])
            if best_lock is None or key > best_lock[0]:
                best_lock = (key, c, b, ct, lk)
    _, c2, b2, ct2, lk2 = best_lock
    d2 = {
        "id": "co_lock", "num": "02", "kicker": "완전 동반 쌍",
        "cat_key": c2["key"], "cat_name": c2["name"], "cat_gr_url": c2["gr_url"],
        "brand_id": b2["id"], "brand_name": b2["name"], "brand_slug": b2.get("slug"),
        "brand_rank": b2["rank"], "brand_score": round(float(b2["score"]), 1), "gr_url": b2["gr_url"],
        "rival_name": ct2["name"], "rival_gr_url": ct2.get("gr_url") or "",
        "pct": lk2["pct"], "pct_txt": f"{lk2['pct']:.1f}", "shared": lk2["shared"], "self": lk2["self"],
        "rival_answers": lk2["rival"], "union": lk2["union"], "median": lk2["median"],
        "delta": round(lk2["pct"] - lk2["median"], 1), "delta_txt": f"{lk2['pct'] - lk2['median']:+.1f}",
        "solo_self": lk2["self"] - lk2["shared"], "solo_rival": lk2["rival"] - lk2["shared"],
        "lock_rank": lk2["rank"], "n": lk2["n"], "window_from": lk2["window_from"], "window_to": lk2["window_to"],
    }

    # ---- 03 topic_gap (same brand, two topics)
    by_name: dict[str, list[tuple[dict, dict]]] = {}
    for c in cats:
        for b in c["pool"]:
            by_name.setdefault(b["name"], []).append((c, b))
    best_tg = None
    for name, items in by_name.items():
        if len(items) < 2:
            continue
        for i in range(len(items)):
            for j in range(i + 1, len(items)):
                ci, bi = items[i]
                cj, bj = items[j]
                rd = abs(bi["rank"] - bj["rank"])
                hi_score = max(bi["score"], bj["score"])
                lo_score = min(bi["score"], bj["score"])
                ratio = hi_score / lo_score if lo_score > 0 else 0.0
                hi_pair, lo_pair = ((ci, bi), (cj, bj)) if bi["score"] >= bj["score"] else ((cj, bj), (ci, bi))
                key = (rd, round(ratio, 2), name)
                if best_tg is None or key > best_tg[0]:
                    best_tg = (key, hi_pair, lo_pair)
    _, (c3h, b3h), (c3l, b3l) = best_tg
    d3 = {
        "id": "topic_gap", "num": "03", "kicker": "같은 회사, 다른 주제",
        "brand_name": b3h["name"], "brand_slug": b3h.get("slug"), "gr_url": b3h["gr_url"],
        "hi_cat_key": c3h["key"], "hi_cat_name": c3h["name"], "hi_cat_gr_url": c3h["gr_url"],
        "hi_rank": b3h["rank"], "hi_score": round(float(b3h["score"]), 1),
        "lo_cat_key": c3l["key"], "lo_cat_name": c3l["name"], "lo_cat_gr_url": c3l["gr_url"],
        "lo_rank": b3l["rank"], "lo_score": round(float(b3l["score"]), 1),
        "rank_gap": abs(b3h["rank"] - b3l["rank"]),
        "score_ratio": round(float(b3h["score"]) / float(b3l["score"]), 1) if b3l["score"] else 0.0,
        "score_ratio_txt": f"{float(b3h['score']) / float(b3l['score']):.1f}" if b3l["score"] else "—",
    }
    return [d1, d2, d3]


def rival_lock_of(cat: dict, brand: dict) -> dict:
    """v12 derived insight view-model for one brand — matches src/app.js rivalLockInfo()."""
    ct = brand.get("co_top") or {}
    lk = ct.get("lock")
    if not lk:
        return {"has": False, "pct": None, "pct_txt": "—", "type": "none", "type_label": lock_type_label("none"),
                "rival_name": ct.get("name") or "", "advice": lock_advice("none", ct.get("name") or ""),
                "median": (cat.get("lock_stats") or {}).get("median"), "delta": None, "rank": None, "n": None}
    kind = lk["type"]
    return {"has": True, "pct": lk["pct"], "pct_txt": f"{lk['pct']:.1f}", "type": kind, "type_label": lock_type_label(kind),
            "rival_name": ct.get("name", ""), "shared": lk["shared"], "self": lk["self"], "rival": lk["rival"],
            "union": lk["union"], "median": lk.get("median"), "delta": lk.get("delta"), "rank": lk.get("rank"),
            "n": lk.get("n"), "window_from": lk.get("window_from"), "window_to": lk.get("window_to"),
            "advice": lock_advice(kind, ct.get("name", ""))}


def lock_badge_text(cat: dict, brand: dict) -> str:
    """Short home-card badge: ‘Samsung Electronics 동반 62%’ or ‘독립 인지도형 · 12%’ or ‘기록 없음’."""
    lk = rival_lock_of(cat, brand)
    if not lk["has"]:
        return "경쟁사 기록 없음"
    if lk["type"] == "focus":
        return f"{lk['rival_name']} 동반 {round(lk['pct']):.0f}%"
    return f"독립 인지도형 · 동반 {round(lk['pct']):.0f}%"


def momentum_line(brand: dict) -> str:
    m = brand.get("momentum") or {}
    if not m.get("change_pct") and m.get("change_pct") != 0:
        return "최근 4주 기록 없음"
    sign = "+" if m["change_pct"] >= 0 else ""
    return f"{m['label']} · 최근 4주 점수 {sign}{m['change_pct']}% · 변동폭 {m['range_pct']}%"


# --------------------------------------------------------------------------- #
# v13: clean consumer-app components — D-day bar, discovery cards, 2-axis matrix
# --------------------------------------------------------------------------- #
MILESTONES = (
    {"day": -7, "code": "D-7", "title": "경쟁사 차별화", "desc": "1턴 경쟁사 차별화 + 차별점 한 문장 정리 (20분)"},
    {"day": -3, "code": "D-3", "title": "답변 조립기 다듬기", "desc": "1분 답변 조립기 3문장 소리 내어 3번 말해 보기 (20분)"},
    {"day": -1, "code": "D-1", "title": "50문제+ 취약 복습", "desc": "심화 50문제+에서 틀린 취약 주제만 다시 풀기 (40분)"},
    {"day": 0, "code": "당일", "title": "A4 1장 치트시트", "desc": "인쇄한 A4 1장 치트시트만 훑고 입장 (10분)"},
)


def week_badge_text(snapshot: dict) -> str:
    edition = str(snapshot.get("edition", ""))
    if len(edition) == 7 and edition[4] == "-":
        edition = edition[:4] + "-W" + edition[5:]
    return f"{edition} · 매주 월요일 새 데이터 갱신"


def milestones_list_html(prefix: str = "dday") -> str:
    items = "".join(
        f'<li class="mile" data-day="{m["day"]}"><span class="mile__code">{esc(m["code"])}</span>'
        f'<span class="mile__body"><b>{esc(m["title"])}</b><span>{esc(m["desc"])}</span></span></li>'
        for m in MILESTONES
    )
    return f'<ol class="miles" id="{prefix}-miles" aria-label="면접 D-day 복습 일정 4단계">{items}</ol>'


def dday_bar_html(snapshot: dict) -> str:
    """v13: top-of-home 「내 면접 준비 D-day 바」 — visible without scrolling.
    Server-rendered shell (weekly snapshot badge + fallback line + milestones);
    src/app.js replaces #dday-bar-inner with the first-time quick-setter or the
    returning-visitor D-day summary (D-X · 기업 · 오답 N개 · 준비도 +X%p · streak)."""
    return f'''<section class="ddaybar" id="dday-bar" aria-label="내 면접 준비 D-day 바">
  <div class="ddaybar__inner" id="dday-bar-inner">
    <div class="ddaybar__row">
      <p class="ddaybar__weekly" id="week-badge"><b>{esc(week_badge_text(snapshot))}</b><span>출처 GenRank · 측정 주 {esc(snapshot['week_start'])}</span></p>
      <p class="ddaybar__fallback">면접일을 넣으면 D-day와 오늘 할 일 1개를 바로 추천해요.</p>
    </div>
    {milestones_list_html("dday")}
  </div>
</section>'''


def discovery_cards_html(snapshot: dict, slug_map: dict) -> str:
    discs = snapshot.get("discoveries") or []
    cats = {c["key"]: c for c in snapshot["categories"]}
    cards = []
    for d in discs:
        cat = cats[d["cat_key"]]
        brand = next(b for b in cat["pool"] if b["id"] == d["brand_id"])
        page_href = brand_page_rel(cat, brand, slug_map, "./")
        if d["id"] == "rival_lock":
            metric = f'{d["pct"]:.1f}%'
            metric_sub = f'중앙값 {d["median"]:.1f}% 대비 +{d["delta"]:.1f}%p'
            line = (f'‘{d["brand_name"]}’(이 주제 {d["rank"]}위)는 ‘{d["rival"]}’의 4주 답변 그래프에서 '
                    f'{d["union"]}답변 중 {d["shared"]}답변에 함께 등장했어요.')
            formula = (f'함께 언급 {d["shared"]} ÷ 합집합 {d["union"]} ({d["self"]} + {d["rival_answers"]} − {d["shared"]}) '
                       f'= {d["pct"]:.1f}% · 중앙값 {d["median"]:.1f}% 대비 +{d["delta"]:.1f}%p')
            why = f'지원자는 예상보다 훨씬 자주 ‘{d["rival"]}’과 비교 질문을 받습니다. 차별화 한 문장을 꼭 준비하세요.'
            compare_html = ""
        elif d["id"] == "standalone":
            metric = f'{d["pct"]:.1f}%'
            metric_sub = f'중앙값 {d["median"]:.1f}% 대비 {d["delta"]:.1f}%p'
            line = (f'{d["cat_name"]} {d["rank"]}위 ‘{d["brand_name"]}’는 AI 답변에서 특정 경쟁사보다 '
                    f'단독으로 불리는 비중이 눈에 띄게 커요.')
            formula = (f'함께 언급 {d["shared"]} ÷ 합집합 {d["union"]} ({d["self"]} + {d["rival_answers"]} − {d["shared"]}) '
                       f'= {d["pct"]:.1f}% · 중앙값 {d["median"]:.1f}% 대비 {d["delta"]:.1f}%p')
            why = (f'‘{d["rival"]}’ 같은 특정 경쟁사보다 산업 전반의 역할·성장성을 묻는 질문이 중심이에요. '
                   f'최근 4주 흐름도 {d["change_pct"]:+.1f}%({d["momentum_label"]})로 함께 말하면 좋아요.')
            compare_html = ""
        else:
            cmp = d.get("compare") or {}
            metric = f'{d["change_pct"]:+.1f}%'
            metric_sub = f'변동폭 {d["range_pct"]:.1f}% · {d["label"]}'
            line = (f'‘{d["brand_name"]}’({d["cat_name"]} {d["rank"]}위)는 최근 {d["points"]}개 측정 주 동안 '
                    f'{d["first_score"]:.1f} → {d["last_score"]:.1f}점으로 변했어요.')
            formula = (f'({d["last_score"]:.1f} − {d["first_score"]:.1f}) ÷ {d["first_score"]:.1f} = '
                       f'{d["change_pct"]:+.1f}% · 변동폭 (최대−최소)÷평균 = {d["range_pct"]:.1f}%')
            why = '최근 4주간 언급 비중이 크게 바뀐 기업이라 최신 이슈·신제품 질문 대비가 유리해요.'
            if cmp:
                compare_html = (
                    f'<div class="disc-card__compare"><span>같은 주제 가장 잔잔한 ‘{esc(cmp["brand_name"])}’는 '
                    f'{cmp["change_pct"]:+.1f}% · 변동폭 {cmp["range_pct"]:.1f}%({esc(cmp["label"])})</span>'
                    f'<a class="disc-card__link" href="{esc(cmp["gr_url"])}" target="_blank" rel="noopener">GenRank 원본 ↗</a></div>'
                )
            else:
                compare_html = ""
        cards.append(
            f'<article class="disc-card" data-disc="{esc(d["id"])}">'
            f'<div class="disc-card__top"><span class="disc-card__kicker">발견 {esc(d["num"])} · {esc(d["kicker"])}</span>'
            f'<span class="disc-card__tag">{esc(d["tag"])}</span></div>'
            f'<p class="disc-card__brand">{esc(d["brand_name"])}<span>{esc(dir_label(cat))} {d["rank"]}위</span></p>'
            f'<p class="disc-card__metric"><b>{esc(metric)}</b><span>{esc(metric_sub)}</span></p>'
            f'<p class="disc-card__line">{esc(line)}</p>'
            f'<p class="disc-card__formula">{esc(formula)}</p>'
            f'<p class="disc-card__why">{esc(why)}</p>'
            f'{compare_html}'
            f'<button type="button" class="linkbtn disc-voice-link" data-category="{esc(cat["key"])}" '
            f'data-entity-id="{esc(brand["id"])}" data-company-id="{esc(d["brand_slug"] or d["brand_id"])}">이 수치로 1분 답변 연습하기 →</button>'
            f'<div class="disc-card__foot">'
            f'<button type="button" class="btn btn--sm btn--primary disc-go" data-category="{esc(cat["key"])}" '
            f'data-entity-id="{esc(brand["id"])}" data-company-id="{esc(d["brand_slug"] or d["brand_id"])}">3분 훈련 시작 →</button>'
            f'<a class="disc-card__link" href="{esc(d["gr_url"])}" target="_blank" rel="noopener">GenRank 원본 ↗</a>'
            f'<a class="disc-card__link" href="{esc(page_href)}">회사 페이지</a>'
            f'</div>'
            f'</article>'
        )
    return f'''<section class="discoveries" id="discoveries" aria-labelledby="discoveries-title">
  <div class="discoveries__head">
    <p class="discoveries__eyebrow">데이터가 먼저 찾아낸 의외의 패턴 3가지</p>
    <h2 id="discoveries-title">144개 브랜드를 4주 그래프로 전수 계산해 보니</h2>
    <p class="discoveries__note">경쟁사 묶임 지수(4주 Jaccard)와 4주 흐름 변동폭을 18개 주제 144개 브랜드에서 비교해 자동으로 찾은 값입니다 · 측정 주 {esc(snapshot['week_start'])} · 새 API 호출 없음</p>
  </div>
  <div class="discoveries__rail" id="discoveries-rail">{"".join(cards)}</div>
</section>'''


def _pm_scale(cat: dict, brand: dict):
    lk = (brand.get("co_top") or {}).get("lock")
    mom = brand.get("momentum") or {}
    lmed = (cat.get("lock_stats") or {}).get("median")
    rmed = (cat.get("momentum_stats") or {}).get("range_median")
    rmax = (cat.get("momentum_stats") or {}).get("range_max") or 20.0
    y_max = max(20.0, float(-(-int(rmax * 1.15) // 10) * 10))  # ceil to 10, +15% headroom
    return lk, mom, lmed, rmed, y_max


# 2-axis mini matrix geometry (viewBox 340×214) — shared by SSR brand page & JS result
def position_matrix_svg(cat: dict, brand: dict, *, svg_id: str = "brand-position-svg") -> str:
    lk, mom, lmed, rmed, y_max = _pm_scale(cat, brand)
    X0, X1, Y0, Y1 = 54.0, 324.0, 26.0, 150.0

    def px(pct: float) -> float:
        return round(X0 + max(0.0, min(100.0, pct)) / 100.0 * (X1 - X0), 1)

    def py(rng: float) -> float:
        return round(Y1 - max(0.0, min(y_max, rng)) / y_max * (Y1 - Y0), 1)

    rng = mom.get("range_pct")
    pct_txt = f"{lk['pct']:.1f}%" if lk else "기록 없음"
    rng_txt = f"{rng:.1f}%" if rng is not None else "—"
    lmed_txt = f"{lmed:.1f}%" if lmed is not None else "—"
    rmed_txt = f"{rmed:.1f}%" if rmed is not None else "—"
    aria = (f"포지션 매트릭스 — {brand['name']}: 경쟁사 묶임 {pct_txt}, 카테고리 중앙값 {lmed_txt}; "
            f"4주 변동폭 {rng_txt}, 카테고리 중앙값 {rmed_txt}")
    parts = [
        f'<svg id="{esc(svg_id)}" class="pmsvg" viewBox="0 0 340 214" role="img" focusable="false" '
        f'aria-label="{esc(aria)}">'
    ]
    parts.append(f'<text class="pm__cap" x="{X0:.0f}" y="14">↑ 4주 변동폭 (안정 ↔ 변동) · 최대 {y_max:.0f}%</text>')
    parts.append(f'<line class="pm__axis" x1="{X0}" y1="{Y1}" x2="{X1}" y2="{Y1}"/>')
    parts.append(f'<line class="pm__axis" x1="{X0}" y1="{Y1}" x2="{X0}" y2="{Y0}"/>')
    parts.append(f'<line class="pm__grid" x1="{px(50):.1f}" y1="{Y0}" x2="{px(50):.1f}" y2="{Y1}"/>')
    mx = px(lmed) if lmed is not None else None
    my = py(rmed) if rmed is not None else None
    if mx is not None:
        parts.append(f'<line class="pm__guide" x1="{mx}" y1="{Y0}" x2="{mx}" y2="{Y1}" stroke-dasharray="3 3"/>')
    if my is not None:
        parts.append(f'<line class="pm__guide" x1="{X0}" y1="{my}" x2="{X1}" y2="{my}" stroke-dasharray="3 3"/>')
    if mx is not None and my is not None:
        parts.append(f'<circle class="pm__median" cx="{mx}" cy="{my}" r="4.5"><title>카테고리 중앙값: 묶임 {lmed:.1f}% · 변동폭 {rmed:.1f}%</title></circle>')
        parts.append(f'<text class="pm__label" x="{mx + 7:.1f}" y="{my - 6:.1f}">중앙값 {lmed:.1f}% · {rmed:.1f}%</text>')
    if lk and rng is not None:
        bx, by = px(lk["pct"]), py(rng)
        anchor = "end" if bx > 250 else "start"
        lx = bx - 9 if anchor == "end" else bx + 9
        parts.append(f'<circle class="pm__brand" cx="{bx}" cy="{by}" r="7"><title>{esc(brand["name"])}: 묶임 {lk["pct"]:.1f}% · 변동폭 {rng:.1f}%</title></circle>')
        parts.append(f'<text class="pm__label pm__label--brand" text-anchor="{anchor}" x="{lx:.1f}" y="{by - 9:.1f}">{esc(brand["name"])}</text>')
    elif rng is not None:
        bx, by = px(50), py(rng)
        parts.append(f'<circle class="pm__brand pm__brand--open" cx="{bx}" cy="{by}" r="7"><title>{esc(brand["name"])}: 묶임 기록 없음 · 변동폭 {rng:.1f}%</title></circle>')
        parts.append(f'<text class="pm__label pm__label--brand" x="{bx + 9:.1f}" y="{by - 9:.1f}">{esc(brand["name"])} · 묶임 기록 없음</text>')
    parts.append(f'<text class="pm__cap" x="{X0:.0f}" y="168">← 경쟁사 묶임 낮음 · 독립 인지도형</text>')
    parts.append(f'<text class="pm__cap" x="{X1:.0f}" y="168" text-anchor="end">비교 집중형 · 높음 →</text>')
    pct_txt = f"{lk['pct']:.1f}%" if lk else "기록 없음"
    parts.append(f'<text class="pm__cap pm__cap--strong" x="{X0:.0f}" y="188">가로 묶임 {pct_txt} · 세로 변동폭 {rng_txt} (중앙값 {rmed_txt})</text>')
    parts.append(f'<text class="pm__cap" x="{X0:.0f}" y="205">점 = 이 회사 · ○ = 같은 주제 8곳 중앙값 · 4주 창 {esc((lk or {}).get("window_from") or "2026-11-29")}~{esc((lk or {}).get("window_to") or "2026-12-20")}</text>')
    parts.append('</svg>')
    return "".join(parts)


def serial_no(snapshot: dict, config: dict | None = None) -> str:
    edition = str(snapshot.get("edition", ""))
    if len(edition) == 7 and edition[4] == "-":
        edition = edition[:4] + "-W" + edition[5:]
    participant = (config or {}).get("participant", "0249")
    return f"NO. {participant} · {edition}"


# --------------------------------------------------------------------------- #
# v7 deterministic ASCII slugs for 144 individual brand pages
# --------------------------------------------------------------------------- #
_CHOSEONG = ["g", "kk", "n", "d", "tt", "r", "m", "b", "pp", "s", "ss", "", "j", "jj", "ch", "k", "t", "p", "h"]
_JUNGSEONG = ["a", "ae", "ya", "yae", "eo", "e", "yeo", "ye", "o", "wa", "wae", "oe", "yo", "u", "wo", "we", "wi", "yu", "eu", "ui", "i"]
_JONGSEONG = ["", "k", "k", "ks", "n", "nj", "nh", "t", "l", "lk", "lm", "lb", "ls", "lt", "lp", "lh", "m", "p", "ps", "t", "t", "ng", "t", "t", "k", "t", "p", "h"]


def band_romanize(text: str) -> str:
    """Deterministic Hangul romanization (Revised Romanization jamo) → ASCII letters."""
    out: list[str] = []
    for ch in str(text):
        code = ord(ch)
        if 0xAC00 <= code <= 0xD7A3:
            idx = code - 0xAC00
            cho, jung, jong = idx // 588, (idx % 588) // 28, idx % 28
            out.append(_CHOSEONG[cho] + _JUNGSEONG[jung] + _JONGSEONG[jong])
        elif ch.isascii():
            out.append(ch.lower())
    return "".join(out)


def build_slug_map(snapshot: dict, profiles_data: dict) -> dict[tuple[str, str], str]:
    """Unique ASCII slug per (category_key, brand_id). Curated profile ids first
    (so SK하이닉스 → sk-hynix), then ASCII GenRank slugs, then romanized Hangul."""
    pid_by_name = {p["name"]: pid for pid, p in profiles_data["profiles"].items()}
    out: dict[tuple[str, str], str] = {}
    for cat in snapshot["categories"]:
        seen: set[str] = set()
        for brand in cat["pool"]:
            pid = pid_by_name.get(brand["name"])
            if pid and pid.isascii():
                base = pid.lower()
            else:
                raw = brand.get("slug") or brand["name"]
                raw_str = raw if raw.isascii() else band_romanize(raw)
                base = re.sub(r"[^a-z0-9]+", "-", raw_str.lower()).strip("-")
            if not base:
                base = "brand-" + brand["id"][:8]
            slug = base
            n = 2
            while slug in seen:
                slug = f"{base}-{n}"
                n += 1
            seen.add(slug)
            out[(cat["key"], brand["id"])] = slug
    return out


def brand_page_rel(cat: dict, brand: dict, slug_map: dict, root: str) -> str:
    return f"{root}c/{cat['key']}/{slug_map[(cat['key'], brand['id'])]}/"


# --------------------------------------------------------------------------- #
# Profiles
# --------------------------------------------------------------------------- #
def load_profiles() -> dict:
    data = json.loads(PROFILES_PATH.read_text(encoding="utf-8"))
    if data.get("schema") != "ai-interview-quiz/company-profiles/v1":
        raise SystemExit("src/company_profiles.json: unexpected schema")
    return data


def validate_profiles(snapshot: dict, profiles_data: dict) -> None:
    cats = {c["key"]: c for c in snapshot["categories"]}
    profiles = profiles_data["profiles"]
    tabs = profiles_data["tabs"]
    problems: list[str] = []
    seen_ids: list[str] = []
    for tab_key, tab in tabs.items():
        for pid in tab["ids"]:
            if pid not in profiles:
                problems.append(f"tab {tab_key}: unknown profile id {pid}")
            seen_ids.append(pid)
    if len(seen_ids) != len(set(seen_ids)):
        problems.append("duplicate profile ids across tabs")
    if set(seen_ids) != set(profiles.keys()):
        problems.append(f"tabs ids != profiles keys: {sorted(set(profiles) ^ set(seen_ids))}")
    for pid, p in profiles.items():
        if p.get("id") != pid:
            problems.append(f"{pid}: id mismatch")
        cat = cats.get(p.get("category"))
        if not cat:
            problems.append(f"{pid}: unknown category {p.get('category')}")
            continue
        brand = next((b for b in cat["pool"] if b["name"] == p.get("name")), None)
        if not brand:
            problems.append(f"{pid}: name {p.get('name')} not in {cat['key']} pool")
            continue
        if any(bad.lower() in p["name"].lower() for bad in BANNED_PICKER_KEYWORDS):
            problems.append(f"{pid}: banned name in profiles")
        for field in ("sector", "summary"):
            if not str(p.get(field, "")).strip():
                problems.append(f"{pid}: missing {field}")
        if not p.get("keywords"):
            problems.append(f"{pid}: missing keywords")
        for qk in ("q1", "q4"):
            q = p.get(qk) or {}
            ch = q.get("choices") or []
            if not q.get("question") or len(ch) != 4 or len(set(ch)) != 4:
                problems.append(f"{pid}/{qk}: needs question + 4 distinct choices")
            if not isinstance(q.get("answer"), int) or not (0 <= q["answer"] < 4):
                problems.append(f"{pid}/{qk}: bad answer index")
            if not str(q.get("explain", "")).strip():
                problems.append(f"{pid}/{qk}: missing explain")
        rival = p.get("q4", {}).get("rival")
        ct = brand.get("co_top")
        if not ct or ct.get("name") != rival:
            problems.append(f"{pid}: q4 rival {rival!r} != snapshot co_top {ct and ct.get('name')!r}")
        if "{rival}" not in p.get("q4", {}).get("question", ""):
            problems.append(f"{pid}: q4 question has no {{rival}} placeholder")
        blob = json.dumps(p, ensure_ascii=False)
        for bad in FORBIDDEN_COPY:
            if bad in blob:
                problems.append(f"{pid}: forbidden copy {bad}")
    if problems:
        raise SystemExit("company_profiles.json validation failed:\n  - " + "\n  - ".join(problems))


def profiles_for_category(snapshot: dict, cat: dict, profiles_data: dict) -> dict:
    out = {}
    for pid, p in profiles_data["profiles"].items():
        if p["category"] == cat["key"]:
            out[pid] = p
    return out


def profile_id_for_brand(profiles_data: dict, brand_name: str) -> str | None:
    for pid, p in profiles_data["profiles"].items():
        if p["name"] == brand_name:
            return pid
    return None


# --------------------------------------------------------------------------- #
# Shared HTML fragments (v4 clean minimal)
# --------------------------------------------------------------------------- #
def head_html(*, title: str, desc: str, canonical: str, og_image: str, og_title: str, og_desc: str,
              root: str, jsonld: dict, site_name: str) -> str:
    ld = json.dumps(jsonld, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<meta name="robots" content="index, follow">
<link rel="canonical" href="{esc(canonical)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{esc(site_name)}">
<meta property="og:locale" content="ko_KR">
<meta property="og:title" content="{esc(og_title)}">
<meta property="og:description" content="{esc(og_desc)}">
<meta property="og:url" content="{esc(canonical)}">
<meta property="og:image" content="{esc(og_image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{esc(og_title)}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(og_title)}">
<meta name="twitter:description" content="{esc(og_desc)}">
<meta name="twitter:image" content="{esc(og_image)}">
<meta name="theme-color" content="#f4f2ec">
<meta name="color-scheme" content="light">
<link rel="icon" href="{root}favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{root}assets/styles.css">
<script type="application/ld+json">{ld}</script>
</head>'''


def topbar_html(root: str, snapshot: dict, config: dict | None = None) -> str:
    """v12 ticket header: 면접 패스 wordmark + serial NO. 0249 · 2026-W52 + 출처 GenRank."""
    return f'''<header class="topbar">
  <div class="wrap topbar__inner">
    <a class="wordmark" href="{root}index.html">면접 패스<span class="wordmark__en" aria-hidden="true">INTERVIEW PASS</span></a>
    <p class="topbar__meta"><span class="topbar__serial">{esc(serial_no(snapshot, config))}</span> · 출처 <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank</a> · {esc(short_date(snapshot['week_start']))}</p>
  </div>
</header>'''


def pick_card_html(brand: dict, cat: dict, *, company_id: str, sector: str, page_href: str = "") -> str:
    """v12 ticket-stub company card: category badge, serial, computed rival-lock badge, 패스 발급 →."""
    lk = rival_lock_of(cat, brand)
    lock_cls = lk["type"] if lk["type"] in ("focus", "broad") else "none"
    badge = lock_badge_text(cat, brand)
    aria = f"{brand['name']}, {sector}. {badge}. 3턴 실전 면접 훈련으로 면접 패스 발급받기."
    page_link = (
        f'<a class="pick__page" href="{esc(page_href)}" aria-label="{esc(brand["name"])} 전용 페이지 — 이번 주 순위·실측 요약">회사 페이지</a>'
        if page_href else ""
    )
    return (
        f'<div class="pickcard pickcard--ticket" data-card="{esc(company_id)}" data-lock-type="{esc(lk["type"])}">'
        f'<button type="button" class="pick" data-company-id="{esc(company_id)}" '
        f'data-category="{esc(cat["key"])}" data-entity-id="{esc(brand["id"])}" aria-label="{esc(aria)}">'
        f'<span class="pick__top"><span class="pick__badge">{esc(dir_label(cat))}</span>'
        f'<span class="pick__rank">NO. {brand["rank"]:02d}</span></span>'
        f'<span class="pick__name">{esc(brand["name"])}</span>'
        f'<span class="pick__sector">{esc(sector)}</span>'
        f'<span class="pick__perf" aria-hidden="true"></span>'
        f'<span class="pick__stub"><span class="pick__lock pick__lock--{lock_cls}" data-lock-badge="1">{esc(badge)}</span>'
        f'<span class="pick__go">패스 발급 →</span></span>'
        f'</button>'
        f'{page_link}'
        f'<a class="pick__ext" href="{esc(brand["gr_url"])}" target="_blank" rel="noopener" '
        f'aria-label="{esc(brand["name"])} GenRank 원본 보기 (새 탭)">GenRank 원본 ↗</a>'
        f'</div>'
    )


def tabs_html(profiles_data: dict) -> str:
    tabs = profiles_data["tabs"]
    return f'''<nav class="tabs" role="tablist" aria-label="회사 고르기">
  <button type="button" class="tab is-active" role="tab" id="tab-company" aria-selected="true" aria-controls="panel-company" data-tab="company">{esc(tabs['company']['label'])}</button>
  <button type="button" class="tab" role="tab" id="tab-tech" aria-selected="false" aria-controls="panel-tech" data-tab="tech">{esc(tabs['tech']['label'])}</button>
  <a class="tab tab--link" href="#topics">전체 18개 주제 ↓</a>
</nav>'''


def homepage_pickers_html(snapshot: dict, profiles_data: dict, slug_map: dict) -> str:
    cats = {c["key"]: c for c in snapshot["categories"]}
    profiles = profiles_data["profiles"]
    panels = []
    for i, tab_key in enumerate(("company", "tech")):
        tab = profiles_data["tabs"][tab_key]
        cards = []
        for pid in tab["ids"]:
            p = profiles[pid]
            cat = cats[p["category"]]
            brand = next(b for b in cat["pool"] if b["name"] == p["name"])
            cards.append(pick_card_html(brand, cat, company_id=pid, sector=p["sector"],
                                        page_href=brand_page_rel(cat, brand, slug_map, "./")))
        hidden = "" if i == 0 else " hidden"
        panels.append(
            f'<div class="picker" id="panel-{tab_key}" role="tabpanel" aria-labelledby="tab-{tab_key}"{hidden}>'
            f'{"".join(cards)}</div>'
        )
    return '\n'.join(panels)


def interview_intro_html(snapshot: dict) -> str:
    """v12: one subtle line explaining the 3-turn training -> 면접 패스 -> 1분 답변 조립기 loop."""
    total_brands = sum(len(c["pool"]) for c in snapshot["categories"])
    return f'''<section class="home-intro" id="interview-intro" aria-label="면접 패스 3턴 훈련 구성">
  <p class="home-intro__text">회사를 고르면 <b>3턴 훈련</b>이 바로 시작돼요 — ① 경쟁사 차별화 ② 시장 관심도·핵심 사실 ③ 실전 질문 답변. 마치면 <b>경쟁사 묶임 지수</b>·<b>4주 흐름 성향</b>·<b>1분 답변 조립기</b>(3문장 초안)까지 담긴 <b>내 면접 패스</b>와 <b>D-day 복습 일정(.ics)</b>을 받아요. <b>심화 50문제+</b>는 회사를 고른 뒤 선택할 수 있어요.</p>
  <button type="button" class="btn btn--sm home-intro__btn" id="btn-random-quiz">랜덤 회사로 면접 패스 발급 →</button>
  <span class="sr-only">스냅샷 {total_brands}개 브랜드 · 측정 주 {esc(snapshot['week_start'])} · 출처 GenRank.com</span>
</section>'''


def hero_html_index(snapshot: dict | None = None, config: dict | None = None) -> str:
    # v12: 「면접 패스 (Interview Pass)」 — editorial ticket hero, 6 ticket-stub cards right below.
    week = snapshot["week_start"] if snapshot else ""
    serial = serial_no(snapshot, config) if snapshot else "NO. 0249 · 2026-W52"
    return f'''<section class="hero hero--pass">
    <p class="hero__eyebrow">INTERVIEW PASS · GENRANK 실측 · 측정 주 {esc(week)}</p>
    <h1 id="hero-title">면접 전날, 3분 면접 패스</h1>
    <p class="hero__sub" id="hero-sub">회사를 고르면 3턴 훈련 → 독자 계산 「경쟁사 묶임 지수」 → 1분 답변 조립기까지, 한 장의 면접 패스로</p>
    <p class="hero__serial" aria-hidden="true"><span class="serial__chip">{esc(serial)}</span><span class="serial__chip">3턴 · 약 3분</span><span class="serial__chip serial__chip--stamp">D-DAY</span></p>
  </section>'''


def hero_html_category(cat: dict, snapshot: dict) -> str:
    q0 = cat["questions"][0] if cat["questions"] else None
    q_href = q0["gr_url"] if q0 else cat["gr_url"]
    q_text = q0["text"] if q0 else cat["name"]
    return f'''<section class="hero hero--pass">
    <p class="hero__eyebrow">{esc(serial_no(snapshot))} · {esc(cat['name'])} · 8곳</p>
    <h1 id="hero-title">{esc(cat['name'])}</h1>
    <p class="hero__sub" id="hero-sub">{esc(cat['tagline'])} · 아래 8곳 중 하나를 골라 <b>면접 패스</b>를 발급받으세요.</p>
    <p><a class="qpill" id="question-pill" href="{esc(q_href)}" target="_blank" rel="noopener"><span class="qpill__cat" id="pill-cat">{esc(cat['name'])}</span><span class="qpill__sep" aria-hidden="true">·</span><span class="qpill__text" id="pill-text">“{esc(q_text)}”</span><span class="qpill__arrow" aria-hidden="true">↗</span></a></p>
    <p class="hero__src"><span class="srcbadge srcbadge--genrank">GenRank 실측</span> {gr_link_html(cat['gr_url'], aria=f"{cat['name']} GenRank 원본 보기 (새 탭)")} <span class="hero__src-note">측정 주 {esc(snapshot['week_start'])} · 방법론 v{esc(snapshot['methodology_version'])}</span></p>
  </section>'''


def category_picker_html(cat: dict, profiles_data: dict, slug_map: dict) -> str:
    profiles = profiles_data["profiles"]
    cards = []
    for brand in cat["pool"]:
        pid = profile_id_for_brand(profiles_data, brand["name"])
        if pid:
            p = profiles[pid]
            sector = f"{p['sector']} · GenRank {brand['rank']}위"
            company_id = pid
        else:
            sector = f"GenRank {fmt1(brand['score'])}점 · {trend_word(brand)}"
            company_id = brand["slug"]
        cards.append(pick_card_html(brand, cat, company_id=company_id, sector=sector,
                                    page_href=brand_page_rel(cat, brand, slug_map, "../../")))
    return f'''<section class="board" id="picker-view" aria-label="{esc(cat['name'])} 8곳">
  <p class="picker__hint"><b>8곳</b> 중 하나를 고르면 바로 1턴 훈련 질문이 시작돼요 · 3턴 · 약 3분</p>
  <div class="picker picker--cat" id="panel-{esc(cat['key'])}">
    {"".join(cards)}
  </div>
</section>'''


def topics_section_html(snapshot: dict, root: str, *, title: str = "주제별 데이터 둘러보기",
                        skip_key: str | None = None) -> str:
    cats = [c for c in snapshot["categories"] if c["key"] != skip_key]
    cards = []
    for c in cats:
        cards.append(
            f'<a class="topic" href="{root}c/{esc(c["key"])}/">'
            f'<strong>{esc(dir_label(c))}</strong>'
            f'<span>{esc(c["tagline"])}</span></a>'
        )
    return f'''<section class="topics" id="topics" aria-labelledby="topics-title">
  <h2 id="topics-title">{esc(title)}</h2>
  <p class="topics__note">GenRank.com 18개 주제의 실제 순위 8곳으로도 면접 훈련을 할 수 있어요. · 측정 주 {esc(snapshot['week_start'])}</p>
  <div class="topic-grid">{"".join(cards)}</div>
</section>'''


def other_categories_details_html(snapshot: dict, skip_key: str, root: str) -> str:
    cats = [c for c in snapshot["categories"] if c["key"] != skip_key]
    items = "".join(
        f'<a class="dirpill" href="{root}c/{esc(c["key"])}/">{esc(dir_label(c))}</a>' for c in cats
    )
    return f'''<details class="morecats" id="morecats">
  <summary>다른 주제도 해 보기 ({len(cats)}개)</summary>
  <div class="dirpills">{items}</div>
</details>'''


def srclist_html(cat: dict) -> str:
    return f'''<details class="srclist">
  <summary>이 주제의 GenRank.com 원문 링크 <span>질문 {len(cat['questions'])}개 · 8곳(가나다순) · 카테고리</span></summary>
  <ul class="srclist__grid">
    <li><a href="{esc(cat['gr_url'])}" target="_blank" rel="noopener">{esc(cat['name'])} 전체 순위 (GenRank.com) ↗</a></li>
    {''.join(f'<li><a href="{esc(q["gr_url"])}" target="_blank" rel="noopener">질문: {esc(q["text"])} ↗</a></li>' for q in cat['questions'])}
    {''.join(f'<li><a href="{esc(b["gr_url"])}" target="_blank" rel="noopener">{esc(b["name"])} ↗</a></li>' for b in sorted(cat['pool'], key=lambda x: x['name'].lower()))}
  </ul>
</details>'''


def howto_section() -> str:
    return '''<section class="info" id="howto" aria-labelledby="howto-title">
  <h2 id="howto-title">훈련 방법</h2>
  <p class="info__note">기본 3분 실전 훈련 3턴 · 선택 심화 50문제+ → 최종 피드백 · 가입 없이 · 휴대폰에서도 같은 화면</p>
  <div class="howto__grid">
    <ol class="rules">
      <li><span><b>회사 고르기.</b> 홈에서는 기업 6곳·AI·테크 12곳, 주제 페이지에서는 그 카테고리의 실제 GenRank 순위 8곳 중 아무 곳이나 고를 수 있어요. 고르면 <b>바로 1턴 훈련 질문</b>이 열려요.</span></li>
      <li><span><b>1턴 — 경쟁사 차별화.</b> “우리 회사 경쟁사, 어디라고 생각하세요?” 4곳 중 하나를 고르면, 실제 GenRank 동반 언급 데이터(1위 경쟁사 · 답변 수 · surfaces · questions)를 <b>면접 차별화 답변 포인트</b>로 정리해 줘요.</span></li>
      <li><span><b>2턴 — 시장 관심도·핵심 사실 체크.</b> 18개 프로필 회사는 핵심 사업·특징(공개 정보 기반)과 GenRank 실측 근거(순위·점수·변동·언급 지표)를, 그 외 회사는 이번 주 GenRank 순위와 지난주 대비 변동을 확인해요.</span></li>
      <li><span><b>3턴 — 실전 질문 답변 체크.</b> 18개 프로필 회사는 실제 면접 질문 형식(공개 정보 기반), 그 외 회사는 같은 카테고리 안에서의 위치(GenRank 실측)로 면접 준비를 점검해요.</span></li>
      <li><span><b>독자 계산 — 경쟁사 묶임 지수와 4주 흐름 성향.</b> GenRank 4주 동반 언급 그래프(2026-11-29~2026-12-20)의 답변 수만으로 <b>경쟁사 묶임 지수 = 함께 언급된 답변 ÷ 두 회사 중 하나라도 언급된 답변(합집합)</b>를 계산해 0~100%로 보여 줘요. 예: SK하이닉스 = 39 ÷ (50 + 52 − 39) = 61.9% → 카테고리 중앙값과 비교해 <b>비교 집중형</b>(50% 이상) / <b>독립 인지도형</b>(50% 미만)으로 나눠요. 최근 4주 점수 변화율과 변동폭으로 <b>안정형·급상승형·변동형</b>도 함께 계산합니다. 원문 페이지에는 없는, 두 지표를 교차해 새로 찾은 값이에요.</span></li>
      <li><span><b>내 면접 패스 + 1분 답변 조립기.</b> 3턴을 마치면 <b>면접 준비도 %</b>·<b>경쟁사 묶임 지수</b>·<b>4주 흐름 성향</b>·<b>보완 포인트</b>가 담긴 「내 면접 패스」(수험표 스타일)를 발급해요. 이어서 <b>1분 답변 조립기</b>에서 강점·차별화 포인트·직무 키워드 칩 3개를 고르면 3문장 1분 자기소개 초안이 바로 만들어지고, <b>답변 복사</b>·<b>면접 패스 PNG 저장</b>(1080×1350)·<b>도전장</b>(?challenge=)·<b>.ics 복습 일정</b>·<b>A4 1장 치트시트 인쇄</b>·<b>내 면접 준비함(localStorage)</b>으로 이어져요.</span></li>
      <li><span><b>선택 — 심화 50문제+ → 최종 모의면접 피드백.</b> 회사 화면과 피드백 리포트의 「심화 50문제+」 버튼으로 들어가는 선택 모드예요. 언급 지표·동반 언급·카테고리 비교·주간 흐름·면접 핵심 5개 주제로 회사마다 50문항 이상(회사에 따라 60~70문항)을 풀고, 주제별 정답률·취약 패턴 피드백·모의면접 예상 질문 3선을 받아요. 최소 10문항부터 피드백이 열리고 진행은 이 브라우저에 저장돼 이어서 풀 수 있어요.</span></li>
    </ol>
    <div>
      <h3 class="directory__sub" style="margin-top:0">무엇이 실측이고 무엇이 참고용인가요?</h3>
      <ul class="grades grades--text">
        <li><span class="g g--s">실</span><span><b>GenRank.com API v2 실측</b> — 이번 주 AI 답변 언급 순위·점수, 지난주 대비 변동, 함께 언급되는 경쟁사(답변·surfaces·questions), AI 서비스 6곳별 언급 횟수, 최근 5주 기록.</span></li>
        <li><span class="g">참</span><span><b>공개 정보 기반 참고</b> — 핵심 사업·키워드 요약과 18개 프로필 회사의 면접 실전 질문. 널리 알려진 공개 정보를 바탕으로 정리했어요.</span></li>
        <li><span class="g g--b">주</span><span><b>GenRank 점수(score)</b> — AI 답변 언급 빈도 지수이며 품질·판매 순위가 아닙니다. 카테고리 안에서만 비교할 수 있어요.</span></li>
      </ul>
      <p class="disclaimer">어떤 회사를 특별히 선호한다는 지표가 아니라, AI 답변에 얼마나 자주 이름이 나오는지를 보여 주는 데이터예요.</p>
    </div>
  </div>
</section>'''


def about_section(snapshot: dict) -> str:
    panel = snapshot.get("panel", [])
    panel_html = "".join(
        f'<li><span>{esc(p["label"])}</span><span class="w">{esc(panel_weight_pct(p.get("weight")))}</span></li>'
        for p in panel
    )
    gen = snapshot.get("generated_at", "")
    try:
        gen_txt = dt.datetime.fromisoformat(gen.replace("Z", "+00:00")).astimezone(dt.timezone(dt.timedelta(hours=9))).strftime("%Y-%m-%d %H:%M KST")
    except Exception:
        gen_txt = gen
    return f'''<section class="info" id="about" aria-labelledby="about-title">
  <h2 id="about-title">이 훈련에 쓰인 데이터</h2>
  <p class="info__note">출처: GenRank.com · 측정 주 {esc(snapshot['week_start'])} · 방법론 v{esc(snapshot['methodology_version'])}</p>
  <div class="about__grid">
    <div class="prose">
      <p><b>GenRank.com</b>은 ChatGPT·네이버 AI 브리핑·Claude·Gemini·구글 AI 개요·네이버 AI탭, 6개 AI 서비스에 매주 같은 질문을 던지고 답변에 나온 브랜드를 세어 순위를 냅니다. 이 면접 훈련은 그 주간 순위 상위 8개 브랜드와 최근 5주 기록, AI별 언급 횟수, 함께 언급된 경쟁사, 질문 원문을 <b>GenRank.com API v2</b>에서 받아 씁니다.</p>
      <p><b>실측으로 쓰는 값</b> — 이번 주 순위·점수(score), 지난주 대비 변동, 함께 언급되는 경쟁사(답변·surfaces·questions), AI 6곳별 언급 횟수(surfaces[])는 모두 GenRank.com API v2 응답에서 그대로 가져옵니다. 1턴·2턴(비프로필)·3턴(비프로필)·심화 50문제+의 정답과 해설도 이 값으로 만들며, 도구가 따로 추정하지 않습니다.</p>
      <p><b>참고용으로 쓰는 값</b> — 18개 프로필 회사의 핵심 사업·키워드 요약, 2턴 핵심 사실(Q1)·실전 질문(Q4), 심화 「면접 핵심」의 일부 문항은 공개된 회사 정보를 바탕으로 정리한 참고 내용입니다(<code>src/company_profiles.json</code>). 실적·점유율 같은 수치는 넣지 않았어요.</p>
      <p><b>점수(score)</b>는 답변 순위와 AI 서비스별 가중치를 더한 값이라 카테고리 안에서만 비교할 수 있습니다. 그래서 피드백 리포트에는 점수를 반올림해 1자리까지 보여 주고, 순위는 그 카테고리 안의 순위로 적습니다.</p>
      <p><b>이 브라우저에만 저장</b> — 「내 면접 준비함」·오답 복습 큐·1줄 메모·이전 도전 기록·심화 50문제+ 진행은 서버로 보내지 않고 이 브라우저의 <code>localStorage</code>에만 저장됩니다. 저장되지 않는 환경에서는 안내와 「다시 시도」 버튼을 보여 주고 면접 훈련은 그대로 동작합니다.</p>
      <p><b>독자 계산 값(새 발견)</b> — 「경쟁사 묶임 지수」는 GenRank <code>/categories/{{key}}/graph</code> 4주 창(2026-11-29~2026-12-20)의 <code>edges[].answers</code>(두 회사가 함께 언급된 답변) ÷ 합집합(<code>nodes[].answers</code>: 두 회사 중 하나라도 언급된 답변)이고, <code>co_top</code>이 없는 3개 브랜드는 「기록 없음」으로 둡니다. 한 주 언급 수(<code>mentions_total</code>)는 측정 창이 달라 분모로 쓰지 않습니다(4주 edge ÷ 한 주 mentions 합은 최대 112.5%가 나와 부적절). 「4주 흐름 성향」은 최근 5개 측정 주 점수 변화율 +20% 이상 → 급상승형, 변동폭(최대−최소)÷평균 15% 이상 → 변동형, 그 외 → 안정형입니다.</p>
      <p>순위는 매주 갱신됩니다. 이 사이트는 <b>측정 주 {esc(snapshot['week_start'])} (제{esc(snapshot['edition'])}주)</b> 스냅샷을 쓰고 있으며, 스냅샷 생성 시각은 {esc(gen_txt)}입니다. 새 측정 주가 시작되면 화면 위에 안내가 뜹니다.</p>
      <ul class="panel-list" aria-label="GenRank.com이 세는 AI 서비스 6곳과 가중치">{panel_html}</ul>
      <p><a href="{esc(snapshot.get('api_docs', 'https://www.genrank.com/api/v2/docs.md'))}" target="_blank" rel="noopener">GenRank.com API v2 문서 ↗</a> · <a href="{esc(snapshot.get('methodology_url', 'https://www.genrank.com/methodology?hl=ko'))}" target="_blank" rel="noopener">측정 방법론 v{esc(snapshot['methodology_version'])} ↗</a></p>
    </div>
    <aside class="maker-note">
      <h3>만든 사람의 한 줄</h3>
      <p>전기기능사와 Python을 공부하는 고등학생이 만들었습니다. 면접 전날, 한 장의 「면접 패스」로 지원할 회사의 핵심·경쟁사 묶임 지수·1분 답변 초안까지 정리하고 싶어서 — GenRank.com의 실제 언급 데이터를 「면접 패스 — 3분 기업 훈련 & 1분 답변 조립기」로 바꿨습니다. — 안효준, 참가 번호 0249</p>
      <p>GenRank.com 개발·영상 공모전 2027 개발 트랙 참가작입니다. GenRank.com이 운영하는 공식 서비스가 아니며, 브랜드 순위는 GenRank.com의 측정 결과이지 이 면접 훈련의 평가가 아닙니다.</p>
    </aside>
  </div>
</section>'''


def panel_weight_pct(w) -> str:
    try:
        v = float(w) * 100
        return f"{v:.0f}%" if abs(v - round(v)) < 0.05 else f"{v:.1f}%"
    except Exception:
        return ""


def footer_html(root: str, snapshot: dict, config: dict) -> str:
    return f'''<footer class="sitefoot">
  <div class="wrap sitefoot__inner">
    <p class="sitefoot__src"><strong>출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a></strong> · 측정 주 {esc(snapshot['week_start'])} (제{esc(snapshot['edition'])}주) · 방법론 v{esc(snapshot['methodology_version'])} · <b>AI 답변 언급 빈도 지수이며 품질·판매 순위가 아닙니다.</b></p>
    <p>점수는 GenRank.com 주간 점수(score)입니다. AI 언급 순위·경쟁사·언급 지표는 GenRank.com의 측정 결과이며, 핵심 사업·실전 질문은 공개 정보 기반 참고용입니다. GenRank.com이 운영하는 공식 서비스가 아닙니다.</p>
    <p>{esc(config['contest_name'])} {esc(config['track'])} 참가작 · 참가 번호 {esc(config['participant'])} · 만든 사람 {esc(config['maker'])}</p>
    <nav class="sitefoot__links" aria-label="추가 링크">
      <a href="{esc(snapshot.get('api_docs', ''))}" target="_blank" rel="noopener">GenRank.com API v2 문서</a>
      <a href="{esc(snapshot.get('methodology_url', ''))}" target="_blank" rel="noopener">측정 방법론 v{esc(snapshot['methodology_version'])}</a>
      <a href="{esc(config['contest_url'])}" target="_blank" rel="noopener">공모전 안내</a>
      <a href="{esc(config['repo_url'])}#readme" target="_blank" rel="noopener">소스·README</a>
      <a href="{root}#howto">훈련 방법</a>
      <a href="{root}#about">데이터 안내</a>
    </nav>
  </div>
</footer>'''


def page_payload(config: dict, snapshot: dict, profiles_data: dict, *, mode: str, cats: list[dict], root: str,
                 slug_map: dict, brand: dict | None = None) -> dict:
    light = [
        {"key": c["key"], "name": c["name"], "label": dir_label(c), "tagline": c["tagline"],
         "ranked_total": c["ranked_total"], "questions_total": c["questions_total"]}
        for c in snapshot["categories"]
    ]
    page = {
        "mode": mode,
        "root": root,
        "dataPath": root + "data/snapshot.json",
        "homeHref": root + "index.html",
    }
    if mode == "category":
        page["categoryKey"] = cats[0]["key"]
    if mode == "brand" and brand is not None:
        page["categoryKey"] = cats[0]["key"]
        page["categoryHref"] = root + "c/" + cats[0]["key"] + "/"
        page["brandId"] = brand["id"]
        page["brandSlug"] = slug_map[(cats[0]["key"], brand["id"])]
    brand_pages = {}
    for cat in cats:
        for b in cat["pool"]:
            brand_pages[b["id"]] = brand_page_rel(cat, b, slug_map, root)
    page["brandPages"] = brand_pages
    payload_profiles = {}
    for cat in cats:
        payload_profiles.update(profiles_for_category(snapshot, cat, profiles_data))
    tabs = None
    if mode == "index":
        tabs = {
            "company": {"label": profiles_data["tabs"]["company"]["label"], "ids": profiles_data["tabs"]["company"]["ids"]},
            "tech": {"label": profiles_data["tabs"]["tech"]["label"], "ids": profiles_data["tabs"]["tech"]["ids"]},
        }
    return {
        "config": {
            "siteName": config["site_name"],
            "baseUrl": config["base_url"],
            "repoUrl": config["repo_url"],
            "participant": config["participant"],
            "maker": config["maker"],
        },
        "page": page,
        "snapshot": {
            "weekStart": snapshot["week_start"],
            "previousWeek": snapshot["previous_week"],
            "edition": snapshot["edition"],
            "methodologyVersion": snapshot["methodology_version"],
            "generatedAt": snapshot["generated_at"],
        },
        "categories": cats,
        "profiles": payload_profiles,
        "tabs": tabs,
        "topics": light,
        "brandPages": brand_pages,
    }


# --------------------------------------------------------------------------- #
# v13-e: E-ink reader 4-tab shell (홈 · 회사 · 발견 · 내 기록)
# --------------------------------------------------------------------------- #
def monogram_of(name: str) -> str:
    """Two-character monogram for the calm monochrome cover tiles."""
    s = str(name or "").strip()
    parts = [p for p in s.replace("·", " ").split() if p]
    if len(parts) >= 2:
        return (parts[0][0] + parts[1][0]).upper()
    m = re.match(r"^([A-Za-z0-9]+)", s)
    if m and len(m.group(1)) >= 2:
        return m.group(1)[:2].upper()
    return s[:2]


def _default_focus_brand(snapshot: dict) -> tuple[dict, dict]:
    cats = {c["key"]: c for c in snapshot["categories"]}
    cat = cats.get("orgs-companies") or snapshot["categories"][0]
    brand = next((b for b in cat["pool"] if b["name"] == "SK하이닉스"), cat["pool"][0])
    return cat, brand


def gr_link_html(url: str, *, cls: str = "gr-link", label: str = "GenRank 원본 ↗", aria: str = "", link_id: str = "") -> str:
    """v14: one shared anchor shape so EVERY GenRank data block carries a clickable 원본 link."""
    iid = f' id="{esc(link_id)}"' if link_id else ""
    al = f' aria-label="{esc(aria)}"' if aria else ""
    return (f'<a{iid} class="{esc(cls)}" href="{esc(url)}" target="_blank" rel="noopener"{al}>'
            f'{esc(label)}</a>')


def home_evidence_line(cat: dict, brand: dict) -> str:
    """v14: one concise GenRank 실측 line for the active company card."""
    lk = rival_lock_of(cat, brand)
    mom = brand.get("momentum") or {}
    chg = mom.get("change_pct")
    chg_txt = (("+" if chg >= 0 else "") + f"{chg:.1f}%") if isinstance(chg, (int, float)) else "—"
    lock_bit = (f"‘{lk['rival_name']}’와 묶임 {lk['pct_txt']}%" if lk["has"] else "경쟁사 동반 언급 기록 없음")
    return (f"이번 주 {brand['rank']}위 · {fmt1(brand['score'])}점 · {lock_bit} · "
            f"최근 4주 {chg_txt} {mom.get('label') or ''}").strip()


def _rival_of(cat: dict, brand: dict) -> dict:
    """v15: auto-match the most frequently co-mentioned rival (co_top), else nearest mention-rate profile."""
    ct = brand.get("co_top") or {}
    pool = cat.get("pool") or []
    rb = None
    for x in pool:
        if x.get("name") == ct.get("name"):
            rb = x
            break
    lock = ct.get("lock") if isinstance(ct.get("lock"), dict) else None
    if rb is None:
        def rates(b):
            return {s["model_id"]: (s["mentions"] / s["trials"] if s.get("trials") else 0.0) for s in b.get("surfaces") or []}
        mine = rates(brand)
        best = None
        bd = None
        for x in pool:
            if x["id"] == brand["id"]:
                continue
            r = rates(x)
            keys = [k for k in mine if k in r]
            if not keys:
                continue
            d = sum((mine[k] - r[k]) ** 2 for k in keys)
            if bd is None or d < bd - 1e-12 or (abs(d - bd) < 1e-12 and best is not None and x["name"] < best["name"]):
                bd = d
                best = x
        return {"name": best["name"] if best else (ct.get("name") or "같은 주제 경쟁사"), "brand": best,
                "has_lock": False, "lock": None, "fallback": True}
    return {"name": ct.get("name") or rb["name"], "brand": rb, "has_lock": bool(lock and lock.get("pct") is not None),
            "lock": lock, "fallback": False}


def rival_compare_rows(cat: dict, brand: dict, rival: dict | None = None) -> list[dict]:
    """v15: side-by-side real metrics — must stay identical to src/app.js rivalCompareRows()."""
    rv = rival or _rival_of(cat, brand)
    rb = rv.get("brand")
    rows: list[dict] = []

    def pf(sign_val):
        return (("+" if sign_val >= 0 else "") + f"{sign_val:.1f}%")

    theirs_rank = f"{rb['rank']}위 · {fmt1(rb['score'])}점" if rb else "—"
    mine_rank = f"{brand['rank']}위 · {fmt1(brand['score'])}점"
    w = "tie"
    if rb:
        if brand["rank"] < rb["rank"] or (brand["rank"] == rb["rank"] and brand["score"] > rb["score"]):
            w = "mine"
        elif brand["rank"] > rb["rank"] or (brand["rank"] == rb["rank"] and brand["score"] < rb["score"]):
            w = "rival"
    rows.append({"key": "index", "label": "이번 주 순위·점수", "mine": mine_rank, "theirs": theirs_rank, "winner": w,
                 "link": brand["gr_url"]})

    m1 = brand.get("momentum") or {}
    m2 = (rb.get("momentum") or {}) if rb else {}
    c1 = m1.get("change_pct")
    c2 = m2.get("change_pct")
    mine_m = f"{m1.get('label', '—')} {pf(c1)}" if c1 is not None else "기록 없음"
    theirs_m = f"{m2.get('label', '—')} {pf(c2)}" if (rb and c2 is not None) else "—"
    w = "tie"
    if rb and c1 is not None and c2 is not None:
        w = "mine" if c1 > c2 else ("rival" if c1 < c2 else "tie")
    rows.append({"key": "momentum", "label": "최근 4주 점수 흐름", "mine": mine_m, "theirs": theirs_m, "winner": w,
                 "link": brand["gr_url"]})

    def top_surf(b):
        ts = b.get("top_surface") or {}
        t = ts.get("trials") or 0
        rate = (ts.get("mentions", 0) / t * 100.0) if t else 0.0
        return (f"{ts.get('label', '—')} {ts.get('mentions', 0)}/{t} ({rate:.1f}%)", rate, ts)

    mine_t, r1, ts1 = top_surf(brand)
    theirs_t, r2 = ("—", -1.0)
    if rb:
        theirs_t, r2, _ = top_surf(rb)
    w = "tie"
    if rb:
        if r1 > r2:
            w = "mine"
        elif r1 < r2:
            w = "rival"
    rows.append({"key": "top_model", "label": "강세 AI 모델 (최다 언급률)", "mine": mine_t, "theirs": theirs_t, "winner": w,
                 "link": brand["gr_url"]})

    lk = rv.get("lock")
    if lk and rb:
        solo1 = lk["self"] - lk["shared"]
        solo2 = lk["rival"] - lk["shared"]
        w = "mine" if solo1 > solo2 else ("rival" if solo1 < solo2 else "tie")
        rows.append({"key": "solo", "label": "단독 언급 답변 (4주)",
                     "mine": f"{solo1}답변 단독", "theirs": f"{solo2}답변 단독", "winner": w,
                     "link": brand["gr_url"]})
        rows.append({"key": "shared", "label": "함께 언급 · 묶임 지수 (4주)",
                     "mine": f"{lk['shared']}/{lk['union']}답변 · {lk['pct']:.1f}%",
                     "theirs": f"{lk['shared']}/{lk['union']}답변 · {lk['pct']:.1f}%", "winner": "shared",
                     "link": (brand.get("co_top") or {}).get("gr_url") or cat["gr_url"]})

    def total_rate(b):
        t = b.get("trials_total") or 0
        return (b.get("mentions_total", 0) / t * 100.0) if t else 0.0

    tr1 = total_rate(brand)
    tr2 = total_rate(rb) if rb else -1.0
    w = "tie"
    if rb:
        w = "mine" if tr1 > tr2 else ("rival" if tr1 < tr2 else "tie")
    rows.append({"key": "total", "label": "6개 AI 전체 언급률",
                 "mine": f"{brand.get('mentions_total', 0)}/{brand.get('trials_total', 0)} ({tr1:.1f}%)",
                 "theirs": (f"{rb.get('mentions_total', 0)}/{rb.get('trials_total', 0)} ({tr2:.1f}%)" if rb else "—"),
                 "winner": w, "link": brand["gr_url"]})
    return rows


def rival_table_html(cat: dict, brand: dict) -> str:
    rv = _rival_of(cat, brand)
    rb = rv.get("brand")
    rows = rival_compare_rows(cat, brand, rv)
    mark = {"mine": '<span class="rcmp__win">우리 우위</span>', "rival": '<span class="rcmp__win rcmp__win--rival">경쟁사 우위</span>',
            "tie": '<span class="rcmp__tie">동일</span>', "shared": '<span class="rcmp__tie">공통</span>'}
    body = []
    for r in rows:
        my_mark = mark[r["winner"]] if r["winner"] == "mine" else ""
        th_mark = mark[r["winner"]] if r["winner"] == "rival" else ""
        body.append(
            f'<tr data-row="{esc(r["key"])}"><th scope="row">{esc(r["label"])}' + (f'{my_mark}' if r["winner"] in ("tie", "shared") else "") + '</th>'
            f'<td class="rcmp__mine">{esc(r["mine"])}{my_mark}</td>'
            f'<td class="rcmp__rival">{esc(r["theirs"])}{th_mark}</td>'
            f'<td class="rcmp__src">{gr_link_html(r["link"], cls="rcmp__link", aria="이 항목 GenRank 원본 보기 (새 탭)")}</td></tr>'
        )
    rival_href = (rb.get("gr_url") if rb else ((brand.get("co_top") or {}).get("gr_url") or cat["gr_url"]))
    lk = rv.get("lock")
    formula = ""
    if lk and rb:
        formula = (f'<p class="rcmp__formula">묶임 지수 {lk["pct"]:.1f}% = 함께 언급 {lk["shared"]} ÷ 합집합 {lk["union"]} '
                   f'({lk["self"]} + {lk["rival"]} − {lk["shared"]}) · 같은 주제 {lk["n"]}곳 중앙값 {lk["median"]:.1f}% · '
                   f'4주 창 {esc(lk["window_from"])}~{esc(lk["window_to"])} · {esc(cat["name"])}</p>')
    elif rb:
        formula = ('<p class="rcmp__formula">동반 언급 1위 기록이 없어 같은 주제 8곳 중 6개 모델 언급률이 가장 비슷한 '
                   '회사를 자동 매칭했습니다 · 출처: GenRank.com</p>')
    return (f'<table class="rcmp" id="rival-table" aria-label="경쟁사 실측 비교표">'
            f'<caption class="rcmp__cap">두 회사의 실측 차이 — 각 항목 오른쪽 GenRank 원본에서 바로 확인</caption>'
            f'<thead><tr><th scope="col">항목</th>'
            f'<th scope="col" class="rcmp__mine">{esc(brand["name"])} '
            f'{gr_link_html(brand["gr_url"], cls="rcmp__link", aria=f"{brand["name"]} GenRank 원본 보기 (새 탭)")}</th>'
            f'<th scope="col" class="rcmp__rival">{esc(rv["name"])} '
            f'{gr_link_html(rival_href, cls="rcmp__link", aria=f"{rv["name"]} GenRank 원본 보기 (새 탭)")}</th>'
            f'<th scope="col" class="rcmp__src">원본</th></tr></thead>'
            f'<tbody>{"".join(body)}</tbody></table>{formula}')


def home_findings_html(snapshot: dict) -> str:
    """v15: the 3 computed real-data findings printed directly on the home screen (not a hidden tab)."""
    ds = snapshot.get("v15_discoveries") or []
    if not ds:
        return ""
    items = []
    for d in ds:
        if d["id"] == "model_gap":
            brand = d["brand_name"]
            line = (f"‘{brand}’는 6개 AI 중 {d['first_count']}곳에서 1위인데, ‘{d['lo_label']}’에서는 {d['lo_rank']}위"
                    f"({d['lo_rate_txt']}%) — 같은 주에 언급률이 {d['gap_txt']}%p 갈렸습니다.")
            formula = (f"<b>{d['gap_txt']}%p</b> = {d['hi_label']} {d['hi_mentions']}/{d['hi_trials']} ({d['hi_rate_txt']}%) − "
                       f"{d['lo_label']} {d['lo_mentions']}/{d['lo_trials']} ({d['lo_rate_txt']}%) · {d['cat_name']} {d['brand_rank']}위")
            why = "면접 답변에서 가장 잘 나오는 모델의 문장을 근거로 고르고, 약한 모델에선 수치를 더 또렷이 말하세요."
            links = [(d["gr_url"], f"{brand} GenRank 원본 보기 (새 탭)"), (d["cat_gr_url"], f"{d['cat_name']} GenRank 원본 보기 (새 탭)")]
        elif d["id"] == "co_lock":
            line = (f"두 회사 ‘{d['brand_name']}’·‘{d['rival_name']}’ — 4주 {d['union']}답변 전부에서 함께 언급됐고, "
                    f"한 번도 단독으로 나오지 않았습니다(묶임 {d['pct_txt']}%).")
            formula = (f"<b>{d['pct_txt']}%</b> = 함께 언급 {d['shared']} ÷ 합집합 {d['union']} "
                       f"({d['self']} + {d['rival_answers']} − {d['shared']}) · 중앙값 {d['median']:.1f}% 대비 {d['delta_txt']}%p · "
                       f"{esc(d['cat_name'])}")
            why = "두 회사 중 하나를 뽑는 질문에서 ‘왜 여기여야 하나’를 먼저 말할 준비가 돼 있어야 합니다."
            links = [(d["gr_url"], f"{d['brand_name']} GenRank 원본 보기 (새 탭)"),
                     (d["rival_gr_url"], f"{d['rival_name']} GenRank 원본 보기 (새 탭)")]
        else:
            line = (f"같은 ‘{d['brand_name']}’인데 ‘{d['hi_cat_name']}’에선 {d['hi_rank']}위({d['hi_score']:.1f}점), "
                    f"‘{d['lo_cat_name']}’에선 {d['lo_rank']}위({d['lo_score']:.1f}점) — 주제가 바뀌면 점수가 {d['score_ratio_txt']}배 차이 납니다.")
            formula = (f"<b>{d['score_ratio_txt']}배</b> = {d['hi_score']:.1f}점 ÷ {d['lo_score']:.1f}점 · "
                       f"순위 차 {d['hi_rank']}위 ↔ {d['lo_rank']}위 = {d['rank_gap']}계단")
            why = "같은 회사도 질문의 주제에 따라 순위가 달라집니다. 지원하는 공고의 주제 페이지로 수치를 확인하세요."
            links = [(d["gr_url"], f"{d['brand_name']} GenRank 원본 보기 (새 탭)"),
                     (d["hi_cat_gr_url"], f"{d['hi_cat_name']} GenRank 원본 보기 (새 탭)"),
                     (d["lo_cat_gr_url"], f"{d['lo_cat_name']} GenRank 원본 보기 (새 탭)")]
        link_html = " ".join(gr_link_html(url, aria=aria) for url, aria in links)
        items.append(
            f'<li class="efind-item" data-finding="{esc(d["id"])}" id="finding-{esc(d["id"])}">'
            f'<p class="efind-item__top"><span class="efind-item__num">{esc(d["num"])}</span>'
            f'<span class="efind-item__kicker">{esc(d["kicker"])}</span>'
            f'<span class="efind-item__brand">{esc(d["brand_name"])}</span></p>'
            f'<p class="efind-item__line">{esc(line)}</p>'
            f'<p class="efind-item__formula">{formula} {link_html}</p>'
            f'<p class="efind-item__why">{esc(why)}</p></li>'
        )
    return f'''<section class="efind" id="home-findings" aria-labelledby="home-findings-title">
        <div class="efind__head">
          <p class="efind__eyebrow">실측에서 처음 나온 사실 3</p>
          <h2 id="home-findings-title">144개 브랜드를 전수 계산해 보니</h2>
          <p class="efind__note">GenRank API v2 실측 · 측정 주 {esc(snapshot['week_start'])} · 18개 주제 144개 브랜드 · 새 API 호출 0회</p>
        </div>
        <ol class="efind-list">{"".join(items)}</ol>
      </section>'''


def home_rival_log_html() -> str:
    return '''<section class="rlog" id="home-rival-log" aria-label="맞대결 기록과 약점 질문">
        <p class="rlog__label">맞대결 연습 기록 · 약점 질문</p>
        <p class="rlog__summary" id="rival-log-summary">맞대결 기록 없음 — 첫 맞대결을 시작하면 연속 기록과 약점 질문이 여기에 쌓입니다.</p>
        <ul class="rweaks" id="rival-weak-list"></ul>
        <p class="rlog__note">이 브라우저(localStorage)에만 저장 · 점수 70점 미만 또는 실측 근거가 빠진 질문은 약점 질문으로 남습니다.</p>
      </section>'''


def eink_home_view_html(snapshot: dict) -> str:
    cat, brand = _default_focus_brand(snapshot)
    lk = rival_lock_of(cat, brand)
    edition = str(snapshot.get("edition", ""))
    week = edition[:4] + "-W" + edition[5:] if len(edition) == 7 and edition[4] == "-" else edition
    mono = monogram_of(brand["name"])
    evidence = home_evidence_line(cat, brand)
    rv = _rival_of(cat, brand)
    findings = home_findings_html(snapshot)
    rlog = home_rival_log_html()
    return f'''<div class="tabview tabview--home" id="view-home" data-view="home" role="tabpanel" aria-labelledby="tab-home">
      <header class="statusbar">
        <span class="statusbar__brand">면접 준비</span>
        <span class="statusbar__week num" id="status-week">{esc(week)}</span>
      </header>
      <div class="home-grid">
        <div class="home-main">
          <h1 class="etitle">경쟁사 맞대결 1분 압박 면접관</h1>
          <section class="ehero" id="ehero" aria-label="면접 D-day">
            <p class="ehero__dday" id="hero-dday">D-day</p>
            <button type="button" class="ehero__sub" id="hero-dday-btn" aria-expanded="false">면접일 정하기 ›</button>
            <input type="date" class="ehero__date" id="dday-quick-date" aria-label="면접일 선택" hidden>
          </section>
          <p class="eledger" id="home-ledger" aria-label="훈련 현황"><span>연속 훈련일 <b id="stat-streak">0</b>일</span><span class="eledger__sep" aria-hidden="true">·</span><span>실전 답변 <b id="stat-answers">0</b>회</span><span class="eledger__sep" aria-hidden="true">·</span><span>평균 키워드 적중 <b id="stat-hit">0%</b></span></p>
          <section class="efocus" id="focus-company" aria-label="지금 지원할 회사">
            <h2 class="efocus__label">지금 지원할 회사<button type="button" class="efocus__change" id="btn-change-company">회사 바꾸기 ›</button></h2>
            <div class="efocus__body">
              <div class="efocus__cover" id="focus-cover" aria-hidden="true">{esc(mono)}</div>
              <div class="efocus__info">
                <p class="efocus__name" id="focus-name">{esc(brand["name"])}</p>
                <p class="efocus__meta" id="focus-meta">{esc(dir_label(cat))} · 경쟁사 {esc(lk["rival_name"] or rv["name"] or "—")}</p>
                <p class="efocus__ev" id="focus-evidence"><span class="srcbadge srcbadge--genrank">GenRank 실측</span> <span id="focus-ev-text">{esc(evidence)}</span></p>
                {gr_link_html(brand["gr_url"], cls="gr-link", aria=f"{brand['name']} GenRank 원본 보기 (새 탭)", link_id="focus-gr")}
              </div>
            </div>
            <div class="efocus__ctas">
              <button type="button" class="btn btn--primary efocus__cta" id="btn-rival-start">경쟁사 맞대결 1분 압박 시작</button>
              <button type="button" class="btn efocus__cta efocus__cta--ghost" id="btn-voice-start">1분 음성 답변 시작</button>
            </div>
            <div class="efocus__alt">
              <button type="button" class="linkbtn" id="btn-type-start">키보드로 60초 연습</button>
              <span class="efocus__dot" aria-hidden="true">·</span>
              <button type="button" class="linkbtn" id="btn-demo-grade">예시 답변으로 채점 미리보기</button>
            </div>
          </section>
        </div>
        <aside class="home-side">
          {findings}
          {rlog}
        </aside>
      </div>
    </div>'''


def voice_view_html(snapshot: dict) -> str:
    """v14: 60-second voice pressure session shell (question, timer, mic meter, live transcript, typing fallback)."""
    cat, brand = _default_focus_brand(snapshot)
    lk = rival_lock_of(cat, brand)
    rival = lk["rival_name"] or "같은 주제 경쟁사"
    pct = f"{lk['pct_txt']}%" if lk["has"] else "기록 없음"
    data = (f"이번 주 {brand['rank']}위 · {fmt1(brand['score'])}점 · ‘{rival}’와 함께 언급 "
            f"{lk['shared'] if lk['has'] else 0}답변 · 묶임 지수 {pct}")
    q = (f"‘{brand['name']}’가 이번 주 {dir_label(cat)} {brand['rank']}위입니다. 가장 자주 함께 언급되는 "
         f"경쟁사는 ‘{rival}’예요. ‘{rival}’와 비교해 ‘{brand['name']}’만의 차별점 하나와 그 근거를 60초 안에 말해 보세요.")
    return f'''<section class="voice" id="voice-view" hidden aria-label="1분 음성 압박 면접">
      <header class="vhead">
        <button type="button" class="linkbtn" id="voice-back">← 돌아가기</button>
        <span class="vhead__tag" id="voice-mode-tag">음성 모드 · 60초</span>
      </header>
      <div class="vq">
        <p class="vq__eyebrow"><span id="voice-eyebrow-label">압박 질문</span> <span class="srcbadge srcbadge--genrank">GenRank 실측</span></p>
        <h2 class="vq__text" id="voice-question">{esc(q)}</h2>
        <p class="vq__data" id="voice-data">{esc(data)}</p>
        <p class="vq__src">{gr_link_html(brand["gr_url"], link_id="voice-gr-link")}</p>
      </div>
      <p class="vrival-facts" id="voice-rival-facts" hidden></p>
      <div class="vclock">
        <p class="vclock__num" id="voice-countdown" aria-label="남은 시간"><b id="voice-count">60.0</b><span>s</span></p>
        <div class="vbar" id="voice-bar" role="progressbar" aria-label="60초 진행" aria-valuemin="0" aria-valuemax="60" aria-valuenow="0"><span class="vbar__fill" id="voice-bar-fill"></span></div>
      </div>
      <div class="vmic" id="voice-mic">
        <span class="vmic__label" id="voice-mic-status">마이크 대기</span>
        <span class="vmic__track" aria-hidden="true"><span class="vmic__level" id="voice-mic-level"></span></span>
      </div>
      <div class="vtranscript" id="voice-transcript" aria-live="polite"></div>
      <textarea class="vtype" id="voice-textarea" placeholder="여기에 60초 동안 말할 답을 입력하세요. 타이머는 그대로 흐릅니다." aria-label="60초 타이핑 답변" hidden></textarea>
      <p class="vstats" id="voice-stats">0자 · 0어절 · 60.0초 남음</p>
      <div class="voice-error" id="voice-error" role="alert" hidden></div>
      <div class="vactions">
        <button type="button" class="btn btn--primary" id="voice-stop">답변 완료 &amp; 즉시 채점</button>
        <button type="button" class="btn" id="voice-sample">예시 답변 넣어 보기</button>
      </div>
      <p class="vhint" id="voice-hint">60초가 지나면 자동으로 채점돼요. 말을 멈춰도 타이머는 계속 흐릅니다.</p>
    </section>'''


def vreport_view_html(snapshot: dict) -> str:
    """v14: instant speech & GenRank fact-check report shell — filled by src/app.js from snapshot.json."""
    cat, brand = _default_focus_brand(snapshot)
    lk = rival_lock_of(cat, brand)
    return f'''<section class="vreport" id="vreport-view" hidden aria-label="1분 답변 즉시 채점 리포트">
      <header class="vrep-head">
        <p class="vrep-kicker">1분 답변 즉시 채점 <span class="srcbadge srcbadge--genrank">GenRank 실측</span></p>
        <h1 class="vrep-title" id="vf-title">{esc(brand["name"])}</h1>
        <p class="vrep-meta" id="vf-meta">{esc(dir_label(cat))} · 이번 주 {brand["rank"]}위 · {fmt1(brand["score"])}점</p>
        <div class="vscore">
          <b class="vscore__num" id="vf-score">0</b><span class="vscore__den">/ 100</span>
          <p class="vscore__verdict" id="vf-verdict">채점 대기</p>
          <p class="vscore__delta" id="vf-delta">첫 시도</p>
        </div>
      </header>
      <div id="vf-body">
        <section class="vrep-block" id="vf-keywords">
          <h2 class="vrep-h">GenRank 실측 키워드 적중표 <span class="srcbadge srcbadge--genrank">GenRank 실측</span></h2>
          <ul class="kwlist" id="vf-kw-list"></ul>
        </section>
        <section class="vrep-block" id="vf-habits">
          <h2 class="vrep-h">말하기 습관 분석</h2>
          <div class="vhabs" id="vf-habits-body"></div>
          <div class="vcliche" id="vf-cliche-advice"></div>
        </section>
        <section class="vrep-block" id="vf-followup">
          <h2 class="vrep-h">맞춤 압박 꼬리질문 1개</h2>
          <p class="vfq" id="vf-followup-q"></p>
          <p class="vfq__ev" id="vf-followup-ev"></p>
        </section>
        <section class="vrep-block" id="vf-draft">
          <h2 class="vrep-h">3문장 개선 답변 초안</h2>
          <ol class="vdraft" id="vf-draft-list"></ol>
        </section>
      </div>
      <section class="vrep-actions" id="vf-actions" aria-label="다음 할 일">
        <p class="vrep-actions__label">바로 이어서 할 일</p>
        <button type="button" class="btn btn--primary" id="vf-btn-retry">같은 질문 60초 다시 도전</button>
        <button type="button" class="btn" id="vf-btn-followup">꼬리질문 바로 연습</button>
        <div class="vrep-actions__grid">
          <button type="button" class="btn" id="vf-btn-ics">복습 일정 .ics 저장</button>
          <button type="button" class="btn" id="vf-btn-png">결과 카드 PNG 저장 (1080×1350)</button>
          <button type="button" class="btn" id="vf-btn-copy">개선 답변 복사</button>
        </div>
        <div class="vrep-secondary">
          <button type="button" class="linkbtn" id="vf-btn-drill">50문제+ 심화 훈련</button>
          <span aria-hidden="true">·</span>
          <button type="button" class="linkbtn" id="vf-btn-turns">3턴 훈련</button>
          <span aria-hidden="true">·</span>
          <button type="button" class="linkbtn" id="vf-btn-home">홈으로</button>
        </div>
        <p class="rec-msg" id="vf-msg" aria-live="polite"></p>
      </section>
      <p class="vrep-src" id="vf-src">출처: GenRank.com · 측정 주 {esc(snapshot['week_start'])} · 방법론 v{esc(snapshot['methodology_version'])} · 음성 인식은 브라우저 내장 Web Speech API, 채점은 기기 안에서만 계산(새 API 호출 0회) · {gr_link_html(brand["gr_url"], link_id="vf-src-gr")}</p>
    </section>'''


def rival_view_html(snapshot: dict) -> str:
    """v15: 「경쟁사 맞대결 — 왜 거기 말고 우리죠?」 briefing screen with real side-by-side table."""
    cat, brand = _default_focus_brand(snapshot)
    rv = _rival_of(cat, brand)
    rb = rv.get("brand")
    rival = rv["name"]
    q = (f"{brand['name']} 지원자님, {rival} 말고 꼭 {brand['name']}여야 하는 이유를 60초 안에 말씀해 보세요.")
    lk = rv.get("lock")
    mom = brand.get("momentum") or {}
    chg = mom.get("change_pct")
    chg_txt = (("+" if chg >= 0 else "") + f"{chg:.1f}%") if isinstance(chg, (int, float)) else "—"
    if lk:
        data = (f"이번 주 {dir_label(cat)} {brand['rank']}위 · {fmt1(brand['score'])}점 · ‘{rival}’와 함께 언급 "
                f"{lk['shared']}답변(묶임 {lk['pct']:.1f}%) · 최근 4주 {chg_txt} {mom.get('label') or ''}")
    else:
        data = (f"이번 주 {dir_label(cat)} {brand['rank']}위 · {fmt1(brand['score'])}점 · 같은 주제 8곳 중 모델별 언급률이 "
                f"가장 비슷한 ‘{rival}’를 자동 매칭 · 최근 4주 {chg_txt} {mom.get('label') or ''}")
    table = rival_table_html(cat, brand)
    return f'''<section class="rival" id="rival-view" hidden aria-label="경쟁사 맞대결 브리핑">
      <header class="vhead">
        <button type="button" class="linkbtn" id="rival-back">← 돌아가기</button>
        <span class="vhead__tag" id="rival-mode-tag">경쟁사 맞대결 · 브리핑</span>
      </header>
      <div class="vq rvq">
        <p class="vq__eyebrow">왜 거기 말고 우리죠? <span class="srcbadge srcbadge--genrank">GenRank 실측</span></p>
        <h2 class="vq__text" id="rival-question">{esc(q)}</h2>
        <p class="vq__data" id="rival-data">{esc(data)}</p>
        <p class="vq__src">{gr_link_html(brand["gr_url"], link_id="rival-gr-link")}</p>
      </div>
      <div class="rcmp-host" id="rival-table-host">{table}</div>
      <div class="vactions rvactions">
        <button type="button" class="btn btn--primary" id="rival-start-voice">60초 말하기 시작</button>
        <button type="button" class="btn" id="rival-start-type">타이핑으로 답하기</button>
        <button type="button" class="btn" id="rival-demo">예시 답변으로 채점 미리보기</button>
      </div>
      <p class="vhint">표의 우리 회사 수치(순위·점수·4주 흐름·강세 모델·단독 언급)를 답변에 넣으면 적중으로 채점되고, 경쟁사에도 통하는 뻔한 표현은 감점됩니다.</p>
    </section>'''


def rival_report_view_html(snapshot: dict) -> str:
    """v15: instant rival head-to-head report — own-keyword hits vs generic-answer penalty + follow-up + 3-sentence draft."""
    cat, brand = _default_focus_brand(snapshot)
    rv = _rival_of(cat, brand)
    return f'''<section class="rival-report" id="rival-report-view" hidden aria-label="경쟁사 맞대결 즉시 채점 리포트">
      <header class="vrep-head">
        <p class="vrep-kicker">경쟁사 맞대결 즉시 채점 <span class="srcbadge srcbadge--genrank">GenRank 실측</span></p>
        <h1 class="vrep-title" id="rf-title">{esc(brand["name"])} vs {esc(rv["name"])}</h1>
        <p class="vrep-meta" id="rf-meta">{esc(dir_label(cat))} · 이번 주 {brand["rank"]}위 · {fmt1(brand["score"])}점</p>
        <div class="vscore">
          <b class="vscore__num" id="rf-score">0</b><span class="vscore__den">/ 100</span>
          <p class="vscore__verdict" id="rf-verdict">채점 대기</p>
          <p class="vscore__delta" id="rf-delta">첫 시도</p>
        </div>
      </header>
      <div id="rf-body">
        <section class="vrep-block" id="rf-keywords">
          <h2 class="vrep-h">내 회사 고유 실측 키워드 적중 <span class="srcbadge srcbadge--genrank">GenRank 실측</span></h2>
          <ul class="kwlist" id="rf-kw-list"></ul>
        </section>
        <section class="vrep-block" id="rf-generic">
          <h2 class="vrep-h">뻔한 답변 감점</h2>
          <div class="rgen" id="rf-generic-body"></div>
        </section>
        <section class="vrep-block" id="rf-followup">
          <h2 class="vrep-h">맞대결 꼬리질문 1개</h2>
          <p class="vfq" id="rf-followup-q"></p>
          <p class="vfq__ev" id="rf-followup-ev"></p>
        </section>
        <section class="vrep-block" id="rf-draft">
          <h2 class="vrep-h">3문장 차별화 초안</h2>
          <ol class="vdraft" id="rf-draft-list"></ol>
        </section>
      </div>
      <section class="vrep-actions" id="rf-actions" aria-label="다음 할 일">
        <p class="vrep-actions__label">바로 이어서 할 일</p>
        <button type="button" class="btn btn--primary" id="rf-btn-retry">같은 맞대결 60초 다시 도전</button>
        <button type="button" class="btn" id="rf-btn-voice">1분 음성 답변으로 이어서</button>
        <div class="vrep-actions__grid">
          <button type="button" class="btn" id="rf-btn-weak">약점 질문에 저장</button>
          <button type="button" class="btn" id="rf-btn-copy">차별화 초안 복사</button>
          <button type="button" class="btn" id="rf-btn-home">홈으로</button>
        </div>
        <p class="rec-msg" id="rf-msg" aria-live="polite"></p>
      </section>
      <p class="vrep-src" id="rf-src">출처: GenRank.com · 측정 주 {esc(snapshot['week_start'])} · 방법론 v{esc(snapshot['methodology_version'])} · 채점은 기기 안에서만 계산(새 API 호출 0회) · {gr_link_html(brand["gr_url"], link_id="rf-src-gr")}</p>
    </section>'''


def companies_view_html(snapshot: dict, slug_map: dict) -> str:
    profiles = load_profiles()
    profiles_by_name = {p["name"]: pid for pid, p in profiles["profiles"].items()}
    pills = [f'<button type="button" class="filterpill is-active" data-topic="all" aria-pressed="true">전체</button>']
    rows = []
    n_brands = 0
    for c in snapshot["categories"]:
        pills.append(f'<button type="button" class="filterpill" data-topic="{esc(c["key"])}" aria-pressed="false">{esc(dir_label(c))}</button>')
        for b in c["pool"]:
            n_brands += 1
            lk = rival_lock_of(c, b)
            mom = b.get("momentum") or {}
            label = mom.get("label") or "—"
            meta = (f"묶임 {lk['pct_txt']}% · {label}" if lk["has"] else f"묶임 기록 없음 · {label}")
            pid = profiles_by_name.get(b["name"])
            company_id = pid or b.get("slug") or b["id"]
            mono = monogram_of(b["name"])
            mono_cls = "monogram" + (" monogram--long" if len(mono) > 2 else "")
            search_key = esc((b["name"] + " " + c["name"] + " " + dir_label(c)).lower())
            aria = f"{b['name']} — {dir_label(c)} {b['rank']}위. {meta}. 3턴 훈련 시작"
            rows.append(
                f'<div class="company-line" data-topic="{esc(c["key"])}">'
                f'<button type="button" class="company-row" data-category="{esc(c["key"])}" data-entity-id="{esc(b["id"])}" '
                f'data-company-id="{esc(company_id)}" data-topic="{esc(c["key"])}" data-name="{search_key}" aria-label="{esc(aria)}">'
                f'<span class="{mono_cls}" aria-hidden="true">{esc(mono)}</span>'
                f'<span class="company-row__text"><span class="company-row__name">{esc(b["name"])}</span>'
                f'<span class="company-row__meta">{esc(meta)}</span></span>'
                f'<span class="company-row__chev" aria-hidden="true">›</span></button>'
                f'<div class="company-tools">'
                f'<button type="button" class="mini-btn company-voice" data-category="{esc(c["key"])}" data-entity-id="{esc(b["id"])}" '
                f'data-company-id="{esc(company_id)}" aria-label="{esc(b["name"])} 1분 음성 면접 시작">1분 음성</button>'
                f'{gr_link_html(b["gr_url"], cls="mini-link gr-mini", aria=f"{b['name']} GenRank 원본 보기 (새 탭)")}'
                f'</div></div>'
            )
    n_cats = len(snapshot["categories"])
    return f'''<div class="tabview" id="view-companies" data-view="companies" role="tabpanel" aria-labelledby="tab-companies" hidden>
      <header class="pagehead"><h1>회사</h1><p id="company-count">{n_brands}개 브랜드 · {n_cats}개 주제 · 1분 음성 / 3턴 훈련</p></header>
      <div class="searchbox"><input type="search" class="searchbox__input" id="company-search" placeholder="회사·주제 검색" aria-label="회사 검색" autocomplete="off" enterkeyhint="search"></div>
      <div class="topicpills" id="topic-pills" role="group" aria-label="주제 필터">{"".join(pills)}</div>
      <p class="company-hint">회사 이름을 누르면 <b>3턴 훈련</b>, <b>1분 음성</b>을 누르면 그 회사 <b>60초 음성 압박 면접</b>이 바로 시작돼요. 모든 수치 옆 <b>GenRank 원본 ↗</b>에서 원문을 확인할 수 있어요.</p>
      <div class="company-list" id="company-list" role="list">{"".join(rows)}</div>
      <p class="company-empty" id="company-empty" hidden>조건에 맞는 회사가 없어요. 검색어나 주제를 바꿔 보세요.</p>
      {topics_section_html(snapshot, "./", title="주제별 페이지로 보기")}
      {howto_section()}
      {about_section(snapshot)}
    </div>'''


def discoveries_view_html(snapshot: dict, slug_map: dict) -> str:
    cat, brand = _default_focus_brand(snapshot)
    cards = discovery_cards_html(snapshot, slug_map)
    svg = position_matrix_svg(cat, brand, svg_id="disc-position-svg")
    return f'''<div class="tabview" id="view-discoveries" data-view="discoveries" role="tabpanel" aria-labelledby="tab-discoveries" hidden>
      <header class="pagehead"><h1>발견</h1><p>144개 브랜드 · 4주 실측</p></header>
      {cards}
      <section class="disc-pos" id="discoveries-position" aria-label="포지션 매트릭스 — 경쟁사 묶임 × 4주 변동">
        <p class="disc-pos__label" id="disc-pos-label">포지션 매트릭스 · {esc(brand["name"])}</p>
        <p class="disc-pos__note">가로 = 경쟁사 묶임(0~100%) · 세로 = 4주 변동폭 · ○ = 같은 주제 8곳 중앙값</p>
        <div class="pmwrap" id="disc-pm-host">{svg}</div>
        <p class="disc-pos__src"><span class="srcbadge srcbadge--genrank">GenRank 실측</span> <span id="disc-pos-ev">이번 주 {brand["rank"]}위 · {fmt1(brand["score"])}점</span> {gr_link_html(brand["gr_url"], link_id="disc-pm-link")}</p>
        <button type="button" class="linkbtn disc-voice-link" id="disc-pm-voice">이 수치로 1분 답변 연습하기 →</button>
      </section>
    </div>'''


def records_view_html(snapshot: dict, config: dict) -> str:
    return f'''<div class="tabview" id="view-records" data-view="records" role="tabpanel" aria-labelledby="tab-records" hidden>
      <header class="pagehead"><h1>내 기록</h1><p>이 브라우저에만 저장</p></header>
      <section class="rec-block" id="rec-dday" aria-label="면접 D-day 4단계">
        <p class="rec-block__label">면접 D-day 4단계</p>
        {milestones_list_html("rec")}
        <div class="rec-actions">
          <button type="button" class="btn btn--primary" id="rec-btn-ics">4단계 복습 일정 .ics 저장 (4 VEVENT)</button>
        </div>
        <p class="rec-msg" id="rec-ics-msg" aria-live="polite"></p>
      </section>
      <section class="rec-block" id="rec-answer" aria-label="저장한 1분 답변 초안">
        <p class="rec-block__label">저장한 1분 답변 초안</p>
        <div class="rec-draft" id="rec-draft"></div>
        <div class="rec-actions">
          <button type="button" class="btn" id="rec-btn-review">복습할 오답 다시 풀기</button>
          <button type="button" class="btn" id="rec-btn-drill">50문제+ 심화 훈련</button>
          <button type="button" class="btn" id="rec-btn-open-prep">저장한 면접 패스 다시 보기</button>
        </div>
        <p class="rec-msg" id="rec-answer-msg" aria-live="polite"></p>
      </section>
      <section class="rec-block" id="rec-voice" aria-label="내 1분 음성 답변 기록">
        <p class="rec-block__label">내 1분 음성 답변 기록</p>
        <div class="rec-voice" id="rec-voice-log"></div>
        <div class="rec-actions">
          <button type="button" class="btn" id="rec-btn-voice">1분 음성 답변 시작</button>
        </div>
        <p class="rec-msg" id="rec-voice-msg" aria-live="polite"></p>
      </section>
      <section class="rec-block" id="rec-kit" aria-label="면접 전날 키트">
        <p class="rec-block__label">면접 전날 키트</p>
        <div class="rec-actions">
          <button type="button" class="btn" id="rec-btn-cheatsheet">A4 1장 치트시트 인쇄</button>
          <button type="button" class="btn" id="rec-btn-png">면접 패스 카드 PNG 저장 (1080×1350)</button>
        </div>
        <p class="rec-msg" id="rec-kit-msg" aria-live="polite"></p>
        <div id="rec-cheatsheet-host"></div>
        <div id="rec-print-sheet"></div>
      </section>
      <p class="rec-source" id="rec-source">출처: GenRank.com · 측정 주 {esc(snapshot['week_start'])} (제{esc(snapshot['edition'])}주) · 방법론 v{esc(snapshot['methodology_version'])} · 매주 월요일 갱신 {gr_link_html(_default_focus_brand(snapshot)[1]["gr_url"], link_id="rec-gr-link")}<br>면접 패스 · NO. 0249 · 2026-W52 · GenRank.com API v2 실측 · 핵심 사업·실전 질문은 공개 정보 기반 참고용</p>
      {footer_html("./", snapshot, config)}
    </div>'''


def tabbar_html() -> str:
    icons = {
        "home": '<path d="M3 10.5 12 3l9 7.5"/><path d="M5.5 9.5V21h13V9.5"/><path d="M9.5 21v-6h5v6"/>',
        "companies": '<path d="M4 21V5.5L12 3v18"/><path d="M12 8.5h8V21"/><path d="M7 8.5h2M7 12h2M7 15.5h2M15 12.5h2M15 16h2"/><path d="M2.5 21h19"/>',
        "discoveries": '<circle cx="12" cy="12" r="9"/><path d="m15.6 8.4-2.1 5.1-5.1 2.1 2.1-5.1 5.1-2.1Z"/>',
        "records": '<path d="M6.5 3.5h11V21l-5.5-3.7L6.5 21V3.5Z"/><path d="M9.5 8h5"/>',
    }
    labels = [("home", "홈", "tab-home"), ("companies", "회사", "tab-companies"), ("discoveries", "발견", "tab-discoveries"), ("records", "내 기록", "tab-records")]
    btns = []
    for i, (key, label, bid) in enumerate(labels):
        active = " is-active" if i == 0 else ""
        sel = "true" if i == 0 else "false"
        cur = ' aria-current="page"' if i == 0 else ""
        btns.append(
            f'<button type="button" class="tabbar__btn{active}" role="tab" id="{bid}" data-view="{key}" '
            f'aria-selected="{sel}" aria-controls="view-{key}"{cur}>'
            f'<svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">{icons[key]}</svg><span>{label}</span></button>'
        )
    return f'''<nav class="tabbar" id="tabbar" role="tablist" aria-label="주 메뉴">
  {"".join(btns)}
</nav>'''


def build_index(snapshot: dict, config: dict, profiles_data: dict, slug_map: dict) -> str:
    base = config["base_url"]
    cats_by_key = {c["key"]: c for c in snapshot["categories"]}
    cats = [cats_by_key[k] for k in HOMEPAGE_CATEGORY_KEYS if k in cats_by_key]
    root = "./"

    title = "면접 패스 — 경쟁사 맞대결 1분 압박 면접관 | GenRank 실측"
    desc = (
        f"면접 패스: 회사를 고르면 ‘왜 거기 말고 우리죠?’ 경쟁사 맞대결 1분 압박이 바로 시작돼요. "
        f"GenRank 실측으로 가장 자주 함께 언급되는 경쟁사를 자동 매칭해 두 회사의 차별 수치를 나란히 비교하고, "
        f"60초 음성·타이핑 답변을 내 회사 고유 키워드 적중 대 경쟁사에도 통하는 뻔한 답변 감점으로 즉시 채점합니다. "
        f"꼬리질문·3문장 차별화 초안·약점 질문 복습과 1분 음성 압박 면접관, 144개 브랜드 실측 발견 3건까지. "
        f"GenRank.com 주간 실측 · 측정 주 {snapshot['week_start']} · 18개 주제 144개 브랜드."
    )
    og_title = "면접 패스 — 경쟁사 맞대결 1분 압박 면접관"
    og_desc = f"왜 거기 말고 우리죠? 경쟁사 자동 매칭·실측 비교표 → 60초 답변 → 고유 키워드 적중/뻔한 답변 감점 즉시 채점 · GenRank.com 측정 주 {snapshot['week_start']}."
    canonical = base
    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebSite", "@id": base + "#website", "name": config["site_name"], "url": base,
             "inLanguage": "ko", "description": desc},
            {"@type": "WebApplication", "@id": base + "#app", "name": title, "url": base,
             "applicationCategory": "EducationalApplication", "operatingSystem": "Web",
             "browserRequirements": "JavaScript", "isAccessibleForFree": True, "inLanguage": "ko",
             "description": desc,
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
             "creator": {"@type": "Person", "name": config["maker"]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": config["site_name"], "item": base}]},
        ],
    }

    head = head_html(title=title, desc=desc, canonical=canonical,
                     og_image=base + "og/home.png", og_title=og_title, og_desc=og_desc,
                     root=root, jsonld=jsonld, site_name=config["site_name"])
    payload = page_payload(config, snapshot, profiles_data, mode="index", cats=cats, root=root, slug_map=slug_map)
    payload["discoveries"] = snapshot.get("discoveries") or []
    payload["v15Discoveries"] = snapshot.get("v15_discoveries") or []
    body = f'''<body data-page="index" class="eink">
<a class="skip" href="#home-view">본문으로</a>
<div class="notice-root" id="notice-root" aria-live="polite"></div>
<div class="challenge-root" id="challenge-root"></div>
<main class="wrap ewrap" id="app-main">
  <section class="home" id="home-view">
    {eink_home_view_html(snapshot)}
    {companies_view_html(snapshot, slug_map)}
    {discoveries_view_html(snapshot, slug_map)}
    {records_view_html(snapshot, config)}
  </section>
  <section class="quiz" id="quiz-view" hidden aria-live="polite" aria-label="면접 패스 3턴 실전 훈련"></section>
  <section class="result" id="result-view" hidden aria-live="polite" aria-label="내 면접 패스"></section>
  <section class="drill" id="drill-view" hidden aria-live="polite" aria-label="심화 50문제+ 연습 및 최종 피드백"></section>
  {voice_view_html(snapshot)}
  {vreport_view_html(snapshot)}
  {rival_view_html(snapshot)}
  {rival_report_view_html(snapshot)}
  <noscript>
    <p class="disclaimer">면접 훈련·내 면접 패스·심화 연습은 JavaScript가 필요합니다. 아래 「주제별 페이지로 보기」의 GenRank.com 원문 링크는 그대로 보실 수 있습니다.</p>
  </noscript>
</main>
{tabbar_html()}
<div class="mobilebar" id="mobilebar" hidden></div>
<script type="application/json" id="abd-page-data">{json_for_script(payload)}</script>
<script src="{root}assets/app.js" defer></script>
</body>
</html>'''
    return head + "\n" + body


def build_category(snapshot: dict, config: dict, profiles_data: dict, cat: dict, slug_map: dict) -> str:
    base = config["base_url"]
    themes_by_id = {t["id"]: t for t in snapshot["themes"]}
    root = "../../"
    key = cat["key"]
    canonical = base + f"c/{key}/"
    q0 = cat["questions"][0] if cat["questions"] else None
    title = f"{cat['name']} 면접 패스 — 3분 기업 훈련 & 1분 답변 조립기 (측정 주 {snapshot['week_start']})"
    q_phrase = f"‘{q0['text']}’" if q0 else "질문"
    desc = (
        f"{cat['name']} 면접 패스. {cat['tagline']}. 이 주제의 실제 GenRank.com 순위 8곳 중 한 곳을 골라 "
        f"3턴 훈련을 마치면 경쟁사 묶임 지수·4주 흐름 성향·1분 답변 조립기가 담긴 면접 패스가 발급돼요. "
        f"답변 복사·PNG 저장(1080×1350)·.ics·선택형 심화 50문제+까지. GenRank.com 주간 실측 · 측정 주 {snapshot['week_start']} · 방법론 v{snapshot['methodology_version']}."
    )
    og_title = f"{cat['name']} · 면접 패스 — 3분 기업 훈련 & 1분 답변 조립기"
    og_desc = f"{cat['tagline']}. 8곳 중 한 곳을 골라 3턴 훈련 · 경쟁사 묶임 지수 · 1분 답변 조립기. GenRank.com 주간 실측 · 측정 주 {snapshot['week_start']}."

    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebApplication", "@id": canonical + "#app", "name": f"{cat['name']} — AI 면접 퀴즈",
             "url": canonical, "applicationCategory": "EducationalApplication", "operatingSystem": "Web",
             "browserRequirements": "JavaScript", "isAccessibleForFree": True, "inLanguage": "ko", "description": desc,
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
             "creator": {"@type": "Person", "name": config["maker"]}},
            {"@type": "WebPage", "@id": canonical + "#webpage", "url": canonical, "name": title, "description": desc,
             "inLanguage": "ko", "isPartOf": {"@id": base + "#website"},
             "about": {"@type": "Thing", "name": cat["name"]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": config["site_name"], "item": base},
                {"@type": "ListItem", "position": 2, "name": cat["name"], "item": canonical},
            ]},
        ],
    }
    head = head_html(title=title, desc=desc, canonical=canonical,
                     og_image=base + f"og/{key}.png", og_title=og_title, og_desc=og_desc,
                     root=root, jsonld=jsonld, site_name=config["site_name"])
    payload = page_payload(config, snapshot, profiles_data, mode="category", cats=[cat], root=root, slug_map=slug_map)
    theme = themes_by_id[cat["theme"]]
    body = f'''<body data-page="category" data-category="{esc(key)}">
<a class="skip" href="#picker-view">본문으로</a>
{topbar_html(root, snapshot, config)}
<div class="notice-root" id="notice-root" aria-live="polite"></div>
<div class="challenge-root" id="challenge-root"></div>
<main class="wrap">
  <nav class="crumb" aria-label="위치">
    <a href="{root}index.html">← 회사 고르기</a>
    <span class="crumb__sep" aria-hidden="true">/</span>
    <span>{esc(theme['name'])}</span>
    <span class="crumb__sep" aria-hidden="true">/</span>
    <span>제{esc(snapshot['edition'])}주</span>
  </nav>
  <section class="home" id="picker-wrap">
    {hero_html_category(cat, snapshot)}
    <section class="prephub" id="prep-hub" aria-label="내 면접 준비함" hidden></section>
    {category_picker_html(cat, profiles_data, slug_map)}
  </section>
  <section class="quiz" id="quiz-view" hidden aria-live="polite" aria-label="면접 패스 3턴 실전 훈련"></section>
  <section class="result" id="result-view" hidden aria-live="polite" aria-label="내 면접 패스"></section>
  <section class="drill" id="drill-view" hidden aria-live="polite" aria-label="심화 50문제+ 연습 및 최종 피드백"></section>
  <noscript>
    <p class="disclaimer">면접 훈련·내 면접 패스·심화 연습은 JavaScript가 필요합니다. 질문·브랜드 원문 링크는 그대로 보실 수 있습니다.</p>
  </noscript>
  {srclist_html(cat)}
  {other_categories_details_html(snapshot, key, root)}
  {howto_section()}
  {about_section(snapshot)}
</main>
{footer_html(root, snapshot, config)}
<div class="mobilebar" id="mobilebar" hidden></div>
<script type="application/json" id="abd-page-data">{json_for_script(payload)}</script>
<script src="{root}assets/app.js" defer></script>
</body>
</html>'''
    return head + "\n" + body


def build_brand(snapshot: dict, config: dict, profiles_data: dict, cat: dict, brand: dict,
                slug_map: dict) -> str:
    """v7: one static page per brand — SSR facts visible without JS, and the JS
    app opens this brand's 4-question quiz immediately on load."""
    base = config["base_url"]
    root = "../../../"
    key = cat["key"]
    slug = slug_map[(key, brand["id"])]
    canonical = base + f"c/{key}/{slug}/"
    week = snapshot["week_start"]
    mv = snapshot["methodology_version"]
    sid = snapshot["edition"]

    pid = profile_id_for_brand(profiles_data, brand["name"])
    profile = profiles_data["profiles"].get(pid) if pid else None
    if profile and profile.get("category") != key:
        profile = None

    tr = trend_info(brand)
    sd = score_delta_of(brand)
    sp = ai_spread_of(brand)
    t4 = trend4_of(brand)
    ins = data_insight(cat, brand)
    lk = rival_lock_of(cat, brand)
    mom = brand.get("momentum") or {}
    rival_top = co_mentions_for(cat, brand)
    rival_first = rival_top[0] if rival_top else None
    rival_brand = find_pool_brand(cat, rival_first["name"]) if rival_first else None

    cat_label = dir_label(cat)
    title = f"{brand['name']} 면접 패스 — {cat['name']} AI 면접 훈련 · 이번 주 {brand['rank']}위 ({week})"
    facts_desc_bits = [
        f"{brand['name']}({cat['name']}) GenRank 실측: 이번 주 {brand['rank']}위 · {fmt1(brand['score'])}점 · {tr['long']}.",
    ]
    if lk["has"]:
        facts_desc_bits.append(f"경쟁사 묶임 지수 {lk['pct']:.1f}% ({lk['type_label']}, {lk['rival_name']}).")
    if sp:
        facts_desc_bits.append(
            f"AI {sp['total']}곳 언급 분포 {sp['spread']}건({sp['max']['label']} {sp['max']['mentions']}회 vs {sp['min']['label']} {sp['min']['mentions']}회).")
    if t4:
        facts_desc_bits.append(f"최근 4주 {t4['range']}점({t4['delta_text']}).")
    if ins["relation"] == "co" and ins["peer"]:
        facts_desc_bits.append(f"함께 언급 1위 {ins['peer']['name']}와 {ins['gapAbs']}점 차.")
    elif ins["peer"]:
        facts_desc_bits.append(f"순위 이웃 {ins['peer']['name']}와 {ins['gapAbs']}점 차.")
    facts_desc_bits.append(f"측정 주 {week}. 면접 패스 3턴 훈련 + 1분 답변 조립기 + 선택형 심화 50문제+.")
    desc = " ".join(facts_desc_bits)
    og_title = f"{brand['name']} — 이번 주 {cat['name']} {brand['rank']}위 · 면접 패스"
    og_bits = [f"{brand['rank']}위 {fmt1(brand['score'])}점", f"지난주 {tr['word']}"]
    if lk["has"]:
        og_bits.append(f"경쟁사 묶임 {lk['pct']:.0f}% {lk['type_label']}")
    if sp:
        og_bits.append(f"AI 6곳 언급 분포 {sp['spread']}건")
    if t4:
        og_bits.append(f"4주 {t4['delta_text']}")
    if ins["peer"]:
        og_bits.append(f"1위 경쟁사 {ins['peer']['name']} {ins['gapAbs']}점 차")
    og_bits.append(f"측정 주 {week}")
    og_desc = " · ".join(og_bits) + " · 면접 패스 3턴 훈련"

    jsonld = {
        "@context": "https://schema.org",
        "@graph": [
            {"@type": "WebApplication", "@id": canonical + "#app", "name": f"{brand['name']} — AI 면접 퀴즈",
             "url": canonical, "applicationCategory": "EducationalApplication", "operatingSystem": "Web",
             "browserRequirements": "JavaScript", "isAccessibleForFree": True, "inLanguage": "ko", "description": desc,
             "offers": {"@type": "Offer", "price": "0", "priceCurrency": "KRW"},
             "creator": {"@type": "Person", "name": config["maker"]}},
            {"@type": "WebPage", "@id": canonical + "#webpage", "url": canonical, "name": title,
             "description": desc, "inLanguage": "ko", "isPartOf": {"@id": base + "#website"},
             "about": {"@type": "Thing", "name": brand["name"]}},
            {"@type": "BreadcrumbList", "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": config["site_name"], "item": base},
                {"@type": "ListItem", "position": 2, "name": cat["name"], "item": base + f"c/{key}/"},
                {"@type": "ListItem", "position": 3, "name": brand["name"], "item": canonical},
            ]},
        ],
    }
    head = head_html(title=title, desc=desc, canonical=canonical,
                     og_image=base + f"og/{key}.png", og_title=og_title, og_desc=og_desc,
                     root=root, jsonld=jsonld, site_name=config["site_name"])
    payload = page_payload(config, snapshot, profiles_data, mode="brand", cats=[cat], root=root,
                           slug_map=slug_map, brand=brand)

    # ---- static facts (visible without JavaScript)
    prev_txt = f"{prev_rank_of(brand)}위" if prev_rank_of(brand) is not None else "—"
    sd_txt = sd_text(sd)
    rank_card = (
        f'<div class="fact" id="brand-rank">'
        f'<p class="fact__label">이번 주 순위·점수 <span class="src src--gr">GenRank 실측</span></p>'
        f'<p class="fact__big"><b>{brand["rank"]}위</b> <span>{fmt1(brand["score"])}점</span></p>'
        f'<p class="fact__sub">지난주 {esc(prev_txt)} → 이번 주 {brand["rank"]}위 ({esc(tr["word"])}) · 지난주 대비 점수 <b>{esc(sd_txt)}</b></p>'
        f'<p class="fact__sub">AI {brand.get("ai_surfaces", 0)}/{brand.get("ai_surfaces_total", 6)}곳 언급 · 답변 {brand.get("mentions_total", 0)}/{brand.get("trials_total", 0)}회 · 측정 주 {esc(week)}</p>'
        f'{gr_link_html(brand["gr_url"], cls="fact__src", aria=f"{brand["name"]} GenRank 원본 보기 (새 탭)")}'
        f'</div>'
    )
    if lk["has"]:
        dsign = "+" if lk["delta"] >= 0 else ""
        lock_src = (brand.get("co_top") or {}).get("gr_url") or brand["gr_url"]
        lock_card = (
            f'<div class="fact fact--lock" id="brand-lock" data-lock-type="{lk["type"]}">'
            f'<p class="fact__label">경쟁사 묶임 지수 · 독자 계산 <span class="src src--gr">GenRank 실측 4주 그래프</span></p>'
            f'<p class="fact__big"><b>{lk["pct_txt"]}%</b> <span class="locktype locktype--{lk["type"]}">{esc(lk["type_label"])}</span></p>'
            f'<p class="fact__sub">‘{esc(lk["rival_name"])}’와 함께 언급 <b>{lk["shared"]}답변</b> ÷ 합집합 <b>{lk["union"]}답변</b> ({lk["self"]} + {lk["rival"]} − {lk["shared"]}) · 4주 창 {esc(lk["window_from"])}~{esc(lk["window_to"])}</p>'
            f'<p class="fact__sub">카테고리 중앙값 {lk["median"]:.1f}% 대비 <b>{dsign}{lk["delta"]:.1f}%p</b> · 이 주제 {lk["n"]}곳 중 {"공동 " if lk.get("tied") else ""}{lk["rank"]}위</p>'
            f'<p class="fact__sub">{esc(lk["advice"])}</p>'
            f'{gr_link_html(lock_src, cls="fact__src", aria=f"{lk["rival_name"]} GenRank 원본 보기 (새 탭)")}'
            f'</div>'
        )
    else:
        lock_card = (
            '<div class="fact fact--lock" id="brand-lock" data-lock-type="none">'
            '<p class="fact__label">경쟁사 묶임 지수 · 독자 계산 <span class="src src--gr">GenRank 실측 4주 그래프</span></p>'
            '<p class="fact__main">기록 없음</p>'
            '<p class="fact__sub">이번 주 동반 언급 1위 기록이 없어 4주 동반 언급 그래프 지수를 계산할 수 없어요.</p>'
            f'<p class="fact__sub">{esc(lk["advice"])}</p>'
            f'{gr_link_html(brand["gr_url"], cls="fact__src", aria=f"{brand["name"]} GenRank 원본 보기 (새 탭)")}'
            '</div>'
        )
    mom_card = ""
    if mom.get("label") and mom.get("label") != "기록 없음":
        msign = "+" if mom["change_pct"] >= 0 else ""
        mom_card = (
            f'<div class="fact" id="brand-momentum">'
            f'<p class="fact__label">4주 흐름 성향 · 독자 계산 <span class="src src--gr">GenRank 실측</span></p>'
            f'<p class="fact__big"><b>{esc(mom["label"])}</b></p>'
            f'<p class="fact__sub">최근 {mom["points"]}개 측정 주 점수 변화 <b>{msign}{mom["change_pct"]}%</b> · 변동폭 <b>{mom["range_pct"]}%</b> ({esc(mom["from_week"])} → {esc(mom["to_week"])})</p>'
            f'<p class="fact__sub">급상승형: 4주 변화 +20% 이상 · 변동형: 변동폭 15% 이상 · 그 외 안정형</p>'
            f'{gr_link_html(brand["gr_url"], cls="fact__src", aria=f"{brand["name"]} GenRank 원본 보기 (새 탭)")}'
            f'</div>'
        )
    # v13: 2-axis 포지션 매트릭스 (x=경쟁사 묶임, y=4주 변동폭) — pure inline SVG, no chart lib
    pm_median = (cat.get("lock_stats") or {}).get("median")
    pm_rmed = (cat.get("momentum_stats") or {}).get("range_median")
    pm_scale_max = _pm_scale(cat, brand)[4]
    pm_med_txt = f"{pm_median:.1f}%" if pm_median is not None else "—"
    pm_rmed_txt = f"{pm_rmed:.1f}%" if pm_rmed is not None else "—"
    pm_note = (f"가로축 = 경쟁사 묶임 지수(0~100%) · 세로축 = 4주 변동폭(0~{pm_scale_max:.0f}%) · "
               f"○ = 같은 주제 8곳 중앙값(묶임 {pm_med_txt} · 변동폭 {pm_rmed_txt})")
    if not lk["has"]:
        pm_note += " · 이번 주 동반 언급 기록이 없어 가로 위치는 표시하지 않습니다."
    pm_card = (
        f'<div class="fact fact--matrix" id="brand-position">'
        f'<p class="fact__label">포지션 매트릭스 · 독자 계산 <span class="src src--gr">GenRank 실측</span></p>'
        f'<div class="pmwrap">{position_matrix_svg(cat, brand)}</div>'
        f'<p class="fact__sub">{esc(pm_note)}</p>'
        f'{gr_link_html(brand["gr_url"], cls="fact__src", aria=f"{brand["name"]} GenRank 원본 보기 (새 탭)")}'
        f'</div>'
    )
    ai_card = ""
    if sp:
        ai_card = (
            f'<div class="fact" id="brand-ai-spread">'
            f'<p class="fact__label">AI {sp["total"]}곳 언급 분포 <span class="src src--gr">GenRank 실측</span></p>'
            f'<p class="fact__main">{esc(sp["line"])}</p>'
            f'<p class="fact__sub">{esc(sp["detail"])}</p>'
            + (f'<p class="fact__sub">최다 언급 AI ‘{esc(sp["max"]["label"])}’ {sp["max"]["mentions"]}회 · 최소 언급 AI ‘{esc(sp["min"]["label"])}’ {sp["min"]["mentions"]}회</p>' if sp["spread"] > 0 else "")
            + f'<p class="fact__sub">AI {sp["total"]}곳 평균 {fmt1(sp["avg"])}회 · AI {sp["total"]}곳 중 {sp["active"]}곳 적극 언급, {sp["low"]}곳은 상대적으로 낮음</p>'
            + gr_link_html(brand["gr_url"], cls="fact__src", aria=f"{brand['name']} GenRank 원본 보기 (새 탭)")
            + f'</div>'
        )
    t4_card = ""
    if t4:
        delta_cls = " is-up" if t4["delta"] > 0.05 else (" is-down" if t4["delta"] < -0.05 else "")
        t4_seq_html = " → ".join(mmdd(p["week_start"]) + " " + fmt1(p["score"]) + "점" for p in t4["points"])
        t4_card = (
            f'<div class="fact" id="brand-trend4">'
            f'<p class="fact__label">최근 4주 점수 추세 <span class="src src--gr">GenRank 실측</span></p>'
            f'<p class="fact__main">{esc(t4["range"])}점 <span class="spark__delta{delta_cls}">· {esc(t4["delta_text"])}</span></p>'
            f'<div class="spark brandspark">{spark_svg_static(t4)}</div>'
            f'<p class="fact__weeks">{esc(t4_seq_html)}</p>'
            f'<p class="fact__sub">최근 4주 측정 주 history[] 마지막 {len(t4["points"])}개 · 첫 주 대비 {esc(t4["delta_text"])}</p>'
            f'{gr_link_html(brand["gr_url"], cls="fact__src", aria=f"{brand["name"]} GenRank 원본 보기 (새 탭)")}'
            f'</div>'
        )
    rival_card = ""
    if ins["relation"] == "co" and ins["peer"]:
        rel_word = "앞서요" if ins["gap"] >= 0 else "뒤져요"
        rival_href = brand_page_rel(cat, ins["peer"], slug_map, root)
        rival_gr = ins["peer"].get("gr_url") or brand["gr_url"]
        rival_card = (
            f'<div class="fact" id="brand-rival">'
            f'<p class="fact__label">함께 언급된 1위 경쟁사 <span class="src src--gr">GenRank 실측</span></p>'
            f'<p class="fact__main"><a href="{esc(rival_href)}">{esc(ins["peer"]["name"])}</a></p>'
            f'<p class="fact__sub">답변 {ins["answers"]}개에서 함께 언급 · 점수 격차 <b>{ins["gapAbs"]}점 ({ins["pctAbs"]}%)</b> {rel_word} · 이번 주 {ins["peer"]["rank"]}위 {fmt1(ins["peer"]["score"])}점</p>'
            f'<p class="fact__sub">AI {ins["both"]["total"]}곳 중 {ins["both"]["both"]}곳이 두 회사 모두 언급</p>'
            f'{gr_link_html(rival_gr, cls="fact__src", aria=f"{ins["peer"]["name"]} GenRank 원본 보기 (새 탭)")}'
            f'</div>'
        )
    elif ins["peer"]:
        rival_href = brand_page_rel(cat, ins["peer"], slug_map, root)
        rival_card = (
            f'<div class="fact" id="brand-rival">'
            f'<p class="fact__label">함께 언급된 1위 경쟁사 <span class="src src--gr">GenRank 실측</span></p>'
            f'<p class="fact__main">이번 주 뚜렷한 동반 언급 상대가 없어요</p>'
            f'<p class="fact__sub">순위 이웃 <a href="{esc(rival_href)}">{esc(ins["peer"]["name"])}</a>({ins["peer"]["rank"]}위)와 점수 격차 <b>{ins["gapAbs"]}점 ({ins["pctAbs"]}%)</b></p>'
            f'{gr_link_html(ins["peer"].get("gr_url") or brand["gr_url"], cls="fact__src", aria=f"{brand['name']} GenRank 원본 보기 (새 탭)")}'
            f'</div>'
        )
    else:
        rival_card = (
            '<div class="fact" id="brand-rival">'
            '<p class="fact__label">함께 언급된 1위 경쟁사 <span class="src src--gr">GenRank 실측</span></p>'
            '<p class="fact__sub">이번 주에는 뚜렷한 동반 언급 상대가 없어요.</p>'
            + gr_link_html(brand["gr_url"], cls="fact__src", aria=f"{brand['name']} GenRank 원본 보기 (새 탭)")
            + '</div>'
        )

    core_parts = []
    if profile:
        kw = " · ".join(esc(k) for k in profile.get("keywords", []))
        core_parts.append(
            f'<div class="coreline" id="core-ref">'
            f'<p class="coreline__label">면접 핵심 1줄 <span class="src src--ref">공개 정보 기반 참고</span></p>'
            f'<p class="coreline__text">{esc(profile["summary"])}</p>'
            f'<p class="coreline__sub">{esc(profile["sector"])} · {kw}</p>'
            f'</div>'
        )
    core_parts.append(
        f'<div class="coreline" id="core-genrank">'
        f'<p class="coreline__label">면접 핵심 1줄 <span class="src src--gr">GenRank 실측</span></p>'
        f'<p class="coreline__text">{esc(ins["line"])}</p>'
        f'</div>'
    )

    brand_links = []
    for b in cat["pool"]:
        if b["id"] == brand["id"]:
            brand_links.append(f'<span class="brandpill is-current" aria-current="page">{esc(b["name"])} · {b["rank"]}위</span>')
        else:
            href = brand_page_rel(cat, b, slug_map, root)
            brand_links.append(f'<a class="brandpill" href="{esc(href)}">{esc(b["name"])} <span>{b["rank"]}위</span></a>')

    body = f'''<body data-page="brand" data-category="{esc(key)}" data-brand="{esc(slug)}">
<a class="skip" href="#picker-wrap">본문으로</a>
{topbar_html(root, snapshot, config)}
<div class="notice-root" id="notice-root" aria-live="polite"></div>
<div class="challenge-root" id="challenge-root"></div>
<main class="wrap">
  <nav class="crumb" aria-label="위치">
    <a href="{root}index.html">← 회사 고르기</a>
    <span class="crumb__sep" aria-hidden="true">/</span>
    <a href="{root}c/{esc(key)}/">{esc(cat["name"])}</a>
    <span class="crumb__sep" aria-hidden="true">/</span>
    <span>제{esc(sid)}주</span>
  </nav>
  <section class="home" id="picker-wrap">
    <section class="hero brandhero hero--pass">
      <p class="brandhero__kicker">{esc(serial_no(snapshot, config))} · {esc(cat_label)} · 측정 주 {esc(week)}</p>
      <h1 id="hero-title">{esc(brand["name"])}</h1>
      <p class="hero__sub" id="hero-sub">이번 주 {brand["rank"]}위 · {fmt1(brand["score"])}점 · {esc(tr["long"])} · AI {brand.get("ai_surfaces", 0)}/{brand.get("ai_surfaces_total", 6)}곳 언급</p>
      <p class="hero__src"><span class="srcbadge srcbadge--genrank">GenRank 실측</span> {gr_link_html(brand["gr_url"], aria=f"{brand["name"]} GenRank 원본 보기 (새 탭)")} <span class="hero__src-note">측정 주 {esc(week)} · 방법론 v{esc(mv)}</span></p>
      <p class="brandhero__cta"><a class="btn btn--primary" id="brand-start" href="./?start=1">면접 패스 발급 — 3턴 훈련 시작 →</a>
        <button type="button" class="btn btn--sm" id="btn-open-drill-brand">심화 50문제+ 연습 (선택)</button>
        <span class="brandhero__hint">JavaScript가 켜지면 바로 1턴 훈련 질문으로 이어집니다.</span></p>
    </section>
    <section class="prephub" id="prep-hub" aria-label="내 면접 준비함" hidden></section>
    <section class="brandfacts" id="brand-facts" aria-labelledby="brand-facts-title">
      <div class="brandfacts__head">
        <h2 id="brand-facts-title">이번 주 {esc(brand["name"])} 실측 요약</h2>
        <p>측정 주 {esc(week)} · 방법론 v{esc(mv)} · 출처: GenRank.com</p>
      </div>
      <div class="factgrid">{rank_card}{lock_card}{mom_card}{pm_card}{ai_card}{t4_card}{rival_card}</div>
      <div class="corelines">{''.join(core_parts)}</div>
      <p class="brandfacts__links">
        <a class="btn btn--sm" id="brand-gr-link" href="{esc(brand["gr_url"])}" target="_blank" rel="noopener">GenRank 원본 ↗</a>
        <a class="btn btn--sm btn--primary" href="{root}index.html">다른 회사 면접 패스 보기</a>
      </p>
      <p class="disclaimer">AI 언급 순위·경쟁사·언급 분포·최근 4주 점수 추세·경쟁사 묶임 지수는 GenRank.com API v2 실측(측정 주 {esc(week)} · 방법론 v{esc(mv)})에서 계산했고, 핵심 사업·연습 질문 요약은 공개 정보 기반 참고용입니다. AI 답변 언급 빈도 지수이며 품질·판매 순위가 아닙니다.</p>
    </section>
    <section class="brandmore" id="brand-others" aria-labelledby="brandmore-title">
      <h2 id="brandmore-title">같은 주제 8곳</h2>
      <p class="brandmore__note">{esc(cat["name"])} · 측정 주 {esc(week)} · 회사 이름을 누르면 그 회사 전용 페이지로 이동</p>
      <div class="brandmore__grid">{''.join(brand_links)}</div>
      <p class="brandmore__back"><a class="btn btn--sm" href="{root}c/{esc(key)}/">← {esc(cat["name"])} 8곳 전체 보기</a></p>
    </section>
  </section>
  <section class="quiz" id="quiz-view" hidden aria-live="polite" aria-label="면접 패스 3턴 실전 훈련"></section>
  <section class="result" id="result-view" hidden aria-live="polite" aria-label="내 면접 패스"></section>
  <section class="drill" id="drill-view" hidden aria-live="polite" aria-label="심화 50문제+ 연습 및 최종 피드백"></section>
  <noscript>
    <p class="disclaimer">JavaScript를 켜면 {esc(brand["name"])}의 3턴 실전 면접 훈련이 바로 시작됩니다. 위 실측 요약은 JavaScript 없이도 그대로 볼 수 있습니다.</p>
  </noscript>
  <section class="info" id="brand-more-info" aria-label="더 알아보기">
    <h2>더 알아보기</h2>
    <p class="info__note">같은 데이터로 만든 전체 18개 주제 · 훈련 방법 · 데이터 안내</p>
    <div class="dirpills">
      <a class="dirpill" href="{root}index.html">회사 고르기 홈</a>
      <a class="dirpill" href="{root}#topics">전체 18개 주제</a>
      <a class="dirpill" href="{root}#howto">훈련 방법</a>
      <a class="dirpill" href="{root}#about">데이터 안내</a>
    </div>
  </section>
</main>
{footer_html(root, snapshot, config)}
<div class="mobilebar" id="mobilebar" hidden></div>
<script type="application/json" id="abd-page-data">{json_for_script(payload)}</script>
<script src="{root}assets/app.js" defer></script>
</body>
</html>'''
    return head + "\n" + body


def build_404(config: dict, snapshot: dict) -> str:
    base = config["base_url"]
    cats = snapshot["categories"]
    links = "".join(
        f'<a class="cat" href="{base}c/{esc(c["key"])}/" data-path="c/{esc(c["key"])}/">{esc(dir_label(c))}</a>'
        for c in cats
    )
    return f'''<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>페이지를 찾지 못했습니다 — 면접 패스</title>
<meta name="robots" content="noindex, follow">
<meta name="theme-color" content="#f4f2ec">
<link rel="icon" href="{base}favicon.svg" type="image/svg+xml">
<style>
:root{{--bg:#f7f8fa;--card:#fff;--ink:#191f28;--ink-2:#4e5968;--muted:#6b7684;--line:#eaecef;--soft:#f1f3f5;--accent:#2563eb;--sans:"Pretendard","Noto Sans KR","Noto Sans CJK KR","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif}}
*{{box-sizing:border-box}} body{{margin:0;background:var(--bg);color:var(--ink);font-family:var(--sans);line-height:1.6;font-size:15px;-webkit-font-smoothing:antialiased}}
.wrap{{max-width:960px;margin:0 auto;padding:0 18px 48px}}
.topbar{{padding-top:16px}} .topbar .wrap{{padding-top:0;display:flex;flex-wrap:wrap;gap:6px 16px;justify-content:space-between;align-items:center;padding-bottom:0}}
.wordmark{{font-size:15px;font-weight:800;letter-spacing:-.02em;text-decoration:none;color:var(--ink)}}
.topmeta{{font-size:12px;color:var(--muted)}}
.code{{font-size:12px;font-weight:700;color:var(--accent);margin-top:48px}}
h1{{font-size:clamp(30px,6.4vw,46px);font-weight:800;letter-spacing:-.04em;line-height:1.15;margin:6px 0 0}}
p{{color:var(--muted);margin:12px 0 0;max-width:42em;font-size:14px}}
code{{font-size:.92em;background:var(--card);border:1px solid var(--line);padding:2px 6px;border-radius:6px;word-break:break-all;color:var(--ink-2)}}
.links{{display:flex;flex-wrap:wrap;gap:8px;margin-top:20px}}
.btn{{display:inline-flex;align-items:center;min-height:46px;padding:0 18px;border-radius:14px;border:1px solid var(--line);background:var(--card);color:var(--ink);font-size:14px;font-weight:700;text-decoration:none}}
.btn:hover{{background:var(--soft)}} .btn.primary{{background:var(--accent);border-color:var(--accent);color:#fff}}
h2{{font-size:16px;font-weight:800;letter-spacing:-.02em;margin:44px 0 0}}
.cats{{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}}
.cat{{padding:8px 14px;border-radius:999px;background:var(--card);border:1px solid var(--line);color:var(--ink-2);font-size:13px;font-weight:600;text-decoration:none}}
.cat:hover{{border-color:#d7dbe0;color:var(--ink)}}
</style>
</head>
<body>
<header class="topbar"><div class="wrap"><a class="wordmark" href="{base}">면접 패스</a><span class="topmeta">출처 GenRank · {esc(short_date(snapshot['week_start']))}</span></div></header>
<main class="wrap">
  <p class="code">404</p>
  <h1>이 회사는 목록에 없습니다</h1>
  <p id="notfound-msg">주소가 바뀌었거나 없는 주제입니다. 아래 18개 주제에서 회사를 골라 주세요.</p>
  <p>요청한 주소: <code id="notfound-path">(알 수 없음)</code></p>
  <div class="links">
    <a class="btn primary" href="{base}" id="home-link">회사 고르기로 돌아가기</a>
    <a class="btn" href="{base}#howto" id="howto-link">훈련 방법 보기</a>
  </div>
  <h2>18개 주제</h2>
  <div class="cats">{links}</div>
</main>
<script>
(function () {{
  var path = location.pathname + location.search;
  document.getElementById('notfound-path').textContent = path || '/';
  var m = location.pathname.match(/\\/c\\/([^\\/]+)/);
  if (m) {{
    try {{
      var key = decodeURIComponent(m[1]);
      document.getElementById('notfound-msg').textContent = '‘' + key + '’ 주제를 찾지 못했습니다. 삭제되었거나 주소가 바뀌었습니다. 아래 18개 주제에서 골라 주세요.';
    }} catch (e) {{}}
  }}
  if (!location.pathname.startsWith('/ai-blind-draft/')) {{
    var links = document.querySelectorAll('a[data-path]');
    for (var i = 0; i < links.length; i++) links[i].setAttribute('href', '/' + links[i].getAttribute('data-path'));
    document.getElementById('home-link').setAttribute('href', '/');
    document.getElementById('howto-link').setAttribute('href', '/#howto');
    var wm = document.querySelector('.wordmark'); if (wm) wm.setAttribute('href', '/');
  }}
}})();
</script>
</body>
</html>'''


def build_sitemap(snapshot: dict, config: dict, slug_map: dict) -> str:
    base = config["base_url"]
    today = dt.datetime.now(dt.timezone.utc).date().isoformat()
    urls = [f'<url><loc>{esc(base)}</loc><lastmod>{today}</lastmod><changefreq>weekly</changefreq><priority>1.0</priority></url>']
    for c in snapshot["categories"]:
        urls.append(
            f'<url><loc>{esc(base + "c/" + c["key"] + "/")}</loc><lastmod>{today}</lastmod>'
            f'<changefreq>weekly</changefreq><priority>0.8</priority></url>'
        )
    for c in snapshot["categories"]:
        for b in c["pool"]:
            slug = slug_map[(c["key"], b["id"])]
            urls.append(
                f'<url><loc>{esc(base + "c/" + c["key"] + "/" + slug + "/")}</loc><lastmod>{today}</lastmod>'
                f'<changefreq>weekly</changefreq><priority>0.7</priority></url>'
            )
    return ('<?xml version="1.0" encoding="UTF-8"?>\n'
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n  '
            + "\n  ".join(urls) + "\n</urlset>\n")


def build_robots(config: dict) -> str:
    base = config["base_url"]
    return f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n"


FAVICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">
  <rect width="64" height="64" rx="16" fill="#2563eb"/>
  <rect x="12" y="16" width="40" height="32" rx="9" fill="#ffffff"/>
  <rect x="19" y="23" width="26" height="4" rx="2" fill="#191f28"/>
  <rect x="19" y="31" width="16" height="3.4" rx="1.7" fill="#6b7684"/>
  <circle cx="41" cy="37" r="4" fill="#2563eb"/>
</svg>
'''


def main() -> int:
    snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    profiles_data = load_profiles()
    validate_profiles(snapshot, profiles_data)
    # v12: attach rival-lock + momentum derived fields (from cached data/raw/*_graph.json, 0 API calls)
    snapshot = enrich_with_graph(snapshot)
    # v15: keep GenRank category taglines but neutralise the banned 'AI 추천' wording in one source tagline
    for _c in snapshot["categories"]:
        if isinstance(_c.get("tagline"), str) and "AI 추천" in _c["tagline"]:
            _c["tagline"] = _c["tagline"].replace("AI 추천", "AI 답변 언급")
        # v15: shipping copy never shows citation domains (one source is a banned phrase); drop the unused list
        _c.pop("sources", None)
        for _b in _c.get("pool", []):
            _b.pop("cited_domains", None)
    # v13: cross-brand discoveries computed over all 144 brands (deterministic, 0 API calls)
    snapshot["discoveries"] = compute_discoveries(snapshot)
    snapshot["v15_discoveries"] = compute_v15_discoveries(snapshot)
    slug_map = build_slug_map(snapshot, profiles_data)
    base = config["base_url"]
    if not base.endswith("/"):
        raise SystemExit("site.config.json base_url must end with '/'")

    for f in ("styles.css", "app.js"):
        if not (SRC / f).exists():
            raise SystemExit(f"missing src/{f}")

    if DIST.exists():
        shutil.rmtree(DIST)
    (DIST / "assets").mkdir(parents=True)
    (DIST / "data").mkdir(parents=True)
    (DIST / "og").mkdir(parents=True)

    shutil.copy2(SRC / "styles.css", DIST / "assets" / "styles.css")
    shutil.copy2(SRC / "app.js", DIST / "assets" / "app.js")
    (DIST / "data" / "snapshot.json").write_text(
        json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    shutil.copy2(PROFILES_PATH, DIST / "data" / "company_profiles.json")
    (DIST / "favicon.svg").write_text(FAVICON, encoding="utf-8")
    (DIST / "robots.txt").write_text(build_robots(config), encoding="utf-8")
    (DIST / "sitemap.xml").write_text(build_sitemap(snapshot, config, slug_map), encoding="utf-8")
    (DIST / "404.html").write_text(build_404(config, snapshot), encoding="utf-8")

    index_html = build_index(snapshot, config, profiles_data, slug_map)
    (DIST / "index.html").write_text(index_html, encoding="utf-8")
    brand_pages = 0
    for c in snapshot["categories"]:
        d = DIST / "c" / c["key"]
        d.mkdir(parents=True, exist_ok=True)
        (d / "index.html").write_text(build_category(snapshot, config, profiles_data, c, slug_map), encoding="utf-8")
        for b in c["pool"]:
            bd = d / slug_map[(c["key"], b["id"])]
            bd.mkdir(parents=True, exist_ok=True)
            (bd / "index.html").write_text(build_brand(snapshot, config, profiles_data, c, b, slug_map), encoding="utf-8")
            brand_pages += 1

    # Sanity: the featured homepage pickers must contain zero tobacco/adult brands.
    cats_by_key = {c["key"]: c for c in snapshot["categories"]}
    picker_names = []
    for tab_key in ("company", "tech"):
        for pid in profiles_data["tabs"][tab_key]["ids"]:
            picker_names.append(profiles_data["profiles"][pid]["name"])
    banned = [n for n in picker_names if any(bad.lower() in n.lower() for bad in BANNED_PICKER_KEYWORDS)]
    if len(picker_names) != 18 or banned:
        raise SystemExit(f"homepage featured picker is not clean: {len(picker_names)} banned={banned}")
    for bad in FORBIDDEN_COPY:
        if bad in index_html:
            raise SystemExit(f"forbidden misleading copy in homepage: {bad}")
    app_src = (SRC / "app.js").read_text(encoding="utf-8")
    for bad in FORBIDDEN_FRAMING:
        if bad in index_html:
            raise SystemExit(f"forbidden framing copy in homepage: {bad}")
        if bad in app_src:
            raise SystemExit(f"forbidden framing copy in app.js: {bad}")
    if "blog.naver.com" in app_src:
        raise SystemExit("app.js must not render blog.naver.com")

    # OG images (PNG + SVG) — v4 clean minimal style
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import og_images
        fonts = og_images.font_paths()
        if not fonts["sans"]:
            raise SystemExit("한국어 글꼴을 찾지 못했습니다. fonts-noto-cjk를 설치하거나 ABD_FONT_SANS로 경로를 지정하세요.")
        og_dir = DIST / "og"
        home_names = [profiles_data["profiles"][pid]["name"] for pid in profiles_data["tabs"]["company"]["ids"]]
        home_spec = {
            "file_stem": "home.png",
            "kicker": "INTERVIEW PASS · 면접 패스 · 3턴 · 약 3분",
            "title": "면접 전날, 3분 면접 패스",
            "tagline": "회사를 고르면 3턴 훈련 → 경쟁사 묶임 지수 → 1분 답변 조립기까지",
            "pill": " · ".join(home_names),
            "steps": ["1턴 경쟁사 차별화", "2턴 핵심 사실", "3턴 실전 답변", "면접 패스 발급"],
            "meta_right": f"출처 GenRank · {short_date(snapshot['week_start'])}",
            "footer_url": base.replace("https://", "").rstrip("/"),
        }
        og_images.render_og(home_spec, og_dir, fonts)
        for c in snapshot["categories"]:
            q0 = c["questions"][0]["text"] if c["questions"] else ""
            spec = {
                "file_stem": f"{c['key']}.png",
                "kicker": "INTERVIEW PASS · 면접 패스 · 3턴 · 약 3분",
                "title": c["name"],
                "tagline": c["tagline"],
                "pill": ("질문 · “" + q0 + "”") if q0 else "",
                "steps": ["1턴 경쟁사 차별화", "2턴 핵심 사실", "3턴 실전 답변", "면접 패스 발급"],
                "meta_right": f"출처 GenRank · {short_date(snapshot['week_start'])}",
                "footer_url": base.replace("https://", "").rstrip("/") + f"/c/{c['key']}/",
            }
            og_images.render_og(spec, og_dir, fonts)
    except ImportError as e:
        raise SystemExit(f"OG 이미지 생성에 Pillow가 필요합니다: pip install -r requirements.txt ({e})")

    n_files = sum(1 for _ in DIST.rglob("*") if _.is_file())
    print(f"dist built: {n_files} files, {len(snapshot['categories'])} category pages, {brand_pages} brand pages "
          f"({1 + len(snapshot['categories']) + brand_pages} index pages), week {snapshot['week_start']}, base {base}")
    print("homepage featured picker:", " / ".join(picker_names))
    print("homepage v15: 경쟁사 맞대결 1분 압박 면접관 — rival head-to-head + 3 real-data findings on home + E-ink print UI (no emoji, no tile grid)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
