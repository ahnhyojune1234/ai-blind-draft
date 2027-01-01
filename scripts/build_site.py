#!/usr/bin/env python3
"""Static site builder for 「반씩 살기」 v16.7 (GenRank 개발 트랙 0249).

Builds dist/ from:
  data/snapshot.json   GenRank.com API v2 real measurements (6 life-conflict categories, week 2026-12-20,
                       including the per-surface 4-week matrix used for the measured risk weights)
  src/content.json    8 life-conflict questions, rules, presets (no real-data claims)
  src/app.js, src/styles.css (the stylesheet is inlined into every page's first HTML <style>)

v16.2 — the headline "싸움 위험 지수" is computed from GenRank.com API data, not from the answers alone:
  r(category) = (split + vol + solo) / 3 x 100          (measured risk weight, 0~100)
    split = 1 - mean(surface coverage of top-8 brands) / 6
    vol   = mean(min(|rank now - rank 4 weeks ago|, 20)) / 20
    solo  = (# top-8 brands mentioned by exactly one surface) / 8
  w(area) = 0.5 + r / 100
  싸움 위험 지수 = round( Σ d_i·w_i / Σ w_i )   (d_i = 두 사람 답 차이 0~100)

Pages:
  index.html                       interactive 3-minute agreement app + static content (findings, week tracker,
                                   all 48 brand GenRank links, error table)
  situations/<area>.html           8 life-conflict situation pages (unique title/description/FAQ/JSON-LD)
  c/<category>.html                6 GenRank measured category pages (+ 6-surface mention matrix)
  c/<category>/<brand>.html        48 GenRank brand detail pages
  guide/how-it-works.html          how it works + privacy (v16.3 simulator + court)
  guide/trouble.html               what the screen says when something fails (empty / slow / API error / link / court ledger)
  guide/court.html                 v16.3 10초 갈등 판결소 static page (6 case evidence table + example verdicts + receipt format)
  404.html, sitemap.xml, robots.txt, og/*.png, favicon.svg, .nojekyll

v16.3:
  * 10초 방 침범 시뮬레이터 — hero floor plan gains 6 intrusion chips (pure SVG fx + rotated red caution tape on 침대 1)
  * 10초 갈등 판결소 #court — 6 cases x 2 sides x 3 situations judged from real GenRank evidence (compute_court())
  * guide/court.html static court page, og-court.png
"""
from __future__ import annotations

import datetime as dt
import html
import itertools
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


def compute_pair(content: dict, risk: dict, a_arr: list, b_arr: list) -> dict:
    areas = content["areas"]
    items = []
    for k, area in enumerate(areas):
        ia = (a_arr[k] or 1) - 1
        ib = (b_arr[k] or 1) - 1
        axes = [o["axis"] for o in area["options"]]
        mn, mx = min(axes), max(axes)
        dist = 0 if mx == mn else _round_half_up(abs(axes[ia] - axes[ib]) / (mx - mn) * 100)
        rw = risk["by_area"][area["id"]]
        w = rw["w"]
        items.append({"area": area, "idx": k, "dist": dist, "ia": ia, "ib": ib,
                      "line": pair_line(area, ia, ib), "weighted": dist * w,
                      "w": w, "r": rw["r"], "measured": rw["measured"]})
    wsum = sum(it["w"] for it in items)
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


# ---------------------------------------------------------------- v16.2 measured risk weights
def _r1(x: float) -> float:
    return round(x + 1e-12, 1)


def compute_risk(snapshot: dict, content: dict) -> dict:
    """GenRank matrix + 5-week history → each area's measured risk weight."""
    surfaces = snapshot.get("surfaces") or []
    n_surf = len(surfaces) or 6
    by_cat: dict = {}
    for c in snapshot["categories"]:
        m = c.get("matrix") or {}
        rows = {r["name"]: r for r in m.get("rows", [])}
        covs, deltas, solo = [], [], 0
        coverage, delta4w = {}, {}
        for b in c["brands"]:
            row = rows.get(b["name"])
            cov = row["coverage"] if row else 0
            covs.append(cov)
            if cov == 1:
                solo += 1
            coverage[b["rank"]] = cov
            h = b.get("history") or []
            r0 = h[0]["rank"] if h else None
            r4 = h[-1]["rank"] if h else None
            d = min(abs((r4 if r4 is not None else 9) - (r0 if r0 is not None else 9)), 20)
            deltas.append(d)
            delta4w[b["rank"]] = d
        n = len(c["brands"]) or 1
        cov_mean = sum(covs) / n
        split = 1 - cov_mean / n_surf
        vol = (sum(deltas) / n) / 20
        solo_rate = solo / n
        r = _r1((split + vol + solo_rate) / 3 * 100)
        top3 = c["brands"][:3]
        rec = max(top3, key=lambda b: (coverage.get(b["rank"], 0), -b["rank"]))
        solo_brand = next((b for b in c["brands"] if coverage.get(b["rank"]) == 1), None)
        by_cat[c["key"]] = {
            "split": _r1(split * 100), "vol": _r1(vol * 100), "solo": _r1(solo_rate * 100),
            "r": r, "w": round(0.5 + r / 100, 4),
            "cov_mean": round(cov_mean, 2), "moved_mean": round(sum(deltas) / n, 2), "solo_count": solo,
            "trials_per_surface": m.get("trials_per_surface"), "window": m.get("window"),
            "coverage": coverage, "delta4w": delta4w,
            "recommend_rank": rec["rank"],
            "solo_rank": solo_brand["rank"] if solo_brand else None,
        }
    measured = [v["r"] for v in by_cat.values()]
    avg_r = _r1(sum(measured) / len(measured)) if measured else 0.0
    cat_by_key = {c["key"]: c for c in snapshot["categories"]}
    by_area: dict = {}
    for a in content["areas"]:
        key = a.get("category")
        if key and key in by_cat:
            c = by_cat[key]
            cat = cat_by_key[key]
            # v16.5 — v16.5 puts a clickable GenRank.com original link right beside every measured number,
            # so each area carries its category name + GenRank original URL to the browser too.
            by_area[a["id"]] = {"r": c["r"], "w": c["w"], "category": key, "measured": True,
                                "cat_name": cat["name"], "gr_url": cat["gr_url"]}
        else:
            by_area[a["id"]] = {"r": avg_r, "w": round(0.5 + avg_r / 100, 4), "category": None, "measured": False,
                                "cat_name": None, "gr_url": None}
    return {"by_category": by_cat, "by_area": by_area, "avg_r": avg_r, "n_surfaces": n_surf,
            "surfaces": [s.get("name") for s in surfaces], "avg_w": round(0.5 + avg_r / 100, 4)}


# ---------------------------------------------------------------- v16.7 cross-derived indices
CAT_SHORT = {
    "products-health-sleep": "수면 용품",
    "products-home-cleaning": "세제·청소",
    "services-food": "음식 배달",
    "places-study-cafes": "스터디카페",
    "software-entertainment-videostreaming": "스트리밍",
    "products-home-air": "냉난방",
}


def _dist_vec(content: dict, a_arr: list, b_arr: list) -> list[int]:
    out = []
    for k, area in enumerate(content["areas"]):
        ia = (a_arr[k] or 1) - 1
        ib = (b_arr[k] or 1) - 1
        axes = [o["axis"] for o in area["options"]]
        mn, mx = min(axes), max(axes)
        out.append(0 if mx == mn else _round_half_up(abs(axes[ia] - axes[ib]) / (mx - mn) * 100))
    return out


def compute_derived(snapshot: dict, content: dict, risk: dict) -> dict:
    """v16.7 — cross-derived indices that no single GenRank page shows.

    r = (split + vol + solo) / 3 * 100  →  w = 0.5 + r / 100, then compare the weighted result
    with a plain average (all w = 1) on the same answers:
      * the three sample roommates against the baseline answers
      * all 4^8 = 65,536 answer combinations against the baseline answers
    """
    areas = content["areas"]
    w = [risk["by_area"][a["id"]]["w"] for a in areas]
    ids = [a["id"] for a in areas]
    navs = [a["nav"] for a in areas]
    wsum = sum(w)
    base = content["baseline"]["answers"]

    rows = []
    for cat in snapshot["categories"]:
        rc = risk["by_category"][cat["key"]]
        rows.append({"key": cat["key"], "name": cat["name"], "short": CAT_SHORT.get(cat["key"], cat["name"]),
                     "split": rc["split"], "vol": rc["vol"], "solo": rc["solo"], "r": rc["r"], "w": rc["w"],
                     "gr_url": cat["gr_url"]})
    rows.sort(key=lambda x: (-x["r"], x["key"]))

    def compare(b_answers):
        d = _dist_vec(content, base, b_answers)
        plain_score = _round_half_up(sum(d) / len(d))
        wei_score = _round_half_up(sum(d[i] * w[i] for i in range(len(d))) / wsum)
        plain_order = sorted(range(len(d)), key=lambda i: (-d[i], i))
        wei_order = sorted(range(len(d)), key=lambda i: (-d[i] * w[i], i))
        return {"d": d, "plain_score": plain_score, "wei_score": wei_score,
                "plain_top": [navs[i] for i in plain_order[:3]], "wei_top": [navs[i] for i in wei_order[:3]],
                "plain_order": plain_order, "wei_order": wei_order}

    presets = []
    for p in content["presets"]:
        c = compare(p["answers"])
        moves = []
        for pos, i in enumerate(c["wei_order"][:3]):
            ppos = c["plain_order"].index(i)
            if ppos != pos:
                moves.append(f"{navs[i]} {ppos + 1}위→{pos + 1}위")
        for pos, i in enumerate(c["plain_order"][:3]):
            if i not in c["wei_order"][:3]:
                wpos = c["wei_order"].index(i)
                moves.append(f"{navs[i]} {pos + 1}위→{wpos + 1}위")
        presets.append({"id": p["id"], "tag": p["tag"], "name": p["name"], "d": c["d"],
                        "plain_score": c["plain_score"], "wei_score": c["wei_score"],
                        "plain_top": c["plain_top"], "wei_top": c["wei_top"], "moves": moves,
                        "same": c["plain_score"] == c["wei_score"] and c["plain_top"] == c["wei_top"]})

    sleep_idx = ids.index("sleep") if "sleep" in ids else -1
    n = 0
    score_diff = top1_diff = top1_tie_diff = top3_set_diff = top3_order_diff = strict_rev = sleep_up = tie_top = 0
    rev_example = None
    for pick in itertools.product((1, 2, 3, 4), repeat=len(areas)):
        d = _dist_vec(content, base, list(pick))
        if sum(d) == 0:
            continue
        n += 1
        plain_score = _round_half_up(sum(d) / len(d))
        wei_score = _round_half_up(sum(d[i] * w[i] for i in range(len(d))) / wsum)
        plain_order = sorted(range(len(d)), key=lambda i: (-d[i], i))
        wei_order = sorted(range(len(d)), key=lambda i: (-d[i] * w[i], i))
        if plain_score != wei_score:
            score_diff += 1
        if plain_order[0] != wei_order[0]:
            top1_diff += 1
            if d[plain_order[0]] == d[wei_order[0]]:
                top1_tie_diff += 1
            if wei_order[0] == sleep_idx:
                sleep_up += 1
            if d[plain_order[0]] > d[wei_order[0]]:
                strict_rev += 1
                if rev_example is None and wei_order[0] == sleep_idx:
                    rev_example = compare(list(pick))
                    rev_example["answers"] = list(pick)
        if set(plain_order[:3]) != set(wei_order[:3]):
            top3_set_diff += 1
        if plain_order[:3] != wei_order[:3]:
            top3_order_diff += 1
        if d.count(max(d)) > 1:
            tie_top += 1

    def pct(x):
        return round(x / n * 100, 1) if n else 0.0

    corpus = {"n": n, "combos": 4 ** len(areas), "score_diff": score_diff, "score_diff_pct": pct(score_diff),
              "top1_diff": top1_diff, "top1_diff_pct": pct(top1_diff), "top1_tie_diff": top1_tie_diff,
              "top1_tie_pct": pct(top1_tie_diff), "top3_set_diff": top3_set_diff, "top3_set_pct": pct(top3_set_diff),
              "top3_order_diff": top3_order_diff, "top3_order_pct": pct(top3_order_diff), "strict_rev": strict_rev,
              "strict_rev_pct": pct(strict_rev), "sleep_up": sleep_up, "tie_top": tie_top, "tie_top_pct": pct(tie_top)}
    fixed_answers = [1, 2, 1, 1, 1, 1, 1, 2]
    ex = compare(fixed_answers)
    ex["answers"] = fixed_answers
    fixed_reverses = (ex["plain_order"][0] != ex["wei_order"][0] and ex["wei_order"][0] == sleep_idx
                      and ex["d"][ex["plain_order"][0]] > ex["d"][ex["wei_order"][0]])
    if not fixed_reverses and rev_example is not None:
        # v18.0.2 — weekly weights can change which combo reverses; fall back to a combo found in this scan.
        ex = rev_example
    return {"rows": rows, "presets": presets, "corpus": corpus, "example": ex, "n_areas": len(areas)}


def compute_findings(snapshot: dict, risk: dict) -> list[dict]:
    """5 findings calculated from the snapshot (numbers, formulas and GenRank source links)."""
    cats = snapshot["categories"]
    by_key = {c["key"]: c for c in cats}
    rc = risk["by_category"]
    n_surf = risk["n_surfaces"]
    out: list[dict] = []

    def cat_of(brand):
        for c in cats:
            for b in c["brands"]:
                if b is brand:
                    return c
        return None

    # 1. how many of the 48 top-8 brands are mentioned by all surfaces
    total = sum(len(c["brands"]) for c in cats)
    full = 0
    per_cat = []
    for c in cats:
        cov = rc[c["key"]]["coverage"]
        k = sum(1 for b in c["brands"] if cov.get(b["rank"], 0) == n_surf)
        full += k
        per_cat.append((c, k))
    sleep, clean = by_key["products-health-sleep"], by_key["products-home-cleaning"]
    sleep_k = next(k for c, k in per_cat if c is sleep)
    clean_k = next(k for c, k in per_cat if c is clean)
    clean_full = next((b for b in clean["brands"] if rc["products-home-cleaning"]["coverage"].get(b["rank"], 0) == n_surf), None)
    per_text = " · ".join(f"{c['name']} {k}/{len(c['brands'])}" for c, k in per_cat)
    links1 = [("수면 용품 카테고리 (GenRank.com)", sleep["gr_url"]), ("세제 및 청소용품 카테고리 (GenRank.com)", clean["gr_url"])]
    if clean_full:
        links1.append((f"{clean_full['name']} (GenRank.com)", clean_full["gr_url"]))
    out.append({
        "kicker": "발견 1 · 화면 커버리지",
        "title": f"{n_surf}개 화면이 모두 말한 브랜드는 {total}개 중 {full}개 — {sleep['name']}은 {sleep_k}개, {clean['name']}은 {clean_k}개",
        "body": (f"6개 카테고리 상위 8개 브랜드 {total}개를 6개 화면({', '.join(risk['surfaces'])})의 4주 답에서 세었습니다. "
                 f"6곳 모두가 한 번이라도 언급한 브랜드는 {full}개({round(full / total * 100)}%)입니다. "
                 f"카테고리별로: {per_text}. "
                 + (f"{clean['name']}에서 유일하게 6곳 모두가 말한 브랜드는 {clean_full['rank']}위 {clean_full['name']}이고, " if clean_full else "")
                 + f"{sleep['name']}은 상위 8개 중 6곳 모두가 말한 브랜드가 {sleep_k}개입니다."),
        "formula": f"화면 커버리지 = (언급 1회 이상인 화면 수) ÷ {n_surf} · {total}개 중 {n_surf}/{n_surf} = {full}개 ({per_text})",
        "links": links1,
        # v16.5 — clickable GenRank.com original links right on the numbers (title/body)
        "inline": [(f"{sleep['name']}은 {sleep_k}개", sleep["gr_url"]),
                   (f"{clean['name']}은 {clean_k}개", clean["gr_url"])],
        "body_inline": [(f"{c['name']} {k}/{len(c['brands'])}", c["gr_url"]) for c, k in per_cat],
    })

    # 2. sleep #1 is mentioned by only 4 of 6 surfaces; two surfaces barely mention the top 8
    sc = rc["products-health-sleep"]
    top1 = sleep["brands"][0]
    mrows_s = (sleep.get("matrix") or {}).get("rows", [])
    surf_names = risk["surfaces"]
    mrow = next((r for r in mrows_s if r["rank"] == 1), None)
    cells_text = []
    if mrow:
        for sname, cell in zip(surf_names, mrow["cells"]):
            cells_text.append(f"{sname} {cell['mentions']}회")
    trials = mrow["cells"][0]["trials"] if mrow and mrow.get("cells") else 0
    surf_totals = [
        (surf_names[i], sum((r["cells"][i]["mentions"] or 0) for r in mrows_s))
        for i in range(len(surf_names))
    ]
    surf_totals_sorted = sorted(surf_totals, key=lambda x: x[1])
    all_mentions = sum(v for _, v in surf_totals)
    low_name, low_total = surf_totals_sorted[0]
    second_name, second_total = surf_totals_sorted[1]
    def only_brands(idx_name):
        i = surf_names.index(idx_name)
        return [f"{r['name']}({r['cells'][i]['mentions']})" for r in mrows_s if (r["cells"][i]["mentions"] or 0) > 0]
    low_brands = only_brands(low_name)
    second_brands = only_brands(second_name)
    zero_on_top1 = [surf_names[i] for i, c in enumerate(mrow["cells"]) if (c["mentions"] or 0) == 0] if mrow else []
    out.append({
        "kicker": "발견 2 · 1위인데 화면이 갈린다",
        "title": f"{sleep['name']} 1위 {top1['name']}는 {n_surf}개 화면 중 {sc['coverage'].get(1, 0)}곳만 말했다 — {low_name}은 상위 8개 중 {len(low_brands)}개 브랜드만 언급",
        "body": (f"1위 {top1['name']}는 6개 화면 중 {sc['coverage'].get(1, 0)}곳에서만(총 {mrow['mentions'] if mrow else '-'}회/{mrow['trials'] if mrow else '-'}회) 언급됐습니다. "
                 f"화면별: {', '.join(cells_text)}. "
                 f"수면 용품 상위 8개 브랜드의 4주 언급은 모두 {all_mentions}회인데, 화면별로 나누면 "
                 + ", ".join(f"{nm} {v}회" for nm, v in sorted(surf_totals, key=lambda x: -x[1]))
                 + f"입니다. 화면별로 보면 {low_name}: {len(low_brands)}개({', '.join(low_brands)}), "
                 f"{second_name}: {len(second_brands)}개({', '.join(second_brands)}) 브랜드만 말했고, "
                 f"1위 {top1['name']}를 한 번도 말하지 않은 화면은 {', '.join(zero_on_top1)}입니다."),
        "formula": f"화면별 언급 = 그 화면이 상위 8개 브랜드를 말한 횟수 합 (화면마다 {trials}회 측정) · 1위 {top1['name']} 커버리지 {sc['coverage'].get(1, 0)}/{n_surf} · {low_name} {low_total}회 · {second_name} {second_total}회",
        "links": [(f"{top1['name']} (GenRank.com)", top1["gr_url"]), ("수면 용품 카테고리 (GenRank.com)", sleep["gr_url"]),
                  (f"질문: {sleep['questions'][0]['text']} (GenRank.com)", sleep["questions"][0]["gr_url"])],
        "inline": [(top1["name"], top1["gr_url"]),
                   (f"{sc['coverage'].get(1, 0)}곳만 말했다", top1["gr_url"]),
                   (f"{len(low_brands)}개 브랜드만 언급", sleep["gr_url"])],
        "body_inline": [(f"총 {mrow['mentions'] if mrow else '-'}회/{mrow['trials'] if mrow else '-'}회", top1["gr_url"])],
    })

    # 3. biggest 4-week risers (|rank(2026-12-20) - rank(first history week)|
    risers = []
    for c in cats:
        for b in c["brands"]:
            h = b.get("history") or []
            if len(h) < 2:
                continue
            r0 = h[0]["rank"]
            r4 = h[-1]["rank"]
            if r0 is not None and r4 is not None and r0 > r4:
                risers.append((r0 - r4, r0, r4, b, c))
    risers.sort(key=lambda x: -x[0])
    top_risers = risers[:3]
    first_week = snapshot["categories"][0]["history_weeks"][0]
    last_week = snapshot["week_start"]
    rise_text = "; ".join(f"{b['name']} {r0}위 → {r4}위 (+{d})" for d, r0, r4, b, c in top_risers)
    out.append({
        "kicker": "발견 3 · 4주 사이 순위 점프",
        "title": f"4주 만에 {top_risers[0][0]}계단 오른 {top_risers[0][3]['name']} — {top_risers[0][1]}위 → {top_risers[0][2]}위",
        "body": (f"{first_week} 측정 주와 {last_week} 측정 주의 순위를 비교했습니다. {rise_text}. "
                 f"48개 브랜드 가운데 4주 사이 10계단 이상 오른 브랜드는 {sum(1 for d, *_ in risers if d >= 10)}개입니다."),
        "formula": f"|rank({last_week}) − rank({first_week})| · 48개 중 최대 +{top_risers[0][0]} ({top_risers[0][3]['name']}) · 다음 +{top_risers[1][0]} ({top_risers[1][3]['name']})",
        "links": [(f"{b['name']} (GenRank.com)", b["gr_url"]) for _, _, _, b, _ in top_risers],
        "inline": [(f"{top_risers[0][0]}계단", top_risers[0][3]["gr_url"]),
                   (top_risers[0][3]["name"], top_risers[0][3]["gr_url"])],
        "body_inline": [(b["name"], b["gr_url"]) for _, _, _, b, _ in top_risers],
    })

    # 4. categories whose #1 changed during the 5 weeks
    weeks = snapshot["categories"][0]["history_weeks"]
    changed, steady = [], []
    for c in cats:
        by_week = []
        for w in weeks:
            leader = None
            for b in c["brands"]:
                for h in b.get("history") or []:
                    if h["week_start"] == w and h["rank"] == 1:
                        leader = b
            by_week.append((w, leader))
        names = [l["name"] for _, l in by_week if l]
        if len(set(names)) > 1:
            changed.append((c, by_week))
        else:
            steady.append((c, names[0] if names else ""))
    change_text = []
    for c, by_week in changed:
        seq = []
        for w, l in by_week:
            if l and (not seq or seq[-1][1] != l["name"]):
                seq.append((w, l["name"]))
        change_text.append(f"{c['name']}: " + " → ".join(f"{n}({w[5:]})" for w, n in seq))
    steady_text = ", ".join(f"{c['name']}({n})" for c, n in steady)
    out.append({
        "kicker": "발견 4 · 1위가 바뀐 곳",
        "title": f"5주 동안 1위가 바뀐 카테고리는 {len(cats)}곳 중 {len(changed)}곳 — {' · '.join(c['name'] for c, _ in changed)}",
        "body": (f"{weeks[0]}부터 {weeks[-1]}까지 {len(weeks)}개 측정 주의 1위를 셌습니다. "
                 + "; ".join(change_text) + ". "
                 + f"반면 {steady_text}은 {len(weeks)}주 내내 1위가 같았습니다."),
        "formula": f"측정 주 {len(weeks)}개({weeks[0]} ~ {weeks[-1]})별 1위 비교 · 1위가 바뀐 곳 {len(changed)}/{len(cats)}",
        "links": [(f"{c['name']} 카테고리 (GenRank.com)", c["gr_url"]) for c, _ in changed],
        "inline": [(c["name"], c["gr_url"]) for c, _ in changed],
        "body_inline": [(c["name"], c["gr_url"]) for c, _ in changed],
    })

    # 5. leader gap top1 / top2 index
    gaps = []
    for c in cats:
        b1, b2 = c["brands"][0], c["brands"][1]
        gaps.append((b1["score"] / b2["score"], c, b1, b2))
    gaps.sort(key=lambda x: -x[0])
    hi, lo = gaps[0], gaps[-1]
    gap_text = " · ".join(f"{c['name']} {g:.2f}배" for g, c, _, _ in gaps)
    out.append({
        "kicker": "발견 5 · 1위와 2위의 지수 차",
        "title": f"1위가 2위의 {hi[0]:.2f}배인 곳은 {hi[1]['name']} — {lo[1]['name']}은 {lo[0]:.2f}배({round((lo[0] - 1) * 100)}% 차)",
        "body": (f"{last_week} 지수로 1위 ÷ 2위를 계산했습니다. {hi[2]['name']}({fmt_score(hi[2]['score'])})는 "
                 f"{hi[3]['name']}({fmt_score(hi[3]['score'])})의 {hi[0]:.2f}배로 가장 큰 격차였고, "
                 f"{lo[1]['name']}은 {lo[2]['name']}({fmt_score(lo[2]['score'])})와 {lo[3]['name']}({fmt_score(lo[3]['score'])})이 "
                 f"{round((lo[0] - 1) * 100)}% 차이로 가장 좁았습니다. 전체: {gap_text}."),
        "formula": f"지수(1위) ÷ 지수(2위) · 최대 {hi[0]:.2f} ({hi[1]['name']}) · 최소 {lo[0]:.2f} ({lo[1]['name']})",
        "links": [(f"{hi[1]['name']} 카테고리 (GenRank.com)", hi[1]["gr_url"]), (f"{lo[1]['name']} 카테고리 (GenRank.com)", lo[1]["gr_url"])],
        "inline": [(hi[1]["name"], hi[1]["gr_url"]), (lo[1]["name"], lo[1]["gr_url"]),
                   (f"{hi[0]:.2f}배", hi[1]["gr_url"]), (f"{lo[0]:.2f}배", lo[1]["gr_url"])],
        "body_inline": [(hi[1]["name"], hi[1]["gr_url"]), (lo[1]["name"], lo[1]["gr_url"])],
    })
    return out


