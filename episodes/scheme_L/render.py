#!/usr/bin/env python3
"""EP06 (Scheme L) Dual-Aspect Renderer (9:16 + 16:9) with Direct Lossless `mixed_audio.m4a` Muxing.

Topic: 《告别撒钱补贴、首次严盯「AI 抢饭碗」：2027 中国经济剧本大换挡》
Strictly adheres to VIDEO_PRODUCTION_RULES.md (Rules 1-19):
  - Replicates `scheme_F / J / K` spacious large-font visual craft:
    74pt Hammer, 64pt Big Numbers, 48pt Med Numbers, 34pt Card Titles, 26-28pt Spacious Body, 42pt Serif Quote.
  - 11 non-repeating China documentary backgrounds + 4 embedded documentary photos (`P01`..`P11`, 23 beats, 308.379s).
  - Directly muxes `episodes/scheme_L/mixed_audio.m4a` via `-c:a copy` (zero old MP3 re-mixing).
  - Enforces Rule 16 Cloudflare Pages file size cap (`<= 23 MiB`).
  - Strict progressive beat-by-beat reveal (zero premature bottom-half or future-card spoilers).
  - Strict Alpha safe-zone assertions (`9:16 SAFE_X=80..948, SUB_Y=1422..1534`; `16:9 SAFE_X=96..1824, SUB_Y=910..1016`).
  - Strict Rule 18 full-width card wrapping (`wrap_w = card_w - 2 * pad_x`, horizontal fill >= 82%).
"""
from __future__ import annotations

import argparse
import gc
import hashlib
import json
import math
import os
import subprocess
import time
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 60
CHUNK_MAX_BYTES = 6_291_456
MAX_MP4_BYTES = 23 * 1024 * 1024  # 23 MiB strict Cloudflare Pages redline

WORK_DIR = Path("/working_dir/c_887c22ddb65bc771")
INTER_DIR = WORK_DIR / "artifacts/file_generation/ttl=63d/intermediate"
ASSETS_DIR = INTER_DIR / "assets"
SCHEME_L_DIR = INTER_DIR / "scheme_L"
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
    "stamp": load_cjk_font(24, bold=True),
    "page_tag": load_cjk_font(22, bold=True),
    "h1": load_cjk_font(44, bold=True),
    "h1_sm": load_cjk_font(40, bold=True),
    "kicker": load_cjk_font(24, bold=False),
    "hammer": load_cjk_font(74, bold=True),
    "hammer_wide": load_cjk_font(70, bold=True),
    "big_num": load_cjk_font(64, bold=True),
    "big_num_wide": load_cjk_font(58, bold=True),
    "med_num": load_cjk_font(48, bold=True),
    "card_title": load_cjk_font(34, bold=True),
    "card_title_sm": load_cjk_font(31, bold=True),
    "body_b": load_cjk_font(28, bold=True),
    "body": load_cjk_font(26, bold=False),
    "small_b": load_cjk_font(22, bold=True),
    "small": load_cjk_font(22, bold=False),
    "tiny_b": load_cjk_font(20, bold=True),
    "tiny": load_cjk_font(20, bold=False),
    "sub_9x16": load_cjk_font(29, bold=True),
    "sub_16x9": load_cjk_font(30, bold=True),
    "quote": load_cjk_font(42, bold=True, serif=True),
}


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with p.open("rb") as f:
        while chunk := f.read(1024 * 1024):
            h.update(chunk)
    return h.hexdigest()


def fmt_mmss(sec: float) -> str:
    s = max(0, int(round(sec)))
    return f"{s // 60:02d}:{s % 60:02d}"


def normalize_timeline(tl: dict) -> dict:
    tail_pad = float((tl.get("timing_rules") or {}).get("tail_pad_s", 1.05))
    top_beats = tl.get("beats") or []
    pages = tl.get("pages") or []

    if top_beats:
        norm_beats = []
        for b in top_beats:
            bid = b.get("beat_id") or b.get("id")
            pid = b.get("page") or b.get("page_id")
            bs = float(b["start_s"])
            be = float(b["end_s"])
            dur = round(float(b.get("duration_s") or (be - bs)), 3)
            txt = b.get("narration") or b.get("text") or ""
            nb = dict(b)
            nb.update({
                "id": bid,
                "beat_id": bid,
                "page": pid,
                "start_s": bs,
                "end_s": be,
                "duration_s": dur,
                "narration": txt,
                "text": txt,
            })
            norm_beats.append(nb)

        by_page: dict[str, list[dict]] = {}
        page_order: list[str] = []
        for nb in norm_beats:
            pid = nb["page"]
            if pid not in by_page:
                by_page[pid] = []
                page_order.append(pid)
            by_page[pid].append(nb)

        old_meta = {p["page_id"]: p for p in pages if "page_id" in p}
        rebuilt_pages = []
        prev_last_end = 0.0
        for idx, pid in enumerate(page_order):
            p_beats = by_page[pid]
            first_s = p_beats[0]["start_s"]
            last_e = p_beats[-1]["end_s"]
            r_start = 0.0 if idx == 0 else round((prev_last_end + first_s) / 2.0, 3)
            meta = dict(old_meta.get(pid, {"page_id": pid}))
            meta["page_id"] = pid
            meta["render_start_s"] = r_start
            meta["start_s"] = first_s
            meta["beats"] = p_beats
            rebuilt_pages.append(meta)
            prev_last_end = last_e

        explicit_total = float(tl.get("total_duration_s") or 0.0)
        min_needed = round(norm_beats[-1]["end_s"] + 0.25, 3)
        total_dur = explicit_total if explicit_total >= min_needed else round(norm_beats[-1]["end_s"] + tail_pad, 3)
        for idx, pg in enumerate(rebuilt_pages):
            pg["end_s"] = rebuilt_pages[idx + 1]["start_s"] if idx + 1 < len(rebuilt_pages) else total_dur

        page_map = {p["page_id"]: p for p in rebuilt_pages}
        raw_chapters = tl.get("chapters") or []
        synced_chapters = []
        for ch in raw_chapters:
            cpid = ch.get("page", "P01")
            cs = 0.0 if cpid == "P01" else float(page_map[cpid]["render_start_s"])
            ts = "00:00" if cpid == "P01" else fmt_mmss(cs)
            nc = dict(ch)
            nc["start_s"] = round(cs, 3)
            nc["timestamp"] = ts
            nc["label"] = f"{ts} {nc['title']}"
            synced_chapters.append(nc)

        tl = dict(tl)
        tl["beats"] = norm_beats
        tl["pages"] = rebuilt_pages
        tl["total_duration_s"] = total_dur
        if synced_chapters:
            tl["chapters"] = synced_chapters
            tl["chapters_copy_paste"] = "\n".join(c["label"] for c in synced_chapters)
        return tl

    return tl


def wrap_lines(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_w: int,
    balance: bool = False,
) -> list[str]:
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

    line_toks: list[list[str]] = []
    cur_toks: list[str] = []
    for tok in tokens:
        cand = "".join(cur_toks) + tok
        if not cur_toks or draw.textlength(cand, font=font) <= max_w:
            cur_toks.append(tok)
        else:
            line_toks.append(cur_toks)
            cur_toks = [tok]
    if cur_toks:
        line_toks.append(cur_toks)

    if balance and len(line_toks) == 2 and len("".join(line_toks[1])) <= 5 and len(tokens) >= 4:
        total_w = sum(draw.textlength(t, font=font) for t in tokens)
        best_k, best_diff = None, 1e9
        for k in range(1, len(tokens)):
            w1 = draw.textlength("".join(tokens[:k]), font=font)
            w2 = draw.textlength("".join(tokens[k:]), font=font)
            if w1 <= max_w and w2 <= max_w:
                diff = abs(w1 - total_w / 2.0)
                if diff < best_diff:
                    best_diff = diff
                    best_k = k
        if best_k is not None:
            return ["".join(tokens[:best_k]), "".join(tokens[best_k:])]
    elif not balance and len(line_toks) >= 2:
        while len(line_toks[-1]) < 3 and len("".join(line_toks[-1])) <= 2 and len(line_toks[-2]) > 4:
            moved = line_toks[-2].pop()
            line_toks[-1].insert(0, moved)

    return ["".join(lt) for lt in line_toks]


CARD_FILL_AUDIT_LOG: list[tuple[str, str, int, float, float]] = []


def draw_wrapped(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    x: int,
    y: int,
    max_w: int,
    fill: tuple,
    line_gap: int = 11,
    center_x: int | None = None,
    audit_tag: str | None = None,
) -> int:
    lines = wrap_lines(draw, text, font, max_w, balance=(center_x is not None))
    if audit_tag and lines:
        max_lw = max(draw.textlength(ln, font=font) for ln in lines)
        CARD_FILL_AUDIT_LOG.append((audit_tag, lines[0], max_w, max_lw, max_lw / max(1, max_w)))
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
    return Image.new("RGB", (target_w, target_h), (14, 18, 28))


