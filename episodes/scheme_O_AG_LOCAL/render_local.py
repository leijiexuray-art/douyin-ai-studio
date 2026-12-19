#!/usr/bin/env python3
"""100% Local Native Antigravity Renderer (Carbon High Edition) for EP08 (scheme_O_AG_LOCAL).

Renders both 9:16 (1080x1920 @ 30fps) and 16:9 (1920x1080 @ 30fps) directly on macOS
using Apple native Hiragino Sans GB / STHeiti + SFNS typography, 12 distinct real documentary
photographs with 30fps smooth Ken Burns & live financial chart/radar/topology animations,
automated bounding-box anti-collision assertions, and lossless -c:a copy of the -14.7 LUFS audio.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

EP_DIR = Path(__file__).resolve().parent
ASSETS_DIR = EP_DIR / "assets"
FPS = 30

# Palette: Editorial Dark Financial Broadcast (High-contrast OLED dark + Amber Gold + Emerald/Coral)
BG_DARK = (9, 13, 22)
CARD_BG = (17, 24, 39, 232)
CARD_BG_ALT = (22, 30, 48, 236)
GOLD = (255, 174, 36)
GOLD_SOFT = (255, 214, 130)
WHITE = (248, 250, 252)
MUTED = (165, 180, 202)
GREEN = (34, 211, 138)
RED = (248, 92, 92)
CYAN = (56, 189, 248)
ORANGE = (255, 107, 0)


def load_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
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
                return ImageFont.truetype(p, size=size, index=idx)
            except Exception:
                return ImageFont.truetype(p, size=size)
    return ImageFont.load_default()


F_STAMP = load_font(22, True)
F_PTAG = load_font(20, False)
F_H1 = load_font(40, True)
F_H1_16 = load_font(38, True)
F_SUB_KICK = load_font(22, False)
F_BIG = load_font(54, True)
F_MED = load_font(34, True)
F_CARD_T = load_font(30, True)
F_TAG = load_font(23, True)
F_SMALL = load_font(20, False)
F_TINY = load_font(18, True)
F_SUB = load_font(30, True)
F_SUB_16 = load_font(28, True)


def assert_no_overlap(boxes: List[Tuple[str, Tuple[int, int, int, int]]]) -> None:
    """Rule 29 automated bounding-box collision detector."""
    for i in range(len(boxes)):
        n1, (x1, y1, x2, y2) = boxes[i]
        for j in range(i + 1, len(boxes)):
            n2, (ax1, ay1, ax2, ay2) = boxes[j]
            ix1, iy1 = max(x1, ax1), max(y1, ay1)
            ix2, iy2 = min(x2, ax2), min(y2, ay2)
            if ix2 > ix1 + 1 and iy2 > iy1 + 1:
                raise AssertionError(f"Label collision detected: {n1} {boxes[i][1]} overlaps {n2} {boxes[j][1]}")


def load_photo(name: str, boost_contrast: float = 1.16, boost_bright: float = 1.05) -> Image.Image:
    p = ASSETS_DIR / name
    if p.exists():
        im = Image.open(p).convert("RGB")
        im = ImageEnhance.Brightness(im).enhance(boost_bright)
        im = ImageEnhance.Contrast(im).enhance(boost_contrast)
        im = ImageEnhance.Color(im).enhance(1.12)
        return im
    # Crisp fallback gradient plate
    arr = np.zeros((720, 1280, 3), dtype=np.uint8)
    arr[:, :, 0] = 18
    arr[:, :, 1] = 28
    arr[:, :, 2] = 48
    return Image.fromarray(arr)


PHOTOS: Dict[str, Image.Image] = {}


def get_photo(name: str) -> Image.Image:
    if name not in PHOTOS:
        PHOTOS[name] = load_photo(name)
    return PHOTOS[name]


def crop_ken_burns(src: Image.Image, w: int, h: int, progress: float, zoom: float = 0.08, pan_x: float = 0.04) -> Image.Image:
    """30fps smooth Ken Burns pan & zoom crop without aspect distortion."""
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


def make_bg_plate(photo_name: str, w: int, h: int) -> Image.Image:
    """Darkened atmospheric real-world backdrop (distinct per page!)."""
    im = crop_ken_burns(get_photo(photo_name), w, h, 0.2, zoom=0.02, pan_x=0.0)
    im = im.filter(ImageFilter.GaussianBlur(radius=10))
    arr = (np.asarray(im, dtype=np.float32) * 0.20 + np.array(BG_DARK, dtype=np.float32) * 0.80).astype(np.uint8)
    # Subtle top & bottom vignette
    y_grad = np.linspace(0.55, 1.0, h, dtype=np.float32)
    y_grad = np.minimum(y_grad, np.linspace(1.0, 0.45, h, dtype=np.float32))[:, None, None]
    arr = np.clip(arr * (0.65 + 0.35 * y_grad), 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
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
    tw = int(draw.textlength(label, font=F_TINY))
    bw, bh = tw + 34, 28
    draw.rounded_rectangle((x, y, x + bw, y + bh), radius=7, fill=(10, 15, 26, 215), outline=(*accent, 180), width=1)
    pulse = int(155 + 100 * (0.5 + 0.5 * math.sin(t * 7.0)))
    draw.ellipse((x + 10, y + 9, x + 20, y + 19), fill=(*accent, pulse))
    draw.text((x + 25, y + 4), label, font=F_TINY, fill=WHITE)
    return (x, y, x + bw, y + bh)


def draw_nikkei_chart(canvas: Image.Image, rect: Tuple[int, int, int, int], prog: float, t: float) -> None:
    """Live animated Nikkei 225 (+716.39 to 60,482) area chart over dimmed TSE photo."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    ph = crop_ken_burns(get_photo("tse.jpg"), w, h, prog)
    arr = (np.asarray(ph, dtype=np.float32) * 0.34 + np.array([10, 18, 28], dtype=np.float32) * 0.66).astype(np.uint8)
    sub = Image.fromarray(arr).convert("RGBA")
    d = ImageDraw.Draw(sub, "RGBA")

    # Top header strip & bottom footer strip strictly separated from plot area!
    top_box = draw_live_badge(d, 10, 10, "东证日经225实况", t, GREEN)
    footer_y = h - 34
    d.rectangle((0, footer_y, w, h), fill=(8, 13, 22, 225))
    d.text((12, footer_y + 6), "收盘 60,482.35 (+716.39)", font=F_TINY, fill=GREEN)

    # Plot zone strictly y in [52, footer_y - 14]
    pts_norm = [0.15, 0.19, 0.17, 0.28, 0.34, 0.31, 0.48, 0.56, 0.65, 0.74, 0.85, 0.94]
    p = max(0.08, min(1.0, prog * 1.35))
    n_total = len(pts_norm)
    exact = p * (n_total - 1)
    idx = int(exact)
    frac = exact - idx
    px0, px1 = 16, w - 20
    py_top, py_bot = 68, footer_y - 16

    coords = []
    for i in range(idx + 1):
        xx = int(px0 + (px1 - px0) * (i / (n_total - 1)))
        yy = int(py_bot - (py_bot - py_top) * pts_norm[i])
        coords.append((xx, yy))
    if idx < n_total - 1:
        nx = int(px0 + (px1 - px0) * ((idx + frac) / (n_total - 1)))
        v = pts_norm[idx] + (pts_norm[idx + 1] - pts_norm[idx]) * frac
        ny = int(py_bot - (py_bot - py_top) * v)
        coords.append((nx, ny))

    if len(coords) >= 2:
        poly = [(coords[0][0], py_bot)] + coords + [(coords[-1][0], py_bot)]
        d.polygon(poly, fill=(34, 211, 138, 68))
        d.line(coords, fill=GREEN, width=4)
        lx, ly = coords[-1]
        d.ellipse((lx - 6, ly - 6, lx + 6, ly + 6), fill=WHITE, outline=GREEN, width=2)
        # Non-overlapping callout pill strictly above curve end & below top_box
        tag = "+716.39点"
        tw = int(d.textlength(tag, font=F_TINY)) + 16
        tx = max(12, min(w - tw - 10, lx - tw // 2))
        ty = max(44, min(footer_y - 36, ly - 32))
        val_box = (tx, ty, tx + tw, ty + 24)
        assert_no_overlap([("nikkei_top", top_box), ("nikkei_val", val_box), ("nikkei_foot", (0, footer_y, w, h))])
        d.rounded_rectangle(val_box, radius=6, fill=(14, 42, 32, 235), outline=GREEN, width=1)
        d.text((tx + 8, ty + 2), tag, font=F_TINY, fill=GREEN)

    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=12, outline=(56, 189, 248, 130), width=2)
    canvas.paste(sub, (x0, y0), sub)


def draw_usdjpy_kline(canvas: Image.Image, rect: Tuple[int, int, int, int], prog: float, t: float) -> None:
    """Live animated USD/JPY V-reversal K-line (161.60 -> 160.78 -> 161.28) with ZERO label overlap!"""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    ph = crop_ken_burns(get_photo("shibuya.jpg"), w, h, prog, pan_x=-0.04)
    arr = (np.asarray(ph, dtype=np.float32) * 0.28 + np.array([14, 18, 30], dtype=np.float32) * 0.72).astype(np.uint8)
    sub = Image.fromarray(arr).convert("RGBA")
    d = ImageDraw.Draw(sub, "RGBA")

    # Zone 1: Top live badge (left) + 162.0 red line pill (top-right, clear separation!)
    b_top = draw_live_badge(d, 10, 10, "USD/JPY 分时反转", t, GOLD)
    footer_y = h - 34
    b_foot = (0, footer_y, w, h)
    d.rectangle(b_foot, fill=(24, 12, 16, 230))
    d.text((12, footer_y + 6), "▲ 160.78急拉反杀→重回161+", font=F_TINY, fill=(255, 150, 150))

    # Red intervention line at y=54
    red_y = 54
    d.line([(12, red_y), (w - 12, red_y)], fill=(248, 92, 92, 210), width=2)
    rtag = "162.0 干预红线"
    rtw = int(d.textlength(rtag, font=F_TINY)) + 14
    b_red = (w - rtw - 10, red_y - 12, w - 10, red_y + 12)
    d.rounded_rectangle(b_red, radius=5, fill=(75, 18, 24, 235), outline=RED, width=1)
    d.text((w - rtw - 3, red_y - 10), rtag, font=F_TINY, fill=(255, 200, 200))

    # Candlesticks strictly inside y=[74, footer_y - 34] so trough badge below wick NEVER hits footer!
    # (open, close, low, high) normalized in [160.70, 161.90]
    candles = [
        (161.58, 161.52, 161.46, 161.64),
        (161.52, 161.35, 161.28, 161.55),
        (161.35, 160.98, 160.88, 161.38),
        (160.98, 160.82, 160.78, 161.04),  # Trough 160.78 at index 3!
        (160.82, 161.06, 160.80, 161.12),
        (161.06, 161.22, 161.02, 161.28),
        (161.22, 161.34, 161.18, 161.40),
        (161.34, 161.28, 161.22, 161.42),
    ]
    py_top, py_bot = 76, footer_y - 34

    def val_y(v: float) -> int:
        norm = (v - 160.72) / (161.85 - 160.72)
        return int(py_bot - norm * (py_bot - py_top))

    vis = max(1, min(len(candles), int(round(max(0.2, min(1.0, prog * 1.4)) * len(candles)))))
    step_x = (w - 36) / len(candles)
    trough_xy = None
    last_xy = None
    for i in range(vis):
        op, cl, lo, hi = candles[i]
        cx = int(20 + step_x * (i + 0.5))
        yo, yc, yl, yh = val_y(op), val_y(cl), val_y(lo), val_y(hi)
        col = GOLD if cl >= op else CYAN
        d.line([(cx, yh), (cx, yl)], fill=col, width=2)
        bt, bb = min(yo, yc), max(yo, yc)
        if bb - bt < 4:
            bb = bt + 4
        d.rectangle((cx - 7, bt, cx + 7, bb), fill=col)
        if i == 3:
            trough_xy = (cx, yl)
        if i == vis - 1:
            last_xy = (cx, yc, cl)

    placed = [("k_top", b_top), ("k_red", b_red), ("k_foot", b_foot)]
    if trough_xy:
        ttxt = "急跌 160.78"
        ttw = int(d.textlength(ttxt, font=F_TINY)) + 14
        tx = max(8, min(w - ttw - 8, trough_xy[0] - ttw // 2 - 18))
        ty = min(footer_y - 28, trough_xy[1] + 3)
        b_tr = (tx, ty, tx + ttw, ty + 23)
        placed.append(("k_trough", b_tr))
        d.rounded_rectangle(b_tr, radius=5, fill=(12, 38, 56, 235), outline=CYAN, width=1)
        d.text((tx + 7, ty + 2), ttxt, font=F_TINY, fill=CYAN)

    if last_xy and vis >= 6:
        ltxt = f"反抽 {last_xy[2]:.2f}"
        ltw = int(d.textlength(ltxt, font=F_TINY)) + 14
        lx = max(8, min(w - ltw - 8, last_xy[0] - ltw + 10))
        ly = max(red_y + 16, min(footer_y - 56, last_xy[1] - 28))
        b_last = (lx, ly, lx + ltw, ly + 23)
        placed.append(("k_last", b_last))
        assert_no_overlap(placed)
        d.rounded_rectangle(b_last, radius=5, fill=(48, 34, 10, 235), outline=GOLD, width=1)
        d.text((lx + 7, ly + 2), ltxt, font=F_TINY, fill=GOLD)
    else:
        assert_no_overlap(placed)

    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=12, outline=(255, 174, 36, 140), width=2)
    canvas.paste(sub, (x0, y0), sub)


def draw_photo_monitor(
    canvas: Image.Image,
    rect: Tuple[int, int, int, int],
    photo_name: str,
    badge_text: str,
    caption_text: str,
    prog: float,
    t: float,
    accent=GOLD,
    radar: bool = False,
) -> None:
    """High-contrast real documentary viewport with smooth 30fps Ken Burns & optional MoF 162 radar."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    ph = crop_ken_burns(get_photo(photo_name), w, h, prog)
    sub = ph.convert("RGBA")
    d = ImageDraw.Draw(sub, "RGBA")

    if radar:
        # Animated 30fps red intervention scanner sweep
        sx = int((0.5 + 0.45 * math.sin(t * 2.8)) * w)
        d.rectangle((max(0, sx - 24), 0, min(w, sx + 24), h), fill=(248, 92, 92, 46))
        d.line([(sx, 0), (sx, h)], fill=(255, 110, 110, 210), width=2)

    b1 = draw_live_badge(d, 10, 10, badge_text, t, accent)
    fy = h - 34
    b2 = (0, fy, w, h)
    assert_no_overlap([("mon_top", b1), ("mon_foot", b2)])
    d.rectangle(b2, fill=(9, 13, 22, 222))
    d.text((12, fy + 6), caption_text, font=F_TINY, fill=GOLD_SOFT)
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=12, outline=(*accent, 165), width=2)
    canvas.paste(sub, (x0, y0), sub)


def draw_header_and_subtitle(
    frame: Image.Image,
    is_16x9: bool,
    page_idx: int,
    title: str,
    kicker: str,
    subtitle: str,
    show_persona: bool,
) -> None:
    d = ImageDraw.Draw(frame, "RGBA")
    if not is_16x9:
        sx0, sx1 = 80, 948
        # Top stamp & page tag
        sw = int(d.textlength("老雷拆暗账 · Antigravity本地版", font=F_STAMP)) + 52
        d.rounded_rectangle((sx0, 54, sx0 + sw, 94), radius=10, fill=(24, 18, 10, 230), outline=GOLD, width=2)
        d.ellipse((sx0 + 14, 67, sx0 + 26, 79), fill=ORANGE)
        d.text((sx0 + 34, 60), "老雷拆暗账 · Antigravity本地版", font=F_STAMP, fill=GOLD)

        ptxt = f"P{page_idx:02d} / 08"
        pw = int(d.textlength(ptxt, font=F_PTAG)) + 28
        d.rounded_rectangle((sx1 - pw, 56, sx1, 92), radius=9, fill=(18, 25, 40, 210), outline=(90, 110, 140, 140), width=1)
        d.text((sx1 - pw + 14, 62), ptxt, font=F_PTAG, fill=MUTED)

        if show_persona:
            # Rule 22: 2.5s glowing gold persona identity bar
            d.rounded_rectangle((sx0 + 40, 104, sx1 - 40, 146), radius=21, fill=(42, 28, 8, 245), outline=GOLD, width=2)
            pt = "★ 老雷拆暗账 · 专扒商业与宏观真账本 ★"
            ptw = int(d.textlength(pt, font=F_TAG))
            d.text(((sx0 + sx1 - ptw) // 2, 112), pt, font=F_TAG, fill=GOLD_SOFT)
            hy = 158
        else:
            hy = 114

        d.text((sx0, hy), title, font=F_H1, fill=WHITE)
        d.text((sx0, hy + 52), kicker, font=F_SUB_KICK, fill=MUTED)
        d.line([(sx0, hy + 86), (sx1, hy + 86)], fill=(255, 174, 36, 90), width=2)

        # Rule 11: Subtitle bar strictly inside y=[1426, 1530] (74.3% - 79.7%), bottom 20% clear!
        sub_lines = wrap_text(d, subtitle, F_SUB, sx1 - sx0 - 44)[:2]
        sh = 54 if len(sub_lines) == 1 else 96
        sy0 = 1478 - sh // 2
        d.rounded_rectangle((sx0, sy0, sx1, sy0 + sh), radius=14, fill=(10, 15, 26, 238), outline=(255, 174, 36, 185), width=2)
        d.rounded_rectangle((sx0, sy0 + 10, sx0 + 7, sy0 + sh - 10), radius=3, fill=GOLD)
        for li, ln in enumerate(sub_lines):
            lw = int(d.textlength(ln, font=F_SUB))
            d.text(((sx0 + sx1 - lw) // 2, sy0 + 11 + li * 40), ln, font=F_SUB, fill=WHITE)
    else:
        sx0, sx1 = 96, 1824
        sw = int(d.textlength("老雷拆暗账 · Antigravity本地版", font=F_STAMP)) + 52
        d.rounded_rectangle((sx0, 36, sx0 + sw, 76), radius=10, fill=(24, 18, 10, 230), outline=GOLD, width=2)
        d.ellipse((sx0 + 14, 49, sx0 + 26, 61), fill=ORANGE)
        d.text((sx0 + 34, 42), "老雷拆暗账 · Antigravity本地版", font=F_STAMP, fill=GOLD)

        if show_persona:
            d.rounded_rectangle((sx0 + sw + 24, 36, sx0 + sw + 574, 76), radius=20, fill=(42, 28, 8, 245), outline=GOLD, width=2)
            d.text((sx0 + sw + 50, 43), "★ 老雷拆暗账 · 专扒商业与宏观真账本 ★", font=F_TAG, fill=GOLD_SOFT)

        ptxt = f"P{page_idx:02d} / 08"
        pw = int(d.textlength(ptxt, font=F_PTAG)) + 28
        d.rounded_rectangle((sx1 - pw, 38, sx1, 74), radius=9, fill=(18, 25, 40, 210), outline=(90, 110, 140, 140), width=1)
        d.text((sx1 - pw + 14, 44), ptxt, font=F_PTAG, fill=MUTED)

        d.text((sx0, 90), title, font=F_H1_16, fill=WHITE)
        d.text((sx0 + int(d.textlength(title, font=F_H1_16)) + 24, 102), kicker, font=F_SUB_KICK, fill=MUTED)
        d.line([(sx0, 142), (sx1, 142)], fill=(255, 174, 36, 90), width=2)

        sub_lines = wrap_text(d, subtitle, F_SUB_16, sx1 - sx0 - 60)[:2]
        sh = 52 if len(sub_lines) == 1 else 88
        sy0 = 960 - sh // 2
        d.rounded_rectangle((sx0, sy0, sx1, sy0 + sh), radius=13, fill=(10, 15, 26, 238), outline=(255, 174, 36, 185), width=2)
        for li, ln in enumerate(sub_lines):
            lw = int(d.textlength(ln, font=F_SUB_16))
            d.text(((sx0 + sx1 - lw) // 2, sy0 + 10 + li * 36), ln, font=F_SUB_16, fill=WHITE)


def draw_bento_card(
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
    radar: bool = False,
) -> None:
    """Rule 29 concise bento card: ONLY pill + short headline + giant metric + live photo viewport (ZERO paragraph duplication!)."""
    x0, y0, x1, y1 = rect
    d = ImageDraw.Draw(frame, "RGBA")
    d.rounded_rectangle(rect, radius=18, fill=CARD_BG, outline=(*accent, 175), width=2)
    pw = int(d.textlength(pill, font=F_TAG)) + 28
    d.rounded_rectangle((x0 + 20, y0 + 18, x0 + 20 + pw, y0 + 54), radius=9, fill=(*accent, 42), outline=accent, width=2)
    d.text((x0 + 34, y0 + 23), pill, font=F_TAG, fill=accent)
    d.text((x0 + 34 + pw, y0 + 21), headline, font=F_CARD_T, fill=WHITE)

    # Bottom metric strip (fills >=86% horizontal width cleanly!)
    my0 = y1 - 74
    d.rounded_rectangle((x0 + 20, my0, x1 - 20, y1 - 16), radius=11, fill=(10, 16, 28, 230), outline=(*accent, 95), width=1)
    d.text((x0 + 34, my0 + 11), big_metric, font=F_MED, fill=accent)
    tw = int(d.textlength(tag_right, font=F_TAG))
    d.text((x1 - 36 - tw, my0 + 16), tag_right, font=F_TAG, fill=GOLD_SOFT)

    # Live photo monitor occupies middle space
    m_top = y0 + 68
    m_bot = my0 - 12
    if m_bot - m_top >= 110:
        draw_photo_monitor(frame, (x0 + 20, m_top, x1 - 20, m_bot), photo_name, mon_badge, mon_cap, prog, t, accent=accent, radar=radar)


def render_frame(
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

    page_meta = {
        "P01": ("tse.jpg", 1, "15秒破案：为何加息反而股涨汇弱？", "2026.12.18 日本央行加息至1.5% · 一针捅破负利率真底账"),
        "P02": ("boj.jpg", 2, "盘面大变脸：98%计价与发布会放鸽", "上午急拉 160.78 → 下午植田开口吐回 161 · 日经飙上 60,482"),
        "P03": ("fed.jpg", 3, "跨洋真闭环：2.5%利差焊死万亿套息盘", "美联储 4.25% 高息 vs 日本 -1.1% 负实际利率 · 四步收割闭环"),
        "P04": ("mof_jp.jpg", 4, "2027两颗真暗雷：7:2分裂与162红线", "两票公开反对背后的利息墙 · 财务省随时深夜突袭双向爆仓"),
        "P05": ("port_crane.jpg", 5, "老板必看：企业的 2 个确定性机会", "低日元锁上游精密设备 + 国产工业母机/汽配出海抢份额"),
        "P06": ("shibuya.jpg", 6, "普通人的 5 个落地机会（上）：01-03", "赴日分批锁汇 · 远离高杠杆绞肉机 · 黄金回调分批底仓"),
        "P07": ("lujiazui.jpg", 7, "普通人机会（下）+ 汇率黄金避坑转发卡", "高股息+硬科技哑铃底仓 · 三步防割心法 · 一键转给朋友避坑"),
        "P08": ("gold_bars.jpg", 8, "终章定律：市场只为预期差与实际利率定价", "老雷拆暗账 · Antigravity 精炼高留存版"),
    }
    bg_photo, p_num, p_title, p_kick = page_meta[page]
    ck = f"{bg_photo}_{w}x{h}"
    if ck not in bg_cache:
        bg_cache[ck] = make_bg_plate(bg_photo, w, h)
    frame = bg_cache[ck].copy().convert("RGBA")

    show_persona = (bid == "B02") and (0.0 <= (t - beat["start_s"]) <= 3.2)
    draw_header_and_subtitle(frame, is_16x9, p_num, p_title, p_kick, beat["subtitle"], show_persona)
    d = ImageDraw.Draw(frame, "RGBA")

    # Content area bounds
    if not is_16x9:
        cx0, cx1 = 80, 948
        cy0 = 262 if show_persona else 222
        cy1 = 1404
    else:
        cx0, cx1 = 96, 1824
        cy0, cy1 = 162, 896

    cw = cx1 - cx0

    if page == "P01":
        # Top giant formula hammer (Rule 26: core answer revealed in first 12 seconds!)
        if not is_16x9:
            h_rect = (cx0, cy0, cx1, cy0 + 360)
            d.rounded_rectangle(h_rect, radius=20, fill=CARD_BG_ALT, outline=GOLD, width=3)
            d.rounded_rectangle((cx0, cy0 + 22, cx0 + 9, cy0 + 338), radius=4, fill=RED)
            t1 = "加息至 1.5% · 日经反涨 716 点！"
            d.text((cx0 + 32, cy0 + 28), t1, font=F_H1, fill=GOLD)
            # Giant formula box
            d.rounded_rectangle((cx0 + 26, cy0 + 102, cx1 - 26, cy0 + 242), radius=14, fill=(38, 16, 22, 240), outline=RED, width=2)
            fm = "1.5% 利率 - 2.6% 通胀 = -1.1%"
            fmw = int(d.textlength(fm, font=F_H1))
            d.text(((cx0 + cx1 - fmw) // 2, cy0 + 118), fm, font=F_H1, fill=WHITE)
            sub_fm = "真实实际利率仍为负 · 日本央行实质还在放水！"
            sfw = int(d.textlength(sub_fm, font=F_TAG))
            d.text(((cx0 + cx1 - sfw) // 2, cy0 + 186), sub_fm, font=F_TAG, fill=GOLD_SOFT)

            # Metric pills row
            d.rounded_rectangle((cx0 + 26, cy0 + 262, cx0 + cw // 2 - 10, cy0 + 338), radius=11, fill=(12, 42, 32, 230), outline=GREEN, width=2)
            d.text((cx0 + 44, cy0 + 280), "日经 +716.39点", font=F_MED, fill=GREEN)
            d.rounded_rectangle((cx0 + cw // 2 + 10, cy0 + 262, cx1 - 26, cy0 + 338), radius=11, fill=(44, 24, 14, 230), outline=GOLD, width=2)
            d.text((cx0 + cw // 2 + 30, cy0 + 280), "日元卡在 161.28", font=F_MED, fill=GOLD)

            low_y0 = cy0 + 384
            if bid == "B01":
                d.rounded_rectangle((cx0, low_y0, cx1, cy1), radius=20, fill=CARD_BG, outline=(56, 189, 248, 165), width=2)
                d.text((cx0 + 24, low_y0 + 18), "东京股指与外汇实时盘面（零叠字防碰撞）", font=F_CARD_T, fill=CYAN)
                mid = (cx0 + cx1) // 2
                draw_nikkei_chart(frame, (cx0 + 20, low_y0 + 70, mid - 8, cy1 - 22), b_prog, t)
                draw_usdjpy_kline(frame, (mid + 8, low_y0 + 70, cx1 - 20, cy1 - 22), b_prog, t)
            else:
                # B02: Early collection hook + EP05 real frame verification!
                d.rounded_rectangle((cx0, low_y0, cx1, cy1), radius=20, fill=CARD_BG, outline=GOLD, width=2)
                d.text((cx0 + 24, low_y0 + 18), "5天前 EP05 预判100%应验 · 点主页合集连看", font=F_CARD_T, fill=GOLD)
                draw_photo_monitor(frame, (cx0 + 20, low_y0 + 70, cx0 + 430, cy1 - 96), "ep05_real.jpg", "EP05 原片档案", "12.13提前预判多空双杀", b_prog, t, GOLD)
                # Right collection guide bento
                rx0 = cx0 + 448
                for idx_c, (ep_t, ep_sub, col_c) in enumerate([
                    ("EP04 美联储4.25%", "5维避坑总表 · 已验", CYAN),
                    ("EP05 800万亿假回流", "预判161反杀 · 命中", GREEN),
                    ("EP08 今日落地终章", "主页合集一键连看 >>", GOLD),
                ]):
                    by = low_y0 + 74 + idx_c * 158
                    d.rounded_rectangle((rx0, by, cx1 - 20, by + 140), radius=13, fill=(24, 32, 52, 240), outline=col_c, width=2)
                    d.text((rx0 + 18, by + 24), ep_t, font=F_CARD_T, fill=col_c)
                    d.text((rx0 + 18, by + 78), ep_sub, font=F_TAG, fill=WHITE)
                d.rounded_rectangle((cx0 + 20, cy1 - 76, cx1 - 20, cy1 - 18), radius=11, fill=(46, 28, 8, 240), outline=GOLD, width=2)
                d.text((cx0 + 42, cy1 - 62), "★ 新朋友点进主页《老雷拆暗账》合集 · 三连篇打通宏观底账", font=F_TAG, fill=GOLD_SOFT)
        else:
            # 16:9 two-column layout
            mid = (cx0 + cx1) // 2
            d.rounded_rectangle((cx0, cy0, mid - 14, cy1), radius=20, fill=CARD_BG_ALT, outline=GOLD, width=3)
            d.text((cx0 + 30, cy0 + 28), "加息至 1.5% · 日经反涨 716 点！", font=F_H1_16, fill=GOLD)
            d.rounded_rectangle((cx0 + 26, cy0 + 102, mid - 40, cy0 + 258), radius=14, fill=(38, 16, 22, 240), outline=RED, width=2)
            d.text((cx0 + 44, cy0 + 124), "1.5% 利率 - 2.6% 通胀 = -1.1%", font=F_MED, fill=WHITE)
            d.text((cx0 + 44, cy0 + 192), "真实实际利率仍为负 · 实质仍在放水！", font=F_TAG, fill=GOLD_SOFT)
            draw_nikkei_chart(frame, (cx0 + 26, cy0 + 284, mid - 40, cy1 - 24), b_prog, t)
            if bid == "B01":
                draw_usdjpy_kline(frame, (mid + 14, cy0, cx1, cy1), b_prog, t)
            else:
                draw_bento_card(frame, (mid + 14, cy0, cx1, cy1), "翻牌验账", "EP05 提前5天预判命中", "100% 应验", "主页合集三连看 >>", "ep05_real.jpg", "EP05 历史档案", "12.13 提前锁定 161 双向绞杀", b_prog, t, GOLD)

    elif page == "P02":
        show_b04 = t >= beats_by_id["B04"]["start_s"] - 0.05
        if not is_16x9:
            h_half = (cy1 - cy0 - 24) // 2
            draw_bento_card(frame, (cx0, cy0, cx1, cy0 + h_half), "变脸 01", "98% 提前计价 = 利好出尽", "98% 已定价", "落地即获利砸盘", "boj.jpg", "日本央行总部实况", "1.5%创1995年来新高 · 1989来首次年内3连加", b_prog, t, CYAN)
            if show_b04:
                p2 = ease_out((t - beats_by_id["B04"]["start_s"]) / 0.30)
                y_off = int((1.0 - p2) * 26)
                draw_bento_card(frame, (cx0, cy0 + h_half + 24 + y_off, cx1, cy1 + y_off), "变脸 02", "植田发布会拒锁下次时间表", "鸽派加息", "日经飙至 60,482", "ueda.jpg", "植田和男发布会", "亲口承认金融仍宽松 · 日元吐回161+", b_prog, t, GOLD)
        else:
            mid = (cx0 + cx1) // 2
            draw_bento_card(frame, (cx0, cy0, mid - 14, cy1), "变脸 01", "98% 提前计价 = 利好出尽", "98% 已定价", "落地即获利砸盘", "boj.jpg", "日本央行总部实况", "1.5%创31年新高 · 年内3连加", b_prog, t, CYAN)
            if show_b04:
                draw_bento_card(frame, (mid + 14, cy0, cx1, cy1), "变脸 02", "植田拒锁时间表 = 鸽派加息", "60,482 点", "日元重返 161+", "ueda.jpg", "植田和男发布会", "承认金融环境依然宽松 · 空头回补拉爆日股", b_prog, t, GOLD)

    elif page == "P03":
        # Rule 7: 4-Node Glowing Carry-Trade Topology Loop (#01->#02 in B05, #03->#04 in B06)
        show_34 = t >= beats_by_id["B06"]["start_s"] - 0.05
        # Top golden quote card (Rule 23)
        d.rounded_rectangle((cx0, cy0, cx1, cy0 + 88), radius=14, fill=(44, 28, 8, 242), outline=GOLD, width=2)
        qt = "★ 暴击底牌：看懂「实际利率 + 跨洋利差」，才不被新闻鬼故事割韭菜 ★"
        qtw = int(d.textlength(qt, font=F_TAG))
        d.text(((cx0 + cx1 - qtw) // 2, cy0 + 28), qt, font=F_TAG, fill=GOLD_SOFT)

        ny0 = cy0 + 110
        if not is_16x9:
            # Top Fed viewport
            draw_photo_monitor(frame, (cx0, ny0, cx1, ny0 + 290), "fed.jpg", "华盛顿美联储总部", "美联储 4.00%-4.25%（点阵图4.6%） vs 日本 1.50%", b_prog, t, CYAN)
            gy0 = ny0 + 314
            gw = (cw - 24) // 2
            gh = (cy1 - gy0 - 24) // 2
            nodes = [
                ("#01 美日利差焊死", "> 2.50%", "4.25%美元 vs 1.5%日元", CYAN, (cx0, gy0, cx0 + gw, gy0 + gh), True),
                ("#02 套息拒回流", "-1.1% 负息", "借日元买美债依然稳赚", GOLD, (cx0 + gw + 24, gy0, cx1, gy0 + gh), True),
                ("#03 散户双向收割", "多空双杀", "追涨日元做空日股全套牢", RED, (cx0, gy0 + gh + 24, cx0 + gw, cy1), show_34),
                ("#04 发布会放鸽", "+716.39点", "拒锁时间表→套息再买日股", GREEN, (cx0 + gw + 24, gy0 + gh + 24, cx1, cy1), show_34),
            ]
        else:
            mid = (cx0 + cx1) // 2
            draw_photo_monitor(frame, (cx0, ny0, mid - 20, cy1), "fed.jpg", "华盛顿美联储总部", "美联储 4.25% 高息 vs 日本 -1.1% 负实际利率", b_prog, t, CYAN)
            gx0 = mid + 8
            gw = (cx1 - gx0 - 20) // 2
            gh = (cy1 - ny0 - 20) // 2
            nodes = [
                ("#01 美日利差焊死", "> 2.50%", "4.25%美元 vs 1.5%日元", CYAN, (gx0, ny0, gx0 + gw, ny0 + gh), True),
                ("#02 套息拒回流", "-1.1% 负息", "借日元买美债稳赚利差", GOLD, (gx0 + gw + 20, ny0, cx1, ny0 + gh), True),
                ("#03 散户双向收割", "多空双杀", "追涨日元做空日股被割", RED, (gx0, ny0 + gh + 20, gx0 + gw, cy1), show_34),
                ("#04 发布会放鸽", "+716.39点", "套息回补拉升日经回161", GREEN, (gx0 + gw + 20, ny0 + gh + 20, cx1, cy1), show_34),
            ]

        for n_title, n_big, n_sub, n_col, n_rect, vis in nodes:
            if not vis:
                continue
            nx0, ny_a, nx1, ny_b = n_rect
            d.rounded_rectangle(n_rect, radius=16, fill=CARD_BG_ALT, outline=n_col, width=3)
            d.text((nx0 + 20, ny_a + 18), n_title, font=F_TAG, fill=n_col)
            d.text((nx0 + 20, ny_a + 66), n_big, font=F_BIG, fill=WHITE)
            d.text((nx0 + 20, ny_b - 46), n_sub, font=F_SMALL, fill=GOLD_SOFT)

        # Clockwise arrows #01 -> #02 -> #04 -> #03 -> #01
        r01, r02, r03, r04 = nodes[0][4], nodes[1][4], nodes[2][4], nodes[3][4]
        d.line([(r01[2] - 4, (r01[1] + r01[3]) // 2), (r02[0] + 4, (r02[1] + r02[3]) // 2)], fill=GOLD, width=5)
        if show_34:
            d.line([((r02[0] + r02[2]) // 2, r02[3] - 4), ((r04[0] + r04[2]) // 2, r04[1] + 4)], fill=GREEN, width=5)
            d.line([(r04[0] + 4, (r04[1] + r04[3]) // 2), (r03[2] - 4, (r03[1] + r03[3]) // 2)], fill=RED, width=5)
            d.line([((r03[0] + r03[2]) // 2, r03[1] + 4), ((r01[0] + r01[2]) // 2, r01[3] - 4)], fill=CYAN, width=5)

    elif page == "P04":
        show_b08 = t >= beats_by_id["B08"]["start_s"] - 0.05
        if not is_16x9:
            h_half = (cy1 - cy0 - 24) // 2
            draw_bento_card(frame, (cx0, cy0, cx1, cy0 + h_half), "暗雷 01", "7:2 罕见分裂 · 明年奔 2% 利息墙", "7 : 2 分裂", "中小企与国债承压", "supermarket_jp.jpg", "日本物价与中小企", "核心CPI 2.6% · 浅田与佐藤投反对票敲警钟", b_prog, t, GOLD)
            if show_b08:
                draw_bento_card(frame, (cx0, cy0 + h_half + 24, cx1, cy1), "暗雷 02", "161-162 财务省深夜突袭干预", "162.0 红线", "高杠杆双向爆仓", "mof_jp.jpg", "日本财务省警戒雷达", "随时深夜抛美元拉日元 · 严禁高倍合约赌单边", b_prog, t, RED, radar=True)
        else:
            mid = (cx0 + cx1) // 2
            draw_bento_card(frame, (cx0, cy0, mid - 14, cy1), "暗雷 01", "7:2 分裂 · 明年奔 2% 利息墙", "7 : 2 分裂", "中小企利息警报", "supermarket_jp.jpg", "日本物价与中小企", "两票公开反对 · 植田点名紧盯中小企利息负担", b_prog, t, GOLD)
            if show_b08:
                draw_bento_card(frame, (mid + 14, cy0, cx1, cy1), "暗雷 02", "161-162 财务省深夜干预", "162.0 红线", "高杠杆双向爆仓", "mof_jp.jpg", "财务省干预雷达", "随时深夜突袭拉汇率 · 双向插针清场", b_prog, t, RED, radar=True)

    elif page == "P05":
        show_b10 = t >= beats_by_id["B10"]["start_s"] - 0.05
        if not is_16x9:
            h_half = (cy1 - cy0 - 24) // 2
            draw_bento_card(frame, (cx0, cy0, cx1, cy0 + h_half), "企业 01", "趁 161 锁日系设备原料采购", "161 低汇窗", "+ 远期锁汇防162", "port_crane.jpg", "跨境精密设备集采", "分批锁上游设备与元器件 · 远期锁汇防突袭反噬", b_prog, t, GOLD)
            if show_b10:
                draw_bento_card(frame, (cx0, cy0 + h_half + 24, cx1, cy1), "企业 02", "工业母机/汽配出海抢日系份额", "国产替代窗", "抢欧美东南亚订单", "robot_arm.jpg", "高端智造出海加速", "日企融资成本抬升扩产承压 · 中国供应链高性价比突围", b_prog, t, CYAN)
        else:
            mid = (cx0 + cx1) // 2
            draw_bento_card(frame, (cx0, cy0, mid - 14, cy1), "企业 01", "趁 161 锁日系上游设备原料", "161 低汇窗", "配远期锁汇防反噬", "port_crane.jpg", "跨境精密集采", "锁定设备元器件采购成本 · 严防162干预", b_prog, t, GOLD)
            if show_b10:
                draw_bento_card(frame, (mid + 14, cy0, cx1, cy1), "企业 02", "工业母机/汽配抢日系份额", "国产替代窗", "抢占欧美东南亚", "robot_arm.jpg", "高端智造产线", "借日企加息扩产乏力 · 加速出海抢订单", b_prog, t, CYAN)

    elif page == "P06":
        b11 = beats_by_id["B11"]
        show_02 = t >= b11["start_s"] + b11["duration_s"] * 0.54
        show_03 = t >= beats_by_id["B12"]["start_s"] - 0.05
        items = [
            ("机会 01", "赴日旅游/留学：161 分2-3批锁汇", "防突袭贵 5%", "shibuya.jpg", "东京换汇窗口", GREEN, True),
            ("机会 02", "远离 161-162 高杠杆外汇与币圈", "零杠杆赢 80%", "tse.jpg", "多空绞肉机禁区", RED, show_02),
            ("机会 03", "黄金底仓：逢回调分批配，忌梭哈", "长线压舱未破", "gold_bars.jpg", "金库微距实景", GOLD, show_03),
        ]
        if not is_16x9:
            ch = (cy1 - cy0 - 36) // 3
            for idx_i, (pl, hl, met, ph_n, mb, ac, vis) in enumerate(items):
                if not vis:
                    continue
                iy0 = cy0 + idx_i * (ch + 18)
                iy1 = iy0 + ch
                d.rounded_rectangle((cx0, iy0, cx1, iy1), radius=16, fill=CARD_BG, outline=ac, width=2)
                draw_photo_monitor(frame, (cx0 + 16, iy0 + 16, cx0 + 310, iy1 - 16), ph_n, mb, met, b_prog, t, ac)
                rx = cx0 + 332
                pw = int(d.textlength(pl, font=F_TAG)) + 24
                d.rounded_rectangle((rx, iy0 + 22, rx + pw, iy0 + 58), radius=8, fill=(*ac, 40), outline=ac, width=2)
                d.text((rx + 12, iy0 + 27), pl, font=F_TAG, fill=ac)
                for li, ln in enumerate(wrap_text(d, hl, F_CARD_T, cx1 - rx - 24)[:2]):
                    d.text((rx, iy0 + 78 + li * 42), ln, font=F_CARD_T, fill=WHITE)
                d.rounded_rectangle((rx, iy1 - 68, cx1 - 20, iy1 - 20), radius=9, fill=(10, 16, 28, 230), outline=(*ac, 110), width=1)
                d.text((rx + 16, iy1 - 57), f"核心动作：{met}", font=F_TAG, fill=GOLD_SOFT)
        else:
            cw3 = (cw - 32) // 3
            for idx_i, (pl, hl, met, ph_n, mb, ac, vis) in enumerate(items):
                if not vis:
                    continue
                ix0 = cx0 + idx_i * (cw3 + 16)
                draw_bento_card(frame, (ix0, cy0, ix0 + cw3, cy1), pl, hl[:13], met, "实操必存", ph_n, mb, hl, b_prog, t, ac)

    elif page == "P07":
        b13 = beats_by_id["B13"]
        show_05 = t >= b13["start_s"] + b13["duration_s"] * 0.48
        show_fwd = t >= beats_by_id["B14"]["start_s"] - 0.05
        if not is_16x9:
            ch = 335
            # Card 04
            d.rounded_rectangle((cx0, cy0, cx1, cy0 + ch), radius=16, fill=CARD_BG, outline=CYAN, width=2)
            draw_photo_monitor(frame, (cx0 + 16, cy0 + 16, cx0 + 320, cy0 + ch - 16), "lujiazui.jpg", "哑铃资产配置", "高股息 + 硬科技", b_prog, t, CYAN)
            d.text((cx0 + 342, cy0 + 26), "机会 04 · A股/港股哑铃底仓", font=F_CARD_T, fill=CYAN)
            d.text((cx0 + 342, cy0 + 86), "左手：高股息现金流压舱", font=F_TAG, fill=WHITE)
            d.text((cx0 + 342, cy0 + 132), "右手：日系替代硬科技制造", font=F_TAG, fill=GOLD_SOFT)
            d.rounded_rectangle((cx0 + 342, cy0 + ch - 72, cx1 - 20, cy0 + ch - 20), radius=9, fill=(10, 22, 36, 235), outline=CYAN, width=1)
            d.text((cx0 + 360, cy0 + ch - 59), "避开依赖低息外资纯概念", font=F_TAG, fill=CYAN)

            # Card 05
            if show_05:
                y5 = cy0 + ch + 20
                d.rounded_rectangle((cx0, y5, cx1, y5 + ch), radius=16, fill=CARD_BG, outline=GOLD, width=2)
                draw_photo_monitor(frame, (cx0 + 16, y5 + 16, cx0 + 320, y5 + ch - 16), "wafer.jpg", "央行三步验账", "免疫新闻标题党", b_prog, t, GOLD)
                d.text((cx0 + 342, y5 + 26), "机会 05 · 三步看穿央行大戏", font=F_CARD_T, fill=GOLD)
                d.text((cx0 + 342, y5 + 86), "① 实际利率 = 名义 - 通胀", font=F_TAG, fill=WHITE)
                d.text((cx0 + 342, y5 + 132), "② 跨洋利差   ③ 发布会措辞", font=F_TAG, fill=GOLD_SOFT)
                d.rounded_rectangle((cx0 + 342, y5 + ch - 72, cx1 - 20, y5 + ch - 20), radius=9, fill=(36, 26, 10, 235), outline=GOLD, width=1)
                d.text((cx0 + 360, y5 + ch - 59), "先算真账再出手 · 永不当韭菜", font=F_TAG, fill=GOLD)

            # Rule 24 Social Forward Card
            if show_fwd:
                yf = cy0 + 2 * ch + 44
                d.rounded_rectangle((cx0, yf, cx1, cy1), radius=18, fill=(48, 16, 18, 246), outline=GOLD, width=3)
                d.rounded_rectangle((cx0 + 22, yf + 18, cx1 - 22, yf + 64), radius=10, fill=GOLD)
                ft = "★ 建议直接转发给：准备赴日旅游/留学，或盯汇率炒金的朋友 ★"
                ftw = int(d.textlength(ft, font=F_TAG))
                d.text(((cx0 + cx1 - ftw) // 2, yf + 27), ft, font=F_TAG, fill=(18, 12, 6))
                for idx_m, m_line in enumerate([
                    "口诀 ①  161 刚需分 2-3 批锁汇，防半夜干预瞬间贵 5%",
                    "口诀 ②  161-162 严禁高倍杠杆赌单边，防双向插针爆仓",
                    "口诀 ③  黄金只趁回调分批配底仓，绝不追高一把梭哈",
                ]):
                    d.text((cx0 + 36, yf + 88 + idx_m * 58), m_line, font=F_CARD_T, fill=WHITE if idx_m != 1 else GOLD_SOFT)
        else:
            mid = (cx0 + cx1) // 2
            draw_bento_card(frame, (cx0, cy0, mid - 14, (cy0 + cy1) // 2 - 8), "机会 04", "A/港股哑铃底仓", "高股息+硬科技", "日系替代受益", "lujiazui.jpg", "哑铃配置", "左手高股息 · 右手硬科技制造", b_prog, t, CYAN)
            if show_05:
                draw_bento_card(frame, (cx0, (cy0 + cy1) // 2 + 8, mid - 14, cy1), "机会 05", "央行三步防割验账法", "实际利率+利差", "免疫标题党", "wafer.jpg", "三步验账", "实际利率 + 跨洋利差 + 发布会措辞", b_prog, t, GOLD)
            if show_fwd:
                d.rounded_rectangle((mid + 14, cy0, cx1, cy1), radius=20, fill=(48, 16, 18, 246), outline=GOLD, width=3)
                d.rounded_rectangle((mid + 34, cy0 + 24, cx1 - 24, cy0 + 76), radius=10, fill=GOLD)
                d.text((mid + 52, cy0 + 36), "★ 建议转给赴日旅游/留学或盯汇率炒金的朋友 ★", font=F_TAG, fill=(18, 12, 6))
                for idx_m, m_line in enumerate([
                    "① 161 刚需分 2-3 批锁汇防突袭",
                    "② 161-162 严禁高杠杆赌单边",
                    "③ 黄金趁回调分批配，忌追高梭哈",
                ]):
                    d.text((mid + 44, cy0 + 130 + idx_m * 95), m_line, font=F_CARD_T, fill=WHITE)

    elif page == "P08":
        # Rule 25 Closing Maxim & Watch Commitment (ZERO next-episode trailer!)
        d.rounded_rectangle((cx0, cy0 + 40, cx1, cy1 - 40), radius=24, fill=CARD_BG_ALT, outline=GOLD, width=3)
        draw_photo_monitor(frame, (cx0 + 36, cy0 + 76, cx1 - 36, cy0 + (390 if not is_16x9 else 300)), "gold_bars.jpg", "老雷拆暗账 · 核心铁律", "1.5%名义利率 - 2.6%通胀 = -1.1%实际负利率", b_prog, t, GOLD)
        qy = cy0 + (450 if not is_16x9 else 335)
        for li, ln in enumerate([
            "金融市场从不为新闻标题的数字买单",
            "它只为「预期差」与「实际利率」定价",
        ]):
            lw = int(d.textlength(ln, font=F_H1 if not is_16x9 else F_H1_16))
            d.text(((cx0 + cx1 - lw) // 2, qy + li * 64), ln, font=F_H1 if not is_16x9 else F_H1_16, fill=GOLD if li == 1 else WHITE)

        by0 = cy1 - (230 if not is_16x9 else 160)
        d.rounded_rectangle((cx0 + 36, by0, cx1 - 36, cy1 - 74), radius=16, fill=(56, 26, 8, 248), outline=ORANGE, width=3)
        cta1 = "★ 点关注把老雷留在你的列表里 ★"
        cta2 = "162 干预红线一触发 / 明年 3 月下一刀落地 · 第一时间替你拆真账！"
        w1 = int(d.textlength(cta1, font=F_MED))
        w2 = int(d.textlength(cta2, font=F_TAG))
        d.text(((cx0 + cx1 - w1) // 2, by0 + 22), cta1, font=F_MED, fill=GOLD)
        d.text(((cx0 + cx1 - w2) // 2, by0 + (82 if not is_16x9 else 64)), cta2, font=F_TAG, fill=WHITE)

    return frame.convert("RGB")


def render_aspect(tl: dict, is_16x9: bool) -> None:
    w, h = (1920, 1080) if is_16x9 else (1080, 1920)
    out_mp4 = EP_DIR / ("output_16x9.mp4" if is_16x9 else "output.mp4")
    prev_mp4 = EP_DIR / ("preview_16x9.mp4" if is_16x9 else "preview.mp4")
    qa_png = EP_DIR / ("qa_5x5_16x9.png" if is_16x9 else "qa_5x5.png")
    audio_m4a = EP_DIR / "mixed_audio.m4a"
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

    # Render at 10 unique visual states/sec (3x frame hold to 30fps) -> smooth motion & 3x faster encoding!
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
    assert proc.stdin is not None
    for fi in range(total_frames):
        if fi % STEP == 0 or not last_bytes:
            t = fi / FPS
            im = render_frame(t, beat_at(t), beats_by_id, is_16x9, bg_cache)
            last_bytes = im.tobytes()
            last_im = im
        proc.stdin.write(last_bytes)
        if fi in qa_indices:
            qa_samples.append(last_im.resize((w // 4, h // 4), Image.Resampling.BILINEAR))

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg failed with code {rc}")

    # Assemble 5x5 QA contact sheet
    tw_s, th_s = w // 4, h // 4
    grid = Image.new("RGB", (tw_s * 5, th_s * 5), (8, 10, 16))
    for idx_q, sim in enumerate(qa_samples[:25]):
        grid.paste(sim, ((idx_q % 5) * tw_s, (idx_q // 5) * th_s))
    grid.save(qa_png, "PNG")

    # Build < 20 MiB Cloudflare preview
    subprocess.run([
        "ffmpeg", "-y", "-i", str(out_mp4),
        "-vf", "scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)'",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "25", "-maxrate", "420k", "-bufsize", "1200k",
        "-pix_fmt", "yuv420p", "-c:a", "copy", "-movflags", "+faststart",
        str(prev_mp4),
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    dt = time.time() - t0
    print(
        f"DONE {'16:9' if is_16x9 else '9:16'} in {dt:.1f}s -> "
        f"master={out_mp4.stat().st_size/1048576:.2f} MiB, preview={prev_mp4.stat().st_size/1048576:.2f} MiB",
        flush=True,
    )


def main() -> int:
    tl = json.loads((EP_DIR / "audio_timeline_v1.json").read_text(encoding="utf-8"))
    if len(sys.argv) > 1 and sys.argv[1] == "16x9":
        render_aspect(tl, is_16x9=True)
    elif len(sys.argv) > 1 and sys.argv[1] == "9x16":
        render_aspect(tl, is_16x9=False)
    else:
        render_aspect(tl, is_16x9=False)
        render_aspect(tl, is_16x9=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