# ---------------------------------------------------------------- v16.3 10초 방 침범 시뮬레이터
def band_for(score: int) -> str:
    if score <= 15:
        return "거의 똑같아요 — 규칙 없이도 잘 맞는 사이"
    if score <= 35:
        return "조금만 맞추면 편한 사이"
    if score <= 60:
        return "규칙이 필요한 사이"
    return "합의서가 꼭 필요한 사이"


def sim_chip_text(chips: list[dict], w: float) -> str:
    """v16.4 — '침범 강도 85 × w 0.739 = 62.8' (mult 1) or '침범 강도 90×3 × w 0.553 = 149.3' (4-direction ×3)."""
    asum = sum(c["add"] for c in chips)
    if all(int(c.get("mult", 1)) == 1 for c in chips):
        csum = sum(c["c"] for c in chips)
        return f"침범 강도 {csum} × w {w:.3f} = {asum:.1f}"
    strength = " + ".join(f"{c['c']}×{int(c.get('mult', 1))}" for c in chips)
    return f"침범 강도 {strength} × w {w:.3f} = {asum:.1f}"


def compute_sim(content: dict, risk: dict, preset_id: str, fx_ids, mults: dict | None = None) -> dict:
    """Mirror of src/app.js computeSim(): 8-area conflict items + active intrusion chips.

    Each active chip adds one weighted conflict item (침범 강도 c × mult × measured w of its area):
      싸움 위험 지수 = round( (Σ d_i·w_i + Σ c_j·mult_j·w_j) / (Σ w_i + Σ w_j) )
    c (0~100) is a user-side rubric like the 8 answers' axes; only w comes from GenRank.
    mult is the v16.4 4-direction quick answer (절대 안 돼 ×3 → 3, 곤란 ×2 → 2, OK ×1 → 1);
    the plain chip toggle and the static default use mult 1.
    """
    base = content["baseline"]["answers"]
    preset = next(p for p in content["presets"] if p["id"] == preset_id)
    pair = compute_pair(content, risk, base, preset["answers"])
    intras = {i["id"]: i for i in content["intrusions"]}
    mults = mults or {}
    active = [(intras[i], max(1, int(mults.get(i, 1)))) for i in fx_ids if i in intras]
    rows = []
    for idx, it in enumerate(pair["items"]):
        rows.append({"id": it["area"]["id"], "idx": idx, "area": it["area"], "nav": it["area"]["nav"],
                     "hazard": it["weighted"], "baseHazard": it["weighted"], "line": it["line"],
                     "dist": it["dist"], "w": it["w"], "sense": "", "chips": []})
    by_id = {r["id"]: r for r in rows}
    extra_w = 0.0
    extra_num = 0.0
    for ch, mult in active:
        r = by_id[ch["area"]]
        w = risk["by_area"][ch["area"]]["w"]
        add = ch["c"] * mult * w
        r["hazard"] += add
        r["chips"].append({"id": ch["id"], "label": ch["label"], "c": ch["c"], "mult": mult, "add": add,
                            "line": ch["line"], "tape": ch.get("tape", ""), "sense": ch.get("sense", "")})
        extra_w += w
        extra_num += add
    wsum = sum(it["w"] for it in pair["items"]) + extra_w
    num = sum(it["weighted"] for it in pair["items"]) + extra_num
    score = _round_half_up(num / wsum)
    for r in rows:
        r["strong"] = bool(r["chips"]) or r["dist"] >= 50
        if r["chips"]:
            r["summary"] = " / ".join(c["line"] for c in r["chips"]) + " · " + sim_chip_text(r["chips"], r["w"])
            # v16.6 — 도면 눈금 기준 체감 단위(추정 거리 · 방해 시간 가정 예시). GenRank 실측은 w뿐이에요.
            r["sense"] = " / ".join(c["sense"] for c in r["chips"] if c.get("sense"))
        else:
            r["summary"] = r["line"]
    top = sorted(rows, key=lambda r: (-r["hazard"], r["idx"]))[:3]
    # v16.7 — 가중치 미적용(단순 평균) 비교: 같은 입력에서 w를 모두 1로 두고 점수·순위를 다시 계산
    plain_sum = sum(it["dist"] for it in pair["items"])
    plain_den = len(pair["items"])
    plain_rows = [{"id": r["id"], "idx": r["idx"], "nav": r["nav"], "plain": r["dist"]} for r in rows]
    plain_by_id = {r["id"]: r for r in plain_rows}
    for ch, mult in active:
        pr = plain_by_id.get(ch["area"])
        if not pr:
            continue
        pr["plain"] += ch["c"] * mult
        plain_sum += ch["c"] * mult
        plain_den += 1
    plain_score = _round_half_up(plain_sum / plain_den)
    plain_top = sorted(plain_rows, key=lambda r: (-r["plain"], r["idx"]))[:3]
    hits = [c for c, _m in active if c["hits"]]
    if len(hits) == 0:
        tape_text = ""
    elif len(hits) == 1:
        tape_text = hits[0].get("tape") or "침대 1 충돌"
    else:
        tape_text = f"침대 1 충돌 ×{len(hits)}"
    clauses = [{"id": c["id"], "label": c["label"], "clause": c["clause"], "mult": m} for c, m in active]
    return {"score": score, "base_score": pair["score"], "plain_score": plain_score, "plain_top": plain_top,
            "band": band_for(score), "rows": rows, "top": top,
            "hits": hits, "hitCount": len(hits), "tapeText": tape_text, "clauses": clauses,
            "active": [c["id"] for c, _m in active], "clauseCount": len(clauses),
            "riskNote": " · ".join(f"{t['nav']} w {t['w']:.2f}" for t in top),
            "panel": [c["id"] for c, _m in active if c["hits"] and c["zone"] == "sleep"]}


def sim_summary_li(r: dict, cat: dict | None = None) -> str:
    strong = bool(r["strong"])
    cls = "is-strong" if strong else "is-mild"
    tag = "tag tag-hot" if strong else "tag tag-mute"
    # v16.5 — the GenRank.com original link sits right next to the measured weight number.
    src = ""
    if cat and cat.get("gr_url"):
        src = (f' <a class="num-src sim-src" href="{esc(cat["gr_url"])}" target="_blank" rel="noopener" '
               f'title="{esc(cat["name"])} GenRank.com 원본">{esc(cat["name"])} 원본 <span aria-hidden="true">↗</span></a>')
    sense = f'<span class="sense-unit">{esc(r["sense"])}</span>' if r.get("sense") else ""
    return (f'<li class="{cls}"><span class="{tag}">{esc(r["nav"])}</span>'
            f'<span class="sum-line">{esc(r["summary"])}{src}{sense}</span></li>')


def summary_li(it: dict) -> str:
    strong = it["dist"] >= 50
    cls = "is-strong" if strong else "is-mild"
    tag = "tag tag-hot" if strong else "tag tag-mute"
    return (f'<li class="{cls}"><span class="{tag}">{esc(it["area"]["nav"])}</span>'
            f'<span class="sum-line">{esc(it["line"])}</span></li>')


# ---------------------------------------------------------------- v18.0 1초 스와이프 매칭 → 한 학기 방 규칙 청구서
def compute_bill(content: dict, risk: dict, answers: list[int]) -> dict:
    """v18.0 — 스와이프 답 8개(1 = 선 넘음, 4 = 괜찮아) → 한 학기 방 규칙 청구서.

    외부 기준(공개 자료): 학기 16주 = 112일, 청소년 권장 수면 8시간,
    공동주택 층간소음 야간 기준 38 dB(A), 2026년 최저임금 10,320원.
    분 단위 시간은 이 앱이 정한 가정(추정)이며 결과에 '가정'으로 표시한다.
    """
    bill = content["bill"]
    days = bill["days"]
    weeks = bill["weeks"]
    items = []
    for i, area in enumerate(content["areas"]):
        ans = answers[i] if i < len(answers) else 4
        crossed = ans == 1
        rw = risk["by_area"].get(area["id"], {"w": 0.5, "r": 0.0, "measured": False, "category": None})
        w = rw["w"]
        cfg = bill["minutes"][area["id"]]
        periods = days if cfg["unit"] == "day" else weeks
        hours = (cfg["m"] * periods * w / 60.0) if crossed else 0.0
        hazard = (100.0 * w) if crossed else 0.0
        items.append({
            "id": area["id"], "nav": area["nav"], "title": area["title"], "idx": i,
            "crossed": crossed, "w": w, "r": rw["r"], "measured": rw["measured"],
            "category": rw.get("category"), "unit": cfg["unit"], "m": cfg["m"], "hours": hours,
            "hazard": hazard, "minutes": cfg["m"] * periods,
        })
    crossed = [it for it in items if it["crossed"]]
    ranked = sorted(crossed, key=lambda it: (-it["hazard"], it["idx"]))
    if not ranked:  # 선 넘음 0개 → 예방 순위를 위해 w가 큰 영역 3곳
        ranked = sorted(items, key=lambda it: (-it["w"], it["idx"]))[:3]
    top3 = ranked[:3]
    first = top3[0] if top3 else None
    total_hours = sum(it["hours"] for it in items)
    sleep_hours = sum(it["hours"] for it in items if it["id"] in bill["sleepAreas"])
    nights_over = days if any(it["crossed"] and it["id"] in bill["sleepAreas"] for it in items) else 0
    amount = int(round(total_hours * bill["minWageKrw"]))
    return {
        "items": items, "crossed": crossed, "crossedCount": len(crossed), "top3": top3, "first": first,
        "totalHours": total_hours, "sleepHours": sleep_hours, "nightsOver": nights_over, "amount": amount,
        "weeks": weeks, "days": days, "docNo": bill["docNo"], "version": bill["version"],
    }


def bill_amount_fmt(n: int) -> str:
    return f"{int(n):,}원"


# v18.0.1 — 갈등 카드 위쪽 미니 그래픽(모노톤+붉은 포인트, 2px 라인, 그림자·그라데이션 0)
_SVG_OPEN = ('<svg class="deck-svg" viewBox="0 0 40 40" fill="none" stroke="currentColor" stroke-width="2" '
             'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">')
DECK_ICONS = {
    # 수면 — 천장 형광등
    "sleep": _SVG_OPEN + '<path d="M20 4v5"/><rect x="5" y="9" width="30" height="8" rx="3"/>'
             '<path d="M8 21l-2 5M16 21l-1 6M24 21l1 6M32 21l2 5"/>'
             '<rect class="ic-a" x="9" y="12" width="22" height="2" rx="1"/></svg>',
    # 청소 — 청소기
    "clean": _SVG_OPEN + '<path d="M29 5l-7 11"/><rect x="13" y="16" width="14" height="11" rx="3"/>'
             '<rect class="ic-a" x="16" y="19" width="8" height="5" rx="1"/><path d="M20 27v5"/>'
             '<path d="M10 32h20l2 4H8z"/></svg>',
    # 소음 — 이어폰
    "noise": _SVG_OPEN + '<circle cx="12" cy="11" r="4"/><circle class="ic-a" cx="12" cy="11" r="1.6"/>'
             '<circle cx="28" cy="11" r="4"/><circle class="ic-a" cx="28" cy="11" r="1.6"/>'
             '<path d="M12 15v8a8 8 0 0 0 16 0v-8"/></svg>',
    # 야식·배달 — 배달 봉투
    "food": _SVG_OPEN + '<path d="M9 15h22l-2 20H11z"/><path d="M14 15c0-6 12-6 12 0"/>'
            '<rect class="ic-a" x="15" y="21" width="10" height="2" rx="1"/><path d="M15 27h10"/></svg>',
    # 냉난방 — 에어컨
    "temp": _SVG_OPEN + '<rect x="5" y="8" width="30" height="12" rx="4"/>'
            '<rect class="ic-a" x="9" y="16" width="22" height="2" rx="1"/>'
            '<path d="M12 25c2 2 2 4 0 6M20 25c2 2 2 4 0 6M28 25c2 2 2 4 0 6"/></svg>',
    # 손님·귀가 — 현관문
    "guest": _SVG_OPEN + '<rect x="11" y="5" width="18" height="30" rx="2"/><path d="M15 11h10v6H15z"/>'
             '<circle class="ic-a" cx="25" cy="21" r="1.6"/><path d="M6 35h28"/></svg>',
    # 예산 — 지갑
    "budget": _SVG_OPEN + '<rect x="5" y="10" width="30" height="21" rx="4"/><path d="M5 16h30"/>'
              '<rect class="ic-a" x="24" y="19" width="11" height="7" rx="2"/>'
              '<circle class="ic-dot" cx="28.5" cy="22.5" r="1.2"/></svg>',
    # 빨래·쓰레기 — 세탁기
    "chores": _SVG_OPEN + '<rect x="8" y="5" width="24" height="30" rx="4"/><circle cx="20" cy="22" r="7"/>'
              '<path class="ic-a" d="M14.5 22.5h11a5.5 5.5 0 0 1-11 0z"/><path d="M12 10h4"/>'
              '<circle class="ic-dot" cx="27" cy="10" r="1.2"/></svg>',
}


# ---------------------------------------------------------------- v16.3 10초 갈등 판결소
COURT_CASE_DEFS = [
    {"id": "food", "label": "야식 배달", "area": "food", "cat": "services-food", "ruleIdx": 1,
     "actions": {"win": "오늘 야식 배달은 {o}가 참아요 · 다음 야식 배달비는 반씩 50% 부담해요.",
                 "lose": "오늘 야식 배달은 {c}가 참고 · 냄새 강한 메뉴는 공용 테이블에서 먹어요."}},
    {"id": "clean", "label": "세제·청소 분담", "area": "clean", "cat": "products-home-cleaning", "ruleIdx": 2,
     "actions": {"win": "오늘 설거지는 {o} 담당 · 공용 세제는 다음 회차 {c}가 구매해요.",
                 "lose": "오늘 설거지는 {c} 담당 · 공용 세제는 다음 회차 {o}가 구매해요."}},
    {"id": "sleep", "label": "수면 소음·조명", "area": "sleep", "cat": "products-health-sleep", "ruleIdx": 1,
     "actions": {"win": "오늘 밤 스탠드·이어폰은 {o}가 지켜요 · 내일 아침 알람은 {c}가 먼저 끄고 깨워요.",
                 "lose": "오늘 밤은 {c}가 수면안대 · {o}는 12시 이후 스탠드만 켜요."}},
    {"id": "temp", "label": "냉난방 온도", "area": "temp", "cat": "products-home-air", "ruleIdx": 1,
     "actions": {"win": "오늘 냉난방은 23°C 고정 · 바람 방향은 {o}가 맞춰요.",
                 "lose": "오늘은 23°C 기준 · {c}가 담요를 하나 더 챙기고 환기는 함께 해요."}},
    {"id": "money", "label": "배달비·생활비 정산", "area": "budget", "cat": None, "support": "services-food", "ruleIdx": 2,
     "actions": {"win": "이번 주 배달비는 {o}가 60% 부담 · 다음 주 영수증은 {c}가 기록해요.",
                 "lose": "이번 주 배달비는 {c}가 60% 부담 · 다음 주부터 영수증 사진으로 반반 정산해요."}},
    {"id": "space", "label": "공용 공간·물건", "area": "guest", "cat": "software-entertainment-videostreaming", "ruleIdx": 0,
     "actions": {"win": "오늘 공용 책상은 {o}가 10분 치워요 · 공용 물건은 쓰고 제자리에 돌려놔요.",
                 "lose": "오늘 공용 공간 정리는 {c}가 10분 먼저 · 손님 초대는 24시간 전에 말해요."}},
]


def _leader_seq(cat: dict) -> list[tuple[str, str]]:
    seq: list[tuple[str, str]] = []
    for w in cat["history_weeks"]:
        leader = None
        for b in cat["brands"]:
            for h in b.get("history") or []:
                if h["week_start"] == w and h["rank"] == 1:
                    leader = b
        if leader and (not seq or seq[-1][1] != leader["name"]):
            seq.append((w, leader["name"]))
    return seq


def _leader_text(cat: dict) -> str:
    seq = _leader_seq(cat)
    if len(seq) == 1:
        return f"5주 내내 1위 {seq[0][1]}"
    return "5주 1위 변동: " + " → ".join(f"{name}({w[5:]})" for w, name in seq)


def compute_court(snapshot: dict, content: dict, risk: dict) -> dict:
    """6 conflict cases with real GenRank evidence, computed from data/snapshot.json."""
    cats = {c["key"]: c for c in snapshot["categories"]}
    areas = {a["id"]: a for a in content["areas"]}
    n_surf = risk["n_surfaces"]
    week = snapshot["week_start"]
    out_cases = []
    for d in COURT_CASE_DEFS:
        area = areas[d["area"]]
        rw = risk["by_area"][d["area"]]
        case = {"id": d["id"], "label": d["label"], "area": d["area"], "areaNav": area["nav"],
                "areaTitle": area["title"], "measured": bool(rw.get("measured")), "r": rw["r"], "w": rw["w"],
                "rule": area["rules"][d["ruleIdx"]], "actions": d["actions"], "week": week, "nSurf": n_surf}
        cat_key = d.get("cat")
        if cat_key and cat_key in cats:
            cat = cats[cat_key]
            rc = risk["by_category"][cat_key]
            b1, b2 = cat["brands"][0], cat["brands"][1]
            ratio = b1["score"] / b2["score"]
            solo = next((b for b in cat["brands"] if rc["coverage"].get(b["rank"]) == 1), None)
            facts = [
                f"화면 분열 {rc['split']:.1f} · 4주 변동 {rc['vol']:.1f} · 단독 언급 {rc['solo']:.1f} → r {rc['r']:.1f} · w {rc['w']:.3f} ({cat['name']} · {week} · 6개 화면 × {rc['trials_per_surface']}회)",
                f"1위 {b1['name']} {b1['score']:.1f} ÷ 2위 {b2['name']} {b2['score']:.1f} = {ratio:.2f}배",
                _leader_text(cat) + (f" · 한 화면만 말한 브랜드: {solo['name']} ({solo['rank']}위, 1/{n_surf} 화면)" if solo
                                     else f" · 1위 화면 커버리지 {rc['coverage'].get(1, 0)}/{n_surf}"),
            ]
            case.update({"catKey": cat_key, "catName": cat["name"], "catUrl": cat["gr_url"],
                         "split": rc["split"], "vol": rc["vol"], "solo": rc["solo"], "r": rc["r"], "w": rc["w"],
                         "trials": rc["trials_per_surface"], "movedMean": rc["moved_mean"],
                         "top1Name": b1["name"], "top1Score": round(b1["score"], 1),
                         "top2Name": b2["name"], "top2Score": round(b2["score"], 1),
                         "ratio": round(ratio, 2), "ratioText": f"{ratio:.2f}배",
                         "leaderText": _leader_text(cat),
                         "soloName": solo["name"] if solo else None, "soloRank": solo["rank"] if solo else None,
                         "cov1": rc["coverage"].get(1, 0), "facts": facts})
        else:
            sup_key = d["support"]
            sup = cats[sup_key]
            s_rc = risk["by_category"][sup_key]
            s1, s2 = sup["brands"][0], sup["brands"][1]
            sratio = s1["score"] / s2["score"]
            facts = [
                f"연결된 실측 카테고리 없음 → 6개 카테고리 평균 r {risk['avg_r']:.1f} · w {rw['w']:.3f} (= 0.5 + {risk['avg_r']:.1f}/100)",
                f"배달비가 걸린 음식 배달: 화면 분열 {s_rc['split']:.1f} · 4주 변동 {s_rc['vol']:.1f} · 단독 언급 {s_rc['solo']:.1f} → r {s_rc['r']:.1f} · w {s_rc['w']:.3f}",
                f"1위 {s1['name']} {s1['score']:.1f} ÷ 2위 {s2['name']} {s2['score']:.1f} = {sratio:.2f}배 · {_leader_text(sup)}",
            ]
            case.update({"catKey": sup_key, "catName": f"{sup['name']} (배달비 참고)", "catUrl": sup["gr_url"],
                         "split": None, "vol": None, "solo": None, "r": rw["r"], "w": rw["w"],
                         "trials": s_rc["trials_per_surface"], "movedMean": s_rc["moved_mean"],
                         "top1Name": s1["name"], "top1Score": round(s1["score"], 1),
                         "top2Name": s2["name"], "top2Score": round(s2["score"], 1),
                         "ratio": round(sratio, 2), "ratioText": f"{sratio:.2f}배",
                         "leaderText": _leader_text(sup), "soloName": None, "soloRank": None,
                         "cov1": s_rc["coverage"].get(1, 0), "facts": facts,
                         "supportCatKey": sup_key, "supportCatName": sup["name"]})
        out_cases.append(case)
    return {"week": week, "avgR": risk["avg_r"], "avgW": risk["avg_w"], "nSurf": n_surf,
            "situations": [
                {"id": "before", "label": "합의 전", "desc": "규칙이 아직 없어요"},
                {"id": "violated", "label": "이미 합의 위반", "desc": "지난번에 어겼어요"},
                {"id": "second", "label": "이번 주 두 번째", "desc": "같은 일이 반복돼요"}],
            "sides": [{"id": "A", "label": "나(A)"}, {"id": "B", "label": "룸메(B)"}],
            "cases": out_cases}


