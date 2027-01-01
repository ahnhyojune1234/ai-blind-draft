#!/usr/bin/env python3
"""GenRank.com API v2 -> data/snapshot.json for 「반씩 살기」 (v16.2).

- Reads the API key ONLY from the GENRANK_API_KEY environment variable.
- Never prints, logs or writes the key anywhere.
- Polite to the API: 2.2 s between requests (<= 27/min), retries 429/503 with Retry-After.
- Writes raw responses to data/raw/ (git-ignored) so a re-run resumes without new calls.
  Use --refresh to ignore the raw cache and fetch everything again.

Collected for the 6 life-conflict categories only:
    GET /runs, /methodology, /models, /categories
    GET /categories/{key}/rankings?language=ko&limit=8
    GET /categories/{key}/history?language=ko&weeks=5&top=8
    GET /categories/{key}/questions?language=ko&limit=3
    GET /categories/{key}/matrix?language=ko&limit=8      (v16.2: per-surface mentions, 4-week window)

Total per refresh: 4 index calls + 6 categories x 4 calls = 28 calls.

Usage:
    GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/build_data.py [--refresh]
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

MIN_INTERVAL = 2.2
REQUEST_TIMEOUT = 45
MAX_RETRIES = 4
POOL_SIZE = 8
HISTORY_WEEKS = 5
QUESTIONS_LIMIT = 3
MATRIX_LIMIT = POOL_SIZE  # top 8 rows, same pool as the candidate list

# 6 categories verified against GET /categories?language=ko (2026-12-20 week).
# Each one is tied to one of the 8 life-conflict questions in the room agreement.
CATEGORIES = [
    {"key": "products-health-sleep", "area": "sleep", "budget_default": 30000,
     "tagline": "잠자는 시간이 갈릴 때, 방 안에서 함께 맞출 수면 용품"},
    {"key": "products-home-cleaning", "area": "clean", "budget_default": 25000,
     "tagline": "청소·빨래·쓰레기 규칙을 지키게 해 주는 세제와 청소용품"},
    {"key": "services-food", "area": "food", "budget_default": 40000,
     "tagline": "야식·배달·요리 규칙을 정할 때 참고하는 배달과 밀키트"},
    {"key": "places-study-cafes", "area": "noise", "budget_default": 20000,
     "tagline": "방에서 집중이 어려울 때 같이 나가 볼 스터디카페"},
    {"key": "software-entertainment-videostreaming", "area": "guest", "budget_default": 15000,
     "tagline": "손님 초대와 같이 노는 시간, 함께 볼 것을 정할 때 보는 스트리밍 앱"},
    {"key": "products-home-air", "area": "temp", "budget_default": 30000,
     "tagline": "냉난방 온도가 갈릴 때 함께 맞추는 공기청정기와 냉난방 가전"},
]


class Api:
    def __init__(self, key: str, refresh: bool = False):
        self._key = key
        self.refresh = refresh
        self.calls = 0
        self.cache_hits = 0
        self._last_request = 0.0

    def _cache_path(self, name: str) -> Path:
        return RAW_DIR / f"{name}.json"

    def get(self, name: str, path: str, params: dict | None = None) -> dict:
        cache = self._cache_path(name)
        if cache.exists() and not self.refresh:
            try:
                data = json.loads(cache.read_text(encoding="utf-8"))
                self.cache_hits += 1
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
            "User-Agent": "ban-ssik-snapshot/1.0 (+https://github.com/ahnhyojune1234/ai-blind-draft)",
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
    d = dt.date.fromisoformat(week_start) + dt.timedelta(days=1)
    iso = d.isocalendar()
    return f"{iso.year}-{iso.week:02d}"


def build_snapshot(api: Api, catalog: dict, runs: dict, methodology: dict) -> dict:
    cat_by_key = {c["key"]: c for c in catalog["categories"]}

    national_runs = [r for r in runs["runs"] if r.get("scope") == "national" and r.get("language") in ("ko", None)]
    completed = sorted(
        [r for r in national_runs if r.get("status") == "completed"],
        key=lambda r: r["week_start"], reverse=True,
    )
    if not completed:
        raise SystemExit("완료된 한국어 주간 측정을 찾지 못했습니다 (/runs).")
    # v18.0.2 — /runs can list the same week_start more than once (e.g. two completed national
    # entries), so week_start / previous_week use distinct measurement weeks.
    weeks_desc: list[str] = []
    for r in completed:
        if r["week_start"] not in weeks_desc:
            weeks_desc.append(r["week_start"])
    week_start = weeks_desc[0]
    previous_week = weeks_desc[1] if len(weeks_desc) > 1 else None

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
            rankings = api.get(f"{key}_rankings", f"/categories/{key}/rankings",
                               {"language": "ko", "limit": POOL_SIZE})
            history = api.get(f"{key}_history", f"/categories/{key}/history",
                              {"language": "ko", "weeks": HISTORY_WEEKS, "top": POOL_SIZE})
            questions = api.get(f"{key}_questions", f"/categories/{key}/questions",
                                {"language": "ko", "limit": QUESTIONS_LIMIT})
        except SystemExit as e:
            skipped.append({"key": key, "reason": str(e)})
            print(f"[skip] {key}: {e}")
            continue

        # v16.2 — per-surface mention counts over the 4-week window (counts only).
        # The app turns these into each area's measured risk weight.
        try:
            matrix = api.get(f"{key}_matrix", f"/categories/{key}/matrix",
                             {"language": "ko", "limit": MATRIX_LIMIT})
        except SystemExit as e:
            matrix = None
            print(f"[warn] {key} matrix: {e}")

        rows = rankings.get("rankings") or []
        if len(rows) < 4:
            skipped.append({"key": key, "reason": f"only {len(rows)} ranked entities"})
            print(f"[skip] {key}: only {len(rows)} ranked entities")
            continue

        weeks = [w["week_start"] for w in history.get("weeks", [])][-HISTORY_WEEKS:]
        points = {}
        for p in history.get("points", []):
            points[(p["entity_id"], p["week_start"])] = p

        brands = []
        for b in rows[:POOL_SIZE]:
            bid = b["id"]
            hist = []
            for w in weeks:
                p = points.get((bid, w))
                hist.append({
                    "week_start": w,
                    "rank": p["rank"] if p else None,
                    "score": round(p["score"], 4) if p else None,
                })
            prev = b.get("previous_rank")
            rank_change = (prev - b["rank"]) if isinstance(prev, int) else None
            brands.append({
                "id": bid,
                "slug": b["slug"],
                "name": b["name"],
                "rank": b["rank"],
                "score": round(b["score"], 4),
                "previous_rank": prev,
                "rank_change": rank_change,
                "is_new": prev is None,
                "gr_url": gurl("/e/" + urllib.parse.quote(b["slug"])),
                "history": hist,
            })

        qs = []
        for q in (questions.get("questions") or [])[:QUESTIONS_LIMIT]:
            qs.append({
                "slug": q["slug"],
                "text": q["text"],
                "intent": q.get("intent"),
                "status": q.get("status"),
                "gr_url": gurl("/q/" + urllib.parse.quote(q["slug"])),
            })

        matrix_out = None
        if matrix and matrix.get("rows"):
            surf = [
                {"model_id": s.get("model_id"), "name": s.get("name"),
                 "role": s.get("role"), "weight": s.get("weight")}
                for s in matrix.get("surfaces", [])
            ]
            mrows = []
            for r in matrix["rows"][:MATRIX_LIMIT]:
                cells = [
                    {"model_id": c.get("model_id"), "mentions": c.get("mentions", 0),
                     "trials": c.get("trials", 0)}
                    for c in r.get("cells", [])
                ]
                total = r.get("total") or {}
                mrows.append({
                    "rank": r.get("rank"),
                    "name": r.get("name"),
                    "slug": r.get("slug"),
                    "mentions": total.get("mentions"),
                    "trials": total.get("trials"),
                    "cells": cells,
                    "coverage": sum(1 for c in cells if (c["mentions"] or 0) > 0),
                })
            matrix_out = {
                "window": matrix.get("window"),
                "trials_per_surface": mrows[0]["cells"][0]["trials"] if mrows and mrows[0]["cells"] else None,
                "surfaces": surf,
                "rows": mrows,
            }

        cat_name = rankings["category"].get("name_ko") or info.get("name_ko") or key
        cat_out = {
            "key": key,
            "name": cat_name,
            "name_en": rankings["category"].get("name_en") or info.get("name_en"),
            "level": rankings["category"].get("level", info.get("level")),
            "area": spec["area"],
            "tagline": spec["tagline"],
            "budget_default": spec["budget_default"],
            "week_start": rankings["week_start"],
            "previous_week": rankings.get("previous_week"),
            "methodology_version": rankings["methodology_version"],
            "ranked_total": rankings.get("total"),
            "brands_in_tree": info.get("brands"),
            "questions_in_tree": info.get("questions"),
            "questions_total": questions.get("total"),
            "gr_url": gurl("/c/" + urllib.parse.quote(key)),
            "questions": qs,
            "brands": brands,
            "history_weeks": weeks,
            "matrix": matrix_out,
        }
        categories_out.append(cat_out)
        print(f"  -> {cat_name} ({key}): {len(brands)} brands, {len(qs)} questions")

    if not categories_out:
        raise SystemExit("스냅샷에 들어간 카테고리가 없습니다.")

    meth_current = methodology.get("current", {})
    next_week = (dt.date.fromisoformat(week_start) + dt.timedelta(days=7)).isoformat()
    first_matrix = next((c["matrix"] for c in categories_out if c.get("matrix")), None)
    snapshot = {
        "schema": "ban-ssik/snapshot/v1",
        "source": "GenRank.com API v2",
        "attribution": "출처: GenRank.com",
        "api_docs": "https://www.genrank.com/api/v2/docs.md",
        "generated_at": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
        "week_start": week_start,
        "previous_week": previous_week,
        "edition": edition_label(week_start),
        "methodology_version": meth_current.get("version") if meth_current else categories_out[0]["methodology_version"],
        "methodology_url": methodology.get("url", "https://www.genrank.com/methodology?hl=ko"),
        "methodology_next": methodology.get("next"),
        "next_week": next_week,
        "surfaces": first_matrix["surfaces"] if first_matrix else [],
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
                "GET /categories/{key}/questions?language=ko&limit=3",
                "GET /categories/{key}/matrix?language=ko&limit=8",
            ],
            "category_keys": [c["key"] for c in categories_out],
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
        needed = [RAW_DIR / n for n in ("_runs.json", "_methodology.json", "_models.json", "_categories.json")]
        if not all(p.exists() for p in needed) or any(
            not (RAW_DIR / f"{c['key']}_rankings.json").exists() for c in CATEGORIES
        ):
            print("GENRANK_API_KEY 환경변수가 필요합니다. (또는 data/raw 캐시가 있어야 합니다)", file=sys.stderr)
            return 2
    api = Api(key, refresh=args.refresh)

    runs = api.get("_runs", "/runs", {"language": "ko", "weeks": 3})
    methodology = api.get("_methodology", "/methodology", {"language": "ko"})
    api.get("_models", "/models", {"language": "ko"})
    catalog = api.get("_categories", "/categories", {"language": "ko", "limit": 1000})

    snapshot = build_snapshot(api, catalog, runs, methodology)
    SNAPSHOT_PATH.parent.mkdir(parents=True, exist_ok=True)
    SNAPSHOT_PATH.write_text(json.dumps(snapshot, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

    size_kb = SNAPSHOT_PATH.stat().st_size / 1024
    print("-" * 60)
    print(f"snapshot: {SNAPSHOT_PATH.relative_to(ROOT)} ({size_kb:.1f} KB)")
    print(f"week_start: {snapshot['week_start']} (제{snapshot['edition']}주)  methodology: {snapshot['methodology_version']}")
    print(f"categories: {len(snapshot['categories'])}  skipped: {len(snapshot['skipped'])}")
    print(f"API calls this run: {api.calls}  cache hits: {api.cache_hits}")
    print(f"next week: {snapshot['next_week']}  methodology next: {snapshot.get('methodology_next')}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