def prepare_ken_burns_bg(photo_name: str, bw: int, bh: int, tint: tuple[int, int, int], overlay_alpha: float = 0.76) -> Image.Image:
    base = load_cover_image(ASSETS_DIR / photo_name, bw, bh).filter(ImageFilter.GaussianBlur(radius=1.8))
    arr = np.asarray(base, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    arr = 0.65 * arr + 0.35 * np.stack([lum, lum, lum], axis=-1)
    tint_arr = np.array(tint, dtype=np.float32).reshape((1, 1, 3))
    arr = arr * (1.0 - overlay_alpha) + tint_arr * overlay_alpha
    ys = np.linspace(0.0, 1.0, bh, dtype=np.float32).reshape((bh, 1, 1))
    vig = np.where(ys < 0.16, 0.72 + 0.28 * (ys / 0.16), 1.0)
    vig = np.where(ys > 0.74, vig * (1.0 - 0.42 * ((ys - 0.74) / 0.26)), vig)
    return Image.fromarray(np.clip(arr * vig, 0, 255).astype(np.uint8), "RGB")


def paste_rounded_photo(
    canvas: Image.Image,
    photo_name: str,
    box: tuple[int, int, int, int],
    radius: int = 16,
    border_color: tuple = (245, 188, 66, 205),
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
        draw.line(pts, fill=color + (75,), width=12, joint="curve")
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
    im = Image.new("RGBA", (24, 24), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([(1, 1), (23, 23)], fill=color + (120,))
    d.ellipse([(7, 7), (17, 17)], fill=(255, 255, 255, 255))
    return im.convert("RGB"), im.getchannel("A")


class CroppedLayer:
    __slots__ = ("rgb", "a", "x", "y", "empty")

    def __init__(self, rgba: Image.Image):
        a = rgba.getchannel("A")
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


class SchemeLBuilder:
    TOTAL_PAGES = 11

    def __init__(self, mode: str):
        assert mode in ("9x16", "16x9")
        self.mode = mode
        if mode == "9x16":
            self.W, self.H = 1080, 1920
            self.BW, self.BH = 1144, 2034
            self.SAFE_L, self.SAFE_R = 80, 948
            self.SUB_TOP, self.SUB_BOT = 1422, 1534
        else:
            self.W, self.H = 1920, 1080
            self.BW, self.BH = 2034, 1144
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
        stamp_text = "老雷拆暗账 · EP06"
        sw = int(draw.textlength(stamp_text, font=FONTS["stamp"])) + 44
        top_y = 46 if self.mode == "9x16" else 34
        draw.rounded_rectangle([(L, top_y), (L + sw, top_y + 44)], radius=10, fill=(18, 22, 32, 235), outline=accent + (230,), width=2)
        draw.ellipse([(L + 14, top_y + 16), (L + 26, top_y + 28)], fill=accent + (255,))
        draw.text((L + 34, top_y + 6), stamp_text, font=FONTS["stamp"], fill=(250, 245, 235, 255))

        ptxt = f"P{page_num:02d} / {self.TOTAL_PAGES:02d}"
        pw = int(draw.textlength(ptxt, font=FONTS["page_tag"])) + 28
        draw.rounded_rectangle([(R - pw, top_y + 2), (R, top_y + 42)], radius=9, fill=(18, 24, 34, 210), outline=(90, 105, 130, 160), width=1)
        draw.text((R - pw + 14, top_y + 8), ptxt, font=FONTS["page_tag"], fill=(185, 198, 220, 240))

        if self.mode == "9x16":
            if title:
                f_h = FONTS["h1"] if draw.textlength(title, font=FONTS["h1"]) <= self.SAFE_W else FONTS["h1_sm"]
                draw.text((L, 108), title, font=f_h, fill=(248, 250, 255, 255))
            if subtitle:
                draw.text((L, 166), subtitle, font=FONTS["kicker"], fill=(200, 210, 228, 225))
                draw.line([(L, 204), (R, 204)], fill=accent + (130,), width=2)
        else:
            if title:
                draw.text((L, 88), title, font=FONTS["h1"], fill=(248, 250, 255, 255))
            if subtitle:
                kw = draw.textlength(subtitle, font=FONTS["kicker"])
                draw.text((R - kw, 102), subtitle, font=FONTS["kicker"], fill=(200, 210, 228, 225))
            if title or subtitle:
                draw.line([(L, 148), (R, 148)], fill=accent + (130,), width=2)

    def make_subtitle(self, text: str, accent: tuple[int, int, int]) -> Image.Image:
        im = self.new_rgba()
        draw = ImageDraw.Draw(im)
        f_sub = FONTS["sub_9x16"] if self.mode == "9x16" else FONTS["sub_16x9"]
        max_tw = self.SAFE_W - 48
        lines = wrap_lines(draw, text, f_sub, max_tw, balance=True)
        band_h = self.SUB_BOT - self.SUB_TOP
        if len(lines) == 1:
            tw = int(draw.textlength(lines[0], font=f_sub))
            pw = min(self.SAFE_W, max(380, tw + 60))
            ph = 76 if self.mode == "9x16" else 72
            px = self.SAFE_CX - pw // 2
            py = self.SUB_TOP + (band_h - ph) // 2
            draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=16, fill=(10, 14, 22, 238), outline=accent + (215,), width=2)
            draw.rounded_rectangle([(px, py + 12), (px + 8, py + ph - 12)], radius=4, fill=accent + (255,))
            draw.text((self.SAFE_CX - tw / 2 + 4, py + 19), lines[0], font=f_sub, fill=(255, 252, 244, 255))
        else:
            pw = min(self.SAFE_W, 1380) if self.mode == "16x9" else self.SAFE_W
            ph = min(band_h - 4, 106)
            px = self.SAFE_CX - pw // 2
            py = self.SUB_TOP + 2
            draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=16, fill=(10, 14, 22, 240), outline=accent + (215,), width=2)
            draw.rounded_rectangle([(px, py + 14), (px + 8, py + ph - 14)], radius=4, fill=accent + (255,))
            for idx, ln in enumerate(lines[:2]):
                tw = draw.textlength(ln, font=f_sub)
                draw.text((self.SAFE_CX - tw / 2 + 4, py + 13 + idx * 42), ln, font=f_sub, fill=(255, 252, 244, 255))
        self.audit_alpha(f"subtitle:{text[:12]}", im)
        return im

    def build_backgrounds(self) -> dict[str, Image.Image]:
        specs = {
            "P01": ("l_xinhua_gate.jpg", (12, 14, 24), 0.74),
            "P02": ("l_beijing_fin_street.jpg", (11, 16, 26), 0.78),
            "P03": ("l_shopping_china.jpg", (12, 16, 24), 0.78),
            "P04": ("l_shenzhen_skyline.jpg", (13, 15, 25), 0.79),
            "P05": ("l_highspeed_china.jpg", (11, 16, 26), 0.79),
            "P06": ("l_shanghai_lujiazui.jpg", (9, 14, 24), 0.80),
            "P07": ("l_changan_ave.jpg", (11, 16, 25), 0.79),
            "P08": ("l_china_port.jpg", (10, 18, 22), 0.79),
            "P09": ("retail_street.jpg", (10, 20, 18), 0.78),
            "P10": ("h_bg_p08.jpg", (9, 12, 20), 0.84),
            "P11": ("l_tourism_china.jpg", (10, 15, 24), 0.68),
        }
        return {pid: prepare_ken_burns_bg(fn, self.BW, self.BH, tint, oa) for pid, (fn, tint, oa) in specs.items()}

    def build_p01(self) -> tuple[Image.Image, Image.Image]:
        gold, red, cyan = (248, 190, 62), (238, 68, 68), (72, 198, 255)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 1, "", "", gold)

        if self.mode == "9x16":
            tag = "2026.12 最高经济定调落地 · 2027 国家账本大换挡"
            tw = int(d1.textlength(tag, font=FONTS["body_b"])) + 44
            d1.rounded_rectangle([(CX - tw // 2, 238), (CX + tw // 2, 294)], radius=12, fill=(58, 18, 22, 230), outline=red + (235,), width=2)
            d1.text((CX - (tw - 44) / 2, 249), tag, font=FONTS["body_b"], fill=(255, 208, 200, 255))

            d1.rounded_rectangle([(L, 326), (R, 760)], radius=24, fill=(12, 16, 26, 232), outline=gold + (235,), width=3)
            d1.rectangle([(L, 358), (L + 12, 728)], fill=red + (255,))
            h1, h2 = "严盯AI抢饭碗", "告别撒钱补贴？"
            d1.text((CX - d1.textlength(h1, font=FONTS["hammer"]) / 2, 382), h1, font=FONTS["hammer"], fill=gold + (255,))
            d1.line([(L + 56, 514), (R - 56, 514)], fill=(95, 110, 140, 160), width=2)
            d1.text((CX - d1.textlength(h2, font=FONTS["hammer"]) / 2, 548), h2, font=FONTS["hammer"], fill=(255, 255, 255, 255))
            sub_h = "一边砸几万亿搞 AI 突围 · 一边把保饭碗写进最高公报"
            d1.text((CX - d1.textlength(sub_h, font=FONTS["body"]) / 2, 682), sub_h, font=FONTS["body"], fill=(195, 208, 230, 240))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 804), (R, 1365)], radius=22, fill=(14, 20, 32, 236), outline=cyan + (220,), width=2)
            paste_rounded_photo(l2, "l_beijing_great_hall.jpg", (L + 26, 830, R - 26, 1110), radius=14, border_color=cyan + (200,))
            d2.rounded_rectangle([(L + 44, 846), (L + 412, 888)], radius=8, fill=(12, 16, 24, 228), outline=gold + (220,), width=1)
            d2.text((L + 60, 853), "北京人民大会堂 · 12月9–10日定调", font=FONTS["small"], fill=gold + (255,))
            d2.text((L + 32, 1134), "2027 中国经济剧本换挡：两大破天荒信号", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            d2.rounded_rectangle([(L + 32, 1198), (CX - 12, 1334)], radius=14, fill=(44, 20, 26, 240), outline=red + (195,), width=2)
            d2.text((L + 54, 1214), "历史首次写入最高公报", font=FONTS["small"], fill=(235, 195, 195, 240))
            d2.text((L + 54, 1252), "监测AI冲击", font=FONTS["med_num"], fill=(255, 115, 115, 255))

            d2.rounded_rectangle([(CX + 12, 1198), (R - 32, 1334)], radius=14, fill=(24, 34, 52, 240), outline=gold + (195,), width=2)
            d2.text((CX + 34, 1214), "十五五“六张网”总投资", font=FONTS["small"], fill=(185, 198, 220, 240))
            d2.text((CX + 34, 1252), "26 万亿元", font=FONTS["med_num"], fill=gold + (255,))
        else:
            tag = "2026.12 中央经济工作会议深度拆解 · 2027 国家账本大换挡"
            tw = int(d1.textlength(tag, font=FONTS["body_b"])) + 52
            d1.rounded_rectangle([(CX - tw // 2, 108), (CX + tw // 2, 162)], radius=12, fill=(58, 18, 22, 232), outline=red + (235,), width=2)
            d1.text((CX - (tw - 52) / 2, 118), tag, font=FONTS["body_b"], fill=(255, 208, 200, 255))

            hx0, hx1 = CX - 680, CX + 680
            d1.rounded_rectangle([(hx0, 186), (hx1, 536)], radius=24, fill=(12, 16, 26, 234), outline=gold + (235,), width=3)
            d1.rectangle([(hx0, 216), (hx0 + 12, 506)], fill=red + (255,))
            h1, h2 = "严盯AI抢饭碗", "告别撒钱补贴？"
            d1.text((CX - d1.textlength(h1, font=FONTS["hammer_wide"]) / 2, 220), h1, font=FONTS["hammer_wide"], fill=gold + (255,))
            d1.line([(hx0 + 90, 338), (hx1 - 90, 338)], fill=(95, 110, 140, 160), width=2)
            d1.text((CX - d1.textlength(h2, font=FONTS["hammer_wide"]) / 2, 360), h2, font=FONTS["hammer_wide"], fill=(255, 255, 255, 255))
            sub_h = "一边砸几万亿搞人工智能突围 · 一边首次在最高定调里保普通人饭碗"
            d1.text((CX - d1.textlength(sub_h, font=FONTS["body"]) / 2, 474), sub_h, font=FONTS["body"], fill=(195, 208, 230, 240))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 562), (R, 880)], radius=22, fill=(14, 20, 32, 240), outline=cyan + (220,), width=2)
            paste_rounded_photo(l2, "l_beijing_great_hall.jpg", (L + 26, 586, L + 546, 856), radius=14, border_color=cyan + (200,))
            d2.rounded_rectangle([(L + 42, 602), (L + 408, 642)], radius=8, fill=(12, 16, 24, 228), outline=gold + (220,), width=1)
            d2.text((L + 58, 608), "北京人民大会堂 · 12月9–10日定调", font=FONTS["small"], fill=gold + (255,))

            rx = L + 582
            d2.text((rx, 594), "2027 中国经济剧本大换挡：两大破天荒信号", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            bw = (R - 32 - rx - 24) // 2
            d2.rounded_rectangle([(rx, 668), (rx + bw, 846)], radius=14, fill=(44, 20, 26, 240), outline=red + (195,), width=2)
            d2.text((rx + 26, 690), "历史首次单列写入最高公报", font=FONTS["small"], fill=(235, 195, 195, 240))
            d2.text((rx + 26, 738), "监测 AI 冲击就业", font=FONTS["med_num"], fill=(255, 115, 115, 255))

            bx2 = rx + bw + 24
            d2.rounded_rectangle([(bx2, 668), (R - 32, 846)], radius=14, fill=(24, 34, 52, 240), outline=gold + (195,), width=2)
            d2.text((bx2 + 26, 690), "十五五“六张网”新基建总投资", font=FONTS["small"], fill=(185, 198, 220, 240))
            d2.text((bx2 + 26, 738), "26 万亿元", font=FONTS["med_num"], fill=gold + (255,))

        self.audit_alpha("P01_1", l1)
        self.audit_alpha("P01_2", l2)
        return l1, l2

    def build_p02(self) -> tuple[Image.Image, Image.Image]:
        cyan, gold, green = (72, 198, 255), (248, 190, 62), (82, 232, 156)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 2, "一手公报实证：单列就业与措辞微调", "信源：新华社 2026-12-10 中央经济工作会议官方通稿全文", cyan)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 228), (R, 768)], radius=20, fill=(244, 239, 228, 246), outline=gold + (240,), width=3)
            d1.rounded_rectangle([(L, 228), (R, 286)], radius=18, fill=(26, 34, 48, 255))
            d1.rectangle([(L, 266), (R, 286)], fill=(26, 34, 48, 255))
            d1.text((L + 26, 241), "官方公报切片｜新华社北京 2026 年 12 月 10 日电（通稿原文）", font=FONTS["small"], fill=gold + (255,))
            d1.text((L + 30, 306), "《把实施扩大内需战略和就业优先战略", font=FONTS["card_title"], fill=(20, 24, 32, 255))
            d1.text((L + 30, 352), "  摆在突出位置 · 实施积极有为宏观政策》", font=FONTS["card_title"], fill=(20, 24, 32, 255))
            d1.line([(L + 30, 408), (R - 30, 408)], fill=(180, 172, 156, 255), width=2)

            d1.rounded_rectangle([(L + 30, 428), (R - 30, 568)], radius=12, fill=(255, 228, 130, 235), outline=(218, 148, 24, 255), width=2)
            d1.text((L + 48, 444), "原文实锤 ①：加强对人工智能就业影响的监测评估", font=FONTS["body_b"], fill=(22, 20, 18, 255))
            d1.text((L + 48, 496), "首次单列“强化就业优先政策”，要求有效应对 AI 冲击并构建就业友好型发展", font=FONTS["tiny_b"], fill=(55, 50, 42, 255))

            d1.rounded_rectangle([(L + 30, 588), (R - 30, 740)], radius=12, fill=(224, 242, 255, 245), outline=(36, 118, 198, 255), width=2)
            d1.text((L + 48, 606), "原文实锤 ②：提高劳动报酬和居民收入“两个比重”", font=FONTS["body_b"], fill=(16, 36, 62, 255))
            d1.text((L + 48, 658), "同步点名：深入整治“内卷式”竞争、加强外包领域治理、解决拖欠账款", font=FONTS["tiny_b"], fill=(42, 62, 86, 255))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 796), (R, 1384)], radius=20, fill=(14, 20, 32, 240), outline=cyan + (225,), width=2)
            paste_rounded_photo(l2, "pboc_hq.jpg", (L + 24, 820, R - 24, 1064), radius=12, border_color=cyan + (185,))
            d2.text((L + 28, 1084), "一删一加字重千钧：2027 财政与内需三大措辞微调", font=FONTS["body_b"], fill=gold + (255,))

            cols = [
                ("财政政策定调", "新增「有效」", "告别漫灌严查绩效", gold),
                ("消费以旧换新", "改为「优化」", "不再单纯逐年加码", cyan),
                ("预算改革硬招", "零基预算", "每笔钱重算投入产出", green),
            ]
            cw = (W_S - 56 - 28) // 3
            for i, (lbl, val, note, col) in enumerate(cols):
                cx = L + 28 + i * (cw + 14)
                d2.rounded_rectangle([(cx, 1136), (cx + cw, 1358)], radius=14, fill=(22, 30, 46, 245), outline=col + (200,), width=2)
                d2.text((cx + 16, 1156), lbl, font=FONTS["tiny_b"], fill=(185, 198, 220, 242))
                draw_wrapped(d2, val, FONTS["body_b"], cx + 16, 1206, cw - 28, col + (255,), line_gap=6)
                draw_wrapped(d2, note, FONTS["tiny"], cx + 16, 1286, cw - 28, (215, 224, 238, 238), line_gap=5)
        else:
            cw_half = (W_S - 32) // 2
            lx1 = L + cw_half
            rx0 = lx1 + 32

            d1.rounded_rectangle([(L, 174), (lx1, 880)], radius=20, fill=(244, 239, 228, 246), outline=gold + (240,), width=3)
            d1.rounded_rectangle([(L, 174), (lx1, 232)], radius=18, fill=(26, 34, 48, 255))
            d1.rectangle([(L, 212), (lx1, 232)], fill=(26, 34, 48, 255))
            d1.text((L + 26, 187), "官方公报切片｜新华社 2026.12.10 中央经济工作会议通稿", font=FONTS["small"], fill=gold + (255,))
            d1.text((L + 28, 256), "《扩大内需与就业优先并列突出位置》", font=FONTS["card_title"], fill=(20, 24, 32, 255))
            d1.line([(L + 28, 318), (lx1 - 28, 318)], fill=(180, 172, 156, 255), width=2)

            in_w = cw_half - 92
            d1.rounded_rectangle([(L + 28, 346), (lx1 - 28, 586)], radius=14, fill=(255, 228, 130, 235), outline=(218, 148, 24, 255), width=2)
            d1.text((L + 46, 370), "原文实锤 ①：监测评估 AI 就业影响并有效应对", font=FONTS["body_b"], fill=(22, 20, 18, 255))
            draw_wrapped(d1, "首次将“强化就业优先政策”单列部署，明确要求构建就业友好型发展方式，充分发挥中小微与服务业吸纳就业作用。", FONTS["body"], L + 46, 430, in_w, (48, 44, 36, 255), line_gap=10, audit_tag=f"{self.mode}:P02_1")

            d1.rounded_rectangle([(L + 28, 612), (lx1 - 28, 852)], radius=14, fill=(224, 242, 255, 245), outline=(36, 118, 198, 255), width=2)
            d1.text((L + 46, 636), "原文实锤 ②：提高劳动报酬和居民收入两个比重", font=FONTS["body_b"], fill=(16, 36, 62, 255))
            draw_wrapped(d1, "同步要求深入整治“内卷式”竞争、加强外包领域治理、深化欠薪治理，从源头护住普通人收入底座。", FONTS["body"], L + 46, 696, in_w, (36, 56, 82, 255), line_gap=10, audit_tag=f"{self.mode}:P02_2")

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 174), (R, 880)], radius=20, fill=(14, 20, 32, 240), outline=cyan + (225,), width=2)
            paste_rounded_photo(l2, "pboc_hq.jpg", (rx0 + 24, 198, R - 24, 520), radius=14, border_color=cyan + (185,))
            d2.text((rx0 + 28, 548), "一删一加字重千钧：2027 宏观措辞三大微调", font=FONTS["card_title_sm"], fill=gold + (255,))

            cols = [
                ("财政政策定调", "新增「有效」", "告别漫灌严查绩效", gold),
                ("消费以旧换新", "改为「优化」", "不再单纯逐年加码", cyan),
                ("预算改革硬招", "零基预算", "每笔钱重算投入产出", green),
            ]
            cw3 = (cw_half - 56 - 28) // 3
            for i, (lbl, val, note, col) in enumerate(cols):
                cx = rx0 + 28 + i * (cw3 + 14)
                d2.rounded_rectangle([(cx, 610), (cx + cw3, 852)], radius=14, fill=(22, 30, 46, 245), outline=col + (200,), width=2)
                d2.text((cx + 16, 634), lbl, font=FONTS["small"], fill=(185, 198, 220, 242))
                draw_wrapped(d2, val, FONTS["body_b"], cx + 16, 692, cw3 - 28, col + (255,), line_gap=6)
                draw_wrapped(d2, note, FONTS["tiny"], cx + 16, 776, cw3 - 28, (215, 224, 238, 238), line_gap=5)

        self.audit_alpha("P02_1", l1)
        self.audit_alpha("P02_2", l2)
        return l1, l2

    def render_p03(self, base_hdr: Image.Image, show_c1: bool, p1: float, show_c2: bool, p2: float) -> Image.Image:
        im = base_hdr.copy()
        d = ImageDraw.Draw(im)
        red, green, gold = (242, 82, 82), (72, 230, 152), (248, 190, 62)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        if self.mode == "9x16":
            if show_c1:
                d.rounded_rectangle([(L, 236), (R, 768)], radius=22, fill=(28, 16, 22, 242), outline=red + (230,), width=2)
                d.rounded_rectangle([(L + 28, 264), (L + 462, 312)], radius=8, fill=(78, 22, 28, 245))
                d.text((L + 44, 273), "旧抓手见顶 · 耐用品以旧换新触及存量天花板", font=FONTS["small"], fill=(255, 198, 198, 255))
                d.text((L + 32, 336), "国家统计局 2026 年 1–10 月商品零售额同比", font=FONTS["body"], fill=(228, 202, 206, 242))
                d.text((L + 32, 382), "商品 +0.9%", font=FONTS["big_num"], fill=red + (255,))
                d.text((L + 432, 404), "（10月社零仅+0.4%）", font=FONTS["body_b"], fill=gold + (255,))
                d.text((L + 32, 474), "边际递减：以旧换新拉动乘数从 2.3 倍退坡至 1.9 倍", font=FONTS["body"], fill=(248, 238, 240, 248))

                bar_max = W_S - 64
                bw = max(4, int(bar_max * 0.24 * min(1.0, max(0.0, p1))))
                d.rounded_rectangle([(L + 32, 548), (L + 32 + bar_max, 608)], radius=12, fill=(46, 28, 34, 220))
                if p1 > 0.01:
                    d.rounded_rectangle([(L + 32, 548), (L + 32 + bw, 608)], radius=12, fill=red + (245,))
                if p1 > 0.35:
                    d.text((L + 50, 563), "耐用品透支墙：冰箱彩电汽车换完一轮 5 年不再换", font=FONTS["small_b"], fill=(255, 245, 245, 255))
                d.text((L + 32, 636), "症结：单纯加码硬件补贴只是把明后年的需求提前借过来", font=FONTS["small"], fill=(225, 196, 202, 238))

            if show_c2:
                d.rounded_rectangle([(L, 808), (R, 1378)], radius=22, fill=(14, 28, 26, 244), outline=green + (235,), width=3)
                d.rounded_rectangle([(L + 28, 836), (L + 468, 884)], radius=8, fill=(18, 68, 48, 245))
                d.text((L + 44, 845), "新引擎爆发 · 没吃硬件补贴的服务消费狂飙", font=FONTS["small"], fill=(175, 255, 215, 255))
                d.text((L + 32, 908), "国家统计局 2026 年 1–10 月服务零售额同比", font=FONTS["body"], fill=(195, 224, 212, 242))
                d.text((L + 32, 954), "服务 +4.9%", font=FONTS["big_num"], fill=green + (255,))
                d.text((L + 432, 978), "（增速快了5倍多！）", font=FONTS["body_b"], fill=gold + (255,))
                d.text((L + 32, 1048), "公报点名培育：银发经济｜体验消费｜文旅康养｜家政", font=FONTS["body"], fill=(238, 248, 242, 250))

                bar_max = W_S - 64
                bw2 = max(4, int(bar_max * min(1.0, max(0.0, p2))))
                d.rounded_rectangle([(L + 32, 1122), (L + 32 + bar_max, 1182)], radius=12, fill=(24, 44, 38, 220))
                if p2 > 0.01:
                    d.rounded_rectangle([(L + 32, 1122), (L + 32 + bw2, 1182)], radius=12, fill=green + (248,))
                if p2 > 0.35:
                    d.text((L + 50, 1137), "高频不透支：网上服务零售增长 +5.0% 全面领跑内需！", font=FONTS["small_b"], fill=(10, 24, 18, 255))

                d.rounded_rectangle([(L + 32, 1218), (R - 32, 1344)], radius=14, fill=(18, 38, 32, 244), outline=gold + (195,), width=2)
                d.text((L + 52, 1238), "换挡真相：不再硬催大家换冰箱换车，", font=FONTS["body_b"], fill=(255, 250, 238, 255))
                d.text((L + 52, 1284), "稳住收入激活服务消费，才是拉动内需的永动机！", font=FONTS["body_b"], fill=gold + (255,))
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R
            if show_c1:
                d.rounded_rectangle([(lx0, 174), (lx1, 880)], radius=22, fill=(28, 16, 22, 242), outline=red + (230,), width=2)
                d.rounded_rectangle([(lx0 + 28, 202), (lx0 + 464, 250)], radius=8, fill=(78, 22, 28, 245))
                d.text((lx0 + 44, 211), "旧抓手见顶 · 耐用品以旧换新触及存量天花板", font=FONTS["small"], fill=(255, 198, 198, 255))
                d.text((lx0 + 32, 282), "2026 年 1–10 月全国商品零售额同比仅", font=FONTS["body"], fill=(228, 202, 206, 240))
                d.text((lx0 + 32, 336), "商品 +0.9%", font=FONTS["big_num_wide"], fill=red + (255,))
                draw_wrapped(d, "10 月单月社零增速降至 0.4%，以旧换新对社零的边际拉动乘数已从 2.3 倍退坡至 1.9 倍。", FONTS["body"], lx0 + 32, 438, cw - 64, (248, 238, 240, 248), line_gap=10, audit_tag=f"{self.mode}:P03_1")

                bar_max = cw - 64
                bw = max(4, int(bar_max * 0.24 * min(1.0, max(0.0, p1))))
                d.rounded_rectangle([(lx0 + 32, 558), (lx0 + 32 + bar_max, 618)], radius=12, fill=(46, 28, 34, 220))
                if p1 > 0.01:
                    d.rounded_rectangle([(lx0 + 32, 558), (lx0 + 32 + bw, 618)], radius=12, fill=red + (245,))
                if p1 > 0.35:
                    d.text((lx0 + 48, 573), "耐用品透支墙：家电汽车换完一轮 5 年内不再换", font=FONTS["small_b"], fill=(255, 245, 245, 255))
                draw_wrapped(d, "核心症结：耐用品补贴本质是提前透支未来换代需求，继续逐年加码的边际效用快速衰减。", FONTS["body"], lx0 + 32, 668, cw - 64, (225, 196, 202, 242), line_gap=10, audit_tag=f"{self.mode}:P03_1b")

            if show_c2:
                d.rounded_rectangle([(rx0, 174), (rx1, 880)], radius=22, fill=(14, 28, 26, 244), outline=green + (235,), width=3)
                d.rounded_rectangle([(rx0 + 28, 202), (rx0 + 468, 250)], radius=8, fill=(18, 68, 48, 245))
                d.text((rx0 + 44, 211), "新引擎爆发 · 没吃硬件补贴的服务消费狂飙", font=FONTS["small"], fill=(175, 255, 215, 255))
                d.text((rx0 + 32, 282), "2026 年 1–10 月全国服务零售额同比大涨", font=FONTS["body"], fill=(195, 224, 212, 242))
                d.text((rx0 + 32, 336), "服务 +4.9%", font=FONTS["big_num_wide"], fill=green + (255,))
                draw_wrapped(d, "增速足足是商品零售的 5 倍多！公报明确点名加快培育银发经济、体验消费、文旅康养与家政服务。", FONTS["body"], rx0 + 32, 438, cw - 64, (238, 248, 242, 250), line_gap=10, audit_tag=f"{self.mode}:P03_2")

                bar_max = cw - 64
                bw2 = max(4, int(bar_max * min(1.0, max(0.0, p2))))
                d.rounded_rectangle([(rx0 + 32, 558), (rx0 + 32 + bar_max, 618)], radius=12, fill=(24, 44, 38, 220))
                if p2 > 0.01:
                    d.rounded_rectangle([(rx0 + 32, 558), (rx0 + 32 + bw2, 618)], radius=12, fill=green + (248,))
                if p2 > 0.35:
                    d.text((rx0 + 48, 573), "高频真增量：网上服务零售 +5.0% 全面领跑！", font=FONTS["small_b"], fill=(10, 24, 18, 255))

                d.rounded_rectangle([(rx0 + 32, 658), (rx1 - 32, 842)], radius=14, fill=(18, 38, 32, 244), outline=gold + (195,), width=2)
                draw_wrapped(d, "换挡真相：不再硬催老百姓换冰箱换车，护住居民收入去释放服务消费潜力，才是内需永动机！", FONTS["body_b"], rx0 + 50, 690, cw - 100, gold + (255,), line_gap=12, audit_tag=f"{self.mode}:P03_2b")
        return im

    def build_p04(self) -> tuple[Image.Image, Image.Image]:
        amber, red, green, cyan = (248, 176, 58), (242, 82, 82), (72, 230, 152), (72, 198, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 4, "反常识二：为何同场严盯 AI、外包与内卷", "底层逻辑：破解“供强需弱”死循环，绝不让技术进步变成降薪裁员内卷", amber)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 236), (R, 742)], radius=22, fill=(16, 22, 34, 240), outline=amber + (225,), width=2)
            d1.text((L + 34, 266), "新华社会议侧记直指当前中国经济核心矛盾", font=FONTS["body"], fill=(190, 205, 228, 240))
            d1.text((L + 34, 320), "供强需弱", font=FONTS["hammer"], fill=amber + (255,))
            d1.text((L + 372, 356), "造货越强 · 越要保买单的人", font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
            d1.line([(L + 34, 444), (R - 34, 444)], fill=(75, 90, 118, 170), width=2)

            d1.rounded_rectangle([(L + 34, 474), (CX - 10, 706)], radius=16, fill=(36, 20, 26, 240), outline=red + (185,), width=2)
            d1.text((L + 54, 496), "必须堵死的内卷邪路", font=FONTS["small"], fill=(235, 195, 198, 240))
            d1.text((L + 54, 546), "AI+外包压薪", font=FONTS["med_num"], fill=red + (255,))
            d1.text((L + 54, 636), "裁白领打价格战吞噬购买力", font=FONTS["small"], fill=(235, 220, 220, 240))

            d1.rounded_rectangle([(CX + 10, 474), (R - 34, 706)], radius=16, fill=(16, 36, 30, 240), outline=green + (185,), width=2)
            d1.text((CX + 30, 496), "公报立下的分配硬规矩", font=FONTS["small"], fill=(195, 232, 212, 240))
            d1.text((CX + 30, 546), "提劳动报酬", font=FONTS["med_num"], fill=green + (255,))
            d1.text((CX + 30, 636), "构建就业友好型发展方式", font=FONTS["small"], fill=(215, 242, 228, 240))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 778), (R, 1378)], radius=22, fill=(14, 20, 32, 242), outline=cyan + (215,), width=2)
            paste_rounded_photo(l2, "datacenter.jpg", (L + 26, 804, R - 26, 1066), radius=14, border_color=cyan + (195,))
            d2.rounded_rectangle([(L + 44, 820), (L + 414, 862)], radius=8, fill=(12, 16, 24, 232), outline=amber + (220,), width=1)
            d2.text((L + 60, 827), "技术惠民底线 · 算力突围绝不以砸饭碗为代价", font=FONTS["tiny_b"], fill=amber + (255,))

            d2.text((L + 32, 1090), "三记组合拳同场出击：保住全社会工资底座", font=FONTS["card_title"], fill=(248, 190, 62, 255))
            draw_wrapped(
                d2,
                "• 一手监测应对 AI 抢岗位，一手严治劳务外包欠薪与低价内卷、清偿大企业拖欠中小企业账款——只有打工人兜里有钱，中国制造的货才有人买单！",
                FONTS["body"], L + 32, 1152, W_S - 64, (232, 242, 250, 248), line_gap=11, audit_tag=f"{self.mode}:P04_2",
            )
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            d1.rounded_rectangle([(lx0, 174), (lx1, 880)], radius=22, fill=(16, 22, 34, 240), outline=amber + (225,), width=2)
            d1.text((lx0 + 32, 208), "新华社会议侧记直指当前核心矛盾", font=FONTS["body"], fill=(190, 205, 228, 240))
            d1.text((lx0 + 32, 274), "供强需弱", font=FONTS["hammer_wide"], fill=amber + (255,))
            d1.text((lx0 + 362, 304), "造货越强越要护住买单人", font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
            d1.line([(lx0 + 32, 396), (lx1 - 32, 396)], fill=(75, 90, 118, 170), width=2)

            hw = (cw - 64 - 24) // 2
            d1.rounded_rectangle([(lx0 + 32, 434), (lx0 + 32 + hw, 710)], radius=16, fill=(36, 20, 26, 240), outline=red + (185,), width=2)
            d1.text((lx0 + 48, 464), "必须堵死的内卷邪路", font=FONTS["small"], fill=(235, 195, 198, 240))
            d1.text((lx0 + 48, 528), "AI+外包压薪", font=FONTS["med_num"], fill=red + (255,))
            d1.text((lx0 + 48, 628), "裁员打价格战吞噬购买力", font=FONTS["small"], fill=(235, 220, 220, 240))

            bx2 = lx0 + 32 + hw + 24
            d1.rounded_rectangle([(bx2, 434), (lx1 - 32, 710)], radius=16, fill=(16, 36, 30, 240), outline=green + (185,), width=2)
            d1.text((bx2 + 20, 464), "公报立下的分配硬规矩", font=FONTS["small"], fill=(195, 232, 212, 240))
            d1.text((bx2 + 20, 528), "提劳动报酬", font=FONTS["med_num"], fill=green + (255,))
            d1.text((bx2 + 20, 628), "构建就业友好型发展方式", font=FONTS["small"], fill=(215, 242, 228, 240))

            d1.text((lx0 + 32, 764), "坚持技术惠民 · 绝不让科技突破变成低价互砍", font=FONTS["body_b"], fill=amber + (255,))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 174), (rx1, 880)], radius=22, fill=(14, 20, 32, 242), outline=cyan + (220,), width=2)
            paste_rounded_photo(l2, "datacenter.jpg", (rx0 + 24, 198, rx1 - 24, 528), radius=14, border_color=cyan + (190,))
            d2.rounded_rectangle([(rx0 + 42, 214), (rx0 + 420, 256)], radius=8, fill=(12, 16, 24, 232), outline=amber + (220,), width=1)
            d2.text((rx0 + 58, 221), "算力突围与民生护盘并重 · 守住工资总底座", font=FONTS["small"], fill=amber + (255,))

            d2.text((rx0 + 32, 558), "三记组合拳同场出击：防止企业压薪自毁内需", font=FONTS["card_title_sm"], fill=(248, 190, 62, 255))
            draw_wrapped(
                d2,
                "• 一手监测应对 AI 就业冲击，一手加强外包领域治理、整治低价内卷并清偿中小企业欠款——只有守住普通人的工资单，全社会的产能才有人买单！",
                FONTS["body"], rx0 + 32, 622, cw - 64, (232, 242, 250, 248), line_gap=13, audit_tag=f"{self.mode}:P04_2",
            )

        self.audit_alpha("P04_1", l1)
        self.audit_alpha("P04_2", l2)
        return l1, l2

    def build_p05(self) -> tuple[Image.Image, Image.Image]:
        gold, cyan, green = (248, 190, 62), (72, 198, 255), (78, 232, 156)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 5, "反常识三：26 万亿“六张网”接棒大基建", "信源：中央经济工作会议两次点名 & 央视新闻 / 国家发改委规模测算", gold)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 234), (R, 796)], radius=22, fill=(14, 20, 32, 242), outline=gold + (230,), width=2)
            paste_rounded_photo(l1, "l_uhv_grid.jpg", (L + 26, 260, R - 26, 514), radius=14, border_color=gold + (200,))
            d1.rounded_rectangle([(L + 44, 276), (L + 412, 318)], radius=8, fill=(12, 16, 24, 232), outline=gold + (220,), width=1)
            d1.text((L + 60, 283), "新型电网与算力网 · 智能时代“新水电煤”", font=FONTS["small"], fill=gold + (255,))

            d1.text((L + 32, 534), "公报罕见两次点名：109项重大工程 + 六张网", font=FONTS["body_b"], fill=(210, 222, 240, 245))
            d1.text((L + 32, 584), "26 万亿元", font=FONTS["hammer"], fill=gold + (255,))
            d1.text((L + 436, 616), "十五五总投资盘子", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            d1.text((L + 32, 712), "2026 当年已投 7 万亿元 · 一处定任务、一处给信贷资金闭环", font=FONTS["small_b"], fill=cyan + (255,))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 824), (R, 1378)], radius=22, fill=(14, 22, 34, 244), outline=cyan + (225,), width=3)
            d2.text((L + 32, 852), "拆开“六张网”施工图：一头保就业，一头强底座", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            nets = [
                ("水网(>6万亿) + 地下管网", "重大引调水与老旧燃气供排水改造，沿线直接拉动县乡就业", gold),
                ("新型电网(>5万亿) + 物流网", "特高压配电微网消纳风光绿电，多式联运冷链直降企业物流费", green),
                ("算力网(4万亿) + 新通信网", "全国一体化算电协同与5G-A卫星网，催生百万级运维新岗位", cyan),
            ]
            for idx, (nt, nd, col) in enumerate(nets):
                ry = 918 + idx * 144
                d2.rounded_rectangle([(L + 28, ry), (R - 28, ry + 128)], radius=14, fill=(20, 30, 46, 242), outline=col + (210,), width=2)
                d2.text((L + 48, ry + 16), nt, font=FONTS["body_b"], fill=col + (255,))
                draw_wrapped(d2, nd, FONTS["small"], L + 48, ry + 64, W_S - 96, (230, 240, 250, 246), line_gap=6)
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            d1.rounded_rectangle([(lx0, 174), (lx1, 880)], radius=22, fill=(14, 20, 32, 242), outline=gold + (230,), width=2)
            paste_rounded_photo(l1, "l_uhv_grid.jpg", (lx0 + 24, 198, lx1 - 24, 504), radius=14, border_color=gold + (200,))
            d1.rounded_rectangle([(lx0 + 42, 214), (lx0 + 412, 256)], radius=8, fill=(12, 16, 24, 232), outline=gold + (220,), width=1)
            d1.text((lx0 + 58, 221), "新型电网与算力网 · 智能时代“新水电煤”", font=FONTS["small"], fill=gold + (255,))

            d1.text((lx0 + 32, 532), "公报罕见两次点名：109 项重大工程 + 六张网", font=FONTS["body_b"], fill=(210, 222, 240, 245))
            d1.text((lx0 + 32, 594), "26 万亿元", font=FONTS["hammer_wide"], fill=gold + (255,))
            d1.text((lx0 + 420, 626), "十五五总投资规模", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            draw_wrapped(
                d1,
                "• 2026 当年已投 7 万亿元：公报一处在扩大内需定任务、一处在货币政策给信贷资金，彻底告别传统铺摊子基建。",
                FONTS["body"], lx0 + 32, 720, cw - 64, (224, 238, 250, 248), line_gap=11, audit_tag=f"{self.mode}:P05_1",
            )

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 174), (rx1, 880)], radius=22, fill=(14, 22, 34, 244), outline=cyan + (225,), width=3)
            d2.text((rx0 + 32, 206), "拆开“六张网”施工图：稳就业 + 强底座", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            nets = [
                ("01 水网(超6万亿) + 城市地下管网", "重大引调水防洪与城市燃气供排水老旧管网改造，直接拉动沿线县乡庞大工程就业。", gold),
                ("02 新型电网(超5万亿) + 现代物流网", "特高压与智能微网消纳风光绿电，国家物流枢纽与冷链设施持续压降实体流通成本。", green),
                ("03 算力网(4万亿) + 新一代通信网", "全国一体化算电协同与5G-A卫星互联网，预计催生算力运维与训练师等百万级新岗位。", cyan),
            ]
            for idx, (nt, nd, col) in enumerate(nets):
                ry = 278 + idx * 192
                d2.rounded_rectangle([(rx0 + 28, ry), (rx1 - 28, ry + 172)], radius=16, fill=(20, 30, 46, 242), outline=col + (210,), width=2)
                d2.text((rx0 + 48, ry + 20), nt, font=FONTS["body_b"], fill=col + (255,))
                draw_wrapped(d2, nd, FONTS["body"], rx0 + 48, ry + 72, cw - 96, (230, 240, 250, 248), line_gap=10, audit_tag=f"{self.mode}:P05_2_{idx}")

        self.audit_alpha("P05_1", l1)
        self.audit_alpha("P05_2", l2)
        return l1, l2

    def get_p06_arcs(self) -> list[tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[int, int, int]]]:
        gold, red, cyan, green = (248, 190, 62), (244, 85, 95), (72, 202, 255), (78, 232, 156)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        if self.mode == "9x16":
            return [
                ((CX + 260, 345), (R - 52, 455), (CX + 294, 686), red),
                ((CX + 294, 930), (R - 52, 1155), (CX + 262, 1270), cyan),
                ((CX - 262, 1270), (L + 53, 1155), (CX - 291, 930), green),
                ((CX - 291, 686), (L + 53, 455), (CX - 262, 345), gold),
            ]
        else:
            return [
                ((CX + 300, 258), (R - 180, 260), (R - 270, 424), red),
                ((R - 270, 628), (R - 180, 795), (CX + 300, 795), cyan),
                ((CX - 300, 795), (L + 180, 795), (L + 270, 628), green),
                ((L + 270, 424), (L + 180, 260), (CX - 300, 258), gold),
            ]

    def render_p06(self, base_hdr: Image.Image, step: int, step_prog: float) -> Image.Image:
        im = base_hdr.copy()
        d = ImageDraw.Draw(im)
        gold, red, cyan, green = (248, 190, 62), (244, 85, 95), (72, 202, 255), (78, 232, 156)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        cy = 808 if self.mode == "9x16" else 526

        for r, a in ((108, 36), (94, 90)):
            d.ellipse([(CX - r, cy - r), (CX + r, cy + r)], outline=gold + (a,), width=2)
        d.ellipse([(CX - 84, cy - 84), (CX + 84, cy + 84)], fill=(16, 22, 36, 245), outline=gold + (240,), width=3)
        d.text((CX - d.textlength("内需护盘", font=FONTS["body_b"]) / 2, cy - 38), "内需护盘", font=FONTS["body_b"], fill=gold + (255,))
        d.text((CX - d.textlength("换挡闭环", font=FONTS["body_b"]) / 2, cy + 4), "换挡闭环", font=FONTS["body_b"], fill=(255, 255, 255, 255))

        def draw_node(box, badge, title, desc, col, alpha_scale=1.0):
            x0, y0, x1, y1 = box
            s = min(1.0, max(0.0, alpha_scale))
            if s <= 0.02:
                return
            a = int(242 * s)
            d.rounded_rectangle([(x0, y0), (x1, y1)], radius=18, fill=(15, 22, 35, a), outline=col + (int(240 * s),), width=3)
            bw = int(d.textlength(badge, font=FONTS["small"])) + 26
            d.rounded_rectangle([(x0 + 18, y0 + 18), (x0 + 18 + bw, y0 + 56)], radius=8, fill=col + (int(235 * s),))
            d.text((x0 + 31, y0 + 23), badge, font=FONTS["small"], fill=(12, 16, 24, int(255 * s)))
            draw_wrapped(d, title, FONTS["body_b"], x0 + 20, y0 + 72, (x1 - x0) - 36, (255, 255, 255, int(255 * s)), line_gap=6)
            draw_wrapped(d, desc, FONTS["tiny"], x0 + 20, y1 - 56, (x1 - x0) - 36, (195, 208, 228, int(240 * s)), line_gap=4)

        if self.mode == "9x16":
            boxes = [
                (CX - 260, 242, CX + 260, 434),
                (CX + 104, 690, R, 926),
                (CX - 260, 1180, CX + 260, 1372),
                (L, 690, CX - 104, 926),
            ]
        else:
            boxes = [
                (CX - 300, 172, CX + 300, 348),
                (R - 540, 426, R, 628),
                (CX - 300, 704, CX + 300, 880),
                (L, 426, L + 540, 628),
            ]

        arcs = self.get_p06_arcs()
        nodes_meta = [
            ("#01 硬件补贴见顶", "换新乘数退坡至 1.9 倍", "耐用品存量透支商品仅增0.9%", gold),
            ("#02 AI内卷伤工资", "外包与低价战挤压岗位", "动摇支撑内需的居民工资底座", red),
            ("#03 政策换挡护收入", "监测AI冲击+反内卷清欠", "提高劳动报酬与养老金真收入", cyan),
            ("#04 26万亿促服务", "六张网稳岗增收兜底气", "引爆4.9%高增长服务新消费", green),
        ]

        if step >= 1:
            p = step_prog if step == 1 else 1.0
            draw_node(boxes[0], *nodes_meta[0], min(1.0, p * 2.5))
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

    def build_p07(self) -> tuple[Image.Image, Image.Image]:
        cyan, green, gold = (72, 198, 255), (72, 230, 152), (248, 190, 62)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 7, "配套弹药：降准降息与统一大市场铁规", "资金与制度双轮护航 · 既给充裕低息资金，又立优胜劣汰硬规矩", gold)

        t_cyn = "• 公报定调“适度宽松的货币政策”，明确综合运用降准降息保持流动性充裕；引导金融机构定向加大对科技创新、“六张网”建设、民营中小微企业与服务消费的信贷支持。"
        t_grn = "• 正式出台实施全国统一大市场建设“一个条例、三张清单”，破除地方保护与区域分割；深入整治低价“内卷式”竞争，坚持优质优价，有效解决大企业拖欠中小企业账款顽疾。"

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 250), (R, 772)], radius=22, fill=(14, 24, 38, 242), outline=cyan + (235,), width=3)
            d1.rounded_rectangle([(L + 32, 282), (L + 236, 336)], radius=10, fill=cyan + (245,))
            d1.text((L + 54, 291), "资金输血端", font=FONTS["body_b"], fill=(10, 18, 28, 255))
            d1.text((L + 258, 290), "综合运用「降准降息」精准滴灌", font=FONTS["card_title"], fill=(215, 242, 255, 255))
            d1.line([(L + 32, 366), (R - 32, 366)], fill=(48, 88, 128, 190), width=2)
            draw_wrapped(d1, t_cyn, FONTS["body"], L + 34, 398, W_S - 68, (230, 242, 252, 248), line_gap=14, audit_tag=f"{self.mode}:P07_1")
            d1.rounded_rectangle([(L + 34, 654), (R - 34, 736)], radius=12, fill=(20, 36, 56, 240), outline=gold + (185,), width=1)
            d1.text((L + 54, 678), "信贷风向标：钱重点流向科创、六张网、民企与服务业！", font=FONTS["body_b"], fill=gold + (255,))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 814), (R, 1362)], radius=22, fill=(14, 34, 28, 242), outline=green + (235,), width=3)
            d2.rounded_rectangle([(L + 32, 846), (L + 236, 900)], radius=10, fill=green + (245,))
            d2.text((L + 54, 855), "制度破壁端", font=FONTS["body_b"], fill=(10, 22, 16, 255))
            d2.text((L + 258, 854), "统一大市场「一个条例、三张清单」", font=FONTS["card_title"], fill=(190, 255, 220, 255))
            d2.line([(L + 32, 930), (R - 32, 930)], fill=(48, 110, 86, 190), width=2)
            draw_wrapped(d2, t_grn, FONTS["body"], L + 34, 962, W_S - 68, (228, 248, 238, 248), line_gap=14, audit_tag=f"{self.mode}:P07_2")
            d2.rounded_rectangle([(L + 34, 1244), (R - 34, 1326)], radius=12, fill=(20, 50, 40, 240), outline=green + (195,), width=1)
            d2.text((L + 54, 1268), "竞争新规矩：淘汰赔本赚吆喝内卷，让优质优价者胜出！", font=FONTS["body_b"], fill=(185, 255, 218, 255))
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            d1.rounded_rectangle([(lx0, 184), (lx1, 876)], radius=22, fill=(14, 24, 38, 242), outline=cyan + (235,), width=3)
            d1.rounded_rectangle([(lx0 + 32, 218), (lx0 + 236, 274)], radius=10, fill=cyan + (245,))
            d1.text((lx0 + 54, 228), "资金输血端", font=FONTS["body_b"], fill=(10, 18, 28, 255))
            d1.text((lx0 + 256, 226), "综合运用「降准降息」滴灌", font=FONTS["card_title"], fill=(215, 242, 255, 255))
            d1.line([(lx0 + 32, 308), (lx1 - 32, 308)], fill=(48, 88, 128, 190), width=2)
            draw_wrapped(d1, t_cyn, FONTS["body"], lx0 + 36, 354, cw - 72, (230, 242, 252, 248), line_gap=15, audit_tag=f"{self.mode}:P07_1")
            d1.rounded_rectangle([(lx0 + 36, 728), (lx1 - 36, 832)], radius=14, fill=(20, 36, 56, 240), outline=gold + (185,), width=2)
            d1.text((lx0 + 56, 762), "信贷风向标：重点流向科创、六张网、民企与服务业！", font=FONTS["body_b"], fill=gold + (255,))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 184), (rx1, 876)], radius=22, fill=(14, 34, 28, 242), outline=green + (235,), width=3)
            d2.rounded_rectangle([(rx0 + 32, 218), (rx0 + 236, 274)], radius=10, fill=green + (245,))
            d2.text((rx0 + 54, 228), "制度破壁端", font=FONTS["body_b"], fill=(10, 22, 16, 255))
            d2.text((rx0 + 256, 226), "统一大市场「一例三单」", font=FONTS["card_title"], fill=(190, 255, 220, 255))
            d2.line([(rx0 + 32, 308), (rx1 - 32, 308)], fill=(48, 110, 86, 190), width=2)
            draw_wrapped(d2, t_grn, FONTS["body"], rx0 + 36, 354, cw - 72, (228, 248, 238, 248), line_gap=15, audit_tag=f"{self.mode}:P07_2")
            d2.rounded_rectangle([(rx0 + 36, 728), (rx1 - 36, 832)], radius=14, fill=(20, 50, 40, 240), outline=green + (195,), width=2)
            d2.text((rx0 + 56, 762), "竞争新规矩：严治低价内卷与欠款，优质优价胜出！", font=FONTS["body_b"], fill=(185, 255, 218, 255))

        self.audit_alpha("P07_1", l1)
        self.audit_alpha("P07_2", l2)
        return l1, l2

    def build_p08(self) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
        gold, green, cyan = (248, 190, 62), (72, 232, 156), (82, 206, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l0 = self.new_rgba()
        d0 = ImageDraw.Draw(l0)
        self.draw_header(d0, 8, "2027 企业行动指南：三大确定性风口", "行动指南（企业篇）· 紧跟国家准财政资金与高增长服务内需", gold)
        if self.mode == "9x16":
            d0.rounded_rectangle([(L, 480), (R, 1060)], radius=26, fill=(14, 20, 32, 242), outline=gold + (240,), width=3)
            t0 = "国家资金闸门已换挡"
            t1 = "2027 做企业抓哪 3 个真机会？"
            d0.text((CX - d0.textlength(t0, font=FONTS["med_num"]) / 2, 560), t0, font=FONTS["med_num"], fill=gold + (255,))
            d0.line([(L + 70, 658), (R - 70, 658)], fill=(85, 105, 138, 180), width=2)
            d0.text((CX - d0.textlength(t1, font=FONTS["card_title"]) / 2, 696), t1, font=FONTS["card_title"], fill=(255, 255, 255, 255))
            draw_wrapped(
                d0,
                "告别单纯赌硬件补贴与低价死卷——紧盯“26 万亿新基建民企分包 + 4.9% 高增长服务业 + 就业友好型行业 AI”三大顺风口。",
                FONTS["body"], L + 48, 792, W_S - 96, (215, 228, 245, 245), line_gap=14, center_x=CX,
            )
        else:
            bx0, bx1 = CX - 660, CX + 660
            d0.rounded_rectangle([(bx0, 260), (bx1, 790)], radius=26, fill=(14, 20, 32, 242), outline=gold + (240,), width=3)
            t0 = "国家资金闸门已换挡 · 2027 企业三大确定性风口"
            d0.text((CX - d0.textlength(t0, font=FONTS["med_num"]) / 2, 348), t0, font=FONTS["med_num"], fill=gold + (255,))
            d0.line([(bx0 + 90, 452), (bx1 - 90, 452)], fill=(85, 105, 138, 180), width=2)
            draw_wrapped(
                d0,
                "告别赔本赚吆喝的硬件价格战，顺着中央经济工作会议指明的信贷与财政流向，卡位“六张网配套分包、银发文旅体验服务、就业友好型行业 AI”三大主航道。",
                FONTS["body_b"], bx0 + 72, 506, (bx1 - bx0) - 144, (235, 242, 252, 248), line_gap=18, center_x=CX,
            )

        cards = [
            (
                "01",
                "切入 26 万亿「六张网民企配套分包」",
                "公报明确“支持民营企业参与国家重大项目”并定向给信贷；聚焦配电网数字化改造、老旧地下管网传感监测与算力中心液冷运维，拿高确定性订单。",
                gold,
            ),
            (
                "02",
                "跳出硬件死卷，深耕「银发文旅与品质家政」",
                "服务零售增速是商品的 5 倍多！顺应“优质优价”反内卷与清欠账款政策，布局社区适老化改造、银发慢病康养、沉浸文旅体验与标准化品质家政。",
                green,
            ),
            (
                "03",
                "打造帮一线提效增收的「就业友好型 AI」",
                "规避严查下的违规劳务外包与纯裁员噱头软件；去做帮工人提效、帮工厂巡检排障、帮中小微门店降获客与物流成本的人机协同工具，一路政策绿灯。",
                cyan,
            ),
        ]

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 8, "2027 企业行动指南：三大确定性风口", "行动指南（企业篇）· 紧跟国家准财政资金与高增长服务内需", gold)

        if self.mode == "9x16":
            def make_ent_card_v(draw, y0, y1, num, title, desc, accent_c, tag_id):
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=20, fill=(16, 24, 36, 242), outline=accent_c + (230,), width=3)
                draw.rounded_rectangle([(L + 28, y0 + 26), (L + 118, y0 + 94)], radius=12, fill=accent_c + (245,))
                draw.text((L + 49, y0 + 34), num, font=FONTS["card_title"], fill=(12, 18, 24, 255))
                draw.text((L + 142, y0 + 36), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw_wrapped(draw, desc, FONTS["body"], L + 32, y0 + 116, W_S - 64, (226, 238, 248, 248), line_gap=10, audit_tag=tag_id)

            make_ent_card_v(d1, 242, 588, *cards[0], f"{self.mode}:P08_1")
            l2 = l1.copy()
            make_ent_card_v(ImageDraw.Draw(l2), 620, 966, *cards[1], f"{self.mode}:P08_2")
            l3 = l2.copy()
            make_ent_card_v(ImageDraw.Draw(l3), 998, 1356, *cards[2], f"{self.mode}:P08_3")
        else:
            cw3 = (W_S - 48) // 3
            short_titles = ["26万亿六张网配套", "银发文旅与品质家政", "就业友好型行业AI"]

            def make_ent_card_h(draw, idx, num, _, desc, accent_c, tag_id):
                cx0 = L + idx * (cw3 + 24)
                cx1 = cx0 + cw3
                draw.rounded_rectangle([(cx0, 184), (cx1, 876)], radius=22, fill=(16, 24, 36, 242), outline=accent_c + (230,), width=3)
                draw.rounded_rectangle([(cx0 + 26, 214), (cx0 + 114, 282)], radius=12, fill=accent_c + (245,))
                draw.text((cx0 + 47, 222), num, font=FONTS["card_title"], fill=(12, 18, 24, 255))
                draw.text((cx0 + 132, 226), short_titles[idx], font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw.line([(cx0 + 26, 314), (cx1 - 26, 314)], fill=(56, 82, 112, 185), width=2)
                draw_wrapped(draw, desc, FONTS["body"], cx0 + 28, 348, cw3 - 56, (226, 238, 248, 248), line_gap=14, audit_tag=tag_id)

            make_ent_card_h(d1, 0, *cards[0], f"{self.mode}:P08_1")
            l2 = l1.copy()
            make_ent_card_h(ImageDraw.Draw(l2), 1, *cards[1], f"{self.mode}:P08_2")
            l3 = l2.copy()
            make_ent_card_h(ImageDraw.Draw(l3), 2, *cards[2], f"{self.mode}:P08_3")

        self.audit_alpha("P08_0", l0)
        self.audit_alpha("P08_1", l1)
        self.audit_alpha("P08_2", l2)
        self.audit_alpha("P08_3", l3)
        return l0, l1, l2, l3

    def build_p09(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        green, gold, cyan = (72, 232, 156), (248, 190, 62), (82, 206, 255)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 9, "2027 个人行动指南：三个换挡真机会", "行动指南（个人篇）· 饭碗升级与降准降息周期家庭资产配置", green)

        cards = [
            (
                "01",
                "转型「懂 AI 工具 + 现场实操」复合岗",
                "远离易被替代的纯文字搬运与挂靠外包岗；切入算力中心运维、AI 训练师与新型电网管网数字化技工——仅张家口怀来一地算力相关年用工缺口就达 8000 人。",
                green,
            ),
            (
                "02",
                "深耕机器替代不了的「真人温度服务」",
                "随养老金、育儿支持与居民劳动报酬比重提高，老年慢病康复陪护师、定制研学领队、身心健康管理等面对面专业服务，机器越普及、真人溢价越高。",
                gold,
            ),
            (
                "03",
                "降息周期配置「高股息公用 + 硬科技杠铃」",
                "适度宽松降准降息周期下存款利率继续下行，别把钱全死存定期；一端配受益于六张网与顺价改革的高股息电网水务龙头，一端配科技创新自主硬资产。",
                cyan,
            ),
        ]

        if self.mode == "9x16":
            def make_per_card_v(draw, y0, y1, num, title, desc, accent_c, tag_id):
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=20, fill=(14, 30, 26, 242), outline=accent_c + (230,), width=3)
                draw.rounded_rectangle([(L + 28, y0 + 26), (L + 118, y0 + 94)], radius=12, fill=accent_c + (245,))
                draw.text((L + 49, y0 + 34), num, font=FONTS["card_title"], fill=(10, 20, 16, 255))
                draw.text((L + 142, y0 + 36), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw_wrapped(draw, desc, FONTS["body"], L + 32, y0 + 116, W_S - 64, (220, 244, 232, 248), line_gap=10, audit_tag=tag_id)

            make_per_card_v(d1, 242, 588, *cards[0], f"{self.mode}:P09_1")
            l2 = l1.copy()
            make_per_card_v(ImageDraw.Draw(l2), 620, 966, *cards[1], f"{self.mode}:P09_2")
            l3 = l2.copy()
            make_per_card_v(ImageDraw.Draw(l3), 998, 1356, *cards[2], f"{self.mode}:P09_3")
        else:
            cw3 = (W_S - 48) // 3
            short_titles = ["AI+现场实操复合岗", "高溢价真人温度服务", "高股息+硬科技杠铃"]

            def make_per_card_h(draw, idx, num, _, desc, accent_c, tag_id):
                cx0 = L + idx * (cw3 + 24)
                cx1 = cx0 + cw3
                draw.rounded_rectangle([(cx0, 184), (cx1, 876)], radius=22, fill=(14, 30, 26, 242), outline=accent_c + (230,), width=3)
                draw.rounded_rectangle([(cx0 + 26, 214), (cx0 + 114, 282)], radius=12, fill=accent_c + (245,))
                draw.text((cx0 + 47, 222), num, font=FONTS["card_title"], fill=(10, 20, 16, 255))
                draw.text((cx0 + 132, 226), short_titles[idx], font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw.line([(cx0 + 26, 314), (cx1 - 26, 314)], fill=(52, 96, 82, 185), width=2)
                draw_wrapped(draw, desc, FONTS["body"], cx0 + 28, 348, cw3 - 56, (220, 244, 232, 248), line_gap=14, audit_tag=tag_id)

            make_per_card_h(d1, 0, *cards[0], f"{self.mode}:P09_1")
            l2 = l1.copy()
            make_per_card_h(ImageDraw.Draw(l2), 1, *cards[1], f"{self.mode}:P09_2")
            l3 = l2.copy()
            make_per_card_h(ImageDraw.Draw(l3), 2, *cards[2], f"{self.mode}:P09_3")

        self.audit_alpha("P09_1", l1)
        self.audit_alpha("P09_2", l2)
        self.audit_alpha("P09_3", l3)
        return l1, l2, l3

    def build_p10(self) -> tuple[Image.Image, Image.Image]:
        gold, green, cyan = (250, 196, 66), (78, 232, 156), (82, 206, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        items = [
            (
                "标尺 01",
                "消费看服务不看旧补贴，银发康养长坡厚雪",
                "耐用品换新边际乘数已退坡至 1.9 倍；前 10 月服务零售大涨 4.9%，银发经济、体验文旅、康养与品质家政才是未来五年真增量。",
                gold,
            ),
            (
                "标尺 02",
                "投资紧跟 26 万亿六张网与反内卷优质龙头",
                "财政加“有效”二字后巨资定向流向水网、电网、算力网等六张网；配合统一大市场“一例三单”，远离低价死卷，抱紧优质优价现金奶牛。",
                green,
            ),
            (
                "标尺 03",
                "饭碗避开纯线上搬运，扎进人机协同护城河",
                "最高层首次监测 AI 就业冲击并整治外包乱象；个人择业向“懂 AI 工具 + 现场物理实操”或“高温度真人专业服务”两端果断迁移。",
                cyan,
            ),
        ]

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 10, "建议先收藏 · 2027 经济换挡 3 把标尺", "一图流认知备忘卡｜做生意选赛道、换工作与家庭理财前拿出来对照", gold)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 232), (R, 1382)], radius=26, fill=(11, 15, 24, 248), outline=gold + (255,), width=4)
            d1.rounded_rectangle([(L + 4, 236), (R - 4, 336)], radius=22, fill=gold + (255,))
            hdr = "★ 读懂 2027 中国经济换挡的 3 把财富标尺 ★"
            d1.text((CX - d1.textlength(hdr, font=FONTS["card_title"]) / 2, 265), hdr, font=FONTS["card_title"], fill=(14, 16, 22, 255))

            card_x0, card_x1 = L + 28, R - 28
            inner_w = (card_x1 - card_x0) - 44

            for i in (0, 1):
                tag, ttl, body, col = items[i]
                cy = 358 + i * 288
                d1.rounded_rectangle([(card_x0, cy), (card_x1, cy + 266)], radius=18, fill=(20, 27, 42, 245), outline=col + (215,), width=2)
                d1.rounded_rectangle([(card_x0 + 22, cy + 20), (card_x0 + 160, cy + 66)], radius=10, fill=col + (245,))
                d1.text((card_x0 + 40, cy + 27), tag, font=FONTS["body_b"], fill=(12, 16, 24, 255))
                d1.text((card_x0 + 176, cy + 26), ttl, font=FONTS["body_b"], fill=(255, 255, 255, 255))
                d1.line([(card_x0 + 22, cy + 84), (card_x1 - 22, cy + 84)], fill=(65, 80, 108, 180), width=1)
                draw_wrapped(d1, body, FONTS["body"], card_x0 + 22, cy + 104, inner_w, (224, 234, 248, 248), line_gap=12, audit_tag=f"{self.mode}:P10_{i+1}")

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            tag, ttl, body, col = items[2]
            cy = 358 + 2 * 288
            d2.rounded_rectangle([(card_x0, cy), (card_x1, cy + 266)], radius=18, fill=(20, 27, 42, 245), outline=col + (215,), width=2)
            d2.rounded_rectangle([(card_x0 + 22, cy + 20), (card_x0 + 160, cy + 66)], radius=10, fill=col + (245,))
            d2.text((card_x0 + 40, cy + 27), tag, font=FONTS["body_b"], fill=(12, 16, 24, 255))
            d2.text((card_x0 + 176, cy + 26), ttl, font=FONTS["body_b"], fill=(255, 255, 255, 255))
            d2.line([(card_x0 + 22, cy + 84), (card_x1 - 22, cy + 84)], fill=(65, 80, 108, 180), width=1)
            draw_wrapped(d2, body, FONTS["body"], card_x0 + 22, cy + 104, inner_w, (224, 234, 248, 248), line_gap=12, audit_tag=f"{self.mode}:P10_3")

            d2.rounded_rectangle([(card_x0, 1228), (card_x1, 1356)], radius=16, fill=(48, 18, 24, 248), outline=gold + (250,), width=3)
            f1 = "★ 建议先点收藏随时对照 · 顺手给老雷点个关注 ★"
            d2.text((CX - d2.textlength(f1, font=FONTS["body_b"]) / 2, 1246), f1, font=FONTS["body_b"], fill=gold + (255,))
            f2 = "明年全国两会与每轮重磅政策细则落地，老雷第一时间替你拆真账"
            d2.text((CX - d2.textlength(f2, font=FONTS["small_b"]) / 2, 1298), f2, font=FONTS["small_b"], fill=(255, 236, 232, 255))
        else:
            d1.rounded_rectangle([(L, 170), (R, 882)], radius=26, fill=(11, 15, 24, 248), outline=gold + (255,), width=4)
            d1.rounded_rectangle([(L + 4, 174), (R - 4, 258)], radius=22, fill=gold + (255,))
            hdr = "★ 2027 中国经济剧本大换挡 · 看清资金流向的 3 把财富行动标尺 ★"
            d1.text((CX - d1.textlength(hdr, font=FONTS["card_title"]) / 2, 196), hdr, font=FONTS["card_title"], fill=(14, 16, 22, 255))

            gap = 24
            cw3 = (W_S - 56 - 2 * gap) // 3
            short_ttls = ["消费看服务不看旧补贴", "紧跟26万亿与反内卷", "扎进人机协同护城河"]

            for i in (0, 1):
                tag, _, body, col = items[i]
                cx0 = L + 28 + i * (cw3 + gap)
                cx1 = cx0 + cw3
                d1.rounded_rectangle([(cx0, 282), (cx1, 720)], radius=18, fill=(20, 27, 42, 245), outline=col + (215,), width=2)
                d1.rounded_rectangle([(cx0 + 22, 306), (cx0 + 156, 352)], radius=10, fill=col + (245,))
                d1.text((cx0 + 38, 313), tag, font=FONTS["body_b"], fill=(12, 16, 24, 255))
                d1.text((cx0 + 170, 313), short_ttls[i], font=FONTS["body_b"], fill=col + (255,))
                d1.line([(cx0 + 22, 374), (cx1 - 22, 374)], fill=(65, 80, 108, 180), width=1)
                draw_wrapped(d1, body, FONTS["body"], cx0 + 24, 404, cw3 - 48, (224, 234, 248, 248), line_gap=14, audit_tag=f"{self.mode}:P10_{i+1}")

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            tag, _, body, col = items[2]
            cx0 = L + 28 + 2 * (cw3 + gap)
            cx1 = cx0 + cw3
            d2.rounded_rectangle([(cx0, 282), (cx1, 720)], radius=18, fill=(20, 27, 42, 245), outline=col + (215,), width=2)
            d2.rounded_rectangle([(cx0 + 22, 306), (cx0 + 156, 352)], radius=10, fill=col + (245,))
            d2.text((cx0 + 38, 313), tag, font=FONTS["body_b"], fill=(12, 16, 24, 255))
            d2.text((cx0 + 170, 313), short_ttls[2], font=FONTS["body_b"], fill=col + (255,))
            d2.line([(cx0 + 22, 374), (cx1 - 22, 374)], fill=(65, 80, 108, 180), width=1)
            draw_wrapped(d2, body, FONTS["body"], cx0 + 24, 404, cw3 - 48, (224, 234, 248, 248), line_gap=14, audit_tag=f"{self.mode}:P10_3")

            d2.rounded_rectangle([(L + 28, 744), (R - 28, 860)], radius=16, fill=(48, 18, 24, 248), outline=gold + (250,), width=3)
            f1 = "★ 建议先点收藏随时对照  ·  顺手给老雷点个关注 ★"
            d2.text((CX - d2.textlength(f1, font=FONTS["body_b"]) / 2, 758), f1, font=FONTS["body_b"], fill=gold + (255,))
            f2 = "明年全国两会与每轮重磅政策细则落地，老雷第一时间替你拆真账！"
            d2.text((CX - d2.textlength(f2, font=FONTS["small_b"]) / 2, 808), f2, font=FONTS["small_b"], fill=(255, 238, 232, 255))

        self.audit_alpha("P10_1", l1)
        self.audit_alpha("P10_2", l2)
        return l1, l2

    def build_p11(self) -> Image.Image:
        gold = (248, 190, 62)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX
        im = self.new_rgba()
        d = ImageDraw.Draw(im)
        self.draw_header(d, 11, "终局思考：从补贴机器转向投资于人", "老雷拆暗账 · 第一季 EP06 结语", gold)

        quote_txt = "当国家账本从补贴冷冰冰的机器和水泥，真正转向护住普通人的饭碗与收入，看懂潮水换挡的人，才不会在旧周期的惯性里掉队。"
        sig = "—— 老雷拆暗账 · 穿透表象算清时代利益账"

        if self.mode == "9x16":
            d.rounded_rectangle([(L, 410), (R, 1150)], radius=26, fill=(14, 19, 30, 240), outline=gold + (238,), width=3)
            d.text((L + 44, 442), "“", font=FONTS["hammer"], fill=gold + (220,))
            draw_wrapped(
                d, quote_txt, FONTS["quote"],
                L + 56, 540, W_S - 112, (252, 248, 238, 255), line_gap=24, center_x=CX,
            )
            d.line([(CX - 190, 1006), (CX + 190, 1006)], fill=gold + (165,), width=2)
            d.text((CX - d.textlength(sig, font=FONTS["small_b"]) / 2, 1042), sig, font=FONTS["small_b"], fill=gold + (242,))
        else:
            qx0, qx1 = CX - 680, CX + 680
            d.rounded_rectangle([(qx0, 224), (qx1, 838)], radius=26, fill=(14, 19, 30, 240), outline=gold + (238,), width=3)
            d.text((qx0 + 48, 252), "“", font=FONTS["hammer_wide"], fill=gold + (220,))
            draw_wrapped(
                d, quote_txt, FONTS["quote"],
                qx0 + 76, 350, (qx1 - qx0) - 152, (252, 248, 238, 255), line_gap=24, center_x=CX,
            )
            d.line([(CX - 220, 718), (CX + 220, 718)], fill=gold + (165,), width=2)
            d.text((CX - d.textlength(sig, font=FONTS["small_b"]) / 2, 752), sig, font=FONTS["small_b"], fill=gold + (242,))

        self.audit_alpha("P11", im)
        return im