def court_verdict(court: dict, case_id: str, side: str, situation: str) -> dict:
    """Mirror of src/app.js courtVerdict()."""
    c = next(x for x in court["cases"] if x["id"] == case_id)
    claimant = "나(A)" if side == "A" else "룸메(B)"
    other = "룸메(B)" if side == "A" else "나(A)"
    r = c["r"]
    w = c["w"]
    band = "높음" if r >= 15 else ("중간" if r >= 5 else "낮음")
    if situation == "violated":
        yielder = other
        wins = True
        headline = f"{claimant} 손을 들어요 — 이미 합의를 어긴 쪽({other})이 오늘 양보해요."
        note = f"위반 1회를 장부에 남기고, 실측 r {r:.1f}·w {w:.3f} 영역의 규칙 문장을 다시 적어요."
        key = "win"
    elif situation == "second":
        yielder = other
        wins = True
        headline = f"이번 주 두 번째 반복 — {other}가 오늘 양보하고 규칙을 숫자로 다시 못 박아요."
        note = f"실측 r {r:.1f}·w {w:.3f} 기준으로 다음 행동을 고정해요."
        key = "win"
    elif band == "높음":
        yielder = other
        wins = True
        headline = f"{claimant} 손을 들어요 — 실측 위험 높음(r {r:.1f})이라 오늘 양보는 {other} 몫이에요."
        note = f"높은 실측 위험(r {r:.1f} · w {w:.3f})은 한 번 양보로 끝내지 말고 다음 회차는 반대로 못 박아요."
        key = "win"
    elif band == "중간":
        yielder = claimant
        wins = False
        headline = f"반씩 — 오늘은 {claimant}가 먼저 접고, 다음 회차에 {other}가 같은 만큼 양보해요."
        note = f"실측 위험 중간(r {r:.1f} · w {w:.3f}) — 한쪽만 참지 않게 회차를 나눠요."
        key = "lose"
    else:
        yielder = claimant
        wins = False
        headline = f"실측 위험이 낮은 영역(r {r:.1f}) — 싸움으로 키우지 말고 오늘은 {claimant}가 한 번 접어요."
        note = f"낮은 실측 위험(w {w:.3f}) — 새 규칙을 만들기보다 말 한 번으로 정리해요."
        key = "lose"
    action = c["actions"][key].replace("{c}", claimant).replace("{o}", other)
    next_person = claimant if wins else other
    return {"caseId": c["id"], "side": side, "situation": situation, "claimant": claimant, "other": other,
            "yielder": yielder, "nextPerson": next_person, "wins": wins, "band": band, "r": r, "w": w,
            "headline": headline, "note": note, "action": action, "nextKey": key,
            "decision": f"오늘 양보 · {yielder} / 다음 회차 · {next_person}"}


def _fx_text_w(text: str, fs: float = 9.5) -> float:
    """Rough SVG text width (Hangul = 1em, space 0.3em, middle dot 0.45em, ASCII 0.56em)."""
    w = 0.0
    for ch in text:
        if ch == " ":
            w += fs * 0.30
        elif ch == "·":
            w += fs * 0.45
        elif ord(ch) < 128:
            w += fs * 0.56
        else:
            w += fs
    return w


def fx_label_tag(fx_id: str, cx: float, baseline: float, text: str, on: bool = False,
                 hit: bool = False) -> str:
    """v16.4 — fx labels are paper tags (opaque rect + 1px border) collected in a top
    .fx-tag-layer that is painted AFTER every fx shape group, so no dashed wave/fan/ray can
    cross a tag. v16.6 — only a tag whose fx reaches 침대 1 carries .is-hit (danger red)."""
    w = round(_fx_text_w(text) + 8.0, 1)
    x = round(cx - w / 2, 1)
    y = round(baseline - 10.4, 1)
    return (f'<g class="fx-tag{" is-on" if on else ""}{" is-hit" if hit else ""}" data-fx-tag="{fx_id}">'
            f'<rect x="{x}" y="{y}" width="{w}" height="14" />'
            f'<text class="fx-label" x="{cx}" y="{baseline}" text-anchor="middle">{esc(text)}</text></g>')


def plan_fx_layer(on_fx=None, hit_fx=None) -> str:
    """v16.4 — six intrusion effect shape groups + a top tag layer.
    Paint order inside the plan: zone shapes → fx shape groups → fx tag paper pills → plan labels → tape.
    v16.6 — .is-hit is set ONLY on an active fx whose intrusion reaches 침대 1 (hits); it is the only red."""
    on = set(on_fx or [])
    hit = set(hit_fx or [])

    def cls(i: str) -> str:
        if i in on and i in hit:
            return "fx is-on is-hit"
        return "fx is-on" if i in on else "fx"

    shapes = f'''<defs><clipPath id="fx-room-clip"><rect x="24" y="24" width="392" height="282"/></clipPath></defs>
<g class="fx-layer" aria-hidden="true">
<g class="{cls("chicken")}" data-fx="chicken">
  <rect class="fx-box" x="362" y="229" width="34" height="18"/>
  <line class="fx-line" x1="362" y1="233" x2="396" y2="233"/>
  <text class="fx-ink" x="379" y="243" text-anchor="middle">치킨</text>
  <path class="fx-smell" d="M328 226 Q300 234 282 214 T240 190 T198 174 T156 162 T114 152"/>
  <path class="fx-smell" d="M328 234 Q300 242 282 222 T240 198 T198 182 T156 170 T114 160"/>
  <path class="fx-smell" d="M326 242 Q298 250 280 230 T238 206 T196 190 T154 178 T112 168"/>
</g>
<g class="{cls("vacuum")}" data-fx="vacuum">
  <circle class="fx-wave" cx="196" cy="166" r="16"/>
  <circle class="fx-wave" cx="196" cy="166" r="30"/>
  <circle class="fx-wave" cx="196" cy="166" r="44"/>
  <circle class="fx-wave" cx="196" cy="166" r="58"/>
  <circle class="fx-wave" cx="196" cy="166" r="72"/>
  <circle class="fx-wave" cx="196" cy="166" r="86"/>
  <circle class="fx-wave" cx="196" cy="166" r="100"/>
  <rect class="fx-box" x="184" y="158" width="24" height="13"/>
  <line class="fx-line" x1="208" y1="164" x2="226" y2="148"/>
</g>
<g class="{cls("stand")}" data-fx="stand">
  <path class="fx-light" d="M332 152 L60 88 L60 208 Z"/>
  <line class="fx-ray" x1="330" y1="152" x2="70" y2="118"/>
  <line class="fx-ray" x1="330" y1="152" x2="70" y2="178"/>
  <circle class="fx-lamp" cx="330" cy="152" r="6"/>
</g>
<g class="{cls("friends")}" data-fx="friends">
  <g class="fx-person"><circle cx="170" cy="166" r="6"/><path d="M158 186 q12 -14 24 0"/></g>
  <g class="fx-person"><circle cx="216" cy="160" r="6"/><path d="M204 180 q12 -14 24 0"/></g>
  <g class="fx-person"><circle cx="262" cy="168" r="6"/><path d="M250 188 q12 -14 24 0"/></g>
  <path class="fx-wave" d="M 284 162 q 10 8 0 16 M 292 156 q 14 14 0 28 M 300 150 q 18 20 0 40"/>
  <path class="fx-wave" d="M 148 162 q -8 9 0 18 M 140 156 q -12 15 0 30"/>
</g>
<g class="{cls("ramyeon")}" data-fx="ramyeon">
  <ellipse class="fx-box" cx="278" cy="150" rx="15" ry="6"/>
  <path class="fx-smell" d="M 268 142 q 4 -7 0 -13 q -4 -6 0 -11"/>
  <path class="fx-smell" d="M 278 140 q 4 -7 0 -13 q -4 -6 0 -11"/>
  <path class="fx-smell" d="M 288 142 q 4 -7 0 -13 q -4 -6 0 -11"/>
  <circle class="fx-wave" cx="278" cy="146" r="24"/>
  <circle class="fx-wave" cx="278" cy="146" r="40"/>
  <circle class="fx-wave" cx="278" cy="146" r="54"/>
  <path class="fx-vent" d="M 112 34 H 192 M 120 41 l 6 -7 M 136 41 l 6 -7 M 152 41 l 6 -7 M 168 41 l 6 -7 M 184 41 l 6 -7"/>
</g>
<g class="{cls("video")}" data-fx="video">
  <g clip-path="url(#fx-room-clip)">
    <path class="fx-wave" d="M298.8 199.8 A55 55 0 0 1 298.8 100.2"/>
    <path class="fx-wave" d="M281.9 236.1 A95 95 0 0 1 281.9 63.9"/>
    <path class="fx-wave" d="M264.9 272.4 A135 135 0 0 1 264.9 27.6"/>
    <path class="fx-wave" d="M248.0 308.6 A175 175 0 0 1 248.0 -8.6"/>
    <path class="fx-wave" d="M231.1 344.9 A215 215 0 0 1 231.1 -44.9"/>
  </g>
  <rect class="fx-box" x="344" y="148" width="32" height="14"/>
</g>
</g>'''
    tags = f'''<g class="fx-tag-layer" aria-hidden="true">
{fx_label_tag("chicken", 236, 150, "냄새 물결", "chicken" in on, "chicken" in hit)}
{fx_label_tag("vacuum", 196, 191, "청소기", "vacuum" in on, "vacuum" in hit)}
{fx_label_tag("stand", 292, 123, "스탠드 불빛", "stand" in on, "stand" in hit)}
{fx_label_tag("friends", 288, 170, "친구 3명", "friends" in on, "friends" in hit)}
{fx_label_tag("ramyeon", 152, 62, "환기 필요", "ramyeon" in on, "ramyeon" in hit)}
{fx_label_tag("ramyeon", 278, 208, "라면 · 습기", "ramyeon" in on, "ramyeon" in hit)}
{fx_label_tag("video", 360, 289, "영상 소리", "video" in on, "video" in hit)}
</g>'''
    return shapes + "\n" + tags


def plan_tape_layer(tape_text: str = "") -> str:
    """v16.4 — hand-pasted red caution tape on 침대 1 (drawn above the label layer)."""
    return f'''<g class="tape-layer" aria-hidden="true">
<g class="{"fx-tape is-on" if tape_text else "fx-tape"}" data-tape="sleep" id="tape-bed1" transform="rotate(-7 74 156)">
  <rect x="24" y="142" width="100" height="28"/>
  <text id="tape-bed1-text" x="74" y="161" text-anchor="middle">{esc(tape_text or "침대 1 충돌")}</text>
</g>
</g>'''


PLAN_ZONES = '''<path class="plan-wall" d="M100 306 H24 V24 H416 V306 H54"/>
<line class="plan-wall" x1="54" y1="306" x2="54" y2="264"/>
<path class="plan-door" d="M54 264 A42 42 0 0 1 96 306"/>
<g class="zone" data-zone="temp">
  <rect class="zone-bg" x="96" y="24" width="316" height="46"/>
  <rect class="plan-obj" x="112" y="18" width="80" height="10"/>
  <line class="plan-thin" x1="112" y1="23" x2="192" y2="23"/>
  <rect class="plan-obj" x="308" y="30" width="84" height="22"/>
  <path class="plan-thin" d="M318 58 q6 -4 12 0 t12 0 M344 58 q6 -4 12 0 t12 0 M370 58 q6 -4 12 0 t12 0"/>
</g>
<g class="zone" data-zone="sleep">
  <rect class="zone-bg b1" x="30" y="72" width="104" height="126"/>
  <rect class="zone-bg b2" x="306" y="72" width="104" height="126"/>
  <rect class="plan-obj b1" x="34" y="96" width="72" height="96"/>
  <rect class="plan-obj b1" x="38" y="100" width="64" height="22"/>
  <line class="plan-thin" x1="34" y1="130" x2="106" y2="130"/>
  <circle class="plan-obj b1" cx="122" cy="108" r="7"/>
  <line class="plan-thin" x1="114" y1="122" x2="130" y2="122"/>
  <rect class="plan-obj b2" x="334" y="96" width="72" height="96"/>
  <rect class="plan-obj b2" x="338" y="100" width="64" height="22"/>
  <line class="plan-thin" x1="334" y1="130" x2="406" y2="130"/>
  <circle class="plan-obj b2" cx="318" cy="108" r="7"/>
  <line class="plan-thin" x1="310" y1="122" x2="326" y2="122"/>
</g>
<g class="zone" data-zone="budget">
  <rect class="zone-bg" x="170" y="72" width="100" height="60"/>
  <rect class="plan-obj" x="178" y="98" width="84" height="26"/>
  <line class="plan-thin" x1="178" y1="111" x2="262" y2="111"/>
</g>
<g class="zone" data-zone="clean">
  <rect class="zone-bg" x="138" y="134" width="164" height="64"/>
</g>
<g class="zone" data-zone="noise">
  <rect class="zone-bg" x="30" y="204" width="104" height="48"/>
  <rect class="plan-obj" x="38" y="228" width="80" height="18"/>
  <rect class="plan-obj" x="46" y="230" width="14" height="14"/>
  <circle class="plan-thin" cx="53" cy="237" r="4"/>
  <path class="plan-thin" d="M66 232 q5 5 0 10 M71 229 q8 8 0 16"/>
</g>
<g class="zone" data-zone="chores">
  <rect class="zone-bg" x="146" y="204" width="164" height="68"/>
  <rect class="plan-obj" x="168" y="228" width="28" height="20"/>
  <line class="plan-thin" x1="164" y1="228" x2="200" y2="228"/>
  <rect class="plan-obj" x="260" y="228" width="28" height="20"/>
  <line class="plan-thin" x1="261" y1="229" x2="287" y2="247"/>
  <line class="plan-thin" x1="287" y1="229" x2="261" y2="247"/>
</g>
<g class="zone" data-zone="food">
  <rect class="zone-bg" x="322" y="204" width="88" height="68"/>
  <rect class="plan-obj" x="334" y="228" width="64" height="20"/>
  <rect class="plan-obj" x="356" y="214" width="16" height="12"/>
  <path class="plan-thin" d="M359 214 q5 -6 10 0"/>
</g>
<g class="zone" data-zone="guest">
  <rect class="zone-bg" x="30" y="256" width="104" height="46"/>
  <rect class="plan-obj plan-mat" x="44" y="282" width="76" height="14"/>
</g>'''

# (zone id, caption entries [text, cx, baseline, css class], zone tag (text, rect x, y, w, h, text x, y))
PLAN_LABEL_DEFS = [
    ("temp", [("창문", 152, 46, "plan-caption"), ("에어컨", 350, 45, "plan-caption")],
     ("냉난방", 204, 36, 58, 18, 233, 49.5)),
    ("sleep", [("침대 1", 70, 172, "plan-caption"), ("침대 2", 370, 172, "plan-caption")],
     ("수면·조명", 34, 76, 68, 18, 68, 89.5)),
    ("budget", [("공용 선반", 220, 115, "plan-caption")],
     ("예산", 178, 76, 44, 18, 200, 89.5)),
    ("clean", [("공용 바닥", 220, 172, "plan-ghost")],
     ("청소", 142, 137, 44, 18, 164, 150.5)),
    ("noise", [],
     ("소음", 34, 207, 44, 18, 56, 220.5)),
    ("chores", [("쓰레기통", 182, 262, "plan-caption"), ("빨래 바구니", 274, 262, "plan-caption")],
     ("빨래·쓰레기", 150, 207, 80, 18, 190, 220.5)),
    ("food", [("배달 탁자", 366, 262, "plan-caption")],
     ("야식", 326, 207, 44, 18, 348, 220.5)),
    ("guest", [],
     ("손님·귀가", 34, 259, 66, 18, 67, 272.5)),
]


def plan_labels_svg(pill: bool = False, taped: bool = False) -> str:
    """Label layer painted above the fx shapes. With pill=True (hero simulator) every caption
    gets a paper knockout rect underneath, so dashed waves never show through the letters;
    the zone tags already carry their own rect."""
    out = ['<g class="plan-labels" aria-hidden="true">']
    for zid, caps, tag in PLAN_LABEL_DEFS:
        out.append(f'<g class="zone-labels" data-lzone="{zid}">')
        for text, cx, baseline, cls_name in caps:
            # v16.6 — only the 침대 1 caption (.cap-b1) turns red when an active intrusion reaches it
            cap_cls = cls_name + (" cap-b1" if text == "침대 1" else "")
            if pill:
                fs = 10.5 if cls_name == "plan-ghost" else 9.5
                tw = _fx_text_w(text, fs)
                if cls_name == "plan-ghost":
                    tw += 0.18 * fs * max(0, len(text) - 1)
                w = round(tw + 6.0, 1)
                x = round(cx - w / 2, 1)
                extra = " plan-cap-bed1 is-off" if (text == "침대 1" and taped) else (" plan-cap-bed1" if text == "침대 1" else "")
                py = round(baseline - (11.5 if cls_name == "plan-ghost" else 10.0), 1)
                ph = 14.5 if cls_name == "plan-ghost" else 13.2
                out.append(f'<g class="plan-pill{extra}"><rect x="{x}" y="{py}" width="{w}" height="{ph}" />'
                           f'<text class="{cap_cls}" x="{cx}" y="{baseline}" text-anchor="middle">{esc(text)}</text></g>')
            else:
                out.append(f'<text class="{cap_cls}" x="{cx}" y="{baseline}" text-anchor="middle">{esc(text)}</text>')
        tname, rx, ry, rw, rh, tx, ty = tag
        out.append(f'<g class="zone-tag"><rect x="{rx}" y="{ry}" width="{rw}" height="{rh}"/><text x="{tx}" y="{ty}">{esc(tname)}</text></g>')
        out.append('</g>')
    out.append('</g>')
    return "\n".join(out)


KNOCK_DOOR_SVG = '''<svg class="knock-door-svg" viewBox="0 0 120 160" role="img" aria-label="닫힌 방 문 — 똑똑 누르면 열려요">
<title>닫힌 방 문</title>
<rect class="kd-wall" x="4" y="4" width="112" height="152"/>
<path class="kd-glow" d="M100 12 L116 2 L116 158 L100 150 Z"/>
<g class="kd-panel" id="knock-door-panel">
  <rect class="kd-door" x="16" y="10" width="86" height="142"/>
  <rect class="kd-inset" x="26" y="20" width="66" height="52"/>
  <rect class="kd-inset" x="26" y="84" width="66" height="58"/>
  <circle class="kd-knob" cx="92" cy="80" r="4.5"/>
  <rect class="kd-plate" x="34" y="102" width="50" height="16"/>
  <text class="kd-no" x="59" y="113.5" text-anchor="middle">0249호</text>
</g>
</svg>'''


def floor_plan_svg(hot_ids=None, *, with_fx: bool = False, on_fx=None, tape_text: str = "",
                   invaded: bool = False, hit_fx=None) -> str:
    """Hand-drawn SVG floor plan of a two-person room. Paint order (bottom → top):
    zone shapes (.zone, toggled .is-hot by app.js) → fx shape groups → fx tag pills
    → label layer (.plan-labels: captions with paper knockout + zone tags) → red caution tape.
    Labels sit above the dashed fx shapes, so nothing crosses the letters.
    v16.6 — the base plan is achromatic; red (.is-hit / .is-invaded / tape) only where an active
    intrusion reaches 침대 1."""
    zones = PLAN_ZONES
    for zid in (hot_ids or []):
        zones = zones.replace(f'<g class="zone" data-zone="{zid}">', f'<g class="zone is-hot" data-zone="{zid}">')
    if with_fx and invaded:
        zones = zones.replace('<g class="zone is-hot" data-zone="sleep">',
                              '<g class="zone is-hot is-invaded" data-zone="sleep">')
        zones = zones.replace('<g class="zone" data-zone="sleep">',
                              '<g class="zone is-invaded" data-zone="sleep">')
    fx = plan_fx_layer(on_fx=on_fx, hit_fx=hit_fx) if with_fx else ""
    labels = plan_labels_svg(pill=with_fx, taped=bool(tape_text))
    tape = plan_tape_layer(tape_text) if with_fx else ""
    return ('<svg class="plan" viewBox="0 0 440 330" role="img" aria-label="우리 방 평면도 — 침대 1에 닿은 활성 침범 구역만 붉게 표시">'
            '<title>우리 방 평면도</title>'
            + zones + fx + labels + tape + '</svg>')


MINI_PLAN_SVG = '''<svg class="mini-plan-svg" viewBox="0 0 220 150" role="img" aria-label="미니 방 평면도 — 침대 1에 침범이 닿으면 붉게 켜져요">
<title>미니 방 평면도</title>
<rect class="mp-wall" x="6" y="6" width="208" height="138" />
<rect class="mp-zone" x="14" y="40" width="52" height="58" />
<rect class="mp-zone" x="154" y="40" width="52" height="58" />
<rect class="mp-zone" x="76" y="14" width="68" height="24" />
<rect class="mp-zone" x="72" y="66" width="76" height="30" />
<rect class="mp-zone" x="14" y="104" width="52" height="32" />
<rect class="mp-zone" x="72" y="104" width="76" height="32" />
<rect class="mp-zone" x="154" y="104" width="52" height="32" />
<rect class="mp-bed1" x="18" y="48" width="34" height="46" />
<rect class="mp-pillow" x="21" y="51" width="28" height="10" />
<rect class="mp-pillow mp-bed2" x="161" y="51" width="28" height="10" />
<rect class="mp-bed2" x="158" y="48" width="34" height="46" />
<circle class="mp-dot" cx="120" cy="26" r="3" />
<text class="mp-label mp-l1" x="41" y="94" text-anchor="middle">침대 1</text>
<text class="mp-label" x="181" y="94" text-anchor="middle">침대 2</text>
</svg>'''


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
        self.css = (SRC / "styles.css").read_text(encoding="utf-8")
        self.version = "v18.0.1"
        self.risk = compute_risk(snapshot, content)
        self.derived = compute_derived(snapshot, content, self.risk)
        self.findings = compute_findings(snapshot, self.risk)
        self.court = compute_court(snapshot, content, self.risk)
        self.court_cases = {c["id"]: c for c in self.court["cases"]}
        self.intrusions = content.get("intrusions", [])
        self.default_fx = content.get("defaultFx", [])
        self.deck = content.get("deck", [])
        self.bill_cfg = content.get("bill", {})
        self.sources = content.get("sources", [])
        self.next_week = snapshot.get("next_week") or ""
        self.method_next = snapshot.get("methodology_next") or {}
        self.surfaces = self.risk["surfaces"]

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
        # v16.2 — the whole stylesheet is inlined into every page's first HTML <style>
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
<style>
/* 반씩 살기 v18.0.1 1초 스와이프 매칭 + 한 학기 방 규칙 청구서 — 이 페이지의 꾸밈 규칙은 첫 HTML의 <style> 안에 전부 들어 있다.
   종이 #FAF9F6 · 흰 카드 #FFFFFF · 먹 #181816 · 헤어라인 #DDDAD2 · 붉은 도장 #B03A2E · 청록 #1F5C58 · danger #b91c1c
   그림자 0 · 그라데이션 0 · 이모지 0 · 앱 카드 모서리(라운드) 사용 */
{self.css}</style>
{extra}"""

    def header(self, prefix: str, is_home: bool = False) -> str:
        # v18.0.1 — 얇은 앱바(브랜드 + v18.0.1 · 측정 주 칩 + 상태 버튼). 길 안내는 하단 서브 탭(방 침범 · 합의서 · 판결).
        status = (f'<button type="button" class="top-status" id="status-btn" data-action="state-open" '
                  f'aria-controls="state-sheet" aria-expanded="false">상태</button>') if is_home else (
                  f'<a class="top-status" href="{prefix}index.html#state">상태</a>')
        return f"""<a class="skip" href="#main">본문으로 건너뛰기</a>
<header class="topbar" id="topbar">
  <div class="wrap topbar-in">
    <a class="brand" href="{prefix}index.html">반씩 살기</a>
    <span class="top-chip" id="top-chip">{self.version} · {esc(self.week)}</span>
    {status}
  </div>
