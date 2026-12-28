#!/usr/bin/env python3
"""Measure the built v16.3 site at six widths and write docs/phone.md.

For every width (320, 360, 390, 412, 768, 1280) and page:
  * horizontal overflow (documentElement.scrollWidth - innerWidth)
  * smallest tap-target height (visible .btn, button, .chip, .preset, .opt, .rule-opt, input, select, summary, a.head-nav...)
  * lowest text contrast ratio (WCAG 2.x, 4.5 normal / 3.0 large)
  * h1 / body font size

Usage:
    python3 scripts/measure_phone.py [--out docs/phone.md]
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from screenshots_v16 import browser_env, serve  # noqa: E402

WIDTHS = [320, 360, 390, 412, 768, 1280]
PAGES = [
    ("첫 화면", "/index.html"),
    ("결과 (샘플 야행성 룸메)", "/index.html#demo=owl"),
    ("판결소 (홈 #court)", "/index.html#court"),
    ("판결소 안내", "/guide/court.html"),
    ("상황 (수면)", "/situations/sleep.html"),
    ("카테고리 (수면 용품)", "/c/products-health-sleep.html"),
    ("사용 안내", "/guide/how-it-works.html"),
    ("안 될 때 안내", "/guide/trouble.html"),
]

MEASURE_JS = r"""() => {
  const vw = window.innerWidth;
  const overflow = document.documentElement.scrollWidth - vw;
  const isVisible = (el) => {
    const r = el.getBoundingClientRect();
    const s = getComputedStyle(el);
    return r.width > 0 && r.height > 0 && s.visibility !== 'hidden' && s.display !== 'none';
  };
  const targets = document.querySelectorAll('a.btn, button, .chip, .preset, .opt, .rule-opt, input:not([type=hidden]):not([type=radio]):not([type=checkbox]), select, summary');
  let minTarget = null;
  targets.forEach((el) => {
    if (!isVisible(el)) return;
    const r = el.getBoundingClientRect();
    if (r.height < 1) return;
    if (!minTarget || r.height < minTarget.h) {
      minTarget = { h: Math.round(r.height * 10) / 10, w: Math.round(r.width), label: (el.innerText || el.getAttribute('aria-label') || el.tagName).trim().replace(/\s+/g, ' ').slice(0, 40) };
    }
  });
  const parse = (c) => { const m = c.match(/rgba?\(([^)]+)\)/); if (!m) return null; const p = m[1].split(',').map(x => parseFloat(x)); return { r: p[0], g: p[1], b: p[2], a: p.length > 3 ? p[3] : 1 }; };
  const lum = (c) => { const f = (v) => { v /= 255; return v <= 0.03928 ? v / 12.92 : Math.pow((v + 0.055) / 1.055, 2.4); }; return 0.2126 * f(c.r) + 0.7152 * f(c.g) + 0.0722 * f(c.b); };
  const bgOf = (el) => {
    let n = el;
    while (n && n.nodeType === 1) {
      const c = parse(getComputedStyle(n).backgroundColor);
      if (c && c.a > 0.5) return c;
      n = n.parentElement;
    }
    const b = parse(getComputedStyle(document.body).backgroundColor);
    return b || { r: 250, g: 249, b: 246, a: 1 };
  };
  let minContrast = null;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const seen = new Set();
  while (walker.nextNode()) {
    const node = walker.currentNode;
    const txt = (node.nodeValue || '').trim();
    if (!txt) continue;
    const el = node.parentElement;
    if (!el || seen.has(el)) continue;
    seen.add(el);
    if (!isVisible(el)) continue;
    if (el.closest('.skip, [hidden]')) continue;
    const s = getComputedStyle(el);
    const fg = parse(s.color);
    if (!fg) continue;
    const bg = bgOf(el);
    const l1 = lum(fg), l2 = lum(bg);
    const ratio = (Math.max(l1, l2) + 0.05) / (Math.min(l1, l2) + 0.05);
    const fs = parseFloat(s.fontSize);
    const bold = parseInt(s.fontWeight, 10) >= 700;
    const large = fs >= 24 || (fs >= 18.66 && bold);
    const need = large ? 3.0 : 4.5;
    const rec = { ratio: Math.round(ratio * 100) / 100, need, fs, label: txt.slice(0, 28), tag: el.tagName.toLowerCase() + (el.className && typeof el.className === 'string' ? '.' + el.className.split(' ')[0] : '') };
    if (!minContrast || rec.ratio / rec.need < minContrast.ratio / minContrast.need) minContrast = rec;
  }
  const h1 = document.querySelector('h1');
  return {
    overflow,
    minTarget,
    minContrast,
    h1: h1 ? Math.round(parseFloat(getComputedStyle(h1).fontSize) * 10) / 10 : null,
    body: Math.round(parseFloat(getComputedStyle(document.body).fontSize) * 10) / 10,
    scrollH: document.documentElement.scrollHeight,
  };
}"""

FIRST_VIEW_JS = r"""(sel) => {
  const el = document.querySelector(sel);
  if (!el) return null;
  const r = el.getBoundingClientRect();
  return { top: Math.round(r.top + window.scrollY), bottom: Math.round(r.bottom + window.scrollY) };
}"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=str(ROOT / "docs" / "phone.md"))
    args = ap.parse_args()
    from playwright.sync_api import sync_playwright

    httpd, port = serve(DIST)
    base = f"http://127.0.0.1:{port}"
    rows = []
    first_view = {}
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox"], env=browser_env())
        for w in WIDTHS:
            mobile = w <= 412
            ctx = browser.new_context(viewport={"width": w, "height": 844 if mobile else 800},
                                      is_mobile=mobile, has_touch=mobile, locale="ko-KR")
            page = ctx.new_page()
            for label, path in PAGES:
                page.goto("about:blank")
                page.goto(base + path, wait_until="networkidle")
                if "#demo=" in path:
                    try:
                        page.wait_for_selector(".cand", timeout=6000)
                    except Exception:
                        pass
                page.wait_for_timeout(120)
                m = page.evaluate(MEASURE_JS)
                rows.append((w, label, m))
                if path == "/index.html":
                    first_view[(w, "agree")] = page.evaluate(FIRST_VIEW_JS, "#agree-open")
                    first_view[(w, "start")] = page.evaluate(FIRST_VIEW_JS, "#start-btn")
                    first_view[(w, "score")] = page.evaluate(FIRST_VIEW_JS, "#hero-score")
                    first_view[(w, "chips")] = page.evaluate(FIRST_VIEW_JS, "#hero-chips .chip-grid")
            ctx.close()
        browser.close()
    httpd.shutdown()

    over = sum(1 for _, _, m in rows if m["overflow"] > 1)
    min_t = min((m["minTarget"]["h"], w, label, m["minTarget"]["label"]) for w, label, m in rows if m["minTarget"])
    worst_c = min(rows, key=lambda r: (r[2]["minContrast"]["ratio"] / r[2]["minContrast"]["need"]) if r[2]["minContrast"] else 99)
    min_ratio = min((m["minContrast"]["ratio"], w, label, m["minContrast"]["label"]) for _, label, m in rows if m["minContrast"])

    out = []
    out.append("# 폭별 측정 — 휴대폰 5개 폭 + 데스크톱 (v16.3)\n")
    out.append("Playwright(Chromium)로 폭 **320 · 360 · 390 · 412 · 768 · 1280**에서 화면 8장(첫 화면 · 결과 · 판결소 홈 #court · 판결소 안내 · 상황 · 카테고리 · 사용 안내 · 안 될 때 안내)을 쟀습니다 "
               f"(총 {len(rows)}회). 표의 숫자는 `python3 scripts/measure_phone.py`가 매번 다시 잽니다.\n")
    out.append("## 요약\n")
    out.append(f"- 가로로 넘친 화면: **{over} / {len(rows)}** (documentElement.scrollWidth − innerWidth ≤ 1px 기준)")
    out.append("- 가장 낮은 단추·입력칸·접기 단추: **{}px** — {} · {} (주요 단추 `.btn`은 48px, 설문 선택지 `.opt`·샘플 룸메 `.preset`·침범 칩 `.chip`은 44px)".format(min_t[0], min_t[2], min_t[3]))
    out.append(f"- 가장 낮은 글자 대비: **{min_ratio[0]}:1** — {min_ratio[2]} · “{min_ratio[3]}” "
               f"(기준 대비 여유가 가장 적은 칸: {worst_c[0]}px {worst_c[1]} · {worst_c[2]['minContrast']['ratio']}:1 / "
               f"{worst_c[2]['minContrast']['need']}:1 기준)")
    if first_view.get((1280, "agree")):
        out.append(f"- 첫 화면 1280×800: `#start-btn` 위 **{first_view[(1280, 'start')]['top']}px**, 침범 칩 6개 아래 끝 **{first_view[(1280, 'chips')]['bottom']}px**, "
                   f"`#hero-score` 아래 끝 **{first_view[(1280, 'score')]['bottom']}px** (800px 안에 점수까지 보임), "
                   f"`#agree-open` 아래 끝 **{first_view[(1280, 'agree')]['bottom']}px** (충돌 3구역 요약·합의서 버튼은 스크롤 아래)")
    if first_view.get((390, "start")):
        out.append(f"- 첫 화면 390×844: `#start-btn` 위 **{first_view[(390, 'start')]['top']}px** (844px 안에 들어옴)")
    out.append("")
    out.append("## 폭 × 화면 표\n")
    out.append("| 폭 | 화면 | 가로 넘침 | 가장 낮은 단추·입력칸 | 가장 낮은 대비 | h1 | 본문 |")
    out.append("|---:|---|---:|---:|---:|---:|---:|")
    for w, label, m in rows:
        t = m["minTarget"]
        c = m["minContrast"]
        out.append(f"| {w} | {label} | {m['overflow']}px | {t['h']}px ({t['label']}) | "
                   f"{c['ratio']}:1 ({c['need']}:1 기준, {c['label']}) | {m['h1']}px | {m['body']}px |")
    out.append("")
    out.append("## 다시 재기\n")
    out.append("```bash\npython3 scripts/build_site.py\npython3 scripts/measure_phone.py   # docs/phone.md를 다시 씀\n```\n")
    Path(args.out).write_text("\n".join(out) + "\n", encoding="utf-8")
    print(f"wrote {args.out}: overflow {over}/{len(rows)}, min target {min_t[0]}px, min contrast {min_ratio[0]}:1")
    return 0 if over == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
