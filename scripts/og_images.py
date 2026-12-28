#!/usr/bin/env python3
"""OG share images (1200x630) for 「반씩 살기」 v16.1 (paper / print-menu style).

Writes dist/og/*.png with Pillow. Needs Pillow and a Korean font (Noto Sans/Serif CJK KR).
"""
from __future__ import annotations

import os
from pathlib import Path

BG = (250, 249, 246)       # #FAF9F6
CARD = (255, 255, 255)
INK = (24, 24, 22)         # #181816
MUTED = (95, 92, 85)
HAIR = (221, 218, 210)     # #DDDAD2
SOFT = (241, 239, 232)     # #F1EFE8
STAMP = (176, 58, 46)      # #B03A2E

W, H = 1200, 630


def _find_font(candidates: list[str]) -> str | None:
    for c in candidates:
        if c and Path(c).exists():
            return c
    return None


def font_paths() -> dict:
    sans = _find_font([
        os.environ.get("BS_FONT_SANS", ""),
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.otf",
        "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSansCJK-Regular.ttc",
        "/System/Library/Fonts/AppleSDGothicNeo.ttc",
        "/Library/Fonts/NotoSansCJKkr-Regular.otf",
        "C:/Windows/Fonts/malgun.ttf",
    ])
    serif = _find_font([
        os.environ.get("BS_FONT_SERIF", ""),
        "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.otf",
        "/usr/share/fonts/truetype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/opentype/noto/NotoSerifCJK-Regular.ttc",
        "/usr/share/fonts/noto-cjk/NotoSerifCJK-Regular.ttc",
        "/System/Library/Fonts/AppleMyungjo.ttf",
        "C:/Windows/Fonts/batang.ttc",
    ]) or sans
    return {"sans": sans, "serif": serif}


def _wrap(draw, text: str, font, max_width: int) -> list[str]:
    """Character-aware wrapping for Korean text (keeps words when possible)."""
    lines: list[str] = []
    cur = ""
    for word in str(text).split(" "):
        trial = (cur + " " + word).strip() if cur else word
        if draw.textlength(trial, font=font) <= max_width:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        cur = ""
        # word itself too long → split by character
        piece = ""
        for ch in word:
            if draw.textlength(piece + ch, font=font) <= max_width:
                piece += ch
            else:
                lines.append(piece)
                piece = ch
        cur = piece
    if cur:
        lines.append(cur)
    return lines or [""]


def _fit(draw, text: str, font_path: str, max_width: int, start: int, min_size: int, max_lines: int = 2):
    from PIL import ImageFont
    size = start
    while size > min_size:
        f = ImageFont.truetype(font_path, size)
        lines = _wrap(draw, text, f, max_width)
        if len(lines) <= max_lines:
            return f, size, lines
        size -= 4
    f = ImageFont.truetype(font_path, min_size)
    lines = _wrap(draw, text, f, max_width)
    return f, min_size, lines[:max_lines]


def render_og(out_path: Path, *, kicker: str, title: str, sub: str, footer_left: str, footer_right: str,
              fonts: dict, title_serif: bool = True) -> None:
    from PIL import Image, ImageDraw, ImageFont

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)

    pad = 72
    # thick ink top rule (print-menu style)
    d.rectangle([pad, 120, W - pad, 123], fill=INK)
    d.rectangle([pad, 548, W - pad, 549], fill=HAIR)

    f_small = ImageFont.truetype(fonts["sans"], 26)
    f_kick = ImageFont.truetype(fonts["sans"], 28)
    d.text((pad, 80), "반씩 살기", font=f_kick, fill=INK)
    d.text((W - pad, 80), kicker, font=f_kick, fill=MUTED, anchor="ra")

    t_path = fonts["serif"] if title_serif else fonts["sans"]
    f_title, tsize, lines = _fit(d, title, t_path, W - pad * 2, start=76, min_size=44, max_lines=2)
    y = 172
    for ln in lines:
        d.text((pad, y), ln, font=f_title, fill=INK)
        y += int(tsize * 1.28)

    f_sub = ImageFont.truetype(fonts["sans"], 30)
    sub_lines = _wrap(d, sub, f_sub, W - pad * 2)[:2]
    sy = max(y + 14, 390)
    for ln in sub_lines:
        d.text((pad, sy), ln, font=f_sub, fill=MUTED)
        sy += 42

    d.line([pad, 520, W - pad, 520], fill=HAIR, width=2)
    f_foot = ImageFont.truetype(fonts["sans"], 24)
    d.text((pad, 544), footer_left, font=f_foot, fill=MUTED)
    d.text((W - pad, 544), footer_right, font=f_foot, fill=MUTED, anchor="ra")

    # small half-filled mark (반씩) top-right, above the rule
    cx, cy, r = W - pad - 16, 96, 13
    d.rectangle([cx - r, cy - r, cx + r, cy + r], outline=INK, width=2)
    d.pieslice([cx - r, cy - r, cx + r, cy + r], start=90, end=270, fill=INK)

    # red square 반씩 stamp bottom-right
    sx, sy, sr = W - pad - 20, 566, 22
    d.rectangle([sx - sr, sy - sr, sx + sr, sy + sr], outline=STAMP, width=3)
    f_stamp = ImageFont.truetype(fonts["serif"], 22)
    d.text((sx, sy), "반씩", font=f_stamp, fill=STAMP, anchor="mm")

    img.save(out_path, "PNG", optimize=True)