</header>"""

    TAB_ICONS = {
        "home": '<svg class="tab-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 11.2 12 4.5l8 6.7V20h-5.4v-5.2h-5.2V20H4z"/></svg>',
        "sim": '<svg class="tab-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M4 4h16v16H4z"/><path d="M4 9h16M9 9v11"/><circle cx="16" cy="14.5" r="2.2"/></svg>',
        "agree": '<svg class="tab-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3.5h9l3.5 3.5v13.5H6z"/><path d="M9 12.5l2.2 2.2 4-4.4"/></svg>',
        "bill": '<svg class="tab-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M6 3.5h9l3.5 3.5v13.5H6z"/><path d="M9 12.5l2.2 2.2 4-4.4"/></svg>',
        "court": '<svg class="tab-ic" viewBox="0 0 24 24" aria-hidden="true"><path d="M5 20h14M7 20V9h10v11M4 9h16l-2-4H6z"/><path d="M10.5 13h3"/></svg>',
    }

    def tabbar(self, prefix: str, active: str = "") -> str:
        # v18.0 — 하단 서브 탭 3개: 방 침범 · 합의서 · 판결
        tabs = [("sim", "방 침범", f"{prefix}index.html#simulator"),
                ("bill", "합의서", f"{prefix}index.html#bill"),
                ("court", "판결", f"{prefix}index.html#court")]
        items = "".join(
            f'<a class="tab{" is-active" if key == active else ""}" href="{href}" data-tab="{key}"'
            f'{" aria-current=\"page\"" if key == active else ""}>{self.TAB_ICONS[key]}<span class="tab-label">{label}</span></a>'
            for key, label, href in tabs
        )
        return (f'<nav class="tabbar" id="tabbar" aria-label="서브 탭 — 방 침범 · 합의서 · 판결">'
                f'<div class="tabbar-in">{items}</div></nav>')

    def footer(self, prefix: str) -> str:
        method_url = self.snapshot.get("methodology_url", "https://www.genrank.com/methodology?hl=ko")
        return f"""<footer class="site-foot">
  <div class="wrap foot-in">
    <p class="foot-brand">반씩 살기 — 기숙사·자취 첫 입주 전날 밤, 둘이 3분 만에 쓰는 방 규칙 합의서</p>
    <p class="small">GenRank 실측 데이터: GenRank.com API v2 · 측정 주 {esc(self.week)} (제{esc(self.edition)}주) · 측정 방법 v{esc(self.method)} · <a href="{esc(method_url)}" target="_blank" rel="noopener">방법론</a> · 출처: GenRank.com</p>
    <p class="small">순위와 지수는 GenRank.com이 매주 측정한 값이고, 금액은 사용자가 직접 넣는 참고용 값이에요. 응답은 서버로 보내지 않고 링크에만 담겨요.</p>
    <p class="small"><strong>주간 갱신</strong> 매주 월요일 03:00 KST 자동 실행 중 · <code>scripts/fetch_snapshot.py</code> → <code>scripts/build_site.py</code> → <code>scripts/verify_site.py</code> · GitHub Actions <code>.github/workflows/refresh-data.yml</code>(저장소 사본 <code>scripts/refresh-data.workflow.yml</code>)이 시크릿 <code>GENRANK_API_KEY</code>로 매주 월요일 03:00 KST에 자동 실행돼요 · 기준 측정 주 {esc(self.week)} · 다음 주 {esc(self.next_week)}</p>
    <p class="small"><a href="{prefix}guide/how-it-works.html">사용 안내와 개인정보</a> · <a href="{prefix}guide/trouble.html">안 될 때 화면에 나오는 말</a></p>
  </div>
</footer>"""

    def page(self, *, rel: str, title: str, desc: str, og_rel: str, body: str, prefix: str,
             extra_head: str = "", body_class: str = "", script: str = "") -> str:
        self.pages.append({"rel": rel, "title": title, "desc": desc})
        bc = (body_class + " has-tabbar").strip()
        return f"""<!doctype html>
