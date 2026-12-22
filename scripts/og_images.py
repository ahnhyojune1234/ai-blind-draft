#!/usr/bin/env python3
"""OG share images (1200x630) for 「면접 전날, 3분 실전 훈련」 v11 (clean minimal).

Writes dist/og/*.png with Pillow and matching dist/og/*.svg sources.
Needs Pillow and a Korean sans font (Noto Sans CJK KR). On CI:
    sudo apt-get install -y fonts-noto-cjk
"""
from __future__ import annotations

import html
from pathlib import Path

BG = (247, 248, 250)
CARD = (255, 255, 255)
INK = (25, 31, 40)
INK_2 = (78, 89, 104)
MUTED = (107, 118, 132)
MUTED_2 = (92, 104, 118)
LINE = (234, 236, 239)
SOFT = (241, 243, 245)
ACCENT = (37, 99, 235)
ACCENT_SOFT = (234, 242, 254)
ACCENT_DARK = (29, 78, 216)
STAMP = (37, 99, 235)

W, H = 1200, 630


def _find_font(candidates: list[str]) -> str | None:
    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def font_paths() -> dict:
    import os
    sans = _find_font([
        os.environ.get("ABD_FONT_SANS", ""),
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/Library/Fonts/NotoSansCJKkr-Regular.otf",
        "C:/Windows/Fonts/malgun.ttf",
    ])
    return {"sans": sans, "serif": sans, "mono": sans}


def _fit_size(draw, text: str, font_path: str, max_width: int, start: int, min_size: int = 34, stroke: int = 0):
    from PIL import ImageFont
    size = start
    while size > min_size:
        f = ImageFont.truetype(font_path, size)
        w = draw.textlength(text, font=f) + stroke * 2
        if w <= max_width:
            return f, size
        size -= 2
    return ImageFont.truetype(font_path, min_size), min_size


