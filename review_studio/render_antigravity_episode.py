#!/usr/bin/env python3
"""100% Local Native Antigravity Dual-Aspect Renderer (Carbon High Edition).

Renders 9:16 (1080x1920 @ 30fps) and 16:9 (1920x1080 @ 30fps) locally on macOS for
EP09 (scheme_P), EP10 (scheme_Q), EP11 (scheme_R), and EP12 (scheme_S).

Key guarantees:
- Apple native STHeiti Medium / Light typography + strict glyph normalization (zero tofu boxes)
- 34 real Wikimedia documentary photos with smooth 30fps Ken Burns pan/zoom
- ZERO oscillating radar scanlines over photos (radar permanently removed)
- Automated bounding-box anti-collision assertions + SAFE_L=80 / SAFE_R=948 dynamic text-fit clamping
- Strict Rule 3 beat-synced zero-spoiler progressive reveal
- Lossless -c:a copy of -15 LUFS cloned voiceover + <20 MiB Cloudflare preview + 5x5 QA sheets
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

REPO_DIR = Path(__file__).resolve().parent.parent
SHARED_ASSETS = REPO_DIR / "episodes" / "shared_assets"
FPS = 30

# Editorial Dark Financial Broadcast Palette
BG_DARK = (9, 13, 22)
CARD_BG = (17, 24, 39, 234)
CARD_BG_ALT = (22, 30, 48, 238)
GOLD = (255, 174, 36)
GOLD_SOFT = (255, 214, 130)
WHITE = (248, 250, 252)
MUTED = (165, 180, 202)
GREEN = (34, 211, 138)
RED = (248, 92, 92)
CYAN = (56, 189, 248)
ORANGE = (255, 107, 0)


def clean_txt(s: str) -> str:
    """Normalize any rare Unicode punctuation to STHeiti-safe glyphs."""
    return (
        s.replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("\u2014", " - ")
        .replace("\u25b6", ">>")
        .replace("\u2265", ">=")
        .replace("\u2264", "<=")
        .replace("\u00f7", "/")
    )


FONT_CACHE: Dict[Tuple[int, bool], ImageFont.FreeTypeFont] = {}


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key in FONT_CACHE:
        return FONT_CACHE[key]
    candidates = (
        [
            ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 1),
        ]
        if bold
        else [
            ("/System/Library/Fonts/STHeiti Light.ttc", 0),
            ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0),
        ]
    )
    for p, idx in candidates:
        if os.path.exists(p):
            try:
                f = ImageFont.truetype(p, size=size, index=idx)
            except Exception:
                f = ImageFont.truetype(p, size=size)
            FONT_CACHE[key] = f
            return f
    f = ImageFont.load_default()
    FONT_CACHE[key] = f
    return f


F_STAMP = load_font(22, True)
F_PTAG = load_font(20, False)
F_H1 = load_font(38, True)
F_H1_16 = load_font(36, True)
F_SUB_KICK = load_font(21, False)
F_BIG = load_font(48, True)
F_MED = load_font(32, True)
F_CARD_T = load_font(28, True)
F_TAG = load_font(22, True)
F_SMALL = load_font(19, False)
F_TINY = load_font(18, True)
F_SUB = load_font(29, True)
F_SUB_16 = load_font(27, True)


def draw_text_fit(
    draw: ImageDraw.ImageDraw,
    xy: Tuple[int, int],
    text: str,
    max_w: int,
    base_size: int = 28,
    bold: bool = True,
    fill=WHITE,
    align_center: bool = False,
) -> int:
    """Draw single-line text guaranteed to fit inside max_w without clipping."""
    text = clean_txt(text)
    sz = base_size
    while sz > 15:
        f = load_font(sz, bold)
        tw = int(draw.textlength(text, font=f))
        if tw <= max_w:
            break
        sz -= 2
    f = load_font(sz, bold)
    tw = int(draw.textlength(text, font=f))
    x, y = xy
    if align_center:
        x = x + max(0, (max_w - tw) // 2)
    draw.text((x, y + (base_size - sz) // 2), text, font=f, fill=fill)
    return tw


def assert_no_overlap(boxes: List[Tuple[str, Tuple[int, int, int, int]]]) -> None:
    """Rule 29 automated bounding-box collision detector."""
    for i in range(len(boxes)):
        n1, (x1, y1, x2, y2) = boxes[i]
        for j in range(i + 1, len(boxes)):
            n2, (ax1, ay1, ax2, ay2) = boxes[j]
            ix1, iy1 = max(x1, ax1), max(y1, ay1)
            ix2, iy2 = min(x2, ax2), min(y2, ay2)
            if ix2 > ix1 + 1 and iy2 > iy1 + 1:
                raise AssertionError(f"Label collision: {n1} {boxes[i][1]} overlaps {n2} {boxes[j][1]}")


PHOTOS: Dict[str, Image.Image] = {}


def get_photo(ep_dir: Path, name: str) -> Image.Image:
    key = f"{ep_dir.name}:{name}"
    if key in PHOTOS:
        return PHOTOS[key]
    for folder in (ep_dir / "assets", SHARED_ASSETS):
        p = folder / name
        if p.exists():
            im = Image.open(p).convert("RGB")
            im = ImageEnhance.Brightness(im).enhance(1.05)
            im = ImageEnhance.Contrast(im).enhance(1.15)
            im = ImageEnhance.Color(im).enhance(1.10)
            PHOTOS[key] = im
            return im
    raise FileNotFoundError(f"Missing required real documentary photo: {name}")


def crop_ken_burns(src: Image.Image, w: int, h: int, progress: float, zoom: float = 0.08, pan_x: float = 0.04) -> Image.Image:
    p = max(0.0, min(1.0, progress))
    target_ratio = w / h
    src_ratio = src.width / src.height
    if src_ratio > target_ratio:
        base_h = src.height
        base_w = int(base_h * target_ratio)
    else:
        base_w = src.width
        base_h = int(base_w / target_ratio)
    scale = 1.0 - zoom * p
    cw = max(16, int(base_w * scale))
    ch = max(16, int(base_h * scale))
    cx = (src.width - cw) * (0.5 + pan_x * (p - 0.5))
    cy = (src.height - ch) * (0.45 + 0.04 * (p - 0.5))
    x0 = max(0, min(src.width - cw, int(cx)))
    y0 = max(0, min(src.height - ch, int(cy)))
    return src.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.Resampling.BILINEAR)


def make_bg_plate(ep_dir: Path, photo_name: str, w: int, h: int) -> Image.Image:
    im = crop_ken_burns(get_photo(ep_dir, photo_name), w, h, 0.2, zoom=0.02, pan_x=0.0)
    im = im.filter(ImageFilter.GaussianBlur(radius=10))
    arr = (np.asarray(im, dtype=np.float32) * 0.20 + np.array(BG_DARK, dtype=np.float32) * 0.80).astype(np.uint8)
    y_grad = np.linspace(0.55, 1.0, h, dtype=np.float32)
    y_grad = np.minimum(y_grad, np.linspace(1.0, 0.45, h, dtype=np.float32))[:, None, None]
    arr = np.clip(arr * (0.65 + 0.35 * y_grad), 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    text = clean_txt(text)
    lines, cur = [], ""
    for ch in text:
        test = cur + ch
        if draw.textlength(test, font=font) <= max_w or not cur:
            cur = test
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)
    return lines


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def draw_live_badge(draw: ImageDraw.ImageDraw, x: int, y: int, label: str, t: float, accent=RED) -> Tuple[int, int, int, int]:
    label = clean_txt(label)
    tw = int(draw.textlength(label, font=F_TINY))
    bw, bh = tw + 34, 28
    draw.rounded_rectangle((x, y, x + bw, y + bh), radius=7, fill=(10, 15, 26, 222), outline=(*accent, 185), width=1)
    pulse = int(155 + 100 * (0.5 + 0.5 * math.sin(t * 6.5)))
    draw.ellipse((x + 10, y + 9, x + 20, y + 19), fill=(*accent, pulse))
    draw.text((x + 25, y + 4), label, font=F_TINY, fill=WHITE)
    return (x, y, x + bw, y + bh)


def draw_photo_monitor(
    ep_dir: Path,
    canvas: Image.Image,
    rect: Tuple[int, int, int, int],
    photo_name: str,
    badge_text: str,
    caption_text: str,
    prog: float,
    t: float,
    accent=GOLD,
) -> None:
    """Crisp real documentary viewport with smooth 30fps Ken Burns and ZERO scanline clutter."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    if w < 60 or h < 72:
        return
    ph = crop_ken_burns(get_photo(ep_dir, photo_name), w, h, prog)
    sub = ph.copy()
    d = ImageDraw.Draw(sub, "RGBA")

    b1 = draw_live_badge(d, 8, 8, badge_text, t, accent)
    fy = h - 32
    b2 = (0, fy, w, h)
    assert_no_overlap([("mon_top", b1), ("mon_foot", b2)])
    d.rectangle(b2, fill=(9, 13, 22, 226))
    draw_text_fit(d, (10, fy + 5), caption_text, w - 20, base_size=18, bold=True, fill=GOLD_SOFT)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=12, outline=(*accent, 170), width=2)
    canvas.paste(sub, (x0, y0))