<html lang="ko">
<head>
{self.head(rel=rel, title=title, desc=desc, og_rel=og_rel, prefix=prefix, extra=extra_head)}
</head>
<body class="{bc}">
{self.header(prefix, is_home=(rel == "index.html"))}
<main id="main">
{body}
</main>
{self.footer(prefix)}
{self.tabbar(prefix, active="" if rel == "index.html" else "")}
{script}
</body>
</html>
"""

    # ---------------------------------------------------------------- home
    def build_home_og(self) -> str:
        return self.og["home"]

    def _risk_line_html(self, area: dict) -> str:
        rc_cat = self.risk["by_area"].get(area["id"], {})
        if not rc_cat:
            return ""
        cat = self.cats.get(rc_cat.get("category")) if rc_cat.get("category") else None
        if cat:
            rcd = self.risk["by_category"][cat["key"]]
            return (f'<p class="risk-line"><span class="risk-tag">실측 위험 가중치</span> '
                    f'<strong>{rc_cat["w"]:.3f}</strong> = 0.5 + {rc_cat["r"]:.1f}/100 '
                    f'<span class="risk-parts">화면 분열 {rcd["split"]:.1f} · 4주 변동 {rcd["vol"]:.1f} · 단독 언급 {rcd["solo"]:.1f} · '
                    f'{esc(cat["name"])} {esc(cat["week_start"])} 측정 · '
                    f'<a href="{esc(cat["gr_url"])}" target="_blank" rel="noopener">GenRank.com 원본 ↗</a></span></p>')
        return (f'<p class="risk-line"><span class="risk-tag">실측 위험 가중치</span> '
                f'<strong>{rc_cat["w"]:.3f}</strong> = 0.5 + {rc_cat["r"]:.1f}/100 '
                f'<span class="risk-parts">연결된 측정 카테고리가 없어 6개 영역 평균 r {self.risk["avg_r"]:.1f}을 써요.</span></p>')

    @staticmethod
    def _linkify(text: str, pairs) -> str:
        """v16.5 — turn the measured number itself into a clickable GenRank.com original link."""
        out = esc(text)
        for needle, url in pairs or []:
            e = esc(needle)
            if not e or e not in out or not url:
                continue
            anchor = (f'<a class="num-src" href="{esc(url)}" target="_blank" rel="noopener" '
                      f'title="GenRank.com 원본">{e} <span aria-hidden="true">↗</span></a>')
            out = out.replace(e, anchor, 1)
        return out

    def _findings_html(self) -> str:
        items = []
        for i, f in enumerate(self.findings, 1):
            links = " · ".join(
                f'<a href="{esc(url)}" target="_blank" rel="noopener">{esc(label)} ↗</a>'
                for label, url in f["links"]
            )
            items.append(
                f'<li class="finding" id="finding-{i}">'
                f'<p class="finding-kicker">{esc(f["kicker"])}</p>'
                f'<h3>{self._linkify(f["title"], f.get("inline"))}</h3>'
                f'<p class="finding-body">{self._linkify(f["body"], f.get("body_inline"))}</p>'
                f'<p class="finding-formula"><span class="formula-tag">계산식</span> {esc(f["formula"])}</p>'
                f'<p class="finding-links">GenRank.com 원본: {links}</p>'
                f'</li>'
            )
        return (f'<section class="block" id="findings"><div class="wrap">'
                f'<h2>GenRank 실측에서 새로 찾은 것 {len(self.findings)}가지</h2>'
                f'<p class="lead">{esc(self.week)} 측정 주를 포함한 4주 답에서 6개 카테고리 48개 브랜드를 전수 계산했습니다. '
                f'숫자와 계산식, GenRank.com 원본 링크를 함께 붙였습니다. 이 값들은 <code>scripts/build_site.py</code>가 '
                f'<code>data/snapshot.json</code>에서 매번 다시 계산합니다.</p>'
                f'<ol class="finding-list">{"".join(items)}</ol>'
                f'<p class="small">출처: GenRank.com API v2 · 측정 주 {esc(self.week)} (제{esc(self.edition)}주) · 측정 방법 v{esc(self.method)} · '
                f'카테고리별 화면 언급 표는 <a href="c/products-health-sleep.html#matrix">카테고리 페이지</a>에 있어요.</p>'
                f'</div></section>')

    def _week_html(self) -> str:
        rows = []
        for cat in self.snapshot["categories"]:
            key = cat["key"]
            rc = self.risk["by_category"][key]
            top = cat["brands"][0]
            prev_rank = top.get("previous_rank")
            if prev_rank == 1:
                move = "1위 유지"
            elif prev_rank is None:
                move = "1위 새 진입"
            else:
                prev_top = next((b for b in cat["brands"] if b.get("previous_rank") == 1), None)
                prev_name = prev_top["name"] if prev_top else "지난주 1위"
                move = f"지난주 {esc(prev_name)} → {esc(top['name'])}"
            rows.append(
                f'<tr><th scope="row"><a href="c/{esc(key)}.html">{esc(cat["name"])}</a></th>'
                f'<td>{esc(top["name"])} <span class="muted">({fmt_score(top["score"])})</span></td>'
                f'<td>{move}</td>'
                f'<td>평균 {rc["moved_mean"]:.1f}계단</td>'
                f'<td><strong>r {rc["r"]:.1f}</strong> <span class="muted">w {rc["w"]:.3f}</span></td>'
                f'<td><a class="src-link" href="{esc(cat["gr_url"])}" target="_blank" rel="noopener">GenRank.com ↗</a></td></tr>'
            )
        meth_next = ""
        if self.method_next:
            eff = str(self.method_next.get("effective_from", ""))
            meth_next = (f' · {esc(eff)}부터 측정 방법 v{esc(str(self.method_next.get("version", "")))}'
                         f'({esc(eff)} 발효)')
        return (f'<section class="block" id="week"><div class="wrap">'
                f'<h2>주간 측정 주 — 이번 주 {esc(self.week)} (제{esc(self.edition)}주) · 다음 주 {esc(self.next_week)}</h2>'
                f'<p class="lead">GenRank.com은 매주 일요일 0시(KST)에 새 측정 주를 시작해 월요일 새벽에 결과를 마칩니다. '
                f'이 페이지는 <strong>{esc(self.week)} 측정 주</strong> 값을 쓰고 있고, 다음 측정 주는 '
                f'<strong>{esc(self.next_week)}</strong>입니다{meth_next}.</p>'
                f'<div class="table-wrap"><table class="rank-table week-table">'
                f'<thead><tr><th>생활 카테고리</th><th>이번 주 1위 (지수)</th><th>지난주 대비</th>'
                f'<th>4주 순위 변동</th><th>실측 위험 가중치</th><th>원본</th></tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div>'
                f'<p class="small">4주 순위 변동 = 이번 주와 4주 전({esc(str(self.snapshot["categories"][0]["history_weeks"][0]))})의 순위 차이를 브랜드마다 20계단 상한으로 평균한 값. '
                f'실측 위험 가중치 r = (화면 분열 + 4주 변동 + 단독 언급) ÷ 3, w = 0.5 + r ÷ 100.</p>'
                f'<p class="small"><strong>주간 갱신(자동 실행 중):</strong> 매주 월요일 03:00 KST(UTC 일요일 18:00)에 GitHub Actions '
                f'<code>.github/workflows/refresh-data.yml</code>(저장소 사본 <code>scripts/refresh-data.workflow.yml</code>)이 '
                f'<code>GENRANK_API_KEY</code> 시크릿으로 '
                f'<code>python3 scripts/fetch_snapshot.py</code> → <code>python3 scripts/build_site.py</code> → '
                f'<code>python3 scripts/verify_site.py</code> 순서로 자동 실행돼요. '
                f'새 측정 주가 있으면 <code>data/snapshot.json</code>과 <code>dist/</code>를 커밋하고, 커밋된 결과는 GitHub Pages(<code>deploy-pages.yml</code>)로 배포합니다. '
                f'기준 측정 주는 <strong>{esc(self.week)}</strong>, 다음 측정 주는 <strong>{esc(self.next_week)}</strong>이며, '
                f'새 측정 주가 나오면 이 표와 싸움 위험 가중치, 1순위 후보가 다시 계산돼요.</p>'
                f'</div></section>')

    def _derived_html(self) -> str:
        d = self.derived
        ex = d["example"]
        c = d["corpus"]
        sleep_url = self.cats["products-health-sleep"]["gr_url"]
        cat_rows = "".join(
            f'<tr><th scope="row"><a href="c/{esc(r["key"])}.html">{esc(r["name"])}</a></th>'
            f'<td>{r["split"]:.1f}</td><td>{r["vol"]:.1f}</td><td>{r["solo"]:.1f}</td>'
            f'<td><strong>{r["r"]:.1f}</strong></td><td><strong>{r["w"]:.3f}</strong></td>'
            f'<td><a class="src-link" href="{esc(r["gr_url"])}" target="_blank" rel="noopener">GenRank.com ↗</a></td></tr>'
            for r in d["rows"]
        )
        preset_rows = []
        for p in d["presets"]:
            diff = p["wei_score"] - p["plain_score"]
            diff_txt = f"{diff:+d}" if diff else "0"
            change = "점수·순위 같음" if p["same"] else esc(", ".join(p["moves"]))
            preset_rows.append(
                f'<tr><th scope="row">{esc(p["name"])}</th>'
                f'<td>{p["plain_score"]}</td><td><strong>{p["wei_score"]}</strong> ({diff_txt})</td>'
                f'<td>{esc(" · ".join(p["plain_top"]))}</td>'
                f'<td><strong>{esc(" · ".join(p["wei_top"]))}</strong></td>'
                f'<td>{change}</td></tr>'
            )
        diff_ex = ex["wei_score"] - ex["plain_score"]
        diff_ex_txt = f"{diff_ex:+d}" if diff_ex else "0"
        # v18.0.2 — the reversal example text follows this week's weights instead of a fixed 2026-12-20 number.
        sleep_idx = next((i for i, a in enumerate(self.areas) if a["id"] == "sleep"), 0)
        d_ex = ex["d"]
        d_sleep = d_ex[sleep_idx] if sleep_idx < len(d_ex) else 0
        other_d = [v for i, v in enumerate(d_ex) if i != sleep_idx]
        d_other_max = max(other_d) if other_d else 0
        sleep_risk = self.risk["by_area"].get("sleep", {})
        w_sleep = sleep_risk.get("w", 0.5)
        sleep_top_w = all(w_sleep >= v["w"] for v in self.risk["by_area"].values())
        sleep_reversed = (ex["plain_order"][0] != ex["wei_order"][0] and ex["wei_order"][0] == sleep_idx
                          and d_sleep < ex["d"][ex["plain_order"][0]])
        rev_all_sleep = c["strict_rev"] > 0 and c["strict_rev"] == c["sleep_up"]
        rev_note = ("모두 수면이 1순위로 올라오는 경우입니다." if rev_all_sleep
                    else (f"그중 수면이 1순위로 올라오는 경우는 {c['sleep_up']:,}조합입니다." if c["strict_rev"] else "1순위가 뒤집히는 조합은 없습니다."))
        ex_head = ((f'실제 예 — 답 차이 {d_sleep} &lt; {d_other_max}인데도 수면이 1순위로 역전 '
                    f'(단순 평균 1순위가 실측 가중에서 바뀌는 답)') if sleep_reversed
                   else '실제 예 — 기준 답과 샘플 답의 단순 평균 vs 실측 가중 비교')
        if sleep_reversed:
            ex_tail = (f'수면은 답 차이 {d_sleep}로 {d_other_max}인 영역들보다 작지만, '
                       f'<a href="{esc(sleep_url)}" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본">수면 용품 GenRank.com 원본 <span aria-hidden="true">↗</span></a>의 '
                       f'실측 가중 w {w_sleep:.3f}가 {"가장 커서" if sleep_top_w else "이 답의 다른 영역보다 커서"} 실측 가중 1순위로 올라옵니다.')
        else:
            ex_tail = (f'이 조합에서는 1순위가 바뀌지 않아요. 수면의 실측 가중 w {w_sleep:.3f} '
                       f'(수면 용품 r {sleep_risk.get("r", 0.0):.1f}).')
        return (
            f'<section class="block" id="derived"><div class="wrap">'
            f'<p class="kicker">교차 파생 지표 · 6개 화면을 가로질러 새로 계산</p>'
            f'<h2>GenRank 개별 페이지에는 없는 생활 갈등 위험지수 r → 합의 가중치 w</h2>'
            f'<p class="lead">GenRank.com의 개별 카테고리 페이지는 카테고리 하나의 주간 순위·지수·질문만 보여 줍니다. '
            f'이 사이트는 그 화면을 그대로 옮기지 않고, 6개 화면({" · ".join(esc(s) for s in self.surfaces)})의 4주 화면별 언급 표'
            f'(matrix)와 5주 순위 추이(history)를 <strong>서로 교차</strong>해 카테고리마다 하나의 숫자로 다시 계산한 뒤, '
            f'4^{d["n_areas"]} = {c["combos"]:,}개 답 조합에 역산해 <strong>단순 평균 1순위가 실측 가중 w에서 뒤집히는 '
            f'{c["strict_rev"]}조합({c["strict_rev_pct"]}%)</strong>을 찾아냅니다. {rev_note}</p>'
            f'<p class="derived-formula"><strong>화면 분열 split</strong> = 1 − (상위 8개 브랜드의 평균 화면 커버리지 ÷ {self.risk["n_surfaces"]}) · '
            f'<strong>4주 변동 vol</strong> = 평균(min(|이번 주 순위 − 4주 전 순위|, 20)) ÷ 20 · '
            f'<strong>단독 언급 solo</strong> = (1개 화면에서만 언급된 상위 8개 브랜드 수) ÷ 8<br>'
            f'<strong>생활 갈등 위험지수 r = (split + vol + solo) ÷ 3 × 100</strong> → '
            f'<strong>합의 가중치 w = 0.5 + r ÷ 100</strong> (0.500 ~ 1.500)</p>'
            f'<p class="derived-example"><strong>{ex_head}</strong><br>'
            f'기준 답 [2,2,2,2,2,2,2,2] vs [{esc(",".join(str(x) for x in ex["answers"]))}] → 답 차이 '
            f'[{esc(", ".join(str(x) for x in ex["d"]))}]. '
            f'단순 평균 <strong>{ex["plain_score"]}점</strong> · 1~3순위 {esc(" · ".join(ex["plain_top"]))} → '
            f'실측 가중 <strong>{ex["wei_score"]}점</strong> ({diff_ex_txt}) · 1~3순위 {esc(" · ".join(ex["wei_top"]))}. '
            f'{ex_tail}</p>'
            f'<p class="small"><strong>전체 답 조합 검산</strong> — 4^{d["n_areas"]} = {c["combos"]:,}개 조합(차이 0인 1개 제외 → {c["n"]:,}개)을 모두 계산하면: '
            f'점수가 달라지는 조합 <strong>{c["score_diff"]:,}개({c["score_diff_pct"]}%)</strong> · '
            f'1순위가 달라지는 조합 <strong>{c["top1_diff"]:,}개({c["top1_diff_pct"]}%)</strong> '
            f'(그중 {c["top1_tie_diff"]:,}개는 단순 평균에서 동률이던 1순위가 실측 w로 갈린 경우) · '
            f'1~3순위 구성이 달라지는 조합 <strong>{c["top3_set_diff"]:,}개({c["top3_set_pct"]}%)</strong> · '
            f'순서까지 달라지는 조합 {c["top3_order_diff"]:,}개({c["top3_order_pct"]}%) · '
            f'단순 평균 1순위의 답 차이가 더 컸는데도 실측 가중에서 1순위가 바뀐 조합 <strong>{c["strict_rev"]:,}개({c["strict_rev_pct"]}%)</strong>.</p>'
            f'<div class="table-wrap"><table class="rank-table derived-table">'
            f'<thead><tr><th>카테고리</th><th>화면 분열</th><th>4주 변동</th><th>단독 언급</th><th>생활 갈등 위험지수 r</th><th>합의 가중치 w</th><th>원본</th></tr></thead>'
            f'<tbody>{cat_rows}</tbody></table></div>'
            f'<h3>가중치 미적용(단순 평균) vs 실측 가중 w — 실제 2인 응답 3쌍</h3>'
            f'<p class="small">기준 답은 첫 화면의 기본 응답 [2,2,2,2,2,2,2,2], 상대는 샘플 룸메 3명입니다. '
            f'가중치 미적용은 모든 w를 1로 두고 같은 식으로 다시 계산한 값이에요.</p>'
            f'<div class="table-wrap"><table class="rank-table derived-table">'
            f'<thead><tr><th>샘플 룸메</th><th>단순 평균 점수</th><th>실측 가중 점수 (차이)</th><th>단순 평균 1~3순위</th><th>실측 가중 1~3순위</th><th>달라진 점</th></tr></thead>'
            f'<tbody>{"".join(preset_rows)}</tbody></table></div>'
            f'<p class="small">GenRank 실측은 가중치 w와 원천 지표(순위·지수·화면별 언급)이며, 시뮬레이터의 거리·방해 시간은 표시용 도면 추정치예요. '
            f'계산 코드: <code>scripts/build_site.py</code>의 <code>compute_risk()</code>·<code>compute_derived()</code>, '
            f'<code>src/app.js</code>의 <code>computePair()</code>·<code>computeSim()</code>.</p>'
            f'</div></section>'
        )

    def _data_html(self) -> str:
        blocks = []
        n_surf = self.risk["n_surfaces"]
        for cat in self.snapshot["categories"]:
            key = cat["key"]
            rc = self.risk["by_category"][key]
            brand_items = []
            for b in cat["brands"]:
                bfile = self.brand_files[(key, b["rank"])]
                cov = rc["coverage"].get(b["rank"], 0)
                brand_items.append(
                    f'<li><span class="bl-rank">{b["rank"]}</span>'
                    f'<a class="bl-name" href="c/{esc(key)}/{q(bfile)}">{esc(b["name"])}</a>'
                    f'<span class="bl-meta">지수 {fmt_score(b["score"])} · 화면 {cov}/{n_surf}곳</span>'
                    f'<a class="src-link" href="{esc(b["gr_url"])}" target="_blank" rel="noopener">GenRank ↗</a></li>'
                )
            qlinks = " · ".join(
                f'<a href="{esc(qq["gr_url"])}" target="_blank" rel="noopener">{esc(qq["text"])}</a>'
                for qq in cat["questions"]
            )
            win = rc["window"] or {}
            blocks.append(
                f'<section class="cat-block" data-cat="{esc(key)}" id="cat-{esc(key)}">'
                f'<h3>{esc(cat["name"])} <a class="src-link cat-src" href="{esc(cat["gr_url"])}" target="_blank" rel="noopener">GenRank.com 카테고리 원본 ↗</a></h3>'
                f'<p class="cat-week">측정 주 <strong>{esc(cat["week_start"])}</strong> (제{esc(self.edition)}주) · 측정 방법 v{esc(str(cat["methodology_version"]))} · '
                f'상위 {len(cat["brands"])}개 / 전체 {cat["ranked_total"]}개 · '
                f'실측 위험 가중치 <strong>r {rc["r"]:.1f}</strong> (화면 분열 {rc["split"]:.1f} · 4주 변동 {rc["vol"]:.1f} · 단독 언급 {rc["solo"]:.1f}) · '
                f'4주 창 {esc(str(win.get("from_week", "")))} ~ {esc(str(win.get("to_week", "")))}</p>'
                f'<ol class="brand-links">{"".join(brand_items)}</ol>'
                f'<p class="q-links">사람들이 묻는 질문: {qlinks}</p>'
                f'</section>'
            )
        return (f'<section class="block" id="data"><div class="wrap">'
                f'<h2>GenRank.com 실측 생활 카테고리 6곳 · 브랜드 48개</h2>'
                f'<p class="lead">GenRank.com API v2에서 {esc(self.week)} 측정 주(제{esc(self.edition)}주) 순위를 그대로 가져왔어요. '
                f'6개 화면({" · ".join(esc(s) for s in self.surfaces)})의 4주 답에서 계산한 <strong>실측 위험 가중치 r</strong>과 함께 봅니다. '
                f'브랜드 이름을 누르면 이 사이트의 브랜드 페이지, 옆의 <code>GenRank ↗</code>를 누르면 GenRank.com 원본 페이지가 열려요.</p>'
                f'<div class="cat-grid">{"".join(blocks)}</div>'
                f'<p class="small">출처: GenRank.com · 측정 방법 v{esc(self.method)} · 지난 측정 주 {esc(str(self.snapshot.get("previous_week") or ""))} · '
                f'각 카테고리 페이지에서 5주 추이와 화면별 언급 표를 볼 수 있어요.</p>'
                f'</div></section>')

    def _trouble_html(self) -> str:
        rows = [
            ("GenRank 실측 응답이 1.2초 넘게 없음",
             "GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요."),
            ("8초 타임아웃 · 인터넷 끊김 · HTTP 오류",
             "GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. "
             "규칙 선택·합의서 PNG·당번 .ics·체크판은 그대로 만들 수 있어요. [다시 불러오기]"),
            ("실측 후보 빈 결과(카테고리에 브랜드 0개)",
             "이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요."),
            ("두 사람의 답이 없을 때(빈 결과)",
             "결과를 만들 답이 없어요. 두 사람의 답이 모두 있어야 결과를 만들 수 있어요. [내 답 고르기 시작] [샘플 룸메로 체험하기]"),
            ("잘못된·빈 공유 링크 (#me=, #b=)",
             "공유 링크를 읽을 수 없어요. 링크가 중간에 잘렸거나 오래된 형식이에요. … [내 답 고르기 시작] [샘플 룸메로 체험하기] [첫 화면으로]"),
            ("알 수 없는 샘플 룸메 (#demo=nope)",
             "샘플 룸메를 찾을 수 없어요. 'nope' 이름의 샘플 룸메가 없어요. … [내 답 고르기 시작] [샘플 룸메로 체험하기] [첫 화면으로]"),
            ("localStorage 체크판 손상",
             "저장된 체크판을 읽을 수 없어 새로 시작할게요. 먼저 3분 합의서를 만들고 [이번 달 체크판에 저장]을 눌러 주세요."),
            ("localStorage 차단(시크릿 모드 등)",
             "이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요."),
            ("localStorage 판결 장부 손상",
             "저장된 판결 장부를 읽을 수 없어 새로 시작할게요. 판결을 내리면 여기에 이번 달 횟수가 쌓여요."),
            ("localStorage 판결 장부 차단",
             "이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요."),
            ("단톡방 문구 복사 실패(클립보드 차단)",
             "복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요."),
            ("localStorage 지난 기록 손상 (v16.7)",
             "지난 방문 기록을 읽을 수 없어 새로 저장할게요. 이번 방문 점수는 그대로 계산돼요."),
        ]
        trs = "".join(f'<tr><td>{esc(a)}</td><td>{esc(b)}</td></tr>' for a, b in rows)
        return (f'<section class="block" id="trouble"><div class="wrap">'
                f'<h2>안 될 때 화면에 나오는 말</h2>'
                f'<p class="lead">빈 결과, 느린 응답, API 실패, 잘못된 링크, 저장소 문제까지 모두 한국어 안내와 복귀 버튼이 있어요. '
                f'표와 코드 위치(파일·라인)는 <a href="guide/trouble.html">안 될 때 안내</a>에 있어요.</p>'
                f'<div class="table-wrap"><table class="rank-table trouble-table">'
                f'<thead><tr><th>일</th><th>화면에 나오는 말</th></tr></thead><tbody>{trs}</tbody></table></div>'
                f'</div></section>')

    # ---------------------------------------------------------------- v16.3 hero simulator + court
    def _chip_buttons_html(self, sim: dict) -> str:
        on = set(sim["active"])
        btns = []
        for ch in self.intrusions:
            act = ch["id"] in on
            btns.append(
                f'<button type="button" class="chip{" is-active" if act else ""}" id="chip-{esc(ch["id"])}" '
                f'data-intrusion="{esc(ch["id"])}" aria-pressed="{"true" if act else "false"}">'
                f'<span class="chip-no">{ch["no"]}</span><span class="chip-label">{esc(ch["label"])}</span></button>'
            )
        return "".join(btns)

    def _hero_clause_html(self, sim: dict) -> str:
        if not sim["clauses"]:
            return ('<p class="small hero-clause-empty" id="hero-clause-empty">침범 칩을 누르면 그 상황에 맞는 추천 합의 조항이 여기에 바로 붙어요.</p>')
        items = []
        for c in sim["clauses"]:
            mult = int(c.get("mult", 1))
            tail = f" ×{mult}" if mult > 1 else ""
            items.append(f'<li><strong>{esc(c["label"])}{tail}</strong> {esc(c["clause"])}</li>')
        return (f'<p class="hero-clause-kicker">추천 합의 조항 <span id="hero-clause-count">{sim["clauseCount"]}개</span></p>'
                f'<ul class="hero-clause-list" id="hero-clause-list">{"".join(items)}</ul>')

    # ---------------------------------------------------------------- v16.4 knock door + 4-direction quick select
    def _knock_html(self) -> str:
        """v17.0 — 큰 실측 숫자 하이라이트 카드(수면 0개 · 위험 r 23.9 · 가중 격상 484조합) 안에 똑똑 방 문과
        6개 카테고리 r 미니 요약을 담는다."""
        sleep = self.cats["products-health-sleep"]
        clean = self.cats["products-home-cleaning"]
        n_surf = self.risk["n_surfaces"]
        sleep_rc = self.risk["by_category"]["products-health-sleep"]
        clean_rc = self.risk["by_category"]["products-home-cleaning"]
        sleep_full = sum(1 for b in sleep["brands"] if sleep_rc["coverage"].get(b["rank"], 0) == n_surf)
        clean_full = sum(1 for b in clean["brands"] if clean_rc["coverage"].get(b["rank"], 0) == n_surf)
        top_cat_key = max(self.risk["by_category"], key=lambda k: self.risk["by_category"][k]["r"])
        top_rc = self.risk["by_category"][top_cat_key]
        is_top = top_cat_key == "products-health-sleep"
        assert sleep_full == 0, "v16.4 knock finding expects 0 sleep brands covered by all surfaces"
        assert is_top, "v16.4 knock finding expects 수면 용품 to carry the highest measured r"
        n_cats = len(self.risk["by_category"])
        rev = self.derived["corpus"]["strict_rev"]
        cat_short = {
            "products-health-sleep": "수면",
            "products-home-cleaning": "세제·청소",
            "services-food": "배달",
            "places-study-cafes": "스터디",
            "software-entertainment-videostreaming": "스트리밍",
            "products-home-air": "냉난방",
        }
        cat_order = sorted(self.snapshot["categories"], key=lambda cc: -self.risk["by_category"][cc["key"]]["r"])
        cat_links = " · ".join(
            f'<a href="{esc(cc["gr_url"])}" target="_blank" rel="noopener" title="{esc(cc["name"])} GenRank.com 원본">'
            f'{esc(cat_short.get(cc["key"], cc["name"]))} <strong>{self.risk["by_category"][cc["key"]]["r"]:.1f}</strong> '
            f'<span aria-hidden="true">↗</span></a>'
            for cc in cat_order
        )
        cats_html = (
            '<p class="knock-cats" id="knock-cats" aria-label="6개 카테고리 실측 위험 r 미니 요약">'
            f'<span class="knock-cats-label">6개 카테고리 실측 위험 r:</span> {cat_links} · '
            '<a href="#data">전체 표</a> · <a href="#start">답 고르기 시작</a></p>'
        )
        sleep_url = sleep["gr_url"]
        method_url = self.snapshot.get("methodology_url", "https://www.genrank.com/methodology?hl=ko")
        combos = self.derived["corpus"]["combos"]
        hook_html = (
            '<p class="derived-hook" id="derived-hook">GenRank.com 원본은 카테고리별 순위뿐 — 이 앱은 6개 화면을 '
            f'<strong>{combos:,}개 답 조합</strong>에 역산해 <strong>{rev}조합</strong>의 1순위를 수면으로 바꿉니다. '
            '<a href="#derived">484조합 검산 표</a></p>'
        )
        return f'''<div class="stat-card" id="hero-numbers">
      <div class="knock" id="knock">
        <div class="knock-door" id="knock-door">
          {KNOCK_DOOR_SVG}
        </div>
        <div class="knock-copy">
          <p class="knock-kicker">똑똑 · GenRank 실측 한 줄</p>
          <p class="knock-finding" id="knock-finding">수면 용품, {n_surf}개 화면 모두가 말한 브랜드 <strong>{sleep_full}개</strong> — 제일 많이 부딪히는 수면(실측 위험 r {top_rc["r"]:.1f}, {n_cats}개 중 1위)이 AI 사각지대 1위</p>
        </div>
        <p class="knock-foot small" id="knock-foot">GenRank.com {esc(self.week)} 측정 주 · 수면 상위 8개 중 {n_surf}개 화면 모두 언급 {sleep_full}개(세제 및 청소용품 {clean_full}개) · 출처: <a href="{esc(sleep_url)}" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본">GenRank.com 원본 <span aria-hidden="true">↗</span></a></p>
      </div>
      <div class="stat-grid" id="home-stats" aria-label="GenRank 실측 숫자 하이라이트">
        <a class="stat stat-link" id="stat-sleep-cover" href="{esc(sleep_url)}" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본" aria-label="수면 용품 GenRank.com 원본 — 6개 화면 모두가 말한 브랜드 0개 (새 창)"><p class="stat-n"><strong>{sleep_full}</strong><span>개</span></p><p class="stat-l">수면 용품 · {n_surf}개 화면 모두가 말한 브랜드</p><span class="stat-arrow" aria-hidden="true">↗</span></a>
        <a class="stat stat-link" id="stat-sleep-r" href="{esc(sleep_url)}" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본" aria-label="수면 용품 GenRank.com 원본 — 실측 위험 r 23.9, 6개 중 1위 (새 창)"><p class="stat-n">r <strong>{top_rc["r"]:.1f}</strong></p><p class="stat-l">수면 용품 실측 위험 · {n_cats}개 중 1위</p><span class="stat-arrow" aria-hidden="true">↗</span></a>
        <a class="stat stat-link" id="stat-rev" href="{esc(method_url)}" target="_blank" rel="noopener" title="GenRank.com 측정 방법론 원본" aria-label="단순 평균 1순위가 실측 가중으로 뒤집힌 484조합 — GenRank.com 측정 방법론 원본 (새 창)"><p class="stat-n"><strong>{rev}</strong><span>조합</span></p><p class="stat-l">실측 가중 w로 1순위가 바뀐 답 조합 (65,535개 중)</p><span class="stat-arrow" aria-hidden="true">↗</span></a>
      </div>
      {hook_html}
      <button type="button" class="btn btn-primary knock-btn" id="knock-btn" aria-controls="hero-demo" aria-expanded="false">똑똑, 방 침범 바로 보기</button>
      {cats_html}
    </div>'''

    def _quickstart_html(self, sim: dict) -> str:
        """v17.0 — 인터랙티브 미니 침범 미리보기/빠른 시작 카드 (홈 첫 화면 ③)."""
        on = set(sim["active"])
        def cls(cid: str) -> str:
            return " is-active" if cid in on else ""
        def pr(cid: str) -> str:
            return "true" if cid in on else "false"
        sleep_url = self.cats["products-health-sleep"]["gr_url"]
        return f'''<div class="quickstart-card card" id="quickstart">
      <div class="qs-head">
        <p class="qs-kicker">10초 미니 침범 미리보기</p>
        <p class="qs-live">지금 <strong id="mini-score">{sim["score"]}</strong> / 100</p>
      </div>
      <div class="qs-body">
        <div class="qs-thumb mini-plan" id="mini-plan">{MINI_PLAN_SVG}</div>
        <div class="qs-side">
          <p class="qs-text">빠른 침범을 누르면 침대 1이 붉게 켜져요.<br>같은 계산 · w <a class="num-src qs-src" id="qs-src" href="{esc(sleep_url)}" target="_blank" rel="noopener" title="수면 용품 GenRank.com 원본">GenRank.com 원본 <span aria-hidden="true">↗</span></a></p>
        </div>
      </div>
      <div class="qs-chips" role="group" aria-label="빠른 침범 토글 3개">
        <button type="button" class="qs-chip{cls("stand")}" data-mini-intrusion="stand" id="mini-stand" aria-pressed="{pr("stand")}" aria-label="새벽 스탠드">스탠드</button>
        <button type="button" class="qs-chip{cls("vacuum")}" data-mini-intrusion="vacuum" id="mini-vacuum" aria-pressed="{pr("vacuum")}" aria-label="주말 아침 청소기">청소기</button>
        <button type="button" class="qs-chip{cls("chicken")}" data-mini-intrusion="chicken" id="mini-chicken" aria-pressed="{pr("chicken")}" aria-label="새벽 2시 치킨">치킨</button>
      </div>
      <div class="hero-actions qs-actions">
        <a class="btn" id="sim-link" href="#simulator">전체 시뮬레이터</a>
        <a class="btn" id="board-btn" href="#board">이번 달 체크판</a>
        <a class="btn" id="court-btn" href="#court">10초 갈등 판결소</a>
      </div>
      <p class="hero-note">로그인 없이, 답은 링크에만 담겨요. 침범 강도는 질문 답처럼 우리 방 기준 입력값이고 가중치 w만 GenRank 실측이에요.</p>
    </div>'''

    def _quick_html(self) -> str:
        choices = self.content.get("quickChoices", [])
        first = self.intrusions[0]
        n = len(self.intrusions)
        btns = {}
        for ch in choices:
            d = ch["dir"]
            btns[d] = (
                f'<button type="button" class="quick-dir quick-{d}" id="quick-{d}" data-quick-choice="{esc(ch["id"])}" '
                f'data-quick-mult="{ch["mult"]}" aria-pressed="false" '
                f'aria-label="{esc(ch["arrow"] + " " + ch["label"] + " — " + ch.get("note", ""))}">'
                f'<span class="qd-arrow" aria-hidden="true">{esc(ch["arrow"])}</span>'
                f'<span class="qd-label">{esc(ch["label"])}</span></button>'
            )
        return f'''<div class="quick" id="quick" aria-label="일상 상황 4방향 빠른 선택">
      <div class="quick-head">
        <p class="quick-kicker">일상 상황 4방향 빠른 선택 · 10초</p>
        <span class="quick-progress" id="quick-progress">상황 1 / {n}</span>
      </div>
      <div class="quick-stage" id="quick-stage">
        {btns.get("up", "")}
        {btns.get("left", "")}
        <div class="quick-card" id="quick-card" tabindex="-1">
          <p class="quick-card-no" id="quick-card-no">상황 1 / {n} · 기본 침범 강도 {first["c"]}</p>
          <p class="quick-card-label" id="quick-card-label">{esc(first["label"])}</p>
          <p class="quick-card-effect" id="quick-card-effect">{esc(first["effect"])}</p>
        </div>
        {btns.get("right", "")}
        {btns.get("down", "")}
      </div>
      <p class="quick-status" id="quick-status" aria-live="polite">아직 고른 상황이 없어요. 위·왼쪽·오른쪽·아래 단추를 누르면 점수·평면도·합의 조항이 바로 바뀌어요.</p>
      <p class="quick-log" id="quick-log">고른 결과: 아직 없음</p>
      <p class="quick-foot"><button type="button" class="link-btn" id="quick-reset" data-quick-reset>4방향 선택 지우기</button><span class="small"> 카드에서 손가락으로 밀어도 돼요(보조).</span></p>
    </div>'''

    def _court_section_html(self) -> str:
        court = self.court
        d = next(x for x in COURT_CASE_DEFS if x["id"] == "food")
        c = self.court_cases["food"]
        v = court_verdict(court, c["id"], "A", "before")
        day = dt.date.today().strftime("%Y%m%d")
        case_btns = "".join(
            f'<button type="button" class="chip court-case{" is-active" if cc["id"] == "food" else ""}" id="court-case-{esc(cc["id"])}" '
            f'data-court-case="{esc(cc["id"])}" aria-pressed="{"true" if cc["id"] == "food" else "false"}">'
            f'<span class="chip-no">{i + 1}</span><span class="chip-label">{esc(cc["label"])}</span></button>'
            for i, cc in enumerate(court["cases"])
        )
        side_btns = "".join(
            f'<button type="button" class="chip court-side{" is-active" if sd["id"] == "A" else ""}" id="court-side-{sd["id"]}" '
            f'data-court-side="{sd["id"]}" aria-pressed="{"true" if sd["id"] == "A" else "false"}">'
            f'<span class="chip-label">{esc(sd["label"])}가 더 양보하기 억울</span></button>'
            for sd in court["sides"]
        )
        sit_btns = "".join(
            f'<button type="button" class="chip court-sit{" is-active" if st["id"] == "before" else ""}" id="court-sit-{st["id"]}" '
            f'data-court-situation="{st["id"]}" aria-pressed="{"true" if st["id"] == "before" else "false"}">'
            f'<span class="chip-label">{esc(st["label"])}</span></button>'
            for st in court["situations"]
        )
        facts = "".join(
            f'<li><span class="ev-tag">실측 {i + 1}</span> {esc(f)}</li>' for i, f in enumerate(c["facts"])
        )
        return f'''<section class="block block-court" id="court">
  <div class="wrap">
    <p class="kicker">10초 갈등 판결소 · GenRank 실측 증거 판결</p>
    <h2>싸울 때마다 10초 만에 여는 방 규칙 판결 영수증</h2>
    <p class="lead">입주 전 3분 합의서를 쓴 뒤에도 룸메와 싸울 때마다·장볼 때마다 다시 여는 곳이에요. 사건 6종 중 하나를 고르고 누가 더 억울한지, 지금 상황을 한 번 누르면 <strong>GenRank.com 실측 수치</strong>를 근거로 판결과 다음 행동을 바로 내리고, 단톡방·인스타 스토리에 그대로 올릴 <strong>판결 영수증 PNG(1080×1350)</strong>를 만들어 드려요.</p>
    <div class="court-grid">
      <div class="court-form">
        <p class="court-step">1 · 갈등 사건 6종</p>
        <div class="court-chips court-cases" role="group" aria-label="갈등 사건 6종">{case_btns}</div>
        <p class="court-step">2 · 누가 더 양보하기 억울한가요?</p>
        <div class="court-chips court-sides" role="group" aria-label="주장 선택">{side_btns}</div>
        <p class="court-step">3 · 지금 상황 한 줄</p>
        <div class="court-chips court-sits" role="group" aria-label="상황 선택">{sit_btns}</div>
        <div class="court-actions">
          <button type="button" class="btn btn-primary" data-action="court-save" id="court-save">판결 확정 · 영수증 PNG 저장</button>
          <button type="button" class="btn btn-quiet" data-action="court-ledger-reset" id="court-ledger-reset">판결 장부 비우기</button>
        </div>
        <p class="save-msg" id="court-msg" role="status" aria-live="polite"></p>
        <div class="next-steps" id="court-next-steps">
          <p class="next-kicker">판결 영수증을 받은 뒤 다음 행동 3단계</p>
          <ol class="next-list">
            <li><strong>판결 영수증 PNG 저장</strong> → 단톡방·스토리에 올려 룸메와 같은 판결을 확인해요.</li>
            <li><strong>이번 달 판결 장부 확인</strong> → 누가 몇 번 양보했는지 자동으로 쌓여요. 다음엔 반대로 양보할 차례를 정해요.</li>
            <li><strong>추천 합의 조항을 방 규칙에 적기</strong> → <a href="#start">3분 합의서</a>의 타협 규칙에 넣고, 1개월 뒤 재점검 .ics로 다시 확인해요.</li>
          </ol>
          <div class="chat-copy-row">
            <button type="button" class="btn btn-primary" data-action="copy-court" id="copy-court-btn">판결 요약 복사</button>
            <button type="button" class="btn btn-quiet" data-action="share-court" id="share-court-btn" data-share-when-supported hidden>공유 시트로 보내기</button>
          </div>
          <p class="copy-msg" id="court-copy-msg" role="status" aria-live="polite"></p>
          <textarea class="chat-fallback" id="court-chat-fallback" readonly hidden aria-label="판결 요약 문구"></textarea>
        </div>
        <div class="court-ledger" id="court-ledger" aria-live="polite">
          <p class="court-ledger-line"><strong>이번 달 판결 장부</strong> · 판결 0건</p>
          <p class="small">판결을 확정하면 이 기기의 브라우저 저장소(localStorage)에만 이번 달 횟수와 누가 몇 번 양보했는지가 쌓여요.</p>
        </div>
      </div>
      <div class="court-out">
        <div class="court-verdict" id="court-verdict" aria-live="polite">
          <p class="court-docno" id="court-docno">문서 번호 · 제 {day}-1호 (오늘 첫 판결)</p>
          <p class="court-kicker">사건 · {esc(c["label"])} · 주장 · 나(A)가 더 양보하기 억울 · 상황 · 합의 전</p>
          <h3 class="court-headline" id="court-headline">{esc(v["headline"])}</h3>
          <p class="court-decision" id="court-decision"><span class="tag tag-teal">판결</span> {esc(v["decision"])}</p>
          <p class="court-note" id="court-note">{esc(v["note"])}</p>
          <p class="court-step">GenRank 실측 근거 · 측정 주 {esc(c["week"])}</p>
          <ul class="court-evidence" id="court-evidence">{facts}</ul>
          <div class="court-next">
            <p class="court-step">다음 행동</p>
            <p class="court-action" id="court-action">{esc(v["action"])}</p>
            <p class="court-clause" id="court-clause"><strong>추천 합의 조항</strong> {esc(c["rule"])}</p>
            <p class="small court-source">출처: <a href="{esc(c["catUrl"])}" target="_blank" rel="noopener">{esc(c["catName"])} · GenRank.com 원본 ↗</a></p>
          </div>
        </div>
        <div class="receipt-preview">
          <p class="court-step">방 규칙 판결 영수증 미리보기 · 1080×1350</p>
          <canvas id="receipt-canvas" width="1080" height="1350" aria-label="방 규칙 판결 영수증 미리보기"></canvas>
          <p class="small">[판결 확정 · 영수증 PNG 저장]을 누르면 절취선·문서 번호·실측 근거·붉은 원형 직인 「판결 확정」이 들어간 영수증을 파일로 받아요.</p>
        </div>
      </div>
    </div>
    <p class="small court-more">사건 6종의 실측 근거와 판결 기준은 <a href="guide/court.html">10초 갈등 판결소 안내</a>에 정리했어요. 판결 장부는 이 기기의 브라우저 저장소에만 남고 서버로 보내지 않아요.</p>
  </div>
</section>

'''

    # ---------------------------------------------------------------- v18.0 스와이프 덱 · 청구서 · 상태 시트 · 브랜드 단독 페이지
    def deck_impact_hours(self, area: dict) -> float:
        """v18.0.1 — 이 규칙이 터졌을 때(선 넘음) 한 학기 누적 손실 시간 (compute_bill 과 같은 식)."""
        rw = self.risk["by_area"][area["id"]]
        cfg = self.bill_cfg["minutes"][area["id"]]
        periods = self.bill_cfg["days"] if cfg["unit"] == "day" else self.bill_cfg["weeks"]
        return cfg["m"] * periods * rw["w"] / 60.0

    def deck_card_top_html(self, area: dict) -> str:
        h = self.deck_impact_hours(area)
        cls = "is-high" if h >= 5.0 else "is-low"
        return (f'<div class="card-top" id="deck-top">'
                f'<span class="card-icon" id="deck-icon" aria-hidden="true">{DECK_ICONS.get(area["id"], "")}</span>'
                f'<span class="card-impact {cls}" id="deck-impact">이 규칙 터지면 학기 +{h:.1f}시간</span></div>')

    def deck_card_html(self, idx: int = 0) -> str:
        card = self.deck[idx]
        area = self.area_by_id[card["area"]]
        rw = self.risk["by_area"][area["id"]]
        cat = self.cats.get(rw.get("category")) if rw.get("category") else None
        src = (f'<a class="card-src" id="deck-src" href="{esc(cat["gr_url"])}" target="_blank" rel="noopener" '
               f'title="{esc(cat["name"])} GenRank.com 원본">GenRank.com 원본 <span aria-hidden="true">↗</span></a>') if cat else ""
        return f'''<div class="swipe-card" id="deck-card" data-idx="{idx}" role="group" aria-label="{idx + 1}번 갈등 카드 — {esc(card["q"])}">
        <span class="swipe-stamp stamp-no" id="stamp-no" aria-hidden="true">선 넘음</span>
        <span class="swipe-stamp stamp-yes" id="stamp-yes" aria-hidden="true">괜찮아</span>
        {self.deck_card_top_html(area)}
        <p class="card-no" id="card-no">{idx + 1} / {len(self.deck)} · {esc(area["nav"])}</p>
        <h1 class="card-q" id="deck-q">{esc(card["q"])}</h1>
        <p class="card-sub" id="deck-sub">{esc(card["sub"])}</p>
        <div class="card-meta">
          <span class="card-w" id="deck-w">GenRank 실측 w {rw["w"]:.3f} · {esc(rw.get("cat_name", "6개 영역 평균"))} r {rw["r"]:.1f}</span>
          {src}
        </div>
        <p class="card-hint" id="deck-hint">카드를 왼쪽으로 밀면 <strong>선 넘음</strong> · 오른쪽으로 밀면 <strong>괜찮아</strong> · 키보드 ← → · 되돌리기 ↺</p>
      </div>'''

    def deck_html(self) -> str:
        n = len(self.deck)
        area = self.area_by_id[self.deck[0]["area"]]
        return f'''<div class="deck" id="deck-view" data-idx="0" data-total="{n}" data-mode="solo">
      <div class="deck-top">
        <div class="deck-progress-row">
          <span class="deck-count" id="deck-count">1 / {n}</span>
          <span class="deck-area" id="deck-area">{esc(area["nav"])} · 내 선 긋기</span>
        </div>
        <span class="deck-bar" id="deck-bar" role="progressbar" aria-valuemin="1" aria-valuemax="{n}" aria-valuenow="1" aria-label="스와이프 진행률"><span id="deck-bar-fill" style="width:{round(100 / n)}%"></span></span>
        <p class="deck-toast" id="deck-react" aria-live="polite">8장을 1초씩 넘기면 한 학기 방 규칙 청구서가 바로 나와요.</p>
      </div>
      <div class="card-stack" id="card-stack">{self.deck_card_html(0)}</div>
      <div class="deck-actions" id="deck-actions" role="group" aria-label="스와이프 선택">
        <button type="button" class="swipe-btn btn-no" id="swipe-no" data-swipe="no" aria-label="선 넘음 — 왼쪽으로 밀기"><span class="sb-mark" aria-hidden="true">✕</span><span class="sb-label">선 넘음</span></button>
        <button type="button" class="swipe-btn btn-undo" id="swipe-undo" data-swipe="undo" aria-label="되돌리기" disabled><span class="sb-mark" aria-hidden="true">↺</span><span class="sb-label">되돌리기</span></button>
        <button type="button" class="swipe-btn btn-yes" id="swipe-yes" data-swipe="yes" aria-label="괜찮아 — 오른쪽으로 밀기"><span class="sb-mark" aria-hidden="true">✓</span><span class="sb-label">괜찮아</span></button>
      </div>
      <p class="deck-gauge" id="deck-gauge" aria-live="polite">선 넘음 <strong id="gauge-count">0</strong>장 · 누적 <strong id="gauge-cards">0</strong> / {n}장 · 학기 손실 <strong id="gauge-hours">0.0</strong>시간 · <strong id="gauge-won">0원</strong></p>
    </div>'''

    def bill_stats_html(self, b: dict) -> str:
        return f'''<div class="bill-stats" id="bill-stats">
        <div class="bill-stat"><p class="bs-n"><span id="bill-sleep-h">{b["sleepHours"]:.1f}</span><small>시간</small></p><p class="bs-l">한 학기 수면·야간 방해 누적 (가정)</p></div>
        <div class="bill-stat"><p class="bs-n"><span id="bill-total-h">{b["totalHours"]:.1f}</span><small>시간</small></p><p class="bs-l">한 학기 총 손실 시간 · 16주 112일 기준</p></div>
        <div class="bill-stat"><p class="bs-n"><span id="bill-won">{b["amount"]:,}</span><small>원</small></p><p class="bs-l">최저임금 {self.bill_cfg["minWageKrw"]:,}원/시간으로 환산 (참고)</p></div>
        <div class="bill-stat"><p class="bs-n"><span id="bill-nights">{b["nightsOver"]}</span><small>박</small></p><p class="bs-l">야간 {self.bill_cfg["nightNoiseDb"]} dB(A) 기준 넘는 밤 (가정)</p></div>
      </div>'''

    def bill_top3_html(self, b: dict) -> str:
        items = []
        for i, it in enumerate(b["top3"]):
            val = f'{it["hazard"]:.1f}' if b["crossedCount"] else f'w {it["w"]:.2f}'
            sub = (f'w {it["w"]:.3f} · {"선 넘음" if it["crossed"] else "예방"} · {it["hours"]:.1f}시간')
            items.append(f'<li><span class="bt-no">{i + 1}위</span><span class="bt-name">{esc(it["nav"])}<span class="bt-sub">{esc(sub)}</span></span><span class="bt-val">{val}</span></li>')
        return f'<ol class="bill-top3" id="bill-top3">{"".join(items)}</ol>'

    def bill_first_brand(self, first: dict | None) -> dict | None:
        if not first or not first.get("category"):
            return None
        cat = self.cats.get(first["category"])
        rc = self.risk["by_category"].get(first["category"], {})
        if not cat:
            return None
        rr = rc.get("recommend_rank") or 1
        for brand in cat["brands"]:
            if brand["rank"] == rr:
                return brand
        return cat["brands"][0] if cat["brands"] else None

    def bill_first_html(self, b: dict) -> str:
        first = b["first"]
        brand = self.bill_first_brand(first)
        if not first:
            return '<p class="bill-first">선 넘음이 없어요.</p>'
        cat = self.cats.get(first.get("category") or "")
        tail = ""
        if cat:
            tail += (f' · GenRank.com {esc(cat["name"])} {esc(cat["week_start"])} 실측 1위 후보 '
                     f'<a href="{esc(cat["gr_url"])}" target="_blank" rel="noopener">{esc(cat["name"])} 원본 ↗</a>')
        if brand:
            tail += f' · {esc(brand["name"])}'
        lead = (f'<strong>{esc(first["nav"])}</strong> — '
                + (f'선 넘음 {b["crossedCount"]}개 중 ' if b["crossedCount"] else '')
                + f'실측 가중 w {first["w"]:.3f}로 가장 먼저 부딪혀요.')
        return f'<p class="bill-first" id="bill-first">{lead}{tail}</p>'

    def sources_table_html(self) -> str:
        rows = "".join(
            f'<tr><th scope="row">{esc(s["org"])}</th><td><a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["title"])} ↗</a></td>'
            f'<td>{esc(s.get("fact", ""))}</td></tr>' for s in self.sources
        )
        return (f'<div class="table-wrap"><table class="source-table" id="source-table">'
                f'<thead><tr><th>기관</th><th>공개 자료</th><th>가져온 기준</th></tr></thead><tbody>{rows}</tbody></table></div>')

    def assume_table_html(self) -> str:
        rows = []
        for a in self.areas:
            cfg = self.bill_cfg["minutes"][a["id"]]
            unit = "1박" if cfg["unit"] == "day" else "1주"
            period = f'{self.bill_cfg["days"]}일' if cfg["unit"] == "day" else f'{self.bill_cfg["weeks"]}주'
            rw = self.risk["by_area"][a["id"]]
            rows.append(f'<tr><th scope="row">{esc(a["nav"])}</th><td>{cfg["m"]}분 / {unit} (가정)</td><td>× {period} × w {rw["w"]:.3f}</td>'
                        f'<td>{cfg["m"] * (self.bill_cfg["days"] if cfg["unit"] == "day" else self.bill_cfg["weeks"]) * rw["w"] / 60:.1f}시간</td></tr>')
        return (f'<div class="table-wrap"><table class="assume-table" id="assume-table">'
                f'<thead><tr><th>영역</th><th>가정한 방해 시간</th><th>계산</th><th>선 넘음일 때 학기 누적</th></tr></thead>'
                f'<tbody>{"".join(rows)}</tbody></table></div>')

    def bill_section_html(self) -> str:
        """정적 #bill 절 — 8장 스와이프 후 나오는 청구서의 설명 · 샘플 · 외부 기준 표 (JS 없이도 읽힘)."""
        sample = compute_bill(self.content, self.risk, [1, 4, 1, 4, 1, 4, 1, 4])
        bc = self.bill_cfg
        pv_stats = self.bill_stats_html(sample).replace('id="bill-', 'id="pv-bill-')
        pv_top3 = self.bill_top3_html(sample).replace('id="bill-', 'id="pv-bill-')
        pv_first = self.bill_first_html(sample).replace('id="bill-', 'id="pv-bill-')
        ded = " · ".join(f'<a href="{esc(s["url"])}" target="_blank" rel="noopener">{esc(s["org"])} ↗</a>' for s in self.sources)
        return f'''<section class="block" id="bill">
  <div class="wrap bill-preview-wrap">
    <p class="kicker">합의서 탭 · 한 학기 방 규칙 청구서</p>
    <h2>8장을 넘기면 한 학기 청구서가 바로 나와요</h2>
    <p class="lead">카드를 1초씩 넘긴 답 8개에 GenRank.com 실측 위험 가중치 w와 공개 기준(학기 {bc["weeks"]}주 = {bc["days"]}일 · 청소년 권장 수면 {bc["recommendedSleepHours"]:g}시간 · 야간 {bc["nightNoiseDb"]} dB(A) · {bc["minWageYear"]}년 최저임금 {bc["minWageKrw"]:,}원)을 곱해 <strong>한 학기 동안 잃는 시간과 금액</strong>을 계산해요. 시간·금액은 가정에 기반한 추정치이며, 결과 화면에도 같은 기준이 표시돼요.</p>
    <div class="bill card" id="bill-preview-card">
      <div class="bill-head"><div><p class="bill-kicker">샘플 청구서 · 내 답 [선 넘음 × 4 · 괜찮아 × 4]</p><h3 class="bill-title">한 학기 방 규칙 청구서</h3><p class="bill-doc">{esc(bc["docNo"])} · {esc(bc["semesterLabel"])} · 측정 주 {esc(self.week)}</p></div><span class="bill-stamp" aria-hidden="true">반씩</span></div>
      {pv_stats}
      <div class="bill-card"><h3>충돌 위험 TOP 3</h3>{pv_top3}</div>
      <div class="bill-card"><h3>합의 1순위</h3>{pv_first}</div>
      <p class="bill-src"><strong>외부 기준 출처</strong> — {ded}<br>
      {esc(bc["assumptionNote"])}</p>
    </div>
    <h3 class="bill-section-title">외부 기준 — 공개 자료에서 가져온 숫자</h3>
    {self.sources_table_html()}
    <h3 class="bill-section-title">가정한 방해 시간 — 이 앱이 정한 추정치</h3>
    {self.assume_table_html()}
    <p class="bill-preview-note">GenRank.com 실측은 영역별 위험 가중치 w(0.5 + r/100)뿐이고, 분 단위 방해 시간과 16주·수면·소음·최저임금 기준은 위 공개 자료와 가정을 함께 표시한 계산이에요. GenRank.com 개별 페이지에는 없는 교차 계산이에요.</p>
    <p class="bill-preview-note">스와이프 8장을 넘기면 같은 계산을 내 답으로 다시 하고, 2인 매칭 링크로 룸메가 같은 8장을 넘기면 <strong>두 사람의 답이 엇갈린 카드만 붉은 카드로 걸러진 비교 뷰</strong>가 바로 나와요.</p>
  </div>
</section>'''

    def state_sheet_html(self) -> str:
        """v18.0 — 빈 결과 / 느린 응답 / API 오류 3가지 상태 UI를 사용자가 상태 버튼으로 직접 눌러 보고 복구할 수 있는 시트."""
        return f'''<div class="state-sheet" id="state-sheet" role="dialog" aria-modal="false" aria-labelledby="state-title" hidden>
  <div class="state-sheet-in">
    <div class="state-head"><h2 id="state-title">상태 · 오류 화면 미리보기</h2><button type="button" class="state-close" id="state-close" data-action="state-close">닫기</button></div>
    <p class="small">버튼을 누르면 실제 화면과 같은 상태 안내가 아래에 뜨고, [다시 불러오기]·[마지막 정상 스냅샷으로 복구]가 바로 동작해요.</p>
    <div class="state-triggers" role="group" aria-label="상태 골라 보기">
      <button type="button" class="state-trigger" id="state-btn-empty" data-state="empty">빈 결과 상태</button>
      <button type="button" class="state-trigger" id="state-btn-slow" data-state="slow">느린 응답 상태</button>
      <button type="button" class="state-trigger" id="state-btn-error" data-state="error">API 오류 상태</button>
    </div>
    <div class="state-live" id="state-live" aria-live="polite">
      <p class="state-live-tag">정상</p>
      <p class="state-live-title" id="state-live-title">지금은 정상 상태예요</p>
      <p class="state-live-msg" id="state-live-msg">GenRank 실측 스냅샷(측정 주 {esc(self.week)})을 정상으로 불러왔어요. 위 버튼으로 빈 결과 · 느린 응답 · API 오류 화면을 직접 확인할 수 있어요.</p>
      <div class="state-live-actions" id="state-live-actions"></div>
    </div>
    <p class="state-note">빈 결과: 결과를 만들 답이나 실측 후보가 없을 때 · 느린 응답: 1.2초 넘게 응답이 없을 때 · API 오류: 8초 초과 타임아웃이나 네트워크 실패. 어느 상태에서도 마지막 정상 스냅샷({esc(self.week)})으로 계산을 이어갈 수 있어요.</p>
  </div>
</div>'''

    def home_body(self) -> str:
        c = self.content
        brand = c["brand"]
        presets = c["presets"]
        hero_preset = next((p for p in presets if p["id"] == "owl"), presets[0])
        sim = compute_sim(c, self.risk, hero_preset["id"], self.default_fx)
        preset_buttons = []
        for p in presets:
            on = p["id"] == hero_preset["id"]
            preset_buttons.append(
                f'<button type="button" class="preset{" is-active" if on else ""}" id="preset-{esc(p["id"])}" '
                f'data-preset="{esc(p["id"])}" aria-pressed="{"true" if on else "false"}">'
                f'<span class="preset-tag">{esc(p["tag"])}</span>'
                f'<span class="preset-name">{esc(p["name"])}</span></button>'
            )
        hero_summary = "".join(sim_summary_li(r, self.cats.get(r["area"].get("category"))) for r in sim["top"])
        hero_risk_parts = []
        for t in sim["top"]:
            t_cat = self.cats.get(t["area"].get("category"))
            t_txt = f"{t['nav']} w {t['w']:.2f}"
            if t_cat:
                hero_risk_parts.append(
                    f'<a class="num-src" href="{esc(t_cat["gr_url"])}" target="_blank" rel="noopener" '
                    f'title="{esc(t_cat["name"])} GenRank.com 원본">{esc(t_txt)} <span aria-hidden="true">↗</span></a>')
            else:
                hero_risk_parts.append(esc(t_txt))
        hero_risk_html = " · ".join(hero_risk_parts)
        plain_names = " · ".join(t["nav"] for t in sim["plain_top"])
        w_names = " · ".join(t["nav"] for t in sim["top"])
        hero_derived = (f'<strong>가중치 미적용(단순 평균)</strong> {sim["plain_score"]}점 · {esc(plain_names)} → '
                        f'<strong>실측 가중 w</strong> {sim["score"]}점 · {esc(w_names)}')
        if [t["id"] for t in sim["plain_top"]] != [t["id"] for t in sim["top"]]:
            moved = [f'{t["nav"]} {i + 1}순위' for i, t in enumerate(sim["top"])
                     if i >= len(sim["plain_top"]) or sim["plain_top"][i]["id"] != t["id"]]
            if moved:
                hero_derived += " — 실측 가중에서 " + esc(", ".join(moved)) + "로 바뀜"
        hero_ids = [r["id"] for r in sim["top"]]
        plan = floor_plan_svg(hero_ids, with_fx=True, on_fx=sim["active"], tape_text=sim["tapeText"],
                              invaded=sim["hitCount"] > 0, hit_fx=[c["id"] for c in sim["hits"]])
        chip_buttons = self._chip_buttons_html(sim)
        hero_clause = self._hero_clause_html(sim)
        numbers_html = self._knock_html()
        quickstart_html = self._quickstart_html(sim)
        quick_html = self._quick_html()
        sit_html = []
        for a_ in self.areas:
            sit_html.append(
                f'<li><a class="sit-link" href="situations/{esc(a_["id"])}.html">'
                f'<span class="sit-name">{esc(a_["title"])}</span>'
                f'<span class="sit-hint">{esc(a_["hint"])}</span></a></li>'
            )
        app_state = {
            "brand": brand,
            "deck": self.deck,
            "bill": self.bill_cfg,
            "sources": self.sources,
            "areas": [
                {k: a[k] for k in ("id", "title", "nav", "question", "hint", "category",
                                   "options", "rules", "budgetDefault", "demoPreset") if k in a}
                | ({"noCategoryNote": a["noCategoryNote"]} if a.get("noCategoryNote") else {})
                for a in self.areas
            ],
            "presets": c["presets"],
            "baseline": c["baseline"],
            "intrusions": c.get("intrusions", []),
            "defaultFx": c.get("defaultFx", []),
            "quickChoices": c.get("quickChoices", []),
            "court": self.court,
            "planSvg": floor_plan_svg(),
            "risk": {
                "by_area": self.risk["by_area"],
                "by_category": {
                    k: {kk: v[kk] for kk in ("split", "vol", "solo", "r", "w", "coverage", "recommend_rank", "solo_rank",
                                             "trials_per_surface", "window", "moved_mean")}
                    | {"name": self.cats[k]["name"], "gr_url": self.cats[k]["gr_url"]}
                    for k, v in self.risk["by_category"].items()
                },
                "avg_r": self.risk["avg_r"], "n_surfaces": self.risk["n_surfaces"], "surfaces": self.risk["surfaces"],
            },
            "meta": {"week": self.week, "edition": self.edition, "methodology": self.method,
                     "previousWeek": self.snapshot.get("previous_week") or "",
                     "nextWeek": self.next_week,
                     "snapshotUrl": "data/snapshot.json", "basePath": self.base_path},
            "derived": {"corpus": self.derived["corpus"], "presets": [
                {"id": p["id"], "plain_score": p["plain_score"], "wei_score": p["wei_score"],
                 "plain_top": p["plain_top"], "wei_top": p["wei_top"]} for p in self.derived["presets"]]},
        }
        inline = json.dumps(app_state, ensure_ascii=False).replace("</", "<\\/")
        return f"""<div id="home-view">
<section class="swipe-app" id="swipe-app" aria-label="1초 스와이프 매칭 — 갈등 카드 8장">
  <div class="wrap swipe-wrap">
    <div id="deck-root">{self.deck_html()}</div>
  </div>
</section>

<div id="home-tail" class="home-tail">
<div class="revisit-wrap wrap"><div class="revisit" id="revisit" aria-live="polite" hidden></div></div>

<section class="block block-sim" id="simulator">
  <div class="wrap">
    <p class="kicker">방 침범 탭 · 10초 방 침범 시뮬레이터</p>
    <h2>방 평면도에 침범을 겹쳐 보세요</h2>
    <p class="hero-line">{esc(brand["oneLiner"])}</p>
    <div class="hero-demo" id="hero-demo" tabindex="-1">
      <p class="kicker hero-demo-kicker">혼자 10초 만에 체험하기 — 10초 방 침범 시뮬레이터 · 생활 침범 칩을 눌러 보세요</p>
      <div class="hero-plan card" id="hero-plan">{plan}</div>
      <div class="hero-readout card" aria-live="polite">
        <p class="hero-score-row"><span class="hero-score" id="hero-score">{sim["score"]}</span><span class="hero-score-den"> / 100</span><span class="hero-band" id="hero-band">{esc(sim["band"])}</span><span class="hero-score-label">싸움 위험 지수</span></p>
        <p class="hero-sim-note" id="hero-sim-note">기본 <strong id="hero-base-score">{sim["base_score"]}</strong> · 침범 <span id="hero-active-count">{len(sim["active"])}</span>개 켬 → <strong id="hero-sim-score">{sim["score"]}</strong> · 침대 1에 닿은 침범 <span id="hero-hit-bed">{sim["hitCount"]}</span>곳</p>
      </div>
      <div class="hero-chips card" id="hero-chips">
        <div class="hero-chips-head">
          <p class="hero-chips-kicker">생활 침범 칩 6개 — 눌러서 침대 1에 닿는지 보세요</p>
          <button type="button" class="link-btn chip-reset" data-intrusion-reset id="chip-reset">모두 끄기</button>
        </div>
        <div class="chip-grid" role="group" aria-label="생활 침범 칩 6개">{chip_buttons}</div>
      </div>
      <div class="hero-presets" role="group" aria-label="샘플 룸메 고르기">{''.join(preset_buttons)}</div>
      <div class="hero-clause card" id="hero-clause">{hero_clause}</div>
      <div class="sim-feed card" id="sim-feed">
        <p class="sim-feed-kicker">충돌 3곳 · 침범 카드 피드</p>
        <ol class="hero-summary" id="hero-summary">{hero_summary}</ol>
        <p class="hero-sense-note" id="hero-sense-note">거리·방해 시간은 표시용 도면 눈금(1칸 = 1cm, 방 안쪽 3.9m × 2.8m 가정)에서 잰 추정치와 가정 예시예요. GenRank 실측은 가중치 w뿐이에요.</p>
        <p class="hero-derived" id="hero-derived-compare" aria-live="polite">{hero_derived}</p>
        <p class="hero-risk-note" id="hero-risk-note">이 샘플의 싸움 위험 1~3순위는 GenRank 실측 위험 가중치로 계산했어요 — {hero_risk_html} · 측정 주 {esc(self.week)}</p>
        <p class="hero-open"><a class="btn btn-primary" id="agree-open" href="#demo={esc(hero_preset["id"])}">이 룸메와 청구서 열기</a></p>
      </div>
      {quick_html}
    </div>
  </div>
</section>

{self.bill_section_html()}

{self._court_section_html()}

<div class="wrap" id="home-cards">
<section class="block" id="numbers">
  <div class="wrap">
    <p class="kicker">GenRank 실측 숫자와 미니 미리보기</p>
    {numbers_html}
    {quickstart_html}
  </div>
</section>

<section class="block" id="how">
  <div class="wrap">
    <h2>1초 스와이프 → 8장이면 청구서</h2>
    <ol class="steps">
      <li><span class="step-no">1</span><div><strong>갈등 카드 8장을 1초씩 넘기기</strong><p>수면·청소·소음·야식·냉난방·손님·예산·당번을 한 장씩 밀어요. 왼쪽은 <strong>✕ 선 넘음</strong>, 오른쪽은 <strong>✓ 괜찮아</strong>. 되돌리기 ↺와 키보드 ← → 도 돼요.</p></div></li>
      <li><span class="step-no">2</span><div><strong>한 학기 방 규칙 청구서가 바로</strong><p>8장을 넘기면 충돌 위험 TOP 3·합의 1순위와 함께, GenRank 실측 w와 공개 기준(학기 16주·권장 수면 8시간·야간 38 dB(A)·최저임금 10,320원)을 결합한 <strong>한 학기 누적 시간·예상 손실 환산</strong>이 바로 나와요.</p></div></li>
      <li><span class="step-no">3</span><div><strong>2인 매칭 링크를 룸메에게 보내기</strong><p>고른 답은 서버가 아니라 링크 안에만 담겨요. 룸메가 같은 8장을 넘기면 <strong>두 사람의 답이 엇갈린 카드만 붉은 카드로 걸러진 매칭 비교 뷰</strong>가 바로 나와요.</p></div></li>
    </ol>
  </div>
</section>

{self._findings_html()}

{self._week_html()}

{self._derived_html()}

{self._data_html()}

<section class="block" id="situations">
  <div class="wrap">
    <h2>어디서 부딪히나요 — 상황별 방 규칙 8가지</h2>
    <p class="lead">각 상황 페이지에서 흔한 갈등과 바로 쓸 수 있는 타협 규칙, GenRank 실측 후보를 볼 수 있어요.</p>
    <ul class="sit-list">{''.join(sit_html)}</ul>
  </div>
</section>

{self._trouble_html()}

<section class="block block-guide">
  <div class="wrap">
    <h2>처음 보셨나요?</h2>
    <p class="lead">링크·합의서·캘린더 파일이 어떻게 만들어지는지, 답이 어디에 저장되는지 <a href="guide/how-it-works.html">사용 안내</a>에서 확인하세요.</p>
  </div>
</section>
</div>
</div>

{self.state_sheet_html()}

<div id="app" class="app" hidden></div>
<script id="bs-state" type="application/json">{inline}</script>
<script src="assets/app.js" defer></script>
"""

    def build_home(self) -> None:
        body = self.home_body()
        title = f"반씩 살기 v18.0.1 — 1초 스와이프 매칭 · 한 학기 방 규칙 청구서 · 갈등 판결소 ({self.week})"
        desc = ("기숙사·자취 첫 입주, 갈등 카드 8장을 1초씩 스와이프하면(왼쪽 선 넘음 · 오른쪽 괜찮아) "
                "GenRank.com 실측 위험 가중치 w와 공개 기준(학기 16주=112일 · 청소년 권장 수면 8시간 · 공동주택 야간 소음 38 dB(A) · 2026년 최저임금 10,320원)을 "
                "결합한 한 학기 방 규칙 청구서가 바로 나와요: 충돌 위험 TOP 3 · 합의 1순위 · 한 학기 수면·야간 방해 누적 시간 · 예상 손실 환산 금액. "
                "2인 매칭 링크로 룸메가 같은 8장을 넘기면 엇갈린 카드만 붉은 카드로 걸러진 비교 뷰가 나오고, 방 침범 도면 시뮬레이터 · 10초 갈등 판결소(판결 영수증 PNG) · "
                "합의서 PNG · 주간 재점검 .ics · 빈 결과/느린 응답/API 오류 상태 화면도 함께 들어 있어요. "
                f"측정 주 {self.week} · 6개 카테고리 48개 브랜드 GenRank.com 원본 링크 포함.")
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
                rc = self.risk["by_category"][cat["key"]]
                cand = []
                for b in cat["brands"][:3]:
                    cand.append(
                        f'<li class="rank-row"><a class="rank-name" href="{prefix}c/{esc(cat["key"])}/{q(self.brand_files[(cat["key"], b["rank"])])}">{esc(b["name"])}</a>'
                        f'<span class="rank-meta">{b["rank"]}위 · 지수 {fmt_score(b["score"])} · {esc(change_short(b))} · 화면 {rc["coverage"].get(b["rank"], 0)}/{self.risk["n_surfaces"]}곳 언급</span>'
                        f'<a class="src-link" href="{esc(b["gr_url"])}" target="_blank" rel="noopener">GenRank.com 원본 ↗</a></li>'
                    )
                data_block = f"""  <section class="data-block" id="genrank">
    <h2>GenRank 실측 — {esc(cat["name"])} (측정 주 {esc(cat["week_start"])})</h2>
    <p>{esc(cat["tagline"])}. 아래는 이번 주 상위 3개 브랜드예요. 실제 가격이 아닌 참고 후보로만 봐 주세요.</p>
    <p class="risk-line"><span class="risk-tag">실측 위험 가중치</span> <strong>r {rc["r"]:.1f}</strong> (화면 분열 {rc["split"]:.1f} · 4주 변동 {rc["vol"]:.1f} · 단독 언급 {rc["solo"]:.1f}) · w {rc["w"]:.3f} = 0.5 + r/100</p>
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
            rc = self.risk["by_category"][key]
            mat = cat.get("matrix") or {}
            mrows = mat.get("rows") or []
            m_surfs = [s.get("name") for s in (mat.get("surfaces") or [])]
            m_head = "".join(f'<th>{esc(sn)}</th>' for sn in m_surfs) + "<th>화면 커버리지</th>"
            m_body = []
            for mr in mrows:
                m_cells = "".join(
                    f'<td>{c["mentions"]} / {c["trials"]}</td>' for c in mr.get("cells", [])
                )
                m_body.append(
                    f'<tr><th scope="row">{mr["rank"]}위 {esc(mr["name"])}</th>{m_cells}'
                    f'<td><strong>{mr["coverage"]} / {self.risk["n_surfaces"]}</strong></td></tr>'
                )
            win = mat.get("window") or {}
            matrix_section = ""
            if mrows:
                rec_name = cat["brands"][rc["recommend_rank"] - 1]["name"]
                matrix_section = f"""    <section id="matrix">
      <h2>6개 화면은 이 브랜드를 몇 번 말했나 — 4주 화면별 언급</h2>
      <p>4주 창 {esc(str(win.get("from_week", "")))} ~ {esc(str(win.get("to_week", "")))} · 화면마다 {rc["trials_per_surface"]}회 측정 · 칸은 <strong>말한 횟수 / 측정 횟수</strong>예요. "화면 커버리지"는 6개 화면 중 언급이 1회 이상인 화면의 수입니다. 출처: GenRank.com API v2 <code>/categories/{esc(key)}/matrix</code>.</p>
      <div class="table-wrap">
      <table class="rank-table matrix-table">
        <thead><tr><th>브랜드</th>{m_head}</tr></thead>
        <tbody>{''.join(m_body)}</tbody>
      </table>
      </div>
      <p class="small">이 표에서 계산한 <strong>실측 위험 가중치 r = {rc["r"]:.1f}</strong> — 화면 분열 {rc["split"]:.1f} · 4주 변동 {rc["vol"]:.1f} · 단독 언급 {rc["solo"]:.1f} · w = 0.5 + r/100 = {rc["w"]:.3f}. 상위 3개 중 화면 커버리지가 가장 높은 <strong>{esc(rec_name)}</strong>을 합의 1순위 후보로 계산해요.</p>
    </section>