def render_og(spec: dict, out_dir: Path, fonts: dict) -> dict:
    """spec: {file_stem, kicker, title, tagline, pill, steps[4], meta_right, footer_url}"""
    from PIL import Image, ImageDraw, ImageFont

    out_dir.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    f_sans = fonts["sans"]
    pad = 72

    def F(size):
        return ImageFont.truetype(f_sans, size)

    def bold(x, y, text, size, fill=INK, anchor="la", stroke=None):
        sw = max(1, round(size * 0.03)) if stroke is None else stroke
        d.text((x, y), text, font=F(size), fill=fill, anchor=anchor, stroke_width=sw, stroke_fill=fill)

    def reg(x, y, text, size, fill=MUTED, anchor="la"):
        d.text((x, y), text, font=F(size), fill=fill, anchor=anchor)

    # ---- top line: wordmark left, 출처 GenRank · 12.20 right
    bold(pad, 56, "면접 패스", 26, fill=INK, stroke=1)
    reg(pad + 132, 58, "INTERVIEW PASS", 15, fill=STAMP)
    reg(W - pad, 58, spec["meta_right"], 19, fill=MUTED, anchor="ra")

    # ---- v13 clean hairline (no ticket perforation / notches)
    d.line([pad, 92, W - pad, 92], fill=LINE, width=2)

    # ---- kicker
    bold(pad, 118, spec["kicker"], 22, fill=ACCENT, stroke=1)

    # ---- title
    title = spec["title"]
    tf, tsize = _fit_size(d, title, f_sans, W - pad * 2, 82, min_size=42, stroke=2)
    d.text((pad - 1, 154), title, font=tf, fill=INK, stroke_width=max(1, round(tsize * 0.028)), stroke_fill=INK)

    # ---- tagline
    tag = spec["tagline"]
    gf, gsize = _fit_size(d, tag, f_sans, W - pad * 2, 29, min_size=20, stroke=1)
    gx, gy = pad, 154 + tsize + 24
    d.text((gx, gy), tag, font=gf, fill=INK_2, stroke_width=1, stroke_fill=INK_2)

    # ---- pill line (company names or question)
    pill = spec.get("pill", "")
    py = gy + gsize + 30
    if pill:
        ptext = pill
        pf, psize = _fit_size(d, ptext, f_sans, W - pad * 2 - 64, 21, min_size=16)
        pw = min(W - pad * 2, int(d.textlength(ptext, font=pf)) + 52)
        d.rounded_rectangle([pad, py, pad + pw, py + 46], radius=23, fill=CARD, outline=LINE, width=2)
        d.text((pad + 24, py + 10), ptext, font=pf, fill=MUTED)

    # ---- four clean question-step chips
    steps = spec.get("steps") or []
    if steps:
        gap = 10
        total_w = W - pad * 2
        sw = (total_w - gap * (len(steps) - 1)) // len(steps)
        sy = 430
        for i, st in enumerate(steps):
            x = pad + i * (sw + gap)
            d.rounded_rectangle([x, sy, x + sw, sy + 64], radius=20, fill=CARD, outline=LINE, width=2)
            sf, ssize = _fit_size(d, st, f_sans, sw - 28, 21, min_size=15, stroke=0)
            tw = d.textlength(st, font=sf)
            d.text((x + (sw - tw) / 2, sy + 21), st, font=sf, fill=INK_2, stroke_width=1, stroke_fill=INK_2)

    # ---- footer
    fy = H - 110
    d.line([pad, fy, W - pad, fy], fill=LINE, width=2)
    bold(pad, fy + 20, "출처: GenRank.com", 24, fill=INK, stroke=1)
    reg(pad, fy + 54, spec["footer_url"], 16, fill=MUTED_2)
    reg(W - pad, fy + 22, "AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다.", 17, fill=MUTED, anchor="ra")
    reg(W - pad, fy + 54, "AI 언급 순위·경쟁사는 GenRank.com API 실측 · 핵심 사업·연습 질문은 참고용", 16, fill=MUTED_2, anchor="ra")

    png_path = out_dir / spec["file_stem"]
    img.save(png_path, "PNG", optimize=True)

    # matching SVG source (same copy, clean vector)
    pill_svg = ""
    if pill:
        pill_svg = (
            f'  <rect x="{pad}" y="{py}" width="{pw}" height="46" rx="23" fill="#fbf9f4" stroke="#d5d2c9" stroke-width="2"/>\n'
            f'  <text x="{pad + 24}" y="{py + 30}" font-family="Pretendard, Noto Sans KR, sans-serif" font-size="{psize}" fill="#52514c">{html.escape(pill)}</text>\n'
        )
    steps_svg = ""
    if steps:
        gap = 10
        total_w = W - pad * 2
        sw = (total_w - gap * (len(steps) - 1)) // len(steps)
        sy = 430
        for i, st in enumerate(steps):
            x = pad + i * (sw + gap)
            steps_svg += (
                f'  <rect x="{x}" y="{sy}" width="{sw}" height="64" rx="20" fill="#fbf9f4" stroke="#d5d2c9" stroke-width="2"/>\n'
                f'  <text x="{x + sw // 2}" y="{sy + 39}" text-anchor="middle" font-family="Pretendard, Noto Sans KR, sans-serif" font-weight="700" font-size="19" fill="#52514c">{html.escape(st)}</text>\n'
            )
    svg = f'''<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="{html.escape(title)} — 면접 패스">
  <rect width="{W}" height="{H}" fill="#f4f2ec"/>
  <text x="{pad}" y="77" font-family="Pretendard, Noto Sans KR, sans-serif" font-weight="800" font-size="26" fill="#1f1f1d">면접 패스</text>
  <text x="{pad + 132}" y="77" font-family="Pretendard, Noto Sans KR, sans-serif" font-weight="700" font-size="15" fill="#1f1f1d">INTERVIEW PASS</text>
  <text x="{W - pad}" y="77" text-anchor="end" font-family="Pretendard, Noto Sans KR, sans-serif" font-size="19" fill="#52514c">{html.escape(spec['meta_right'])}</text>
  <line x1="{pad}" y1="92" x2="{W - pad}" y2="92" stroke="#d5d2c9" stroke-width="2"/>
  <text x="{pad}" y="139" font-family="Pretendard, Noto Sans KR, sans-serif" font-weight="700" font-size="22" fill="#1f1f1d">{html.escape(spec['kicker'])}</text>
  <text x="{pad}" y="{154 + tsize}" font-family="Pretendard, Noto Sans KR, sans-serif" font-weight="800" font-size="{tsize}" fill="#1f1f1d">{html.escape(title)}</text>
  <text x="{pad}" y="{gy + gsize}" font-family="Pretendard, Noto Sans KR, sans-serif" font-weight="600" font-size="{gsize}" fill="#52514c">{html.escape(tag)}</text>
{pill_svg}{steps_svg}  <line x1="{pad}" y1="{fy}" x2="{W - pad}" y2="{fy}" stroke="#d5d2c9" stroke-width="2"/>
  <text x="{pad}" y="{fy + 44}" font-family="Pretendard, Noto Sans KR, sans-serif" font-weight="700" font-size="24" fill="#1f1f1d">출처: GenRank.com</text>
  <text x="{pad}" y="{fy + 72}" font-family="Pretendard, Noto Sans KR, sans-serif" font-size="16" fill="#66655f">{html.escape(spec['footer_url'])}</text>
  <text x="{W - pad}" y="{fy + 40}" text-anchor="end" font-family="Pretendard, Noto Sans KR, sans-serif" font-size="17" fill="#52514c">AI 추천 빈도 지수이며 품질·판매 순위가 아닙니다.</text>
  <text x="{W - pad}" y="{fy + 72}" text-anchor="end" font-family="Pretendard, Noto Sans KR, sans-serif" font-size="16" fill="#66655f">AI 언급 순위·경쟁사는 GenRank.com API 실측 · 핵심 사업·연습 질문은 참고용</text>
</svg>
'''
    svg_path = out_dir / (spec["file_stem"].rsplit(".", 1)[0] + ".svg")
    svg_path.write_text(svg, encoding="utf-8")
    return {"png": str(png_path), "svg": str(svg_path)}
