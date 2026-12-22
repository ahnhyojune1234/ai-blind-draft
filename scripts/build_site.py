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
            "from_week": snapshot.get("previous_week") or "2026-11-29",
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
    return snapshot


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
<meta name="theme-color" content="#fafafa">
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
        <li><span class="g g--b">주</span><span><b>GenRank 점수(score)</b> — AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다. 카테고리 안에서만 비교할 수 있어요.</span></li>
      </ul>
      <p class="disclaimer">AI가 더 잘 추천하는 회사를 가리는 지표가 아니라, AI 답변에 얼마나 자주 이름이 나오는지를 보여 주는 데이터예요.</p>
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
    <p class="sitefoot__src"><strong>출처: <a href="https://www.genrank.com/ko-kr" target="_blank" rel="noopener">GenRank.com</a></strong> · 측정 주 {esc(snapshot['week_start'])} (제{esc(snapshot['edition'])}주) · 방법론 v{esc(snapshot['methodology_version'])} · <b>AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다.</b></p>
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


def build_index(snapshot: dict, config: dict, profiles_data: dict, slug_map: dict) -> str:
    base = config["base_url"]
    cats_by_key = {c["key"]: c for c in snapshot["categories"]}
    cats = [cats_by_key[k] for k in HOMEPAGE_CATEGORY_KEYS if k in cats_by_key]
    root = "./"

    title = "면접 패스 — 3분 기업 훈련 & 1분 답변 조립기 | GenRank 실측"
    desc = (
        f"면접 패스: 회사를 고르면 3턴 훈련이 바로 시작되고, GenRank 4주 동반 언급 그래프로 계산한 경쟁사 묶임 지수와 "
        f"4주 흐름 성향까지 담은 수험표형 면접 패스가 발급돼요. 강점·차별화·직무 키워드 칩으로 1분 자기소개 3문장을 바로 조립하고 "
        f"답변 복사·PNG 저장(1080×1350)·D-day 복습 일정(.ics)·A4 1장 치트시트·선택형 심화 50문제+까지. "
        f"GenRank.com 주간 실측 · 측정 주 {snapshot['week_start']} · 18개 주제 144개 브랜드."
    )
    og_title = "면접 패스 — 3분 기업 훈련 & 1분 답변 조립기"
    og_desc = f"회사를 고르면 3턴 훈련 → 경쟁사 묶임 지수 → 1분 답변 조립기까지 · GenRank.com 주간 실측 · 측정 주 {snapshot['week_start']}."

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
    pickers = homepage_pickers_html(snapshot, profiles_data, slug_map)
    intro = interview_intro_html(snapshot)
    tabs = tabs_html(profiles_data)
    topics = topics_section_html(snapshot, root, title="주제별 데이터 둘러보기")
    body = f'''<body data-page="index">
<a class="skip" href="#home-view">본문으로</a>
{topbar_html(root, snapshot, config)}
<div class="notice-root" id="notice-root" aria-live="polite"></div>
<div class="challenge-root" id="challenge-root"></div>
<main class="wrap">
  <section class="home" id="home-view">
    {hero_html_index(snapshot, config)}
    <section class="prephub" id="prep-hub" aria-label="내 면접 준비함" hidden></section>
    {tabs}
    <p class="picker__hint"><b>회사</b>를 고르면 <b>3턴 훈련</b>이 바로 시작되고, 마치면 <b>면접 패스</b>(1분 답변 조립기 포함)가 발급돼요 · 약 3분</p>
    {pickers}
    {intro}
  </section>
  <section class="quiz" id="quiz-view" hidden aria-live="polite" aria-label="면접 패스 3턴 실전 훈련"></section>
  <section class="result" id="result-view" hidden aria-live="polite" aria-label="내 면접 패스"></section>
  <section class="drill" id="drill-view" hidden aria-live="polite" aria-label="심화 50문제+ 연습 및 최종 피드백"></section>
  <noscript>
    <p class="disclaimer">면접 훈련·내 면접 패스·심화 연습은 JavaScript가 필요합니다. 아래 「주제별 데이터 둘러보기」의 GenRank.com 원문 링크는 그대로 보실 수 있습니다.</p>
  </noscript>
  {topics}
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
        f'</div>'
    )
    if lk["has"]:
        dsign = "+" if lk["delta"] >= 0 else ""
        lock_card = (
            f'<div class="fact fact--lock" id="brand-lock" data-lock-type="{lk["type"]}">'
            f'<p class="fact__label">경쟁사 묶임 지수 · 독자 계산 <span class="src src--gr">GenRank 실측 4주 그래프</span></p>'
            f'<p class="fact__big"><b>{lk["pct_txt"]}%</b> <span class="locktype locktype--{lk["type"]}">{esc(lk["type_label"])}</span></p>'
            f'<p class="fact__sub">‘{esc(lk["rival_name"])}’와 함께 언급 <b>{lk["shared"]}답변</b> ÷ 합집합 <b>{lk["union"]}답변</b> ({lk["self"]} + {lk["rival"]} − {lk["shared"]}) · 4주 창 {esc(lk["window_from"])}~{esc(lk["window_to"])}</p>'
            f'<p class="fact__sub">카테고리 중앙값 {lk["median"]:.1f}% 대비 <b>{dsign}{lk["delta"]:.1f}%p</b> · 이 주제 {lk["n"]}곳 중 {"공동 " if lk.get("tied") else ""}{lk["rank"]}위</p>'
            f'<p class="fact__sub">{esc(lk["advice"])}</p>'
            f'</div>'
        )
    else:
        lock_card = (
            '<div class="fact fact--lock" id="brand-lock" data-lock-type="none">'
            '<p class="fact__label">경쟁사 묶임 지수 · 독자 계산 <span class="src src--gr">GenRank 실측 4주 그래프</span></p>'
            '<p class="fact__main">기록 없음</p>'
            '<p class="fact__sub">이번 주 동반 언급 1위 기록이 없어 4주 동반 언급 그래프 지수를 계산할 수 없어요.</p>'
            f'<p class="fact__sub">{esc(lk["advice"])}</p>'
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
            f'</div>'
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
            f'</div>'
        )
    rival_card = ""
    if ins["relation"] == "co" and ins["peer"]:
        rel_word = "앞서요" if ins["gap"] >= 0 else "뒤져요"
        rival_href = brand_page_rel(cat, ins["peer"], slug_map, root)
        rival_card = (
            f'<div class="fact" id="brand-rival">'
            f'<p class="fact__label">함께 언급된 1위 경쟁사 <span class="src src--gr">GenRank 실측</span></p>'
            f'<p class="fact__main"><a href="{esc(rival_href)}">{esc(ins["peer"]["name"])}</a></p>'
            f'<p class="fact__sub">답변 {ins["answers"]}개에서 함께 언급 · 점수 격차 <b>{ins["gapAbs"]}점 ({ins["pctAbs"]}%)</b> {rel_word} · 이번 주 {ins["peer"]["rank"]}위 {fmt1(ins["peer"]["score"])}점</p>'
            f'<p class="fact__sub">AI {ins["both"]["total"]}곳 중 {ins["both"]["both"]}곳이 두 회사 모두 언급</p>'
            f'</div>'
        )
    elif ins["peer"]:
        rival_href = brand_page_rel(cat, ins["peer"], slug_map, root)
        rival_card = (
            f'<div class="fact" id="brand-rival">'
            f'<p class="fact__label">함께 언급된 1위 경쟁사 <span class="src src--gr">GenRank 실측</span></p>'
            f'<p class="fact__main">이번 주 뚜렷한 동반 언급 상대가 없어요</p>'
            f'<p class="fact__sub">순위 이웃 <a href="{esc(rival_href)}">{esc(ins["peer"]["name"])}</a>({ins["peer"]["rank"]}위)와 점수 격차 <b>{ins["gapAbs"]}점 ({ins["pctAbs"]}%)</b></p>'
            f'</div>'
        )
    else:
        rival_card = (
            '<div class="fact" id="brand-rival">'
            '<p class="fact__label">함께 언급된 1위 경쟁사 <span class="src src--gr">GenRank 실측</span></p>'
            '<p class="fact__sub">이번 주에는 뚜렷한 동반 언급 상대가 없어요.</p>'
            '</div>'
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
      <div class="factgrid">{rank_card}{lock_card}{mom_card}{ai_card}{t4_card}{rival_card}</div>
      <div class="corelines">{''.join(core_parts)}</div>
      <p class="brandfacts__links">
        <a class="btn btn--sm" id="brand-gr-link" href="{esc(brand["gr_url"])}" target="_blank" rel="noopener">GenRank 원본 ↗</a>
        <a class="btn btn--sm btn--primary" href="{root}index.html">다른 회사 면접 패스 보기</a>
      </p>
      <p class="disclaimer">AI 언급 순위·경쟁사·언급 분포·최근 4주 점수 추세·경쟁사 묶임 지수는 GenRank.com API v2 실측(측정 주 {esc(week)} · 방법론 v{esc(mv)})에서 계산했고, 핵심 사업·연습 질문 요약은 공개 정보 기반 참고용입니다. AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다.</p>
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
<meta name="theme-color" content="#fafafa">
<link rel="icon" href="{base}favicon.svg" type="image/svg+xml">
<style>
:root{{--bg:#fafafa;--card:#fff;--ink:#111827;--ink-2:#374151;--muted:#6b7280;--line:#e5e7eb;--soft:#f3f4f6;--accent:#e05a2b;--sans:"Pretendard","Noto Sans KR","Noto Sans CJK KR","Apple SD Gothic Neo","Malgun Gothic",system-ui,sans-serif}}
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
.btn{{display:inline-flex;align-items:center;min-height:46px;padding:0 18px;border-radius:999px;border:1px solid var(--line);background:var(--card);color:var(--ink);font-size:14px;font-weight:700;text-decoration:none}}
.btn:hover{{background:var(--soft)}} .btn.primary{{background:var(--ink);border-color:var(--ink);color:#fff}}
h2{{font-size:16px;font-weight:800;letter-spacing:-.02em;margin:44px 0 0}}
.cats{{display:flex;flex-wrap:wrap;gap:8px;margin-top:14px}}
.cat{{padding:8px 14px;border-radius:999px;background:var(--card);border:1px solid var(--line);color:var(--ink-2);font-size:13px;font-weight:600;text-decoration:none}}
.cat:hover{{border-color:#d1d5db;color:var(--ink)}}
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
  <rect width="64" height="64" rx="15" fill="#1b4332"/>
  <rect x="11" y="15" width="42" height="34" rx="8" fill="#fffefb"/>
  <circle cx="11" cy="32" r="4" fill="#1b4332"/>
  <circle cx="53" cy="32" r="4" fill="#1b4332"/>
  <rect x="17" y="20" width="30" height="4" rx="2" fill="#17191c"/>
  <rect x="17" y="28" width="18" height="3.6" rx="1.8" fill="#525866"/>
  <rect x="17" y="36" width="24" height="3.6" rx="1.8" fill="#c84b31"/>
</svg>
'''


def main() -> int:
    snapshot = json.loads(SNAPSHOT_PATH.read_text(encoding="utf-8"))
    config = json.loads(CONFIG_PATH.read_text(encoding="utf-8"))
    profiles_data = load_profiles()
    validate_profiles(snapshot, profiles_data)
    # v12: attach rival-lock + momentum derived fields (from cached data/raw/*_graph.json, 0 API calls)
    snapshot = enrich_with_graph(snapshot)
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
    print("homepage v12: 면접 패스 — 3분 기업 훈련 & 1분 답변 조립기 (3턴 훈련 + 경쟁사 묶임 지수 + 수험표형 면접 패스 + 1분 답변 조립기 + 심화 50문제+)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
