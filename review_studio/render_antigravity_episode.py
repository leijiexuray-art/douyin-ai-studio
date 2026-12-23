#!/usr/bin/env python3
"""100% Local Native Antigravity Dual-Aspect Renderer (Carbon High v2 — Vivid Scenes + Exquisite Share Poster).

Upgrades implemented per user review (2026-12-20):
1. Hyper-vivid bespoke Nano Banana cinematic storytelling scenes (36 custom 16:9 illustrations)
   with boosted micro-contrast, rich color grading, edge-to-edge gradient overlays, and 12% dynamic
   alternating Ken Burns parallax motion (zero dull stock photos, zero oscillating scanlines).
2. Personal suggestions distilled to 4 punchy items all on ONE single page (P06) in a spacious
   2x2 Magazine Photo-Bento Grid with large vivid visuals and beat-synced 1-by-1 reveal.
3. Dedicated full-page Collector's Edition Black-Gold Share Poster on P07 (B13) engineered to
   trigger instant screenshot & family/friend group forwarding.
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
CARD_BG = (16, 23, 38, 238)
CARD_BG_ALT = (21, 29, 47, 242)
GOLD = (255, 180, 42)
GOLD_BRIGHT = (255, 215, 110)
GOLD_SOFT = (255, 224, 150)
WHITE = (248, 250, 252)
MUTED = (168, 184, 206)
GREEN = (36, 218, 142)
RED = (250, 88, 88)
CYAN = (56, 194, 252)
ORANGE = (255, 122, 24)


def clean_txt(s: str) -> str:
    return (
        s.replace("\u2212", "-")
        .replace("\u2013", "-")
        .replace("\u2014", " - ")
        .replace("\u25b6", ">>")
        .replace("\u2265", ">=")
        .replace("\u2264", "<=")
        .replace("\u00f7", "/")
        .replace("\u2193", "▼")
        .replace("\u2191", "▲")
        .replace("\u2713", "★")
        .replace("\u2714", "★")
        .replace("\u2715", "▼")
        .replace("\u2716", "▼")
        .replace("\u2620", "▼")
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
    text = clean_txt(text)
    sz = base_size
    while sz > 14:
        f = load_font(sz, bold)
        tw = int(draw.textlength(text, font=f))
        if tw <= max_w:
            break
        sz -= 1
    f = load_font(sz, bold)
    tw = int(draw.textlength(text, font=f))
    x, y = xy
    if align_center:
        x = x + max(0, (max_w - tw) // 2)
    draw.text((x, y + (base_size - sz) // 2), text, font=f, fill=fill)
    return tw


def assert_no_overlap(boxes: List[Tuple[str, Tuple[int, int, int, int]]]) -> None:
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
            # Vivid cinema punch: bright highlights, rich micro-contrast, lively color saturation, crisp detail
            im = ImageEnhance.Brightness(im).enhance(1.07)
            im = ImageEnhance.Contrast(im).enhance(1.16)
            im = ImageEnhance.Color(im).enhance(1.20)
            im = ImageEnhance.Sharpness(im).enhance(1.18)
            PHOTOS[key] = im
            return im
    raise FileNotFoundError(f"Missing required visual scene: {name}")


def crop_ken_burns(
    src: Image.Image,
    w: int,
    h: int,
    progress: float,
    zoom: float = 0.12,
    pan_x: float = 0.06,
    zoom_out: bool = False,
) -> Image.Image:
    """Vivid 30fps dynamic cinema camera motion (12% zoom + smooth pan)."""
    p = max(0.0, min(1.0, progress))
    if zoom_out:
        p_z = 1.0 - p
    else:
        p_z = p
    target_ratio = w / h
    src_ratio = src.width / src.height
    if src_ratio > target_ratio:
        base_h = src.height
        base_w = int(base_h * target_ratio)
    else:
        base_w = src.width
        base_h = int(base_w / target_ratio)
    scale = 1.0 - zoom * p_z
    cw = max(16, int(base_w * scale))
    ch = max(16, int(base_h * scale))
    cx = (src.width - cw) * (0.5 + pan_x * (p - 0.5))
    cy = (src.height - ch) * (0.46 + 0.05 * (p - 0.5))
    x0 = max(0, min(src.width - cw, int(cx)))
    y0 = max(0, min(src.height - ch, int(cy)))
    return src.crop((x0, y0, x0 + cw, y0 + ch)).resize((w, h), Image.Resampling.BILINEAR)


def make_bg_plate(ep_dir: Path, photo_name: str, w: int, h: int) -> Image.Image:
    im = crop_ken_burns(get_photo(ep_dir, photo_name), w, h, 0.25, zoom=0.04, pan_x=0.0)
    im = im.filter(ImageFilter.GaussianBlur(radius=14))
    arr = (np.asarray(im, dtype=np.float32) * 0.28 + np.array(BG_DARK, dtype=np.float32) * 0.72)
    yy = np.linspace(-1.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    glow = np.exp(-(xx ** 2 * 1.4 + (yy + 0.08) ** 2 * 1.8))
    arr[:, :, 0] += 14.0 * glow
    arr[:, :, 1] += 16.0 * glow
    arr[:, :, 2] += 28.0 * glow
    vig = np.clip(1.04 - 0.28 * (xx ** 2 * 0.7 + yy ** 2 * 0.9), 0.62, 1.0)[:, :, None]
    arr = np.clip(arr * vig, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def wrap_text(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> List[str]:
    text = clean_txt(text)
    no_start = set("，。！？；：、）】」》%!)")
    lines, cur = [], ""
    for ch in text:
        test = cur + ch
        if draw.textlength(test, font=font) <= max_w or not cur:
            cur = test
        else:
            # Keep ASCII words (e.g. QDII, ETF, LPR) together and avoid orphan closing punctuation
            if ch in no_start and len(cur) > 2:
                lines.append(cur[:-1])
                cur = cur[-1] + ch
            elif ch.isascii() and ch.isalnum() and cur and cur[-1].isascii() and cur[-1].isalnum():
                k = len(cur) - 1
                while k > 0 and cur[k - 1].isascii() and cur[k - 1].isalnum():
                    k -= 1
                if k > 2:
                    lines.append(cur[:k].rstrip())
                    cur = cur[k:] + ch
                else:
                    lines.append(cur)
                    cur = ch
            else:
                lines.append(cur)
                cur = ch
    if cur:
        lines.append(cur)
    return lines


def ease_out(t: float) -> float:
    t = max(0.0, min(1.0, t))
    return 1.0 - (1.0 - t) ** 3


def eval_quad_bezier(
    p0: Tuple[float, float], ctrl: Tuple[float, float], p2: Tuple[float, float], u: float
) -> Tuple[float, float]:
    om = 1.0 - u
    return (
        om * om * p0[0] + 2.0 * om * u * ctrl[0] + u * u * p2[0],
        om * om * p0[1] + 2.0 * om * u * ctrl[1] + u * u * p2[1],
    )


def draw_glowing_bezier_arc(
    draw: ImageDraw.ImageDraw,
    p0: Tuple[float, float],
    ctrl: Tuple[float, float],
    p2: Tuple[float, float],
    progress: float,
    color: Tuple[int, int, int],
    t: float,
    phase: float = 0.0,
) -> None:
    """Signature animated curved Bezier closed-loop arc with outer glow, sharp arrowhead, and 30fps traveling light orbs."""
    if progress <= 0.02:
        return
    p = min(1.0, progress)
    steps = max(3, int(44 * p))
    pts = [eval_quad_bezier(p0, ctrl, p2, i / 44.0) for i in range(steps + 1)]
    if len(pts) >= 2:
        draw.line(pts, fill=(*color, 72), width=13)
        draw.line(pts, fill=(*color, 245), width=5)
        tx, ty = pts[-1]
        px, py = pts[-2]
        ang = math.atan2(ty - py, tx - px)
        ah = 17
        draw.polygon(
            [
                (tx, ty),
                (tx - ah * math.cos(ang - 0.50), ty - ah * math.sin(ang - 0.50)),
                (tx - ah * math.cos(ang + 0.50), ty - ah * math.sin(ang + 0.50)),
            ],
            fill=(*color, 255),
        )
        # Continuous 30fps traveling energy pulse orbs once arc is active
        if p >= 0.65:
            for orb_off in (0.0, 0.50):
                u_orb = ((t * 0.62) + phase + orb_off) % 1.0
                if u_orb <= p:
                    ox, oy = eval_quad_bezier(p0, ctrl, p2, u_orb)
                    draw.ellipse((ox - 11, oy - 11, ox + 11, oy + 11), fill=(*color, 130))
                    draw.ellipse((ox - 5, oy - 5, ox + 5, oy + 5), fill=(255, 255, 255, 255))


def draw_step_switching_video_monitor(
    ep_dir: Path,
    canvas: Image.Image,
    rect: Tuple[int, int, int, int],
    steps_media: List[Tuple[str, str, str, Tuple[int, int, int]]],
    active_step: int,
    step_local_prog: float,
    step_elapsed_s: float,
    t: float,
) -> None:
    """Dynamic P03 video viewport that switches visual content, camera motion, HUD badge, and caption on EVERY step (#01..#04)."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    idx = max(0, min(3, active_step - 1))
    photo_cur, badge_cur, cap_cur, col_cur = steps_media[idx]

    # Alternate zoom-in / zoom-out & pan direction per step so every step cut feels like a fresh live camera shot!
    z_out = (idx % 2 == 1)
    pan_dir = -0.09 if z_out else 0.09
    cur_im = crop_ken_burns(
        get_photo(ep_dir, photo_cur), w, h,
        min(1.0, step_local_prog * 0.92), zoom=0.14, pan_x=pan_dir, zoom_out=z_out,
    )

    # Smooth 0.32s crossfade from previous step's scene on step transition
    if idx > 0 and step_elapsed_s < 0.32:
        prev_photo = steps_media[idx - 1][0]
        prev_z = ((idx - 1) % 2 == 1)
        prev_im = crop_ken_burns(
            get_photo(ep_dir, prev_photo), w, h,
            0.92, zoom=0.14, pan_x=(-0.09 if prev_z else 0.09), zoom_out=prev_z,
        )
        alpha_blend = max(0.0, min(1.0, step_elapsed_s / 0.32))
        cur_im = Image.blend(prev_im, cur_im, alpha_blend)

    # Smooth bottom gradient vignette for crisp caption legibility
    arr = np.asarray(cur_im, dtype=np.float32)
    grad_h = min(h // 2, 62)
    alpha = np.linspace(0.0, 0.86, grad_h, dtype=np.float32)[:, None, None]
    arr[-grad_h:] = arr[-grad_h:] * (1.0 - alpha) + np.array([8, 12, 20], dtype=np.float32) * alpha
    sub = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(sub, "RGBA")

    # Top-left live step badge
    b_top = draw_live_badge(d, 12, 12, badge_cur, t, col_cur)

    # Top-right 4-segment live step switcher indicator (01 / 02 / 03 / 04)
    seg_w, seg_h, seg_gap = 46, 26, 6
    tot_sw = 4 * seg_w + 3 * seg_gap
    sx_start = w - 12 - tot_sw
    if sx_start > b_top[2] + 10:
        for si in range(4):
            sx0 = sx_start + si * (seg_w + seg_gap)
            s_col = steps_media[si][3]
            is_act = (si == idx)
            is_done = (si < idx)
            fill_c = (*s_col, 225) if is_act else ((*s_col, 70) if is_done else (14, 20, 32, 195))
            txt_c = (12, 14, 20) if is_act else (WHITE if is_done else MUTED)
            d.rounded_rectangle((sx0, 13, sx0 + seg_w, 13 + seg_h), radius=7, fill=fill_c, outline=(*s_col, 220 if is_act else 110), width=2 if is_act else 1)
            draw_text_fit(d, (sx0 + 4, 16), f"0{si + 1}", seg_w - 8, base_size=16, bold=True, fill=txt_c, align_center=True)

    # Bottom caption + live animated step progress bar along bottom edge
    fy = h - 36
    draw_text_fit(d, (14, fy + 4), cap_cur, w - 28, base_size=19, bold=True, fill=GOLD_SOFT)
    bar_w = int((w - 8) * max(0.06, min(1.0, step_local_prog)))
    d.rounded_rectangle((4, h - 6, 4 + bar_w, h - 2), radius=2, fill=(*col_cur, 245))
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=15, outline=(*col_cur, 225), width=3)
    canvas.paste(sub, (x0, y0))


def compute_p03_step_triggers(beats_by_id: Dict[str, dict]) -> Tuple[List[float], bool]:
    """Compute exact spoken timestamps of Steps #01..#04 from B05/B06 narration text."""
    b5 = beats_by_id["B05"]
    b6 = beats_by_id["B06"]
    t5, d5, n5 = b5["start_s"], b5["duration_s"], b5["narration"]
    t6, d6, n6 = b6["start_s"], b6["duration_s"], b6["narration"]

    def kw_time(start_s: float, dur_s: float, txt: str, kw: str, default_frac: float) -> float:
        pos = txt.find(kw)
        if pos >= 0:
            return start_s + (pos / max(1, len(txt))) * dur_s
        return start_s + default_frac * dur_s

    # Case 1: All 4 steps are inside B06 (e.g. scheme_P where B05 is Tier-3 overview)
    if ("第一步" not in n5) and ("第一步" in n6):
        return (
            [
                b6["start_s"] + 0.10,
                kw_time(t6, d6, n6, "第二步", 0.38) - 0.15,
                kw_time(t6, d6, n6, "第三步", 0.58) - 0.15,
                kw_time(t6, d6, n6, "第四步", 0.78) - 0.15,
            ],
            True,
        )

    # Case 2: Steps #01-#02 in B05, Steps #03-#04 in B06 (scheme_Q, scheme_R, scheme_S)
    return (
        [
            t5 + 0.10,
            kw_time(t5, d5, n5, "第二步", 0.56) - 0.15,
            t6 - 0.08,
            kw_time(t6, d6, n6, "第四步", 0.45) - 0.15,
        ],
        False,
    )


def draw_true_circular_arc(
    glow_draw: ImageDraw.ImageDraw,
    crisp_draw: ImageDraw.ImageDraw,
    cx: float,
    cy: float,
    radius: float,
    deg_start: float,
    deg_end: float,
    progress: float,
    color: Tuple[int, int, int],
    t: float,
    phase: float = 0.0,
    ss: int = 2,
) -> None:
    """2x-supersampled true geometric circular arc with real Gaussian optical bloom, tangential arrowhead, and orbiting comet."""
    if progress <= 0.02:
        return
    p = min(1.0, progress)
    span = deg_end - deg_start
    cur_end = deg_start + span * p
    steps = max(10, int(64 * p))
    pts: List[Tuple[float, float]] = []
    for i in range(steps + 1):
        ang = math.radians(deg_start + (cur_end - deg_start) * (i / steps))
        pts.append(((cx + radius * math.cos(ang)) * ss, (cy + radius * math.sin(ang)) * ss))

    if len(pts) >= 2:
        # Smooth optical bloom on glow layer + razor-sharp vector core on crisp 2x layer
        glow_draw.line(pts, fill=(*color, 185), width=9 * ss, joint="curve")
        crisp_draw.line(pts, fill=(*color, 255), width=4 * ss, joint="curve")

        end_rad = math.radians(cur_end)
        tx, ty = pts[-1]
        tang = end_rad + (math.pi / 2.0 if span >= 0 else -math.pi / 2.0)
        ah = 16 * ss
        arrow_poly = [
            (tx + 4 * ss * math.cos(tang), ty + 4 * ss * math.sin(tang)),
            (tx - ah * math.cos(tang - 0.48), ty - ah * math.sin(tang - 0.48)),
            (tx - ah * math.cos(tang + 0.48), ty - ah * math.sin(tang + 0.48)),
        ]
        glow_draw.polygon(arrow_poly, fill=(*color, 190))
        crisp_draw.polygon(arrow_poly, fill=(*color, 255))

        if p >= 0.60:
            u_orb = ((t * 0.58) + phase) % 1.0
            if u_orb <= p:
                for tail_i in range(5, -1, -1):
                    u_t = max(0.0, u_orb - tail_i * 0.032)
                    ang_t = math.radians(deg_start + span * u_t)
                    ox = (cx + radius * math.cos(ang_t)) * ss
                    oy = (cy + radius * math.sin(ang_t)) * ss
                    if tail_i == 0:
                        glow_draw.ellipse((ox - 12 * ss, oy - 12 * ss, ox + 12 * ss, oy + 12 * ss), fill=(*color, 220))
                        crisp_draw.ellipse((ox - 5 * ss, oy - 5 * ss, ox + 5 * ss, oy + 5 * ss), fill=(255, 255, 255, 255))
                    else:
                        r_t = max(2, 6 - tail_i) * ss
                        crisp_draw.ellipse((ox - r_t, oy - r_t, ox + r_t, oy + r_t), fill=(*color, max(32, 145 - tail_i * 24)))


def draw_animated_p03_closed_loop(
    ep_dir: Path,
    frame: Image.Image,
    p3: dict,
    t: float,
    beat: dict,
    beats_by_id: Dict[str, dict],
    is_16x9: bool,
    cx0: int,
    cx1: int,
    cy0: int,
    cy1: int,
) -> None:
    """True 1:1 Geometric Circular Closed-Loop (#01 12-o'clock -> #02 3-o'clock -> #03 6-o'clock -> #04 9-o'clock)
    mounted on a visible 360-degree double concentric orbital dial, paired with a live step-switching video monitor."""
    d = ImageDraw.Draw(frame, "RGBA")
    triggers, b05_is_preface = compute_p03_step_triggers(beats_by_id)

    # If B05 is Tier-3 preface (scheme_P), render clean vivid Tier-3 Bento during B05 before switching to loop in B06!
    if b05_is_preface and t < beats_by_id["B06"]["start_s"] - 0.12:
        b5 = beats_by_id["B05"]
        p_b5 = (t - b5["start_s"]) / max(0.2, b5["duration_s"])
        pf = p3["b05_preface"]
        draw_bento_card(ep_dir, frame, (cx0, cy0, cx1, cy1), *pf[:7], p_b5, t, accent=pf[7])
        return

    p3_end = beats_by_id["B06"]["end_s"]
    active_step = 1
    for i in range(4):
        if t >= triggers[i]:
            active_step = i + 1
    next_trig = triggers[active_step] if active_step < 4 else p3_end
    cur_trig = triggers[active_step - 1]
    step_elapsed = max(0.0, t - cur_trig)
    step_local_prog = step_elapsed / max(0.4, next_trig - cur_trig)

    nodes = p3["nodes"]
    steps_media = p3["step_media"]
    hub_l1, hub_l2 = p3["hub_title"]

    if not is_16x9:
        # 1. Top Dynamic Step-Switching Video Viewport
        mon_rect = (cx0, cy0, cx1, cy0 + 352)
        draw_step_switching_video_monitor(ep_dir, frame, mon_rect, steps_media, active_step, step_local_prog, step_elapsed, t)

        # 2. Exact 1:1 True Circular Arena (Rx == Ry == R_orb = 272px) + 4 Uniform Cards (276 x 146)
        CX = (cx0 + cx1) // 2
        CY = (cy0 + 366 + cy1) // 2 + 2
        R_orb = 272
        nw_u, nh_u = 276, 146
        r_core, r_halo = 80, 100
        centers = [
            (CX, CY - R_orb),  # #01 12 o'clock
            (CX + R_orb, CY),  # #02 3 o'clock
            (CX, CY + R_orb),  # #03 6 o'clock
            (CX - R_orb, CY),  # #04 9 o'clock
        ]
        boxes = [
            (cx_i - nw_u // 2, cy_i - nh_u // 2, cx_i + nw_u // 2, cy_i + nh_u // 2)
            for (cx_i, cy_i) in centers
        ]
        arc_angles = [
            (-57.0, -17.5, nodes[1][3]),
            (17.5, 57.0, nodes[2][3]),
            (123.0, 162.5, nodes[3][3]),
            (197.5, 237.0, nodes[0][3]),
        ]
        assert_no_overlap([
            ("mon", mon_rect),
            ("hub", (CX - r_halo, CY - r_halo, CX + r_halo, CY + r_halo)),
            ("n1", boxes[0]), ("n2", boxes[1]), ("n3", boxes[2]), ("n4", boxes[3]),
        ])
    else:
        # 16:9 Left: Huge Dynamic Step-Switching Video Player + Active Step & Quote Card
        lx1 = cx0 + 696
        mon_rect = (cx0, cy0, lx1, cy0 + 458)
        draw_step_switching_video_monitor(ep_dir, frame, mon_rect, steps_media, active_step, step_local_prog, step_elapsed, t)

        qy0 = cy0 + 476
        act_col = nodes[active_step - 1][3]
        d.rounded_rectangle((cx0, qy0, lx1, cy1), radius=18, fill=CARD_BG_ALT, outline=(*act_col, 205), width=2)
        draw_text_fit(d, (cx0 + 22, qy0 + 18), f"当前拆解 >> {nodes[active_step - 1][0]} · {nodes[active_step - 1][1]}", lx1 - cx0 - 44, base_size=25, bold=True, fill=act_col)
        draw_text_fit(d, (cx0 + 22, qy0 + 62), steps_media[active_step - 1][2], lx1 - cx0 - 44, base_size=21, bold=True, fill=WHITE)
        d.line([(cx0 + 22, qy0 + 110), (lx1 - 22, qy0 + 110)], fill=(255, 180, 42, 95), width=1)
        q_lines = wrap_text(d, p3["quote"], F_TAG, lx1 - cx0 - 44)[:2]
        for qi, qln in enumerate(q_lines):
            d.text((cx0 + 22, qy0 + 128 + qi * 34), qln, font=F_TAG, fill=GOLD_SOFT)

        # 16:9 Right: Exact 1:1 True Circular Arena (Rx == Ry == R_orb = 248px) + 4 Uniform Cards (266 x 136)
        rx0 = lx1 + 24
        CX = (rx0 + cx1) // 2
        CY = (cy0 + cy1) // 2
        R_orb = 248
        nw_u, nh_u = 266, 136
        r_core, r_halo = 74, 92
        centers = [
            (CX, CY - R_orb),
            (CX + R_orb, CY),
            (CX, CY + R_orb),
            (CX - R_orb, CY),
        ]
        boxes = [
            (cx_i - nw_u // 2, cy_i - nh_u // 2, cx_i + nw_u // 2, cy_i + nh_u // 2)
            for (cx_i, cy_i) in centers
        ]
        arc_angles = [
            (-56.0, -18.5, nodes[1][3]),
            (18.5, 56.0, nodes[2][3]),
            (124.0, 161.5, nodes[3][3]),
            (198.5, 236.0, nodes[0][3]),
        ]
        assert_no_overlap([
            ("hub16", (CX - r_halo, CY - r_halo, CX + r_halo, CY + r_halo)),
            ("n1_16", boxes[0]), ("n2_16", boxes[1]), ("n3_16", boxes[2]), ("n4_16", boxes[3]),
        ])

    # 3. 2x-Supersampled Anti-Aliased Circular Dial + Optical Bloom Arcs + Medallion Rings (zero staircase jaggies!)
    SS = 2
    pad_a = R_orb + 42
    ax0, ay0 = max(0, CX - pad_a), max(0, CY - pad_a)
    ax1, ay1 = min(frame.width, CX + pad_a), min(frame.height, CY + pad_a)
    aw, ah_a = ax1 - ax0, ay1 - ay0
    lcx, lcy = CX - ax0, CY - ay0

    glow_2x = Image.new("RGBA", (aw * SS, ah_a * SS), (0, 0, 0, 0))
    crisp_2x = Image.new("RGBA", (aw * SS, ah_a * SS), (0, 0, 0, 0))
    gd = ImageDraw.Draw(glow_2x, "RGBA")
    cd = ImageDraw.Draw(crisp_2x, "RGBA")

    r_outer_track = R_orb + 16
    r_inner_track = R_orb - 16
    r_mid_ring = (r_halo + r_inner_track) // 2

    def ell_2x(drw: ImageDraw.ImageDraw, rad: float, fill=None, outline=None, width_1x: int = 1) -> None:
        drw.ellipse(
            ((lcx - rad) * SS, (lcy - rad) * SS, (lcx + rad) * SS, (lcy + rad) * SS),
            fill=fill, outline=outline, width=width_1x * SS,
        )

    ell_2x(cd, r_outer_track, outline=(255, 196, 88, 44), width_1x=1)
    ell_2x(gd, R_orb, outline=(255, 196, 88, 65), width_1x=5)
    ell_2x(cd, R_orb, outline=(255, 206, 112, 125), width_1x=2)
    ell_2x(cd, r_inner_track, outline=(56, 194, 252, 46), width_1x=1)
    ell_2x(cd, r_mid_ring, fill=(255, 180, 42, 12), outline=(255, 180, 42, 48), width_1x=1)

    for deg_t in range(0, 360, 10):
        rad_t = math.radians(deg_t)
        t_in = R_orb - (9 if deg_t % 30 == 0 else 5)
        t_out = R_orb + (9 if deg_t % 30 == 0 else 5)
        al_t = 105 if deg_t % 30 == 0 else 48
        cd.line(
            [
                ((lcx + t_in * math.cos(rad_t)) * SS, (lcy + t_in * math.sin(rad_t)) * SS),
                ((lcx + t_out * math.cos(rad_t)) * SS, (lcy + t_out * math.sin(rad_t)) * SS),
            ],
            fill=(255, 212, 128, al_t),
            width=(2 if deg_t % 30 == 0 else 1) * SS,
        )

    spoke_degs = [-90.0, 0.0, 90.0, 180.0]
    for si_s in range(active_step):
        s_rad = math.radians(spoke_degs[si_s])
        s_col = nodes[si_s][3]
        s_end = R_orb - (nh_u // 2 if si_s in (0, 2) else nw_u // 2) - 4
        if s_end > r_halo + 4:
            cd.line(
                [
                    ((lcx + (r_halo + 2) * math.cos(s_rad)) * SS, (lcy + (r_halo + 2) * math.sin(s_rad)) * SS),
                    ((lcx + s_end * math.cos(s_rad)) * SS, (lcy + s_end * math.sin(s_rad)) * SS),
                ],
                fill=(*s_col, 145 if si_s == active_step - 1 else 72),
                width=2 * SS,
            )

    # Central Layered Medallion Hub Circles (2x anti-aliased)
    pulse_r = r_halo + 6.0 * (0.5 + 0.5 * math.sin(t * 4.0))
    ell_2x(gd, pulse_r, fill=(255, 180, 42, 34), outline=(255, 198, 92, 95), width_1x=3)
    ell_2x(cd, pulse_r, fill=(255, 180, 42, 20), outline=(255, 206, 110, 125), width_1x=2)
    ell_2x(cd, r_core + 6, fill=(28, 22, 14, 215), outline=(255, 180, 42, 140), width_1x=1)
    ell_2x(cd, r_core, fill=(16, 22, 38, 252), outline=GOLD, width_1x=3)

    # Progressive True Circular Glowing Arcs along exact radius R_orb
    if active_step >= 2:
        p_a1 = min(1.0, (t - triggers[1]) / 0.45)
        draw_true_circular_arc(gd, cd, lcx, lcy, R_orb, arc_angles[0][0], arc_angles[0][1], p_a1, arc_angles[0][2], t, phase=0.0, ss=SS)
    if active_step >= 3:
        p_a2 = min(1.0, (t - triggers[2]) / 0.45)
        draw_true_circular_arc(gd, cd, lcx, lcy, R_orb, arc_angles[1][0], arc_angles[1][1], p_a2, arc_angles[1][2], t, phase=0.25, ss=SS)
    if active_step >= 4:
        p_a3 = min(1.0, (t - triggers[3]) / 0.45)
        draw_true_circular_arc(gd, cd, lcx, lcy, R_orb, arc_angles[2][0], arc_angles[2][1], p_a3, arc_angles[2][2], t, phase=0.50, ss=SS)
        if t - triggers[3] > 0.35:
            p_a4 = min(1.0, (t - triggers[3] - 0.35) / 0.50)
            draw_true_circular_arc(gd, cd, lcx, lcy, R_orb, arc_angles[3][0], arc_angles[3][1], p_a4, arc_angles[3][2], t, phase=0.75, ss=SS)

    glow_1x = glow_2x.resize((aw, ah_a), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=6))
    crisp_1x = crisp_2x.resize((aw, ah_a), Image.Resampling.LANCZOS)
    comb_ring = Image.alpha_composite(glow_1x, crisp_1x)
    base_patch = frame.crop((ax0, ay0, ax1, ay1)).convert("RGBA")
    frame.paste(Image.alpha_composite(base_patch, comb_ring).convert("RGB"), (ax0, ay0))

    # Central Hub Typography
    draw_text_fit(d, (CX - r_core + 12, CY - 32), hub_l1, (r_core - 12) * 2, base_size=24, bold=True, fill=GOLD_BRIGHT, align_center=True)
    d.line([(CX - r_core + 26, CY), (CX + r_core - 26, CY)], fill=(255, 180, 42, 115), width=1)
    draw_text_fit(d, (CX - r_core + 12, CY + 7), hub_l2, (r_core - 12) * 2, base_size=23, bold=True, fill=WHITE, align_center=True)

    # 6. 4 Uniform Symmetrical Jewel Nodes (1 -> 2 -> 3 -> 4)
    for idx_n in range(active_step):
        n_title, n_big, n_sub, n_col = nodes[idx_n]
        pop = ease_out((t - triggers[idx_n]) / 0.30)
        x0_n, y0_n, x1_n, y1_n = boxes[idx_n]
        y_slide = int((1.0 - pop) * 14)
        rect_n = (x0_n, y0_n + y_slide, x1_n, y1_n + y_slide)
        nw = x1_n - x0_n
        is_cur = (idx_n == active_step - 1)

        if is_cur:
            glow_a = int(68 + 46 * (0.5 + 0.5 * math.sin(t * 6.0)))
            d.rounded_rectangle((rect_n[0] - 6, rect_n[1] - 6, rect_n[2] + 6, rect_n[3] + 6), radius=22, fill=(*n_col, glow_a // 2), outline=(*n_col, glow_a + 85), width=3)

        d.rounded_rectangle(rect_n, radius=17, fill=(19, 27, 45, 248) if is_cur else (16, 23, 38, 244), outline=(*n_col, 245 if is_cur else 185), width=3 if is_cur else 2)
        d.rounded_rectangle((rect_n[0] + 1, rect_n[1] + 14, rect_n[0] + 7, rect_n[3] - 14), radius=3, fill=n_col)

        pill_txt = clean_txt(n_title)
        pw = min(nw - 28, int(d.textlength(pill_txt, font=load_font(19, True))) + 22)
        d.rounded_rectangle((rect_n[0] + 16, rect_n[1] + 11, rect_n[0] + 16 + pw, rect_n[1] + 41), radius=8, fill=(*n_col, 238 if is_cur else 52), outline=n_col, width=1)
        draw_text_fit(
            d, (rect_n[0] + 24, rect_n[1] + 15), pill_txt, pw - 16,
            base_size=19, bold=True, fill=(12, 14, 20) if is_cur else n_col,
        )
        draw_text_fit(d, (rect_n[0] + 18, rect_n[1] + 50), n_big, nw - 32, base_size=28 if not is_16x9 else 26, bold=True, fill=WHITE)
        draw_text_fit(d, (rect_n[0] + 18, rect_n[3] - 38), n_sub, nw - 32, base_size=18 if not is_16x9 else 17, bold=True, fill=GOLD_SOFT)


def draw_live_badge(draw: ImageDraw.ImageDraw, x: int, y: int, label: str, t: float, accent=RED) -> Tuple[int, int, int, int]:
    label = clean_txt(label)
    tw = int(draw.textlength(label, font=F_TINY))
    bw, bh = tw + 34, 28
    draw.rounded_rectangle((x, y, x + bw, y + bh), radius=8, fill=(10, 15, 26, 205), outline=(*accent, 210), width=1)
    pulse = int(165 + 90 * (0.5 + 0.5 * math.sin(t * 6.5)))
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
    zoom_out: bool = False,
) -> None:
    """Edge-to-edge vivid cinematic viewport with smooth bottom vignette fade (no heavy black bars)."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    if w < 60 or h < 72:
        return
    pan_dir = -0.07 if zoom_out else 0.07
    ph = crop_ken_burns(get_photo(ep_dir, photo_name), w, h, prog, zoom=0.13, pan_x=pan_dir, zoom_out=zoom_out)

    # Smooth bottom gradient vignette over bottom 26% so caption floats over rich imagery
    arr = np.asarray(ph, dtype=np.float32)
    grad_h = min(h // 2, 54)
    if grad_h > 12 and caption_text:
        alpha = np.linspace(0.0, 0.82, grad_h, dtype=np.float32)[:, None, None]
        arr[-grad_h:] = arr[-grad_h:] * (1.0 - alpha) + np.array([8, 12, 20], dtype=np.float32) * alpha
    sub = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(sub, "RGBA")

    b1 = draw_live_badge(d, 10, 10, badge_text, t, accent)
    if caption_text:
        fy = h - 32
        b2 = (0, fy, w, h)
        assert_no_overlap([("mon_top", b1), ("mon_foot", b2)])
        draw_text_fit(d, (12, fy + 4), caption_text, w - 24, base_size=18, bold=True, fill=GOLD_SOFT)

    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=13, outline=(*accent, 200), width=2)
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
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    ph = crop_ken_burns(get_photo(ep_dir, bg_photo), w, h, prog, zoom=0.10)
    arr = (np.asarray(ph, dtype=np.float32) * 0.30 + np.array([11, 16, 28], dtype=np.float32) * 0.70).astype(np.uint8)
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
        d.rounded_rectangle((12, ry0, w - 12, ry1), radius=10, fill=(14, 21, 36, 224), outline=(*col, 150), width=1)
        tag_w = 92
        d.rounded_rectangle((18, ry0 + 6, 18 + tag_w, ry1 - 6), radius=7, fill=(*col, 56), outline=col, width=2)
        draw_text_fit(d, (22, ry0 + (rh - 24) // 2), tag, tag_w - 8, base_size=21, bold=True, fill=col, align_center=True)

        bx0 = 18 + tag_w + 12
        bx1_max = w - 22
        fill_w = int((bx1_max - bx0) * max(0.10, min(1.0, bar_frac)) * reveal)
        d.rounded_rectangle((bx0, ry0 + 7, bx0 + fill_w, ry1 - 7), radius=7, fill=(*col, 58))

        rv_font = load_font(20, True)
        rv_txt = clean_txt(right_val)
        rvw = int(d.textlength(rv_txt, font=rv_font))
        rv_x = w - 24 - rvw
        d.text((rv_x, ry0 + (rh - 22) // 2), rv_txt, font=rv_font, fill=col)
        draw_text_fit(d, (bx0 + 10, ry0 + (rh - 23) // 2), desc, max(80, rv_x - bx0 - 20), base_size=21, bold=True, fill=WHITE)

    assert_no_overlap([("board_top", b_top), ("board_rows", (12, top_y, w - 12, h - 8))])
    d.rounded_rectangle((0, 0, w - 1, h - 1), radius=14, outline=(255, 180, 42, 165), width=2)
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
    hide_title: bool = False,
    total_pages: int = 8,
) -> None:
    d = ImageDraw.Draw(frame, "RGBA")
    stamp_label = clean_txt(stamp_label)
    if not is_16x9:
        sx0, sx1 = 80, 948
        sw = int(d.textlength(stamp_label, font=F_STAMP)) + 52
        d.rounded_rectangle((sx0, 54, sx0 + sw, 94), radius=10, fill=(24, 18, 10, 232), outline=GOLD, width=2)
        d.ellipse((sx0 + 14, 67, sx0 + 26, 79), fill=ORANGE)
        d.text((sx0 + 34, 60), stamp_label, font=F_STAMP, fill=GOLD)

        ptxt = f"P{page_idx:02d} / {total_pages:02d}"
        pw = int(d.textlength(ptxt, font=F_PTAG)) + 28
        d.rounded_rectangle((sx1 - pw, 56, sx1, 92), radius=9, fill=(18, 25, 40, 215), outline=(90, 110, 140, 140), width=1)
        d.text((sx1 - pw + 14, 62), ptxt, font=F_PTAG, fill=MUTED)

        if show_persona:
            d.rounded_rectangle((sx0 + 36, 104, sx1 - 36, 146), radius=21, fill=(42, 28, 8, 246), outline=GOLD, width=2)
            draw_text_fit(d, (sx0 + 48, 112), "★ 老雷拆暗账 · 不带货不听公关稿，只扒真账本 ★", sx1 - sx0 - 96, base_size=22, bold=True, fill=GOLD_SOFT, align_center=True)
            hy = 158
        else:
            hy = 114

        if not hide_title:
            draw_text_fit(d, (sx0, hy), title, sx1 - sx0, base_size=38, bold=True, fill=WHITE)
            draw_text_fit(d, (sx0, hy + 50), kicker, sx1 - sx0, base_size=21, bold=False, fill=MUTED)
            d.line([(sx0, hy + 84), (sx1, hy + 84)], fill=(255, 180, 42, 95), width=2)

        sub_lines = wrap_text(d, subtitle, F_SUB, sx1 - sx0 - 44)[:2]
        sh = 54 if len(sub_lines) == 1 else 96
        sy0 = 1478 - sh // 2
        d.rounded_rectangle((sx0, sy0, sx1, sy0 + sh), radius=14, fill=(10, 15, 26, 242), outline=(255, 180, 42, 195), width=2)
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

        ptxt = f"P{page_idx:02d} / {total_pages:02d}"
        pw = int(d.textlength(ptxt, font=F_PTAG)) + 28
        d.rounded_rectangle((sx1 - pw, 36, sx1, 72), radius=9, fill=(18, 25, 40, 215), outline=(90, 110, 140, 140), width=1)
        d.text((sx1 - pw + 14, 42), ptxt, font=F_PTAG, fill=MUTED)

        if not hide_title:
            tw_h = draw_text_fit(d, (sx0, 88), title, 920, base_size=36, bold=True, fill=WHITE)
            draw_text_fit(d, (sx0 + tw_h + 24, 98), kicker, sx1 - (sx0 + tw_h + 24), base_size=21, bold=False, fill=MUTED)
            d.line([(sx0, 140), (sx1, 140)], fill=(255, 180, 42, 95), width=2)

        sub_lines = wrap_text(d, subtitle, F_SUB_16, sx1 - sx0 - 60)[:2]
        sh = 52 if len(sub_lines) == 1 else 88
        sy0 = 960 - sh // 2
        d.rounded_rectangle((sx0, sy0, sx1, sy0 + sh), radius=13, fill=(10, 15, 26, 242), outline=(255, 180, 42, 195), width=2)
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
    zoom_out: bool = False,
) -> None:
    x0, y0, x1, y1 = rect
    d = ImageDraw.Draw(frame, "RGBA")
    d.rounded_rectangle(rect, radius=18, fill=CARD_BG, outline=(*accent, 195), width=2)
    pill = clean_txt(pill)
    pw = int(d.textlength(pill, font=F_TAG)) + 26
    d.rounded_rectangle((x0 + 16, y0 + 14, x0 + 16 + pw, y0 + 50), radius=9, fill=(*accent, 48), outline=accent, width=2)
    d.text((x0 + 29, y0 + 19), pill, font=F_TAG, fill=accent)
    draw_text_fit(d, (x0 + 28 + pw, y0 + 17), headline, (x1 - 16) - (x0 + 28 + pw), base_size=28, bold=True, fill=WHITE)

    my0 = y1 - 66
    d.rounded_rectangle((x0 + 16, my0, x1 - 16, y1 - 12), radius=11, fill=(10, 16, 28, 236), outline=(*accent, 110), width=1)
    tr_txt = clean_txt(tag_right)
    tw = int(d.textlength(tr_txt, font=F_TAG))
    d.text((x1 - 30 - tw, my0 + 14), tr_txt, font=F_TAG, fill=GOLD_SOFT)
    draw_text_fit(d, (x0 + 28, my0 + 9), big_metric, max(100, (x1 - 42 - tw) - (x0 + 28)), base_size=31, bold=True, fill=accent)

    # Maximized vivid photo viewport
    m_top = y0 + 58
    m_bot = my0 - 8
    if m_bot - m_top >= 96:
        draw_photo_monitor(
            ep_dir, frame, (x0 + 16, m_top, x1 - 16, m_bot),
            photo_name, mon_badge, mon_cap, prog, t, accent=accent, zoom_out=zoom_out,
        )


def draw_p06_magazine_card_9x16(
    ep_dir: Path,
    frame: Image.Image,
    rect: Tuple[int, int, int, int],
    pill: str,
    headline: str,
    action_tag: str,
    photo_name: str,
    mon_badge: str,
    accent,
    prog: float,
    t: float,
    zoom_out: bool = False,
) -> None:
    """Spacious 2x2 Magazine Photo-Bento Card for P06 (4 personal suggestions on ONE single page)."""
    x0, y0, x1, y1 = rect
    cw_c = x1 - x0
    d = ImageDraw.Draw(frame, "RGBA")
    d.rounded_rectangle(rect, radius=18, fill=CARD_BG_ALT, outline=(*accent, 210), width=2)

    # Huge vivid cinematic illustration occupying top 56% of card (badge without redundant pill prefix)
    img_h = 322
    draw_photo_monitor(
        ep_dir, frame, (x0 + 14, y0 + 14, x1 - 14, y0 + 14 + img_h),
        photo_name, mon_badge, "", prog, t, accent=accent, zoom_out=zoom_out,
    )

    # Pill + Crisp 2-line bold headline
    ty = y0 + 14 + img_h + 14
    pw = int(d.textlength(clean_txt(pill), font=F_TAG)) + 24
    d.rounded_rectangle((x0 + 16, ty, x0 + 16 + pw, ty + 34), radius=8, fill=(*accent, 52), outline=accent, width=2)
    d.text((x0 + 28, ty + 4), clean_txt(pill), font=F_TAG, fill=accent)

    lines = wrap_text(d, headline, load_font(27, True), cw_c - 32)[:2]
    for li, ln in enumerate(lines):
        d.text((x0 + 16, ty + 46 + li * 38), ln, font=load_font(27, True), fill=WHITE)

    # Bottom glowing action capsule
    ay0 = y1 - 66
    d.rounded_rectangle((x0 + 14, ay0, x1 - 14, y1 - 14), radius=11, fill=(*accent, 34), outline=(*accent, 175), width=2)
    short_act = action_tag.replace("核心动作：", "★ ")
    draw_text_fit(d, (x0 + 22, ay0 + 12), short_act, cw_c - 44, base_size=22, bold=True, fill=GOLD_SOFT, align_center=True)


def draw_exquisite_share_poster(
    frame: Image.Image,
    rect: Tuple[int, int, int, int],
    poster: dict,
    is_16x9: bool,
    prog: float,
    t: float,
) -> None:
    """Dedicated Full-Page Collector's Edition Black-Gold Infographic Share Poster (P07).

    Crafted with luxury obsidian-crimson velvet backdrop, warm golden spotlight, ornamental double-gold
    filigree frame, top share-target gold foil ribbon, red-gold authenticity chop stamp, 5-tier jewel-badge
    quick-reference matrix, and bottom 1-second life-saving mantra strip.
    """
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0

    # 1. Velvet obsidian-to-royal-burgundy background gradient with warm top-center golden radial glow
    yy = np.linspace(0.0, 1.0, h, dtype=np.float32)[:, None]
    xx = np.linspace(-1.0, 1.0, w, dtype=np.float32)[None, :]
    radial = np.exp(-(xx ** 2 * 1.9 + (yy - 0.14) ** 2 * 4.5))
    bg = np.zeros((h, w, 3), dtype=np.float32)
    bg[:, :, 0] = 17 + 22 * (1.0 - np.abs(yy - 0.45)) + 52 * radial
    bg[:, :, 1] = 18 + 10 * (1.0 - yy) + 34 * radial
    bg[:, :, 2] = 30 + 12 * yy + 10 * radial
    sub = Image.fromarray(np.clip(bg, 0, 255).astype(np.uint8))
    d = ImageDraw.Draw(sub, "RGBA")

    # 2. Double ornamental gold frame + 4 corner L-filigree brackets
    d.rounded_rectangle((2, 2, w - 3, h - 3), radius=24, outline=GOLD, width=3)
    d.rounded_rectangle((11, 11, w - 12, h - 12), radius=18, outline=(255, 215, 110, 105), width=1)
    cl = 32
    for cx_c, cy_c, dx, dy in [(18, 18, 1, 1), (w - 19, 18, -1, 1), (18, h - 19, 1, -1), (w - 19, h - 19, -1, -1)]:
        d.line([(cx_c, cy_c), (cx_c + dx * cl, cy_c)], fill=GOLD_BRIGHT, width=4)
        d.line([(cx_c, cy_c), (cx_c, cy_c + dy * cl)], fill=GOLD_BRIGHT, width=4)

    if not is_16x9:
        # Top metallic gold share ribbon with subtle golden shimmer
        rib_y0, rib_y1 = 26, 78
        d.rounded_rectangle((36, rib_y0, w - 36, rib_y1), radius=26, fill=GOLD, outline=GOLD_BRIGHT, width=2)
        shim_x = int(56 + ((t * 180) % max(120, w - 180)))
        d.rounded_rectangle((shim_x, rib_y0 + 3, min(w - 44, shim_x + 70), rib_y1 - 3), radius=20, fill=(255, 244, 195, 95))
        draw_text_fit(d, (54, rib_y0 + 12), poster["ribbon"], w - 108, base_size=23, bold=True, fill=(22, 12, 4), align_center=True)

        # Poster Main Title + Red-Gold Chop Stamp
        stamp_w = 152
        stamp_sub = poster.get("stamp_sub", "2027 珍藏原表")
        d.rounded_rectangle((w - 34 - stamp_w, 94, w - 34, 152), radius=10, fill=(78, 16, 20, 245), outline=GOLD, width=2)
        draw_text_fit(d, (w - 30 - stamp_w, 99), "老雷真账核验", stamp_w - 8, base_size=20, bold=True, fill=GOLD_BRIGHT, align_center=True)
        draw_text_fit(d, (w - 30 - stamp_w, 125), stamp_sub, stamp_w - 8, base_size=16, bold=True, fill=WHITE, align_center=True)

        draw_text_fit(d, (36, 94), poster["poster_title"], w - 82 - stamp_w, base_size=34, bold=True, fill=WHITE)
        draw_text_fit(d, (36, 136), poster["poster_sub"], w - 82 - stamp_w, base_size=19, bold=True, fill=GOLD_SOFT)
        d.line([(34, 168), (w - 34, 168)], fill=(255, 180, 42, 135), width=2)

        # Center 5-row (or 3/4-row) Jewel Matrix
        rows = poster["rows"]
        n_rows = len(rows)
        bot_h = 156 if n_rows <= 3 else 148
        tbl_y0 = 184
        tbl_y1 = h - bot_h - 36
        gap = 22 if n_rows <= 3 else 14
        rh = (tbl_y1 - tbl_y0 - gap * (n_rows - 1)) // n_rows

        for idx, (badge_main, badge_sub, item_title, item_note, verdict, col) in enumerate(rows):
            # Reveal all rows cleanly within first 1.8s-2.6s, then hold 100% crisp for screenshotting!
            speed_mul = 6.2 if n_rows <= 3 else 4.2
            rev = ease_out((prog * speed_mul) - idx * 0.22)
            if rev <= 0.03:
                continue
            ry0 = tbl_y0 + idx * (rh + gap) + int((1.0 - rev) * 14)
            ry1 = ry0 + rh

            d.rounded_rectangle((24, ry0, w - 24, ry1), radius=16, fill=(14, 20, 34, 242), outline=(*col, 220), width=2)
            d.rounded_rectangle((24, ry0 + 14, 33, ry1 - 14), radius=4, fill=col)

            if n_rows <= 3:
                crest_w = 154
                d.rounded_rectangle((42, ry0 + 20, 42 + crest_w, ry1 - 20), radius=14, fill=(*col, 52), outline=col, width=2)
                cy_mid = (ry0 + ry1) // 2
                draw_text_fit(d, (48, cy_mid - 42), badge_main, crest_w - 12, base_size=28, bold=True, fill=col, align_center=True)
                d.line([(56, cy_mid + 2), (42 + crest_w - 14, cy_mid + 2)], fill=(*col, 110), width=1)
                draw_text_fit(d, (48, cy_mid + 14), badge_sub, crest_w - 12, base_size=20, bold=True, fill=GOLD_SOFT, align_center=True)

                verd_w = 148
                vx0 = w - 36 - verd_w
                vy0, vy1 = cy_mid - 28, cy_mid + 28
                d.rounded_rectangle((vx0, vy0, vx0 + verd_w, vy1), radius=28, fill=(*col, 48), outline=col, width=2)
                draw_text_fit(d, (vx0 + 10, vy0 + 15), verdict, verd_w - 20, base_size=21, bold=True, fill=col, align_center=True)

                mx0 = 42 + crest_w + 20
                mw = vx0 - 16 - mx0
                f_nt = load_font(23, True)
                n_lines = wrap_text(d, item_note, f_nt, mw)[:2]
                block_h = 44 + 16 + len(n_lines) * 36
                ty_top = cy_mid - block_h // 2
                draw_text_fit(d, (mx0, ty_top), item_title, mw, base_size=30, bold=True, fill=WHITE)
                d.line([(mx0, ty_top + 46), (mx0 + mw - 10, ty_top + 46)], fill=(255, 180, 42, 85), width=1)
                for ni, nln in enumerate(n_lines):
                    d.text((mx0, ty_top + 60 + ni * 36), nln, font=f_nt, fill=GOLD_SOFT)
            else:
                # Left Jewel Crest (extract bold 2-3 char seal inside 【...】 for 28pt high-impact legibility!)
                crest_w = 128
                seal_txt = badge_main
                if "【" in badge_main and "】" in badge_main:
                    s0 = badge_main.find("【") + 1
                    s1 = badge_main.find("】")
                    seal_txt = badge_main[s0:s1]
                d.rounded_rectangle((40, ry0 + 12, 40 + crest_w, ry1 - 12), radius=12, fill=(*col, 50), outline=col, width=2)
                cy_mid = (ry0 + ry1) // 2
                draw_text_fit(d, (46, cy_mid - 32), seal_txt, crest_w - 12, base_size=28, bold=True, fill=col, align_center=True)
                draw_text_fit(d, (46, cy_mid + 8), badge_sub, crest_w - 12, base_size=18, bold=True, fill=GOLD_SOFT, align_center=True)

                # Right Verdict Stamp Pill
                verd_w = 136
                vx0 = w - 36 - verd_w
                vy0, vy1 = cy_mid - 25, cy_mid + 25
                d.rounded_rectangle((vx0, vy0, vx0 + verd_w, vy1), radius=25, fill=(*col, 44), outline=col, width=2)
                draw_text_fit(d, (vx0 + 8, vy0 + 13), verdict, verd_w - 16, base_size=19, bold=True, fill=col, align_center=True)

                # Middle Concrete Items (large 23pt bold wrapped up to 2 lines) + Crisp 18pt Note
                mx0 = 40 + crest_w + 16
                mw = vx0 - 14 - mx0
                f_it = load_font(23, True)
                t_lines = wrap_text(d, item_title, f_it, mw)[:2]
                if len(t_lines) == 1:
                    d.text((mx0, cy_mid - 32), t_lines[0], font=f_it, fill=WHITE)
                    draw_text_fit(d, (mx0, cy_mid + 8), item_note, mw, base_size=19, bold=False, fill=GOLD_SOFT)
                else:
                    d.text((mx0, ry0 + 16), t_lines[0], font=f_it, fill=WHITE)
                    d.text((mx0, ry0 + 48), t_lines[1], font=f_it, fill=WHITE)
                    draw_text_fit(d, (mx0, ry1 - 38), item_note, mw, base_size=18, bold=False, fill=GOLD_SOFT)

        # Bottom Golden Red-Line Mantra Box + Share Footer
        my0 = h - bot_h - 20
        my1 = h - 24
        d.rounded_rectangle((30, my0, w - 30, my1), radius=16, fill=(54, 24, 12, 246), outline=GOLD, width=2)
        d.rounded_rectangle((46, my0 + 14, 224, my0 + 46), radius=8, fill=GOLD)
        draw_text_fit(d, (52, my0 + 18), "★ 一秒保命死规矩", 166, base_size=19, bold=True, fill=(20, 10, 4), align_center=True)
        draw_text_fit(d, (238, my0 + 17), poster["share_hint"], w - 284, base_size=18, bold=True, fill=GOLD_BRIGHT)
        draw_text_fit(d, (46, my0 + 60), poster["mantra_1"], w - 92, base_size=23, bold=True, fill=WHITE)
        draw_text_fit(d, (46, my0 + 98), poster["mantra_2"], w - 92, base_size=21, bold=True, fill=GOLD_SOFT)
    else:
        # 16:9 Wide Collector's Poster Layout (1728 x 736)
        rib_w = 780
        d.rounded_rectangle((34, 22, 34 + rib_w, 68), radius=23, fill=GOLD, outline=GOLD_BRIGHT, width=2)
        draw_text_fit(d, (50, 32), poster["ribbon"], rib_w - 32, base_size=21, bold=True, fill=(22, 12, 4), align_center=True)

        draw_text_fit(d, (34 + rib_w + 26, 22), poster["poster_title"], w - (34 + rib_w + 210), base_size=30, bold=True, fill=WHITE)
        draw_text_fit(d, (34 + rib_w + 26, 56), poster["poster_sub"], w - (34 + rib_w + 210), base_size=17, bold=True, fill=GOLD_SOFT)

        stamp_w = 156
        stamp_sub_16 = poster.get("stamp_sub", "2027 珍藏原表")
        d.rounded_rectangle((w - 34 - stamp_w, 20, w - 34, 74), radius=10, fill=(78, 16, 20, 245), outline=GOLD, width=2)
        draw_text_fit(d, (w - 30 - stamp_w, 25), "老雷真账核验", stamp_w - 8, base_size=19, bold=True, fill=GOLD_BRIGHT, align_center=True)
        draw_text_fit(d, (w - 30 - stamp_w, 49), stamp_sub_16, stamp_w - 8, base_size=15, bold=True, fill=WHITE, align_center=True)

        d.line([(34, 86), (w - 34, 86)], fill=(255, 180, 42, 135), width=2)

        rows = poster["rows"]
        n_rows = len(rows)
        tbl_y0, tbl_y1 = 100, h - 108
        gap = 18 if n_rows <= 3 else 10
        rh = (tbl_y1 - tbl_y0 - gap * (n_rows - 1)) // n_rows
        for idx, (badge_main, badge_sub, item_title, item_note, verdict, col) in enumerate(rows):
            speed_mul_16 = 6.2 if n_rows <= 3 else 4.2
            rev = ease_out((prog * speed_mul_16) - idx * 0.22)
            if rev <= 0.03:
                continue
            ry0 = tbl_y0 + idx * (rh + gap)
            ry1 = ry0 + rh
            cy_mid = (ry0 + ry1) // 2
            d.rounded_rectangle((34, ry0, w - 34, ry1), radius=13, fill=(14, 20, 34, 236), outline=(*col, 205), width=2)
            d.rounded_rectangle((34, ry0 + 8, 42, ry1 - 8), radius=4, fill=col)

            crest_w = 204 if n_rows <= 3 else 186
            seal_16 = badge_main
            if n_rows > 3 and "【" in badge_main and "】" in badge_main:
                seal_16 = badge_main[badge_main.find("【") + 1 : badge_main.find("】")]
            d.rounded_rectangle((54, ry0 + 10, 54 + crest_w, ry1 - 10), radius=10, fill=(*col, 48), outline=col, width=2)
            draw_text_fit(d, (60, cy_mid - 28), seal_16, crest_w - 12, base_size=26 if n_rows <= 3 else 25, bold=True, fill=col, align_center=True)
            draw_text_fit(d, (60, cy_mid + 6), badge_sub, crest_w - 12, base_size=18 if n_rows <= 3 else 17, bold=True, fill=GOLD_SOFT, align_center=True)

            verd_w = 192 if n_rows <= 3 else 180
            vx0 = w - 52 - verd_w
            d.rounded_rectangle((vx0, cy_mid - 22, vx0 + verd_w, cy_mid + 22), radius=22, fill=(*col, 42), outline=col, width=2)
            draw_text_fit(d, (vx0 + 10, cy_mid - 12), verdict, verd_w - 20, base_size=21 if n_rows <= 3 else 20, bold=True, fill=col, align_center=True)

            mx0 = 54 + crest_w + 26
            mw = vx0 - 24 - mx0
            draw_text_fit(d, (mx0, cy_mid - 32 if n_rows <= 3 else cy_mid - 24), item_title, mw, base_size=28 if n_rows <= 3 else 23, bold=True, fill=WHITE)
            draw_text_fit(d, (mx0, cy_mid + 8 if n_rows <= 3 else cy_mid + 4), item_note, mw, base_size=22 if n_rows <= 3 else 18, bold=True if n_rows <= 3 else False, fill=GOLD_SOFT)

        my0, my1 = h - 94, h - 20
        d.rounded_rectangle((34, my0, w - 34, my1), radius=14, fill=(54, 24, 12, 246), outline=GOLD, width=2)
        d.rounded_rectangle((50, my0 + 16, 232, my1 - 16), radius=8, fill=GOLD)
        draw_text_fit(d, (56, my0 + 25), "★ 一秒保命死规矩", 170, base_size=19, bold=True, fill=(20, 10, 4), align_center=True)
        draw_text_fit(d, (250, my0 + 12), f"{poster['mantra_1']}  |  {poster['mantra_2']}", w - 300, base_size=21, bold=True, fill=WHITE)
        draw_text_fit(d, (250, my0 + 44), poster["share_hint"], w - 300, base_size=18, bold=True, fill=GOLD_BRIGHT)

    frame.paste(sub, (x0, y0))


def draw_live_yield_crash_panel(
    draw: ImageDraw.ImageDraw,
    rect: Tuple[int, int, int, int],
    chart: dict,
    curve_prog: float,
    t: float,
) -> None:
    """Broadcast-grade 30fps animated yield-breakdown area chart (zero line-over-label collision, smooth gradient fill)."""
    x0, y0, x1, y1 = rect
    w, h = x1 - x0, y1 - y0
    draw.rounded_rectangle(rect, radius=15, fill=(10, 15, 27, 248), outline=(56, 194, 252, 175), width=2)

    title_box = (x0 + 14, y0 + 10, x1 - 14, y0 + 38)
    draw_text_fit(draw, (x0 + 16, y0 + 12), chart["title"], w - 32, base_size=19, bold=True, fill=CYAN)

    # Plot coordinates with left Y-axis tick margin
    px0, px1 = x0 + 56, x1 - 24
    py0, py1 = y0 + 62, y1 - 42
    pw_p = max(60, px1 - px0)
    ph_p = max(80, py1 - py0)

    pts_data: List[Tuple[str, float]] = chart["points"]
    v_min, v_max = chart["y_range"]
    thresh = chart["threshold"]

    def val_to_y(val: float) -> float:
        frac = (val - v_min) / max(0.01, v_max - v_min)
        return py1 - max(0.0, min(1.0, frac)) * ph_p

    # Y-axis reference grid lines & clean left tick numbers
    f_ax = load_font(14, True)
    for y_val in (3.00, 2.25):
        gy = int(val_to_y(y_val))
        draw.line([(px0, gy), (px1, gy)], fill=(75, 96, 132, 46), width=1)
        draw.text((x0 + 10, gy - 8), f"{y_val:.1f}%", font=f_ax, fill=(130, 148, 172))

    # Threshold dashed red barrier (1.50% historic floor)
    ty = int(val_to_y(thresh))
    draw.text((x0 + 10, ty - 8), f"{thresh:.1f}%", font=f_ax, fill=RED)
    dash_w = 10
    for dx in range(px0, px1, dash_w * 2):
        draw.line([(dx, ty), (min(px1, dx + dash_w), ty)], fill=(250, 88, 88, 215), width=2)

    # Place threshold pill on the LEFT above dashed line (where curve is ~190px higher at 3.2% -> 2.7%, ZERO line collision!)
    th_txt = clean_txt(chart["threshold_label"])
    th_tw = int(draw.textlength(th_txt, font=load_font(15, True))) + 18
    th_box = (px0 + 4, ty - 31, px0 + 4 + th_tw, ty - 6)
    draw.rounded_rectangle(th_box, radius=6, fill=(52, 16, 22, 242), outline=RED, width=1)
    draw_text_fit(draw, (th_box[0] + 6, th_box[1] + 4), th_txt, th_tw - 12, base_size=14, bold=True, fill=RED, align_center=True)

    # Build smooth cosine-interpolated trajectory across milestones + X-axis labels
    n = len(pts_data)
    xy_pts: List[Tuple[float, float]] = []
    for i, (xlbl, val) in enumerate(pts_data):
        xx = px0 + (i / max(1, n - 1)) * pw_p
        yy = val_to_y(val)
        xy_pts.append((xx, yy))
        f_x = load_font(15, True)
        lw = int(draw.textlength(xlbl, font=f_x))
        draw.text((int(xx - lw / 2), py1 + 10), xlbl, font=f_x, fill=GOLD_SOFT if i == n - 1 else MUTED)

    smooth_pts: List[Tuple[float, float]] = []
    sub_per_seg = 10
    for si in range(n - 1):
        xa, ya = xy_pts[si]
        xb, yb = xy_pts[si + 1]
        for k in range(sub_per_seg):
            u = k / sub_per_seg
            u_cos = (1.0 - math.cos(u * math.pi)) * 0.5
            smooth_pts.append((xa + (xb - xa) * u, ya + (yb - ya) * u_cos))
    smooth_pts.append(xy_pts[-1])

    # Rule 4: curve grows smoothly from 0% progress (strictly zero segment at progress == 0!)
    p = max(0.0, min(1.0, curve_prog))
    if p > 0.015 and len(smooth_pts) >= 2:
        max_idx = max(1, int(round(p * (len(smooth_pts) - 1))))
        drawn = smooth_pts[: max_idx + 1]
        if len(drawn) >= 2:
            # Translucent multi-band gradient area fill under curve (Bloomberg terminal style)
            poly_area = [(drawn[0][0], py1)] + drawn + [(drawn[-1][0], py1)]
            draw.polygon(poly_area, fill=(250, 88, 88, 34))
            mid_y_fill = [(px, min(py1, py + 42)) for (px, py) in drawn]
            poly_upper = [(drawn[0][0], mid_y_fill[0][1])] + drawn + list(reversed(mid_y_fill))
            draw.polygon(poly_upper, fill=(255, 118, 92, 38))

            draw.line(drawn, fill=(250, 88, 88, 78), width=11)
            draw.line(drawn, fill=(255, 128, 102, 252), width=4)

            # Milestone anchor dots along completed portion
            for mi_d, (mx_d, my_d) in enumerate(xy_pts[:-1]):
                if mx_d <= drawn[-1][0] + 1:
                    draw.ellipse((mx_d - 4, my_d - 4, mx_d + 4, my_d + 4), fill=(255, 196, 150, 235))

            hx, hy = drawn[-1]
            pulse = int(8 + 4 * (0.5 + 0.5 * math.sin(t * 7.5)))
            draw.ellipse((hx - pulse, hy - pulse, hx + pulse, hy + pulse), fill=(250, 88, 88, 130))
            draw.ellipse((hx - 5, hy - 5, hx + 5, hy + 5), fill=WHITE)

    # Start anchor value badge (placed above-right of first point, clear of downward curve)
    st_txt = f"{pts_data[0][1]:.2f}%"
    st_box = (px0 + 8, max(y0 + 42, int(xy_pts[0][1]) - 28), px0 + 78, max(y0 + 66, int(xy_pts[0][1]) - 4))
    draw.rounded_rectangle(st_box, radius=6, fill=(18, 26, 42, 230), outline=(168, 184, 206, 130), width=1)
    draw_text_fit(draw, (st_box[0] + 5, st_box[1] + 3), st_txt, 60, base_size=14, bold=True, fill=WHITE, align_center=True)

    boxes_chk = [("c_title", title_box), ("c_thresh", th_box), ("c_start", st_box)]
    if p >= 0.88:
        end_x, end_y = xy_pts[-1]
        bd_txt = clean_txt(chart["break_badge"])
        bd_w = min(pw_p - 20, int(draw.textlength(bd_txt, font=load_font(16, True))) + 20)
        bx0_b = max(px0 + 4, int(end_x) - bd_w - 34)
        by0_b = min(py1 - 28, ty + 8)
        bd_box = (bx0_b, by0_b, bx0_b + bd_w, by0_b + 28)
        draw.rounded_rectangle(bd_box, radius=7, fill=(76, 14, 22, 248), outline=GOLD, width=2)
        draw_text_fit(draw, (bd_box[0] + 7, bd_box[1] + 5), bd_txt, bd_w - 14, base_size=15, bold=True, fill=GOLD_BRIGHT, align_center=True)
        boxes_chk.append(("c_break", bd_box))

        inst_txt = clean_txt(chart["inst_badge"])
        iw = min(pw_p - 90, int(draw.textlength(inst_txt, font=load_font(16, True))) + 22)
        ib_box = (px1 - iw, y0 + 44, px1, y0 + 72)
        draw.rounded_rectangle(ib_box, radius=8, fill=(12, 48, 36, 244), outline=GREEN, width=2)
        draw_text_fit(draw, (ib_box[0] + 8, ib_box[1] + 5), inst_txt, iw - 16, base_size=15, bold=True, fill=GREEN, align_center=True)
        boxes_chk.append(("c_inst", ib_box))

    assert_no_overlap(boxes_chk)


def draw_p01_giant_macro_hook(
    ep_dir: Path,
    frame: Image.Image,
    pg: dict,
    t: float,
    beat: dict,
    b_prog: float,
    is_16x9: bool,
    cx0: int,
    cx1: int,
    cy0: int,
    cy1: int,
) -> None:
    """High-retention P01 First-Frame Architecture with balanced vertical rhythm & broadcast area chart."""
    d = ImageDraw.Draw(frame, "RGBA")
    bid = beat["id"]
    cw = cx1 - cx0
    nar = beat.get("narration", "")
    rev_kw = pg.get("reveal_kw", "先亮一半底牌")
    kw_pos = nar.find(rev_kw)
    rev_frac = (kw_pos / max(1, len(nar))) if kw_pos >= 0 else 0.62
    t_reveal = beat["start_s"] + rev_frac * beat["duration_s"] - 0.12
    susp_sub = pg.get("suspense_sub", "看懂下面这根反向跷跷板 · 年底去银行少踩五年锁死大坑")

    if not is_16x9:
        # 1. Giant 2-Line 68pt First-Frame Hammer Card
        h_card = 354
        d.rounded_rectangle((cx0, cy0, cx1, cy0 + h_card), radius=22, fill=(17, 23, 39, 248), outline=GOLD, width=3)
        d.rounded_rectangle((cx0, cy0 + 22, cx0 + 10, cy0 + h_card - 22), radius=4, fill=RED)

        k_txt = clean_txt(pg["kicker_pill"])
        kw_w = min(cw - 56, int(d.textlength(k_txt, font=load_font(20, True))) + 36)
        kx0 = cx0 + (cw - kw_w) // 2
        d.rounded_rectangle((kx0, cy0 + 16, kx0 + kw_w, cy0 + 52), radius=18, fill=(58, 16, 22, 244), outline=RED, width=2)
        draw_text_fit(d, (kx0 + 14, cy0 + 22), k_txt, kw_w - 28, base_size=20, bold=True, fill=GOLD_BRIGHT, align_center=True)

        draw_text_fit(d, (cx0 + 26, cy0 + 66), pg["line1"], cw - 52, base_size=68, bold=True, fill=GOLD, align_center=True)
        draw_text_fit(d, (cx0 + 26, cy0 + 156), pg["line2"], cw - 52, base_size=64, bold=True, fill=WHITE, align_center=True)

        d.line([(cx0 + 28, cy0 + 244), (cx1 - 28, cy0 + 244)], fill=(255, 180, 42, 95), width=1)

        pl_txt, pl_col = pg["pill_l"]
        pr_txt, pr_col = pg["pill_r"]
        py0_p, py1_p = cy0 + 262, cy0 + 334
        d.rounded_rectangle((cx0 + 24, py0_p, cx0 + cw // 2 - 10, py1_p), radius=12, fill=(*pl_col, 48), outline=pl_col, width=2)
        draw_text_fit(d, (cx0 + 34, py0_p + 18), pl_txt, cw // 2 - 54, base_size=29, bold=True, fill=pl_col, align_center=True)
        d.rounded_rectangle((cx0 + cw // 2 + 10, py0_p, cx1 - 24, py1_p), radius=12, fill=(*pr_col, 48), outline=pr_col, width=2)
        draw_text_fit(d, (cx0 + cw // 2 + 20, py0_p + 18), pr_txt, cw // 2 - 54, base_size=29, bold=True, fill=pr_col, align_center=True)

        # 2. Lower Dynamic Arena (balanced 434px split + 168px metrics + compact 134px 2-line bottom capsule)
        low_y0 = cy0 + h_card + 20
        if bid == "B01":
            d.rounded_rectangle((cx0, low_y0, cx1, cy1), radius=22, fill=CARD_BG, outline=(255, 180, 42, 195), width=2)
            draw_live_badge(d, cx0 + 20, low_y0 + 14, pg["terminal_badge"], t, RED)

            sp_y0 = low_y0 + 54
            sp_y1 = cy1 - 338
            draw_photo_monitor(
                ep_dir, frame, (cx0 + 18, sp_y0, cx0 + 358, sp_y1),
                pg["b01_photo"], pg["b01_photo_badge"], pg["b01_photo_cap"], b_prog, t, accent=ORANGE,
            )
            p_curve = min(1.0, max(0.0, (t - beat["start_s"]) / 4.2))
            draw_live_yield_crash_panel(d, (cx0 + 374, sp_y0, cx1 - 18, sp_y1), pg["chart"], p_curve, t)

            m_y0 = sp_y1 + 16
            m_y1 = m_y0 + 166
            for mi, (m_lbl, m_big, m_sub, m_col) in enumerate(pg["metrics"]):
                mx0 = cx0 + 18 if mi == 0 else cx0 + cw // 2 + 8
                mx1 = cx0 + cw // 2 - 8 if mi == 0 else cx1 - 18
                d.rounded_rectangle((mx0, m_y0, mx1, m_y1), radius=15, fill=(14, 21, 36, 244), outline=(*m_col, 205), width=2)
                d.rounded_rectangle((mx0 + 14, m_y0 + 2, mx1 - 14, m_y0 + 6), radius=2, fill=(*m_col, 180))
                draw_text_fit(d, (mx0 + 18, m_y0 + 16), m_lbl, (mx1 - mx0) - 36, base_size=21, bold=True, fill=MUTED)
                draw_text_fit(d, (mx0 + 18, m_y0 + 50), m_big, (mx1 - mx0) - 36, base_size=49, bold=True, fill=m_col)
                draw_text_fit(d, (mx0 + 18, m_y1 - 38), m_sub, (mx1 - mx0) - 36, base_size=20, bold=True, fill=GOLD_SOFT)

            sec_y0 = m_y1 + 16
            sec_y1 = cy1 - 16
            mid_sy = (sec_y0 + sec_y1) // 2
            if t < t_reveal:
                d.rounded_rectangle((cx0 + 18, sec_y0, cx1 - 18, sec_y1), radius=15, fill=(20, 28, 46, 242), outline=(56, 194, 252, 185), width=2)
                draw_text_fit(d, (cx0 + 32, mid_sy - 36), pg["suspense_prompt"], cw - 64, base_size=26, bold=True, fill=CYAN, align_center=True)
                draw_text_fit(d, (cx0 + 32, mid_sy + 8), susp_sub, cw - 64, base_size=21, bold=True, fill=MUTED, align_center=True)
            else:
                pop_r = ease_out((t - t_reveal) / 0.28)
                ry_off = int((1.0 - pop_r) * 14)
                d.rounded_rectangle((cx0 + 18, sec_y0 + ry_off, cx1 - 18, sec_y1 + ry_off), radius=15, fill=(46, 26, 10, 246), outline=GOLD, width=3)
                draw_text_fit(d, (cx0 + 32, mid_sy - 38 + ry_off), pg["reveal_title"], cw - 64, base_size=26, bold=True, fill=GOLD_BRIGHT, align_center=True)
                draw_text_fit(d, (cx0 + 32, mid_sy + 8 + ry_off), pg["reveal_formula"], cw - 64, base_size=23, bold=True, fill=WHITE, align_center=True)
        else:
            b2 = pg["b02"]
            d.rounded_rectangle((cx0, low_y0, cx1, cy1), radius=20, fill=CARD_BG, outline=GOLD, width=2)
            draw_text_fit(d, (cx0 + 24, low_y0 + 16), b2["title"], cw - 48, base_size=28, bold=True, fill=GOLD)
            draw_photo_monitor(ep_dir, frame, (cx0 + 20, low_y0 + 64, cx0 + 436, cy1 - 88), b2["photo"], b2["badge"], b2["cap"], b_prog, t, RED)
            rx0 = cx0 + 452
            avail_c = (cy1 - 88) - (low_y0 + 64)
            ch_c = (avail_c - 28) // 3
            card_trigs = [0.0, 0.20, 0.42]
            for idx_c, (ct, csub, col_c) in enumerate(b2["cards"]):
                by_base = low_y0 + 64 + idx_c * (ch_c + 14)
                if b_prog < card_trigs[idx_c]:
                    d.rounded_rectangle((rx0, by_base, cx1 - 20, by_base + ch_c), radius=13, fill=(16, 22, 36, 120), outline=(*col_c, 55), width=1)
                    continue
                pop_c = ease_out((b_prog - card_trigs[idx_c]) / 0.14)
                y_sl = int((1.0 - pop_c) * 14)
                by = by_base + y_sl
                d.rounded_rectangle((rx0, by, cx1 - 20, by + ch_c), radius=13, fill=(22, 31, 50, 246), outline=col_c, width=2)
                d.rounded_rectangle((rx0 + 2, by + 16, rx0 + 8, by + ch_c - 16), radius=3, fill=col_c)
                draw_text_fit(d, (rx0 + 20, by + 22), ct, cx1 - 40 - rx0, base_size=26, bold=True, fill=col_c)
                sub_l2 = wrap_text(d, csub, load_font(21, True), cx1 - 40 - rx0)[:2]
                for si_l, sl_txt in enumerate(sub_l2):
                    d.text((rx0 + 20, by + 68 + si_l * 30), sl_txt, font=load_font(21, True), fill=WHITE)
            d.rounded_rectangle((cx0 + 20, cy1 - 72, cx1 - 20, cy1 - 16), radius=11, fill=(46, 28, 8, 244), outline=GOLD, width=2)
            draw_text_fit(d, (cx0 + 32, cy1 - 56), b2["banner"], cw - 64, base_size=22, bold=True, fill=GOLD_SOFT, align_center=True)
    else:
        mid = (cx0 + cx1) // 2
        lw = (mid - 14) - cx0
        d.rounded_rectangle((cx0, cy0, mid - 14, cy1), radius=22, fill=(17, 23, 39, 248), outline=GOLD, width=3)
        k_txt = clean_txt(pg["kicker_pill"])
        kw_w = min(lw - 48, int(d.textlength(k_txt, font=load_font(19, True))) + 34)
        kx0 = cx0 + (lw - kw_w) // 2
        d.rounded_rectangle((kx0, cy0 + 16, kx0 + kw_w, cy0 + 50), radius=17, fill=(58, 16, 22, 244), outline=RED, width=2)
        draw_text_fit(d, (kx0 + 12, cy0 + 22), k_txt, kw_w - 24, base_size=19, bold=True, fill=GOLD_BRIGHT, align_center=True)

        draw_text_fit(d, (cx0 + 24, cy0 + 66), pg["line1"], lw - 48, base_size=62, bold=True, fill=GOLD, align_center=True)
        draw_text_fit(d, (cx0 + 24, cy0 + 148), pg["line2"], lw - 48, base_size=58, bold=True, fill=WHITE, align_center=True)

        pl_txt, pl_col = pg["pill_l"]
        pr_txt, pr_col = pg["pill_r"]
        d.rounded_rectangle((cx0 + 24, cy0 + 234, cx0 + lw // 2 - 8, cy0 + 298), radius=11, fill=(*pl_col, 48), outline=pl_col, width=2)
        draw_text_fit(d, (cx0 + 34, cy0 + 250), pl_txt, lw // 2 - 52, base_size=26, bold=True, fill=pl_col, align_center=True)
        d.rounded_rectangle((cx0 + lw // 2 + 8, cy0 + 234, mid - 38, cy0 + 298), radius=11, fill=(*pr_col, 48), outline=pr_col, width=2)
        draw_text_fit(d, (cx0 + lw // 2 + 18, cy0 + 250), pr_txt, lw // 2 - 52, base_size=26, bold=True, fill=pr_col, align_center=True)

        ph_16 = pg["b01_photo"] if bid == "B01" else pg["b02"]["photo"]
        bd_16 = pg["b01_photo_badge"] if bid == "B01" else pg["b02"]["badge"]
        cp_16 = pg["b01_photo_cap"] if bid == "B01" else pg["b02"]["cap"]
        draw_photo_monitor(ep_dir, frame, (cx0 + 24, cy0 + 316, mid - 38, cy1 - 22), ph_16, bd_16, cp_16, b_prog, t, ORANGE if bid == "B01" else RED)

        rx0 = mid + 14
        rw = cx1 - rx0
        if bid == "B01":
            d.rounded_rectangle((rx0, cy0, cx1, cy1), radius=22, fill=CARD_BG, outline=(255, 180, 42, 195), width=2)
            draw_live_badge(d, rx0 + 22, cy0 + 16, pg["terminal_badge"], t, RED)
            p_curve = min(1.0, max(0.0, (t - beat["start_s"]) / 4.2))
            draw_live_yield_crash_panel(d, (rx0 + 20, cy0 + 56, cx1 - 20, cy0 + 458), pg["chart"], p_curve, t)

            m_y0, m_y1 = cy0 + 474, cy0 + 640
            for mi, (m_lbl, m_big, m_sub, m_col) in enumerate(pg["metrics"]):
                mx0 = rx0 + 20 if mi == 0 else rx0 + rw // 2 + 8
                mx1 = rx0 + rw // 2 - 8 if mi == 0 else cx1 - 20
                d.rounded_rectangle((mx0, m_y0, mx1, m_y1), radius=14, fill=(14, 21, 36, 244), outline=(*m_col, 205), width=2)
                d.rounded_rectangle((mx0 + 14, m_y0 + 2, mx1 - 14, m_y0 + 6), radius=2, fill=(*m_col, 180))
                draw_text_fit(d, (mx0 + 18, m_y0 + 14), m_lbl, (mx1 - mx0) - 36, base_size=20, bold=True, fill=MUTED)
                draw_text_fit(d, (mx0 + 18, m_y0 + 48), m_big, (mx1 - mx0) - 36, base_size=47, bold=True, fill=m_col)
                draw_text_fit(d, (mx0 + 18, m_y1 - 36), m_sub, (mx1 - mx0) - 36, base_size=19, bold=True, fill=GOLD_SOFT)

            sec_y0, sec_y1 = cy0 + 656, cy1 - 20
            mid_sy = (sec_y0 + sec_y1) // 2
            if t < t_reveal:
                d.rounded_rectangle((rx0 + 20, sec_y0, cx1 - 20, sec_y1), radius=14, fill=(20, 28, 46, 242), outline=(56, 194, 252, 185), width=2)
                draw_text_fit(d, (rx0 + 34, mid_sy - 32), pg["suspense_prompt"], rw - 68, base_size=25, bold=True, fill=CYAN, align_center=True)
                draw_text_fit(d, (rx0 + 34, mid_sy + 8), susp_sub, rw - 68, base_size=20, bold=True, fill=MUTED, align_center=True)
            else:
                d.rounded_rectangle((rx0 + 20, sec_y0, cx1 - 20, sec_y1), radius=14, fill=(46, 26, 10, 246), outline=GOLD, width=3)
                draw_text_fit(d, (rx0 + 34, mid_sy - 34), pg["reveal_title"], rw - 68, base_size=25, bold=True, fill=GOLD_BRIGHT, align_center=True)
                draw_text_fit(d, (rx0 + 34, mid_sy + 8), pg["reveal_formula"], rw - 68, base_size=22, bold=True, fill=WHITE, align_center=True)
        else:
            b2 = pg["b02"]
            d.rounded_rectangle((rx0, cy0, cx1, cy1), radius=22, fill=CARD_BG, outline=GOLD, width=2)
            draw_text_fit(d, (rx0 + 26, cy0 + 22), b2["title"], rw - 52, base_size=27, bold=True, fill=GOLD)
            card_trigs = [0.0, 0.20, 0.42]
            for idx_c, (ct, csub, col_c) in enumerate(b2["cards"]):
                by = cy0 + 84 + idx_c * 198
                if b_prog < card_trigs[idx_c]:
                    d.rounded_rectangle((rx0 + 24, by, cx1 - 24, by + 174), radius=15, fill=(16, 22, 36, 120), outline=(*col_c, 55), width=1)
                    continue
                d.rounded_rectangle((rx0 + 24, by, cx1 - 24, by + 174), radius=15, fill=(22, 31, 50, 246), outline=col_c, width=2)
                d.rounded_rectangle((rx0 + 26, by + 18, rx0 + 32, by + 156), radius=3, fill=col_c)
                draw_text_fit(d, (rx0 + 48, by + 32), ct, rw - 96, base_size=29, bold=True, fill=col_c)
                draw_text_fit(d, (rx0 + 48, by + 98), csub, rw - 96, base_size=23, bold=True, fill=WHITE)
            d.rounded_rectangle((rx0 + 24, cy1 - 82, cx1 - 24, cy1 - 20), radius=11, fill=(46, 28, 8, 244), outline=GOLD, width=2)
            draw_text_fit(d, (rx0 + 36, cy1 - 64), b2["banner"], rw - 72, base_size=21, bold=True, fill=GOLD_SOFT, align_center=True)


# ==============================================================================
# Episode Visual Specifications (EP09 scheme_P .. EP12 scheme_S)
# Mapped to 36 Bespoke Vivid Nano Banana Scenes + 4-Item P06 + Full-Page P07 Poster
# ==============================================================================

EPISODE_SPECS: Dict[str, dict] = {
    "scheme_P": {
        "stamp": "老雷拆暗账 · EP09 理财天梯榜",
        "pages": {
            "P01": ("p_bank_transfer.jpg", 1, "20种理财五档天梯：谁真赚、谁吃本金？", "三年定存跌穿1.3% · 一张天梯表从「夯」到「拉」彻底判完"),
            "P02": ("p_cash_shield.jpg", 2, "顶档「夯」与「稳」：7种睡得着觉的好资产", "存单转让区捡漏 + 免税A股红利低波 + 零工费黄金 + 4大活命现金垫"),
            "P03": ("p_fee_siphon.jpg", 3, "中档「平」与机构四步抽水闭环", "港股红利先扣20%税 · 看穿高息演示引流到旱涝保收提管理费闭环"),
            "P04": ("p_insure_trap.jpg", 4, "雷区「坑」与「拉」：8种专割本金的伪理财", "开门红分红险退保亏3成 · 专柜金饰先亏25%工费 · 高倍合约归零"),
            "P05": ("p_corp_treasury.jpg", 5, "老板必看：企业账面闲钱与投顾2大机会", "逆回购+同业存单阶梯多拿1倍收益 · 转型透明买方家庭资产体检"),
            "P06": ("p_dividend_cow.jpg", 6, "普通人4条换仓铁律：一页锁死稳健现金牛", "短债垫+存单捡漏 · 免税红利低波 · 积存金省30% · 银行防忽悠死规矩"),
            "P07": ("p_gold_counter.jpg", 7, "珍藏转发卡：2027家庭20种理财五档避坑总表", "建议截图保存或一键转进家族群 · 守住爸妈年底养老钱"),
            "P08": ("gold_bars.jpg", 8, "终章铁律：别为多贪2%利息赔掉30%本金", "老雷拆暗账 · 买任何理财前先来主页对完底账"),
        },
        "p01_hammer": {
            "headline": "三年定存跌穿 1.3% · 20种理财五档审判！",
            "formula": "真实净收益 = 表面利息 - 隐形抽水 - 锁死风险",
            "sub": "仅3种配得上顶档「夯」 · 分红险与专柜金饰全是吃本金的「坑」！",
            "pill_l": ("顶档「夯」仅 3 种", GREEN),
            "pill_r": ("坑+拉 8 种吃本金", RED),
        },
        "p01_board": {
            "photo": "p_fee_siphon.jpg",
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
            "photo": "p_gold_counter.jpg",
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
            ("夯级 · 顶档3神", "存单转让国债 + 红利低波 + 积存金", "多拿1倍息+免税", "零工费压舱", "p_bank_transfer.jpg", "国家信用与现金牛", "大额存单转让区捡漏老高息 · A股持股满1年免红利税", GREEN),
            ("稳级 · 4大活命垫", "货基 / 短债 / 逆回购 / 顶格抵税养老金", "T+1 高流动", "应税<9.6万勿存!", "p_cash_shield.jpg", "家庭活命安全垫", "应税不足9.6万存个人养老金零抵税，取出反扣3%税", CYAN),
        ),
        "p03": {
            "quote": "★ 暴击真相：内地买港股红利先扣20%税 · 6%股息到手只剩4.8%！ ★",
            "hub_title": ("机构抽水", "四步闭环"),
            "b05_preface": (
                "平级 · 5种鸡肋暗坑", "3年死期(1.3%) / 港股红利 / 长债基 / 宽基 / 活期",
                "港股红利扣 20% 税", "6%股息到手剩4.8%",
                "p_fee_siphon.jpg", "隐形红利税暗扣",
                "普通三年死期跑输通胀 · 内地买港股通红利分红先硬扣20%税", GOLD,
            ),
            "step_media": [
                ("p_step1_bait.jpg", "STEP 01 · 高息画饼引流", "拿历史最高3.5%+演示收益当诱饵吸储", CYAN),
                ("p_fee_siphon.jpg", "STEP 02 · 暗扣税费佣金", "申购费/托管费/红利税在后台先砍一刀", GOLD),
                ("p_step3_lock.jpg", "STEP 03 · 封闭期锁死本金", "3-5年封闭锁死流动性，急用钱退保直亏3成", ORANGE),
                ("p_step4_harvest.jpg", "STEP 04 · 亏钱照收管理费", "哪怕产品净值跌30%，机构旱涝保收照提年费", RED),
            ],
            "nodes": [
                ("#01 高息演示引流", "画饼 3.5%+", "拿历史最高收益当诱饵", CYAN),
                ("#02 暗扣税费工费", "-20% ~ -25%", "申购费/红利税/工费先砍一刀", GOLD),
                ("#03 封闭期锁死本金", "锁死 3-5年", "急用钱提前赎回直接割肉", ORANGE),
                ("#04 亏钱照提管理费", "旱涝保收", "净值亏30%机构照收2%年费", RED),
            ],
        },
        "p04": (
            ("坑级 · 4大吞金坑", "开门红分红险 + 1070元专柜金饰", "退保亏 30%", "金饰先亏25%工费", "p_insure_trap.jpg", "开门红五年封闭锁", "分红险写进合同保底仅1.5% · 专柜金每克含300元工费", ORANGE),
            ("拉级 · 4大归零盘", "高倍合约 / 资金盘 / 伪高息 / 网贷课", "100% 归零雷", "超5%溢价QDII勿接", "p_zero_risk_cliff.jpg", "本金爆仓禁区", "高溢价跨境基花110买100净值 · 合约资金盘沾必死", RED),
        ),
        "p05": (
            ("企业 01", "闲置资金：逆回购+同业存单阶梯", "收益翻 1 倍", "替代低息活期", "p_corp_treasury.jpg", "企业司库现金管理", "告别趴账活期 · 国债逆回购配短久期存单合规增厚利润", GOLD),
            ("企业 02", "转型透明买方投顾+家庭资产体检", "10年信任红利", "告别高佣推销", "p_buyer_advisor.jpg", "买方投顾新赛道", "高佣卖方推销失灵 · 低费率资产体检与税筹迎爆发", CYAN),
        ),
        "p06": [
            ("建议 01", "6个月短债活命垫 + 银行存单转让区捡漏", "核心动作：接盘老高息存单锁无风险收益", "p_bank_transfer.jpg", "安全锁息", GREEN),
            ("建议 02", "吃股息首选持股满1年免税的A股红利低波", "核心动作：避开周期顶峰伪高息与20%港股税", "p_dividend_cow.jpg", "免税分红", CYAN),
            ("建议 03", "保值买银行积存金/黄金ETF，打金省30%", "核心动作：绕开专柜每克300元高昂品牌工费", "p_gold_counter.jpg", "零工费买金", GOLD),
            ("建议 04", "银行听见「保底+分红锁5年」当场转身走", "核心动作：跨境ETF溢价超1.5%绝不追高接盘", "p_insure_trap.jpg", "柜台防忽悠", RED),
        ],
        "p07_poster": {
            "ribbon": "★ 建议截图保存 · 直接转发进【相亲相爱一家人群】守住养老钱 ★",
            "poster_title": "2027 家庭20种理财「从夯到拉」防割总表",
            "poster_sub": "按【真实净收益 - 隐形抽水率 - 锁死风险】三把铁尺严格排档",
            "rows": [
                ("【夯】顶档", "3种真神", "大额存单转让区捡漏 + 储蓄国债 / A股红利低波 / 积存金", "国家信用兜底多拿1倍息 · 持股满1年免红利税 · 零工费黄金底仓", "✓ 闭眼稳配", GREEN),
                ("【稳】二档", "4种活命垫", "短债基金 / 货币基金 / 月末国债逆回购 / 高税率养老金", "随用随取T+1高流动（注：年应税不足9.6万勿存养老金，反扣3%税）", "✓ 现金安全垫", CYAN),
                ("【平】三档", "5种鸡肋", "普通3年死期(1.3%) / 港股通红利 / 长债基 / 宽基 / 活期", "死期跑输通胀；内地买港股红利先扣20%红利税，6%到手变4.8%", "! 谨防暗税", GOLD),
                ("【坑】四档", "4种割老实人", "银行开门红5年分红险 / 千元专柜金饰 / 超5%溢价QDII / 高费主动基", "分红险保底仅1.5%前5年退保亏3成；专柜金饰每克先亏300元工费", "✕ 进门亏30%", ORANGE),
                ("【拉】五档", "4种沾必死", "民间高息理财资金盘 / 外汇币圈高倍合约 / 周期顶伪高息 / 网贷财商课", "你贪它高息，它直接吞你全部本金，沾上一样十年积蓄清零", "☠ 本金归零", RED),
            ],
            "mantra_1": "银行防忽悠铁律：只要听见「保底+浮动分红、锁死3-5年不能取」，当场转身走人！",
            "mantra_2": "婚庆买金铁律：手机银行买投资金条 → 去正规打金店按克付几十块手工费，立省 30%！",
            "share_hint": "点右下角【转发】发给爸妈与伴侣 · 年底去银行前看一眼省几万",
        },
        "p08": {
            "photo": "p_cash_shield.jpg",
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
            "P01": ("q_shuttered_street.jpg", 1, "手握10-30万开店：30个行当从夯到拉判生死", "能干的轻资产好行当仅 6 个 · 12 个快招加盟盘沾上三个月亏光"),
            "P02": ("q_crossborder_pack.jpg", 2, "顶档「夯」与「稳」：零重房租闷声赚钱行当", "跨境五金汽配 · 上门消杀清洗 · 银发陪诊 · AI代交付 · 宠护 · 二手回收"),
            "P03": ("q_fake_queue.jpg", 3, "快招加盟四步收割闭环：温情人设怎么掏空你", "80元雇托假排队 → 设备翻3倍卖你 → 半年割300家注销换壳重来"),
            "P04": ("q_unmanned_trap.jpg", 4, "雷区「坑」与「拉」：18个吞光积蓄的炮灰盘", "先砸30万重装修半年必贴转让 · 快招奶茶/无人棋牌把加盟商当唯一韭菜"),
            "P05": ("q_used_kitchen.jpg", 5, "老板必看：实体洗牌期的 2 个确定性商机", "夫妻店柔性半成品供应链赋能 + 二手商用餐饮设备 3折回收5折流转"),
            "P06": ("q_home_service.jpg", 6, "普通人4条保命搞钱铁律：一页锁死轻资产", "严守零房租现金先行 · 跨境小件 · 二手设备省一半 · 撕毒合同蹲真客流"),
            "P07": ("q_weekday_count.jpg", 7, "珍藏转发卡：10-30万开店生死榜 & 合同验毒表", "建议截图或转发给想拿积蓄/赔偿金开店的朋友 · 立省30万学费"),
            "P08": ("q_supply_chain.jpg", 8, "终章铁律：先掏20万装修的好生意，商品就是你", "老雷拆暗账 · 签任何加盟创业合同前先来主页对底账"),
        },
        "p01_hammer": {
            "headline": "手握 10-30万 想开店？先按住钱包别签字！",
            "formula": "30个热门行当审判：仅 6 个能干 · 12 个沾必死",
            "sub": "大牌连锁都在缩门店 · 先砸20万装修买专用设备的90%熬不过半年！",
            "pill_l": ("顶档「夯」仅 6 个", GREEN),
            "pill_r": ("拉级 12 个三个月亏光", RED),
        },
        "p01_board": {
            "photo": "q_fake_queue.jpg",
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
            "photo": "q_shuttered_street.jpg",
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
            ("夯级(上) · 零门面3王", "跨境五金汽配 + 上门消杀清洗 + 银发陪诊", "0 门面房租", "现金当日结清", "q_crossborder_pack.jpg", "高毛利轻资产出海", "不交商场天价房租 · 刚需上门服务与跨境小包闷声发财", GREEN),
            ("夯级(下) + 稳级手艺", "老本行AI代交付 + 上门宠护 + 二手设备回收", "启动 < 2万", "真手艺旱涝保收", "q_ai_pet_light.jpg", "同城高复购轻服务", "替传统老板代做短视频报价单 · 二手设备高周转流转", CYAN),
        ),
        "p03": {
            "quote": "★ 惊醒底牌：快招总部根本不靠卖奶茶赚钱，你关门越快它翻台越赚！ ★",
            "hub_title": ("快招加盟", "收割闭环"),
            "step_media": [
                ("q_step1_guru.jpg", "STEP 01 · 短视频温情人设", "直播间立白手起家导师人设，专吸小白创业粉", CYAN),
                ("q_fake_queue.jpg", "STEP 02 · 80元雇托假排队", "样板店雇几十个充场托排队，伪造日入2万假象", GOLD),
                ("q_step3_markup.jpg", "STEP 03 · 设备原料翻3倍卖", "3万贴牌设备卖12万 + 纸杯糖浆强制高价进货", ORANGE),
                ("q_step4_shell.jpg", "STEP 04 · 割300家换壳重来", "半年卷走6000万差价，倒闭维权前注销马甲换新牌", RED),
            ],
            "nodes": [
                ("#01 温情人设吸粉", "短视频立人设", "伪装白手起家导师引流", CYAN),
                ("#02 80元雇托排队", "假造日入2万", "样板店排队演给考察者看", GOLD),
                ("#03 设备原料翻3倍", "3万卖你12万", "收5万加盟费+强制高价糖浆", ORANGE),
                ("#04 割300家换壳跑", "卷走 6000万", "成片倒闭前注销马甲换新牌", RED),
            ],
        },
        "p04": (
            ("坑级 · 6大重资产泥潭", "网红烘焙 / 宠咖 / 量贩零食 / 民宿二房东", "先砸 30万+", "半年必贴转让条", "q_shuttered_street.jpg", "重装修沉没成本", "房租人工折旧三座大山 · 没撑过免租期积蓄已烧光", ORANGE),
            ("拉级 · 12大必死炮灰", "快招奶茶 / 无人棋牌KTV / 家庭外卖 / 无人直播", "100% 炮灰盘", "加盟商即唯一客户", "q_unmanned_trap.jpg", "24h无人自助空置坑", "收押金手工活外发/充电宝尾盘代理 · 沾上三个月亏光", RED),
        ),
        "p05": (
            ("企业 01", "夫妻店柔性半成品供应链+同城获客赋能", "赚长久复购", "替代快招割韭菜", "q_supply_chain.jpg", "源头供应链赋能", "直供免研发标准半成品与获客工具 · 帮小店活下来共赢", GOLD),
            ("企业 02", "二手商用餐饮设备：3折回收 5折翻新流转", "高周转暴利", "实体洗牌稳赢家", "q_used_kitchen.jpg", "闭店资产流转仓", "冰柜咖啡机商用厨具低买高流转 · 门店越更替生意越旺", CYAN),
        ),
        "p06": [
            ("铁律 01", "严守零房租底线：先收第一笔现钱再添设备", "核心动作：从上门清洗/陪诊/AI代交付起步", "q_home_service.jpg", "零房租起步", GREEN),
            ("铁律 02", "依托国内供应链做五金汽配/宠品跨境小包", "核心动作：吃汇率与制造差价，不卷低价", "q_crossborder_pack.jpg", "跨境高毛利", CYAN),
            ("铁律 03", "开店先逛本地二手厨具城淘9成新，成本砍半", "核心动作：绝不买快招总部3倍溢价贴牌机", "q_used_kitchen.jpg", "设备省50%", GOLD),
            ("铁律 04", "撕碎代收款毒合同 + 周二周三蹲店数真客单", "核心动作：绝不看周末样板店雇托假排队", "q_weekday_count.jpg", "蹲点验真流", RED),
        ],
        "p07_poster": {
            "ribbon": "★ 建议截图保存 · 直接转给【想拿积蓄/赔偿金开店搞副业的朋友】 ★",
            "poster_title": "10-30万小生意生死榜 & 加盟合同验毒总表",
            "poster_sub": "掏钱签字前逐条核对 · 帮你一眼识破快招局、立省 30 万血汗学费",
            "rows": [
                ("【夯】能干", "6个轻资产", "跨境五金汽配 / 上门消杀清洗 / 银发陪诊 / AI代交付 / 上门宠护 / 二手回收", "共同铁律：不交商场重房租！启动<2万，先见回头现钱再扩规模", "✓ 闷声赚钱", GREEN),
                ("【稳】辛苦钱", "6个真手艺", "社区裁缝改衣 / 电瓶车维修保养 / 写字楼纯预订工作餐 / 家政开荒", "靠手艺与熟客复购吃饭，现金流稳健但别盲目借贷扩店", "✓ 稳健糊口", CYAN),
                ("【坑】重泥潭", "6个高折旧", "网红烘焙甜品 / 重装修宠咖 / 量贩零食扎堆 / 民宿包栋二房东 / 少儿才艺", "没赚一分钱先砸30万装修设备，房租人工一压，半年必贴转让条", "✕ 半年关门", ORANGE),
                ("【拉】沾必死", "12个炮灰盘", "快招网红奶茶 / 24h无人棋牌KTV / 家庭外卖加盟 / 无人直播机房 / 押金手工活", "总部根本不靠卖货赚钱，加盟商就是它唯一的韭菜客户！", "☠ 三个月亏光", RED),
                ("【毒】催命符", "合同5大死穴", "①收高额授权费 ②收保证金 ③指定高价装修 ④强制高价原料 ⑤总部代收款", "加盟合同里只要沾上面3条以上，100%是快招割韭菜盘！", "✕ 当场撕合同", GOLD),
            ],
            "mantra_1": "开店前验流死规矩：绝不看总部周末样板店（80元/天全是托）！",
            "mantra_2": "自己随机挑 3 家普通加盟店，连续蹲周二、周三全天数真实买单人数算保本线！",
            "share_hint": "点右下角【转发】发给身边想创业的朋友 · 关键时刻救回一家人积蓄",
        },
        "p08": {
            "photo": "q_shuttered_street.jpg",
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
            "P01": ("r_ghost_towers.jpg", 1, "上百城悄悄“鹤岗化”：家庭财富该往哪搬？", "人口停流 + 净租售比跌穿 1.8% · 房子从印钞机退化为倒贴消费品"),
            "P02": ("r_bleeding_house.jpg", 2, "两本残酷真账：65%人口拐点与空置房失血", "100万空置房算上物业折旧与丧失国债利息 · 空置5年隐性血亏超12万"),
            "P03": ("r_for_sale_flood.jpg", 3, "房产金融属性退潮四步闭环：谁在站最后一班岗", "卖地熄火 → 二手挂牌踩踏 → 租售比跑输国债 → 聪明钱搬向高股息"),
            "P04": ("r_empty_seaview.jpg", 4, "1.8%净租售比生死尺：冰火两重天终局", "老家空置房/海景盘越拖越难卖 vs 一二线核心产业医教好房现金流筑底"),
            "P05": ("r_aging_renovation.jpg", 5, "老板必看：后地产存量时代的 2 个确定性机会", "亿万老房厨卫适老化局改托管 + 趁三四线商铺租金回落轻装下沉扩张"),
            "P06": ("r_financial_landlord.jpg", 6, "普通家庭4步财富大搬家：死水泥换活现金流", "清退<1.8%闲置二套 · 低租售比城安心租 · 变身红利房东 · 房贷改3个月"),
            "P07": ("r_core_metro_cbd.jpg", 7, "珍藏转发卡：家庭房产1.8%体检尺 & 新三大锚点", "建议截图或转发给想回老家盖房/去海边买养老房的亲友"),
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
            "photo": "r_for_sale_flood.jpg",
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
            "photo": "r_bleeding_house.jpg",
            "badge": "空置持有暗账",
            "cap": "不贩卖焦虑不唱空 · 只算真实人口增量与净租售比",
            "cards": [
                ("底账 ① 人口净流向", "没年轻人就没有接盘侠", CYAN),
                ("底账 ② 1.8%净租售比", "跑输1.6%国债必去金融化", GOLD),
                ("底账 ③ 空置持有失血", "物业+折旧+利息每年亏2.5%", RED),
            ],
            "banner": "★ 先点收藏今晚给自家房子算账 · 主页《老雷拆暗账》合集连看 ★",
        },
        "p02": (
            ("底账 01 · 人口拐点", "城镇化越过 65% · 无产业片区挂牌积压", "65% 城镇化顶", "挂牌激增缺接盘", "r_ghost_towers.jpg", "远郊亮灯率实况", "新生人口放缓+高薪产业向核心都市圈集中，远郊无人接棒", CYAN),
            ("底账 02 · 空置失血", "100万空置房 5 年隐性血亏超 12 万", "5年亏 -12万+", "吞现金的负资产", "r_bleeding_house.jpg", "水泥碎钞机效应", "每年1万物业取暖折旧 + 丧失1.6万国债利息 = 年亏2.6万", RED),
        ),
        "p03": {
            "quote": "★ 残酷真相：空置房绝不是零成本，而是每年吞掉你 2.5% 净值的碎钞机！ ★",
            "hub_title": ("金融退潮", "踩踏闭环"),
            "step_media": [
                ("r_step1_cranes.jpg", "STEP 01 · 卖地增量游戏熄火", "地方卖地收入回落，靠盖新盘拉老房估值终结", CYAN),
                ("r_for_sale_flood.jpg", "STEP 02 · 二手挂牌激增踩踏", "天量急售二手房源互相砸盘，不断压低成交锚点", GOLD),
                ("r_step3_yield_gap.jpg", "STEP 03 · 租售比跑输国债", "净租金回报跌破1.6%不如国债，投资客集体撤退", ORANGE),
                ("r_step4_migration.jpg", "STEP 04 · 聪明钱搬向现金牛", "资金撤离死水泥涌向红利国债，多套劣质房站岗", RED),
            ],
            "nodes": [
                ("#01 卖地增量熄火", "土地财政退潮", "靠盖新盘拉老房估值终结", CYAN),
                ("#02 二手挂牌踩踏", "天量挂牌砸盘", "急售房源互相压低成交锚点", GOLD),
                ("#03 租售比输国债", "回报 < 1.6%", "收租不如存国债，投资客撤退", ORANGE),
                ("#04 聪明钱大搬家", "死水泥→现金牛", "资金涌向红利国债，劣质房站岗", RED),
            ],
        },
        "p04": (
            ("冰区 · 必清退资产", "净租售比 < 1.8% 老家空置房/海景盘/远郊", "< 1.8% 冰封", "越拖越难变现", "r_empty_seaview.jpg", "空置海景与远郊盘", "无产业无租客托底 · 未来十年流动性持续枯竭", ORANGE),
            ("火区 · 企稳压舱房", "一二线核心地铁医教产 · 租售比追平国债", ">= 1.8% 筑底", "真实租客托底", "r_core_metro_cbd.jpg", "核心都市圈刚需", "真实现金流追平1.6%国债无风险锚 · 率先企稳保值", GREEN),
        ),
        "p05": (
            ("企业 01", "切入亿万套15年老房：厨卫局改+适老+长租托管", "千亿存量刚需", "告别拿地盖新楼", "r_aging_renovation.jpg", "存量适老化翻新", "不赌新房开发 · 深耕老房微改造与专业机构长租运营", GOLD),
            ("企业 02", "借三四线商铺租金腰斩红利，平价刚需连锁下沉", "房租砍半红利", "高质价比抢市场", "r_community_retail.jpg", "社区平价生鲜旺店", "社区生鲜/平价餐饮趁低租金轻装扩张，回本周期缩短一半", CYAN),
        ),
        "p06": [
            ("搬家 01", "体检多套房：租售比<1.8%闲置二套果断置换", "核心动作：把每年失血的死水泥回笼成现金", "r_bleeding_house.jpg", "劣质房止血", RED),
            ("搬家 02", "自住只买核心现房；租比买便宜一半安心租房", "核心动作：留住首付生息，拒接远郊概念期房", "r_core_metro_cbd.jpg", "买现不买期", CYAN),
            ("搬家 03", "水泥房东变金融房东：水电红利低波+国债黄金", "核心动作：免操心装修租客，年吃4.5%+分红", "r_financial_landlord.jpg", "金融收息锚", GREEN),
            ("搬家 04", "手机银行把房贷重定价改3个月，>3.2%先减负", "核心动作：最快吃透降息红利，立降每月月供", "r_mortgage_cut.jpg", "房贷降月供", GOLD),
        ],
        "p07_poster": {
            "ribbon": "★ 建议截图保存 · 直接转给【想回老家买房/去海边买养老房的亲友】 ★",
            "poster_title": "家庭房产 1.8% 生死体检卡 & 财富新三锚",
            "poster_sub": "一分钟算出自家房子是「压舱资产」还是「吞金负资产」",
            "rows": [
                ("【留】核心好房", "净租售比>=1.8%", "一二线核心地铁 + 优质医院学校 + 高薪产业聚集区现房", "年净租金追平或超越1.6%国债，真实租客现金流托底率先企稳", "✓ 安心持有", GREEN),
                ("【撤】空置负资产", "净租售比<1.8%", "人口净流出三四线二套 / 异地旅游海景房 / 50公里外远郊大盘", "100万空置房算上物业取暖折旧+丧失国债利息，5年白亏超12万", "✕ 择机置换", RED),
                ("【锚1】金融房东", "年分红4.5%-5.5%", "持股满1年免红利税的A股红利低波 / 水电能源公用事业龙头", "不用伺候租客修家电，每年稳定吐出真金白银现金流分红", "✓ 替代收租", CYAN),
                ("【锚2】双核底仓", "国家信用+硬通货", "银行大额存单转让区捡漏 + 储蓄国债 + 5%-10%零工费积存金", "无风险锁住底盘利息，搭配低成本黄金对冲长期购买力稀释", "✓ 家庭压舱", GOLD),
                ("【省】房贷止血", "立降每月月供", "打开手机银行 → 房贷重定价周期一键修改为「3个月」", "最快速度吃透LPR降息红利；商贷利率>3.2%且无稳健渠道优先提前还", "✓ 今晚就办", ORANGE),
            ],
            "mantra_1": "一秒体检公式：(全年实收房租 - 物业费 - 取暖维修折旧) / 房子当前市值",
            "mantra_2": "低于 1.8% 且片区年轻人口净流出 = 纯消费品，千万别再加杠杆囤第二套！",
            "share_hint": "点右下角【转发】发进家族群 · 拦住亲戚一次冲动买房胜过赚十年工资",
        },
        "p08": {
            "photo": "r_financial_landlord.jpg",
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
            "P01": ("s_phoebus_1924.jpg", 1, "科技发达十倍，为啥手机家电一过保就准时坏？", "起底百亿「计划报废」商业暗账 · 东西太耐用 = 没复购 = 股价崩盘"),
            "P02": ("s_three_locks.jpg", 2, "百年铁证：1924太阳神密约与现代三大技术暗锁", "2500小时灯泡强砍至1000小时重罚 · 如今升级胶水锁+芯片锁+系统杀熟"),
            "P03": ("s_board_swap_trap.jpg", 3, "现代计划报废四步抽水闭环：修不如买怎么炼成", "易损件焊死主板 → 售后零整比超60% → 微创新焦虑 → 两年一换抽干储蓄"),
            "P04": ("s_ink_trojan.jpg", 4, "新镰刀终极形态：硬件耗材刺客与功能终身交租", "200元打印机净水器靠加密滤芯赚5倍 · 几十块闪存加价1500+汽车订阅税"),
            "P05": ("s_chip_micro_repair.jpg", 5, "老板必看：反套路突围的 2 个确定性商业机会", "透明报价芯片级精修与新能源三电专修 + 反向主打「核心10年包换」横扫市场"),
            "P06": ("s_ten_year_durable.jpg", 6, "普通人4招反收割指南：年省几千+反向挑牛股", "家电买机械款拒彩屏 · 手机换电池战5年 · 斩断加密滤芯 · 反向选高频复购股"),
            "P07": ("s_battery_refresh.jpg", 7, "珍藏转发卡：年底买大家电·手机·汽车防割总表", "建议截图或转发进家庭群 · 下单前对照一眼随手立省大几千"),
            "P08": ("s_repeat_moat.jpg", 8, "终章铁律：花钱买耐用核心，投资当复购股东", "老雷拆暗账 · 年底买大件或选赛道前先来主页对底账"),
        },
        "p01_hammer": {
            "headline": "30年前冰箱用20年 · 现在一过保修期就准时坏？",
            "formula": "华尔街铁律：太耐用 = 零复购现金流 = 股价崩盘",
            "sub": "不是工程师技术退步，而是「计划报废」逼你从买断变成终身交租！",
            "pill_l": ("百年密约砍寿命 60%", ORANGE),
            "pill_r": ("专用耗材三年赚 5 倍", RED),
        },
        "p01_board": {
            "photo": "s_board_swap_trap.jpg",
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
            "photo": "s_phoebus_1924.jpg",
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
            ("历史铁证 · 1924密约", "太阳神卡特尔强砍灯泡寿命至 1000 小时", "2500h → 1000h", "多亮100h直接重罚", "s_phoebus_1924.jpg", "百年计划报废鼻祖", "巨头发现太耐用没人复购 · 签密约统一下调全球灯泡寿命", GOLD),
            ("现代升级 · 三大暗锁", "工业胶焊死电池 + 配件芯片加密 + 系统吃运存", "三大技术暗锁", "逼你两年一换新", "s_three_locks.jpg", "胶水封死与芯片锁", "禁第三方换件+新系统拖慢老机 · 兵不血刃逼你掏钱换代", RED),
        ),
        "p03": {
            "quote": "★ 扎心算计：几块钱电容坏了逼你花两千换整块主板，只为让你觉得修不如买！ ★",
            "hub_title": ("计划报废", "抽水闭环"),
            "step_media": [
                ("s_step1_soldered.jpg", "STEP 01 · 易损件胶封焊死主板", "几块钱易损电容与高价主板焊死一体，拒绝单换", CYAN),
                ("s_board_swap_trap.jpg", "STEP 02 · 售后零整比拉超60%", "官方售后换板换屏报半台新机价，制造修不如买锚点", GOLD),
                ("s_step3_cosmetic.jpg", "STEP 03 · 外观微创新制造焦虑", "每年换个新配色+以旧换新券，刺激心理淘汰焦虑", ORANGE),
                ("s_step4_treadmill.jpg", "STEP 04 · 买断制变终身提款机", "逼家庭两年一换新，企业利润暴涨、家庭储蓄抽干", RED),
            ],
            "nodes": [
                ("#01 易损件焊死主板", "拒绝单独换件", "小电容与高价主板胶封一体", CYAN),
                ("#02 售后零整比>60%", "修不如买锚点", "换屏换板报半台新机价劝退你", GOLD),
                ("#03 微创新制造焦虑", "新配色+换新券", "每年挤牙膏升级刺激淘汰感", ORANGE),
                ("#04 买断变终身提款", "2年一换抽水", "企业利润暴涨，家庭储蓄抽干", RED),
            ],
        },
        "p04": (
            ("新镰刀 01 · 耗材刺客", "200元卖净水器打印机 · 芯片锁死400元滤芯墨盒", "3年赚 5 台钱", "加密拒绝通用芯", "s_ink_trojan.jpg", "主机微利耗材暴利", "防伪芯片封杀平替滤芯墨盒 · 搬回家才知是吞金兽", ORANGE),
            ("新镰刀 02 · 硬件交租", "几十块闪存加价1500 · 汽车座椅加热按年交租", "内存暴利 15x", "买断资产变租客", "s_ev_subscription.jpg", "闪存刺客与车机税", "基础版故意卡死内存 · 预埋硬件还要按年续费解锁", RED),
        ),
        "p05": (
            ("企业 01", "透明报价：芯片级数码精修 + 新能源过保三电专修", "200元修替2000换", "吃透万亿过保潮", "s_chip_micro_repair.jpg", "显微镜芯片级精修", "打破官方只换不修暴利 · 新能源第一批过保潮迎井喷", CYAN),
            ("企业 02", "国货反向突围：「核心部件10年包换+通用耗材零加密」", "极致耐用口碑", "横扫花哨伪智能", "s_ten_year_durable.jpg", "纯铜核心十年质保", "消费者厌倦易坏花架子 · 皮实易修反成最强品牌杀手锏", GOLD),
        ),
        "p06": [
            ("防割 01", "家电只买电机压缩机10年保机械款，拒买大彩屏", "核心动作：立省3000伪智能溢价且少坏80%", "s_ten_year_durable.jpg", "买机械核心", GREEN),
            ("防割 02", "手机一步买大内存，满2年关跨代大更+200换电池", "核心动作：一部主力机丝滑再战5年不卡顿", "s_battery_refresh.jpg", "换电池战5年", CYAN),
            ("防割 03", "买净水器打印机前先搜通用滤芯，加密锁死全拉黑", "核心动作：斩断3年倒贴5台机器钱的耗材税", "s_ink_trojan.jpg", "拉黑加密芯", ORANGE),
            ("防割 04", "买车先查中保研零整比；投资反选高频复购现金牛", "核心动作：消费买皮实，选股当收复购费股东", "s_repeat_moat.jpg", "反向挑牛股", GOLD),
        ],
        "p07_poster": {
            "ribbon": "★ 建议截图保存 · 直接转发进【家庭群】年底换家电买手机买车立省几千 ★",
            "poster_title": "家庭买大件「反计划报废」省钱避坑速查总表",
            "poster_sub": "下单前花 10 秒核对这 5 条铁律 · 不交伪智能智商税、不当终身耗材租客",
            "rows": [
                ("【大家电】", "冰箱洗衣机空调", "只盯「压缩机/电机10年质保」纯机械基础款，拒买门上联网大彩屏", "花哨彩屏主板寿命仅2-3年且换板顶半台新机；基础款立省3000多用10年", "✓ 立省3000元", GREEN),
                ("【手机数码】", "破除两年一换", "一步到位买中端大内存版（512G+），满2年立刻关掉自动跨代系统更新", "第3年花200元换块官方新电池，避开系统吃运存杀熟，主力机流畅用5年", "✓ 多战 3 年", CYAN),
                ("【小家电】", "净水器/打印机", "下单前先搜「型号 + 通用标准滤芯/墨盒」，凡带防伪芯片锁死一律拉黑", "200元低价主机专靠400元加密专用芯割韭菜，通用标准芯一年省上千", "✕ 拉黑加密芯", ORANGE),
                ("【买车排雷】", "新能源/燃油车", "必查「中保研汽车零整比」+ 终身质保免责条款（年里程/指定店保养限制）", "避开冷门绝版车、天价一体化压铸碰撞维修坑与硬件功能按年订阅税", "! 先查零整比", RED),
                ("【反向选股】", "股东视角掉转", "消费躲开耗材刺客，买股票反而避开「10年不坏的一锤子苦命硬制造」", "专挑掌握刚需高频复购耗材、极高转换成本与定价权的现金流龙头", "✓ 当收租股东", GOLD),
            ],
            "mantra_1": "消费铁律：越是结构简单、配件通用、核心质保 10 年的基础款，越帮家里省大钱！",
            "mantra_2": "投资铁律：花钱时只为耐用核心买单，投资时去当那个稳收复购过路费的股东！",
            "share_hint": "点右下角【转发】发进家庭群 · 爸妈伴侣双十二/年货节下单前必看",
        },
        "p08": {
            "photo": "s_phoebus_1924.jpg",
            "badge": "老雷拆暗账 · 消费与投资双觉醒",
            "cap": "看穿计划报废底账 · 不当韭菜反做收租股东",
            "maxim": ["花钱时只为真正耐用的核心买单", "投资时去当稳收复购过路费的股东"],
            "cta1": "★ 点关注把老雷留在你的列表里 ★",
            "cta2": "年底买大件家电汽车或挑投资赛道前 · 先来主页对完底账再出手！",
        },
    },
    "scheme_T": {
        "stamp": "老雷拆暗账 · EP13 宏观拆暗账",
        "pages": {
            "P01": ("t_bond_seesaw.jpg", 1, "10年国债首破1.5%：万亿理财逃离机构却疯抢？", "2026.12.15 历史破位 1.490% · 看懂债券反向跷跷板与年底银行锁息坑"),
            "P02": ("t_step4_inst_scoop.jpg", 2, "两本残酷真账：债券跷跷板暴利与万亿坑底赎回", "利率跌 = 老债价格暴涨！散户恐慌割在R2回撤坑底，反送机构带血筹码"),
            "P03": ("t_step1_low_rate.jpg", 3, "年底财富换锚四步闭环：散户怎么被锁死五年", "破1.5%拉满焦虑 → R2回撤逼割肉 → 开门红3.5%锁5年 → 机构底部捡筹码"),
            "P04": ("t_fx_spread_trap.jpg", 4, "2027跨年两大资金暗雷：汇兑双杀与开门红假锁息", "中美利差倒挂超3.3%忌追高溢价QDII · 分红险合同保底仅1.5%退保亏三成"),
            "P05": ("t_corp_refinance.jpg", 5, "老板必看：超低利率窗口的 2 个确定性财务机会", "低息信贷置换4%-5%高息旧贷升级产线 + 同业存单配逆回购阶梯收益翻倍"),
            "P06": ("t_dividend_landlord.jpg", 6, "普通家庭4条稳健换仓铁律：一页守住血汗钱", "R2纯债坑底不乱割 · 存单转让区捡漏 · 免税A股红利低波 · 拒签5年分红险"),
            "P07": ("t_cd_transfer_pick.jpg", 7, "珍藏转发卡：1.49%时代家庭存钱与防割速查总表", "建议截图保存或一键转进家族群 · 爸妈年底去银行转存前必看"),
            "P08": ("t_bond_seesaw.jpg", 8, "终章结语 · 2027降息周期守财锚点", "老雷拆暗账 · 明年央行降准降息落地第一时间替你拆真账"),
        },
        "p01_giant": {
            "kicker_pill": "2026.12.15 历史首次破位 · 中国无风险利率大换锚",
            "line1": "10年国债首破1.5%！",
            "line2": "万亿理财反向大逃离",
            "pill_l": ("散户单月赎回 -1万亿", ORANGE),
            "pill_r": ("顶级机构疯抢 1.49%", GREEN),
            "terminal_badge": "10年期国债历史破位实况 · 利率跳水 vs 机构抢筹",
            "b01_photo": "t_wealth_redeem.jpg",
            "b01_photo_badge": "万亿理财赎回潮",
            "b01_photo_cap": "散户见净值回撤恐慌割肉 · 机构暗中扫货",
            "chart": {
                "title": "中国10年期国债收益率历史跳水 (%)",
                "y_range": (1.08, 3.45),
                "threshold": 1.50,
                "threshold_label": "1.50% 历史大关",
                "points": [
                    ("21年", 3.22),
                    ("22年", 2.86),
                    ("23年", 2.70),
                    ("24年", 2.22),
                    ("25年", 1.76),
                    ("12.15", 1.49),
                ],
                "break_badge": "1.490% 史上首破!",
                "inst_badge": "机构买盘激增 >>",
            },
            "metrics": [
                ("10年国债盘中新低", "1.490%", "史上首次跌穿 1.5% 关口", RED),
                ("银行理财单月缩水", "-1.0 万亿", "R2波动散户坑底排队赎回", ORANGE),
            ],
            "reveal_kw": "先亮一半底牌",
            "suspense_prompt": "? 反常识悬念：利息不到 1.5%，顶级机构到底在疯抢什么？",
            "reveal_title": "★ 第一层底牌：债券价格与利率成「反向跷跷板」",
            "reveal_formula": "抢跑2027降准降息 >> 利率继续跌 = 手里老国债价格暴涨！",
            "b02": {
                "title": "更凶险的第二层暗坑：刚割在理财坑底，转头被锁死5年！",
                "photo": "t_step3_five_year_lock.jpg",
                "badge": "年底开门红锁息坑",
                "cap": "演示3.5%引流 · 合同保底仅1.5%退保亏三成",
                "cards": [
                    ("第一刀 坑底误割R2", "债市短期震荡把带血筹码送机构", ORANGE),
                    ("第二刀 转存锁死5年", "开门红演示3.5%，前3年退保亏30%", RED),
                    ("破局表 4分钟全拆清", "四步收割闭环 + 单页4招稳健换仓", GREEN),
                ],
                "banner": "★ 年底去银行前必存 · 新朋友进主页《老雷拆暗账》合集连看 ★",
            },
        },
        "p02": (
            ("真账 01 · 债券跷跷板", "利率跌 = 老债价格涨 · 机构抢跑明年宽松", "抢跑降准降息", "赚资本利得差价", "t_bond_seesaw.jpg", "债券价格反向跷跷板", "中央定调2027适度宽松 · 若利率跌向1.2%老国债价格直接大涨", GREEN),
            ("真账 02 · 万亿赎回潮", "打破刚兑后R2短期回撤 · 散户坑底送筹码", "单月 -1.0万亿", "最低点恐慌割肉", "t_wealth_redeem.jpg", "银行理财净值波动", "散户把短期债市震荡当亏本金 · 排队赎回恰好成全机构抄底", ORANGE),
        ),
        "p03": {
            "quote": "★ 扎心真相：你在R2坑底割肉赎回的钱，转身在柜台被锁进五年分红险！ ★",
            "hub_title": ("财富换锚", "收割闭环"),
            "step_media": [
                ("t_step1_low_rate.jpg", "STEP 01 · 破1.5%拉满利息焦虑", "国债与大行定存双双跌进1字头，存款人集体恐慌", CYAN),
                ("t_step2_panic_sell.jpg", "STEP 02 · R2回撤逼散户坑底割肉", "债市震荡引发稳健理财净值回撤，散户最低点排队赎回", GOLD),
                ("t_step3_five_year_lock.jpg", "STEP 03 · 开门红演示3.5%锁5年", "银行柜台顺势推分红险截胡现金，本金锁死五年", ORANGE),
                ("t_step4_inst_scoop.jpg", "STEP 04 · 机构底部抄走好筹码", "机构低位捡走优质债与高股息资产，坐享明年降息红利", RED),
            ],
            "nodes": [
                ("#01 破1.5%制造焦虑", "定存国债进1字头", "无风险收益缩水拉满恐慌", CYAN),
                ("#02 R2回撤坑底割肉", "单月赎回近1万亿", "净值微跌吓得散户最低点抛售", GOLD),
                ("#03 开门红截胡锁5年", "演示3.5%假锁息", "合同保底仅1.5%，锁死流动性", ORANGE),
                ("#04 机构抄底吃红利", "低位扫货债+红利", "坐享2027适度宽松资产溢价", RED),
            ],
        },
        "p04": (
            ("暗雷 01 · 跨海追息坑", "美联储4.25%倒挂超3.3% · 忌追高溢价QDII", "利差倒挂 >3.3%", "超5%溢价接盘双杀", "t_fx_spread_trap.jpg", "汇兑与场内高溢价", "盲目换汇或抢高溢价跨境基金 · 汇率一波动利息不够填本金坑", ORANGE),
            ("暗雷 02 · 开门红锁息", "演示3.5%不写进合同 · 写死保底仅 1.5%", "前3年退保 -30%", "五年封闭锁死资金", "t_insure_fineprint.jpg", "银保分红险合同暗款", "浮动分红全靠演示 · 家里一旦急用钱提前退保直接砍三成本金", RED),
        ),
        "p05": (
            ("企业 01", "趁历史最低利率窗口：低息信贷置换4%-5%高息旧贷", "立省财务利息", "锁低息长钱升产线", "t_corp_refinance.jpg", "企业债务低息置换", "果断用超低成本经营贷置换旧高息负债 · 轻装升级核心设备", GOLD),
            ("企业 02", "司库阶梯管理：短久期同业存单 + 月末季末国债逆回购", "闲钱收益翻 1 倍", "告别0.2%趴账活期", "t_corp_repo_ladder.jpg", "企业闲置现金阶梯", "零本金信用风险 · 把趴在账上睡大觉的流动资金安全盘活", CYAN),
        ),
        "p06": [
            ("铁律 01", "底层健康的R2纯债理财，别在波动坑底瞎割肉", "核心动作：看清持仓久期，拒在最低点送筹码", "t_wealth_redeem.jpg", "坑底别乱割", CYAN),
            ("铁律 02", "保本钱去手机银行「大额存单转让区」捡漏老高息", "核心动作：接盘急用钱转让存单+配储蓄国债", "t_cd_transfer_pick.jpg", "转让区捡漏", GREEN),
            ("铁律 03", "3年以上长钱配持股满1年免税的A股红利低波", "核心动作：吃国债3倍股息率，稳当金融房东", "t_dividend_landlord.jpg", "免税吃股息", GOLD),
            ("铁律 04", "银行遇「保底+分红锁5年」转身走，ETF溢价<1.5%", "核心动作：守住流动性，绝不接盘高溢价QDII", "t_insure_fineprint.jpg", "柜台防忽悠", RED),
        ],
        "p07_poster": {
            "ribbon": "★ 建议截图保存 · 直接转发进【相亲相爱一家人群】爸妈年底转存必看 ★",
            "poster_title": "10年国债破1.5%时代：2027家庭存钱防割总表",
            "poster_sub": "年底定存到期去银行前花 15 秒核对 · 守住本金流动性、不当开门红冤大头",
            "rows": [
                ("【稳拿】已持理财", "R1/R2纯债基", "底层为国债/政策性金融债的R2纯债理财，短期净值波动别在坑底割肉", "债市震荡非本金违约；最低点恐慌赎回等于把折价筹码白送给机构", "✓ 稳住别乱割", CYAN),
                ("【捡漏】保本锁息", "存单转让+国债", "打开手机银行搜「大额存单 → 转让专区」捡漏别人急用钱出让的老高息单", "享受50万存款保险兜底，比直接去柜台存1.3%普通三年死期多拿一截利息", "✓ 无风险锁息", GREEN),
                ("【长钱】免税股息", "A股红利低波", "3年以上不用的闲钱，分批配置持股满1年免征红利税的A股红利低波指数", "水电银行公用事业现金牛股息率约4.5%-5.5%，是1.49%国债的三倍（避开20%港股税）", "✓ 3倍股息锚", GOLD),
                ("【排雷】跨海追息", "美元定存/QDII", "警惕4.25%美元高息诱惑与场内溢价率超1.5%的跨境ETF/QDII基金", "花106元抢100元净值叠加汇率波动风险，极易赚了利息亏掉汇兑和溢价本金", "! 溢价>1.5%勿碰", ORANGE),
                ("【禁区】柜台截胡", "开门红5年分红险", "凡把存款包装成「锁息3.5% = 保底+浮动分红、锁死5年不能取」一律拒签", "写进合同的保底利率仅约1.5%，前3-5年急用钱退保本金直接折损近30%！", "✕ 当场转身走", RED),
            ],
            "mantra_1": "年底去银行一秒保命口诀：问清是「存款保险兜底真存款」还是「五年期银保分红险」！",
            "mantra_2": "利率跌破 1.5% 时代：宁可少赚 1% 浮动演示息，绝不锁死 5 年赔掉 30% 本金！",
            "share_hint": "点右下角【转发】发进家族群 · 拦住爸妈年底签错一张单立省几万块",
        },
        "p08": {
            "photo": "t_dividend_landlord.jpg",
            "badge": "老雷拆暗账 · 2027降息周期铁律",
            "cap": "聪明钱博降息资产重估 · 老实人先守住流动性与真现金流",
            "maxim": ["利率越低镰刀越快，聪明钱在赚降息差价", "老实人千万别为多贪 2% 利息赔掉 30% 本金"],
            "cta1": "★ 点关注把老雷留在你的列表里 ★",
            "cta2": "明年央行降准降息一落地 · 老雷第一时间替你盯盘拆真账！",
        },
    },
    "scheme_U": {
        "stamp": "老雷拆暗账 · EP14 国债真账",
        "total_pages": 6,
        "disable_persona_banner": True,
        "pages": {
            "P01": ("u_trading_rush.jpg", 1, "晚买24天多掏1110元，利息没涨机构却疯抢？", "财政部2026年第202/219号同一期10年国债10万本金真账"),
            "P02": ("u_golden_parking_deed.jpg", 2, "两份财政部公告：把国债当成「死租约老车位」", "零金融黑话 · 25秒先存好国债与纯债理财三条涨跌铁律"),
            "P03": ("u_new_dim_parking.jpg", 3, "整条街大降息：为什么老车位反而加价抢？", "10万死租约老车位(年租3000) vs 降息新车位(年租1500)纯加减法"),
            "P04": ("u_phone_green_dip.jpg", 4, "国债零违约，手机里的纯债理财怎么还绿了？", "每天按小区二手车位挂牌价短信报账 · 坑底割肉正好白送机构"),
            "P07": ("u_golden_parking_deed.jpg", 5, "家庭买债防割速查表：储蓄国债 vs 记账式 vs 理财", "建议收藏 · 直接转给家里管存款的爸妈"),
            "P08": ("u_family_bank_peace.jpg", 6, "终章铁律 · 分清写死固定租金与跳动二手报价", "老雷拆暗账 · 降息看懂机构抢筹，震荡绝不白送好筹码"),
        },
        "p07_poster": {
            "ribbon": "★ 建议收藏 · 直接转给家里管存款的爸妈 ★",
            "stamp_sub": "家庭珍藏原表",
            "poster_title": "家庭买国债 & 纯债理财 · 三行防割速查表",
            "poster_sub": "去银行柜台或打开手机买理财前 · 先花 10 秒分清「死契约」还是「活车位」",
            "rows": [
                (
                    "① 储蓄国债",
                    "银行柜台买",
                    "柜台【储蓄国债】 = 锁抽屉死契约",
                    "不上市倒卖，看不见涨跌，持有到期最省心",
                    "★ 到期最省心",
                    GREEN,
                ),
                (
                    "② 记账式国债",
                    "市场可交易",
                    "市场【记账式国债】 = 可转手活车位",
                    "降息转手能多赚差价，半路急卖会随行就市",
                    "★ 随行就市",
                    GOLD,
                ),
                (
                    "③ 纯债理财",
                    "手机银行买",
                    "手机【纯债理财】 = 每天按二手价报账",
                    "净值小绿先看是不是利率晃了，别盲目割肉",
                    "★ 别乱割肉",
                    CYAN,
                ),
            ],
            "mantra_1": "图省心不看涨跌 >> 认准银行柜台「储蓄国债」，锁进抽屉拿满到期！",
            "mantra_2": "买「记账式国债 / 纯债理财」遇短期小绿 >> 先看是不是利率晃了，别盲目割肉！",
            "share_hint": "现在直接截屏发进家庭群 · 爸妈买债买理财一秒看懂不踩坑",
        },
        "p08": {
            "photo": "u_family_bank_peace.jpg",
            "badge": "老雷拆暗账 · 家庭买债底账",
            "cap": "写死的固定死租金 vs 每天跳动的二手挂牌价",
            "maxim": ["分清写死的固定租金与每天跳动的二手报价", "降息看懂机构抢什么 · 震荡绝不白送好筹码"],
            "cta1": "★ 建议把上页【三行家庭速查表】截屏留给爸妈 ★",
            "cta2": "买债买理财前先对清死契约与活车位 · 稳稳守住一家人血汗钱",
        },
    },
}


def draw_u_custom_pages(
    ep_dir: Path,
    frame: Image.Image,
    page: str,
    t: float,
    beat: dict,
    beats_by_id: Dict[str, dict],
    b_prog: float,
    is_16x9: bool,
    cx0: int,
    cx1: int,
    cy0: int,
    cy1: int,
) -> None:
    """Bespoke v3 retention-upgraded pages (P01, P02, P03, P04) for EP14 scheme_U (Old Parking Spot Metaphor)."""
    d = ImageDraw.Draw(frame, "RGBA")
    cw = cx1 - cx0

    if page == "P01":
        # Rule 1: 0.0s First-Frame Single Number Visual Hammer (+1,110元) + Rigorous MOF 202/219 Footnote
        t_rev = beat["start_s"] + 0.66 * beat["duration_s"]
        if not is_16x9:
            h_top = 356
            top_box = (cx0, cy0, cx1, cy0 + h_top)
            d.rounded_rectangle(top_box, radius=22, fill=(17, 23, 39, 250), outline=GOLD, width=3)
            d.rounded_rectangle((cx0, cy0 + 22, cx0 + 10, cy0 + h_top - 22), radius=4, fill=RED)

            kp_txt = "同一只十年期国债 · 晚买二十四天（十万本金）"
            kp_w = min(cw - 48, int(d.textlength(kp_txt, font=load_font(21, True))) + 40)
            kpx0 = cx0 + (cw - kp_w) // 2
            d.rounded_rectangle((kpx0, cy0 + 16, kpx0 + kp_w, cy0 + 54), radius=19, fill=(58, 16, 22, 245), outline=RED, width=2)
            draw_text_fit(d, (kpx0 + 16, cy0 + 23), kp_txt, kp_w - 32, base_size=21, bold=True, fill=GOLD_BRIGHT, align_center=True)

            # Single dominant core number hammer: +1,110元
            draw_text_fit(d, (cx0 + 24, cy0 + 68), "多掏 +1,110元", cw - 48, base_size=82, bold=True, fill=GOLD, align_center=True)
            draw_text_fit(d, (cx0 + 24, cy0 + 174), "半年利息一分没多？", cw - 48, base_size=56, bold=True, fill=WHITE, align_center=True)

            d.line([(cx0 + 28, cy0 + 258), (cx1 - 28, cy0 + 258)], fill=(255, 180, 42, 105), width=1)
            fn1 = "据财政部2026年第202/219号同一期10年国债"
            fn2 = "百元续发行价 100.07→101.18元折算"
            draw_text_fit(d, (cx0 + 24, cy0 + 272), fn1, cw - 48, base_size=19, bold=True, fill=GOLD_SOFT, align_center=True)
            draw_text_fit(d, (cx0 + 24, cy0 + 306), fn2, cw - 48, base_size=19, bold=False, fill=MUTED, align_center=True)

            low_y0 = cy0 + h_top + 20
            low_box = (cx0, low_y0, cx1, cy1)
            d.rounded_rectangle(low_box, radius=22, fill=CARD_BG, outline=(255, 180, 42, 200), width=2)
            draw_live_badge(d, cx0 + 20, low_y0 + 16, "十万本金国债真账 · 机构抢筹实况", t, RED)

            mon_box = (cx0 + 18, low_y0 + 58, cx1 - 18, cy1 - 284)
            draw_photo_monitor(
                ep_dir, frame, mon_box, "u_trading_rush.jpg",
                "债市抢筹现场", "买贵一千多块，为什么专业大机构还在排队疯抢？", b_prog, t, accent=GOLD,
            )

            py0, py1 = cy1 - 264, cy1 - 186
            p_l = (cx0 + 18, py0, cx0 + cw // 2 - 8, py1)
            p_r = (cx0 + cw // 2 + 8, py0, cx1 - 18, py1)
            d.rounded_rectangle(p_l, radius=13, fill=(*RED, 48), outline=RED, width=2)
            draw_text_fit(d, (p_l[0] + 14, py0 + 22), "晚买多掏 +1,110元", (p_l[2] - p_l[0]) - 28, base_size=27, bold=True, fill=RED, align_center=True)
            d.rounded_rectangle(p_r, radius=13, fill=(*CYAN, 48), outline=CYAN, width=2)
            draw_text_fit(d, (p_r[0] + 14, py0 + 22), "每半年死利息分文未涨", (p_r[2] - p_r[0]) - 28, base_size=26, bold=True, fill=CYAN, align_center=True)

            rev_box = (cx0 + 18, cy1 - 168, cx1 - 18, cy1 - 18)
            mid_ry = (rev_box[1] + rev_box[3]) // 2
            if t < t_rev:
                d.rounded_rectangle(rev_box, radius=15, fill=(20, 28, 46, 244), outline=(56, 194, 252, 185), width=2)
                draw_text_fit(d, (cx0 + 34, mid_ry - 38), "？第一眼反常：多花钱却没多拿利息，谁会买？", cw - 68, base_size=26, bold=True, fill=CYAN, align_center=True)
                draw_text_fit(d, (cx0 + 34, mid_ry + 10), "普通人嫌贵不敢碰 · 真正的大买家却在暗中扫货", cw - 68, base_size=21, bold=True, fill=MUTED, align_center=True)
            else:
                pop = ease_out((t - t_rev) / 0.26)
                ry_off = int((1.0 - pop) * 14)
                r_anim = (rev_box[0], rev_box[1] + ry_off, rev_box[2], rev_box[3] + ry_off)
                d.rounded_rectangle(r_anim, radius=15, fill=(46, 26, 10, 248), outline=GOLD, width=3)
                draw_text_fit(d, (cx0 + 34, mid_ry - 40 + ry_off), "★ 反常冲突：买贵 +1,110元，大机构却在疯抢！", cw - 68, base_size=28, bold=True, fill=GOLD_BRIGHT, align_center=True)
                draw_text_fit(d, (cx0 + 34, mid_ry + 10 + ry_off), "零金融黑话 · 用一个「十万老车位」一秒算清真账 >>", cw - 68, base_size=22, bold=True, fill=WHITE, align_center=True)
            assert_no_overlap([("u_p1_top", top_box), ("u_p1_low", low_box)])
        else:
            mid = (cx0 + cx1) // 2
            lw = (mid - 14) - cx0
            d.rounded_rectangle((cx0, cy0, mid - 14, cy1), radius=22, fill=(17, 23, 39, 250), outline=GOLD, width=3)
            kp_txt = "同一只十年期国债 · 晚买二十四天（十万本金）"
            kp_w = min(lw - 48, int(d.textlength(kp_txt, font=load_font(20, True))) + 36)
            kpx0 = cx0 + (lw - kp_w) // 2
            d.rounded_rectangle((kpx0, cy0 + 20, kpx0 + kp_w, cy0 + 56), radius=18, fill=(58, 16, 22, 245), outline=RED, width=2)
            draw_text_fit(d, (kpx0 + 14, cy0 + 26), kp_txt, kp_w - 28, base_size=20, bold=True, fill=GOLD_BRIGHT, align_center=True)

            draw_text_fit(d, (cx0 + 24, cy0 + 88), "多掏 +1,110元", lw - 48, base_size=76, bold=True, fill=GOLD, align_center=True)
            draw_text_fit(d, (cx0 + 24, cy0 + 194), "半年利息一分没多？", lw - 48, base_size=52, bold=True, fill=WHITE, align_center=True)
            d.line([(cx0 + 28, cy0 + 280), (mid - 42, cy0 + 280)], fill=(255, 180, 42, 105), width=1)
            draw_text_fit(d, (cx0 + 24, cy0 + 298), "据财政部2026年第202/219号同一期10年国债", lw - 48, base_size=19, bold=True, fill=GOLD_SOFT, align_center=True)
            draw_text_fit(d, (cx0 + 24, cy0 + 332), "百元续发行价 100.07→101.18元折算", lw - 48, base_size=19, bold=False, fill=MUTED, align_center=True)

            d.rounded_rectangle((cx0 + 24, cy0 + 392, cx0 + lw // 2 - 8, cy0 + 474), radius=12, fill=(*RED, 48), outline=RED, width=2)
            draw_text_fit(d, (cx0 + 34, cy0 + 418), "晚买多掏 +1,110元", lw // 2 - 52, base_size=25, bold=True, fill=RED, align_center=True)
            d.rounded_rectangle((cx0 + lw // 2 + 8, cy0 + 392, mid - 38, cy0 + 474), radius=12, fill=(*CYAN, 48), outline=CYAN, width=2)
            draw_text_fit(d, (cx0 + lw // 2 + 18, cy0 + 418), "每半年死利息分文未涨", lw // 2 - 52, base_size=24, bold=True, fill=CYAN, align_center=True)

            rev_16 = (cx0 + 24, cy0 + 506, mid - 38, cy1 - 24)
            mid_ry16 = (rev_16[1] + rev_16[3]) // 2
            if t < t_rev:
                d.rounded_rectangle(rev_16, radius=16, fill=(20, 28, 46, 244), outline=CYAN, width=2)
                draw_text_fit(d, (cx0 + 40, mid_ry16 - 44), "？第一眼反常：多花钱却没多拿利息，谁会买？", lw - 80, base_size=25, bold=True, fill=CYAN, align_center=True)
                draw_text_fit(d, (cx0 + 40, mid_ry16 + 12), "普通人嫌贵不敢碰 · 真正的大买家却在暗中扫货", lw - 80, base_size=21, bold=True, fill=MUTED, align_center=True)
            else:
                d.rounded_rectangle(rev_16, radius=16, fill=(46, 26, 10, 248), outline=GOLD, width=3)
                draw_text_fit(d, (cx0 + 40, mid_ry16 - 44), "★ 反常冲突：买贵 +1,110元，大机构却在疯抢！", lw - 80, base_size=26, bold=True, fill=GOLD_BRIGHT, align_center=True)
                draw_text_fit(d, (cx0 + 40, mid_ry16 + 12), "零金融黑话 · 用一个「十万老车位」一秒算清真账 >>", lw - 80, base_size=21, bold=True, fill=WHITE, align_center=True)

            draw_photo_monitor(
                ep_dir, frame, (mid + 14, cy0, cx1, cy1), "u_trading_rush.jpg",
                "十万本金国债真账 · 机构抢筹实况", "买贵一千多块，为什么专业大机构还在排队疯抢？", b_prog, t, accent=GOLD,
            )

    elif page == "P02":
        # B02 (13.4s-23.3s): Dual MOF Official Vouchers + Golden Parking Spot Metaphor
        # B03 (23.9s-34.0s): Pops in the 25-30s First High-Value Screenshot Law Card (Zero premature spoiler in B02!)
        b3_start = beats_by_id["B03"]["start_s"]
        t_card = b3_start + 0.25  # Pops cleanly at ~24.15s, held 100% crisp across 25-34s!
        in_b3 = t >= b3_start - 0.08
        show_law_card = t >= t_card

        cap_parking = (
            "★ 车位算例锁死：花 10万 买下 · 每年死收租 3,000元 · 到期原价退 10万 ★"
            if in_b3
            else "把买国债 = 当成花 10万 买一个签死固定租金的黄金老车位！"
        )

        laws = [
            ("定律 ①", "合同死利息不变，变的是二手转让价", "就像老车位签死每年收租 3,000 元，到期原价退 10 万", GOLD),
            ("定律 ②", "外面利息往下跌 ↓ = 手里的老国债更值钱 ↑", "街上新租金越便宜，你手里锁死高租的老车位越抢手", GREEN),
            ("定律 ③", "二手报价晃一晃 ↓ = 纯债理财没暴雷也会绿", "账面按每日二手挂牌价报账，绝不等于底层国债违约", CYAN),
        ]

        if not is_16x9:
            top_h = 568
            top_rect = (cx0, cy0, cx1, cy0 + top_h)
            d.rounded_rectangle(top_rect, radius=18, fill=CARD_BG, outline=(*GOLD, 210), width=2)
            pw = int(d.textlength("财政部双单据", font=F_TAG)) + 26
            d.rounded_rectangle((cx0 + 16, cy0 + 14, cx0 + 16 + pw, cy0 + 50), radius=9, fill=(*GOLD, 52), outline=GOLD, width=2)
            d.text((cx0 + 29, cy0 + 19), "财政部双单据", font=F_TAG, fill=GOLD)
            draw_text_fit(d, (cx0 + 28 + pw, cy0 + 18), "同一期10年国债（10万面值折算）>> 黄金老车位", (cx1 - 16) - (cx0 + 28 + pw), base_size=25, bold=True, fill=WHITE)

            # Dual MOF Announcement Voucher Boxes
            vy0, vy1 = cy0 + 62, cy0 + 228
            v1_rect = (cx0 + 16, vy0, cx0 + cw // 2 - 8, vy1)
            v2_rect = (cx0 + cw // 2 + 8, vy0, cx1 - 16, vy1)
            d.rounded_rectangle(v1_rect, radius=14, fill=(14, 21, 36, 245), outline=(168, 184, 206, 175), width=2)
            draw_text_fit(d, (v1_rect[0] + 16, vy0 + 14), "财政部 2026年第202号公告", (v1_rect[2] - v1_rect[0]) - 32, base_size=20, bold=True, fill=MUTED)
            draw_text_fit(d, (v1_rect[0] + 16, vy0 + 54), "掏 100,070 元", (v1_rect[2] - v1_rect[0]) - 32, base_size=40, bold=True, fill=WHITE)
            draw_text_fit(d, (v1_rect[0] + 16, vy1 - 38), "票面死利息：每半年 780元", (v1_rect[2] - v1_rect[0]) - 32, base_size=19, bold=True, fill=CYAN)

            d.rounded_rectangle(v2_rect, radius=14, fill=(38, 24, 10, 248), outline=GOLD, width=2)
            draw_text_fit(d, (v2_rect[0] + 16, vy0 + 14), "24天后续发 · 第219号(+1110)", (v2_rect[2] - v2_rect[0]) - 32, base_size=20, bold=True, fill=GOLD_BRIGHT)
            draw_text_fit(d, (v2_rect[0] + 16, vy0 + 54), "掏 101,180 元", (v2_rect[2] - v2_rect[0]) - 32, base_size=40, bold=True, fill=GOLD)
            draw_text_fit(d, (v2_rect[0] + 16, vy1 - 38), "票面死利息：照样半年 780元", (v2_rect[2] - v2_rect[0]) - 32, base_size=19, bold=True, fill=GOLD_SOFT)

            # Vivid Golden Parking Spot Viewport
            draw_photo_monitor(
                ep_dir, frame, (cx0 + 16, vy1 + 14, cx1 - 16, cy0 + top_h - 16),
                "u_golden_parking_deed.jpg", "形象翻译 · 签死租约的黄金老车位", cap_parking, b_prog, t, accent=GOLD,
            )

            if show_law_card:
                pop = ease_out((t - t_card) / 0.28)
                y_off = int((1.0 - pop) * 22)
                ly0, ly1 = cy0 + top_h + 20 + y_off, cy1 + y_off
                d.rounded_rectangle((cx0, ly0, cx1, ly1), radius=20, fill=(17, 20, 32, 250), outline=GOLD, width=3)
                d.rounded_rectangle((cx0 + 8, ly0 + 8, cx1 - 8, ly1 - 8), radius=15, outline=(255, 215, 110, 95), width=1)

                # Top Gold Foil Ribbon
                d.rounded_rectangle((cx0 + 26, ly0 + 18, cx1 - 26, ly0 + 64), radius=23, fill=GOLD, outline=GOLD_BRIGHT, width=2)
                draw_text_fit(d, (cx0 + 44, ly0 + 28), "★ 先截屏存好 · 三句话看透国债与理财涨跌真账 ★", cw - 88, base_size=22, bold=True, fill=(20, 10, 4), align_center=True)

                ry_start = ly0 + 80
                avail_h = (ly1 - 56) - ry_start
                rgap = 12
                rh_l = (avail_h - 2 * rgap) // 3
                for li_idx, (l_tag, l_main, l_sub, l_col) in enumerate(laws):
                    ry0_l = ry_start + li_idx * (rh_l + rgap)
                    ry1_l = ry0_l + rh_l
                    d.rounded_rectangle((cx0 + 22, ry0_l, cx1 - 22, ry1_l), radius=13, fill=(13, 19, 33, 244), outline=(*l_col, 215), width=2)
                    d.rounded_rectangle((cx0 + 22, ry0_l + 10, cx0 + 29, ry1_l - 10), radius=3, fill=l_col)
                    bw_l = 114
                    d.rounded_rectangle((cx0 + 38, ry0_l + 16, cx0 + 38 + bw_l, ry1_l - 16), radius=10, fill=(*l_col, 52), outline=l_col, width=2)
                    draw_text_fit(d, (cx0 + 44, (ry0_l + ry1_l) // 2 - 14), l_tag, bw_l - 12, base_size=24, bold=True, fill=l_col, align_center=True)

                    tx0 = cx0 + 38 + bw_l + 16
                    tw_max = (cx1 - 36) - tx0
                    draw_text_fit(d, (tx0, ry0_l + 18), l_main, tw_max, base_size=27, bold=True, fill=WHITE)
                    draw_text_fit(d, (tx0, ry1_l - 42), l_sub, tw_max, base_size=19, bold=True, fill=GOLD_SOFT)

                draw_text_fit(
                    d, (cx0 + 28, ly1 - 40),
                    "边界核验：上方100,070→101,180元为财政部公告实数；老车位年租3,000元为整数教学算例",
                    cw - 56, base_size=18, bold=False, fill=MUTED, align_center=True,
                )
        else:
            mid = (cx0 + cx1) // 2
            lw = (mid - 14) - cx0
            d.rounded_rectangle((cx0, cy0, mid - 14, cy1), radius=18, fill=CARD_BG, outline=GOLD, width=2)
            draw_text_fit(d, (cx0 + 20, cy0 + 18), "财政部同一期10年国债双原件（10万面值）", lw - 40, base_size=26, bold=True, fill=GOLD)
            vy0, vy1 = cy0 + 62, cy0 + 226
            v1_16 = (cx0 + 18, vy0, cx0 + lw // 2 - 8, vy1)
            v2_16 = (cx0 + lw // 2 + 8, vy0, mid - 32, vy1)
            d.rounded_rectangle(v1_16, radius=13, fill=(14, 21, 36, 245), outline=(168, 184, 206, 175), width=2)
            draw_text_fit(d, (v1_16[0] + 14, vy0 + 14), "第202号 · 首次续发", (v1_16[2] - v1_16[0]) - 28, base_size=19, bold=True, fill=MUTED)
            draw_text_fit(d, (v1_16[0] + 14, vy0 + 54), "100,070 元", (v1_16[2] - v1_16[0]) - 28, base_size=38, bold=True, fill=WHITE)
            draw_text_fit(d, (v1_16[0] + 14, vy1 - 36), "每半年死利息 780元", (v1_16[2] - v1_16[0]) - 28, base_size=18, bold=True, fill=CYAN)

            d.rounded_rectangle(v2_16, radius=13, fill=(38, 24, 10, 248), outline=GOLD, width=2)
            draw_text_fit(d, (v2_16[0] + 14, vy0 + 14), "第219号 · 24天后(+1110)", (v2_16[2] - v2_16[0]) - 28, base_size=19, bold=True, fill=GOLD_BRIGHT)
            draw_text_fit(d, (v2_16[0] + 14, vy0 + 54), "101,180 元", (v2_16[2] - v2_16[0]) - 28, base_size=38, bold=True, fill=GOLD)
            draw_text_fit(d, (v2_16[0] + 14, vy1 - 36), "照样每半年 780元", (v2_16[2] - v2_16[0]) - 28, base_size=18, bold=True, fill=GOLD_SOFT)

            draw_photo_monitor(
                ep_dir, frame, (cx0 + 18, vy1 + 16, mid - 32, cy1 - 18),
                "u_golden_parking_deed.jpg", "签死租约的黄金老车位", cap_parking, b_prog, t, accent=GOLD,
            )

            if show_law_card:
                rx0 = mid + 14
                rw = cx1 - rx0
                d.rounded_rectangle((rx0, cy0, cx1, cy1), radius=20, fill=(17, 20, 32, 250), outline=GOLD, width=3)
                d.rounded_rectangle((rx0 + 24, cy0 + 20, cx1 - 24, cy0 + 68), radius=24, fill=GOLD, outline=GOLD_BRIGHT, width=2)
                draw_text_fit(d, (rx0 + 40, cy0 + 31), "★ 先截屏存好 · 三句话看透国债与理财涨跌真账 ★", rw - 80, base_size=22, bold=True, fill=(20, 10, 4), align_center=True)
                ry_start = cy0 + 90
                avail_h = (cy1 - 56) - ry_start
                rh_l = (avail_h - 28) // 3
                for li_idx, (l_tag, l_main, l_sub, l_col) in enumerate(laws):
                    ry0_l = ry_start + li_idx * (rh_l + 14)
                    ry1_l = ry0_l + rh_l
                    d.rounded_rectangle((rx0 + 22, ry0_l, cx1 - 22, ry1_l), radius=14, fill=(13, 19, 33, 244), outline=(*l_col, 215), width=2)
                    bw_l = 114
                    d.rounded_rectangle((rx0 + 38, ry0_l + 22, rx0 + 38 + bw_l, ry1_l - 22), radius=10, fill=(*l_col, 52), outline=l_col, width=2)
                    draw_text_fit(d, (rx0 + 44, (ry0_l + ry1_l) // 2 - 14), l_tag, bw_l - 12, base_size=24, bold=True, fill=l_col, align_center=True)
                    tx0 = rx0 + 38 + bw_l + 18
                    tw_max = (cx1 - 36) - tx0
                    draw_text_fit(d, (tx0, ry0_l + 28), l_main, tw_max, base_size=27, bold=True, fill=WHITE)
                    draw_text_fit(d, (tx0, ry1_l - 50), l_sub, tw_max, base_size=20, bold=True, fill=GOLD_SOFT)
                draw_text_fit(d, (rx0 + 26, cy1 - 38), "老车位年收租3,000元为整数教学算例 · 助你一秒看穿定价逻辑", rw - 52, base_size=18, bold=False, fill=MUTED, align_center=True)

    elif page == "P03":
        # B04 (34.95s-45.50s): Old Parking Spot (3,000 rent) vs New Parking Spot (1,500 rent)
        # B05 (46.12s-57.76s): Bidding 103k-105k + Animated Golden Seesaw (Zero spoiler in B04!)
        b5_start = beats_by_id["B05"]["start_s"]
        show_b5 = t >= b5_start - 0.06

        def draw_seesaw_box(box_rect: Tuple[int, int, int, int], tilt_p: float) -> None:
            sx0, sy0, sx1, sy1 = box_rect
            sw_b, sh_b = sx1 - sx0, sy1 - sy0
            d.rounded_rectangle(box_rect, radius=14, fill=(12, 18, 32, 246), outline=(255, 180, 42, 185), width=2)
            draw_text_fit(d, (sx0 + 14, sy0 + 10), "债券价格 vs 市场新利率「反向跷跷板」", sw_b - 28, base_size=19, bold=True, fill=GOLD_BRIGHT, align_center=True)

            mcx = (sx0 + sx1) // 2
            base_y = sy1 - 18
            piv_y = base_y - 44
            # Fulcrum triangle
            d.polygon([(mcx, piv_y), (mcx - 22, base_y), (mcx + 22, base_y)], fill=(255, 180, 42, 210), outline=GOLD_BRIGHT)
            d.line([(sx0 + 24, base_y), (sx1 - 24, base_y)], fill=(120, 140, 170, 120), width=2)

            # Tilted beam: left goes DOWN (new yield drops), right goes UP (old bond price rises!)
            arm = int(sw_b * 0.33)
            dy_tilt = int(20 * tilt_p)
            lx_b, ly_b = mcx - arm, piv_y + dy_tilt
            rx_b, ry_b = mcx + arm, piv_y - dy_tilt
            d.line([(lx_b, ly_b), (rx_b, ry_b)], fill=(255, 180, 42, 95), width=11)
            d.line([(lx_b, ly_b), (rx_b, ry_b)], fill=GOLD_BRIGHT, width=5)
            d.ellipse((mcx - 7, piv_y - 7, mcx + 7, piv_y + 7), fill=WHITE, outline=GOLD, width=2)

            # Left & Right floating weight pills positioned cleanly ABOVE beam endpoints (zero beam-box overlap!)
            lw_p = min(168, sw_b // 2 - 22)
            l_pill = (sx0 + 14, ly_b - 68, sx0 + 14 + lw_p, ly_b - 14)
            r_pill = (sx1 - 14 - lw_p, ry_b - 68, sx1 - 14, ry_b - 14)
            d.rounded_rectangle(l_pill, radius=10, fill=(56, 16, 22, 245), outline=RED, width=2)
            draw_text_fit(d, (l_pill[0] + 8, l_pill[1] + 6), "外面新租金 ↓", lw_p - 16, base_size=18, bold=True, fill=RED, align_center=True)
            draw_text_fit(d, (l_pill[0] + 8, l_pill[1] + 30), "跌到 1,500元", lw_p - 16, base_size=17, bold=True, fill=WHITE, align_center=True)

            d.rounded_rectangle(r_pill, radius=10, fill=(14, 48, 34, 245), outline=GREEN, width=2)
            draw_text_fit(d, (r_pill[0] + 8, r_pill[1] + 6), "老车位身价 ↑", lw_p - 16, base_size=18, bold=True, fill=GREEN, align_center=True)
            draw_text_fit(d, (r_pill[0] + 8, r_pill[1] + 30), "抢到 10.5万!", lw_p - 16, base_size=17, bold=True, fill=GOLD_BRIGHT, align_center=True)

        if not is_16x9:
            top_h = 568
            d.rounded_rectangle((cx0, cy0, cx1, cy0 + top_h), radius=18, fill=CARD_BG, outline=(*GOLD, 205), width=2)
            pw = int(d.textlength("降租对比", font=F_TAG)) + 26
            d.rounded_rectangle((cx0 + 16, cy0 + 14, cx0 + 16 + pw, cy0 + 50), radius=9, fill=(*GOLD, 52), outline=GOLD, width=2)
            d.text((cx0 + 29, cy0 + 19), "降租对比", font=F_TAG, fill=GOLD)
            draw_text_fit(d, (cx0 + 28 + pw, cy0 + 18), "同样 10万 本金：黄金老车位 vs 降息后新车位", (cx1 - 16) - (cx0 + 28 + pw), base_size=26, bold=True, fill=WHITE)

            draw_photo_monitor(
                ep_dir, frame, (cx0 + 16, cy0 + 60, cx1 - 16, cy0 + 324),
                "u_new_dim_parking.jpg", "车位收益冰火两重天", "左边锁死高租成了香饽饽 · 右边新买租金直接腰斩", b_prog, t, accent=GOLD,
            )

            cy_c0, cy_c1 = cy0 + 338, cy0 + top_h - 16
            c_left = (cx0 + 16, cy_c0, cx0 + cw // 2 - 8, cy_c1)
            c_right = (cx0 + cw // 2 + 8, cy_c0, cx1 - 16, cy_c1)

            d.rounded_rectangle(c_left, radius=15, fill=(14, 34, 28, 246), outline=GREEN, width=2)
            draw_text_fit(d, (c_left[0] + 16, cy_c0 + 14), "★ 你的黄金老车位", (c_left[2] - c_left[0]) - 32, base_size=23, bold=True, fill=GOLD_BRIGHT)
            draw_text_fit(d, (c_left[0] + 16, cy_c0 + 48), "去年10万买 · 死合同锁死", (c_left[2] - c_left[0]) - 32, base_size=18, bold=True, fill=MUTED)
            draw_text_fit(d, (c_left[0] + 16, cy_c0 + 86), "年租 3,000元", (c_left[2] - c_left[0]) - 32, base_size=44, bold=True, fill=GREEN)
            draw_text_fit(d, (c_left[0] + 16, cy_c1 - 38), "每年稳拿高租 + 到期退10万", (c_left[2] - c_left[0]) - 32, base_size=19, bold=True, fill=GOLD_SOFT)

            d.rounded_rectangle(c_right, radius=15, fill=(36, 18, 24, 246), outline=RED, width=2)
            draw_text_fit(d, (c_right[0] + 16, cy_c0 + 14), "▼ 今年街边新车位", (c_right[2] - c_right[0]) - 32, base_size=23, bold=True, fill=RED)
            draw_text_fit(d, (c_right[0] + 16, cy_c0 + 48), "同样掏10万 · 遇整条街降息", (c_right[2] - c_right[0]) - 32, base_size=18, bold=True, fill=MUTED)
            draw_text_fit(d, (c_right[0] + 16, cy_c0 + 86), "年租 1,500元", (c_right[2] - c_right[0]) - 32, base_size=44, bold=True, fill=ORANGE)
            draw_text_fit(d, (c_right[0] + 16, cy_c1 - 38), "租金砍半 · 每年少赚1,500!", (c_right[2] - c_right[0]) - 32, base_size=19, bold=True, fill=WHITE)

            if show_b5:
                pop5 = ease_out((t - b5_start) / 0.28)
                y_off = int((1.0 - pop5) * 22)
                by0, by1 = cy0 + top_h + 20 + y_off, cy1 + y_off
                d.rounded_rectangle((cx0, by0, cx1, by1), radius=18, fill=CARD_BG_ALT, outline=GOLD, width=3)

                pw5 = int(d.textlength("加价抢筹", font=F_TAG)) + 26
                d.rounded_rectangle((cx0 + 16, by0 + 14, cx0 + 16 + pw5, by0 + 50), radius=9, fill=(*GREEN, 52), outline=GREEN, width=2)
                d.text((cx0 + 29, by0 + 19), "加价抢筹", font=F_TAG, fill=GREEN)
                draw_text_fit(d, (cx0 + 28 + pw5, by0 + 18), "每年多收 1,500元 → 别人直接加钱疯抢！", (cx1 - 16) - (cx0 + 28 + pw5), base_size=26, bold=True, fill=WHITE)

                split_x = cx0 + 372
                draw_photo_monitor(
                    ep_dir, frame, (cx0 + 16, by0 + 62, split_x, by1 - 78),
                    "u_bidders_parking.jpg", "买家加价抢接盘", "抢着出高价收你的老车位", b_prog, t, accent=GOLD, zoom_out=True,
                )

                rx0 = split_x + 16
                rw5 = (cx1 - 16) - rx0
                bid_box = (rx0, by0 + 62, cx1 - 16, by0 + 236)
                d.rounded_rectangle(bid_box, radius=14, fill=(44, 28, 10, 248), outline=GOLD, width=2)
                draw_text_fit(d, (rx0 + 16, by0 + 76), "老车位二手抢购价（原价10万）", rw5 - 32, base_size=20, bold=True, fill=GOLD_SOFT)
                draw_text_fit(d, (rx0 + 16, by0 + 116), "10.3万 ~ 10.5万!", rw5 - 32, base_size=44, bold=True, fill=GOLD_BRIGHT)
                draw_text_fit(d, (rx0 + 16, by0 + 190), "死租金没涨 · 新租金跌了身价就涨", rw5 - 32, base_size=19, bold=True, fill=GREEN)

                tilt_p = ease_out((t - b5_start) / 1.1)
                draw_seesaw_box((rx0, by0 + 250, cx1 - 16, by1 - 78), tilt_p)

                d.rounded_rectangle((cx0 + 16, by1 - 64, cx1 - 16, by1 - 14), radius=11, fill=(48, 26, 10, 246), outline=GOLD, width=2)
                draw_text_fit(
                    d, (cx0 + 28, by1 - 51),
                    "★ 这就是老国债涨价真账：外面新利息越跌 ↓ = 手里锁死高息的老国债越值钱 ↑",
                    cw - 56, base_size=21, bold=True, fill=GOLD_BRIGHT, align_center=True,
                )
        else:
            mid = (cx0 + cx1) // 2
            lw = (mid - 14) - cx0
            d.rounded_rectangle((cx0, cy0, mid - 14, cy1), radius=18, fill=CARD_BG, outline=GOLD, width=2)
            draw_text_fit(d, (cx0 + 20, cy0 + 18), "同样 10万 本金：黄金老车位 vs 降息新车位", lw - 40, base_size=26, bold=True, fill=GOLD)
            draw_photo_monitor(
                ep_dir, frame, (cx0 + 18, cy0 + 62, mid - 32, cy0 + 444),
                "u_new_dim_parking.jpg", "车位收益冰火两重天", "老车位锁死3,000高租 · 新车位降息只租1,500", b_prog, t, accent=GOLD,
            )
            c_l16 = (cx0 + 18, cy0 + 460, cx0 + lw // 2 - 8, cy1 - 18)
            c_r16 = (cx0 + lw // 2 + 8, cy0 + 460, mid - 32, cy1 - 18)
            d.rounded_rectangle(c_l16, radius=14, fill=(14, 34, 28, 246), outline=GREEN, width=2)
            draw_text_fit(d, (c_l16[0] + 16, c_l16[1] + 18), "★ 你的黄金老车位", (c_l16[2] - c_l16[0]) - 32, base_size=23, bold=True, fill=GOLD_BRIGHT)
            draw_text_fit(d, (c_l16[0] + 16, c_l16[1] + 76), "年租 3,000元", (c_l16[2] - c_l16[0]) - 32, base_size=42, bold=True, fill=GREEN)
            draw_text_fit(d, (c_l16[0] + 16, c_l16[3] - 44), "死合同锁死 · 到期退10万", (c_l16[2] - c_l16[0]) - 32, base_size=19, bold=True, fill=GOLD_SOFT)

            d.rounded_rectangle(c_r16, radius=14, fill=(36, 18, 24, 246), outline=RED, width=2)
            draw_text_fit(d, (c_r16[0] + 16, c_r16[1] + 18), "▼ 今年降息新车位", (c_r16[2] - c_r16[0]) - 32, base_size=23, bold=True, fill=RED)
            draw_text_fit(d, (c_r16[0] + 16, c_r16[1] + 76), "年租 1,500元", (c_r16[2] - c_r16[0]) - 32, base_size=42, bold=True, fill=ORANGE)
            draw_text_fit(d, (c_r16[0] + 16, c_r16[3] - 44), "租金腰斩 · 年少赚1,500", (c_r16[2] - c_r16[0]) - 32, base_size=19, bold=True, fill=WHITE)

            if show_b5:
                rx0 = mid + 14
                rw = cx1 - rx0
                d.rounded_rectangle((rx0, cy0, cx1, cy1), radius=18, fill=CARD_BG_ALT, outline=GOLD, width=3)
                draw_text_fit(d, (rx0 + 22, cy0 + 18), "加价疯抢破案：别人出 10.3万 ~ 10.5万 抢着买！", rw - 44, base_size=26, bold=True, fill=GOLD_BRIGHT)
                draw_photo_monitor(
                    ep_dir, frame, (rx0 + 18, cy0 + 62, rx0 + 388, cy1 - 78),
                    "u_bidders_parking.jpg", "买家加价抢筹", "高租老车位身价水涨船高", b_prog, t, accent=GOLD, zoom_out=True,
                )
                sx0_16 = rx0 + 404
                d.rounded_rectangle((sx0_16, cy0 + 62, cx1 - 18, cy0 + 266), radius=14, fill=(44, 28, 10, 248), outline=GOLD, width=2)
                draw_text_fit(d, (sx0_16 + 16, cy0 + 80), "二手转手抢购出价（原价10万）", (cx1 - 34) - sx0_16, base_size=20, bold=True, fill=GOLD_SOFT)
                draw_text_fit(d, (sx0_16 + 16, cy0 + 128), "10.3万 ~ 10.5万!", (cx1 - 34) - sx0_16, base_size=44, bold=True, fill=GOLD_BRIGHT)
                draw_text_fit(d, (sx0_16 + 16, cy0 + 212), "死利息没涨 · 新利息跌了身价就涨", (cx1 - 34) - sx0_16, base_size=19, bold=True, fill=GREEN)

                draw_seesaw_box((sx0_16, cy0 + 282, cx1 - 18, cy1 - 78), ease_out((t - b5_start) / 1.1))
                d.rounded_rectangle((rx0 + 18, cy1 - 62, cx1 - 18, cy1 - 14), radius=10, fill=(48, 26, 10, 246), outline=GOLD, width=2)
                draw_text_fit(d, (rx0 + 30, cy1 - 50), "★ 外面新利息越跌 ↓ = 手里锁死高息的老国债越值钱 ↑", rw - 60, base_size=21, bold=True, fill=GOLD_BRIGHT, align_center=True)

    elif page == "P04":
        # B06 (58.72s-69.16s): Mobile Pure-Bond Wealth App Turning Green Despite Zero Default
        # B07 (69.78s-83.04s): Daily Community Secondhand Parking Listing SMS Mark-to-Market + Institutional Scoop
        b7 = beats_by_id["B07"]
        b7_start = b7["start_s"]
        show_b7 = t >= b7_start - 0.06
        c1_spec = (
            "扎心痛点", "底层全是好国债，没违约咋还变绿亏钱？",
            "底层国债 0 违约", "玄机在每日报账规矩",
            "u_phone_green_dip.jpg", "手机稳健纯债理财 · 账面变绿",
            "国家零违约、死利息每天照算 · 为什么账面还会绿两天？", CYAN,
        )
        sms_steps = [
            (0.0, "① 固定收租底账不变", "车位好好的，每天死租金照常进账 ★", GREEN),
            (3.2, "② 二手挂牌短信报账", "隔壁急用钱便宜挂两天 >> 你账面跟绿两天", CYAN),
            (7.4, "③ 坑底割肉真亏本金", "吓得贱卖 = 高租老车位被大机构便宜捡走！", RED),
        ]

        if not is_16x9:
            top_h = 562
            draw_bento_card(ep_dir, frame, (cx0, cy0, cx1, cy0 + top_h), *c1_spec[:7], b_prog, t, accent=c1_spec[7])
            if show_b7:
                pop7 = ease_out((t - b7_start) / 0.28)
                y_off = int((1.0 - pop7) * 22)
                by0, by1 = cy0 + top_h + 20 + y_off, cy1 + y_off
                d.rounded_rectangle((cx0, by0, cx1, by1), radius=18, fill=CARD_BG_ALT, outline=GOLD, width=3)

                pw7 = int(d.textlength("短信报账暗账", font=F_TAG)) + 26
                d.rounded_rectangle((cx0 + 16, by0 + 14, cx0 + 16 + pw7, by0 + 50), radius=9, fill=(*GOLD, 52), outline=GOLD, width=2)
                d.text((cx0 + 29, by0 + 19), "短信报账暗账", font=F_TAG, fill=GOLD)
                draw_text_fit(d, (cx0 + 28 + pw7, by0 + 18), "每天按「小区二手车位挂牌价」给你报账！", (cx1 - 16) - (cx0 + 28 + pw7), base_size=25, bold=True, fill=WHITE)

                split_x = cx0 + 364
                draw_photo_monitor(
                    ep_dir, frame, (cx0 + 16, by0 + 62, split_x, by1 - 76),
                    "u_sms_scoop_parking.jpg", "坑底贱卖 = 送机构", "别把高租好车位便宜交出去", b_prog, t, accent=ORANGE, zoom_out=True,
                )

                rx0 = split_x + 16
                rw7 = (cx1 - 16) - rx0
                avail_s = (by1 - 76) - (by0 + 62)
                sh_card = (avail_s - 24) // 3
                el7 = max(0.0, t - b7_start)
                for si, (trig_off, s_title, s_desc, s_col) in enumerate(sms_steps):
                    if el7 < trig_off:
                        continue
                    spop = ease_out((el7 - trig_off) / 0.26)
                    sy_off = int((1.0 - spop) * 14)
                    sy0_c = by0 + 62 + si * (sh_card + 12) + sy_off
                    sy1_c = sy0_c + sh_card
                    d.rounded_rectangle((rx0, sy0_c, cx1 - 16, sy1_c), radius=13, fill=(15, 22, 38, 246), outline=(*s_col, 220), width=2)
                    d.rounded_rectangle((rx0 + 2, sy0_c + 12, rx0 + 8, sy1_c - 12), radius=3, fill=s_col)
                    draw_text_fit(d, (rx0 + 18, sy0_c + 14), s_title, rw7 - 32, base_size=23, bold=True, fill=s_col)
                    s_lines = wrap_text(d, s_desc, load_font(20, True), rw7 - 32)[:2]
                    for sli, sln in enumerate(s_lines):
                        d.text((rx0 + 18, sy0_c + 52 + sli * 28), sln, font=load_font(20, True), fill=WHITE)

                d.rounded_rectangle((cx0 + 16, by1 - 62, cx1 - 16, by1 - 14), radius=11, fill=(48, 26, 10, 246), outline=GOLD, width=2)
                draw_text_fit(
                    d, (cx0 + 28, by1 - 49),
                    "★ 没卖就只是「二手参考报价晃动」，坑底一割肉才真把好筹码白送机构！",
                    cw - 56, base_size=21, bold=True, fill=GOLD_BRIGHT, align_center=True,
                )
        else:
            mid = (cx0 + cx1) // 2
            draw_bento_card(ep_dir, frame, (cx0, cy0, mid - 14, cy1), *c1_spec[:7], b_prog, t, accent=c1_spec[7])
            if show_b7:
                rx0 = mid + 14
                rw = cx1 - rx0
                d.rounded_rectangle((rx0, cy0, cx1, cy1), radius=18, fill=CARD_BG_ALT, outline=GOLD, width=3)
                draw_text_fit(d, (rx0 + 22, cy0 + 18), "市值法真相：每天按「小区二手挂牌价」短信报账！", rw - 44, base_size=26, bold=True, fill=GOLD_BRIGHT)
                draw_photo_monitor(
                    ep_dir, frame, (rx0 + 18, cy0 + 62, rx0 + 378, cy1 - 76),
                    "u_sms_scoop_parking.jpg", "坑底割肉 = 送机构", "散户恐慌抛售 · 机构低价捡走", b_prog, t, accent=ORANGE, zoom_out=True,
                )
                sx0_16 = rx0 + 394
                rw7_16 = (cx1 - 18) - sx0_16
                avail_s = (cy1 - 76) - (cy0 + 62)
                sh_card = (avail_s - 28) // 3
                el7 = max(0.0, t - b7_start)
                for si, (trig_off, s_title, s_desc, s_col) in enumerate(sms_steps):
                    if el7 < trig_off:
                        continue
                    sy0_c = cy0 + 62 + si * (sh_card + 14)
                    sy1_c = sy0_c + sh_card
                    d.rounded_rectangle((sx0_16, sy0_c, cx1 - 18, sy1_c), radius=14, fill=(15, 22, 38, 246), outline=(*s_col, 220), width=2)
                    draw_text_fit(d, (sx0_16 + 20, sy0_c + 22), s_title, rw7_16 - 40, base_size=25, bold=True, fill=s_col)
                    s_lines = wrap_text(d, s_desc, load_font(21, True), rw7_16 - 40)[:2]
                    for sli, sln in enumerate(s_lines):
                        d.text((sx0_16 + 20, sy0_c + 68 + sli * 30), sln, font=load_font(21, True), fill=WHITE)
                d.rounded_rectangle((rx0 + 18, cy1 - 62, cx1 - 18, cy1 - 14), radius=10, fill=(48, 26, 10, 246), outline=GOLD, width=2)
                draw_text_fit(d, (rx0 + 30, cy1 - 50), "★ 没卖只是二手挂牌价晃动 · 坑底割肉才真把高租老车位白送机构！", rw - 60, base_size=20, bold=True, fill=GOLD_BRIGHT, align_center=True)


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

    is_custom_u = spec.get("total_pages") == 6
    show_persona = (not spec.get("disable_persona_banner")) and (bid == "B02") and (0.0 <= (t - beat["start_s"]) <= 3.2)
    is_giant_p01 = (page == "P01") and (("p01_giant" in spec) or is_custom_u)
    hide_hdr = is_giant_p01 or (page == "P07")
    draw_header_and_subtitle(
        frame, is_16x9, spec["stamp"], p_num, p_title, p_kick, beat["subtitle"],
        show_persona, hide_title=hide_hdr, total_pages=spec.get("total_pages", 8),
    )
    d = ImageDraw.Draw(frame, "RGBA")

    if not is_16x9:
        cx0, cx1 = 80, 948
        if hide_hdr:
            cy0 = 160 if show_persona else 112
        else:
            cy0 = 260 if show_persona else 220
        cy1 = 1404
    else:
        cx0, cx1 = 96, 1824
        cy0 = 90 if hide_hdr else 160
        cy1 = 896
    cw = cx1 - cx0

    if is_custom_u and page in ("P01", "P02", "P03", "P04"):
        draw_u_custom_pages(ep_dir, frame, page, t, beat, beats_by_id, b_prog, is_16x9, cx0, cx1, cy0, cy1)
        return frame

    if page == "P01":
        if is_giant_p01:
            draw_p01_giant_macro_hook(ep_dir, frame, spec["p01_giant"], t, beat, b_prog, is_16x9, cx0, cx1, cy0, cy1)
            return frame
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
            d.rounded_rectangle((cx0 + 24, cy0 + 248, cx0 + cw // 2 - 10, cy0 + 322), radius=11, fill=(*pl_col, 42), outline=pl_col, width=2)
            draw_text_fit(d, (cx0 + 36, cy0 + 266), pl_txt, cw // 2 - 60, base_size=30, bold=True, fill=pl_col, align_center=True)
            d.rounded_rectangle((cx0 + cw // 2 + 10, cy0 + 248, cx1 - 24, cy0 + 322), radius=11, fill=(*pr_col, 42), outline=pr_col, width=2)
            draw_text_fit(d, (cx0 + cw // 2 + 22, cy0 + 266), pr_txt, cw // 2 - 60, base_size=30, bold=True, fill=pr_col, align_center=True)

            low_y0 = cy0 + 366
            if bid == "B01":
                draw_tier_or_bar_board(ep_dir, frame, (cx0, low_y0, cx1, cy1), bd["photo"], bd["title"], bd["rows"], b_prog, t)
            else:
                d.rounded_rectangle((cx0, low_y0, cx1, cy1), radius=20, fill=CARD_BG, outline=GOLD, width=2)
                draw_text_fit(d, (cx0 + 24, low_y0 + 18), b2["title"], cw - 48, base_size=28, bold=True, fill=GOLD)
                draw_photo_monitor(ep_dir, frame, (cx0 + 20, low_y0 + 68, cx0 + 440, cy1 - 92), b2["photo"], b2["badge"], b2["cap"], b_prog, t, GOLD)
                rx0 = cx0 + 456
                avail_c = (cy1 - 92) - (low_y0 + 68)
                ch_c = (avail_c - 28) // 3
                for idx_c, (ct, csub, col_c) in enumerate(b2["cards"]):
                    by = low_y0 + 68 + idx_c * (ch_c + 14)
                    d.rounded_rectangle((rx0, by, cx1 - 20, by + ch_c), radius=13, fill=(24, 32, 52, 240), outline=col_c, width=2)
                    draw_text_fit(d, (rx0 + 16, by + 18), ct, cx1 - 36 - rx0, base_size=25, bold=True, fill=col_c)
                    draw_text_fit(d, (rx0 + 16, by + ch_c // 2 + 10), csub, cx1 - 36 - rx0, base_size=20, bold=True, fill=WHITE)
                d.rounded_rectangle((cx0 + 20, cy1 - 74, cx1 - 20, cy1 - 16), radius=11, fill=(46, 28, 8, 242), outline=GOLD, width=2)
                draw_text_fit(d, (cx0 + 32, cy1 - 58), b2["banner"], cw - 64, base_size=22, bold=True, fill=GOLD_SOFT, align_center=True)
        else:
            mid = (cx0 + cx1) // 2
            d.rounded_rectangle((cx0, cy0, mid - 14, cy1), radius=20, fill=CARD_BG_ALT, outline=GOLD, width=3)
            draw_text_fit(d, (cx0 + 26, cy0 + 24), hm["headline"], (mid - 14 - cx0) - 52, base_size=32, bold=True, fill=GOLD)
            d.rounded_rectangle((cx0 + 24, cy0 + 92, mid - 38, cy0 + 236), radius=14, fill=(38, 16, 22, 242), outline=RED, width=2)
            draw_text_fit(d, (cx0 + 36, cy0 + 112), hm["formula"], (mid - 38) - (cx0 + 36) - 12, base_size=29, bold=True, fill=WHITE, align_center=True)
            draw_text_fit(d, (cx0 + 36, cy0 + 178), hm["sub"], (mid - 38) - (cx0 + 36) - 12, base_size=20, bold=True, fill=GOLD_SOFT, align_center=True)
            draw_photo_monitor(ep_dir, frame, (cx0 + 24, cy0 + 254, mid - 38, cy1 - 20), b2["photo"], b2["badge"], b2["cap"], b_prog, t, GOLD)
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
            draw_bento_card(ep_dir, frame, (cx0, cy0, cx1, cy0 + h_half), *c1[:7], b_prog, t, accent=c1[7], zoom_out=False)
            if show_2:
                p2 = ease_out((t - beats_by_id[second_beat]["start_s"]) / 0.28)
                y_off = int((1.0 - p2) * 24)
                draw_bento_card(ep_dir, frame, (cx0, cy0 + h_half + 24 + y_off, cx1, cy1 + y_off), *c2[:7], b_prog, t, accent=c2[7], zoom_out=True)
        else:
            mid = (cx0 + cx1) // 2
            draw_bento_card(ep_dir, frame, (cx0, cy0, mid - 14, cy1), *c1[:7], b_prog, t, accent=c1[7], zoom_out=False)
            if show_2:
                draw_bento_card(ep_dir, frame, (mid + 14, cy0, cx1, cy1), *c2[:7], b_prog, t, accent=c2[7], zoom_out=True)

    elif page == "P03":
        draw_animated_p03_closed_loop(ep_dir, frame, spec["p03"], t, beat, beats_by_id, is_16x9, cx0, cx1, cy0, cy1)

    elif page == "P06":
        # ALL 4 PERSONAL SUGGESTIONS ON ONE SINGLE PAGE (2x2 Magazine Photo-Bento Grid!)
        b11 = beats_by_id["B11"]
        b12 = beats_by_id["B12"]
        triggers = [
            b11["start_s"] - 0.10,
            b11["start_s"] + b11["duration_s"] * 0.48,
            b12["start_s"] - 0.05,
            b12["start_s"] + b12["duration_s"] * 0.48,
        ]
        opps = spec["p06"]
        if not is_16x9:
            gap_x, gap_y = 20, 22
            gw = (cw - gap_x) // 2
            gh = (cy1 - cy0 - gap_y) // 2
            for idx_i, (pl, hl, met, ph_n, mb, ac) in enumerate(opps):
                if t < triggers[idx_i]:
                    continue
                pop = ease_out((t - triggers[idx_i]) / 0.26)
                y_off = int((1.0 - pop) * 20)
                gx = cx0 + (idx_i % 2) * (gw + gap_x)
                gy = cy0 + (idx_i // 2) * (gh + gap_y) + y_off
                draw_p06_magazine_card_9x16(
                    ep_dir, frame, (gx, gy, gx + gw, gy + gh),
                    pl, hl, met, ph_n, mb, ac, b_prog, t, zoom_out=(idx_i % 2 == 1),
                )
        else:
            gap_x, gap_y = 24, 20
            gw = (cw - gap_x) // 2
            gh = (cy1 - cy0 - gap_y) // 2
            for idx_i, (pl, hl, met, ph_n, mb, ac) in enumerate(opps):
                if t < triggers[idx_i]:
                    continue
                gx = cx0 + (idx_i % 2) * (gw + gap_x)
                gy = cy0 + (idx_i // 2) * (gh + gap_y)
                short_met = met.replace("核心动作：", "")
                draw_bento_card(
                    ep_dir, frame, (gx, gy, gx + gw, gy + gh),
                    pl, hl, short_met, mb, ph_n, mb, "", b_prog, t, accent=ac, zoom_out=(idx_i % 2 == 1),
                )

    elif page == "P07":
        # DEDICATED FULL-PAGE COLLECTOR'S EDITION BLACK-GOLD SHARE POSTER!
        draw_exquisite_share_poster(frame, (cx0, cy0, cx1, cy1), spec["p07_poster"], is_16x9, b_prog, t)

    elif page == "P08":
        p8 = spec["p08"]
        d.rounded_rectangle((cx0, cy0 + 16, cx1, cy1 - 16), radius=24, fill=CARD_BG_ALT, outline=GOLD, width=3)
        if not is_16x9:
            draw_photo_monitor(ep_dir, frame, (cx0 + 28, cy0 + 44, cx1 - 28, cy0 + 568), p8["photo"], p8["badge"], p8["cap"], b_prog, t, GOLD)
            div_y = cy0 + 622
            d.line([(cx0 + 80, div_y), (cx0 + 275, div_y)], fill=(255, 180, 42, 130), width=2)
            draw_text_fit(d, (cx0 + 285, div_y - 14), "★ 老雷守财金句 ★", cw - 570, base_size=22, bold=True, fill=GOLD_SOFT, align_center=True)
            d.line([(cx1 - 275, div_y), (cx1 - 80, div_y)], fill=(255, 180, 42, 130), width=2)

            qy = cy0 + 676
            for li, ln in enumerate(p8["maxim"]):
                draw_text_fit(d, (cx0 + 36, qy + li * 74), ln, cw - 72, base_size=40, bold=True, fill=GOLD if li == 1 else WHITE, align_center=True)

            by0 = cy1 - 236
            d.rounded_rectangle((cx0 + 32, by0, cx1 - 32, cy1 - 52), radius=18, fill=(52, 24, 10, 248), outline=GOLD, width=3)
            draw_text_fit(d, (cx0 + 48, by0 + 28), p8["cta1"], cw - 96, base_size=33, bold=True, fill=GOLD_BRIGHT, align_center=True)
            draw_text_fit(d, (cx0 + 48, by0 + 98), p8["cta2"], cw - 96, base_size=24, bold=True, fill=WHITE, align_center=True)
        else:
            draw_photo_monitor(ep_dir, frame, (cx0 + 32, cy0 + 38, cx1 - 32, cy0 + 392), p8["photo"], p8["badge"], p8["cap"], b_prog, t, GOLD)
            qy = cy0 + 422
            for li, ln in enumerate(p8["maxim"]):
                draw_text_fit(d, (cx0 + 48, qy + li * 60), ln, cw - 96, base_size=36, bold=True, fill=GOLD if li == 1 else WHITE, align_center=True)
            by0 = cy1 - 158
            d.rounded_rectangle((cx0 + 32, by0, cx1 - 32, cy1 - 38), radius=16, fill=(52, 24, 10, 248), outline=GOLD, width=3)
            draw_text_fit(d, (cx0 + 48, by0 + 18), p8["cta1"], cw - 96, base_size=30, bold=True, fill=GOLD_BRIGHT, align_center=True)
            draw_text_fit(d, (cx0 + 48, by0 + 66), p8["cta2"], cw - 96, base_size=22, bold=True, fill=WHITE, align_center=True)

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

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(out_mp4),
            "-vf", "scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)'",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "25", "-maxrate", "450k", "-bufsize", "1300k",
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