def prepare_scene_pack(mode: str, tl: dict) -> dict:
    tl = normalize_timeline(tl)
    builder = SchemeLBuilder(mode)
    bgs = builder.build_backgrounds()

    p01_1, p01_2 = builder.build_p01()
    p02_1, p02_2 = builder.build_p02()

    p03_hdr = builder.new_rgba()
    builder.draw_header(
        ImageDraw.Draw(p03_hdr), 3,
        "反常识一：商品补贴退坡 vs 服务爆发",
        "国家统计局 2026 前 10 月真账本：耐用品存量见顶，服务消费快了 5 倍",
        (72, 230, 152),
    )
    p03_c1_steps = [CroppedLayer(builder.render_p03(p03_hdr, True, i / 36.0, False, 0.0)) for i in range(37)]
    p03_c2_final = builder.render_p03(p03_hdr, True, 1.0, True, 1.0)
    builder.audit_alpha("P03_final", p03_c2_final)
    p03_c2_steps = [CroppedLayer(builder.render_p03(p03_hdr, True, 1.0, True, i / 36.0)) for i in range(37)]

    p04_1, p04_2 = builder.build_p04()
    p05_1, p05_2 = builder.build_p05()

    p06_hdr = builder.new_rgba()
    builder.draw_header(
        ImageDraw.Draw(p06_hdr), 6,
        "因果重构：内需护盘换挡闭环",
        "国家账本推演 · 讲到哪一环点亮哪一环",
        (248, 190, 62),
    )
    p06_full = builder.render_p06(p06_hdr, 4, 1.0)
    builder.audit_alpha("P06_full", p06_full)
    p06_steps = {
        s: [CroppedLayer(builder.render_p06(p06_hdr, s, i / 28.0)) for i in range(29)]
        for s in (1, 2, 3, 4)
    }
    p06_arcs = builder.get_p06_arcs()
    pulse_sprites = [make_pulse_sprite(arc[3]) for arc in p06_arcs]

    p07_1, p07_2 = builder.build_p07()
    p08_0, p08_1, p08_2, p08_3 = builder.build_p08()
    p09_1, p09_2, p09_3 = builder.build_p09()
    p10_1, p10_2 = builder.build_p10()
    p11_1 = builder.build_p11()

    page_accents = {
        "P01": (248, 190, 62), "P02": (72, 198, 255), "P03": (72, 230, 152),
        "P04": (248, 176, 58), "P05": (248, 190, 62), "P06": (248, 190, 62),
        "P07": (72, 198, 255), "P08": (248, 190, 62), "P09": (72, 232, 156),
        "P10": (250, 196, 66), "P11": (248, 190, 62),
    }
    sub_layers = {}
    for p in tl["pages"]:
        acc = page_accents[p["page_id"]]
        for b in p["beats"]:
            sub_layers[b["beat_id"]] = CroppedLayer(builder.make_subtitle(b["subtitle"], acc))

    mode_audits = [row for row in CARD_FILL_AUDIT_LOG if row[0].startswith(f"{mode}:")]
    min_tag, min_ratio = min(((r[0], r[4]) for r in mode_audits), key=lambda x: x[1])
    p10_ratios = [r[4] for r in mode_audits if ":P10_" in r[0]]
    assert min_ratio >= 0.82, f"[{mode}] Rule 18 card horizontal fill below 82% on {min_tag}: {min_ratio:.1%}"
    print(
        f"[{mode}] All 11 pages & {len(sub_layers)} subtitles passed Alpha safe-zone audit "
        f"(SAFE_X={builder.SAFE_L}..{builder.SAFE_R}, SUB_Y={builder.SUB_TOP}..{builder.SUB_BOT}) "
        f"& Rule 18 card fill audit (min={min_ratio:.1%}, P10={min(p10_ratios):.1%}..{max(p10_ratios):.1%}).",
        flush=True,
    )

    return {
        "builder": builder,
        "bgs": bgs,
        "p01": (CroppedLayer(p01_1), CroppedLayer(p01_2)),
        "p02": (CroppedLayer(p02_1), CroppedLayer(p02_2)),
        "p03_c1": p03_c1_steps,
        "p03_c2": p03_c2_steps,
        "p04": (CroppedLayer(p04_1), CroppedLayer(p04_2)),
        "p05": (CroppedLayer(p05_1), CroppedLayer(p05_2)),
        "p06_steps": p06_steps,
        "p06_arcs": p06_arcs,
        "pulse_sprites": pulse_sprites,
        "p07": (CroppedLayer(p07_1), CroppedLayer(p07_2)),
        "p08": (CroppedLayer(p08_0), CroppedLayer(p08_1), CroppedLayer(p08_2), CroppedLayer(p08_3)),
        "p09": (CroppedLayer(p09_1), CroppedLayer(p09_2), CroppedLayer(p09_3)),
        "p10": (CroppedLayer(p10_1), CroppedLayer(p10_2)),
        "p11": CroppedLayer(p11_1),
        "subs": sub_layers,
    }


