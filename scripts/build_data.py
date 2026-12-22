#!/usr/bin/env python3
"""GenRank.com API v2 -> data/snapshot.json for 「면접 전날, 3분 실전 훈련」.

- Reads the API key ONLY from the GENRANK_API_KEY environment variable.
- Never prints, logs or writes the key anywhere.
- Polite to the API: 2.2 s between requests (<= 27/min), retries 429/503 with Retry-After.
- Writes raw responses to data/raw/ (git-ignored) so a re-run resumes without new calls.
  Use --refresh to ignore the raw cache and fetch everything again.

Usage:
    export GENRANK_API_KEY="..."   # https://www.genrank.com/api-key
    python3 scripts/build_data.py [--refresh]
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "data" / "raw"
SNAPSHOT_PATH = ROOT / "data" / "snapshot.json"

API_BASE = "https://www.genrank.com/api/v2"
SITE_BASE = "https://www.genrank.com/ko-kr"

MIN_INTERVAL = 2.2          # seconds between calls  -> ~27 req/min (< 30/min dev-track limit)
REQUEST_TIMEOUT = 45        # seconds
MAX_RETRIES = 4
POOL_SIZE = 8               # brands kept per category (top 8 of the weekly ranking)
HAND_SIZE = 5               # cards dealt per round
BUDGET = 6                  # cost budget per round
PICKS = 3                   # cards drafted per round
HISTORY_WEEKS = 5           # 4 prior weeks + current week

THEMES = [
    {"id": "tech", "name": "테크·전공", "blurb": "전자·반도체부터 AI, 자격증 공부까지"},
    {"id": "culture", "name": "게임·콘텐츠", "blurb": "라이브 방송, e스포츠, 게임, 영상"},
    {"id": "food", "name": "외식·카페", "blurb": "치킨·버거부터 카페, 커피, 배달까지"},
    {"id": "travel", "name": "여행·스포츠", "blurb": "항공사, 관광 명소, 헬스장"},
    {"id": "life", "name": "생활·서비스", "blurb": "은행, 통신사, 쇼핑 앱"},
]

# Curated Korean categories (keys verified against GET /categories?language=ko).
CATEGORIES = [
    {"key": "orgs-companies", "theme": "tech",
     "tagline": "AI에게 요즘 기업을 물으면 어디가 먼저 나올까"},
    {"key": "products-electronics-phones", "theme": "tech",
     "tagline": "새 폰을 추천해 달라고 하면 AI가 입에 올리는 모델"},
    {"key": "software-ai-assistants", "theme": "tech",
     "tagline": "AI에게 다른 AI를 추천해 달라고 했을 때의 순서"},
    {"key": "activities-learning", "theme": "tech",
     "tagline": "Python, 전기기능사 — AI가 권하는 공부와 자격증"},
    {"key": "software-entertainment-live", "theme": "culture",
     "tagline": "누가 라이브를 켰을 때 사람들이 어디로 몰릴까"},
    {"key": "content-gaming-esports", "theme": "culture",
     "tagline": "AI가 꼽는 e스포츠 팀 서열"},
    {"key": "content-gaming-mobile", "theme": "culture",
     "tagline": "손안의 게임, AI 추천은 이 순서"},
    {"key": "software-entertainment-videostreaming", "theme": "culture",
     "tagline": "‘뭐 볼까’ 다음에 AI가 말하는 앱"},
    {"key": "services-restaurant-brands", "theme": "food",
     "tagline": "치킨·버거·떡볶이, AI가 추천하는 프랜차이즈"},
    {"key": "places-cafes", "theme": "food",
     "tagline": "동네 카페를 묻는 AI의 대답"},
    {"key": "products-food-coffee", "theme": "food",
     "tagline": "AI가 커피를 추천할 때 먼저 이름을 부르는 곳"},
    {"key": "services-food", "theme": "food",
     "tagline": "야식부터 장 보기까지, 배달 앱 순서"},
    {"key": "services-travel-airlines", "theme": "travel",
     "tagline": "해외 갈 때 AI가 가장 먼저 권하는 항공사"},
    {"key": "places-travel-attractions", "theme": "travel",
     "tagline": "서울 가면 어디 가지? AI가 꼽은 명소"},
    {"key": "services-fitness-gyms", "theme": "travel",
     "tagline": "AI가 추천하는 헬스장"},
    {"key": "services-financial-banks", "theme": "life",
     "tagline": "AI가 말하는 요즘 은행"},
    {"key": "services-telecom-mobile", "theme": "life",
     "tagline": "통신사 추천, AI는 누구를 먼저 부를까"},
    {"key": "software-ecommerce-shopping", "theme": "life",
     "tagline": "어디서 사? AI가 권하는 쇼핑 앱"},
]

# Korean labels for the six measured AI surfaces, matching the public GenRank.com pages.
SURFACE_LABELS = {
    "openai/gpt-6-luna": "ChatGPT",
    "serpapi/naver-ai-overview": "네이버 AI 브리핑",
    "anthropic/claude-haiku-5.5": "Claude",
    "google/gemini-3.5-flash-lite": "Gemini",
    "serpapi/google-ai-overview": "구글 AI 개요",
    "serpapi/naver-ai-mode": "네이버 AI탭",
}


def surface_label(model_id: str, fallback: str) -> str:
    if model_id in SURFACE_LABELS:
        return SURFACE_LABELS[model_id]
    if model_id.startswith("openai/"):
        return "ChatGPT"
    if model_id.startswith("anthropic/"):
        return "Claude"
    if model_id.startswith("google/"):
        return "Gemini"
    return fallback


class Api:
    def __init__(self, key: str, refresh: bool = False):
        self._key = key
        self.refresh = refresh
        self.calls = 0
        self.cache_hits = 0
        self._last_request = 0.0
        self.log = []

    def _cache_path(self, name: str) -> Path:
        return RAW_DIR / f"{name}.json"

    def get(self, name: str, path: str, params: dict | None = None) -> dict:
        cache = self._cache_path(name)
        if cache.exists() and not self.refresh:
            try:
                data = json.loads(cache.read_text(encoding="utf-8"))
                self.cache_hits += 1
                self.log.append({"name": name, "path": path, "status": "cache"})
                print(f"[cache] {path}")
                return data
            except json.JSONDecodeError:
                print(f"[cache] {name} is unreadable, fetching again")

        url = API_BASE + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = {
            "Authorization": "Bearer " + self._key,
            "Accept": "application/json",
            "User-Agent": "ai-blind-draft-snapshot/1.0 (+https://github.com/ahnhyojune1234/ai-blind-draft)",
        }
        last_err = None
        for attempt in range(1, MAX_RETRIES + 1):
            wait = MIN_INTERVAL - (time.monotonic() - self._last_request)
            if wait > 0:
                time.sleep(wait)
            req = urllib.request.Request(url, headers=headers)
            self._last_request = time.monotonic()
            try:
                with urllib.request.urlopen(req, timeout=REQUEST_TIMEOUT) as res:
                    body = res.read()
                    self.calls += 1
                    quota = res.headers.get("X-Quota-Remaining", "?")
                    minute = res.headers.get("X-RateLimit-Remaining", "?")
                    print(f"[{self.calls:3d}] {path} 200  (분당 남음 {minute}, 오늘 남음 {quota})")
                    self.log.append({"name": name, "path": path, "status": 200})
                    data = json.loads(body.decode("utf-8"))
                    RAW_DIR.mkdir(parents=True, exist_ok=True)
                    cache.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
                    return data
            except urllib.error.HTTPError as e:
                status = e.code
                retry_after = e.headers.get("Retry-After") if e.headers else None
                try:
                    payload = json.loads(e.read().decode("utf-8", "replace"))
                except Exception:
                    payload = {}
                self.calls += 1
                self.log.append({"name": name, "path": path, "status": status})
                if status in (429, 503):
                    if not retry_after:
                        retry_after = payload.get("retry_after_seconds", 60 if status == 429 else 10)
                    try:
                        delay = float(retry_after)
                    except (TypeError, ValueError):
                        delay = 30.0
                    delay = min(max(delay, 1.0), 900.0) + 0.5
                    print(f"[{self.calls:3d}] {path} {status} {payload.get('code', '')} — {delay:.0f}초 뒤 재시도 ({attempt}/{MAX_RETRIES})")
                    last_err = f"{status} {payload.get('code', '')}"
                    time.sleep(delay)
                    continue
                if status in (401, 403):
                    raise SystemExit(
                        f"GenRank API 인증 실패 ({status} {payload.get('code', '')}). "
                        "GENRANK_API_KEY 환경변수의 키가 유효한지 확인하세요."
                    )
                raise SystemExit(f"GenRank API 오류 {status} on {path}: {payload.get('code', '')} {payload.get('error', '')}")
            except urllib.error.URLError as e:
                last_err = str(getattr(e, "reason", e))
                print(f"[net] {path} 연결 실패: {last_err} — 5초 뒤 재시도 ({attempt}/{MAX_RETRIES})")
                time.sleep(5)
                continue
        raise SystemExit(f"요청 실패: {path} ({last_err})")


def gurl(path: str) -> str:
    return f"{SITE_BASE}{path}"


def edition_label(week_start: str) -> str:
    """GenRank edition label, e.g. week_start 2026-12-20 -> '2026-52'."""
    d = dt.date.fromisoformat(week_start) + dt.timedelta(days=1)
    iso = d.isocalendar()
    return f"{iso.year}-{iso.week:02d}"


def build_snapshot(api: Api, catalog: dict, models: dict, methodology: dict, runs: dict) -> dict:
    cat_by_key = {c["key"]: c for c in catalog["categories"]}

    national_runs = [r for r in runs["runs"] if r.get("scope") == "national" and r.get("language") in ("ko", None)]
    completed = sorted(
        [r for r in national_runs if r.get("status") == "completed"],
        key=lambda r: r["week_start"], reverse=True,
    )
    if not completed:
        raise SystemExit("완료된 한국어 주간 측정을 찾지 못했습니다 (/runs).")
    week_start = completed[0]["week_start"]
    previous_week = completed[1]["week_start"] if len(completed) > 1 else None

    panel = [
        {
            "model_id": m["model_id"],
            "name": m["name"],
            "label": surface_label(m["model_id"], m["name"]),
            "provider": m.get("provider"),
            "weight": m.get("weight"),
        }
        for m in models["models"]
    ]

    categories_out = []
    skipped = []
    for spec in CATEGORIES:
        key = spec["key"]
        info = cat_by_key.get(key)
        if not info:
            skipped.append({"key": key, "reason": "category not in /categories"})
            print(f"[skip] {key}: not found in catalog")
            continue

        try:
            rankings = api.get(f"{key}_rankings", f"/categories/{key}/rankings", {"language": "ko", "limit": POOL_SIZE})
            history = api.get(f"{key}_history", f"/categories/{key}/history",
                              {"language": "ko", "weeks": HISTORY_WEEKS, "top": POOL_SIZE})
            matrix = api.get(f"{key}_matrix", f"/categories/{key}/matrix", {"language": "ko", "limit": POOL_SIZE})
            graph = api.get(f"{key}_graph", f"/categories/{key}/graph",
                            {"language": "ko", "nodes": max(10, POOL_SIZE + 2), "min_answers": 1, "domains": 10})
            questions = api.get(f"{key}_questions", f"/categories/{key}/questions", {"language": "ko", "limit": 3})
        except SystemExit as e:
            skipped.append({"key": key, "reason": str(e)})
            print(f"[skip] {key}: {e}")
            continue

        rows = rankings.get("rankings") or []
        if len(rows) < HAND_SIZE:
            skipped.append({"key": key, "reason": f"only {len(rows)} ranked entities"})
            print(f"[skip] {key}: only {len(rows)} ranked entities")
            continue

        weeks = [w["week_start"] for w in history.get("weeks", [])][-HISTORY_WEEKS:]
        points = {}
        for p in history.get("points", []):
            points[(p["entity_id"], p["week_start"])] = p

        surf_order = [s["model_id"] for s in matrix.get("surfaces", [])]
        mat_rows = {r["id"]: r for r in matrix.get("rows", [])}

        pool = rows[:POOL_SIZE]
        pool_ids = [b["id"] for b in pool]
        pool_pos = {b["id"]: i for i, b in enumerate(pool)}
        name_by_id = {b["id"]: b["name"] for b in pool}

        # v12: 4-week graph node answers (answers naming the entity in the window) for rival-lock index
        node_answers = {n["id"]: n.get("answers") for n in graph.get("nodes", [])}

        # co-mention edges inside the pool
        edges = []
        for e in graph.get("edges", []):
            if e["a"] in pool_pos and e["b"] in pool_pos:
                edges.append({
                    "a": e["a"], "b": e["b"],
                    "a_name": name_by_id[e["a"]], "b_name": name_by_id[e["b"]],
                    "answers": e.get("answers", 0),
                    "surfaces": e.get("surfaces", 0),
                    "questions": e.get("questions", 0),
                })
        edges.sort(key=lambda e: (-e["answers"], -e["surfaces"], pool_pos[e["a"]], pool_pos[e["b"]]))

        # citing domains per entity (top 10 domains queried from /graph)
        cited = {}
        for link in graph.get("sources", {}).get("links", []):
            if link["entity_id"] in pool_pos:
                cited.setdefault(link["entity_id"], []).append(
                    {"domain": link["domain"], "answers": link["answers"]}
                )
        for eid in cited:
            cited[eid].sort(key=lambda d: (-d["answers"], d["domain"]))

        brands = []
        for b in pool:
            bid = b["id"]
            hist = []
            for w in weeks:
                p = points.get((bid, w))
                hist.append({
                    "week_start": w,
                    "rank": p["rank"] if p else None,
                    "score": round(p["score"], 4) if p else None,
                })

            mrow = mat_rows.get(bid)
            cells = []
            if mrow:
                cell_by = {c["model_id"]: c for c in mrow.get("cells", [])}
                for mid in surf_order:
                    c = cell_by.get(mid, {"mentions": 0, "trials": 0})
                    label = next((p["label"] for p in panel if p["model_id"] == mid), mid)
                    cells.append({"model_id": mid, "label": label,
                                  "mentions": c.get("mentions", 0), "trials": c.get("trials", 0)})
                mentions_total = mrow.get("total", {}).get("mentions", sum(c["mentions"] for c in cells))
                trials_total = mrow.get("total", {}).get("trials", sum(c["trials"] for c in cells))
            else:
                mentions_total = trials_total = 0

            ai_surfaces = sum(1 for c in cells if c["mentions"] > 0)
            top_cell = max(cells, key=lambda c: (c["mentions"], -surf_order.index(c["model_id"]))) if cells else None

            co = next((e for e in edges if bid in (e["a"], e["b"])), None)
            co_top = None
            if co:
                partner_id = co["b"] if co["a"] == bid else co["a"]
                co_top = {
                    "slug": next(x["slug"] for x in pool if x["id"] == partner_id),
                    "name": name_by_id[partner_id],
                    "answers": co["answers"],
                    "surfaces": co["surfaces"],
                    "questions": co["questions"],
                    "rival_answers": node_answers.get(partner_id),
                    "gr_url": gurl("/e/" + urllib.parse.quote(next(x["slug"] for x in pool if x["id"] == partner_id))),
                }

            brands.append({
                "id": bid,
                "slug": b["slug"],
                "name": b["name"],
                "rank": b["rank"],
                "score": round(b["score"], 4),
                "previous_rank": b.get("previous_rank"),
                "gr_url": gurl("/e/" + urllib.parse.quote(b["slug"])),
                "history": hist,
                "surfaces": cells,
                "mentions_total": mentions_total,
                "trials_total": trials_total,
                "ai_surfaces": ai_surfaces,
                "ai_surfaces_total": len(cells),
                "top_surface": (
                    {"model_id": top_cell["model_id"], "label": top_cell["label"],
                     "mentions": top_cell["mentions"], "trials": top_cell["trials"]}
                    if top_cell else None
                ),
                "co_top": co_top,
                "graph_answers": node_answers.get(bid),
                "cited_domains": cited.get(bid, [])[:3],
                "cited_domain_count": len(cited.get(bid, [])),
            })

        qs = []
        for q in (questions.get("questions") or [])[:3]:
            qs.append({
                "slug": q["slug"],
                "text": q["text"],
                "intent": q.get("intent"),
                "status": q.get("status"),
                "gr_url": gurl("/q/" + urllib.parse.quote(q["slug"])),
            })

        cat_out = {
            "key": key,
            "name": rankings["category"].get("name_ko") or info.get("name_ko"),
            "name_en": rankings["category"].get("name_en") or info.get("name_en"),
            "level": rankings["category"].get("level", info.get("level")),
            "theme": spec["theme"],
            "tagline": spec["tagline"],
            "week_start": rankings["week_start"],
            "previous_week": rankings.get("previous_week"),
            "methodology_version": rankings["methodology_version"],
            "ranked_total": rankings.get("total"),
            "brands_in_tree": info.get("brands"),
            "questions_in_tree": info.get("questions"),
            "questions_total": questions.get("total"),
            "gr_url": gurl("/c/" + urllib.parse.quote(key)),
            "questions": qs,
            "surfaces": [{"model_id": mid,
                          "label": next((p["label"] for p in panel if p["model_id"] == mid), mid)}
                         for mid in surf_order],
            "pool": brands,
            "co_pairs": edges[:6],
            "sources": (graph.get("sources", {}).get("domains") or [])[:6],
            "history_weeks": history.get("weeks", [])[-HISTORY_WEEKS:],
        }
        categories_out.append(cat_out)
        print(f"  -> {cat_out['name']} ({key}): {len(brands)} brands, {len(edges)} co-mention edges")

    if not categories_out:
        raise SystemExit("스냅샷에 들어간 카테고리가 없습니다.")

    # The weekly run's own methodology stamp is the source of truth for the header.
    meth_current = methodology.get("current", {})
    snapshot = {
        "schema": "ai-blind-draft/snapshot/v1",
        "source": "GenRank.com API v2",
        "attribution": "출처: GenRank.com",
        "api_docs": "https://www.genrank.com/api/v2/docs.md",
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "week_start": week_start,
        "previous_week": previous_week,
        "edition": edition_label(week_start),
        "methodology_version": methodology["current"]["version"] if meth_current else categories_out[0]["methodology_version"],
        "methodology_next": methodology.get("next"),
        "methodology_url": methodology.get("url", "https://www.genrank.com/methodology?hl=ko"),
        "panel": panel,
        "rules": {
            "pool_size": POOL_SIZE,
            "hand_size": HAND_SIZE,
            "budget": BUDGET,
            "picks": PICKS,
            "history_weeks": HISTORY_WEEKS,
            "theme_order": [t["id"] for t in THEMES],
        },
        "themes": THEMES,
        "categories": categories_out,
        "skipped": skipped,
        "fetch": {
            "api_base": API_BASE,
            "endpoints": [
                "GET /runs?language=ko&weeks=3",
                "GET /methodology?language=ko",
                "GET /models?language=ko",
                "GET /categories?language=ko&limit=1000",
                "GET /categories/{key}/rankings?language=ko&limit=8",
                "GET /categories/{key}/history?language=ko&weeks=5&top=8",
                "GET /categories/{key}/matrix?language=ko&limit=8",
                "GET /categories/{key}/graph?language=ko&nodes=10&min_answers=1&domains=10",
                "GET /categories/{key}/questions?language=ko&limit=3",
            ],
            "calls_this_run": api.calls,
            "cache_hits_this_run": api.cache_hits,
            "built_from_cache": api.calls == 0,
            "min_interval_seconds": MIN_INTERVAL,
        },
    }
    return snapshot


def main() -> int:
    ap = argparse.ArgumentParser(description="Build data/snapshot.json from the GenRank.com API v2")
    ap.add_argument("--refresh", action="store_true", help="ignore data/raw cache and call the API again")
    args = ap.parse_args()

    key = os.environ.get("GENRANK_API_KEY", "").strip()
    if not key and not args.refresh:
        # A complete raw cache is enough to rebuild the snapshot without a key.
        needed = [RAW_DIR / n for n in ("_runs.json", "_methodology.json", "_models.json", "_categories.json")]
        if not all(p.exists() for p in needed) or any(
            not (RAW_DIR / f"{c['key']}_rankings.json").exists() for c in CATEGORIES
        ):
            print("GENRANK_API_KEY 환경변수가 필요합니다. (또는 data/raw 캐시가 있어야 합니다)", file=sys.stderr)
            return 2
    api = Api(key, refresh=args.refresh)

    runs = api.get("_runs", "/runs", {"language": "ko", "weeks": 3})
    methodology = api.get("_methodology", "/methodology", {"language": "ko"})
    models = api.get("_models", "/models", {"language": "ko"})
    catalog = api.get("_categories", "/categories", {"language": "ko", "limit": 1000})

    snapshot = build_snapshot(api, catalog, models, methodology, runs)
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    size_kb = SNAPSHOT_PATH.stat().st_size / 1024
    print("-" * 60)
    print(f"snapshot: {SNAPSHOT_PATH.relative_to(ROOT)} ({size_kb:.1f} KB)")
    print(f"week_start: {snapshot['week_start']} (제{snapshot['edition']}주)  methodology: {snapshot['methodology_version']}")
    print(f"categories: {len(snapshot['categories'])}  skipped: {len(snapshot['skipped'])}")
    print(f"API calls this run: {api.calls}  cache hits: {api.cache_hits}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