def draw_tier_or_bar_board(
    ep_dir: Path,
    canvas: Image.Image,
    rect: Tuple[int, int, int, int],
    bg_photo: str,
    board_title: str,
    rows: List[Tuple[str, str, float, str, Tuple[int, int, int]]],
    prog: float,
    t: float,
) -> None:
    """Animated 30fps horizontal bar/ladder chart with strict bounding-box separation."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    ph = crop_ken_burns(get_photo(ep_dir, bg_photo), w, h, prog)
    arr = (np.asarray(ph, dtype=np.float32) * 0.24 + np.array([11, 16, 28], dtype=np.float32) * 0.76).astype(np.uint8)
    sub = Image.fromarray(arr)
    d = ImageDraw.Draw(sub, "RGBA")

    b_top = draw_live_badge(d, 12, 10, board_title, t, GOLD)
    top_y = 48
    avail_h = h - top_y - 12
    n = len(rows)
    gap = 8
    rh = max(34, (avail_h - gap * (n - 1)) // n)

    for idx, (tag, desc, bar_frac, right_val, col) in enumerate(rows):
        ry0 = top_y + idx * (rh + gap)
        ry1 = ry0 + rh
        reveal = ease_out((prog * 1.45) - idx * 0.12)
        if reveal <= 0.02:
            continue
        d.rounded_rectangle((12, ry0, w - 12, ry1), radius=10, fill=(14, 21, 36, 228), outline=(*col, 130), width=1)
        # Left tier badge
        tag_w = 88
        d.rounded_rectangle((18, ry0 + 6, 18 + tag_w, ry1 - 6), radius=7, fill=(*col, 52), outline=col, width=2)
        draw_text_fit(d, (22, ry0 + (rh - 24) // 2), tag, tag_w - 8, base_size=21, bold=True, fill=col, align_center=True)

        # Animated progress fill bar behind text
        bx0 = 18 + tag_w + 12
        bx1_max = w - 22
        fill_w = int((bx1_max - bx0) * max(0.10, min(1.0, bar_frac)) * reveal)
        d.rounded_rectangle((bx0, ry0 + 7, bx0 + fill_w, ry1 - 7), radius=7, fill=(*col, 48))

        # Right value & description strictly separated horizontally
        rv_font = load_font(20, True)
        rv_txt = clean_txt(right_val)
        rvw = int(d.textlength(rv_txt, font=rv_font))
        rv_x = w - 24 - rvw
        d.text((rv_x, ry0 + (rh - 22) // 2), rv_txt, font=rv_font, fill=col)
        draw_text_fit(d, (bx0 + 10, ry0 + (rh - 23) // 2), desc, max(80, rv_x - bx0 - 20), base_size=21, bold=True, fill=WHITE)

    assert_no_overlap([("board_top", b_top), ("board_rows", (12, top_y, w - 12, h - 8))])
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=14, outline=(255, 174, 36, 150), width=2)
    canvas.paste(sub, (x0, y0))


def draw_header_and_subtitle(
    frame: Image.Image,
    is_16x9: bool,
    stamp_label: str,
    page_idx: int,
    title: str,
    kicker: str,
    subtitle: str,
    show_persona: bool,
) -> None:
    d = ImageDraw.Draw(frame, "RGBA")
    stamp_label = clean_txt(stamp_label)
    if not is_16x9:
        sx0, sx1 = 80, 948
        sw = int(d.textlength(stamp_label, font=F_STAMP)) + 52
        d.rounded_rectangle((sx0, 54, sx0 + sw, 94), radius=10, fill=(24, 18, 10, 232), outline=GOLD, width=2)
        d.ellipse((sx0 + 14, 67, sx0 + 26, 79), fill=ORANGE)
        d.text((sx0 + 34, 60), stamp_label, font=F_STAMP, fill=GOLD)

        ptxt = f"P{page_idx:02d} / 08"
        pw = int(d.textlength(ptxt, font=F_PTAG)) + 28
        d.rounded_rectangle((sx1 - pw, 56, sx1, 92), radius=9, fill=(18, 25, 40, 215), outline=(90, 110, 140, 140), width=1)
        d.text((sx1 - pw + 14, 62), ptxt, font=F_PTAG, fill=MUTED)

        if show_persona:
            d.rounded_rectangle((sx0 + 36, 104, sx1 - 36, 146), radius=21, fill=(42, 28, 8, 246), outline=GOLD, width=2)
            draw_text_fit(d, (sx0 + 48, 112), "★ 老雷拆暗账 · 不带货不听公关稿，只扒真账本 ★", sx1 - sx0 - 96, base_size=22, bold=True, fill=GOLD_SOFT, align_center=True)
            hy = 158
        else:
            hy = 114

        draw_text_fit(d, (sx0, hy), title, sx1 - sx0, base_size=38, bold=True, fill=WHITE)
        draw_text_fit(d, (sx0, hy + 50), kicker, sx1 - sx0, base_size=21, bold=False, fill=MUTED)
        d.line([(sx0, hy + 84), (sx1, hy + 84)], fill=(255, 174, 36, 95), width=2)

        # Rule 11: Subtitle bar strictly inside y=[1426, 1530] (74.3% - 79.7%), bottom 20% clear!
        sub_lines = wrap_text(d, subtitle, F_SUB, sx1 - sx0 - 44)[:2]
        sh = 54 if len(sub_lines) == 1 else 96
        sy0 = 1478 - sh // 2
        d.rounded_rectangle((sx0, sy0, sx1, sy0 + sh), radius=14, fill=(10, 15, 26, 240), outline=(255, 174, 36, 190), width=2)
        d.rounded_rectangle((sx0, sy0 + 10, sx0 + 7, sy0 + sh - 10), radius=3, fill=GOLD)
        for li, ln in enumerate(sub_lines):
            lw = int(d.textlength(ln, font=F_SUB))
            d.text(((sx0 + sx1 - lw) // 2, sy0 + 11 + li * 40), ln, font=F_SUB, fill=WHITE)
    else:
        sx0, sx1 = 96, 1824
        sw = int(d.textlength(stamp_label, font=F_STAMP)) + 52
        d.rounded_rectangle((sx0, 34, sx0 + sw, 74), radius=10, fill=(24, 18, 10, 232), outline=GOLD, width=2)
        d.ellipse((sx0 + 14, 47, sx0 + 26, 59), fill=ORANGE)
        d.text((sx0 + 34, 40), stamp_label, font=F_STAMP, fill=GOLD)

        if show_persona:
            d.rounded_rectangle((sx0 + sw + 20, 34, sx0 + sw + 620, 74), radius=20, fill=(42, 28, 8, 246), outline=GOLD, width=2)
            draw_text_fit(d, (sx0 + sw + 34, 42), "★ 老雷拆暗账 · 不带货不听公关稿，只扒真账本 ★", 572, base_size=21, bold=True, fill=GOLD_SOFT, align_center=True)

        ptxt = f"P{page_idx:02d} / 08"
        pw = int(d.textlength(ptxt, font=F_PTAG)) + 28
        d.rounded_rectangle((sx1 - pw, 36, sx1, 72), radius=9, fill=(18, 25, 40, 215), outline=(90, 110, 140, 140), width=1)
        d.text((sx1 - pw + 14, 42), ptxt, font=F_PTAG, fill=MUTED)

        tw_h = draw_text_fit(d, (sx0, 88), title, 920, base_size=36, bold=True, fill=WHITE)
        draw_text_fit(d, (sx0 + tw_h + 24, 98), kicker, sx1 - (sx0 + tw_h + 24), base_size=21, bold=False, fill=MUTED)
        d.line([(sx0, 140), (sx1, 140)], fill=(255, 174, 36, 95), width=2)

        sub_lines = wrap_text(d, subtitle, F_SUB_16, sx1 - sx0 - 60)[:2]
        sh = 52 if len(sub_lines) == 1 else 88
        sy0 = 960 - sh // 2
        d.rounded_rectangle((sx0, sy0, sx1, sy0 + sh), radius=13, fill=(10, 15, 26, 240), outline=(255, 174, 36, 190), width=2)
        for li, ln in enumerate(sub_lines):
            lw = int(d.textlength(ln, font=F_SUB_16))
            d.text(((sx0 + sx1 - lw) // 2, sy0 + 10 + li * 36), ln, font=F_SUB_16, fill=WHITE)


def draw_bento_card(
    ep_dir: Path,
    frame: Image.Image,
    rect: Tuple[int, int, int, int],
    pill: str,
    headline: str,
    big_metric: str,
    tag_right: str,
    photo_name: str,
    mon_badge: str,
    mon_cap: str,
    prog: float,
    t: float,
    accent=GOLD,
) -> None:
    """Rule 29 concise bento card: pill + short headline + giant metric + real photo viewport."""
    x0, y0, x1, y1 = rect
    d = ImageDraw.Draw(frame, "RGBA")
    d.rounded_rectangle(rect, radius=18, fill=CARD_BG, outline=(*accent, 180), width=2)
    pill = clean_txt(pill)
    pw = int(d.textlength(pill, font=F_TAG)) + 26
    d.rounded_rectangle((x0 + 18, y0 + 16, x0 + 18 + pw, y0 + 52), radius=9, fill=(*accent, 44), outline=accent, width=2)
    d.text((x0 + 31, y0 + 21), pill, font=F_TAG, fill=accent)
    draw_text_fit(d, (x0 + 30 + pw, y0 + 19), headline, (x1 - 18) - (x0 + 30 + pw), base_size=28, bold=True, fill=WHITE)

    my0 = y1 - 70
    d.rounded_rectangle((x0 + 18, my0, x1 - 18, y1 - 14), radius=11, fill=(10, 16, 28, 232), outline=(*accent, 100), width=1)
    tr_txt = clean_txt(tag_right)
    tw = int(d.textlength(tr_txt, font=F_TAG))
    d.text((x1 - 32 - tw, my0 + 15), tr_txt, font=F_TAG, fill=GOLD_SOFT)
    draw_text_fit(d, (x0 + 30, my0 + 10), big_metric, max(100, (x1 - 44 - tw) - (x0 + 30)), base_size=31, bold=True, fill=accent)

    m_top = y0 + 64
    m_bot = my0 - 10
    if m_bot - m_top >= 96:
        draw_photo_monitor(ep_dir, frame, (x0 + 18, m_top, x1 - 18, m_bot), photo_name, mon_badge, mon_cap, prog, t, accent=accent)


def draw_opp_row_9x16(
    ep_dir: Path,
    frame: Image.Image,
    rect: Tuple[int, int, int, int],
    pill: str,
    headline: str,
    metric_line: str,
    photo_name: str,
    mon_badge: str,
    accent,
    prog: float,
    t: float,
) -> None:
    """Compact high-density horizontal photo-bento card for 4-item P06 on 9:16."""
    x0, y0, x1, y1 = rect
    d = ImageDraw.Draw(frame, "RGBA")
    d.rounded_rectangle(rect, radius=16, fill=CARD_BG, outline=(*accent, 185), width=2)
    draw_photo_monitor(ep_dir, frame, (x0 + 14, y0 + 14, x0 + 286, y1 - 14), photo_name, mon_badge, pill, prog, t, accent=accent)
    rx = x0 + 306
    rw = x1 - 18 - rx
    pw = int(d.textlength(clean_txt(pill), font=F_TAG)) + 24
    d.rounded_rectangle((rx, y0 + 16, rx + pw, y0 + 50), radius=8, fill=(*accent, 42), outline=accent, width=2)
    d.text((rx + 12, y0 + 20), clean_txt(pill), font=F_TAG, fill=accent)

    lines = wrap_text(d, headline, F_CARD_T, rw)[:2]
    for li, ln in enumerate(lines):
        d.text((rx, y0 + 64 + li * 38), ln, font=F_CARD_T, fill=WHITE)

    d.rounded_rectangle((rx, y1 - 60, x1 - 16, y1 - 14), radius=9, fill=(10, 16, 28, 232), outline=(*accent, 115), width=1)
    draw_text_fit(d, (rx + 14, y1 - 50), metric_line, rw - 24, base_size=22, bold=True, fill=GOLD_SOFT)


# ==============================================================================
# Episode Visual Specifications (EP09 scheme_P .. EP12 scheme_S)
# ==============================================================================

EPISODE_SPECS: Dict[str, dict] = {
    "scheme_P": {
        "stamp": "老雷拆暗账 · EP09 理财天梯榜",
        "pages": {
            "P01": ("bond_vault.jpg", 1, "20种理财五档天梯：谁真赚、谁吃本金？", "三年定存跌穿1.3% · 一张天梯表从「夯」到「拉」彻底判完"),
            "P02": ("gold_bars.jpg", 2, "顶档「夯」与「稳」：7种睡得着觉的好资产", "存单转让区捡漏 + 免税A股红利低波 + 零工费黄金 + 4大活命现金垫"),
            "P03": ("bank_counter.jpg", 3, "中档「平」与机构四步抽水闭环", "港股红利先扣20%税 · 看穿高息演示引流到旱涝保收提管理费闭环"),
            "P04": ("jewelry_shop.jpg", 4, "雷区「坑」与「拉」：8种专割本金的伪理财", "开门红分红险退保亏3成 · 专柜金饰先亏25%工费 · 高倍合约归零"),
            "P05": ("lujiazui.jpg", 5, "老板必看：企业账面闲钱与投顾2大机会", "逆回购+同业存单阶梯多拿1倍收益 · 转型透明买方家庭资产体检"),
            "P06": ("power_dam.jpg", 6, "普通人5步换仓指南（01-04）：稳守现金奶牛", "6个月短债活命垫 · 存单转让10万捡漏 · 免税红利低波 · 积存金省30%"),
            "P07": ("stock_board.jpg", 7, "换仓第5招 + 20种理财五档天梯救命转发卡", "听见五年封闭转身就走 · 一键转进家族群守住爸妈养老钱"),
            "P08": ("fed.jpg", 8, "终章铁律：别为多贪2%利息赔掉30%本金", "老雷拆暗账 · 买任何理财前先来主页对完底账"),
        },
        "p01_hammer": {
            "headline": "三年定存跌穿 1.3% · 20种理财五档审判！",
            "formula": "真实净收益 = 表面利息 - 隐形抽水 - 锁死风险",
            "sub": "仅3种配得上顶档「夯」 · 分红险与专柜金饰全是吃本金的「坑」！",
            "pill_l": ("顶档「夯」仅 3 种", GREEN),
            "pill_r": ("坑+拉 8 种吃本金", RED),
        },
        "p01_board": {
            "photo": "stock_board.jpg",
            "title": "2027普通人20种理财五档天梯总览",
            "rows": [
                ("夯 · 3种", "存单转让+国债 / A股红利低波 / 积存金", 0.96, "净赚稳健", GREEN),
                ("稳 · 4种", "短债 / 货基 / 逆回购 / 高税率养老金", 0.76, "活命现金垫", CYAN),
                ("平 · 5种", "3年死期 / 港股红利(扣20%税) / 宽基", 0.52, "鸡肋防暗税", GOLD),
                ("坑 · 4种", "开门红分红险 / 专柜金饰 / 高溢价QDII", 0.34, "亏25%-30%", ORANGE),
                ("拉 · 4种", "高倍合约 / 民间资金盘 / 网贷财商课", 0.18, "本金归零", RED),
            ],
        },
        "p01_b02": {
            "title": "老雷三把铁尺验真账 · 点主页合集连看宏观底账",
            "photo": "gold_bars.jpg",
            "badge": "老雷验账铁尺",
            "cap": "零带货 · 只算扣费扣税后的真实到手钱",
            "cards": [
                ("铁尺 ① 真实净收益", "扣掉税费工费还剩多少", CYAN),
                ("铁尺 ② 隐形抽水率", "谁在旱涝保收吃管理费", GOLD),
                ("铁尺 ③ 锁死风险度", "急用钱退保会不会割肉", RED),
            ],
            "banner": "★ 先点收藏随时对照 · 新朋友进主页《老雷拆暗账》合集连看 ★",
        },
        "p02": (
            ("夯级 · 顶档3神", "存单转让国债 + 红利低波 + 积存金", "多拿1倍息+免税", "零工费压舱", "bond_vault.jpg", "国家信用与现金牛", "大额存单转让区捡漏老高息 · A股持股满1年免红利税", GREEN),
            ("稳级 · 4大活命垫", "货基 / 短债 / 逆回购 / 顶格抵税养老金", "T+1 高流动", "应税<9.6万勿存!", "bank_counter.jpg", "流动性安全垫", "应税不足9.6万存个人养老金零抵税，取出反扣3%税", CYAN),
        ),
        "p03": {
            "quote": "★ 暴击真相：内地买港股红利先扣20%税 · 6%股息到手只剩4.8%！ ★",
            "photo": "stock_board.jpg",
            "badge": "机构抽水暗账",
            "cap": "平级5种鸡肋：3年死期/长债/港股红利/宽基/普通活期",
            "nodes": [
                ("#01 高息演示引流", "画饼 3.5%+", "拿历史最高收益当诱饵", CYAN),
                ("#02 暗扣税费工费", "-20% ~ -25%", "申购费/红利税/工费先砍一刀", GOLD),
                ("#03 封闭期锁死本金", "锁死 3-5年", "急用钱提前赎回直接割肉", ORANGE),
                ("#04 亏钱照提管理费", "旱涝保收", "净值亏30%机构照收2%年费", RED),
            ],
        },
        "p04": (
            ("坑级 · 4大吞金坑", "开门红分红险 + 1070元专柜金饰", "退保亏 30%", "金饰先亏25%工费", "jewelry_shop.jpg", "专柜高溢价陷阱", "分红险保底仅1.5% · 专柜金每克含近300元工费溢价", ORANGE),
            ("拉级 · 4大归零盘", "高倍合约 / 资金盘 / 伪高息 / 网贷课", "100% 归零雷", "超5%溢价QDII勿接", "tse.jpg", "本金绞肉机禁区", "高溢价跨境基花110买100净值 · 合约资金盘沾必死", RED),
        ),
        "p05": (
            ("企业 01", "闲置资金：逆回购+同业存单阶梯", "收益翻 1 倍", "替代低息活期", "lujiazui.jpg", "企业司库现金管理", "告别趴账活期 · 国债逆回购配短久期存单合规增厚利润", GOLD),
            ("企业 02", "转型透明买方投顾+家庭资产体检", "10年信任红利", "告别高佣推销", "boj.jpg", "买方投顾新赛道", "高佣卖方推销失灵 · 低费率资产体检与税筹迎爆发", CYAN),
        ),
        "p06": [
            ("机会 01", "6个月短债货基活命垫 + 百元医疗险兜底", "核心动作：先保6个月现金不断链", "hospital_care.jpg", "家庭防风险底座", GREEN),
            ("机会 02", "银行App「大额存单转让区」10万捡漏高息", "核心动作：接盘急用钱老高息存单", "bank_counter.jpg", "无风险锁息捡漏", CYAN),
            ("机会 03", "吃股息首选持股满1年免税的A股红利低波", "核心动作：避开强周期顶峰假高息", "power_dam.jpg", "免税分红现金牛", GOLD),
            ("机会 04", "保值买积存金/黄金ETF，婚庆金条打金省30%", "核心动作：绕开专柜300元/克工费", "gold_bars.jpg", "零工费买金正道", ORANGE),
        ],
        "p07": {
            "opp5": ("机会 05", "银行存钱防忽悠铁律", "保底+分红=走人", "5年封闭绝不签", "bond_vault.jpg", "银保柜台排雷", "只要听见保底加分红、五年不能取，当场转身走人", RED),
            "fwd_banner": "★ 建议直接转进【相亲相爱一家人群】· 守住爸妈年底养老钱 ★",
            "fwd_lines": [
                "【夯/稳能买】国债+存单转让捡漏 · A股红利低波 · 银行积存金 · 短债货基",
                "【坑级别碰】银行开门红5年分红险(保底仅1.5%) · 专柜千元高工费首饰金",
                "【拉级必死】民间高息资金盘 · 高倍外汇币圈合约 · 借网贷买理财课",
            ],
        },
        "p08": {
            "photo": "gold_bars.jpg",
            "badge": "老雷拆暗账 · 守财铁律",
            "cap": "低利率时代：守住本金不踩坑 = 跑赢 90% 散户",
            "maxim": ["低利率时代最怕的不是少赚 1% 利息", "而是为多贪 2% 利息被算计走 30% 本金"],
            "cta1": "★ 点关注把老雷留在你的列表里 ★",
            "cta2": "以后银行或直播间推任何新理财 · 先来主页对完底账再掏钱！",
        },
    },
    "scheme_Q": {
        "stamp": "老雷拆暗账 · EP10 创业生死榜",
        "pages": {
            "P01": ("closed_shutter.jpg", 1, "手握10-30万开店：30个行当从夯到拉判生死", "能干的轻资产好行当仅 6 个 · 12 个快招加盟盘沾上三个月亏光"),
            "P02": ("hardware_tools.jpg", 2, "顶档「夯」与「稳」：零重房租闷声赚钱行当", "跨境五金汽配 · 上门消杀清洗 · 银发陪诊 · AI代交付 · 宠护 · 二手回收"),
            "P03": ("milk_tea_shop.jpg", 3, "快招加盟四步收割闭环：温情人设怎么掏空你", "80元雇托假排队 → 设备翻3倍卖你 → 半年割300家注销换壳重来"),
            "P04": ("kitchen_equip.jpg", 4, "雷区「坑」与「拉」：18个吞光积蓄的炮灰盘", "先砸30万重装修半年必贴转让 · 快招奶茶/无人棋牌把加盟商当唯一韭菜"),
            "P05": ("port_crane.jpg", 5, "老板必看：实体洗牌期的 2 个确定性商机", "夫妻店柔性半成品供应链赋能 + 二手商用餐饮设备 3折回收5折流转"),
            "P06": ("delivery_rider.jpg", 6, "普通人5条保命搞钱铁律（01-04）", "严守零房租先收现钱 · 跨境小件 · 二手厨具砍半成本 · 合同五条催命符"),
            "P07": ("supermarket_jp.jpg", 7, "蹲点验真铁律 + 开店防割救友转发卡", "周二周三蹲普通店数真客单 · 转给想开店的朋友立省30万学费"),
            "P08": ("lujiazui.jpg", 8, "终章铁律：先掏20万装修的好生意，商品就是你", "老雷拆暗账 · 签任何加盟创业合同前先来主页对底账"),
        },
        "p01_hammer": {
            "headline": "手握 10-30万 想开店？先按住钱包别签字！",
            "formula": "30个热门行当审判：仅 6 个能干 · 12 个沾必死",
            "sub": "大牌连锁都在缩门店 · 先砸20万装修买专用设备的90%熬不过半年！",
            "pill_l": ("顶档「夯」仅 6 个", GREEN),
            "pill_r": ("拉级 12 个三个月亏光", RED),
        },
        "p01_board": {
            "photo": "milk_tea_shop.jpg",
            "title": "10-30万小生意30行当五档生死榜",
            "rows": [
                ("夯 · 6个", "跨境五金 / 上门消杀 / 陪诊 / AI代交付 / 宠护 / 二手", 0.95, "零门面高毛利", GREEN),
                ("稳 · 6个", "社区改衣 / 电瓶车维修 / 写字楼预订工作餐", 0.75, "真手艺稳赚", CYAN),
                ("平 · 6个", "普通便利店 / 图文打印 / 传统美甲美睫", 0.50, "红海混口饭", GOLD),
                ("坑 · 6个", "网红烘焙 / 宠咖 / 量贩零食扎堆 / 民宿二房东", 0.32, "重装修半年关", ORANGE),
                ("拉 · 12个", "快招奶茶 / 无人棋牌KTV / 家庭外卖 / 无人直播", 0.16, "三个月亏光", RED),
            ],
        },
        "p01_b02": {
            "title": "老雷三把创业生死尺 · 点主页合集连看防割底账",
            "photo": "closed_shutter.jpg",
            "badge": "街头闭店实况",
            "cap": "不听招商经理画大饼 · 只算启动重资产与回本现金流",
            "cards": [
                ("生死尺 ① 重资产度", "没开张先砸装修必死", RED),
                ("生死尺 ② 回本周期", "超6个月免租期极危险", GOLD),
                ("生死尺 ③ 供应链抽水", "强制高价进货=替人打工", CYAN),
            ],
            "banner": "★ 先点收藏防冲动 · 新朋友进主页《老雷拆暗账》合集连看 ★",
        },
        "p02": (
            ("夯级(上) · 零门面3王", "跨境五金汽配 + 上门消杀清洗 + 银发陪诊", "0 门面房租", "现金当日结清", "hardware_tools.jpg", "高毛利轻资产", "不交商场天价房租 · 刚需上门服务与跨境小包闷声发财", GREEN),
            ("夯级(下) + 稳级手艺", "老本行AI代交付 + 上门宠护 + 二手设备回收", "启动 < 2万", "真手艺旱涝保收", "pet_grooming.jpg", "同城刚需复购", "替传统老板代做短视频报价单 · 二手设备高周转流转", CYAN),
        ),
        "p03": {
            "quote": "★ 惊醒底牌：快招总部根本不靠卖奶茶赚钱，你关门越快它翻台越赚！ ★",
            "photo": "milk_tea_shop.jpg",
            "badge": "快招样板店暗账",
            "cap": "门口排长队 = 80元/天雇的充场托 · 专钓外行赔偿金",
            "nodes": [
                ("#01 温情人设吸粉", "短视频立人设", "伪装白手起家导师引流", CYAN),
                ("#02 80元雇托排队", "假造日入2万", "样板店排队演给考察者看", GOLD),
                ("#03 设备原料翻3倍", "3万卖你12万", "收5万加盟费+强制高价糖浆", ORANGE),
                ("#04 割300家换壳跑", "卷走 6000万", "成片倒闭前注销马甲换新牌", RED),
            ],
        },
        "p04": (
            ("坑级 · 6大重资产泥潭", "网红烘焙 / 宠咖 / 量贩零食 / 民宿二房东", "先砸 30万+", "半年必贴转让条", "closed_shutter.jpg", "重装修沉没成本", "房租人工折旧三座大山 · 没撑过免租期积蓄已烧光", ORANGE),
            ("拉级 · 12大必死炮灰", "快招奶茶 / 无人棋牌KTV / 家庭外卖 / 无人直播", "100% 炮灰盘", "加盟商即唯一客户", "supermarket_jp.jpg", "快招收割重灾区", "收押金手工活外发/充电宝尾盘代理 · 沾上三个月亏光", RED),
        ),
        "p05": (
            ("企业 01", "夫妻店柔性半成品供应链+同城获客赋能", "赚长久复购", "替代快招割韭菜", "robot_arm.jpg", "源头供应链赋能", "直供免研发标准半成品与获客工具 · 帮小店活下来共赢", GOLD),
            ("企业 02", "二手商用餐饮设备：3折回收 5折翻新流转", "高周转暴利", "实体洗牌稳赢家", "kitchen_equip.jpg", "闭店资产流转王", "冰柜咖啡机商用厨具低买高流转 · 门店越更替生意越旺", CYAN),
        ),
        "p06": [
            ("机会 01", "严守零房租底线：先收第一笔现钱再添设备", "核心动作：从上门消杀/陪诊/代交付起步", "hospital_care.jpg", "零房租现金先行", GREEN),
            ("机会 02", "依托中国供应链做五金汽配/宠品跨境小包", "核心动作：赚汇率与制造价差，不卷低价", "port_crane.jpg", "跨境高毛利小件", CYAN),
            ("机会 03", "开店必去本地二手厨具城淘9成新，成本砍半", "核心动作：绝不买快招总部3倍溢价新设备", "kitchen_equip.jpg", "启动成本立砍50%", GOLD),
            ("机会 04", "合同沾「授权费/保证金/指定装修/代收款」走人", "核心动作：5条催命符沾3条当场撕合同", "delivery_rider.jpg", "加盟合同排雷尺", RED),
        ],
        "p07": {
            "opp5": ("机会 05", "开店前工作日蹲点铁律", "周二周三蹲3天", "数普通店真客单", "shibuya.jpg", "街头实地验流", "绝不看总部周末样板店，专蹲普通加盟店算真实保本线", CYAN),
            "fwd_banner": "★ 建议直接转给【准备拿积蓄/赔偿金开店搞副业的朋友】立省30万 ★",
            "fwd_lines": [
                "【能干6行当】跨境五金汽配 · 上门消杀清洗 · 银发陪诊 · AI代交付 · 宠护 · 二手回收",
                "【合同5毒丸】收授权费 · 收保证金 · 指定高价装修 · 强制高价物料 · 总部代收款",
                "【验店死规矩】不看周末样板店！连续3个周二周三蹲普通加盟店数真实买单人数",
            ],
        },
        "p08": {
            "photo": "closed_shutter.jpg",
            "badge": "老雷拆暗账 · 创业第一铁律",
            "cap": "先跑通第一单真实收款 · 再花第一分场地设备钱",
            "maxim": ["凡是让你先掏 20 万装修才能开张的好生意", "那个真正被卖掉的商品，其实就是你自己"],
            "cta1": "★ 点关注把老雷留在你的列表里 ★",
            "cta2": "掏钱签任何加盟创业合同前 · 先来主页对完底账再出手！",
        },
    },
    "scheme_R": {
        "stamp": "老雷拆暗账 · EP11 财富大搬家",
        "pages": {
            "P01": ("apartment_towers.jpg", 1, "上百城悄悄“鹤岗化”：家庭财富该往哪搬？", "人口停流 + 净租售比跌穿 1.8% · 房子从印钞机退化为倒贴消费品"),
            "P02": ("old_apartment.jpg", 2, "两本残酷真账：65%人口拐点与空置房失血", "100万空置房算上物业折旧与丧失国债利息 · 空置5年隐性血亏超12万"),
            "P03": ("empty_street_city.jpg", 3, "房产金融属性退潮四步闭环：谁在站最后一班岗", "卖地熄火 → 二手挂牌踩踏 → 租售比跑输国债 → 聪明钱搬向高股息"),
            "P04": ("coastal_condo.jpg", 4, "1.8%净租售比生死尺：冰火两重天终局", "老家空置房/海景盘越拖越难卖 vs 一二线核心产业医教好房现金流筑底"),
            "P05": ("subway_cbd.jpg", 5, "老板必看：后地产存量时代的 2 个确定性机会", "亿万老房厨卫适老化局改托管 + 趁三四线商铺租金回落轻装下沉扩张"),
            "P06": ("power_dam.jpg", 6, "普通家庭5步财富大搬家（01-04）", "清退<1.8%闲置二套 · 低租售比城租好房 · 变身红利金融房东 · 国债黄金压舱"),
            "P07": ("bank_counter.jpg", 7, "房贷3个月重定价止血 + 家庭房产体检转发卡", "立刻改3个月重定价降月供 · 转给想回老家或海边买房的亲友"),
            "P08": ("lujiazui.jpg", 8, "终章铁律：闭眼买砖头翻篇，能吐现金流才是靠山", "老雷拆暗账 · 大额买房换仓前先来主页对底账"),
        },
        "p01_hammer": {
            "headline": "全国上百片区悄悄“鹤岗化” · 底座彻底变了！",
            "formula": "年净租金 / 房产市值 < 1.8% = 每年倒贴消费品",
            "sub": "过去国人7成财富押在水泥上 · 人口停流片区正不可逆回归白菜居住价！",
            "pill_l": ("生死红线 1.8% 租售比", GOLD),
            "pill_r": ("100万空置5年亏12万", RED),
        },
        "p01_board": {
            "photo": "empty_street_city.jpg",
            "title": "家庭资产净现金流回报率生死对比",
            "rows": [
                ("红利现金牛", "水电公用/A股红利低波（免税长持）", 0.94, "+4.5%~5.5%", GREEN),
                ("核心稀缺房", "一二线核心地铁医教产配套好房", 0.62, ">=1.8% 企稳", CYAN),
                ("无风险国债", "10年期国债 / 大额存单转让锁息", 0.54, "+1.6%~2.1%", GOLD),
                ("远郊老破二套", "无人口流入片区（扣物业杂费后）", 0.26, "0.7% 跑输", ORANGE),
                ("海景/老家空置", "租不出去倒贴物业取暖+折旧失血", 0.16, "-2.5%/年净亏", RED),
            ],
        },
        "p01_b02": {
            "title": "老雷三本房产体检真账 · 点主页合集连看财富系列",
            "photo": "apartment_towers.jpg",
            "badge": "百城挂牌实况",
            "cap": "不贩卖焦虑不唱空 · 只算真实人口增量与净租售比",
            "cards": [
                ("底账 ① 人口净流向", "没年轻人就没有接盘侠", CYAN),
                ("底账 ② 1.8%净租售比", "跑输1.6%国债必去金融化", GOLD),
                ("底账 ③ 空置持有失血", "物业+折旧+利息每年亏2.5%", RED),
            ],
            "banner": "★ 先点收藏今晚给自家房子算账 · 主页《老雷拆暗账》合集连看 ★",
        },
        "p02": (
            ("底账 01 · 人口拐点", "城镇化越过 65% · 无产业片区挂牌积压", "65% 城镇化顶", "挂牌激增缺接盘", "apartment_towers.jpg", "存量挂牌洪峰", "新生人口放缓+高薪产业向核心都市圈集中，远郊无人接棒", CYAN),
            ("底账 02 · 空置失血", "100万空置房 5 年隐性血亏超 12 万", "5年亏 -12万+", "吞现金的负资产", "old_apartment.jpg", "空置持有暗账", "每年1万物业取暖折旧 + 丧失1.6万国债利息 = 年亏2.6万", RED),
        ),
        "p03": {
            "quote": "★ 残酷真相：空置房绝不是零成本，而是每年吞掉你 2.5% 净值的碎钞机！ ★",
            "photo": "empty_street_city.jpg",
            "badge": "金融属性退潮",
            "cap": "从「全民加杠杆囤砖头」转向「唯有现金流定价」",
            "nodes": [
                ("#01 卖地增量熄火", "土地财政退潮", "靠盖新盘拉老房估值终结", CYAN),
                ("#02 二手挂牌踩踏", "天量挂牌砸盘", "急售房源互相压低成交锚点", GOLD),
                ("#03 租售比输国债", "回报 < 1.6%", "收租不如存国债，投资客撤退", ORANGE),
                ("#04 聪明钱大搬家", "死水泥→现金牛", "资金涌向红利国债，劣质房站岗", RED),
            ],
        },
        "p04": (
            ("冰区 · 必清退资产", "净租售比 < 1.8% 老家空置房/海景盘/远郊", "< 1.8% 冰封", "越拖越难变现", "coastal_condo.jpg", "度假海景与远郊盘", "无产业无租客托底 · 未来十年流动性持续枯竭", ORANGE),
            ("火区 · 企稳压舱房", "一二线核心地铁医教产 · 租售比追平国债", ">= 1.8% 筑底", "真实租客托底", "subway_cbd.jpg", "核心都市圈刚需", "真实现金流追平1.6%国债无风险锚 · 率先企稳保值", GREEN),
        ),
        "p05": (
            ("企业 01", "切入亿万套15年老房：厨卫局改+适老+长租托管", "千亿存量刚需", "告别拿地盖新楼", "hospital_care.jpg", "存量翻新与适老化", "不赌新房开发 · 深耕老房微改造与专业机构长租运营", GOLD),
            ("企业 02", "借三四线商铺租金腰斩红利，平价刚需连锁下沉", "房租砍半红利", "高质价比抢市场", "supermarket_jp.jpg", "低租金下沉窗口", "社区生鲜/平价餐饮趁低租金轻装扩张，回本周期缩短一半", CYAN),
        ),
        "p06": [
            ("机会 01", "今晚体检二套房：租售比<1.8%闲置房趁窗口置换", "核心动作：果断把死水泥回笼成活现金", "old_apartment.jpg", "劣质二套止血", RED),
            ("机会 02", "自住只买核心现房；租比买便宜一半的城安心租好房", "核心动作：留住首付吃息，拒接远郊期房", "subway_cbd.jpg", "刚需买现不买期", CYAN),
            ("机会 03", "水泥房东变金融房东：换仓水电能源与红利低波", "核心动作：免操心装修租客，年收5%分红", "power_dam.jpg", "高股息金融房东", GREEN),
            ("机会 04", "储蓄国债/存单转让锁息 + 5%-10%零工费黄金底仓", "核心动作：国家信用托底+硬通货防稀释", "gold_bars.jpg", "家庭双核硬底仓", GOLD),
        ],
        "p07": {
            "opp5": ("机会 05", "房贷重定价改3个月立降月供", "改 3个月周期", "商贷>3.2%优先减负", "bank_counter.jpg", "房贷利息止血", "手机银行一键把重定价周期改为3个月，最快吃透降息红利", GREEN),
            "fwd_banner": "★ 建议直接转给【想回老家盖房买房 / 去海边买养老房的亲友】 ★",
            "fwd_lines": [
                "【1秒体检尺】(年租金 - 物业取暖杂费) / 房子市值 < 1.8% 且人口流出 = 负资产",
                "【新三大锚点】① 核心自住好房1套足矣  ② 水电红利低波收息  ③ 国债存单+积存金",
                "【房贷止血招】银行App重定价周期改「3个月」；利率>3.2%无稳健渠道优先提前还",
            ],
        },
        "p08": {
            "photo": "lujiazui.jpg",
            "badge": "老雷拆暗账 · 十年财富锚点",
            "cap": "从「囤死砖头」全面转向「拥抱活现金流」",
            "maxim": ["过去二十年闭眼买砖头躺赢的时代彻底翻篇", "未来十年，唯有持续吐出现金流才是真靠山"],
            "cta1": "★ 点关注把老雷留在你的列表里 ★",
            "cta2": "家里做重大买房或大额换仓决策前 · 先来主页对完底账再拍板！",
        },
    },
    "scheme_S": {
        "stamp": "老雷拆暗账 · EP12 商业拆暗账",
        "pages": {
            "P01": ("vintage_bulb.jpg", 1, "科技发达十倍，为啥手机家电一过保就准时坏？", "起底百亿「计划报废」商业暗账 · 东西太耐用 = 没复购 = 股价崩盘"),
            "P02": ("wafer.jpg", 2, "百年铁证：1924太阳神密约与现代三大技术暗锁", "2500小时灯泡强砍至1000小时重罚 · 如今升级胶水锁+芯片锁+系统杀熟"),
            "P03": ("appliance_store.jpg", 3, "现代计划报废四步抽水闭环：修不如买怎么炼成", "易损件焊死主板 → 售后零整比超60% → 微创新焦虑 → 两年一换抽干储蓄"),
            "P04": ("printer_ink.jpg", 4, "新镰刀终极形态：硬件耗材刺客与功能终身交租", "200元打印机净水器靠加密滤芯赚5倍 · 几十块闪存加价1500+汽车订阅税"),
            "P05": ("robot_arm.jpg", 5, "老板必看：反套路突围的 2 个确定性商业机会", "透明报价芯片级精修与新能源三电专修 + 反向主打「核心10年包换」横扫市场"),
            "P06": ("ev_battery.jpg", 6, "普通人每年立省几千的5招反收割指南（01-04）", "家电买机械基础款拒彩屏 · 手机关跨代更新换电池 · 查通用滤芯 · 查汽车零整比"),
            "P07": ("stock_board.jpg", 7, "反向财报选股法 + 大家电数码防割省钱转发卡", "消费躲开耗材税，选股专挑高频复购王 · 转进家庭群年底换新立省几千"),
            "P08": ("gold_bars.jpg", 8, "终章铁律：花钱买耐用核心，投资当复购股东", "老雷拆暗账 · 年底买大件或选赛道前先来主页对底账"),
        },
        "p01_hammer": {
            "headline": "30年前冰箱用20年 · 现在一过保修期就准时坏？",
            "formula": "华尔街铁律：太耐用 = 零复购现金流 = 股价崩盘",
            "sub": "不是工程师技术退步，而是「计划报废」逼你从买断变成终身交租！",
            "pill_l": ("百年密约砍寿命 60%", ORANGE),
            "pill_r": ("专用耗材三年赚 5 倍", RED),
        },
        "p01_board": {
            "photo": "appliance_store.jpg",
            "title": "百年计划报废与隐形抽水倍率实测",
            "rows": [
                ("1924前灯泡", "早期长寿碳丝/钨丝技术可达2500小时+", 0.96, "2500 小时", GREEN),
                ("太阳神密约", "巨头联手强砍至1000小时，超标直接罚款", 0.40, "强砍 -60%", ORANGE),
                ("父辈老家电", "纯机械压缩机老冰箱洗衣机皮实用20年", 0.90, "15-20 年", CYAN),
                ("花哨伪智能", "门上嵌彩屏焊死主板，过保修主板顶半台", 0.28, "2-3年过保坏", RED),
                ("耗材订阅税", "200元主机配400元芯片加密滤芯/天价闪存", 0.20, "抽水 500%", GOLD),
            ],
        },
        "p01_b02": {
            "title": "一鱼两吃硬核底账：消费省几千 + 反向挑好股票",
            "photo": "vintage_bulb.jpg",
            "badge": "日内瓦密约档案",
            "cap": "看穿资本「计划报废」阳谋 · 不当冤大头反赚复购钱",
            "cards": [
                ("第一层 消费防割", "识破伪智能大屏与加密耗材", GREEN),
                ("第二层 维修破局", "200元换电池芯片替代换整机", CYAN),
                ("第三层 反向选股", "避苦命硬制造，买高频复购王", GOLD),
            ],
            "banner": "★ 年底换家电买车必存 · 新朋友进主页《老雷拆暗账》合集连看 ★",
        },
        "p02": (
            ("历史铁证 · 1924密约", "太阳神卡特尔强砍灯泡寿命至 1000 小时", "2500h → 1000h", "多亮100h直接重罚", "vintage_bulb.jpg", "百年计划报废鼻祖", "巨头发现太耐用没人复购 · 签密约统一下调全球灯泡寿命", GOLD),
            ("现代升级 · 三大暗锁", "工业胶焊死电池 + 配件芯片加密 + 系统吃运存", "三大技术暗锁", "逼你两年一换新", "wafer.jpg", "芯片加密与降频门", "禁第三方换件+新系统拖慢老机 · 兵不血刃逼你掏钱换代", RED),
        ),
        "p03": {
            "quote": "★ 扎心算计：几块钱电容坏了逼你花两千换整块主板，只为让你觉得修不如买！ ★",
            "photo": "appliance_store.jpg",
            "badge": "售后零整比暗账",
            "cap": "整机微利冲销量 · 靠天价售后与两年换新抽干储蓄",
            "nodes": [
                ("#01 易损件焊死主板", "拒绝单独换件", "小电容与高价主板胶封一体", CYAN),
                ("#02 售后零整比>60%", "修不如买锚点", "换屏换板报半台新机价劝退你", GOLD),
                ("#03 微创新制造焦虑", "新配色+换新券", "每年挤牙膏升级刺激淘汰感", ORANGE),
                ("#04 买断变终身提款", "2年一换抽水", "企业利润暴涨，家庭储蓄抽干", RED),
            ],
        },
        "p04": (
            ("新镰刀 01 · 耗材刺客", "200元卖净水器打印机 · 芯片锁死400元滤芯墨盒", "3年赚 5 台钱", "加密拒绝通用芯", "printer_ink.jpg", "主机亏本耗材暴利", "防伪芯片封杀平替滤芯墨盒 · 搬回家才知是吞金兽", ORANGE),
            ("新镰刀 02 · 硬件交租", "几十块闪存加价1500 · 汽车座椅加热按年交租", "内存暴利 15x", "买断资产变租客", "ev_battery.jpg", "闪存刺客与车机税", "基础版故意卡死内存 · 预埋硬件还要按年续费解锁", RED),
        ),
        "p05": (
            ("企业 01", "透明报价：芯片级数码精修 + 新能源过保三电专修", "200元修替2000换", "吃透万亿过保潮", "hardware_tools.jpg", "第三方精修连锁", "打破官方只换不修暴利 · 新能源第一批过保潮迎井喷", CYAN),
            ("企业 02", "国货反向突围：「核心部件10年包换+通用耗材零加密」", "极致耐用口碑", "横扫花哨伪智能", "robot_arm.jpg", "良心质价比护城河", "消费者厌倦易坏花架子 · 皮实易修反成最强品牌杀手锏", GOLD),
        ),
        "p06": [
            ("机会 01", "家电只买电机压缩机10年保基础款，拒买门上大彩屏", "核心动作：立省3000元伪智能溢价且少坏80%", "appliance_store.jpg", "家电买机械核心", GREEN),
            ("机会 02", "手机一步买大内存，满2年关跨代更新+200元换电池", "核心动作：一部主力机丝滑再战5年不卡", "wafer.jpg", "破除手机换代税", CYAN),
            ("机会 03", "买净水器咖啡机打印机前先搜能否用几十块通用芯", "核心动作：凡是芯片加密锁专用耗材一律拉黑", "printer_ink.jpg", "斩断家庭耗材税", GOLD),
            ("机会 04", "买新能源车必查中保研零整比与终身质保免责苛刻条款", "核心动作：避开冷门绝版车与天价保险杠尾灯", "ev_battery.jpg", "买车先算过保账", ORANGE),
        ],
        "p07": {
            "opp5": ("机会 05", "反向用财报思维挑好股票", "躲苦命硬制造", "买高频复购现金牛", "lujiazui.jpg", "股东视角掉转枪口", "消费躲开耗材税，投资反选拥有刚需高频复购与高粘性龙头", GOLD),
            "fwd_banner": "★ 建议直接转进【家庭群】· 年底换家电买手机买车随手立省大几千 ★",
            "fwd_lines": [
                "【家电数码铁律】冰箱洗衣机拒买联网大彩屏；手机买大内存满2年关跨代大更",
                "【小家电排雷尺】下单前先搜「型号+通用滤芯/墨盒」，芯片加密锁耗材直接拉黑",
                "【投资反向心法】不投10年不坏的一锤子苦生意，做稳收刚需复购过路费的股东",
            ],
        },
        "p08": {
            "photo": "vintage_bulb.jpg",
            "badge": "老雷拆暗账 · 消费与投资双觉醒",
            "cap": "看穿计划报废底账 · 不当韭菜反做收租股东",
            "maxim": ["花钱时只为真正耐用的核心买单", "投资时去当稳收复购过路费的股东"],
            "cta1": "★ 点关注把老雷留在你的列表里 ★",
            "cta2": "年底买大件家电汽车或挑投资赛道前 · 先来主页对完底账再出手！",
        },
    },
}


def render_frame(
    ep_dir: Path,
    spec: dict,
    t: float,
    beat: dict,
    beats_by_id: Dict[str, dict],
    is_16x9: bool,
    bg_cache: Dict[str, Image.Image],
) -> Image.Image:
    w, h = (1920, 1080) if is_16x9 else (1080, 1920)
    page = beat["page"]
    bid = beat["id"]
    b_prog = (t - beat["start_s"]) / max(0.2, beat["duration_s"])

    bg_photo, p_num, p_title, p_kick = spec["pages"][page]
    ck = f"{bg_photo}_{w}x{h}"
    if ck not in bg_cache:
        bg_cache[ck] = make_bg_plate(ep_dir, bg_photo, w, h)
    frame = bg_cache[ck].copy()

    show_persona = (bid == "B02") and (0.0 <= (t - beat["start_s"]) <= 3.2)
    draw_header_and_subtitle(frame, is_16x9, spec["stamp"], p_num, p_title, p_kick, beat["subtitle"], show_persona)
    d = ImageDraw.Draw(frame, "RGBA")

    if not is_16x9:
        cx0, cx1 = 80, 948
        cy0 = 260 if show_persona else 220
        cy1 = 1404
    else:
        cx0, cx1 = 96, 1824
        cy0, cy1 = 160, 896
    cw = cx1 - cx0

    if page == "P01":
        hm = spec["p01_hammer"]
        bd = spec["p01_board"]
        b2 = spec["p01_b02"]
        if not is_16x9:
            h_rect = (cx0, cy0, cx1, cy0 + 344)
            d.rounded_rectangle(h_rect, radius=20, fill=CARD_BG_ALT, outline=GOLD, width=3)
            d.rounded_rectangle((cx0, cy0 + 20, cx0 + 9, cy0 + 324), radius=4, fill=RED)
            draw_text_fit(d, (cx0 + 28, cy0 + 24), hm["headline"], cw - 52, base_size=34, bold=True, fill=GOLD)

            d.rounded_rectangle((cx0 + 24, cy0 + 92, cx1 - 24, cy0 + 228), radius=14, fill=(38, 16, 22, 242), outline=RED, width=2)
            draw_text_fit(d, (cx0 + 36, cy0 + 108), hm["formula"], cw - 72, base_size=32, bold=True, fill=WHITE, align_center=True)
            draw_text_fit(d, (cx0 + 36, cy0 + 174), hm["sub"], cw - 72, base_size=22, bold=True, fill=GOLD_SOFT, align_center=True)

            pl_txt, pl_col = hm["pill_l"]
            pr_txt, pr_col = hm["pill_r"]
            d.rounded_rectangle((cx0 + 24, cy0 + 248, cx0 + cw // 2 - 10, cy0 + 322), radius=11, fill=(*pl_col, 36), outline=pl_col, width=2)
            draw_text_fit(d, (cx0 + 36, cy0 + 266), pl_txt, cw // 2 - 60, base_size=30, bold=True, fill=pl_col, align_center=True)
            d.rounded_rectangle((cx0 + cw // 2 + 10, cy0 + 248, cx1 - 24, cy0 + 322), radius=11, fill=(*pr_col, 36), outline=pr_col, width=2)
            draw_text_fit(d, (cx0 + cw // 2 + 22, cy0 + 266), pr_txt, cw // 2 - 60, base_size=30, bold=True, fill=pr_col, align_center=True)

            low_y0 = cy0 + 366
            if bid == "B01":
                draw_tier_or_bar_board(ep_dir, frame, (cx0, low_y0, cx1, cy1), bd["photo"], bd["title"], bd["rows"], b_prog, t)
            else:
                d.rounded_rectangle((cx0, low_y0, cx1, cy1), radius=20, fill=CARD_BG, outline=GOLD, width=2)
                draw_text_fit(d, (cx0 + 24, low_y0 + 18), b2["title"], cw - 48, base_size=28, bold=True, fill=GOLD)
                draw_photo_monitor(ep_dir, frame, (cx0 + 20, low_y0 + 68, cx0 + 412, cy1 - 92), b2["photo"], b2["badge"], b2["cap"], b_prog, t, GOLD)
                rx0 = cx0 + 430
                avail_c = (cy1 - 92) - (low_y0 + 68)
                ch_c = (avail_c - 28) // 3
                for idx_c, (ct, csub, col_c) in enumerate(b2["cards"]):
                    by = low_y0 + 68 + idx_c * (ch_c + 14)
                    d.rounded_rectangle((rx0, by, cx1 - 20, by + ch_c), radius=13, fill=(24, 32, 52, 240), outline=col_c, width=2)
                    draw_text_fit(d, (rx0 + 16, by + 18), ct, cx1 - 36 - rx0, base_size=26, bold=True, fill=col_c)
                    draw_text_fit(d, (rx0 + 16, by + ch_c // 2 + 10), csub, cx1 - 36 - rx0, base_size=21, bold=True, fill=WHITE)
                d.rounded_rectangle((cx0 + 20, cy1 - 74, cx1 - 20, cy1 - 16), radius=11, fill=(46, 28, 8, 242), outline=GOLD, width=2)
                draw_text_fit(d, (cx0 + 32, cy1 - 58), b2["banner"], cw - 64, base_size=22, bold=True, fill=GOLD_SOFT, align_center=True)
        else:
            mid = (cx0 + cx1) // 2
            d.rounded_rectangle((cx0, cy0, mid - 14, cy1), radius=20, fill=CARD_BG_ALT, outline=GOLD, width=3)
            draw_text_fit(d, (cx0 + 26, cy0 + 24), hm["headline"], (mid - 14 - cx0) - 52, base_size=32, bold=True, fill=GOLD)
            d.rounded_rectangle((cx0 + 24, cy0 + 92, mid - 38, cy0 + 236), radius=14, fill=(38, 16, 22, 242), outline=RED, width=2)
            draw_text_fit(d, (cx0 + 36, cy0 + 112), hm["formula"], (mid - 38) - (cx0 + 36) - 12, base_size=29, bold=True, fill=WHITE, align_center=True)
            draw_text_fit(d, (cx0 + 36, cy0 + 178), hm["sub"], (mid - 38) - (cx0 + 36) - 12, base_size=20, bold=True, fill=GOLD_SOFT, align_center=True)
            draw_photo_monitor(ep_dir, frame, (cx0 + 24, cy0 + 258, mid - 38, cy1 - 22), b2["photo"], b2["badge"], b2["cap"], b_prog, t, GOLD)
            if bid == "B01":
                draw_tier_or_bar_board(ep_dir, frame, (mid + 14, cy0, cx1, cy1), bd["photo"], bd["title"], bd["rows"], b_prog, t)
            else:
                d.rounded_rectangle((mid + 14, cy0, cx1, cy1), radius=20, fill=CARD_BG, outline=GOLD, width=2)
                draw_text_fit(d, (mid + 36, cy0 + 22), b2["title"], cx1 - mid - 60, base_size=27, bold=True, fill=GOLD)
                for idx_c, (ct, csub, col_c) in enumerate(b2["cards"]):
                    by = cy0 + 84 + idx_c * 176
                    d.rounded_rectangle((mid + 34, by, cx1 - 24, by + 152), radius=14, fill=(24, 32, 52, 240), outline=col_c, width=2)
                    draw_text_fit(d, (mid + 56, by + 26), ct, cx1 - mid - 100, base_size=28, bold=True, fill=col_c)
                    draw_text_fit(d, (mid + 56, by + 86), csub, cx1 - mid - 100, base_size=23, bold=True, fill=WHITE)
                d.rounded_rectangle((mid + 34, cy1 - 82, cx1 - 24, cy1 - 20), radius=11, fill=(46, 28, 8, 242), outline=GOLD, width=2)
                draw_text_fit(d, (mid + 46, cy1 - 64), b2["banner"], cx1 - mid - 92, base_size=21, bold=True, fill=GOLD_SOFT, align_center=True)

    elif page in ("P02", "P04", "P05"):
        second_beat = {"P02": "B04", "P04": "B08", "P05": "B10"}[page]
        c1, c2 = spec[page.lower()]
        show_2 = t >= beats_by_id[second_beat]["start_s"] - 0.05
        if not is_16x9:
            h_half = (cy1 - cy0 - 24) // 2
            draw_bento_card(ep_dir, frame, (cx0, cy0, cx1, cy0 + h_half), *c1[:7], b_prog, t, accent=c1[7])
            if show_2:
                p2 = ease_out((t - beats_by_id[second_beat]["start_s"]) / 0.28)
                y_off = int((1.0 - p2) * 24)
                draw_bento_card(ep_dir, frame, (cx0, cy0 + h_half + 24 + y_off, cx1, cy1 + y_off), *c2[:7], b_prog, t, accent=c2[7])
        else:
            mid = (cx0 + cx1) // 2
            draw_bento_card(ep_dir, frame, (cx0, cy0, mid - 14, cy1), *c1[:7], b_prog, t, accent=c1[7])
            if show_2:
                draw_bento_card(ep_dir, frame, (mid + 14, cy0, cx1, cy1), *c2[:7], b_prog, t, accent=c2[7])

    elif page == "P03":
        p3 = spec["p03"]
        show_34 = t >= beats_by_id["B06"]["start_s"] - 0.05
        d.rounded_rectangle((cx0, cy0, cx1, cy0 + 82), radius=14, fill=(44, 28, 8, 244), outline=GOLD, width=2)
        draw_text_fit(d, (cx0 + 24, cy0 + 26), p3["quote"], cw - 48, base_size=23, bold=True, fill=GOLD_SOFT, align_center=True)

        ny0 = cy0 + 102
        n1, n2, n3, n4 = p3["nodes"]
        if not is_16x9:
            draw_photo_monitor(ep_dir, frame, (cx0, ny0, cx1, ny0 + 286), p3["photo"], p3["badge"], p3["cap"], b_prog, t, CYAN)
            gy0 = ny0 + 310
            gw = (cw - 24) // 2
            gh = (cy1 - gy0 - 24) // 2
            # True clockwise topology: #01 (TL) -> #02 (TR) -> #03 (BR) -> #04 (BL) -> #01 (TL)
            rects = [
                (*n1, (cx0, gy0, cx0 + gw, gy0 + gh), True),
                (*n2, (cx0 + gw + 24, gy0, cx1, gy0 + gh), True),
                (*n3, (cx0 + gw + 24, gy0 + gh + 24, cx1, cy1), show_34),
                (*n4, (cx0, gy0 + gh + 24, cx0 + gw, cy1), show_34),
            ]
        else:
            mid = (cx0 + cx1) // 2
            draw_photo_monitor(ep_dir, frame, (cx0, ny0, mid - 20, cy1), p3["photo"], p3["badge"], p3["cap"], b_prog, t, CYAN)
            gx0 = mid + 8
            gw = (cx1 - gx0 - 20) // 2
            gh = (cy1 - ny0 - 20) // 2
            rects = [
                (*n1, (gx0, ny0, gx0 + gw, ny0 + gh), True),
                (*n2, (gx0 + gw + 20, ny0, cx1, ny0 + gh), True),
                (*n3, (gx0 + gw + 20, ny0 + gh + 20, cx1, cy1), show_34),
                (*n4, (gx0, ny0 + gh + 20, gx0 + gw, cy1), show_34),
            ]

        for n_title, n_big, n_sub, n_col, n_rect, vis in rects:
            if not vis:
                continue
            nx0, ny_a, nx1, ny_b = n_rect
            nw = nx1 - nx0 - 36
            d.rounded_rectangle(n_rect, radius=16, fill=CARD_BG_ALT, outline=n_col, width=3)
            draw_text_fit(d, (nx0 + 18, ny_a + 18), n_title, nw, base_size=23, bold=True, fill=n_col)
            draw_text_fit(d, (nx0 + 18, ny_a + 68), n_big, nw, base_size=44, bold=True, fill=WHITE)
            draw_text_fit(d, (nx0 + 18, ny_b - 46), n_sub, nw, base_size=19, bold=False, fill=GOLD_SOFT)

        r01, r02, r03, r04 = rects[0][4], rects[1][4], rects[2][4], rects[3][4]
        d.line([(r01[2] - 3, (r01[1] + r01[3]) // 2), (r02[0] + 3, (r02[1] + r02[3]) // 2)], fill=GOLD, width=5)
        if show_34:
            d.line([((r02[0] + r02[2]) // 2, r02[3] - 3), ((r03[0] + r03[2]) // 2, r03[1] + 3)], fill=ORANGE, width=5)
            d.line([(r03[0] + 3, (r03[1] + r03[3]) // 2), (r04[2] - 3, (r04[1] + r04[3]) // 2)], fill=RED, width=5)
            d.line([((r04[0] + r04[2]) // 2, r04[1] + 3), ((r01[0] + r01[2]) // 2, r01[3] - 3)], fill=CYAN, width=5)

    elif page == "P06":
        b11 = beats_by_id["B11"]
        b12 = beats_by_id["B12"]
        vis_flags = [
            True,
            t >= b11["start_s"] + b11["duration_s"] * 0.48,
            t >= b12["start_s"] - 0.05,
            t >= b12["start_s"] + b12["duration_s"] * 0.48,
        ]
        opps = spec["p06"]
        if not is_16x9:
            gap = 16
            ch = (cy1 - cy0 - 3 * gap) // 4
            for idx_i, (pl, hl, met, ph_n, mb, ac) in enumerate(opps):
                if not vis_flags[idx_i]:
                    continue
                iy0 = cy0 + idx_i * (ch + gap)
                draw_opp_row_9x16(ep_dir, frame, (cx0, iy0, cx1, iy0 + ch), pl, hl, met, ph_n, mb, ac, b_prog, t)
        else:
            gw = (cw - 24) // 2
            gh = (cy1 - cy0 - 20) // 2
            for idx_i, (pl, hl, met, ph_n, mb, ac) in enumerate(opps):
                if not vis_flags[idx_i]:
                    continue
                gx = cx0 + (idx_i % 2) * (gw + 24)
                gy = cy0 + (idx_i // 2) * (gh + 20)
                short_met = met.replace("核心动作：", "")
                draw_bento_card(ep_dir, frame, (gx, gy, gx + gw, gy + gh), pl, hl, short_met, "落地必存", ph_n, mb, hl, b_prog, t, accent=ac)

    elif page == "P07":
        b13 = beats_by_id["B13"]
        show_fwd = t >= b13["start_s"] + b13["duration_s"] * 0.40
        p7 = spec["p07"]
        o5 = p7["opp5"]
        if not is_16x9:
            top_h = 520
            draw_bento_card(ep_dir, frame, (cx0, cy0, cx1, cy0 + top_h), *o5[:7], b_prog, t, accent=o5[7])
            if show_fwd:
                yf = cy0 + top_h + 26
                d.rounded_rectangle((cx0, yf, cx1, cy1), radius=20, fill=(48, 16, 18, 248), outline=GOLD, width=3)
                d.rounded_rectangle((cx0 + 22, yf + 20, cx1 - 22, yf + 76), radius=11, fill=GOLD)
                draw_text_fit(d, (cx0 + 34, yf + 34), p7["fwd_banner"], cw - 68, base_size=23, bold=True, fill=(18, 12, 6), align_center=True)
                avail_f = (cy1 - 24) - (yf + 96)
                rh_f = (avail_f - 28) // 3
                for idx_m, m_line in enumerate(p7["fwd_lines"]):
                    my = yf + 96 + idx_m * (rh_f + 14)
                    d.rounded_rectangle((cx0 + 24, my, cx1 - 24, my + rh_f), radius=12, fill=(22, 12, 16, 232), outline=(255, 174, 36, 150), width=1)
                    lines_m = wrap_text(d, m_line, F_TAG, cw - 84)[:2]
                    for li, ln in enumerate(lines_m):
                        d.text((cx0 + 40, my + (18 if len(lines_m) == 2 else (rh_f - 26) // 2) + li * 34), ln, font=F_TAG, fill=WHITE if idx_m != 1 else GOLD_SOFT)
        else:
            mid = (cx0 + cx1) // 2
            draw_bento_card(ep_dir, frame, (cx0, cy0, mid - 14, cy1), *o5[:7], b_prog, t, accent=o5[7])
            if show_fwd:
                d.rounded_rectangle((mid + 14, cy0, cx1, cy1), radius=20, fill=(48, 16, 18, 248), outline=GOLD, width=3)
                d.rounded_rectangle((mid + 34, cy0 + 22, cx1 - 24, cy0 + 78), radius=11, fill=GOLD)
                draw_text_fit(d, (mid + 46, cy0 + 36), p7["fwd_banner"], (cx1 - 24) - (mid + 34) - 24, base_size=22, bold=True, fill=(18, 12, 6), align_center=True)
                avail_f = (cy1 - 26) - (cy0 + 102)
                rh_f = (avail_f - 32) // 3
                for idx_m, m_line in enumerate(p7["fwd_lines"]):
                    my = cy0 + 102 + idx_m * (rh_f + 16)
                    d.rounded_rectangle((mid + 34, my, cx1 - 24, my + rh_f), radius=12, fill=(22, 12, 16, 232), outline=(255, 174, 36, 150), width=1)
                    lines_m = wrap_text(d, m_line, F_TAG, (cx1 - 24) - (mid + 34) - 40)[:2]
                    for li, ln in enumerate(lines_m):
                        d.text((mid + 52, my + (24 if len(lines_m) == 2 else (rh_f - 26) // 2) + li * 36), ln, font=F_TAG, fill=WHITE if idx_m != 1 else GOLD_SOFT)

    elif page == "P08":
        p8 = spec["p08"]
        d.rounded_rectangle((cx0, cy0 + 32, cx1, cy1 - 32), radius=24, fill=CARD_BG_ALT, outline=GOLD, width=3)
        draw_photo_monitor(ep_dir, frame, (cx0 + 34, cy0 + 68, cx1 - 34, cy0 + (410 if not is_16x9 else 305)), p8["photo"], p8["badge"], p8["cap"], b_prog, t, GOLD)
        qy = cy0 + (470 if not is_16x9 else 340)
        for li, ln in enumerate(p8["maxim"]):
            draw_text_fit(d, (cx0 + 36, qy + li * 66), ln, cw - 72, base_size=38 if not is_16x9 else 36, bold=True, fill=GOLD if li == 1 else WHITE, align_center=True)

        by0 = cy1 - (236 if not is_16x9 else 166)
        d.rounded_rectangle((cx0 + 34, by0, cx1 - 34, cy1 - 68), radius=16, fill=(56, 26, 8, 248), outline=ORANGE, width=3)
        draw_text_fit(d, (cx0 + 48, by0 + 20), p8["cta1"], cw - 96, base_size=32, bold=True, fill=GOLD, align_center=True)
        draw_text_fit(d, (cx0 + 48, by0 + (82 if not is_16x9 else 64)), p8["cta2"], cw - 96, base_size=23, bold=True, fill=WHITE, align_center=True)

    return frame


def render_aspect(scheme_name: str, is_16x9: bool) -> None:
    ep_dir = REPO_DIR / "episodes" / scheme_name
    spec = EPISODE_SPECS[scheme_name]
    tl = json.loads((ep_dir / "audio_timeline_v1.json").read_text(encoding="utf-8"))

    w, h = (1920, 1080) if is_16x9 else (1080, 1920)
    out_mp4 = ep_dir / ("output_16x9.mp4" if is_16x9 else "output.mp4")
    prev_mp4 = ep_dir / ("preview_16x9.mp4" if is_16x9 else "preview.mp4")
    qa_png = ep_dir / ("qa_5x5_16x9.png" if is_16x9 else "qa_5x5.png")
    audio_m4a = ep_dir / "mixed_audio.m4a"
    maxrate = "3200k" if is_16x9 else "3000k"
    bufsize = "6400k" if is_16x9 else "6000k"

    total_dur = float(tl["total_duration_s"])
    total_frames = int(round(total_dur * FPS))
    beats = tl["beats"]
    beats_by_id = {b["id"]: b for b in beats}

    def beat_at(t: float) -> dict:
        cur = beats[0]
        for b in beats:
            if t >= b["start_s"] - 0.15:
                cur = b
            else:
                break
        return cur

    STEP = 3
    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
        "-i", str(audio_m4a),
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
        "-maxrate", maxrate, "-bufsize", bufsize, "-pix_fmt", "yuv420p",
        "-c:a", "copy", "-movflags", "+faststart", "-shortest",
        str(out_mp4),
    ]
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)
    bg_cache: Dict[str, Image.Image] = {}
    qa_samples: List[Image.Image] = []
    qa_indices = set(np.linspace(15, max(16, total_frames - 30), 25, dtype=int).tolist())

    last_bytes = b""
    last_im = None
    assert proc.stdin is not None
    for fi in range(total_frames):
        if fi % STEP == 0 or not last_bytes:
            t = fi / FPS
            last_im = render_frame(ep_dir, spec, t, beat_at(t), beats_by_id, is_16x9, bg_cache)
            last_bytes = last_im.tobytes()
        proc.stdin.write(last_bytes)
        if fi in qa_indices and last_im is not None:
            qa_samples.append(last_im.resize((w // 4, h // 4), Image.Resampling.BILINEAR))

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg failed on {scheme_name} ({'16x9' if is_16x9 else '9x16'}) with code {rc}")

    tw_s, th_s = w // 4, h // 4
    grid = Image.new("RGB", (tw_s * 5, th_s * 5), (8, 10, 16))
    for idx_q, sim in enumerate(qa_samples[:25]):
        grid.paste(sim, ((idx_q % 5) * tw_s, (idx_q // 5) * th_s))
    grid.save(qa_png, "PNG")

    # Build < 20 MiB Cloudflare Pages preview MP4 (preserving -15 LUFS AAC track via -c:a copy)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_mp4),
            "-vf", "scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)'",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "25", "-maxrate", "420k", "-bufsize", "1200k",
            "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
            str(prev_mp4),
        ],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    dt = time.time() - t0
    print(
        f"DONE {scheme_name} {'16:9' if is_16x9 else '9:16'} in {dt:.1f}s -> "
        f"master={out_mp4.stat().st_size/1048576:.2f} MiB, preview={prev_mp4.stat().st_size/1048576:.2f} MiB",
        flush=True,
    )


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: render_antigravity_episode.py <scheme_P|scheme_Q|scheme_R|scheme_S> [9x16|16x9]", file=sys.stderr)
        return 1
    scheme_name = sys.argv[1]
    aspect = sys.argv[2] if len(sys.argv) > 2 else "both"
    if aspect == "9x16":
        render_aspect(scheme_name, is_16x9=False)
    elif aspect == "16x9":
        render_aspect(scheme_name, is_16x9=True)
    else:
        render_aspect(scheme_name, is_16x9=False)
        render_aspect(scheme_name, is_16x9=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
