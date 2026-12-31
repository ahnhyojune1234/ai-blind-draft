#!/usr/bin/env python3
"""Weekly snapshot refresh entry point for 「반씩 살기」 (v16.7).

Runs the GenRank.com API v2 refresh in scripts/build_data.py --refresh:
4 index calls + 6 categories x 4 calls = 28 calls, 2.2 s apart, 45 s timeout,
429/503 Retry-After up to 4 retries, raw responses cached under data/raw/.

The API key is read ONLY from the GENRANK_API_KEY environment variable and is
never printed, logged or written to a file.

Usage:
    GENRANK_API_KEY="$GENRANK_API_KEY" python3 scripts/fetch_snapshot.py
    python3 scripts/fetch_snapshot.py --help

Then rebuild and verify:
    python3 scripts/build_site.py && python3 scripts/verify_site.py

Weekly schedule (Monday 03:00 KST = Sunday 18:00 UTC):
    .github/workflows/refresh-data.yml  (repository copy: scripts/refresh-data.workflow.yml)
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_data  # noqa: E402


def main() -> int:
    args = list(sys.argv[1:])
    if "--help" not in args and "-h" not in args and "--refresh" not in args:
        args.insert(0, "--refresh")
    sys.argv = [sys.argv[0]] + args
    return build_data.main()


if __name__ == "__main__":
    sys.exit(main())