def select_fg_key(pid: str, beats: list[dict], t: float):
    if pid in ("P01", "P02", "P04", "P05", "P10"):
        return 0 if t < beats[1]["start_s"] else 1
    if pid == "P03":
        if t < beats[1]["start_s"]:
            return (0, int(round(min(1.0, max(0.0, (t - beats[0]["start_s"]) / 1.4)) * 36)))
        return (1, int(round(min(1.0, max(0.0, (t - beats[1]["start_s"]) / 1.4)) * 36)))
    if pid == "P07":
        b15 = beats[0]
        return 0 if t < b15["start_s"] + b15["duration_s"] * 0.48 else 1
    if pid == "P08":
        b16, b17, b18 = beats[0], beats[1], beats[2]
        t_c2 = b17["start_s"] + b17["duration_s"] * 0.58
        if t < b17["start_s"]:
            return 0
        if t < t_c2:
            return 1
        if t < b18["start_s"]:
            return 2
        return 3
    if pid == "P09":
        b19, b20 = beats[0], beats[1]
        t_c3 = b20["start_s"] + b20["duration_s"] * 0.52
        if t < b20["start_s"]:
            return 0
        if t < t_c3:
            return 1
        return 2
    return 0


def compose_frame_at(t: float, pack: dict, page_spans: list, p_idx: int, bid: str | None) -> tuple[Image.Image, int]:
    builder: SchemeLBuilder = pack["builder"]
    w, h = builder.W, builder.H
    bw, bh = builder.BW, builder.BH

    while p_idx < len(page_spans) - 1 and t >= page_spans[p_idx][1]:
        p_idx += 1
    s_t, e_t, p_obj = page_spans[p_idx]
    pid = p_obj["page_id"]
    p_prog = min(1.0, max(0.0, (t - s_t) / max(0.1, e_t - s_t)))

    dx = int(round((bw - w) * (0.15 + 0.70 * p_prog)))
    dy = int(round((bh - h) * (0.15 + 0.70 * p_prog)))
    frame = pack["bgs"][pid].crop((dx, dy, dx + w, dy + h))
    beats = p_obj["beats"]

    active_pulses = []
    if pid in ("P01", "P02", "P04", "P05", "P07", "P08", "P09", "P10"):
        k = select_fg_key(pid, beats, t)
        fg = pack[pid.lower()][k]
    elif pid == "P03":
        which, step_i = select_fg_key(pid, beats, t)
        fg = pack["p03_c1"][step_i] if which == 0 else pack["p03_c2"][step_i]
    elif pid == "P06":
        b11, b12, b13, b14 = beats[0], beats[1], beats[2], beats[3]
        if t < b12["start_s"]:
            step, sp = 1, min(1.0, max(0.0, (t - b11["start_s"]) / 1.2))
        elif t < b13["start_s"]:
            step, sp = 2, min(1.0, max(0.0, (t - b12["start_s"]) / 1.4))
            if sp >= 0.5:
                active_pulses.append((0, (t * 0.75) % 1.0))
        elif t < b14["start_s"]:
            step, sp = 3, min(1.0, max(0.0, (t - b13["start_s"]) / 1.4))
            active_pulses.append((0, (t * 0.75) % 1.0))
            if sp >= 0.5:
                active_pulses.append((1, ((t + 0.3) * 0.75) % 1.0))
        else:
            step, sp = 4, min(1.0, max(0.0, (t - b14["start_s"]) / 1.8))
            active_pulses.append((0, (t * 0.75) % 1.0))
            active_pulses.append((1, ((t + 0.3) * 0.75) % 1.0))
            if sp >= 0.46:
                active_pulses.append((2, ((t + 0.6) * 0.75) % 1.0))
            if sp >= 0.95:
                active_pulses.append((3, ((t + 0.9) * 0.75) % 1.0))
        fg = pack["p06_steps"][step][int(round(sp * 28))]
    else:
        fg = pack["p11"]

    fg.paste_onto(frame)

    if active_pulses:
        arcs = pack["p06_arcs"]
        sprites = pack["pulse_sprites"]
        for arc_idx, u in active_pulses:
            gx, gy = eval_quad_bezier(arcs[arc_idx][0], arcs[arc_idx][1], arcs[arc_idx][2], u)
            s_rgb, s_a = sprites[arc_idx]
            frame.paste(s_rgb, (int(round(gx)) - 12, int(round(gy)) - 12), s_a)

    if bid is not None and bid in pack["subs"]:
        pack["subs"][bid].paste_onto(frame)

    return frame, p_idx


