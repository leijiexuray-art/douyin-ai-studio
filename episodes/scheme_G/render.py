#!/usr/bin/env python3
"""EP03 (Scheme G) Dual-Aspect (9:16 Douyin + 16:9 Bilibili) Cloud Renderer.

Topic: 《买显卡的钱竟是刷华尔街高利贷？央行罕见点名「AI影子银行」4万亿表外暗账！》
Timeline: episodes/scheme_G/audio_timeline_v3.json (192.652s, 17 beats, emo1_lively cloned voice)

Enforces VIDEO_PRODUCTION_RULES.md (Rules 1-17):
  1. Zero 'AI辅助制作' or corner watermark anywhere in frame.
  2. 9 bespoke photorealistic/documentary backgrounds (P01..P09) + embedded real-world news photos
     (PBOC HQ, IMF HQ, Blackstone 345 Park Ave HQ, NVIDIA H100 GPU, Wall Street, Green Power Grid).
  3. Frame 0 (0.000s) immediately renders full background + '老雷拆暗账 · EP03' stamp + Giant Text Hammer
     ('显卡拿去抵高利贷？ / 央行罕见点名警告').
  4. Strictly progressive beat-synced rendering (zero premature spoilers):
     - P02: PBOC-IMF High-Level Seminar primary clipping (B03) -> Cross-border spillover alert (B04)
     - P03: Regulated banks vs Private Credit (B05) -> CoreWeave $4.5B SPV GPU-backed debt (B06)
     - P04: Clockwise 4-node glowing topology 'AI影子银行闭环' (#01->#02->#03->#04->#01 across B07..B10)
     - P06: B13 lights ONLY top natural transition bridge banner; B14 progressively lights dual red risk cards
     - P08: High-contrast dark-gold '一图流 3 条避坑铁律收藏卡'
     - P09: Closing maxim freeze card ONLY — strictly ZERO '下期预告' anywhere in frame or text!
  5. Dual aspect ratios from one timeline (192.652s ± 0.05s, 60fps, H.264 High yuv420p, silent -an):
     - 9:16 (1080x1920): SAFE_X = 80..948, SUB_Y = 1422..1534 (assert max_alpha=0 for x<80, x>948, y>1534)
     - 16:9 (1920x1080): Native widescreen dual-column/centered layout, SAFE_X = 96..1824, SUB_Y = 910..1016
       (assert max_alpha=0 for x<96, x>1824, y>1016)
  6. Splits outputs into <= 6,291,456 byte chunks + scheme_G_manifest.json + 5x5 QA contact sheets.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import math
import multiprocessing as mp
import os
import subprocess
import time
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 60
CHUNK_MAX_BYTES = 6_291_456

WORK_DIR = Path("/working_dir/c_887c22ddb65bc771")
REPO_DIR = WORK_DIR / "repo"
EP_DIR = REPO_DIR / "episodes/scheme_G"
INTER_DIR = WORK_DIR / "artifacts/file_generation/ttl=63d/intermediate"
ASSETS_DIR = INTER_DIR / "assets"
OUT_DIR = WORK_DIR / "artifacts/file_generation/ttl=63d/output"


def load_cjk_font(size: int, bold: bool = True, serif: bool = False) -> ImageFont.FreeTypeFont:
    if serif:
        candidates = [
            ("/usr/share/fonts/opentype/noto/NotoSerifCJK-Bold.ttc", 2),
            ("/System/Library/Fonts/Supplemental/Songti.ttc", 0),
        ]
    elif bold:
        candidates = [
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", 2),
            ("/System/Library/Fonts/STHeiti Medium.ttc", 0),
        ]
    else:
        candidates = [
            ("/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc", 2),
            ("/System/Library/Fonts/STHeiti Light.ttc", 0),
        ]
    for path, idx in candidates:
        if os.path.exists(path):
            try:
                return ImageFont.truetype(path, size=size, index=idx)
            except Exception:
                try:
                    return ImageFont.truetype(path, size=size)
                except Exception:
                    continue
    return ImageFont.load_default()


FONTS = {
    "stamp": load_cjk_font(23, bold=True),
    "page_tag": load_cjk_font(21, bold=True),
    "h1": load_cjk_font(42, bold=True),
    "h1_sm": load_cjk_font(38, bold=True),
    "kicker": load_cjk_font(23, bold=False),
    "hammer": load_cjk_font(70, bold=True),
    "hammer_wide": load_cjk_font(68, bold=True),
    "big_num": load_cjk_font(56, bold=True),
    "med_num": load_cjk_font(44, bold=True),
    "card_title": load_cjk_font(32, bold=True),
    "card_title_sm": load_cjk_font(29, bold=True),
    "body_b": load_cjk_font(27, bold=True),
    "body": load_cjk_font(25, bold=False),
    "small_b": load_cjk_font(22, bold=True),
    "small": load_cjk_font(22, bold=False),
    "tiny": load_cjk_font(19, bold=False),
    "sub_9x16": load_cjk_font(28, bold=True),
    "sub_16x9": load_cjk_font(30, bold=True),
    "quote_9x16": load_cjk_font(40, bold=True, serif=True),
    "quote_16x9": load_cjk_font(42, bold=True, serif=True),
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    raw_tokens, buf = [], ""
    for ch in text:
        if ch.isascii() and (ch.isalnum() or ch in ".-+%$/:_~><"):
            buf += ch
        else:
            if buf:
                raw_tokens.append(buf)
                buf = ""
            raw_tokens.append(ch)
    if buf:
        raw_tokens.append(buf)

    no_lead_punct = set("，。！？、；：）》”’）】!?.,:;)%")
    tokens: list[str] = []
    for tok in raw_tokens:
        if tokens and tok in no_lead_punct:
            tokens[-1] += tok
        else:
            tokens.append(tok)

    lines, line_toks, cur_toks = [], [], []
    for tok in tokens:
        cand = "".join(cur_toks) + tok
        if not cur_toks or draw.textlength(cand, font=font) <= max_w:
            cur_toks.append(tok)
        else:
            lines.append("".join(cur_toks))
            line_toks.append(cur_toks)
            cur_toks = [tok]
    if cur_toks:
        lines.append("".join(cur_toks))
        line_toks.append(cur_toks)

    if len(lines) == 2 and len(lines[1]) <= 5 and len(tokens) >= 4:
        total_w = sum(draw.textlength(t, font=font) for t in tokens)
        acc_w = 0.0
        best_k = None
        best_diff = 1e9
        for k in range(1, len(tokens)):
            acc_w += draw.textlength(tokens[k - 1], font=font)
            l1_cand = "".join(tokens[:k])
            l2_cand = "".join(tokens[k:])
            w1 = draw.textlength(l1_cand, font=font)
            w2 = draw.textlength(l2_cand, font=font)
            if w1 <= max_w and w2 <= max_w:
                diff = abs(w1 - total_w / 2.0)
                if diff < best_diff:
                    best_diff = diff
                    best_k = k
        if best_k is not None:
            lines = ["".join(tokens[:best_k]), "".join(tokens[best_k:])]
    return lines


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    x: int,
    y: int,
    max_w: int,
    fill: tuple,
    line_gap: int = 10,
    center_x: int | None = None,
) -> int:
    lines = wrap_lines(draw, text, font, max_w)
    bb = font.getbbox("测Ag9")
    lh = (bb[3] - bb[1]) + line_gap
    for ln in lines:
        if center_x is not None:
            lw = draw.textlength(ln, font=font)
            draw.text((center_x - lw / 2, y), ln, font=font, fill=fill)
        else:
            draw.text((x, y), ln, font=font, fill=fill)
        y += lh
    return y


def load_cover_image(path: Path, target_w: int, target_h: int) -> Image.Image:
    if path.exists():
        im = Image.open(path).convert("RGB")
        iw, ih = im.size
        scale = max(target_w / iw, target_h / ih)
        nw, nh = int(math.ceil(iw * scale)), int(math.ceil(ih * scale))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x0 = (nw - target_w) // 2
        y0 = (nh - target_h) // 2
        return im.crop((x0, y0, x0 + target_w, y0 + target_h))
    return Image.new("RGB", (target_w, target_h), (12, 16, 26))


def prepare_ken_burns_bg(photo_name: str, bw: int, bh: int, tint: tuple[int, int, int], overlay_alpha: float = 0.74) -> Image.Image:
    base = load_cover_image(ASSETS_DIR / photo_name, bw, bh).filter(ImageFilter.GaussianBlur(radius=1.6))
    arr = np.asarray(base, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    arr = 0.68 * arr + 0.32 * np.stack([lum, lum, lum], axis=-1)
    tint_arr = np.array(tint, dtype=np.float32).reshape((1, 1, 3))
    arr = arr * (1.0 - overlay_alpha) + tint_arr * overlay_alpha
    ys = np.linspace(0.0, 1.0, bh, dtype=np.float32).reshape((bh, 1, 1))
    vig = np.where(ys < 0.16, 0.74 + 0.26 * (ys / 0.16), 1.0)
    vig = np.where(ys > 0.76, vig * (1.0 - 0.40 * ((ys - 0.76) / 0.24)), vig)
    return Image.fromarray(np.clip(arr * vig, 0, 255).astype(np.uint8), "RGB")


def paste_rounded_photo(
    canvas: Image.Image,
    photo_name: str,
    box: tuple[int, int, int, int],
    radius: int = 14,
    border_color: tuple = (245, 188, 66, 210),
) -> None:
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    cropped = load_cover_image(ASSETS_DIR / photo_name, pw, ph).convert("RGBA")
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([(0, 0), (pw - 1, ph - 1)], radius=radius, fill=255)
    canvas.paste(cropped, (x0, y0), mask)
    ImageDraw.Draw(canvas).rounded_rectangle([(x0, y0), (x1, y1)], radius=radius, outline=border_color, width=2)


def eval_quad_bezier(p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float], t: float) -> tuple[float, float]:
    u = 1.0 - t
    return (
        u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1],
    )


def draw_glowing_arc(
    draw: ImageDraw.ImageDraw,
    p0: tuple[float, float],
    ctrl: tuple[float, float],
    p2: tuple[float, float],
    progress: float,
    color: tuple[int, int, int],
) -> None:
    if progress <= 0.01:
        return
    steps = max(3, int(48 * min(1.0, progress)))
    pts = [eval_quad_bezier(p0, ctrl, p2, i / 48.0) for i in range(steps + 1)]
    if len(pts) >= 2:
        draw.line(pts, fill=color + (78,), width=12, joint="curve")
        draw.line(pts, fill=color + (245,), width=5, joint="curve")
        tx, ty = pts[-1]
        px, py = pts[-2]
        ang = math.atan2(ty - py, tx - px)
        ah = 16
        draw.polygon(
            [
                (tx, ty),
                (tx - ah * math.cos(ang - 0.5), ty - ah * math.sin(ang - 0.5)),
                (tx - ah * math.cos(ang + 0.5), ty - ah * math.sin(ang + 0.5)),
            ],
            fill=color + (255,),
        )


def make_pulse_sprite(color: tuple[int, int, int]) -> tuple[Image.Image, Image.Image]:
    im = Image.new("RGBA", (26, 26), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([(1, 1), (25, 25)], fill=color + (125,))
    d.ellipse([(7, 7), (19, 19)], fill=(255, 255, 255, 255))
    return im.convert("RGB"), im.getchannel("A")


class CroppedLayer:
    """Stores an RGBA layer cropped tightly to its non-zero alpha bounding box for fast C-level pasting."""
    __slots__ = ("rgb", "a", "x", "y", "empty", "full_alpha")

    def __init__(self, rgba: Image.Image, keep_alpha: bool = False):
        a = rgba.getchannel("A")
        self.full_alpha = a if keep_alpha else None
        bbox = a.getbbox()
        if bbox is None:
            self.empty = True
            self.rgb = None
            self.a = None
            self.x = 0
            self.y = 0
        else:
            self.empty = False
            self.x, self.y = bbox[0], bbox[1]
            self.rgb = rgba.crop(bbox).convert("RGB")
            self.a = a.crop(bbox)

    def paste_onto(self, frame: Image.Image) -> None:
        if not self.empty:
            frame.paste(self.rgb, (self.x, self.y), self.a)


# ==============================================================================
# ASPECT-SPECIFIC SCENE BUILDER (9:16 VERTICAL vs 16:9 BILIBILI WIDESCREEN)
# ==============================================================================

class DualAspectBuilder:
    def __init__(self, mode: str):
        assert mode in ("9x16", "16x9")
        self.mode = mode
        if mode == "9x16":
            self.W, self.H = 1080, 1920
            self.BW, self.BH = 1148, 2040
            self.SAFE_L, self.SAFE_R = 80, 948
            self.SUB_TOP, self.SUB_BOT = 1422, 1534
        else:
            self.W, self.H = 1920, 1080
            self.BW, self.BH = 2040, 1148
            self.SAFE_L, self.SAFE_R = 96, 1824
            self.SUB_TOP, self.SUB_BOT = 910, 1016
        self.SAFE_W = self.SAFE_R - self.SAFE_L
        self.SAFE_CX = self.SAFE_L + self.SAFE_W // 2

    def new_rgba(self) -> Image.Image:
        return Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))

    def audit_alpha(self, name: str, rgba: Image.Image) -> None:
        a_arr = np.asarray(rgba.getchannel("A"))
        left_leak = int(np.max(a_arr[:, :self.SAFE_L]))
        right_leak = int(np.max(a_arr[:, self.SAFE_R + 1:]))
        bottom_leak = int(np.max(a_arr[self.SUB_BOT + 1:, :]))
        if left_leak != 0 or right_leak != 0 or bottom_leak != 0:
            raise AssertionError(
                f"[{self.mode}] Alpha margin leak in {name}: "
                f"left(<{self.SAFE_L})={left_leak}, right(>{self.SAFE_R})={right_leak}, bottom(>{self.SUB_BOT})={bottom_leak}"
            )

    def draw_header(self, draw: ImageDraw.ImageDraw, page_num: int, title: str, subtitle: str, accent: tuple[int, int, int]) -> None:
        L, R = self.SAFE_L, self.SAFE_R
        stamp = "老雷拆暗账 · EP03"
        f_st = FONTS["stamp"]
        sw = int(draw.textlength(stamp, font=f_st)) + 44
        top_y = 44 if self.mode == "9x16" else 34
        draw.rounded_rectangle([(L, top_y), (L + sw, top_y + 44)], radius=10, fill=(16, 22, 34, 238), outline=accent + (235,), width=2)
        draw.ellipse([(L + 14, top_y + 16), (L + 26, top_y + 28)], fill=accent + (255,))
        draw.text((L + 34, top_y + 7), stamp, font=f_st, fill=(252, 246, 236, 255))

        ptxt = f"P0{page_num} / 09"
        pw = int(draw.textlength(ptxt, font=FONTS["page_tag"])) + 28
        draw.rounded_rectangle([(R - pw, top_y + 2), (R, top_y + 42)], radius=9, fill=(18, 24, 36, 215), outline=(92, 108, 134, 170), width=1)
        draw.text((R - pw + 14, top_y + 8), ptxt, font=FONTS["page_tag"], fill=(190, 204, 226, 242))

        if self.mode == "9x16":
            if title:
                f_h = FONTS["h1"] if draw.textlength(title, font=FONTS["h1"]) <= self.SAFE_W else FONTS["h1_sm"]
                draw.text((L, 106), title, font=f_h, fill=(248, 250, 255, 255))
            if subtitle:
                draw.text((L, 164), subtitle, font=FONTS["kicker"], fill=(198, 210, 230, 228))
                draw.line([(L, 202), (R, 202)], fill=accent + (140,), width=2)
        else:
            if title:
                draw.text((L, 90), title, font=FONTS["h1"], fill=(248, 250, 255, 255))
            if subtitle:
                kw = draw.textlength(subtitle, font=FONTS["kicker"])
                draw.text((R - kw, 102), subtitle, font=FONTS["kicker"], fill=(198, 210, 230, 228))
            if title or subtitle:
                draw.line([(L, 148), (R, 148)], fill=accent + (140,), width=2)

    def make_subtitle(self, text: str, accent: tuple[int, int, int]) -> Image.Image:
        im = self.new_rgba()
        draw = ImageDraw.Draw(im)
        f_sub = FONTS["sub_9x16"] if self.mode == "9x16" else FONTS["sub_16x9"]
        max_tw = self.SAFE_W - 56
        lines = wrap_lines(draw, text, f_sub, max_tw)
        band_h = self.SUB_BOT - self.SUB_TOP
        if len(lines) == 1:
            tw = int(draw.textlength(lines[0], font=f_sub))
            pw = min(self.SAFE_W, max(420, tw + 64))
            ph = 74 if self.mode == "9x16" else 72
            px = self.SAFE_CX - pw // 2
            py = self.SUB_TOP + (band_h - ph) // 2
            draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=16, fill=(10, 14, 22, 240), outline=accent + (220,), width=2)
            draw.rounded_rectangle([(px, py + 12), (px + 8, py + ph - 12)], radius=4, fill=accent + (255,))
            draw.text((self.SAFE_CX - tw / 2 + 4, py + 18), lines[0], font=f_sub, fill=(255, 252, 244, 255))
        else:
            pw = min(self.SAFE_W, 1360) if self.mode == "16x9" else self.SAFE_W
            ph = min(band_h - 4, 104)
            px = self.SAFE_CX - pw // 2
            py = self.SUB_TOP + 2
            draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=16, fill=(10, 14, 22, 242), outline=accent + (220,), width=2)
            draw.rounded_rectangle([(px, py + 12), (px + 8, py + ph - 12)], radius=4, fill=accent + (255,))
            for idx, ln in enumerate(lines[:2]):
                tw = draw.textlength(ln, font=f_sub)
                draw.text((self.SAFE_CX - tw / 2 + 4, py + 12 + idx * 41), ln, font=f_sub, fill=(255, 252, 244, 255))
        self.audit_alpha(f"subtitle:{text[:12]}", im)
        return im

    def build_backgrounds(self) -> dict[str, Image.Image]:
        p03_photo = "g_wall_street_night.jpg" if self.mode == "9x16" else "g_wall_street_wide.jpg"
        specs = {
            "P01": ("g_bg_p01.jpg", (10, 14, 24), 0.70),
            "P02": ("g_bg_p02.jpg", (12, 16, 26), 0.75),
            "P03": (p03_photo, (11, 15, 25), 0.75),
            "P04": ("g_bg_p04.jpg", (9, 14, 24), 0.76),
            "P05": ("pboc_hq.jpg", (11, 16, 26), 0.77),
            "P06": ("g_bg_p06.jpg", (22, 10, 14), 0.76),
            "P07": ("g_bg_p07.jpg", (10, 20, 18), 0.74),
            "P08": ("datacenter.jpg", (10, 13, 20), 0.84),
            "P09": ("g_bg_p09.jpg", (10, 16, 26), 0.64),
        }
        return {pid: prepare_ken_burns_bg(fn, self.BW, self.BH, tint, oa) for pid, (fn, tint, oa) in specs.items()}

    # ---------------- P01 ----------------
    def build_p01(self) -> tuple[Image.Image, Image.Image]:
        gold, red, cyan = (248, 190, 62), (240, 72, 76), (72, 202, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 1, "", "", gold)

        if self.mode == "9x16":
            tag = "2026.12 金融稳定紧急拆解 · 4 万亿美元表外暗账"
            tw = int(d1.textlength(tag, font=FONTS["body_b"])) + 44
            d1.rounded_rectangle([(CX - tw // 2, 224), (CX + tw // 2, 280)], radius=12, fill=(58, 18, 22, 232), outline=red + (235,), width=2)
            d1.text((CX - (tw - 44) / 2, 236), tag, font=FONTS["body_b"], fill=(255, 210, 204, 255))

            d1.rounded_rectangle([(L, 312), (R, 746)], radius=24, fill=(11, 16, 26, 234), outline=gold + (240,), width=3)
            d1.rectangle([(L, 344), (L + 12, 714)], fill=red + (255,))
            h1, h2 = "显卡拿去抵高利贷？", "央行罕见点名警告"
            d1.text((CX - d1.textlength(h1, font=FONTS["hammer"]) / 2, 366), h1, font=FONTS["hammer"], fill=gold + (255,))
            d1.line([(L + 52, 498), (R - 52, 498)], fill=(95, 110, 140, 165), width=2)
            d1.text((CX - d1.textlength(h2, font=FONTS["hammer"]) / 2, 530), h2, font=FONTS["hammer"], fill=(255, 255, 255, 255))
            sub = "买显卡建机房的钱，竟是绕开银行监管借来的华尔街高息私募债"
            d1.text((CX - d1.textlength(sub, font=FONTS["small"]) / 2, 668), sub, font=FONTS["small"], fill=(198, 212, 232, 242))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 788), (R, 1372)], radius=22, fill=(13, 20, 32, 240), outline=cyan + (225,), width=2)
            mid_gap = 14
            pw = (W_S - 52 - mid_gap) // 2
            paste_rounded_photo(l2, "pboc_hq.jpg", (L + 26, 814, L + 26 + pw, 1068), radius=14, border_color=gold + (210,))
            paste_rounded_photo(l2, "g_imf_hq.jpg", (L + 26 + pw + mid_gap, 814, R - 26, 1068), radius=14, border_color=cyan + (210,))
            d2.rounded_rectangle([(L + 40, 828), (L + 266, 868)], radius=8, fill=(12, 16, 24, 228), outline=gold + (220,), width=1)
            d2.text((L + 54, 835), "中国人民银行总行", font=FONTS["tiny"], fill=gold + (255,))
            rx0 = L + 26 + pw + mid_gap
            d2.rounded_rectangle([(rx0 + 14, 828), (rx0 + 236, 868)], radius=8, fill=(12, 16, 24, 228), outline=cyan + (220,), width=1)
            d2.text((rx0 + 28, 835), "IMF 国际货币基金组织", font=FONTS["tiny"], fill=cyan + (255,))

            d2.text((L + 30, 1094), "2026年12月 央行 × IMF 上海高级别会议罕见发声", font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
            d2.rounded_rectangle([(L + 30, 1158), (CX - 10, 1340)], radius=14, fill=(44, 18, 24, 242), outline=red + (200,), width=2)
            d2.text((L + 50, 1178), "核心风险点名", font=FONTS["small"], fill=(238, 196, 198, 240))
            d2.text((L + 50, 1222), "影子银行高息债", font=FONTS["med_num"], fill=(255, 118, 118, 255))
            d2.text((L + 50, 1292), "海外AI基建高度依赖非银信贷", font=FONTS["tiny"], fill=(230, 210, 212, 235))

            d2.rounded_rectangle([(CX + 10, 1158), (R - 30, 1340)], radius=14, fill=(22, 32, 50, 242), outline=gold + (200,), width=2)
            d2.text((CX + 30, 1178), "表外隐性债务承诺", font=FONTS["small"], fill=(195, 210, 232, 240))
            d2.text((CX + 30, 1222), "4 万亿美元级", font=FONTS["med_num"], fill=gold + (255,))
            d2.text((CX + 30, 1292), "巨头变身类金融企业跨境外溢", font=FONTS["tiny"], fill=(220, 228, 240, 235))
        else:
            # Widescreen 16:9 native layout
            tag = "2026.12 金融稳定紧急拆解 · 海外 AI 算力狂潮背后的 4 万亿美元表外暗账"
            tw = int(d1.textlength(tag, font=FONTS["body_b"])) + 52
            d1.rounded_rectangle([(CX - tw // 2, 112), (CX + tw // 2, 164)], radius=12, fill=(58, 18, 22, 232), outline=red + (235,), width=2)
            d1.text((CX - (tw - 52) / 2, 123), tag, font=FONTS["body_b"], fill=(255, 210, 204, 255))

            hx0, hx1 = CX - 680, CX + 680
            d1.rounded_rectangle([(hx0, 188), (hx1, 540)], radius=24, fill=(11, 16, 26, 236), outline=gold + (240,), width=3)
            d1.rectangle([(hx0, 218), (hx0 + 12, 510)], fill=red + (255,))
            h1, h2 = "显卡拿去抵高利贷？", "央行罕见点名警告"
            d1.text((CX - d1.textlength(h1, font=FONTS["hammer_wide"]) / 2, 226), h1, font=FONTS["hammer_wide"], fill=gold + (255,))
            d1.line([(hx0 + 90, 342), (hx1 - 90, 342)], fill=(95, 110, 140, 165), width=2)
            d1.text((CX - d1.textlength(h2, font=FONTS["hammer_wide"]) / 2, 366), h2, font=FONTS["hammer_wide"], fill=(255, 255, 255, 255))
            sub = "买显卡建机房的钱，竟是绕开商业银行监管、拿 3 年折旧显卡抵押借来的华尔街私募高息债"
            d1.text((CX - d1.textlength(sub, font=FONTS["small"]) / 2, 480), sub, font=FONTS["small"], fill=(198, 212, 232, 242))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 566), (R, 880)], radius=22, fill=(13, 20, 32, 242), outline=cyan + (225,), width=2)
            paste_rounded_photo(l2, "pboc_hq.jpg", (L + 24, 590, L + 340, 856), radius=14, border_color=gold + (210,))
            paste_rounded_photo(l2, "g_imf_hq.jpg", (L + 356, 590, L + 672, 856), radius=14, border_color=cyan + (210,))
            d2.rounded_rectangle([(L + 36, 602), (L + 230, 638)], radius=7, fill=(12, 16, 24, 230), outline=gold + (220,), width=1)
            d2.text((L + 48, 608), "中国人民银行", font=FONTS["tiny"], fill=gold + (255,))
            d2.rounded_rectangle([(L + 368, 602), (L + 564, 638)], radius=7, fill=(12, 16, 24, 230), outline=cyan + (220,), width=1)
            d2.text((L + 380, 608), "IMF 国际货币基金", font=FONTS["tiny"], fill=cyan + (255,))

            rx = L + 704
            d2.text((rx, 592), "2026年12月 央行 × IMF 上海高级别会议罕见警示", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            d2.text((rx, 640), "潘功胜行长与格奥尔基耶娃总裁共同聚焦 AI 对金融稳定的深层冲击", font=FONTS["small"], fill=(195, 210, 232, 240))

            bw = (R - 28 - rx - 20) // 2
            d2.rounded_rectangle([(rx, 692), (rx + bw, 854)], radius=14, fill=(44, 18, 24, 242), outline=red + (205,), width=2)
            d2.text((rx + 22, 710), "核心风险点名：高度依赖影子银行", font=FONTS["small"], fill=(242, 198, 200, 245))
            d2.text((rx + 22, 754), "高息私募信贷狂飙", font=FONTS["med_num"], fill=(255, 118, 118, 255))

            bx2 = rx + bw + 20
            d2.rounded_rectangle([(bx2, 692), (R - 28, 854)], radius=14, fill=(22, 32, 50, 242), outline=gold + (205,), width=2)
            d2.text((bx2 + 22, 710), "表外租赁与担保暗账规模", font=FONTS["small"], fill=(198, 212, 234, 245))
            d2.text((bx2 + 22, 754), "4 万亿美元级暗雷", font=FONTS["med_num"], fill=gold + (255,))

        self.audit_alpha("P01_1", l1)
        self.audit_alpha("P01_2", l2)
        return l1, l2

    # ---------------- P02 ----------------
    def build_p02(self) -> tuple[Image.Image, Image.Image]:
        cyan, gold, red = (72, 198, 255), (248, 190, 62), (242, 76, 84)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 2, "一手实证：央行 × IMF 会议三大警示", "2026年12月3日 上海“人工智能、货币政策和金融稳定”高级别会议", cyan)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 228), (R, 882)], radius=20, fill=(244, 239, 228, 246), outline=gold + (240,), width=3)
            d1.rounded_rectangle([(L, 228), (R, 286)], radius=18, fill=(24, 32, 46, 255))
            d1.rectangle([(L, 266), (R, 286)], fill=(24, 32, 46, 255))
            d1.text((L + 26, 242), "官方会议实录切片｜中国人民银行 × 国际货币基金组织（IMF 上海中心）", font=FONTS["small_b"], fill=gold + (255,))
            d1.text((L + 28, 306), "《“人工智能、货币政策和金融稳定”高级别会议", font=FONTS["card_title"], fill=(18, 22, 30, 255))
            d1.text((L + 28, 352), "  开幕致辞核心风险判词》", font=FONTS["card_title"], fill=(18, 22, 30, 255))
            d1.line([(L + 28, 406), (R - 28, 406)], fill=(178, 170, 154, 255), width=2)

            d1.rounded_rectangle([(L + 28, 428), (R - 28, 628)], radius=14, fill=(255, 228, 132, 238), outline=(214, 142, 20, 255), width=2)
            d1.text((L + 46, 446), "一手警示 ①：AI 投资高度依赖高风险借贷与影子银行", font=FONTS["body_b"], fill=(22, 20, 16, 255))
            draw_wrapped(d1, "部分国家巨额算力基建绕开传统银行审慎监管，依赖私募信贷（Private Credit）与表外非银渠道高息举债扩张。", FONTS["small"], L + 46, 498, W_S - 92, (48, 44, 36, 255), line_gap=8)

            d1.rounded_rectangle([(L + 28, 650), (R - 28, 854)], radius=14, fill=(222, 240, 255, 245), outline=(34, 114, 196, 255), width=2)
            d1.text((L + 46, 668), "一手警示 ②：科技巨头正演变为「类金融企业」", font=FONTS["body_b"], fill=(14, 34, 62, 255))
            draw_wrapped(d1, "大型 AI 企业债务融资规模快速膨胀，同时向下游初创与算力租赁商提供融资、股权捆绑与租约担保，风险高度内循环。", FONTS["small"], L + 46, 720, W_S - 92, (36, 56, 82, 255), line_gap=8)

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 912), (R, 1378)], radius=22, fill=(36, 14, 20, 244), outline=red + (240,), width=3)
            d2.rounded_rectangle([(L + 28, 940), (L + 332, 988)], radius=10, fill=red + (245,))
            d2.text((L + 46, 950), "核心预警 ③ · 跨境外溢警报", font=FONTS["small_b"], fill=(255, 255, 255, 255))
            d2.text((L + 28, 1014), "游离监管的高杠杆暗流一旦断裂，极易跨境引爆", font=FONTS["card_title_sm"], fill=(255, 224, 224, 255))
            draw_wrapped(d2, "• 全球 AI 硬件供应链、算力资本开支与跨国金融市场呈现「高关联性 + 高波动性」。", FONTS["body"], L + 30, 1076, W_S - 60, (242, 224, 226, 248), line_gap=10)
            draw_wrapped(d2, "• 一旦海外影子银行出现集中违约，流动性冲击将顺着跨国基金与资本市场迅速向全球外溢！", FONTS["body_b"], L + 30, 1188, W_S - 60, (255, 168, 168, 255), line_gap=10)
        else:
            # 16:9 True Dual-Column Widescreen: Left = Archival Clipping (B03), Right = Crimson Spillover Alert (B04)
            lx1 = L + 936
            rx0 = lx1 + 32
            d1.rounded_rectangle([(L, 174), (lx1, 880)], radius=20, fill=(244, 239, 228, 246), outline=gold + (240,), width=3)
            d1.rounded_rectangle([(L, 174), (lx1, 232)], radius=18, fill=(24, 32, 46, 255))
            d1.rectangle([(L, 212), (lx1, 232)], fill=(24, 32, 46, 255))
            d1.text((L + 26, 188), "官方会议实录切片｜2026.12.03 中国人民银行 × IMF 上海中心联合举办", font=FONTS["small_b"], fill=gold + (255,))
            d1.text((L + 28, 254), "《“人工智能、货币政策和金融稳定”高级别会议》", font=FONTS["card_title"], fill=(18, 22, 30, 255))
            d1.text((L + 28, 300), "潘功胜行长 & 格奥尔基耶娃总裁开幕致辞核心风险判词", font=FONTS["small_b"], fill=(72, 66, 56, 255))
            d1.line([(L + 28, 344), (lx1 - 28, 344)], fill=(178, 170, 154, 255), width=2)

            cw_in = (lx1 - L) - 56
            d1.rounded_rectangle([(L + 28, 368), (lx1 - 28, 598)], radius=14, fill=(255, 228, 132, 240), outline=(214, 142, 20, 255), width=2)
            d1.text((L + 48, 390), "一手警示 ①：AI 投资高度依赖高风险借贷与影子银行", font=FONTS["body_b"], fill=(22, 20, 16, 255))
            draw_wrapped(d1, "部分国家巨额 AI 算力投资绕开商业银行资本金监管，高度依赖私募信贷（Private Credit）与表外非银渠道高息举债扩张，风险敞口极不透明。", FONTS["body"], L + 48, 444, cw_in - 40, (44, 40, 32, 255), line_gap=10)

            d1.rounded_rectangle([(L + 28, 622), (lx1 - 28, 854)], radius=14, fill=(222, 240, 255, 246), outline=(34, 114, 196, 255), width=2)
            d1.text((L + 48, 644), "一手警示 ②：大型科技企业演变为「类金融企业」", font=FONTS["body_b"], fill=(14, 34, 62, 255))
            draw_wrapped(d1, "大型 AI 企业自身债务融资规模快速膨胀，同时又为上下游中小企业提供融资支持与算力租约背书，形成高关联度「科技+信贷」内循环。", FONTS["body"], L + 48, 698, cw_in - 40, (32, 52, 78, 255), line_gap=10)

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            rw = R - rx0
            d2.rounded_rectangle([(rx0, 174), (R, 880)], radius=22, fill=(36, 14, 20, 244), outline=red + (240,), width=3)
            paste_rounded_photo(l2, "pboc_hq.jpg", (rx0 + 24, 198, R - 24, 412), radius=14, border_color=red + (200,))
            d2.rounded_rectangle([(rx0 + 38, 212), (rx0 + 356, 256)], radius=9, fill=(24, 10, 14, 232), outline=red + (235,), width=2)
            d2.text((rx0 + 54, 220), "核心预警 ③ · 跨境外溢警报", font=FONTS["small_b"], fill=(255, 195, 195, 255))

            d2.text((rx0 + 28, 436), "高杠杆暗流一旦断裂", font=FONTS["card_title"], fill=(255, 236, 236, 255))
            d2.text((rx0 + 28, 480), "将顺跨国资本市场迅速外溢！", font=FONTS["card_title"], fill=gold + (255,))
            d2.line([(rx0 + 28, 534), (R - 28, 534)], fill=(125, 48, 58, 190), width=2)
            draw_wrapped(d2, "• 全球 AI 产业链与跨国金融市场高度关联、高波动共振。", FONTS["body"], rx0 + 28, 560, rw - 56, (242, 224, 226, 248), line_gap=10)
            draw_wrapped(d2, "• 游离在央行审慎监管之外的私募表外债一旦集中违约，极易引发跨市场流动性挤兑。", FONTS["body_b"], rx0 + 28, 666, rw - 56, (255, 172, 172, 255), line_gap=10)

        self.audit_alpha("P02_1", l1)
        self.audit_alpha("P02_2", l2)
        return l1, l2

    # ---------------- P03 ----------------
    def render_p03(self, base_hdr: Image.Image, show_c1: bool, p1: float, show_c2: bool, p2: float) -> Image.Image:
        im = base_hdr.copy()
        d = ImageDraw.Draw(im)
        amber, red, green, cyan = (248, 190, 62), (242, 82, 86), (72, 230, 152), (72, 202, 255)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        if self.mode == "9x16":
            if show_c1:
                d.rounded_rectangle([(L, 232), (R, 768)], radius=22, fill=(18, 22, 34, 240), outline=amber + (225,), width=2)
                paste_rounded_photo(im, "g_blackstone_hq.jpg", (R - 236, 256, R - 28, 486), radius=14, border_color=amber + (200,))
                d.rounded_rectangle([(L + 28, 256), (L + 390, 304)], radius=8, fill=(62, 44, 18, 240))
                d.text((L + 44, 265), "表内受限 vs 华尔街影子银行入场", font=FONTS["small_b"], fill=amber + (255,))
                d.text((L + 30, 326), "传统银行严控 → 私募信贷狂飙", font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw_wrapped(d, "• 商业银行受资本金严格监管，不敢给烧钱算力商乱放贷。", FONTS["small"], L + 30, 382, W_S - 280, (210, 220, 236, 245), line_gap=8)
                draw_wrapped(d, "• 黑石 Blackstone、Blue Owl 携养老金与保险资金冲入场！", FONTS["small_b"], L + 30, 456, W_S - 280, amber + (255,), line_gap=8)

                bar_max = W_S - 60
                bw = max(4, int(bar_max * 0.88 * min(1.0, max(0.0, p1))))
                d.rounded_rectangle([(L + 30, 546), (L + 30 + bar_max, 608)], radius=12, fill=(32, 38, 54, 225))
                if p1 > 0.01:
                    d.rounded_rectangle([(L + 30, 546), (L + 30 + bw, 608)], radius=12, fill=amber + (245,))
                if p1 > 0.35:
                    d.text((L + 48, 561), "芯片抵押私募信贷市场：正奔向 1 万亿美元规模", font=FONTS["small_b"], fill=(14, 18, 26, 255))
                d.text((L + 30, 636), "资金源头：把退休养老金、大学捐赠基金与保险资金打包放高息算力贷", font=FONTS["small"], fill=(195, 208, 228, 240))
                d.text((L + 30, 684), "典型特征：不透明、高利息、游离在央行传统资产负债表监管之外", font=FONTS["small"], fill=(248, 175, 175, 240))

            if show_c2:
                d.rounded_rectangle([(L, 802), (R, 1378)], radius=22, fill=(14, 24, 34, 244), outline=cyan + (235,), width=3)
                paste_rounded_photo(im, "g_nvidia_gpu.jpg", (R - 256, 828, R - 28, 1020), radius=14, border_color=cyan + (205,))
                d.rounded_rectangle([(L + 28, 828), (L + 412, 876)], radius=8, fill=(18, 52, 74, 245))
                d.text((L + 44, 837), "真实案例 · 算力黑马 CoreWeave", font=FONTS["small_b"], fill=cyan + (255,))
                d.text((L + 30, 898), "母公司 15% 垃圾债 → SPV 狂借", font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                d.text((L + 30, 950), "$45 亿美元", font=FONTS["big_num"], fill=green + (255,))
                d.text((L + 356, 974), "（累计债超百亿）", font=FONTS["body_b"], fill=amber + (255,))

                d.text((L + 30, 1044), "表外财技：设独立 SPV 空壳 + 押入英伟达显卡与 Meta 长期租约", font=FONTS["body"], fill=(235, 245, 252, 248))
                bar_max = W_S - 60
                bw1 = int(bar_max * 0.92)
                bw2 = max(4, int(bar_max * 0.36 * min(1.0, max(0.0, p2))))
                d.rounded_rectangle([(L + 30, 1106), (L + 30 + bw1, 1154)], radius=10, fill=(64, 24, 30, 235), outline=red + (200,), width=1)
                d.text((L + 46, 1116), "母公司直接融资：垃圾债评级 · 利息高达 > 15%", font=FONTS["small_b"], fill=(255, 195, 195, 255))

                d.rounded_rectangle([(L + 30, 1170), (L + 30 + bar_max, 1222)], radius=10, fill=(20, 38, 46, 225))
                if p2 > 0.01:
                    d.rounded_rectangle([(L + 30, 1170), (L + 30 + bw2, 1222)], radius=10, fill=green + (245,))
                if p2 > 0.35:
                    d.text((L + 30 + bw2 + 16, 1182), "套表外 SPV 后：利率降至 ~7%-9%（投资级）", font=FONTS["small_b"], fill=green + (255,))

                d.rounded_rectangle([(L + 30, 1248), (R - 30, 1348)], radius=14, fill=(24, 32, 46, 242), outline=amber + (195,), width=2)
                d.text((L + 48, 1264), "致命隐患：被拿去当「硬通货」抵押借长债的 GPU 显卡，", font=FONTS["small_b"], fill=(255, 250, 240, 255))
                d.text((L + 48, 1304), "真实技术迭代与折旧寿命只有短短 3 年！", font=FONTS["body_b"], fill=amber + (255,))
        else:
            # 16:9 Side-by-Side Dual-Column Ledger Cards
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = L + cw + 32, R
            if show_c1:
                d.rounded_rectangle([(lx0, 174), (lx1, 880)], radius=22, fill=(18, 22, 34, 242), outline=amber + (230,), width=2)
                paste_rounded_photo(im, "g_blackstone_hq.jpg", (lx1 - 230, 198, lx1 - 24, 434), radius=14, border_color=amber + (205,))
                d.rounded_rectangle([(lx0 + 26, 198), (lx0 + 400, 246)], radius=8, fill=(62, 44, 18, 242))
                d.text((lx0 + 42, 207), "表内受限 vs 华尔街私募巨头入场", font=FONTS["small_b"], fill=amber + (255,))
                d.text((lx0 + 28, 272), "传统商业银行不敢放贷", font=FONTS["card_title"], fill=(255, 255, 255, 255))
                d.text((lx0 + 28, 318), "黑石 / Blue Owl 携养老金冲入场", font=FONTS["card_title_sm"], fill=amber + (255,))
                draw_wrapped(d, "• 传统银行受巴塞尔资本充足率严控，无法向重资产亏损算力商大规模放贷。", FONTS["small"], lx0 + 28, 378, cw - 274, (214, 224, 240, 245), line_gap=8)

                bar_max = cw - 56
                bw = max(4, int(bar_max * 0.88 * min(1.0, max(0.0, p1))))
                d.rounded_rectangle([(lx0 + 28, 492), (lx0 + 28 + bar_max, 556)], radius=12, fill=(32, 38, 54, 225))
                if p1 > 0.01:
                    d.rounded_rectangle([(lx0 + 28, 492), (lx0 + 28 + bw, 556)], radius=12, fill=amber + (245,))
                if p1 > 0.35:
                    d.text((lx0 + 46, 509), "芯片抵押私募债规模：正奔向 1 万亿美元", font=FONTS["small_b"], fill=(14, 18, 26, 255))

                draw_wrapped(d, "• 资金底牌：华尔街私募信贷基金吸纳退休养老金与保险资金，绕开银行表内监管放高息算力贷。", FONTS["body"], lx0 + 28, 594, cw - 56, (232, 238, 248, 248), line_gap=10)
                draw_wrapped(d, "• 核心隐患：非银高杠杆黑盒运作，底层缺乏央行流动性兜底。", FONTS["body_b"], lx0 + 28, 722, cw - 56, (255, 176, 176, 255), line_gap=10)

            if show_c2:
                d.rounded_rectangle([(rx0, 174), (rx1, 880)], radius=22, fill=(14, 24, 34, 244), outline=cyan + (235,), width=3)
                paste_rounded_photo(im, "g_nvidia_gpu.jpg", (rx1 - 248, 198, rx1 - 24, 398), radius=14, border_color=cyan + (205,))
                d.rounded_rectangle([(rx0 + 26, 198), (rx0 + 402, 246)], radius=8, fill=(18, 52, 74, 245))
                d.text((rx0 + 42, 207), "真实案例 · 算力黑马 CoreWeave", font=FONTS["small_b"], fill=cyan + (255,))
                d.text((rx0 + 28, 270), "套表外 SPV 押显卡狂借", font=FONTS["card_title"], fill=(255, 255, 255, 255))
                d.text((rx0 + 28, 326), "$45 亿美元", font=FONTS["big_num"], fill=green + (255,))

                draw_wrapped(d, "操作拆解：设立表外 SPV 特殊目的空壳，押入 NVIDIA 显卡与 Meta 长期算力租约隔离母公司违约风险。", FONTS["body"], rx0 + 28, 424, cw - 56, (232, 244, 252, 248), line_gap=8)
                bar_max = cw - 56
                d.rounded_rectangle([(rx0 + 28, 536), (rx0 + 28 + int(bar_max * 0.92), 588)], radius=10, fill=(64, 24, 30, 238), outline=red + (200,), width=1)
                d.text((rx0 + 44, 548), "母公司主体：垃圾债评级 · 直接借钱利息 > 15%", font=FONTS["small_b"], fill=(255, 196, 196, 255))

                bw2 = max(4, int(bar_max * 0.44 * min(1.0, max(0.0, p2))))
                d.rounded_rectangle([(rx0 + 28, 606), (rx0 + 28 + bar_max, 658)], radius=10, fill=(20, 38, 46, 225))
                if p2 > 0.01:
                    d.rounded_rectangle([(rx0 + 28, 606), (rx0 + 28 + bw2, 658)], radius=10, fill=green + (245,))
                if p2 > 0.35:
                    d.text((rx0 + 28 + bw2 + 16, 618), "SPV 包装后：~7%-9% 获评投资级！", font=FONTS["small_b"], fill=green + (255,))

                d.rounded_rectangle([(rx0 + 28, 696), (rx1 - 28, 848)], radius=14, fill=(24, 32, 46, 242), outline=amber + (200,), width=2)
                draw_wrapped(d, "致命期限错配：拿技术迭代寿命仅 3 年、快速贬值的 GPU 显卡去抵押借中长期高息私募债！", FONTS["body_b"], rx0 + 46, 722, cw - 92, amber + (255,), line_gap=10)
        return im

    # ---------------- P04 ----------------
    def get_p04_arcs(self) -> list[tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[int, int, int]]]:
        gold, red, cyan, amber = (248, 190, 62), (244, 85, 95), (72, 202, 255), (255, 136, 72)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        if self.mode == "9x16":
            return [
                ((CX + 260, 342), (R - 50, 452), (CX + 292, 684), amber),
                ((CX + 292, 932), (R - 50, 1155), (CX + 260, 1272), cyan),
                ((CX - 260, 1272), (L + 52, 1155), (CX - 292, 932), red),
                ((CX - 292, 684), (L + 52, 452), (CX - 260, 342), gold),
            ]
        else:
            return [
                ((CX + 295, 258), (R - 180, 260), (R - 264, 424), amber),
                ((R - 264, 628), (R - 180, 795), (CX + 295, 795), cyan),
                ((CX - 295, 795), (L + 180, 795), (L + 264, 628), red),
                ((L + 264, 424), (L + 180, 260), (CX - 295, 258), gold),
            ]

    def render_p04(self, base_hdr: Image.Image, step: int, step_prog: float) -> Image.Image:
        im = base_hdr.copy()
        d = ImageDraw.Draw(im)
        gold, amber, cyan, red = (248, 190, 62), (255, 144, 72), (72, 202, 255), (244, 82, 90)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        cy = 808 if self.mode == "9x16" else 526

        for r, a in ((108, 38), (94, 92)):
            d.ellipse([(CX - r, cy - r), (CX + r, cy + r)], outline=gold + (a,), width=2)
        d.ellipse([(CX - 84, cy - 84), (CX + 84, cy + 84)], fill=(15, 22, 36, 246), outline=gold + (242,), width=3)
        d.text((CX - d.textlength("AI影子银行", font=FONTS["small_b"]) / 2, cy - 34), "AI影子银行", font=FONTS["small_b"], fill=gold + (255,))
        d.text((CX - d.textlength("表外闭环", font=FONTS["body_b"]) / 2, cy + 2), "表外闭环", font=FONTS["body_b"], fill=(255, 255, 255, 255))

        def draw_node(box, badge, title, desc, col, alpha_scale=1.0):
            x0, y0, x1, y1 = box
            s = min(1.0, max(0.0, alpha_scale))
            if s <= 0.02:
                return
            a = int(244 * s)
            d.rounded_rectangle([(x0, y0), (x1, y1)], radius=18, fill=(14, 21, 34, a), outline=col + (int(242 * s),), width=3)
            bw = int(d.textlength(badge, font=FONTS["small_b"])) + 26
            d.rounded_rectangle([(x0 + 18, y0 + 16), (x0 + 18 + bw, y0 + 52)], radius=8, fill=col + (int(238 * s),))
            d.text((x0 + 31, y0 + 20), badge, font=FONTS["small_b"], fill=(12, 16, 24, int(255 * s)))
            draw_wrapped(d, title, FONTS["body_b"], x0 + 20, y0 + 66, (x1 - x0) - 36, (255, 255, 255, int(255 * s)), line_gap=5)
            draw_wrapped(d, desc, FONTS["tiny"], x0 + 20, y1 - 62, (x1 - x0) - 36, (198, 212, 232, int(242 * s)), line_gap=3)

        if self.mode == "9x16":
            boxes = [
                (CX - 260, 240, CX + 260, 434),
                (CX + 104, 680, R, 936),
                (CX - 260, 1180, CX + 260, 1374),
                (L, 680, CX - 104, 936),
            ]
        else:
            boxes = [
                (CX - 290, 172, CX + 290, 344),
                (R - 530, 428, R, 624),
                (CX - 290, 708, CX + 290, 880),
                (L, 428, L + 530, 624),
            ]

        arcs = self.get_p04_arcs()
        nodes_meta = [
            ("#01 表外剥离", "巨头建 SPV 合资空壳藏负债", "百亿机房剥离表外，不进自身资产负债表", gold),
            ("#02 显卡抵押", "私募吸纳养老金押 GPU 放贷", "拿寿命仅 3 年的显卡当硬抵押大举放款", amber),
            ("#03 租约增信", "大厂签照付不议长约替壳兜底", "财报不显一分钱贷款，隐藏真实高杠杆", cyan),
            ("#04 期限错配", "3年贬值卡背长债，跳水即违约", "AI变现放缓租金跳水→触发私募连环爆雷", red),
        ]

        if step >= 1:
            p = step_prog if step == 1 else 1.0
            draw_node(boxes[0], *nodes_meta[0], min(1.0, p * 2.4))
        if step >= 2:
            p = step_prog if step == 2 else 1.0
            draw_glowing_arc(d, *arcs[0][:3], min(1.0, p * 2.0), arcs[0][3])
            if p > 0.20:
                draw_node(boxes[1], *nodes_meta[1], min(1.0, (p - 0.20) * 2.2))
        if step >= 3:
            p = step_prog if step == 3 else 1.0
            draw_glowing_arc(d, *arcs[1][:3], min(1.0, p * 2.0), arcs[1][3])
            if p > 0.20:
                draw_node(boxes[2], *nodes_meta[2], min(1.0, (p - 0.20) * 2.2))
        if step >= 4:
            p = step_prog if step == 4 else 1.0
            draw_glowing_arc(d, *arcs[2][:3], min(1.0, p * 2.2), arcs[2][3])
            if p > 0.18:
                draw_node(boxes[3], *nodes_meta[3], min(1.0, (p - 0.18) * 2.4))
            if p > 0.45:
                draw_glowing_arc(d, *arcs[3][:3], min(1.0, (p - 0.45) * 2.0), arcs[3][3])
        return im

    # ---------------- P05 ----------------
    def build_p05(self) -> tuple[Image.Image, Image.Image]:
        amber, red, green, cyan = (248, 184, 60), (242, 82, 86), (72, 232, 156), (72, 202, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 5, "中美账本对照：为何国内风险可控？", "硅谷高杠杆金融衍生嵌套 vs 中国股权融资与国家电力基建", amber)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 230), (R, 578)], radius=22, fill=(15, 22, 34, 242), outline=amber + (225,), width=2)
            d1.text((L + 30, 256), "底层融资结构根本分野（央行副行长宣昌能主旨演讲判词）", font=FONTS["small_b"], fill=amber + (255,))
            d1.text((L + 30, 304), "金融加杠杆空转  vs  实业与绿电硬底座", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            d1.line([(L + 30, 364), (R - 30, 364)], fill=(75, 92, 120, 175), width=2)

            d1.rounded_rectangle([(L + 30, 388), (CX - 10, 550)], radius=14, fill=(40, 18, 24, 240), outline=red + (195,), width=2)
            d1.text((L + 48, 406), "海外硅谷主导路径", font=FONTS["small"], fill=(238, 198, 200, 240))
            d1.text((L + 48, 448), "债性高杠杆驱动", font=FONTS["card_title_sm"], fill=(255, 122, 122, 255))
            d1.text((L + 48, 502), "表外 SPV + 私募高息债层层嵌套", font=FONTS["tiny"], fill=(232, 212, 214, 240))

            d1.rounded_rectangle([(CX + 10, 388), (R - 30, 550)], radius=14, fill=(14, 36, 30, 240), outline=green + (195,), width=2)
            d1.text((CX + 28, 406), "中国本土主导路径", font=FONTS["small"], fill=(195, 236, 216, 240))
            d1.text((CX + 28, 448), "股权 + 绿电硬基建", font=FONTS["card_title_sm"], fill=green + (255,))
            d1.text((CX + 28, 502), "融资结构稳健 · 融资成本较低", font=FONTS["tiny"], fill=(216, 242, 228, 240))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 610), (R, 976)], radius=20, fill=(36, 16, 22, 242), outline=red + (225,), width=2)
            paste_rounded_photo(l2, "g_wall_street_wide.jpg", (R - 238, 634, R - 26, 804), radius=12, border_color=red + (195,))
            d2.rounded_rectangle([(L + 28, 634), (L + 266, 678)], radius=8, fill=red + (240,))
            d2.text((L + 44, 642), "硅谷高杠杆脆弱点", font=FONTS["small_b"], fill=(255, 255, 255, 255))
            draw_wrapped(d2, "• 私募高息债 + 表外 SPV 隐藏数千亿负债", FONTS["body_b"], L + 28, 700, W_S - 276, (255, 210, 210, 255), line_gap=8)
            draw_wrapped(d2, "• 3 年折旧显卡背长债，叠加北美电网老化缺电瓶颈，财务盈亏平衡线极度脆弱（需 75%-80% 满载率）。", FONTS["small"], L + 28, 824, W_S - 56, (238, 220, 222, 245), line_gap=8)

            d2.rounded_rectangle([(L, 1006), (R, 1378)], radius=20, fill=(14, 32, 28, 244), outline=green + (230,), width=2)
            paste_rounded_photo(l2, "g_bg_p07.jpg", (R - 238, 1030, R - 26, 1200), radius=12, border_color=green + (195,))
            d2.rounded_rectangle([(L + 28, 1030), (L + 266, 1074)], radius=8, fill=green + (240,))
            d2.text((L + 44, 1038), "中国本土稳健底座", font=FONTS["small_b"], fill=(10, 22, 16, 255))
            draw_wrapped(d2, "• 股权融资为主 + 银行低息科创信贷正规军支持", FONTS["body_b"], L + 28, 1096, W_S - 276, (190, 255, 222, 255), line_gap=8)
            draw_wrapped(d2, "• 国家电网、特高压与西部风光绿电算力底座提前布局，极少搞「折旧显卡套壳借高利贷」的表外衍生游戏。", FONTS["small"], L + 28, 1220, W_S - 56, (224, 245, 234, 245), line_gap=8)
        else:
            # 16:9 Top Overview Banner (B11) + Dual Side-by-Side Columns (B12)
            d1.rounded_rectangle([(L, 172), (R, 382)], radius=20, fill=(15, 22, 34, 242), outline=amber + (225,), width=2)
            d1.text((L + 30, 196), "中美 AI 底层融资结构总览（中国人民银行副行长宣昌能高级别会议主旨演讲）", font=FONTS["small_b"], fill=amber + (255,))
            d1.text((L + 30, 242), "硅谷「债性高杠杆金融化」 vs  中国「股权融资 + 国家绿电硬基建」", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            d1.text((L + 30, 308), "核心结论：中国 AI 与实体产业需求紧密结合、融资结构稳健且利率成本低，不会被海外影子银行直接拖下水。", font=FONTS["body"], fill=(208, 222, 240, 245))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = L + cw + 32, R

            d2.rounded_rectangle([(lx0, 408), (lx1, 880)], radius=22, fill=(36, 16, 22, 242), outline=red + (230,), width=2)
            paste_rounded_photo(l2, "g_wall_street_wide.jpg", (lx1 - 246, 432, lx1 - 24, 610), radius=12, border_color=red + (200,))
            d2.rounded_rectangle([(lx0 + 28, 432), (lx0 + 286, 478)], radius=8, fill=red + (242,))
            d2.text((lx0 + 44, 441), "海外硅谷账本 · 高杠杆暗雷", font=FONTS["small_b"], fill=(255, 255, 255, 255))
            draw_wrapped(d2, "• 私募高息债 + 表外 SPV 层层加杠杆", FONTS["body_b"], lx0 + 28, 504, cw - 286, (255, 210, 210, 255), line_gap=8)
            draw_wrapped(d2, "• 拿 3 年折旧显卡背高息长债，算力集群需维持 75%-80% 高满载率才能付息。", FONTS["body"], lx0 + 28, 636, cw - 56, (240, 224, 226, 248), line_gap=10)
            draw_wrapped(d2, "• 北美电网老化与缺电瓶颈卡脖子，进一步推高算力基建财务脆弱性。", FONTS["small"], lx0 + 28, 756, cw - 56, (235, 198, 200, 242), line_gap=8)

            d2.rounded_rectangle([(rx0, 408), (rx1, 880)], radius=22, fill=(14, 32, 28, 244), outline=green + (230,), width=2)
            paste_rounded_photo(l2, "g_bg_p07.jpg", (rx1 - 246, 432, rx1 - 24, 610), radius=12, border_color=green + (200,))
            d2.rounded_rectangle([(rx0 + 28, 432), (rx0 + 286, 478)], radius=8, fill=green + (242,))
            d2.text((rx0 + 44, 441), "中国本土账本 · 稳健硬底座", font=FONTS["small_b"], fill=(10, 22, 16, 255))
            draw_wrapped(d2, "• 股权融资为主 + 低成本正规科创信贷", FONTS["body_b"], rx0 + 28, 504, cw - 286, (190, 255, 222, 255), line_gap=8)
            draw_wrapped(d2, "• 国家电网、特高压跨区输电与西部风光绿电算力枢纽提供全球最低成本电力托底。", FONTS["body"], rx0 + 28, 636, cw - 56, (226, 248, 236, 248), line_gap=10)
            draw_wrapped(d2, "• 极少复杂表外 SPV 私募衍生嵌套，金融体系与实体产业适配度高。", FONTS["small"], rx0 + 28, 756, cw - 56, (195, 238, 214, 242), line_gap=8)

        self.audit_alpha("P05_1", l1)
        self.audit_alpha("P05_2", l2)
        return l1, l2

    # ---------------- P06 (STRICT RULE 14: B13 BRIDGE -> B14 DUAL RED CARDS) ----------------
    def build_p06(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        red, amber = (244, 78, 88), (248, 190, 62)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 6, "传导落点：谁在替表外泡沫裸泳兜底？", "行动指南（上）· 从四万亿宏观暗账拉回产业与个人避险", red)

        if self.mode == "9x16":
            # B13 ONLY lights this top natural transition bridge banner!
            d1.rounded_rectangle([(L, 226), (R, 460)], radius=20, fill=(22, 24, 38, 244), outline=amber + (235,), width=3)
            d1.rounded_rectangle([(L + 26, 248), (L + 382, 292)], radius=8, fill=amber + (245,))
            d1.text((L + 42, 255), "宏观账本 → 切身落点（承上启下）", font=FONTS["small_b"], fill=(14, 18, 26, 255))
            draw_wrapped(
                d1,
                "账本底牌拆透了：这颗 4 万亿美元级表外暗雷一旦震荡传导下来，落到产业与普通人头上——到底谁在替泡沫兜底，谁又能稳接红利？",
                FONTS["body_b"], L + 28, 312, W_S - 56, (252, 246, 234, 255), line_gap=10,
            )

            # B14 part 1 adds Card 01
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 488), (R, 916)], radius=22, fill=(34, 14, 20, 242), outline=red + (235,), width=3)
            d2.rounded_rectangle([(L + 28, 516), (L + 124, 588)], radius=12, fill=red + (245,))
            d2.text((L + 50, 526), "01", font=FONTS["med_num"], fill=(255, 255, 255, 255))
            d2.text((L + 146, 520), "无顶级大厂长约背书的", font=FONTS["body_b"], fill=(255, 198, 198, 255))
            d2.text((L + 146, 556), "「高杠杆二线算力股」", font=FONTS["card_title"], fill=(255, 242, 242, 255))
            d2.line([(L + 28, 614), (R - 28, 614)], fill=(120, 48, 58, 190), width=2)
            draw_wrapped(d2, "• 没有一线云巨头长期锁单，全靠高息举债买显卡冲账面规模。", FONTS["body"], L + 30, 638, W_S - 60, (242, 226, 228, 248), line_gap=10)
            draw_wrapped(d2, "• 一旦算力租金跳水与新一代芯片贬值叠加，现金流最先断裂裸泳！", FONTS["body_b"], L + 30, 756, W_S - 60, (255, 172, 172, 255), line_gap=10)

            # B14 part 2 adds Card 02
            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(L, 944), (R, 1378)], radius=22, fill=(34, 14, 20, 242), outline=red + (235,), width=3)
            d3.rounded_rectangle([(L + 28, 972), (L + 124, 1044)], radius=12, fill=red + (245,))
            d3.text((L + 50, 982), "02", font=FONTS["med_num"], fill=(255, 255, 255, 255))
            d3.text((L + 146, 976), "底层嵌套海外私募信贷的", font=FONTS["body_b"], fill=(255, 198, 198, 255))
            d3.text((L + 146, 1012), "「跨境高息黑盒理财」", font=FONTS["card_title"], fill=(255, 242, 242, 255))
            d3.line([(L + 28, 1070), (R - 28, 1070)], fill=(120, 48, 58, 190), width=2)
            draw_wrapped(d3, "• 表面包装成年化诱人的「稳健美元固收/另类信贷资管计划」。", FONTS["body"], L + 30, 1094, W_S - 60, (242, 226, 228, 248), line_gap=10)
            draw_wrapped(d3, "• 穿透底层实则在替华尔街接盘高风险 GPU 抵押私募债，赎回极易受限！", FONTS["body_b"], L + 30, 1212, W_S - 60, (255, 172, 172, 255), line_gap=10)
        else:
            # 16:9 Top Full-Width Bridge Banner (B13) + Dual Side-by-Side Red Risk Cards (B14)
            d1.rounded_rectangle([(L, 172), (R, 368)], radius=20, fill=(22, 24, 38, 244), outline=amber + (235,), width=3)
            d1.rounded_rectangle([(L + 28, 194), (L + 404, 238)], radius=8, fill=amber + (245,))
            d1.text((L + 44, 201), "宏观暗账 → 切身落点（承上启下过渡）", font=FONTS["small_b"], fill=(14, 18, 26, 255))
            draw_wrapped(
                d1,
                "账本底牌拆透了：这颗 4 万亿美元级表外暗雷一旦震荡传导下来，落到产业和我们普通人头上——到底谁在替巨头泡沫裸泳兜底，谁又能稳稳接住时代红利？",
                FONTS["body_b"], L + 28, 258, W_S - 56, (252, 246, 234, 255), line_gap=10,
            )

            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = L + cw + 32, R

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(lx0, 396), (lx1, 880)], radius=22, fill=(34, 14, 20, 244), outline=red + (235,), width=3)
            d2.rounded_rectangle([(lx0 + 28, 424), (lx0 + 122, 496)], radius=12, fill=red + (245,))
            d2.text((lx0 + 50, 434), "01", font=FONTS["med_num"], fill=(255, 255, 255, 255))
            d2.text((lx0 + 144, 426), "高风险裸泳区之一", font=FONTS["small_b"], fill=(255, 192, 192, 255))
            d2.text((lx0 + 144, 458), "纯靠借债买卡的「二线算力股」", font=FONTS["card_title_sm"], fill=(255, 245, 245, 255))
            d2.line([(lx0 + 28, 522), (lx1 - 28, 522)], fill=(120, 48, 58, 190), width=2)
            draw_wrapped(d2, "• 没有顶级大厂长期照付不议租约背书，全靠高息举债囤卡冲规模。", FONTS["body"], lx0 + 28, 552, cw - 56, (242, 226, 228, 248), line_gap=12)
            draw_wrapped(d2, "• 一旦下游算力租金回调、老款显卡快速贬值，利息覆盖率跌破红线，资金链最先断裂。", FONTS["body_b"], lx0 + 28, 690, cw - 56, (255, 172, 172, 255), line_gap=12)

            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(rx0, 396), (rx1, 880)], radius=22, fill=(34, 14, 20, 244), outline=red + (235,), width=3)
            d3.rounded_rectangle([(rx0 + 28, 424), (rx0 + 122, 496)], radius=12, fill=red + (245,))
            d3.text((rx0 + 50, 434), "02", font=FONTS["med_num"], fill=(255, 255, 255, 255))
            d3.text((rx0 + 144, 426), "高风险裸泳区之二", font=FONTS["small_b"], fill=(255, 192, 192, 255))
            d3.text((rx0 + 144, 458), "嵌套海外私募债的「跨境高息理财」", font=FONTS["card_title_sm"], fill=(255, 245, 245, 255))
            d3.line([(rx0 + 28, 522), (rx1 - 28, 522)], fill=(120, 48, 58, 190), width=2)
            draw_wrapped(d3, "• 表面包装成稳健高息的跨境美元固收或另类私募信贷基金产品。", FONTS["body"], rx0 + 28, 552, cw - 56, (242, 226, 228, 248), line_gap=12)
            draw_wrapped(d3, "• 底层多层嵌套投向硅谷高杠杆 GPU 抵押私募债，一旦违约极易触发限制赎回！", FONTS["body_b"], rx0 + 28, 690, cw - 56, (255, 172, 172, 255), line_gap=12)

        self.audit_alpha("P06_1", l1)
        self.audit_alpha("P06_2", l2)
        self.audit_alpha("P06_3", l3)
        return l1, l2, l3

    # ---------------- P07 ----------------
    def build_p07(self) -> tuple[Image.Image, Image.Image]:
        green, gold, cyan = (72, 232, 156), (248, 190, 62), (72, 202, 255)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 7, "避险与红利：哪两类资产稳坐钓鱼台？", "行动指南（下）· 零表外杠杆硬底座与算力降价最大赢家", green)

        if self.mode == "9x16":
            def draw_opp(draw, y0, y1, num, badge, title, b1, b2, col):
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=22, fill=(13, 30, 26, 242), outline=col + (235,), width=3)
                draw.rounded_rectangle([(L + 28, y0 + 28), (L + 122, y0 + 100)], radius=12, fill=col + (245,))
                draw.text((L + 50, y0 + 38), num, font=FONTS["med_num"], fill=(10, 20, 16, 255))
                draw.text((L + 144, y0 + 30), badge, font=FONTS["small_b"], fill=col + (255,))
                draw.text((L + 144, y0 + 64), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw.line([(L + 28, y0 + 126), (R - 28, y0 + 126)], fill=(48, 96, 82, 190), width=2)
                draw_wrapped(draw, b1, FONTS["body"], L + 30, y0 + 154, W_S - 60, (224, 246, 234, 248), line_gap=12)
                draw_wrapped(draw, b2, FONTS["body_b"], L + 30, y0 + 292, W_S - 60, col + (255,), line_gap=12)

            draw_opp(
                d1, 246, 784, "01", "确定性受益区之一 · 基础设施硬通货",
                "零表外暗债的「绿电算力底座」",
                "• 国内握有低成本特高压绿电指标与真实政企长单的电力算力运营商，资产负债表高度透明。",
                "• AI 尽头是电力：不玩表外高息债空转，靠真实电价差与稳健现金流穿越周期。",
                green,
            )
            l2 = l1.copy()
            draw_opp(
                ImageDraw.Draw(l2), 824, 1372, "02", "确定性受益区之二 · 算力通缩红利方",
                "不赌买卡的「轻资产 AI 应用团队」",
                "• 不背百亿重资产折旧包袱，直接调用海内外充分竞争后持续降价的大模型与算力接口。",
                "• 上游借债买卡越卷、算力越白菜价，下游深耕垂直工作流与真实商业闭环的团队毛利越厚！",
                gold,
            )
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = L + cw + 32, R

            def draw_opp_wide(draw, x0, x1, num, badge, title, b1, b2, col):
                draw.rounded_rectangle([(x0, 184), (x1, 876)], radius=22, fill=(13, 30, 26, 242), outline=col + (235,), width=3)
                draw.rounded_rectangle([(x0 + 28, 214), (x0 + 122, 288)], radius=12, fill=col + (245,))
                draw.text((x0 + 50, 225), num, font=FONTS["med_num"], fill=(10, 20, 16, 255))
                draw.text((x0 + 144, 216), badge, font=FONTS["small_b"], fill=col + (255,))
                draw.text((x0 + 144, 250), title, font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw.line([(x0 + 28, 316), (x1 - 28, 316)], fill=(48, 96, 82, 190), width=2)
                draw_wrapped(draw, b1, FONTS["body"], x0 + 30, 352, cw - 60, (224, 246, 234, 248), line_gap=14)
                draw_wrapped(draw, b2, FONTS["body_b"], x0 + 30, 566, cw - 60, col + (255,), line_gap=14)

            draw_opp_wide(
                d1, lx0, lx1, "01", "确定性受益区之一 · 硬核底座",
                "零表外暗债的「绿电与算力底座」",
                "• 国内握有低成本绿电指标、特高压配套与真实政企长单的电力算力运营商，无海外式表外 SPV 私募高息债隐患。",
                "• 算力尽头是低成本清洁电力：负债表干净透明、现金流真实可验，在海外金融震荡中具备极强防御性。",
                green,
            )
            l2 = l1.copy()
            draw_opp_wide(
                ImageDraw.Draw(l2), rx0, rx1, "02", "确定性受益区之二 · 降价赢家",
                "吃降价红利的「轻资产 AI 应用团队」",
                "• 坚决不背重资产买卡与 3 年硬件折旧包袱，专注行业痛点、私有数据工作流与真实客户交付。",
                "• 上游巨头与算力商越扩产内卷、API 推理单价跌得越狠，下游轻资产应用团队的商业毛利率反而越高！",
                gold,
            )

        self.audit_alpha("P07_1", l1)
        self.audit_alpha("P07_2", l2)
        return l1, l2

    # ---------------- P08 ----------------
    def build_p08(self) -> Image.Image:
        gold, green, cyan = (250, 196, 66), (78, 232, 156), (82, 206, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX
        im = self.new_rgba()
        d = ImageDraw.Draw(im)
        self.draw_header(d, 8, "建议先收藏 · 2026 穿透财报避坑清单", "一图流备忘定格卡｜看科技股与买跨境理财前拿出来对照", gold)

        items = [
            (
                "铁律 01",
                "看科技股先翻附注「表外租赁与担保」",
                "别被表内漂亮的低负债率迷惑，重点核查财报附注里的 SPV 合资空壳、长期照付不议算力租约与上下游融资担保承诺。",
                gold,
            ),
            (
                "铁律 02",
                "远离嵌套海外私募债的「黑盒高息理财」",
                "购买跨境美元固收或另类资管前必须穿透底层资产，坚决避开投向高息 Private Credit、替折旧显卡接盘的黑盒产品。",
                green,
            ),
            (
                "铁律 03",
                "算力越金融化，绿电底座与真应用越稀缺",
                "避开无长约、纯靠借债囤卡冲规模的二线算力商；长期拥抱「零表外暗债的绿电算力底座」与「真现金流轻资产 AI 应用」。",
                cyan,
            ),
        ]

        if self.mode == "9x16":
            d.rounded_rectangle([(L, 232), (R, 1380)], radius=26, fill=(11, 15, 24, 248), outline=gold + (255,), width=4)
            d.rounded_rectangle([(L + 4, 236), (R - 4, 338)], radius=22, fill=gold + (255,))
            hdr = "★ 2026 穿透科技股与 AI 泡沫 · 3 条避坑铁律 ★"
            d.text((CX - d.textlength(hdr, font=FONTS["card_title_sm"]) / 2, 268), hdr, font=FONTS["card_title_sm"], fill=(12, 16, 22, 255))

            for i, (tag, ttl, body, col) in enumerate(items):
                cy = 368 + i * 314
                d.rounded_rectangle([(L + 26, cy), (R - 26, cy + 286)], radius=18, fill=(19, 26, 40, 246), outline=col + (220,), width=2)
                d.rounded_rectangle([(L + 46, cy + 22), (L + 180, cy + 68)], radius=10, fill=col + (245,))
                d.text((L + 66, cy + 29), tag, font=FONTS["body_b"], fill=(12, 16, 24, 255))
                d.text((L + 198, cy + 28), ttl, font=FONTS["body_b"], fill=(255, 255, 255, 255))
                d.line([(L + 46, cy + 88), (R - 46, cy + 88)], fill=(65, 80, 108, 180), width=1)
                draw_wrapped(d, body, FONTS["body"], L + 46, cy + 108, W_S - 96, (224, 234, 248, 248), line_gap=11)

            footer = "★ 建议先点收藏防走失 · 老雷拆暗账 EP03 核心底牌 ★"
            d.text((CX - d.textlength(footer, font=FONTS["small_b"]) / 2, 1326), footer, font=FONTS["small_b"], fill=gold + (255,))
        else:
            # 16:9 3-Column Dark-Gold Bookmark Card
            d.rounded_rectangle([(L, 174), (R, 880)], radius=26, fill=(11, 15, 24, 248), outline=gold + (255,), width=4)
            d.rounded_rectangle([(L + 4, 178), (R - 4, 268)], radius=22, fill=gold + (255,))
            hdr = "★ 2026 穿透科技股财报与 AI 影子银行泡沫 · 3 条避坑铁律（建议先收藏） ★"
            d.text((CX - d.textlength(hdr, font=FONTS["card_title"]) / 2, 204), hdr, font=FONTS["card_title"], fill=(12, 16, 22, 255))

            gap = 24
            cw = (W_S - 64 - 2 * gap) // 3
            for i, (tag, ttl, body, col) in enumerate(items):
                cx0 = L + 32 + i * (cw + gap)
                cx1 = cx0 + cw
                d.rounded_rectangle([(cx0, 294), (cx1, 804)], radius=18, fill=(19, 26, 40, 246), outline=col + (225,), width=2)
                d.rounded_rectangle([(cx0 + 24, 320), (cx0 + 164, 368)], radius=10, fill=col + (245,))
                d.text((cx0 + 46, 328), tag, font=FONTS["body_b"], fill=(12, 16, 24, 255))
                draw_wrapped(d, ttl, FONTS["body_b"], cx0 + 24, 392, cw - 48, (255, 255, 255, 255), line_gap=8)
                d.line([(cx0 + 24, 492), (cx1 - 24, 492)], fill=(65, 80, 108, 180), width=1)
                draw_wrapped(d, body, FONTS["body"], cx0 + 24, 518, cw - 48, (224, 234, 248, 248), line_gap=12)

            footer = "★ 建议先收藏本页 · 看科技股财报附注与买跨境理财前逐条对照 · 老雷拆暗账 EP03 ★"
            d.text((CX - d.textlength(footer, font=FONTS["small_b"]) / 2, 830), footer, font=FONTS["small_b"], fill=gold + (255,))

        self.audit_alpha("P08", im)
        return im

    # ---------------- P09 (STRICT RULE 15: ZERO NEXT-EPISODE TEASER) ----------------
    def build_p09(self) -> Image.Image:
        gold = (248, 194, 68)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX
        im = self.new_rgba()
        d = ImageDraw.Draw(im)
        self.draw_header(d, 9, "终局思考：退潮那天，谁的账本没有炸弹？", "老雷拆暗账 · 第一季 EP03 终局定格", gold)

        quote_txt = "技术革命拼到下半场，决定谁能活下来的从来不是谁借来的显卡多，而是退潮那天，谁的账本底下没有藏着定时炸弹。"
        if self.mode == "9x16":
            d.rounded_rectangle([(L, 420), (R, 1170)], radius=28, fill=(12, 17, 28, 236), outline=gold + (242,), width=3)
            d.rectangle([(L + 44, 420), (R - 44, 426)], fill=gold + (255,))
            pill = "老雷拆暗账 · 穿透周期底牌"
            pw = int(d.textlength(pill, font=FONTS["small_b"])) + 44
            d.rounded_rectangle([(CX - pw // 2, 474), (CX + pw // 2, 522)], radius=10, fill=(46, 36, 16, 240), outline=gold + (215,), width=1)
            d.text((CX - (pw - 44) / 2, 484), pill, font=FONTS["small_b"], fill=gold + (255,))

            draw_wrapped(
                d, quote_txt, FONTS["quote_9x16"],
                L + 56, 584, W_S - 112, (254, 250, 240, 255), line_gap=26, center_x=CX,
            )
            d.line([(CX - 180, 1034), (CX + 180, 1034)], fill=gold + (170,), width=2)
            sig = "—— 老雷拆暗账 · EP03"
            d.text((CX - d.textlength(sig, font=FONTS["body_b"]) / 2, 1068), sig, font=FONTS["body_b"], fill=gold + (245,))
        else:
            qx0, qx1 = CX - 660, CX + 660
            d.rounded_rectangle([(qx0, 224), (qx1, 836)], radius=28, fill=(12, 17, 28, 236), outline=gold + (242,), width=3)
            d.rectangle([(qx0 + 80, 224), (qx1 - 80, 230)], fill=gold + (255,))
            pill = "老雷拆暗账 · 穿透周期底牌"
            pw = int(d.textlength(pill, font=FONTS["small_b"])) + 48
            d.rounded_rectangle([(CX - pw // 2, 268), (CX + pw // 2, 316)], radius=10, fill=(46, 36, 16, 240), outline=gold + (215,), width=1)
            d.text((CX - (pw - 48) / 2, 278), pill, font=FONTS["small_b"], fill=gold + (255,))

            draw_wrapped(
                d, quote_txt, FONTS["quote_16x9"],
                qx0 + 84, 376, (qx1 - qx0) - 168, (254, 250, 240, 255), line_gap=26, center_x=CX,
            )
            d.line([(CX - 220, 718), (CX + 220, 718)], fill=gold + (170,), width=2)
            sig = "—— 老雷拆暗账 · EP03"
            d.text((CX - d.textlength(sig, font=FONTS["body_b"]) / 2, 748), sig, font=FONTS["body_b"], fill=gold + (245,))

        self.audit_alpha("P09", im)
        return im


# ==============================================================================
# RENDER PIPELINE (PREVIEW CRITIQUE + FULL 60FPS H.264 SILENT MASTER ENCODE)
# ==============================================================================

def prepare_scene_pack(mode: str, tl: dict) -> dict:
    builder = DualAspectBuilder(mode)
    bgs = builder.build_backgrounds()

    p01_1, p01_2 = builder.build_p01()
    p02_1, p02_2 = builder.build_p02()

    p03_hdr = builder.new_rgba()
    builder.draw_header(
        ImageDraw.Draw(p03_hdr), 3,
        "阴阳账本：15% 垃圾债如何变 45 亿贷款？",
        "传统商业银行审慎监管 vs 华尔街私募信贷表外 SPV 财技",
        (72, 230, 152),
    )
    p03_c1_steps = [CroppedLayer(builder.render_p03(p03_hdr, True, i / 28.0, False, 0.0)) for i in range(29)]
    p03_c2_final_rgba = builder.render_p03(p03_hdr, True, 1.0, True, 1.0)
    builder.audit_alpha("P03_final", p03_c2_final_rgba)
    p03_c2_steps = [CroppedLayer(builder.render_p03(p03_hdr, True, 1.0, True, i / 28.0)) for i in range(29)]

    p04_hdr = builder.new_rgba()
    builder.draw_header(
        ImageDraw.Draw(p04_hdr), 4,
        "风险传导：AI 影子银行四步爆雷闭环",
        "因果拓扑顺时针推演 · 讲到哪一环点亮哪一环",
        (248, 190, 62),
    )
    p04_full_rgba = builder.render_p04(p04_hdr, 4, 1.0)
    builder.audit_alpha("P04_full", p04_full_rgba)
    # Pre-cache 29 growth steps for each of the 4 topology beats so 60fps loop is 100% lookup + micro-sprite pulse!
    p04_steps = {
        s: [CroppedLayer(builder.render_p04(p04_hdr, s, i / 28.0)) for i in range(29)]
        for s in (1, 2, 3, 4)
    }
    p04_arcs = builder.get_p04_arcs()
    pulse_sprites = [make_pulse_sprite(arc[3]) for arc in p04_arcs]

    p05_1, p05_2 = builder.build_p05()
    p06_1, p06_2, p06_3 = builder.build_p06()
    p07_1, p07_2 = builder.build_p07()
    p08_1 = builder.build_p08()
    p09_1 = builder.build_p09()

    page_accents = {
        "P01": (248, 190, 62), "P02": (72, 198, 255), "P03": (72, 230, 152),
        "P04": (248, 190, 62), "P05": (248, 184, 60), "P06": (244, 78, 88),
        "P07": (72, 232, 156), "P08": (250, 196, 66), "P09": (248, 194, 68),
    }
    sub_layers = {}
    for p in tl["pages"]:
        acc = page_accents[p["page_id"]]
        for b in p["beats"]:
            sub_layers[b["beat_id"]] = CroppedLayer(builder.make_subtitle(b["subtitle"], acc))

    print(f"[{mode}] All 9 pages & 17 subtitles passed strict Alpha safe-zone audit "
          f"(SAFE_X={builder.SAFE_L}..{builder.SAFE_R}, SUB_Y={builder.SUB_TOP}..{builder.SUB_BOT}).", flush=True)

    return {
        "builder": builder,
        "bgs": bgs,
        "p01": (CroppedLayer(p01_1), CroppedLayer(p01_2)),
        "p02": (CroppedLayer(p02_1), CroppedLayer(p02_2)),
        "p03_c1": p03_c1_steps,
        "p03_c2": p03_c2_steps,
        "p04_steps": p04_steps,
        "p04_arcs": p04_arcs,
        "pulse_sprites": pulse_sprites,
        "p05": (CroppedLayer(p05_1), CroppedLayer(p05_2)),
        "p06": (CroppedLayer(p06_1), CroppedLayer(p06_2), CroppedLayer(p06_3)),
        "p07": (CroppedLayer(p07_1), CroppedLayer(p07_2)),
        "p08": CroppedLayer(p08_1),
        "p09": CroppedLayer(p09_1),
        "subs": sub_layers,
    }


def compose_frame_at(t: float, pack: dict, page_spans: list, p_idx: int, bid: str | None) -> tuple[Image.Image, int]:
    builder: DualAspectBuilder = pack["builder"]
    w, h = builder.W, builder.H
    bw, bh = builder.BW, builder.BH

    while p_idx < len(page_spans) - 1 and t >= page_spans[p_idx][1]:
        p_idx += 1
    s_t, e_t, p_obj = page_spans[p_idx]
    pid = p_obj["page_id"]
    p_prog = min(1.0, max(0.0, (t - s_t) / max(0.1, e_t - s_t)))

    dx = int(round((bw - w) * (0.14 + 0.72 * p_prog)))
    dy = int(round((bh - h) * (0.14 + 0.72 * p_prog)))
    frame = pack["bgs"][pid].crop((dx, dy, dx + w, dy + h))
    beats = p_obj["beats"]

    active_pulses = []
    if pid == "P01":
        fg = pack["p01"][0] if t < beats[1]["start_s"] else pack["p01"][1]
    elif pid == "P02":
        fg = pack["p02"][0] if t < beats[1]["start_s"] else pack["p02"][1]
    elif pid == "P03":
        if t < beats[1]["start_s"]:
            g = min(1.0, max(0.0, (t - beats[0]["start_s"]) / 1.4))
            fg = pack["p03_c1"][int(round(g * 28))]
        else:
            g = min(1.0, max(0.0, (t - beats[1]["start_s"]) / 1.4))
            fg = pack["p03_c2"][int(round(g * 28))]
    elif pid == "P04":
        b7, b8, b9, b10 = beats[0], beats[1], beats[2], beats[3]
        if t < b8["start_s"]:
            step, sp = 1, min(1.0, max(0.0, (t - b7["start_s"]) / 1.2))
        elif t < b9["start_s"]:
            step, sp = 2, min(1.0, max(0.0, (t - b8["start_s"]) / 1.4))
            if sp >= 0.5:
                active_pulses.append((0, (t * 0.75) % 1.0))
        elif t < b10["start_s"]:
            step, sp = 3, min(1.0, max(0.0, (t - b9["start_s"]) / 1.4))
            active_pulses.append((0, (t * 0.75) % 1.0))
            if sp >= 0.5:
                active_pulses.append((1, ((t + 0.3) * 0.75) % 1.0))
        else:
            step, sp = 4, min(1.0, max(0.0, (t - b10["start_s"]) / 1.8))
            active_pulses.append((0, (t * 0.75) % 1.0))
            active_pulses.append((1, ((t + 0.3) * 0.75) % 1.0))
            if sp >= 0.46:
                active_pulses.append((2, ((t + 0.6) * 0.75) % 1.0))
            if sp >= 0.95:
                active_pulses.append((3, ((t + 0.9) * 0.75) % 1.0))
        fg = pack["p04_steps"][step][int(round(sp * 28))]
    elif pid == "P05":
        fg = pack["p05"][0] if t < beats[1]["start_s"] else pack["p05"][1]
    elif pid == "P06":
        b13, b14 = beats[0], beats[1]
        if t < b14["start_s"]:
            fg = pack["p06"][0]
        elif t < b14["start_s"] + b14["duration_s"] * 0.48:
            fg = pack["p06"][1]
        else:
            fg = pack["p06"][2]
    elif pid == "P07":
        b15 = beats[0]
        fg = pack["p07"][0] if t < b15["start_s"] + b15["duration_s"] * 0.48 else pack["p07"][1]
    elif pid == "P08":
        fg = pack["p08"]
    else:
        fg = pack["p09"]

    fg.paste_onto(frame)

    if active_pulses:
        arcs = pack["p04_arcs"]
        sprites = pack["pulse_sprites"]
        for arc_idx, u in active_pulses:
            gx, gy = eval_quad_bezier(arcs[arc_idx][0], arcs[arc_idx][1], arcs[arc_idx][2], u)
            s_rgb, s_a = sprites[arc_idx]
            frame.paste(s_rgb, (int(round(gx)) - 13, int(round(gy)) - 13), s_a)

    if bid is not None:
        pack["subs"][bid].paste_onto(frame)

    return frame, p_idx


def generate_preview_grid(mode: str, tl: dict) -> Path:
    pack = prepare_scene_pack(mode, tl)
    builder: DualAspectBuilder = pack["builder"]
    pages = tl["pages"]
    total_dur = float(tl["total_duration_s"])
    page_spans = [
        (0.0 if idx == 0 else float(p["render_start_s"]),
         float(pages[idx + 1]["render_start_s"]) if idx + 1 < len(pages) else total_dur,
         p)
        for idx, p in enumerate(pages)
    ]

    # Sample 9 representative timestamps: P01(B02), P02(B04), P03(B06), P04(B10), P05(B12), P06(B13 bridge), P06(B14 full), P07(B15 full), P08(B16), P09(B17)
    # Build a 3x4 grid (12 key states including frame 0.000s, P06 B13 bridge-only, P06 B14 full, P09)
    samples = [
        (0.0, "B01"),           # Frame 0.000s Giant Hammer
        (8.0, "B02"),           # P01 B02 PBOC x IMF
        (30.0, "B04"),          # P02 B04 Clipping + Spillover
        (58.0, "B06"),          # P03 B06 CoreWeave $4.5B
        (104.0, "B10"),         # P04 B10 Full 4-node loop
        (124.0, "B12"),         # P05 B12 China vs US
        (136.0, "B13"),         # P06 B13 Bridge-only (anti-spoiler check!)
        (151.0, "B14"),         # P06 B14 Bridge + Dual Red Cards
        (166.0, "B15"),         # P07 B15 Dual Opportunity Cards
        (175.0, "B16"),         # P08 B16 Save Card
        (186.0, "B17"),         # P09 B17 Closing Maxim (no teaser!)
        (192.2, None),          # Tail frame hold
    ]
    tw = 360 if mode == "9x16" else 480
    th = int(round(tw * builder.H / builder.W))
    cols, rows = 4, 3
    grid = Image.new("RGB", (cols * tw, rows * th), (8, 10, 16))
    for idx, (ts, bid) in enumerate(samples):
        fr, _ = compose_frame_at(ts, pack, page_spans, 0, bid)
        thumb = fr.resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        grid.paste(thumb, (c * tw, r * th))

    out_p = INTER_DIR / f"preview_G_{mode}_grid.png"
    grid.save(out_p)
    print(f"[{mode}] Saved preview grid -> {out_p}", flush=True)
    return out_p


def render_aspect_video(mode: str) -> dict:
    t0 = time.time()
    tl = json.loads((EP_DIR / "audio_timeline_v3.json").read_text(encoding="utf-8"))
    total_dur = float(tl["total_duration_s"])
    assert abs(total_dur - 192.652) < 1e-6, f"Unexpected total_duration_s: {total_dur}"
    n_frames = int(round(total_dur * FPS))  # 11559 frames -> 192.650000s (delta 0.002s <= 0.05s)
    pages = tl["pages"]

    pack = prepare_scene_pack(mode, tl)
    builder: DualAspectBuilder = pack["builder"]
    w, h = builder.W, builder.H

    beat_lookup = [None] * n_frames
    for p in pages:
        for b in p["beats"]:
            bid = b["beat_id"]
            sf = max(0, int(round(b["start_s"] * FPS)))
            ef = min(n_frames, int(round(b["end_s"] * FPS)))
            for fi in range(sf, ef):
                beat_lookup[fi] = bid

    page_spans = [
        (0.0 if idx == 0 else float(p["render_start_s"]),
         float(pages[idx + 1]["render_start_s"]) if idx + 1 < len(pages) else total_dur,
         p)
        for idx, p in enumerate(pages)
    ]

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    out_mp4 = OUT_DIR / f"scheme_G_{mode}_video.mp4"
    qa_png = OUT_DIR / f"scheme_G_{mode}_qa_5x5.png"

    maxrate = "950k" if mode == "9x16" else "1050k"
    bufsize = "1900k" if mode == "9x16" else "2100k"
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
        "-an",
        "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.2",
        "-crf", "21", "-maxrate", maxrate, "-bufsize", bufsize, "-pix_fmt", "yuv420p",
        "-movflags", "+faststart", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    p_idx = 0
    for fi in range(n_frames):
        t = fi / FPS
        frame, p_idx = compose_frame_at(t, pack, page_spans, p_idx, beat_lookup[fi])
        proc.stdin.write(frame.tobytes())
        if fi % 2000 == 0:
            el = time.time() - t0
            print(f"[{mode}] frame {fi}/{n_frames} ({fi * 100.0 / n_frames:.1f}%) elapsed={el:.1f}s", flush=True)

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"FFmpeg encode failed for {out_mp4}")

    probe_raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(out_mp4),
    ], text=True)
    probe = json.loads(probe_raw)
    v_stream = probe["streams"][0]
    actual_dur = float(probe["format"]["duration"])
    total_bytes = out_mp4.stat().st_size
    full_sha256 = sha256_file(out_mp4)

    print(
        f"[{mode}] DONE in {time.time() - t0:.1f}s -> {v_stream['width']}x{v_stream['height']} "
        f"@ {v_stream['r_frame_rate']} pix_fmt={v_stream['pix_fmt']} nb_frames={v_stream.get('nb_frames')} "
        f"duration={actual_dur:.6f}s (target={total_dur:.3f}s, diff={abs(actual_dur - total_dur):.6f}s) "
        f"bytes={total_bytes}",
        flush=True,
    )
    assert abs(actual_dur - total_dur) <= 0.05, f"[{mode}] Duration error > 0.05s: {actual_dur} vs {total_dur}"

    # Extract 5x5 QA contact sheet directly from MP4
    interval = actual_dur / 25.0
    tile_w = 360 if mode == "9x16" else 480
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(out_mp4),
        "-vf", f"fps=1/{interval:.5f},scale={tile_w}:-1,tile=5x5",
        "-frames:v", "1", str(qa_png),
    ], check=True)

    # Split into <= 6,291,456 byte chunks
    for old_part in OUT_DIR.glob(f"scheme_G_{mode}_part*.bin"):
        old_part.unlink()

    raw_data = out_mp4.read_bytes()
    parts = []
    part_details = []
    offset = 0
    idx = 1
    while offset < len(raw_data):
        chunk = raw_data[offset:offset + CHUNK_MAX_BYTES]
        pname = f"scheme_G_{mode}_part{idx:02d}.bin"
        (OUT_DIR / pname).write_bytes(chunk)
        c_sha = hashlib.sha256(chunk).hexdigest()
        parts.append(pname)
        part_details.append({
            "filename": pname,
            "bytes": len(chunk),
            "sha256": c_sha,
        })
        offset += len(chunk)
        idx += 1

    reassembled_sha = hashlib.sha256(b"".join((OUT_DIR / p).read_bytes() for p in parts)).hexdigest()
    assert reassembled_sha == full_sha256, f"[{mode}] Reassembly SHA256 mismatch!"

    return {
        "video_filename": out_mp4.name,
        "aspect_ratio": "9:16" if mode == "9x16" else "16:9",
        "resolution": f"{w}x{h}",
        "fps": FPS,
        "codec": "h264",
        "pix_fmt": "yuv420p",
        "safe_x_range": [builder.SAFE_L, builder.SAFE_R],
        "subtitle_y_range": [builder.SUB_TOP, builder.SUB_BOT],
        "total_bytes": total_bytes,
        "sha256": full_sha256,
        "duration_s": round(actual_dur, 6),
        "target_duration_s": total_dur,
        "nb_frames": int(v_stream.get("nb_frames", n_frames)),
        "qa_sheet": qa_png.name,
        "qa_sheet_bytes": qa_png.stat().st_size,
        "qa_sheet_sha256": sha256_file(qa_png),
        "parts": parts,
        "part_details": part_details,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--mode", choices=["both", "9x16", "16x9"], default="both")
    args = parser.parse_args()

    tl = json.loads((EP_DIR / "audio_timeline_v3.json").read_text(encoding="utf-8"))
    if args.preview_only:
        modes = ["9x16", "16x9"] if args.mode == "both" else [args.mode]
        for m in modes:
            generate_preview_grid(m, tl)
        return

    if args.mode == "both":
        with mp.Pool(processes=2) as pool:
            res_9x16, res_16x9 = pool.map(render_aspect_video, ["9x16", "16x9"])
        results = {"vertical_9x16": res_9x16, "horizontal_16x9": res_16x9}
    else:
        results = {args.mode: render_aspect_video(args.mode)}

    script_path = Path(__file__).resolve()
    manifest = {
        "scheme_id": "G",
        "episode": "EP03",
        "version": "v3_emo1_lively_dual_aspect",
        "topic_title": tl["topic_title"],
        "target_duration_s": float(tl["total_duration_s"]),
        "chunk_max_bytes": CHUNK_MAX_BYTES,
        "render_script": {
            "filename": script_path.name,
            "bytes": script_path.stat().st_size,
            "sha256": sha256_file(script_path),
        },
        "videos": results,
    }
    manifest_path = OUT_DIR / "scheme_G_manifest.json"
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