def render_all(snapshot: dict, content: dict, out_dir: Path, base_url: str, brand_files: dict) -> dict:
    """Return mapping of og relative paths keyed by: home, situation:<id>, cat:<key>, brand:<key>:<rank>, guide."""
    fonts = font_paths()
    week = snapshot["week_start"]
    edition = snapshot["edition"]
    host = base_url.replace("https://", "").rstrip("/")
    foot_r = host
    out: dict = {}

    def emit(key: str, filename: str, **kw):
        rel = f"og/{filename}"
        render_og(out_dir / rel, fonts=fonts, footer_right=foot_r, **kw)
        out[key] = rel

    emit("home", "og-home.png",
         kicker="기숙사·자취 첫 입주 전날 밤",
         title="반씩 살기 — 3분 만에 쓰는 방 규칙 합의서",
         sub="생활 패턴 8가지를 고르면 부딪히는 3곳, 타협 규칙, 서명란 있는 합의서와 당번표를 바로 만들어요.",
         footer_left=f"GenRank.com 실측 · {week} (제{edition}주)")

    for area in content["areas"]:
        emit(f"situation:{area['id']}", f"og-situation-{area['id']}.png",
             kicker="상황별 방 규칙",
             title=area["seoTitle"].split(" — ")[0],
             sub=area["seoDescription"],
             footer_left=f"GenRank.com 실측 · {week}")

    cats = {c["key"]: c for c in snapshot["categories"]}
    for c in snapshot["categories"]:
        top = c["brands"][0]
        emit(f"cat:{c['key']}", f"og-cat-{c['key']}.png",
             kicker=f"GenRank 실측 · {week}",
             title=f"{c['name']} 순위",
             sub=f"1위 {top['name']} · 이번 주 GenRank.com 실측 상위 {len(c['brands'])}개 브랜드",
             footer_left="출처: GenRank.com")
        for b in c["brands"]:
            fname = brand_files[(c["key"], b["rank"])]
            emit(f"brand:{c['key']}:{b['rank']}", f"og-brand-{c['key']}-{b['rank']}.png",
                 kicker=f"GenRank 실측 · {c['name']}",
                 title=b["name"],
                 sub=f"{c['name']} {b['rank']}위 · 지수 {b['score']:.1f} · 측정 주 {week}",
                 footer_left="출처: GenRank.com", title_serif=True)

    emit("guide", "og-guide.png",
         kicker="사용 안내",
         title="3분 합의서 쓰는 방법",
         sub="로그인도 서버도 없이, 답을 링크에 담아 룸메와 나누는 방법을 안내해요.",
         footer_left=f"GenRank.com 실측 · {week}")

    emit("court", "og-court.png",
         kicker="10초 갈등 판결소 · GenRank 실측 증거 판결",
         title="싸울 때마다 10초 만에 여는 방 규칙 판결 영수증",
         sub="사건 6종을 GenRank.com 실측 수치로 판결하고, 절취선·문서 번호·붉은 직인 「판결 확정」이 들어간 판결 영수증 PNG(1080×1350)로 저장해요.",
         footer_left=f"GenRank.com 실측 · {week} (제{edition}주)")
    return out