def generate_preview_grid(mode: str, tl: dict) -> Path:
    tl = normalize_timeline(tl)
    pack = prepare_scene_pack(mode, tl)
    builder: SchemeLBuilder = pack["builder"]
    pages = tl["pages"]
    total_dur = float(tl["total_duration_s"])
    page_spans = [
        (0.0 if idx == 0 else float(p["render_start_s"]),
         float(pages[idx + 1]["render_start_s"]) if idx + 1 < len(pages) else total_dur,
         p)
        for idx, p in enumerate(pages)
    ]
    by_bid = {b["beat_id"]: b for p in pages for b in p["beats"]}

    def mid_of(bid: str, frac: float = 0.65) -> tuple[float, str]:
        b = by_bid[bid]
        return (round(b["start_s"] + b["duration_s"] * frac, 3), bid)

    samples = [
        (0.0, "B01"),
        mid_of("B02"),
        mid_of("B04"),
        mid_of("B06"),
        mid_of("B08"),
        mid_of("B10"),
        mid_of("B14", 0.85),
        mid_of("B15", 0.75),
        mid_of("B18"),
        mid_of("B20", 0.80),
        mid_of("B22"),
        mid_of("B23"),
    ]
    tw = 360 if mode == "9x16" else 480
    th = int(round(tw * builder.H / builder.W))
    cols, rows = 4, 3
    grid = Image.new("RGB", (cols * tw, rows * th), (8, 10, 16))
    for idx, (ts, bid) in enumerate(samples):
        fr, _ = compose_frame_at(ts, pack, page_spans, 0, bid)
        if bid in ("B14", "B18", "B22"):
            fr.save(INTER_DIR / f"preview_L_{bid}_{mode}_full.png")
        thumb = fr.resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        grid.paste(thumb, (c * tw, r * th))

    out_p = INTER_DIR / f"preview_L_{mode}_grid.png"
    grid.save(out_p)
    print(f"[{mode}] Saved preview grid -> {out_p}", flush=True)
    return out_p