"""
            body = f"""<div class="wrap doc">
  <nav class="crumb" aria-label="위치"><a href="../index.html">반씩 살기</a><span>/</span><span>GenRank 실측</span><span>/</span><span>{esc(cat["name"])}</span></nav>
  <article>
    <p class="kicker">GenRank 실측 · 측정 주 {esc(cat["week_start"])} (제{esc(self.edition)}주)</p>
    <h1>{esc(cat["name"])} GenRank 실측 순위</h1>
    <p class="lead">{esc(cat["tagline"])}. GenRank.com API v2가 {esc(cat["week_start"])} 측정 주에 집계한 <strong>{esc(cat["name"])}</strong> 카테고리 상위 {len(cat["brands"])}개 브랜드예요. 전체 {cat["ranked_total"]}개 중 상위권만 추렸어요.</p>
    <p class="small">출처: GenRank.com · 측정 방법 v{esc(str(cat["methodology_version"]))} · 지난 측정 주 {esc(str(cat["previous_week"]))} · <a href="{esc(cat["gr_url"])}" target="_blank" rel="noopener">GenRank.com 카테고리 원본 ↗</a></p>
    <p class="risk-line"><span class="risk-tag">실측 위험 가중치</span> <strong>r {rc["r"]:.1f}</strong> (화면 분열 {rc["split"]:.1f} · 4주 변동 {rc["vol"]:.1f} · 단독 언급 {rc["solo"]:.1f}) · w {rc["w"]:.3f} = 0.5 + r/100 · 이 카테고리가 쓰이는 생활 영역의 싸움 위험 지수를 계산해요.</p>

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