def render_aspect_video(mode: str, tl_path: Path, audio_path: Path | None, out_mp4: Path, qa_png: Path, chunk_prefix: str) -> dict:
    t0 = time.time()
    tl = normalize_timeline(json.loads(tl_path.read_text(encoding="utf-8")))
    total_dur = float(tl["total_duration_s"])
    n_frames = int(round(total_dur * FPS))
    pages = tl["pages"]

    pack = prepare_scene_pack(mode, tl)
    builder: SchemeLBuilder = pack["builder"]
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

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    qa_png.parent.mkdir(parents=True, exist_ok=True)

    maxrate = "720k" if mode == "9x16" else "780k"
    bufsize = "1440k" if mode == "9x16" else "1560k"

    if audio_path and audio_path.exists():
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
            "-i", str(audio_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.2",
            "-crf", "21", "-maxrate", maxrate, "-bufsize", bufsize, "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart", str(out_mp4),
        ]
    else:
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
    bw, bh = builder.BW, builder.BH
    last_key = None
    last_bytes = None
    for fi in range(n_frames):
        t = fi / FPS
        while p_idx < len(page_spans) - 1 and t >= page_spans[p_idx][1]:
            p_idx += 1
        s_t, e_t, p_obj = page_spans[p_idx]
        pid = p_obj["page_id"]
        bid = beat_lookup[fi]
        if pid != "P06":
            p_prog = min(1.0, max(0.0, (t - s_t) / max(0.1, e_t - s_t)))
            dx = int(round((bw - w) * (0.15 + 0.70 * p_prog)))
            dy = int(round((bh - h) * (0.15 + 0.70 * p_prog)))
            fg_k = select_fg_key(pid, p_obj["beats"], t)
            cur_key = (pid, dx, dy, fg_k, bid)
            if cur_key == last_key and last_bytes is not None:
                proc.stdin.write(last_bytes)
                if fi % 2500 == 0:
                    print(f"[{mode}] frame {fi}/{n_frames} ({fi * 100.0 / n_frames:.1f}%) elapsed={time.time() - t0:.1f}s", flush=True)
                continue
            frame, p_idx = compose_frame_at(t, pack, page_spans, p_idx, bid)
            last_key = cur_key
            last_bytes = frame.tobytes()
            proc.stdin.write(last_bytes)
        else:
            last_key = None
            frame, p_idx = compose_frame_at(t, pack, page_spans, p_idx, bid)
            proc.stdin.write(frame.tobytes())
        if fi % 2500 == 0:
            print(f"[{mode}] frame {fi}/{n_frames} ({fi * 100.0 / n_frames:.1f}%) elapsed={time.time() - t0:.1f}s", flush=True)

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"FFmpeg encode failed for {out_mp4}")

    probe = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-print_format", "json",
        "-show_format", "-show_streams", str(out_mp4),
    ], text=True))
    v_stream = next(s for s in probe["streams"] if s["codec_type"] == "video")
    a_stream = next((s for s in probe["streams"] if s["codec_type"] == "audio"), None)
    actual_dur = float(probe["format"]["duration"])
    total_bytes = out_mp4.stat().st_size
    full_sha256 = sha256_file(out_mp4)

    print(
        f"[{mode}] DONE in {time.time() - t0:.1f}s -> {v_stream['width']}x{v_stream['height']} "
        f"@ {v_stream['r_frame_rate']} pix_fmt={v_stream['pix_fmt']} "
        f"audio={a_stream['codec_name'] if a_stream else None} ({a_stream['sample_rate'] if a_stream else 'none'}Hz) "
        f"duration={actual_dur:.6f}s (target={total_dur:.3f}s, diff={abs(actual_dur - total_dur):.6f}s) "
        f"bytes={total_bytes} ({total_bytes / (1024 * 1024):.2f} MiB)",
        flush=True,
    )
    assert abs(actual_dur - total_dur) <= 0.05, f"[{mode}] Duration error > 0.05s: {actual_dur} vs {total_dur}"
    assert total_bytes <= MAX_MP4_BYTES, f"[{mode}] File size {total_bytes / (1024*1024):.2f} MiB exceeds 23 MiB cap!"

    interval = actual_dur / 25.0
    tile_w = 360 if mode == "9x16" else 480
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(out_mp4),
        "-vf", f"fps=1/{interval:.5f},scale={tile_w}:-1,tile=5x5",
        "-frames:v", "1", str(qa_png),
    ], check=True)

    for old_part in OUT_DIR.glob(f"{chunk_prefix}_{mode}_part*.bin"):
        old_part.unlink()

    raw_data = out_mp4.read_bytes()
    parts = []
    part_details = []
    offset = 0
    idx = 1
    while offset < len(raw_data):
        chunk = raw_data[offset:offset + CHUNK_MAX_BYTES]
        pname = f"{chunk_prefix}_{mode}_part{idx:02d}.bin"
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
        "repo_target_path": "episodes/scheme_L/output.mp4" if mode == "9x16" else "episodes/scheme_L/output_16x9.mp4",
        "aspect_ratio": "9:16" if mode == "9x16" else "16:9",
        "resolution": f"{w}x{h}",
        "fps": FPS,
        "codec": "h264",
        "pix_fmt": "yuv420p",
        "has_audio_stream": a_stream is not None,
        "audio_codec": a_stream["codec_name"] if a_stream else None,
        "audio_sample_rate": int(a_stream["sample_rate"]) if a_stream else None,
        "safe_x_range": [builder.SAFE_L, builder.SAFE_R],
        "subtitle_y_range": [builder.SUB_TOP, builder.SUB_BOT],
        "total_bytes": total_bytes,
        "total_mib": round(total_bytes / (1024 * 1024), 3),
        "sha256": full_sha256,
        "duration_s": round(actual_dur, 6),
        "target_duration_s": total_dur,
        "nb_frames": int(v_stream.get("nb_frames", n_frames)),
        "qa_sheet": qa_png.name,
        "repo_qa_target_path": "episodes/scheme_L/qa_5x5.png" if mode == "9x16" else "episodes/scheme_L/qa_5x5_16x9.png",
        "qa_sheet_bytes": qa_png.stat().st_size,
        "qa_sheet_sha256": sha256_file(qa_png),
        "parts": parts,
        "part_details": part_details,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--mode", choices=["9x16", "16x9", "both"], default="9x16")
    parser.add_argument("--timeline", default=str(SCHEME_L_DIR / "audio_timeline_v1.json"))
    parser.add_argument("--audio", default=str(SCHEME_L_DIR / "mixed_audio.m4a"))
    parser.add_argument("--prefix", default="scheme_L")
    args = parser.parse_args()

    tl_path = Path(args.timeline)
    audio_path = Path(args.audio) if args.audio else None
    tl = normalize_timeline(json.loads(tl_path.read_text(encoding="utf-8")))

    if args.preview_only:
        modes = ["9x16", "16x9"] if args.mode == "both" else [args.mode]
        for m in modes:
            generate_preview_grid(m, tl)
        return

    OUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = OUT_DIR / f"{args.prefix}_manifest.json"
    results = {}
    if manifest_path.exists() and args.mode != "both":
        try:
            prev_m = json.loads(manifest_path.read_text(encoding="utf-8"))
            results.update(prev_m.get("videos") or {})
        except Exception:
            pass

    modes = ["9x16", "16x9"] if args.mode == "both" else [args.mode]
    for m in modes:
        key = "vertical_9x16" if m == "9x16" else "horizontal_16x9"
        out_mp4 = OUT_DIR / ("output.mp4" if m == "9x16" else "output_16x9.mp4")
        qa_png = OUT_DIR / ("qa_5x5.png" if m == "9x16" else "qa_5x5_16x9.png")
        results[key] = render_aspect_video(m, tl_path, audio_path, out_mp4, qa_png, chunk_prefix=args.prefix)
        gc.collect()

    script_path = Path(__file__).resolve()
    manifest = {
        "scheme_id": "L",
        "episode": "EP06_China_2027_Economic_Playbook_Shift",
        "version": tl.get("version", "v1_real_cloned_voice"),
        "topic_title": tl.get("topic_title", ""),
        "target_duration_s": float(tl["total_duration_s"]),
        "chapters": tl.get("chapters", []),
        "chapters_copy_paste": tl.get("chapters_copy_paste", ""),
        "chunk_max_bytes": CHUNK_MAX_BYTES,
        "max_mp4_bytes": MAX_MP4_BYTES,
        "timeline_file": {
            "filename": tl_path.name,
            "bytes": tl_path.stat().st_size,
            "sha256": sha256_file(tl_path),
        },
        "audio_file": {
            "filename": audio_path.name,
            "bytes": audio_path.stat().st_size,
            "sha256": sha256_file(audio_path),
        } if audio_path and audio_path.exists() else None,
        "render_script": {
            "filename": script_path.name,
            "bytes": script_path.stat().st_size,
            "sha256": sha256_file(script_path),
        },
        "videos": results,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