{matrix_section}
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
        rc = self.risk["by_category"][key]
        cov = rc["coverage"].get(b["rank"], 0)
        mrow = next((r for r in (cat.get("matrix") or {}).get("rows", []) if r["rank"] == b["rank"]), None)
        m_surfs = [s.get("name") for s in ((cat.get("matrix") or {}).get("surfaces") or [])]
        m_text = ", ".join(
            f"{sn} {c['mentions']}회" for sn, c in zip(m_surfs, (mrow or {}).get("cells", []))
        ) or "화면별 언급 자료 없음"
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
      <div><dt>화면 언급 (4주)</dt><dd>{cov} / {self.risk["n_surfaces"]}곳</dd></div>
    </dl>
    <p class="small">출처: GenRank.com · <a href="{esc(b["gr_url"])}" target="_blank" rel="noopener">GenRank.com 원본 페이지 보기 ↗</a> · <a href="../{esc(key)}.html">{esc(cat["name"])} 전체 순위</a></p>
    <p class="risk-line"><span class="risk-tag">6개 화면 언급</span> {esc(m_text)} · 화면 커버리지 {cov}/{self.risk["n_surfaces"]} · 이 카테고리의 실측 위험 가중치 r {rc["r"]:.1f} (w {rc["w"]:.3f}) — <a href="../{esc(key)}.html#matrix">화면별 언급 표 보기</a></p>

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

    # ---------------------------------------------------------------- v18.0 /b/{slug}.html 브랜드 단독 정적 페이지 (48장)
    def b_files(self) -> dict:
        """전역에서 겹치지 않는 /b/{slug}.html 파일명을 만든다 (48개 브랜드)."""
        if getattr(self, "_b_files", None):
            return self._b_files
        out: dict = {}
        used: set = set()
        for c in self.snapshot["categories"]:
            for b in c["brands"]:
                base = safe_name(b["slug"]) or f"brand-{b['rank']}"
                if len(base) > 48 or base in used:
                    base = f"{c['key']}-{b['rank']:02d}"
                name = base
                n = 2
                while name in used:
                    name = f"{base}-{n}"
                    n += 1
                used.add(name)
                out[(c["key"], b["rank"])] = name + ".html"
        self._b_files = out
        return out

    def build_brand_standalone(self) -> None:
        """v18.0 — 검색에서 브랜드마다 따로 열리는 단독 주소 /b/{slug}.html (고유 title·description·og:image·GenRank 직링킬)."""
        bfiles = self.b_files()
        n_surf = self.risk["n_surfaces"]
        for cat in self.snapshot["categories"]:
            key = cat["key"]
            rc = self.risk["by_category"][key]
            areas = [a for a in self.areas if a.get("category") == key]
            for b in cat["brands"]:
                bfile = bfiles[(key, b["rank"])]
                rel = f"b/{bfile}"
                prefix = "../"
                og_rel = self.og[f"brand:{key}:{b['rank']}"]
                cov = rc["coverage"].get(b["rank"], 0)
                hist_rows = "".join(
                    f'<tr><th scope="row">{esc(h["week_start"])}</th><td>{h["rank"] if h["rank"] is not None else "-"}</td>'
                    f'<td>{fmt_score(h["score"]) if h["score"] is not None else "-"}</td></tr>'
                    for h in b["history"]
                )
                area_links = "".join(
                    f'<li><a href="{prefix}situations/{esc(a["id"])}.html">{esc(a["title"])} — 상황별 타협 규칙</a></li>'
                    for a in areas
                )
                body = f"""<div class="wrap doc">
  <nav class="crumb" aria-label="위치"><a href="../index.html">반씩 살기</a><span>/</span><a href="../index.html#data">GenRank 실측</a><span>/</span><span>{esc(b["name"])} 단독 페이지</span></nav>
  <article>
    <p class="kicker">GenRank 실측 · {esc(cat["name"])} · 단독 페이지 · 측정 주 {esc(cat["week_start"])}</p>
    <h1>{esc(b["name"])} — GenRank {esc(cat["name"])} {b["rank"]}위</h1>
    <p class="lead"><strong>{esc(b["name"])}</strong>은(는) GenRank.com이 {esc(cat["week_start"])} 측정 주(제{esc(self.edition)}주)에 집계한 <strong>{esc(cat["name"])}</strong> 카테고리 <strong>{b["rank"]}위</strong>(지수 {fmt_score(b["score"])} · {esc(change_long(b))})예요. 이 페이지는 이 브랜드 하나만 따로 여는 단독 주소예요.</p>
    <dl class="facts">
      <div><dt>이번 주 순위</dt><dd>{b["rank"]}위 / 전체 {cat["ranked_total"]}개</dd></div>
      <div><dt>지수</dt><dd>{fmt_score(b["score"])}</dd></div>
      <div><dt>지난주</dt><dd>{esc(change_long(b))}</dd></div>
      <div><dt>화면 언급 (4주)</dt><dd>{cov} / {n_surf}곳</dd></div>
    </dl>
    <p class="b-cta-row"><a class="btn btn-primary" id="b-gr-origin" href="{esc(b["gr_url"])}" target="_blank" rel="noopener">GenRank.com 원본 페이지 열기 ↗</a>
    <a class="btn" href="{prefix}c/{esc(key)}.html">{esc(cat["name"])} 전체 순위</a>
    <a class="btn btn-quiet" href="{prefix}c/{esc(key)}/{q(self.brand_files[(key, b['rank'])])}">상세 페이지 보기</a></p>
    <p class="small">출처: GenRank.com · 원본 주소 목록: <span id="b-gr-url">{esc(b["gr_url"])}</span> · 측정 주 {esc(cat["week_start"])} · 카테고리 GenRank 실측 위협 가중치 r {rc["r"]:.1f} (w {rc["w"]:.3f})</p>
    <section>
      <h2>5주 순위 추이</h2>
      <div class="table-wrap">
      <table class="rank-table"><thead><tr><th>측정 주</th><th>순위</th><th>지수</th></tr></thead><tbody>{hist_rows}</tbody></table>
      </div>
    </section>
    <section>
      <h2>우리 방 갈등 후보로 쓰려면</h2>
      <p>{esc(b["name"])}은(는) GenRank.com {esc(cat["name"])} {b["rank"]}위 상위 브랜드예요. 8장 스와이프 후 한 학기 방 규칙 청구서에서 이 카테고리의 실측 가중치 w {rc["w"]:.3f}가 충돌 위험 TOP 3·합의 1순위 계산에 들어가요.</p>
      <ul class="link-list">{area_links}</ul>
    </section>
    <section class="cta-box">
      <h2>이 브랜드가 나오는 갈등을 1초 스와이프로 확인해 보세요</h2>
      <p>갈등 카드 8장을 왼쪽(선 넘음)·오른쪽(괜찮아)으로 넘기면 한 학기 방 규칙 청구서와 2인 매칭 링크가 바로 나와요.</p>
      <p><a class="btn btn-primary" href="{prefix}index.html#home">1초 스와이프 시작</a> <a class="btn" href="{prefix}index.html#bill">한 학기 청구서 보기</a></p>
    </section>
    <p class="small"><a href="{prefix}c/{esc(key)}.html">{esc(cat["name"])} 카테고리 페이지</a> · <a href="{prefix}index.html#data">6개 카테고리 48개 브랜드</a> · <a href="{prefix}index.html">반씩 살기 첫 화면</a></p>
  </article>
</div>
"""
                title = f"{b['name']} — GenRank {cat['name']} {b['rank']}위 단독 페이지 ({cat['week_start']}) | 반씩 살기 v18.0.1"
                desc = (f"{b['name']}은(는) GenRank.com {cat['week_start']} 측정 주 {cat['name']} 카테고리 {b['rank']}위(지수 {fmt_score(b['score'])} · {change_long(b)}). "
                        f"GenRank.com 원본 페이지 직링킬, 5주 순위 추이, 화면 언급 {cov}/{n_surf}곳, 룸메 갈등 후보 활용법을 담은 단독 페이지예요.")
                out = self.page(rel=rel, title=title, desc=desc, og_rel=og_rel, body=body, prefix=prefix, body_class="page-doc")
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
    <p class="lead">반씩 살기는 기숙사·자취 첫 입주 전날 밤, 룸메 둘이 생활 패턴을 맞추는 방 규칙 합의서를 3분 만에 만드는 웹 도구예요. 로그인도, 서버 저장도 없어요. 입주 후에는 싸울 때마다 여는 <strong>10초 갈등 판결소</strong>가 같은 화면에 있어요.</p>

    <section>
      <h2>0. 첫 화면 10초 방 침범 시뮬레이터</h2>
      <p>텍스트 질문 8개를 풀기 전에, 첫 화면의 방 평면도 SVG에서 생활 침범 칩 6개(새벽 2시 치킨 · 주말 아침 청소기 · 새벽 스탠드 · 친구 3명 외박 · 창문 닫고 라면 · 이어폰 안 낀 영상)를 눌러 보세요. 칩을 켜면 배달 상자와 냄새 물결, 소음 동심원, 조명 부채꼴, 인원 마커, 습기 확산과 환기 경고선, 침대 2에서 침대 1로 가는 음파 호가 평면도 위에 바로 겹쳐요.</p>
      <p>침범이 침대 1에 닿으면 그 구역에 살짝 기울어진 붉은 주의 테이프(조명 충돌 · 소음 충돌 · 냄새 충돌 · 침대 1 충돌 ×N)가 붙고, 싸움 위험 지수 · 충돌 3구역 요약 · 추천 합의 조항이 즉시 바뀌어요. 침범은 8개 영역과 같은 식으로 <strong>침범 강도 c × 실측 위험 가중치 w</strong>를 더하는 추가 갈등 항목이에요. 침범 강도 c(0~100)는 질문 답처럼 우리 방 기준 입력값이고, GenRank 실측은 가중치 w에만 쓰여요.</p>
      <p class="small">계산식: 싸움 위험 지수 = round( (Σ d_i·w_i + Σ c_j·w_j) ÷ (Σ w_i + Σ w_j) ) · 수 6개 칩·샘플 룸메 3종과 함께 동작해요. 요약 아래에는 <strong>가중치 미적용(단순 평균)</strong> 점수와 1~3순위를 나란히 적어, 실측 가중 w가 순위를 어떻게 바꾸는지 바로 보여 줘요.</p>
    </section>

    <section>
      <h2>1. 1초 스와이프 매칭 — 갈등 카드 8장</h2>
      <p>앱을 열면 안내 화면 없이 <strong>갈등 카드 8장</strong>이 바로 뜽니다. 카드를 왼쪽으로 밀면 <strong>✕ 선 넘음</strong>(내 선), 오른쪽으로 밀면 <strong>✓ 괜찮아</strong>로 답해요. 하단 버튼이나 키보드 ← → 로도 넘길 수 있고, ↺ 되돌리기(또는 Backspace · z)로 전 카드로 돌아갈 수 있어요. 카드를 미는 동안 각도 회전과 붉은 「선 넘음」·청록 「괜찮아」 도장이 실시간으로 반응합니다.</p>
      <p>카드 한 장을 넘길 때마다 GenRank 실측 위험 가중치 w와 누적 학기 손실 시간·금액 게이지가 짧게 반응해요. 8장을 다 넘기면 <strong>한 학기 방 규칙 청구서</strong>가 바로 나옵니다: 충돌 위험 TOP 3, 합의 1순위, 학기 누적 시간·예상 손실 환산, 2인 매칭 링크, 합의서·청구서 PNG, 주간 재점검 .ics.</p>
    </section>

    <section>
      <h2>2. 한 학기 청구서 — GenRank 실측 + 공개 기준</h2>
      <p>청구서는 GenRank.com 실측 위험 가중치 w에 공개 자료에서 가져온 외부 기준을 결합해 계산해요: <strong>학기 16주 = 112일</strong>(2027학년도 1학기 개강 3.2~종강 6.21, 인하대 16주차 보강주간), <strong>청소년 권장 수면 8시간</strong>(대한수면학회 14~17세 8~10시간, 질병관리청 13세 이상 최소 8시간), <strong>공동주택 층간소음 야간 38 dB(A)</strong>(국토교통부·환경부 규칙 별표), <strong>2026년 최저임금 10,320원/시간</strong>(고용노동부 고시 제2025-47호).</p>
      <p>영역별 분 단위 방해 시간은 이 앱이 정한 <strong>가정(추정)</strong>이며 결과 화면과 <a href="../index.html#bill">한 학기 청구서 안내</a>에 출처 링크와 함께 그대로 적어 돕니다.</p>
    </section>

    <section>
      <h2>3. 2인 매칭 링크와 엇갈린 카드 비교 뷰</h2>
      <p>청구서의 <strong>2인 매칭 링크</strong>를 복사해 룸메에게 보내면, 룸메가 그 링크를 열고 똑같이 8장을 스와이프해요. 완료 즉시 두 사람의 답이 <strong>엇갈린 카드만 붉은 카드</strong>로 걸러진 매칭 비교 뷰가 나오고, 같은 청구서를 두 사람 기준으로 다시 계산해요. 답은 링크의 # 뒤에만 담기고 서버에 저장되지 않아요.</p>
    </section>

    <section>
      <h2>4. 데이터 상태 — 빈 결과 · 느린 응답 · API 오류</h2>
      <p>상단 <strong>상태</strong> 버튼을 누르면 빈 결과 · 느린 응답 · API 오류 세 가지 상태 화면을 직접 눌러 보고, [다시 불러오기]와 [마지막 정상 스냅샷으로 복구]가 동작하는지 확인할 수 있어요. 실제 불러오기가 1.2초 넘게 걸리면 느린 응답, 8초 타임아웃이나 네트워크 실패면 API 오류 안내가 뜨고, 빌드에 들어 있는 {esc(self.week)} 실측 위험 가중치로 계산을 이어가요.</p>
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
        <li><strong>매주 월요일 아침 반복되는 주간 재점검 리마인더(.ics, RRULE:FREQ=WEEKLY)</strong> 저장</li>
        <li>결과 화면의 <strong>가중치 미적용(단순 평균) vs 실측 가중 w</strong> 비교 — 같은 답에서 두 계산의 점수와 1~3순위가 어떻게 다른지 나란히 보여 줘요</li>
        <li>이번 달 당번·규칙 체크판 (이 기기의 저장소에 저장)</li>
      </ul>
    </section>

    <section>
      <h2>4. 싸울 때마다 여는 10초 갈등 판결소</h2>
      <p>입주 전 3분 합의서를 쓴 뒤에도 룸메와 싸울 때마다·장볼 때마다 다시 여는 곳이에요. 첫 화면의 [10초 갈등 판결소](<code>#court</code>)에서 갈등 사건 6종(야식 배달 · 세제·청소 분담 · 수면 소음·조명 · 냉난방 온도 · 배달비·생활비 정산 · 공용 공간·물건) 중 하나를 고르고, 누가 더 양보하기 억울한지(나(A) vs 룸메(B))와 상황 한 줄(합의 전 · 이미 합의 위반 · 이번 주 두 번째)을 누르면 <strong>GenRank 실측 수치</strong>(화면 분열·4주 변동·단독 언급·r·w·상위 1·2위 격차·5주 1위 변동)를 근거로 판결과 다음 행동이 나와요.</p>
      <ul class="link-list">
        <li><strong>판결 영수증 PNG(1080×1350)</strong> — 찢어진 절취선, 문서 번호(제 YYYYMMDD-N호), 오늘 날짜, 사건·주장·상황, GenRank 실측 근거, 판결, 다음 행동 박스, 추천 합의 조항, 살짝 기울어진 붉은 원형 직인 「판결 확정」. 단톡방·인스타 스토리에 그대로 올릴 수 있어요.</li>
        <li><strong>판결 장부(localStorage, 키 <code>banssik.v16.court</code>)</strong> — 이번 달 판결 횟수와 누가 몇 번 양보했는지가 이 기기에만 쌓여요. 손상된 JSON·저장소 차단 시 한국어 안내가 나와요.</li>
        <li>사건 6종의 실측 근거와 판결 기준은 <a href="court.html">10초 갈등 판결소 안내</a>에 정리했어요.</li>
      </ul>
    </section>

    <section>
      <h2>데이터 구분 — GenRank 실측과 사용자 입력</h2>
      <p><strong>GenRank 실측:</strong> {esc(self.week)} 측정 주(제{esc(self.edition)}주) GenRank.com API v2에서 받은 카테고리 순위·지수·주간 추이·질문 문구예요. 측정 방법 v{esc(self.method)} 기준이며, 6개 카테고리의 상위 8개 브랜드를 보여 드려요. 출처: GenRank.com.</p>
      <p><strong>사용자 입력:</strong> 8개 질문에 대한 두 사람의 답, 타협 규칙 선택, 이름, 반반 분담 예산 금액은 사용자가 직접 넣는 값이에요. 금액은 참고용 기본값일 뿐 실제 가격이 아니에요.</p>
    </section>

    <section id="risk-formula">
      <h2>싸움 위험 지수 — GenRank 실측이 핵심 결과를 만듭니다</h2>
      <p>이 서비스의 핵심 숫자인 <strong>싸움 위험 지수</strong>는 두 사람의 답만으로 계산하지 않습니다. GenRank.com API v2의 4주 화면별 언급 표(<code>/categories/{{key}}/matrix</code>)와 5주 순위 추이(<code>/categories/{{key}}/history</code>)에서 영역마다 <strong>실측 위험 가중치</strong>를 계산해 곱합니다.</p>
      <ol class="link-list">
        <li>화면 분열 = 1 − (상위 8개 브랜드의 평균 화면 커버리지 ÷ 6). 6개 화면이 똑같이 말하는 브랜드일수록 0에 가까워요.</li>
        <li>4주 변동 = 평균(min(|이번 주 순위 − 4주 전 순위|, 20)) ÷ 20.</li>
        <li>단독 언급 = 1개 화면에서만 언급된 상위 8개 브랜드 수 ÷ 8.</li>
        <li>실측 위험 가중치 r = (화면 분열 + 4주 변동 + 단독 언급) ÷ 3 × 100, w = 0.5 + r ÷ 100 (0.500 ~ 1.500).</li>
        <li>싸움 위험 지수 = round( Σ 두 사람 답 차이 dᵢ × wᵢ ÷ Σ wᵢ ). 부딪히는 3곳은 dᵢ × wᵢ 가 큰 순서예요.</li>
      </ol>
      <p>연결된 측정 카테고리가 없는 영역(공용 물건 예산)은 6개 카테고리 평균 r을 씁니다. 카테고리별 r·화면 분열·4주 변동·단독 언급 숫자는 <a href="../index.html#week">첫 화면의 측정 주 표</a>와 <a href="../index.html#derived">교차 파생 지표</a> 절에, 실제 계산 코드는 <code>scripts/build_site.py</code>의 <code>compute_risk()</code>·<code>compute_derived()</code>와 <code>src/app.js</code>의 <code>computePair()</code>에 있어요.</p>
    </section>

    <section>
      <h2>다시 찾아오는 구조 — 주간 재점검과 재방문 비교</h2>
      <p>결과 화면의 다음 행동 영역과 이번 달 체크판에는 <strong>주간 재점검 리마인더 .ics</strong> 버튼이 있어요. 매주 월요일 08:00(KST)에 반복되는 캘린더 일정(<code>RRULE:FREQ=WEEKLY;BYDAY=MO</code>)으로 저장되고, 설명에 합의서 다시 보기 링크가 들어 있어요. 지난번에 본 점수·1순위는 이 기기의 <code>localStorage</code>(<code>banssik.v16.last</code>)에 저장되고, 다음에 첫 화면이나 결과 화면을 열면 지난번 점수 → 지금 점수 (+차이)와 1순위 변화를 한 줄로 보여 줘요.</p>
      <p>GenRank.com 새 측정 주는 월요일 새벽에 완성되고, 이 사이트는 매주 월요일 03:00 KST에 <code>scripts/fetch_snapshot.py</code> → <code>scripts/build_site.py</code> → <code>scripts/verify_site.py</code> 순서로 스냅샷과 사이트를 다시 계산해요. GitHub Actions 워크플로 <code>.github/workflows/refresh-data.yml</code>(저장소 사본 <code>scripts/refresh-data.workflow.yml</code>)이 <code>GENRANK_API_KEY</code> 시크릿으로 매주 월요일 03:00 KST에 자동 실행되고, 새 측정 주가 있으면 <code>data/snapshot.json</code>과 <code>dist/</code>를 커밋해요.</p>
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
      <p class="small">무언가 잘못됐을 때 화면에 나오는 말은 <a href="trouble.html">안 될 때 안내</a>에 모아 두었어요.</p>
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

    # ---------------------------------------------------------------- trouble (안 될 때)
    def build_trouble(self) -> None:
        rel = "guide/trouble.html"
        prefix = "../"
        rows = [
            ("빈 결과",
             "결과를 만들 답이 없어요 / 두 사람의 답이 모두 있어야 결과를 만들 수 있어요.",
             "renderResult() — src/app.js", "#me= 같은 빈 토큰 대신 두 사람 답이 없을 때 이 카드가 떠요. [내 답 고르기 시작] [샘플 룸메로 체험하기] 버튼으로 바로 복귀해요."),
            ("빈 결과 (실측 후보 0개)",
             "이 영역은 이번 주 실측 후보가 없어요. 규칙과 반반 분담 계산만으로 정리해요.",
             "candidatesHtml() — src/app.js", "GenRank 스냅샷의 카테고리에 브랜드가 0개일 때도 규칙 선택·합의서 PNG·.ics·체크판은 그대로 동작해요."),
            ("느린 응답 (1.2초)",
             "GenRank 실측 위험 가중치와 후보를 불러오는 데 시간이 걸리고 있어요. 잠시만 기다려 주세요.",
             "loadSnapshot() — src/app.js", "요청 후 1.2초가 지나도 응답이 없으면 이 문구로 바뀌어요. 그동안에도 규칙 선택은 그대로 돼요."),
            ("API 실패 · 8초 타임아웃",
             "GenRank 실측 후보를 불러오지 못했어요. 응답이 오지 않아요(8초 초과). / 인터넷 연결을 확인해 주세요. 규칙 선택·합의서 PNG·당번 .ics·체크판은 그대로 만들 수 있어요. [다시 불러오기]",
             "loadSnapshot() · dataStatusHtml() — src/app.js", f"AbortController로 8초에 끊어요. 실패한 동안에는 빌드에 들어 있는 {self.week} 측정 값으로 계산하고, [다시 불러오기]로 다시 요청해요."),
            ("잘못된·빈 공유 링크",
             "공유 링크를 읽을 수 없어요. 링크가 중간에 잘렸거나 오래된 형식이에요. 룸메에게 링크를 다시 받거나, 아래에서 새로 시작해 주세요.",
             "route() · decToken() — src/app.js", "#me=, #b= 토큰의 형식(v1. + base64url, 8개 값 1~4)을 확인하고, 어긋나면 [내 답 고르기 시작] [샘플 룸메로 체험하기] [첫 화면으로] 버튼을 보여 줘요."),
            ("알 수 없는 샘플 룸메",
             "샘플 룸메를 찾을 수 없어요. 'nope' 이름의 샘플 룸메가 없어요.",
             "route() — src/app.js", "#demo= 뒤의 이름이 owl·clean·delivery가 아니면 같은 오류 카드로 복귀해요."),
            ("localStorage 체크판 손상",
             "저장된 체크판을 읽을 수 없어 새로 시작할게요. 먼저 3분 합의서를 만들고 [이번 달 체크판에 저장]을 눌러 주세요.",
             "readBoard() · openBoard() — src/app.js", "JSON이 깨졌으면 그 키만 지우고 빈 체크판 안내를 띄워요."),
            ("localStorage 차단",
             "이 브라우저에서는 기기 저장소를 쓸 수 없어요. 합의서 PNG와 .ics 파일은 그대로 저장할 수 있어요.",
             "readBoard() · saveBoard() — src/app.js", "시크릿 모드 등으로 저장소가 막혔으면 경고와 함께 PNG·.ics 저장은 그대로 안내해요."),
            ("화면 그리기 예외",
             "화면을 그리는 중 문제가 생겼어요. 첫 화면으로 돌아가 다시 시도해 주세요.",
             "render() try/catch — src/app.js", "render() 전체가 try/catch로 감싸져 있어 어떤 예외에도 첫 화면 버튼이 있는 카드를 보여 줘요."),
            ("localStorage 판결 장부 손상",
             "저장된 판결 장부를 읽을 수 없어 새로 시작할게요. 판결을 내리면 여기에 이번 달 횟수가 쌓여요.",
             "readCourtLedger() · renderCourt() — src/app.js", "JSON이 깨졌으면 판결 장부 키(banssik.v16.court)만 지우고 빈 장부 안내를 보여 줘요. 영수증 PNG는 그대로 만들 수 있어요."),
            ("localStorage 판결 장부 차단",
             "이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요.",
             "readCourtLedger() · saveCourtVerdict() — src/app.js", "시크릿 모드 등으로 저장소가 막혔으면 경고와 함께 영수증 PNG 저장은 그대로 안내해요."),
            ("클립보드 복사 차단",
             "복사가 안 됐어요. 아래 문구를 길게 눌러 직접 복사해 주세요.",
             "copyChatText() — src/app.js", "navigator.clipboard가 없거나 거부되면 같은 문구를 읽기 전용 입력칸(#chat-fallback / #court-chat-fallback)에 채워 직접 복사할 수 있게 해요."),
            ("localStorage 지난 기록 손상 (v16.7)",
             "지난 방문 기록을 읽을 수 없어 새로 저장할게요. 이번 방문 점수는 그대로 계산돼요.",
             "readLast() — src/app.js", "재방문 비교용 키(banssik.v16.last)의 JSON이 깨졌으면 그 키만 지우고 이 안내를 보여 준 뒤, 이번 방문 기록을 새로 저장해요."),
        ]
        trs = "".join(
            f"<tr><td><strong>{esc(a)}</strong></td><td>{esc(b)}</td><td><code>{esc(c)}</code></td><td>{esc(d)}</td></tr>"
            for a, b, c, d in rows
        )
        body = f"""<div class="wrap doc">
  <nav class="crumb" aria-label="위치"><a href="../index.html">반씩 살기</a><span>/</span><span>안 될 때 안내</span></nav>
  <article>
    <p class="kicker">안 될 때 안내</p>
    <h1>안 될 때 화면에 나오는 말</h1>
    <p class="lead">빈 결과, 느린 응답, API 오류, 잘못된 링크, 기기 저장소 문제까지 — 무엇이 잘못됐는지 한국어로 알려 주고 막다른 화면 없이 돌아올 버튼을 보여 줘요. 아래 표의 모든 상태는 <code>scripts/test_playwright.py</code>가 실제로 만들어 확인합니다.</p>
    <div class="table-wrap">
    <table class="rank-table trouble-table">
      <thead><tr><th>일</th><th>화면에 나오는 말</th><th>코드 위치</th><th>설명</th></tr></thead>
      <tbody>{trs}</tbody>
    </table>
    </div>

    <section>
      <h2>GenRank 실측을 불러오지 못했을 때</h2>
      <p>스냅샷(<code>data/snapshot.json</code>)을 불러오지 못해도 규칙 선택, 합의서 PNG 저장, 청소·쓰레기 당번 .ics, 1개월 뒤 재점검 .ics, 이번 달 체크판은 그대로 만들 수 있어요. 실패 배너 아래 [다시 불러오기]를 누르면 다시 요청해요.</p>
      <p>실측 위험 가중치는 빌드 타임에 <code>scripts/build_site.py</code>가 <code>data/snapshot.json</code>에서 계산해 첫 HTML의 <code>#bs-state</code>에 넣어 두기 때문에, 네트워크가 끊겨도 같은 값으로 계산해요. 불러오기에 성공하면 응답의 <code>risk</code>로 같은 숫자를 다시 확인해요.</p>
    </section>

    <section>
      <h2>코드 스니펫은 README에도 있어요</h2>
      <p>파일·라인 번호와 코드 스니펫은 <a href="https://github.com/ahnhyojune1234/ai-blind-draft">GitHub 저장소</a>의 README “오류 처리 코드 스니펫” 절에 모아 두었어요.</p>
    </section>

    <p class="cta-inline"><a class="btn btn-primary" href="../index.html">첫 화면으로 가기</a> <a class="btn" href="../index.html#demo=owl">샘플 룸메로 체험하기</a></p>
  </article>
</div>
"""
        out = self.page(rel=rel, title="안 될 때 화면에 나오는 말 — 빈 결과·느린 응답·API 오류 안내 | 반씩 살기",
                        desc="반씩 살기에서 빈 결과, 1.2초 느린 응답, 8초 타임아웃·API 실패, 잘못된 공유 링크, localStorage 손상·차단이 생겼을 때 화면에 나오는 한국어 안내와 코드 위치를 정리했어요.",
                        og_rel=self.og["guide"], body=body, prefix=prefix, body_class="page-doc")
        p = DIST / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(out, encoding="utf-8")

    # ---------------------------------------------------------------- court (10초 갈등 판결소 안내)
    def build_court(self) -> None:
        rel = "guide/court.html"
        prefix = "../"
        court = self.court
        ev_rows = []
        for c in court["cases"]:
            if c["measured"]:
                ev = f'<strong>r {c["r"]:.1f}</strong> · w {c["w"]:.3f}'
                detail = f'화면 분열 {c["split"]:.1f} · 4주 변동 {c["vol"]:.1f} · 단독 언급 {c["solo"]:.1f}'
            else:
                ev = f'<strong>평균 r {c["r"]:.1f}</strong> · w {c["w"]:.3f}'
                detail = '연결 측정 카테고리 없음 → 6개 카테고리 평균'
            ev_rows.append(
                f'<tr><th scope="row"><a href="#case-{esc(c["id"])}">{esc(c["label"])}</a></th>'
                f'<td>{esc(c["catName"])}</td><td>{detail}</td><td>{ev}</td>'
                f'<td>1위 {esc(c["top1Name"])} {c["top1Score"]:.1f} ÷ 2위 {esc(c["top2Name"])} {c["top2Score"]:.1f} = {c["ratio"]:.2f}배</td>'
                f'<td>{esc(c["leaderText"])}</td></tr>'
            )
        cards = []
        for i, c in enumerate(court["cases"], 1):
            v = court_verdict(court, c["id"], "A", "before")
            facts = "".join(f'<li><span class="ev-tag">실측 {j}</span> {esc(f)}</li>' for j, f in enumerate(c["facts"], 1))
            cards.append(
                f'<article class="court-case-card" id="case-{esc(c["id"])}">'
                f'<p class="kicker">사건 {i} · {esc(c["label"])}</p>'
                f'<h3>{esc(c["areaTitle"])} — {esc(c["catName"])}</h3>'
                f'<p class="small">측정 주 {esc(c["week"])} · <a href="{esc(c["catUrl"])}" target="_blank" rel="noopener">GenRank.com 카테고리 원본 ↗</a></p>'
                f'<ul class="court-evidence">{facts}</ul>'
                f'<p class="court-decision"><span class="tag tag-teal">합의 전 · 나(A) 기준 예시</span> {esc(v["decision"])}</p>'
                f'<p class="court-headline-small">{esc(v["headline"])}</p>'
                f'<p class="court-action">{esc(v["action"])}</p>'
                f'<p class="court-clause"><strong>추천 합의 조항</strong> {esc(c["rule"])}</p>'
                f'</article>'
            )
        body = f"""<div class="wrap doc">
  <nav class="crumb" aria-label="위치"><a href="../index.html">반씩 살기</a><span>/</span><span>10초 갈등 판결소</span></nav>
  <article>
    <p class="kicker">10초 갈등 판결소 · GenRank 실측 증거 판결</p>
    <h1>싸울 때마다 10초 만에 여는 방 규칙 판결 영수증</h1>
    <p class="lead">반씩 살기는 입주 전날 밤 한 번 쓰고 끝나는 합의서가 아니에요. 룸메와 싸울 때마다, 장볼 때마다 다시 여는 <strong>10초 갈등 판결소</strong>를 3단계로 눌러 판결을 내리고, 단톡방·인스타 스토리에 바로 올릴 판결 영수증 PNG(1080×1350)로 받아요.</p>

    <section>
      <h2>왜 다시 여나요 — 3단계</h2>
      <ol class="steps">
        <li><span class="step-no">1</span><div><strong>갈등 사건 6종 중 하나</strong><p>야식 배달 · 세제·청소 분담 · 수면 소음·조명 · 냉난방 온도 · 배달비·생활비 정산 · 공용 공간·물건.</p></div></li>
        <li><span class="step-no">2</span><div><strong>누가 더 양보하기 억울한지 + 상황 한 줄</strong><p>나(A) vs 룸메(B) 주장을 고르고, 합의 전 / 이미 합의 위반 / 이번 주 두 번째 중 하나를 누릅니다.</p></div></li>
        <li><span class="step-no">3</span><div><strong>실측 증거 판결 · 영수증 PNG</strong><p>GenRank.com 실측 {esc(self.week)} 측정 주의 화면 분열·4주 변동·단독 언급·위험 가중치·1위 2위 격차·5주 1위 변동을 근거로 판결과 다음 행동을 내리고, 판결 영수증 PNG(1080×1350)를 저장합니다.</p></div></li>
      </ol>
      <p class="cta-inline"><a class="btn btn-primary" href="../index.html#court">10초 갈등 판결소 열기</a> <a class="btn" href="../index.html#start">3분 합의서 먼저 쓰기</a></p>
    </section>

    <section>
      <h2>사건 6종 GenRank 실측 근거 표 (측정 주 {esc(self.week)})</h2>
      <div class="table-wrap"><table class="rank-table court-table">
      <thead><tr><th>사건</th><th>GenRank 카테고리</th><th>6개 화면 분열 · 4주 변동 · 단독 언급</th><th>r · w</th><th>1위 ÷ 2위 격차</th><th>5주 1위</th></tr></thead>
      <tbody>{''.join(ev_rows)}</tbody></table></div>
      <p class="small">모든 숫자는 <code>data/snapshot.json</code>(GenRank.com API v2 · 측정 방법 v{esc(self.method)} · 제{esc(self.edition)}주)에서 <code>scripts/build_site.py</code>가 계산합니다. 공용 물건 예산 영역은 연결된 실측 카테고리가 없어 6개 카테고리 평균 r {court['avgR']:.1f} · w {court['avgW']:.3f}를 쓰고, 배달비가 걸린 음식 배달 카테고리는 참고로 함께 인용합니다.</p>
    </section>

    <section>
      <h2>판결 기준 — 실측 위험 r과 상황 3가지</h2>
      <ul class="link-list">
        <li><strong>실측 위험 높음 (r ≥ 15)</strong> — 수면 소음·조명(r 23.9) · 세제·청소 분담(r 16.8): 주장한 쪽 손을 들어요. 오늘 양보는 상대 몫, 다음 회차는 반대로 못 박아요.</li>
        <li><strong>실측 위험 중간 (5 ≤ r &lt; 15)</strong> — 배달비·생활비 정산(r 9.3) · 야식 배달(r 5.3): 반씩. 오늘은 주장한 쪽이 먼저 접고, 다음 회차에 상대가 같은 만큼 양보해요.</li>
        <li><strong>실측 위험 낮음 (r &lt; 5)</strong> — 냉난방 온도(r 4.7) · 공용 공간·물건(r 0.6): 싸움으로 키우지 말고 오늘은 주장한 쪽이 한 번 접어요. 새 규칙보다 말 한 번으로 정리해요.</li>
        <li><strong>이미 합의 위반</strong> — 실측 r과 상관없이 합의를 어긴 쪽이 오늘 양보하고, 위반 1회를 장부에 남겨요.</li>
        <li><strong>이번 주 두 번째</strong> — 같은 일이 반복되면 상대가 오늘 양보하고, 실측 r 기준으로 규칙을 숫자로 다시 못 박아요.</li>
      </ul>
      <p class="small">위험 가중치 w = 0.5 + r/100 (GenRank 실측). 판결 문장과 다음 행동은 6개 사건 × 2명 주장 × 3가지 상황 = 36가지로 모두 달라요.</p>
    </section>

    <section>
      <h2>사건별 실측 근거와 예시 판결</h2>
      <div class="court-card-list">{''.join(cards)}</div>
    </section>

    <section>
      <h2>방 규칙 판결 영수증 PNG (1080×1350)</h2>
      <p>판결을 확정하면 단톡방·인스타 스토리에 그대로 올릴 수 있는 세로형 영수증을 <code>&lt;canvas&gt;</code>로 그려 PNG로 저장해요. 위에서 아래로: 찢어진 절취선 → 문서 번호(제 YYYYMMDD-N호)와 오늘 날짜 → 사건·주장·상황 → GenRank 실측 근거 → 판결과 양보 결정 → 다음 행동 박스 → 추천 합의 조항 → 살짝 기울어진 붉은 원형 직인 「판결 확정」 → 출처(GenRank.com · 측정 주 {esc(self.week)}).</p>
    </section>

    <section>
      <h2>판결 장부 — 이번 달 판결 횟수와 양보 균형</h2>
      <p>판결을 확정할 때마다 이 기기의 브라우저 저장소(<code>localStorage</code>, 키 <code>banssik.v16.court</code>)에 이번 달 판결 횟수와 A·B가 각각 몇 번 양보했는지가 쌓여요. 서버로 보내지 않고, 다음에 다시 열 때 이번 달 판결 N건 · 나(A) 양보 a건 / 룸메(B) 양보 b건으로 보여 줘요.</p>
      <ul class="link-list">
        <li>저장된 장부 JSON이 깨졌으면: 저장된 판결 장부를 읽을 수 없어 새로 시작할게요. 판결을 내리면 여기에 이번 달 횟수가 쌓여요.</li>
        <li>브라우저 저장소가 막혔으면(시크릿 모드 등): 이 브라우저에서는 판결 장부를 저장할 수 없어요. 영수증 PNG는 그대로 저장할 수 있어요.</li>
      </ul>
      <p class="small">같은 오류 안내는 <a href="trouble.html">안 될 때 안내</a>에도 정리되어 있어요.</p>
    </section>

    <section class="cta-box">
      <h2>지금 우리 방 사건으로 10초 판결 받기</h2>
      <p>첫 화면의 히어로에도 [10초 갈등 판결소] 버튼이 있어요. 판결 영수증은 그대로 단톡방에 붙여 보내면 돼요.</p>
      <a class="btn btn-primary" href="../index.html#court">10초 갈등 판결소 열기</a>
      <a class="btn" href="../index.html">첫 화면으로 가기</a>
    </section>
  </article>
</div>
"""
        out = self.page(rel=rel, title="10초 갈등 판결소 — GenRank 실측 증거 판결과 판결 영수증 PNG | 반씩 살기",
                        desc="룸메와 싸울 때마다 10초 만에 여는 갈등 판결소. 사건 6종(야식 배달·세제·청소·수면 소음·조명·냉난방·배달비 정산·공용 공간)을 GenRank.com 실측 수치로 판결하고 절취선·문서 번호·붉은 직인 「판결 확정」이 들어간 판결 영수증 PNG(1080×1350)로 저장해요.",
                        og_rel=self.og["court"], body=body, prefix=prefix, body_class="page-doc")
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
        # snapshot for client fetch (same data + brand page path for candidate links + measured risk weights)
        client_snapshot = json.loads(json.dumps(self.snapshot))
        client_snapshot["week_start"] = self.week
        client_snapshot["previous_week"] = self.snapshot.get("previous_week")
        client_snapshot["next_week"] = self.next_week
        client_snapshot["edition"] = self.edition
        client_snapshot["risk"] = {
            "by_area": self.risk["by_area"],
            "by_category": self.risk["by_category"],
            "avg_r": self.risk["avg_r"],
            "avg_w": self.risk["avg_w"],
            "n_surfaces": self.risk["n_surfaces"],
            "surfaces": self.risk["surfaces"],
        }
        for c in client_snapshot["categories"]:
            rc = self.risk["by_category"][c["key"]]
            for b in c["brands"]:
                b["page"] = f"c/{c['key']}/{quote(self.brand_files[(c['key'], b['rank'])])}"
                b["coverage"] = rc["coverage"].get(b["rank"], 0)
                b["delta4w"] = rc["delta4w"].get(b["rank"], 0)
            c["risk"] = rc
        (DIST / "data").mkdir(parents=True, exist_ok=True)
        (DIST / "data" / "snapshot.json").write_text(
            json.dumps(client_snapshot, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

        # OG images
        self.og = og_images.render_all(self.snapshot, self.content, DIST, self.base_url, self.brand_files)

        self.build_home()
        self.build_situations()
        self.build_categories()
        self.build_brand_standalone()
        self.build_guide()
        self.build_trouble()
        self.build_court()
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
