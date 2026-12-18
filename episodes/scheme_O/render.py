#!/usr/bin/env python3
"""EP08 (Scheme O) Dual-Aspect HD30 Live-Documentary & Real-Time K-Line Renderer (9:16 + 16:9).

Topic: 《31年最高加息落地！日经反涨716点、日元卡在161：翻牌验真账》
Strictly adheres to VIDEO_PRODUCTION_RULES.md (Rules 1-25):
  - Rule 1 & 11: Zero AI watermark; 9:16 SAFE_X=80..948, SUB_Y=1422..1534 (74%-80%);
    16:9 SAFE_X=96..1824, SUB_Y=910..1016.
  - Rule 3 ("话未出、字不出"): Every multi-item page (P01..P09, including 7:2 BOJ decision vs Ueda reversal,
    98% priced-in vs -1.1% real rate, 4-node carry-trade closed loop #01->#02->#03->#04, 2027 two landmines,
    2 enterprise opportunities, 5 personal opportunities, and P09 red-gold-white FX anti-pitfall forward card)
    reveals strictly item-by-item and clause-by-clause at exact voiceover timestamps.
  - Rule 4 & Rule 6: Every core module embeds real-world news/documentary imagery (BOJ HQ, Kazuo Ueda press
    conference, Tokyo Stock Exchange, EP05 verification frames, Japanese supermarket prices, MOF HQ, Yokohama
    port, semiconductor wafer fab, smart robotics, gold bullion, real broadcast newsroom video) AND real-time
    animated 30fps USD/JPY (160.78 -> 161.28 V-reversal) K-line & Nikkei 225 (+716.39 to 60,482.35) curves
    that grow smoothly from 0% with zero lines crossing price labels and % notation throughout.
  - Rule 5 & 9: Direct lossless `-c:a copy` muxing of `episodes/scheme_O/mixed_audio.m4a` (425.376s, 18 beats);
    1080x1920 & 1920x1080 @ 30fps, H.264 CRF 19, maxrate=3000k/3200k, bufsize=6000k/6400k.
  - Rule 18: Dynamic `wrap_w` full-width card text (>=82% horizontal fill asserted automatically).
  - Rules 21-25: 0.00s giant keyword Hammer + B02 2.5s gold persona bar + B07 mid-roll collection guide &
    golden maxim screenshot card + P09 red-gold-white 【汇率避坑转发卡】 + P10 closing maxim & watch commitment.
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
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

FPS = 30
CHUNK_MAX_BYTES = 6_291_456
MAX_MP4_BYTES = int(95 * 1024 * 1024)

WORK_DIR = Path("/working_dir/c_887c22ddb65bc771")
INTER_DIR = WORK_DIR / "artifacts/file_generation/ttl=63d/intermediate"
ASSETS_DIR = INTER_DIR / "assets"
M_MEDIA_DIR = INTER_DIR / "scheme_M_media"
O_MEDIA_DIR = INTER_DIR / "scheme_O_media"
SCHEME_O_DIR = INTER_DIR / "scheme_O"
OUT_DIR = WORK_DIR / "artifacts/file_generation/ttl=63d/output"


def resolve_asset_path(filename: str) -> Path:
    for d in (O_MEDIA_DIR, M_MEDIA_DIR, ASSETS_DIR, SCHEME_O_DIR, Path(__file__).resolve().parent / "assets"):
        p = d / filename
        if p.exists():
            return p
    return ASSETS_DIR / filename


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
    "h1": load_cjk_font(43, bold=True),
    "h1_sm": load_cjk_font(38, bold=True),
    "kicker": load_cjk_font(23, bold=False),
    "hammer": load_cjk_font(68, bold=True),
    "hammer_wide": load_cjk_font(64, bold=True),
    "big_num": load_cjk_font(56, bold=True),
    "big_num_wide": load_cjk_font(52, bold=True),
    "med_num": load_cjk_font(42, bold=True),
    "card_title": load_cjk_font(31, bold=True),
    "card_title_sm": load_cjk_font(28, bold=True),
    "body_b": load_cjk_font(26, bold=True),
    "body": load_cjk_font(25, bold=False),
    "body_sm": load_cjk_font(24, bold=False),
    "small_b": load_cjk_font(22, bold=True),
    "small": load_cjk_font(21, bold=False),
    "tiny_b": load_cjk_font(19, bold=True),
    "tiny": load_cjk_font(19, bold=False),
    "hud": load_cjk_font(18, bold=True),
    "hud_sm": load_cjk_font(16, bold=True),
    "sub_9x16": load_cjk_font(29, bold=True),
    "sub_16x9": load_cjk_font(30, bold=True),
    "quote": load_cjk_font(40, bold=True, serif=True),
}


INTRA_BEAT_SUBTITLE_SPLITS: dict[str, list[tuple[float, str]]] = {
    "B02": [
        (0.32, "五天前老雷在 EP05 提前画好底账，今天正好回来翻牌验真账！"),
        (1.01, "在老雷拆暗账只扒央行与资金流真底账：一次拆透股涨汇弱与明年真暗雷！"),
    ],
    "B04": [
        (0.42, "决议刚落地时：美元兑日元一度象征性猛砸到 160.78！"),
        (1.01, "下午植田和男发布会一开口画风逆转：日元吐回 161 上方，日经飙上 60,482 点！"),
    ],
    "B06": [
        (0.54, "真相二：日本 11 月核心通胀高达 2.6%，加到 1.5% 后实际利率仍是 -1.1%！"),
        (1.01, "负实际利率代表金融环境本质依然宽松，难怪植田敢放鸽、日经敢大涨 716 点！"),
    ],
    "B07": [
        (0.46, "上周美联储全票加息至 4.00%–4.25%，明年点阵图甚至指向 4.6%！"),
        (1.01, "点进老雷主页合集连看 EP04+EP05 三连篇，彻底打通全球利率与套息真脉络！"),
    ],
    "B08": [
        (0.52, "闭环 #01：美日利差仍焊死在 2.5% 以上，借便宜日元买高息美元依然稳赚！"),
        (1.01, "闭环 #02：日本实际利率仍是 -1.1%，资金根本不急着撤回日本银行吃低息！"),
    ],
    "B09": [
        (0.48, "闭环 #03：植田和男发布会上拒绝锁死下次加息硬时间表，打消紧缩恐慌！"),
        (1.01, "闭环 #04：空头回补叠加套息盘重进场，推高日经暴涨 716 点、日元再回 161！"),
    ],
    "B11": [
        (0.62, "2027 暗雷一：明年 3 月若按每季度一刀奔向 2%，利息墙将反噬日本中小企与国债！"),
        (1.01, "2027 暗雷二：日元卡在 161–162 敏感区，日本财务省随时可能深夜抛美元突袭干预！"),
    ],
    "B13": [
        (0.52, "企业机会 01：趁日元 161 低位分批锁日本上游精密设备原料，配远期锁汇防 162 干预！"),
        (1.01, "企业机会 02：借日本中小企扩产承压，国产工业母机与汽配电子抢占欧美东南亚份额！"),
    ],
    "B15": [
        (0.44, "个人机会 02：远离 161–162 多空绞肉机高杠杆赌单边，零杠杆就赢过 80% 散户！"),
        (1.01, "个人机会 03：日美高息叠加主权债承压，黄金长线逻辑未破，回调分批配绝不追高梭哈！"),
    ],
    "B16": [
        (0.52, "个人机会 04：A 股与港股握稳「高股息现金流 + 日系替代硬科技」哑铃底仓！"),
        (1.01, "个人机会 05：每次央行发公告先算「实际利率 + 跨境利差」，彻底免疫标题党割韭菜！"),
    ],
    "B18": [
        (0.46, "记住：金融市场从不为新闻标题里的数字买单，它只为预期差和实际利率定价！"),
        (1.01, "点关注留住老雷：162 干预红线一触发或明年 3 月下一刀落地，第一时间替你拆真账！"),
    ],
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
    tail_pad = float((tl.get("timing_rules") or {}).get("tail_pad_s", 1.5))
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
    line_gap: int = 10,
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


def load_cover_image(filename: str, target_w: int, target_h: int) -> Image.Image:
    path = resolve_asset_path(filename)
    if path.exists():
        im = Image.open(path).convert("RGB")
        iw, ih = im.size
        scale = max(target_w / iw, target_h / ih)
        nw, nh = int(math.ceil(iw * scale)), int(math.ceil(ih * scale))
        im = im.resize((nw, nh), Image.Resampling.LANCZOS)
        x0 = (nw - target_w) // 2
        y0 = (nh - target_h) // 2
        return im.crop((x0, y0, x0 + target_w, y0 + target_h))
    return Image.new("RGB", (target_w, target_h), (16, 22, 34))


def prepare_ken_burns_bg(photo_name: str, bw: int, bh: int, tint: tuple[int, int, int], overlay_alpha: float = 0.68) -> Image.Image:
    base = load_cover_image(photo_name, bw, bh).filter(ImageFilter.GaussianBlur(radius=1.4))
    arr = np.asarray(base, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    arr = 0.72 * arr + 0.28 * np.stack([lum, lum, lum], axis=-1)
    tint_arr = np.array(tint, dtype=np.float32).reshape((1, 1, 3))
    arr = arr * (1.0 - overlay_alpha) + tint_arr * overlay_alpha
    ys = np.linspace(0.0, 1.0, bh, dtype=np.float32).reshape((bh, 1, 1))
    vig = np.where(ys < 0.16, 0.75 + 0.25 * (ys / 0.16), 1.0)
    vig = np.where(ys > 0.74, vig * (1.0 - 0.40 * ((ys - 0.74) / 0.26)), vig)
    return Image.fromarray(np.clip(arr * vig, 0, 255).astype(np.uint8), "RGB")


# ---------------- LIVE VIDEO, PHOTO & REAL-TIME K-LINE MONITOR ENGINE ----------------
VIDEO_REEL_CACHE: dict[str, list[Image.Image]] = {}
PHOTO_OVERSCAN_CACHE: dict[tuple[str, int, int], Image.Image] = {}
ROUNDED_MASK_CACHE: dict[tuple[int, int, int], Image.Image] = {}


def get_rounded_mask(w: int, h: int, radius: int) -> Image.Image:
    key = (w, h, radius)
    if key not in ROUNDED_MASK_CACHE:
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([(0, 0), (w - 1, h - 1)], radius=radius, fill=255)
        ROUNDED_MASK_CACHE[key] = m
    return ROUNDED_MASK_CACHE[key]


def load_video_reel(vid_filename: str, start_s: float = 0.0, dur_s: float = 3.8, fps: int = 15, ping_pong: bool = True) -> list[Image.Image]:
    cache_key = f"{vid_filename}:{start_s}:{dur_s}:{fps}:{ping_pong}"
    if cache_key in VIDEO_REEL_CACHE:
        return VIDEO_REEL_CACHE[cache_key]
    vp = resolve_asset_path(vid_filename)
    frames: list[Image.Image] = []
    tw, th = 512, 288
    if vp.exists():
        cmd = [
            "ffmpeg", "-hide_banner", "-loglevel", "error",
            "-ss", str(start_s), "-t", str(dur_s), "-i", str(vp),
            "-vf", f"fps={fps},scale={tw}:{th}:force_original_aspect_ratio=increase,crop={tw}:{th}",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ]
        raw = subprocess.check_output(cmd)
        fsz = tw * th * 3
        for off in range(0, len(raw) - fsz + 1, fsz):
            frames.append(Image.frombytes("RGB", (tw, th), raw[off:off + fsz]))
    if not frames:
        fb = load_cover_image("tokyo_stock_exchange.jpg", tw + 64, th + 36)
        for i in range(45):
            dx = int(round(64 * (i / 44.0)))
            dy = int(round(36 * (i / 44.0)))
            frames.append(fb.crop((dx, dy, dx + tw, dy + th)))
    if ping_pong and len(frames) > 4:
        frames = frames + frames[-2:0:-1]
    VIDEO_REEL_CACHE[cache_key] = frames
    return frames


def get_panning_photo_frame(photo_name: str, w: int, h: int, t: float, speed: float = 0.25, phase: float = 0.0) -> Image.Image:
    ow = int(math.ceil(w * 1.18)) + 8
    oh = int(math.ceil(h * 1.18)) + 8
    key = (photo_name, ow, oh)
    if key not in PHOTO_OVERSCAN_CACHE:
        PHOTO_OVERSCAN_CACHE[key] = load_cover_image(photo_name, ow, oh)
    src = PHOTO_OVERSCAN_CACHE[key]
    u = 0.5 + 0.5 * math.sin(t * speed * 2.0 * math.pi * 0.35 + phase)
    v = 0.5 + 0.5 * math.cos(t * speed * 2.0 * math.pi * 0.27 + phase * 1.3)
    x0 = int(round((ow - w) * u))
    y0 = int(round((oh - h) * v))
    return src.crop((x0, y0, x0 + w, y0 + h))


def render_chart_patch(chart_id: str, w: int, h: int, t: float, start_t: float) -> Image.Image:
    """Renders real-time 30fps financial K-line & macro charts over live documentary backdrop.
    Strictly obeys Rule 4: smooth 0%->100% growth from start_t, zero lines crossing numbers, % symbols only.
    """
    bg_photo = "tokyo_stock_exchange.jpg" if "NIKKEI" in chart_id else ("k_mof_japan.jpg" if "162" in chart_id else "k_tokyo_fx_board.jpg")
    base = get_panning_photo_frame(bg_photo, w, h, t, speed=0.18, phase=0.5)
    arr = (np.asarray(base, dtype=np.float32) * 0.24 + np.array([10, 15, 26], dtype=np.float32) * 0.76).astype(np.uint8)
    im = Image.fromarray(arr, "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)

    elapsed = max(0.0, t - start_t)
    prog = min(1.0, elapsed / 4.2)  # Smooth 4.2s progressive reveal from 0.0 (zero frame-0 residual stub!)

    pad_l, pad_r = 16, 16
    pad_t = 40
    pad_b = 42
    cw = max(40, w - pad_l - pad_r)
    ch = max(40, h - pad_t - pad_b)

    if chart_id in ("CHART_USDJPY_V", "CHART_WHIPSAW_162"):
        # USD/JPY 161.55 -> 160.78 plunge -> 161.28 Ueda press conference V-reversal candlesticks!
        # Format: (open, high, low, close)
        if chart_id == "CHART_USDJPY_V":
            candles = [
                (161.52, 161.58, 161.46, 161.54),
                (161.54, 161.60, 161.49, 161.51),
                (161.51, 161.56, 161.44, 161.48),
                (161.48, 161.53, 161.40, 161.45),
                (161.45, 161.48, 161.12, 161.16),  # BOJ 1.5% headline hits
                (161.16, 161.20, 160.84, 160.88),
                (160.88, 160.94, 160.78, 160.82),  # Intraday Low 160.78!
                (160.82, 160.98, 160.80, 160.95),
                (160.95, 161.12, 160.91, 161.08),  # Ueda press conference starts
                (161.08, 161.24, 161.04, 161.21),
                (161.21, 161.34, 161.16, 161.29),
                (161.29, 161.38, 161.20, 161.26),
                (161.26, 161.35, 161.21, 161.31),
                (161.31, 161.36, 161.22, 161.28),
            ]
            p_min, p_max = 160.62, 162.12
        else:
            candles = [
                (161.18, 161.45, 161.10, 161.40),
                (161.40, 161.78, 161.32, 161.72),
                (161.72, 161.96, 161.55, 161.88),
                (161.88, 162.04, 161.20, 161.28),  # Whipsaw wick #1
                (161.28, 161.68, 161.18, 161.62),
                (161.62, 161.95, 161.50, 161.90),
                (161.90, 162.06, 160.95, 161.08),  # MOF ambush slam!
                (161.08, 161.52, 161.02, 161.46),
                (161.46, 161.84, 161.38, 161.76),
                (161.76, 161.98, 161.15, 161.32),
                (161.32, 161.65, 161.24, 161.58),
                (161.58, 161.92, 161.44, 161.82),
            ]
            p_min, p_max = 160.80, 162.22

        def py_map(val: float) -> int:
            return int(round(pad_t + ch * (1.0 - (val - p_min) / (p_max - p_min))))

        # Red 162.00 MOF intervention zone band at top (no line crossing any label!)
        y_162 = py_map(162.00)
        d.rectangle([(pad_l, pad_t), (w - pad_r, max(pad_t + 4, y_162))], fill=(190, 32, 44, 52))
        for gx in range(pad_l, w - pad_r - 140, 18):
            d.line([(gx, y_162), (min(gx + 10, w - pad_r - 142), y_162)], fill=(248, 78, 84, 190), width=2)
        tag_162 = "162.0 干预红线"
        tw_162 = int(d.textlength(tag_162, font=FONTS["hud_sm"])) + 12
        d.rounded_rectangle([(w - pad_r - tw_162, max(pad_t, y_162 - 11)), (w - pad_r, max(pad_t + 22, y_162 + 11))], radius=5, fill=(92, 18, 26, 235), outline=(248, 86, 92, 220), width=1)
        d.text((w - pad_r - tw_162 + 6, max(pad_t + 2, y_162 - 9)), tag_162, font=FONTS["hud_sm"], fill=(255, 210, 210, 255))

        n_c = len(candles)
        vis_f = prog * n_c
        vis_n = int(vis_f)
        frac_c = vis_f - vis_n
        step_x = cw / max(1, n_c)
        bw_c = max(5, int(step_x * 0.56))

        low_xy = None
        last_xy = None
        for i in range(min(n_c, vis_n + (1 if frac_c > 0.05 else 0))):
            o, hi, lo, cl = candles[i]
            if i == vis_n:
                cl = o + (cl - o) * frac_c
                hi = max(o, cl) + (hi - max(o, cl)) * frac_c
                lo = min(o, cl) - (min(o, cl) - lo) * frac_c
            cx_i = int(round(pad_l + (i + 0.5) * step_x))
            yo, yc = py_map(o), py_map(cl)
            yhi, ylo = py_map(hi), py_map(lo)
            bull = cl >= o
            col = (250, 192, 58, 245) if bull else (72, 206, 255, 245)
            d.line([(cx_i, yhi), (cx_i, ylo)], fill=col, width=2)
            top_b, bot_b = min(yo, yc), max(yo, yc)
            if bot_b - top_b < 3:
                bot_b = top_b + 3
            d.rectangle([(cx_i - bw_c // 2, top_b), (cx_i + bw_c // 2, bot_b)], fill=col)
            if chart_id == "CHART_USDJPY_V" and i == 6 and i < vis_n:
                low_xy = (cx_i, ylo)
            last_xy = (cx_i, yc, cl)

        if low_xy is not None and h >= 150:
            lx, ly = low_xy
            lbl = "急跌 160.78"
            lw_t = int(d.textlength(lbl, font=FONTS["hud_sm"])) + 12
            bx0 = max(pad_l, min(w - pad_r - lw_t, lx - lw_t // 2))
            by0 = min(h - pad_b - 22, ly + 4)
            d.rounded_rectangle([(bx0, by0), (bx0 + lw_t, by0 + 21)], radius=5, fill=(14, 34, 52, 238), outline=(72, 206, 255, 220), width=1)
            d.text((bx0 + 6, by0 + 2), lbl, font=FONTS["hud_sm"], fill=(160, 235, 255, 255))

        if last_xy is not None:
            px, py, pval = last_xy
            pr = 5 + int(2 * math.sin(t * 8.0))
            d.ellipse([(px - pr, py - pr), (px + pr, py + pr)], fill=(255, 220, 80, 180))
            d.ellipse([(px - 3, py - 3), (px + 3, py + 3)], fill=(255, 255, 255, 255))
            ptxt = f"USD/JPY {pval:.2f}"
            pw_t = int(d.textlength(ptxt, font=FONTS["hud_sm"])) + 14
            tx0 = max(pad_l, min(w - pad_r - pw_t, px - pw_t + 8))
            ty0 = max(pad_t + 24, py - 27)
            d.rounded_rectangle([(tx0, ty0), (tx0 + pw_t, ty0 + 22)], radius=5, fill=(38, 28, 12, 240), outline=(250, 192, 58, 240), width=1)
            d.text((tx0 + 7, ty0 + 2), ptxt, font=FONTS["hud_sm"], fill=(255, 224, 102, 255))

    elif chart_id == "CHART_NIKKEI_716":
        # Smooth upward intraday curve from 59,766 to 60,482.35 (+716.39 / +1.20%)
        pts_raw = [59766, 59810, 59790, 59860, 59820, 59940, 60085, 60190, 60160, 60295, 60380, 60445, 60482.35]
        v_min, v_max = 59680.0, 60620.0
        n_seg = len(pts_raw) - 1
        if prog > 0.01:
            max_u = prog * n_seg
            k_full = int(max_u)
            rem = max_u - k_full
            xy: list[tuple[float, float]] = []
            for i in range(k_full + 1):
                px = pad_l + (i / n_seg) * cw
                py = pad_t + ch * (1.0 - (pts_raw[i] - v_min) / (v_max - v_min))
                xy.append((px, py))
            if k_full < n_seg and rem > 0.01:
                v_interp = pts_raw[k_full] + (pts_raw[k_full + 1] - pts_raw[k_full]) * rem
                px = pad_l + ((k_full + rem) / n_seg) * cw
                py = pad_t + ch * (1.0 - (v_interp - v_min) / (v_max - v_min))
                xy.append((px, py))
            if len(xy) >= 2:
                poly = [(xy[0][0], pad_t + ch)] + xy + [(xy[-1][0], pad_t + ch)]
                d.polygon(poly, fill=(72, 232, 156, 48))
                d.line(xy, fill=(72, 232, 156, 95), width=8, joint="curve")
                d.line(xy, fill=(96, 248, 172, 250), width=4, joint="curve")
                tx, ty = xy[-1]
                d.ellipse([(tx - 5, ty - 5), (tx + 5, ty + 5)], fill=(255, 255, 255, 255))
                if prog > 0.55 and w >= 220:
                    tag = "日经 60,482 (+716点)"
                    tw_n = int(d.textlength(tag, font=FONTS["hud_sm"])) + 14
                    bx0 = max(pad_l, min(w - pad_r - tw_n, int(tx) - tw_n + 6))
                    by0 = max(pad_t + 2, int(ty) - 28)
                    d.rounded_rectangle([(bx0, by0), (bx0 + tw_n, by0 + 22)], radius=6, fill=(12, 42, 30, 240), outline=(72, 232, 156, 235), width=1)
                    d.text((bx0 + 7, by0 + 2), tag, font=FONTS["hud_sm"], fill=(140, 255, 198, 255))

    return im.convert("RGB")


def sample_media_source(src_name: str, w: int, h: int, t: float, start_t: float, phase: float) -> Image.Image:
    if src_name.startswith("CHART_"):
        return render_chart_patch(src_name, w, h, t, start_t)
    if src_name == "V_NEWS":
        frames = load_video_reel("vid_newsroom.webm", start_s=0.0, dur_s=1.88, fps=15, ping_pong=True)
    elif src_name == "V_FAC":
        frames = load_video_reel("vid_factory.webm", start_s=0.0, dur_s=4.0, fps=15, ping_pong=True)
    elif src_name == "V_TYPE":
        frames = load_video_reel("vid_typing.webm", start_s=2.0, dur_s=5.0, fps=15, ping_pong=False)
    else:
        return get_panning_photo_frame(src_name, w, h, t, speed=0.25, phase=phase)

    idx = int((t + phase) * 15.0) % len(frames)
    base = frames[idx]
    bw, bh = base.size
    scale = max(w / bw, h / bh)
    nw, nh = int(math.ceil(bw * scale)), int(math.ceil(bh * scale))
    resized = base.resize((nw, nh), Image.Resampling.BILINEAR)
    x0 = (nw - w) // 2
    y0 = (nh - h) // 2
    return resized.crop((x0, y0, x0 + w, y0 + h))


@dataclass
class LiveMediaSpec:
    box: tuple[int, int, int, int]
    primary_src: str
    secondary_src: str | None
    badge_text: str
    caption_text: str
    accent: tuple[int, int, int]
    split_mode: str = "single"      # "single" | "split_lr" | "pip" | "cycle"
    stamp_alert: str | None = None
    start_t: float = 0.0
    radius: int = 14
    compact: bool = False


def render_live_media_window(frame: Image.Image, spec: LiveMediaSpec, t: float, idx_seed: int = 0) -> None:
    x0, y0, x1, y1 = spec.box
    w, h = x1 - x0, y1 - y0
    if w <= 20 or h <= 20:
        return

    if spec.split_mode == "split_lr" and spec.secondary_src:
        lw = w // 2
        rw = w - lw
        left_im = sample_media_source(spec.primary_src, lw, h, t, spec.start_t, idx_seed * 0.7)
        right_im = sample_media_source(spec.secondary_src, rw, h, t, spec.start_t, idx_seed * 0.7 + 1.8)
        patch = Image.new("RGB", (w, h))
        patch.paste(left_im, (0, 0))
        patch.paste(right_im, (lw, 0))
        ImageDraw.Draw(patch).line([(lw, 0), (lw, h)], fill=spec.accent, width=2)
    elif spec.split_mode == "cycle" and spec.secondary_src:
        use_sec = (int((t + idx_seed * 0.9) / 2.8) % 2) == 1
        patch = sample_media_source(spec.secondary_src if use_sec else spec.primary_src, w, h, t, spec.start_t, idx_seed * 0.8)
    else:
        patch = sample_media_source(spec.primary_src, w, h, t, spec.start_t, idx_seed * 0.9)
        if spec.split_mode == "pip" and spec.secondary_src and w >= 220 and h >= 130:
            pw, ph = max(84, int(w * 0.34)), max(54, int(h * 0.36))
            pip_im = sample_media_source(spec.secondary_src, pw, ph, t, spec.start_t, idx_seed + 1.4)
            px, py = w - pw - 10, 10
            patch.paste(pip_im, (px, py))
            ImageDraw.Draw(patch).rectangle([(px, py), (px + pw - 1, py + ph - 1)], outline=spec.accent, width=2)

    rgba = patch.convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    bar_h = 28 if spec.compact else 34
    if spec.caption_text and h >= 86:
        od.rectangle([(0, h - bar_h), (w, h)], fill=(8, 12, 20, 216))
        od.line([(0, h - bar_h), (w, h - bar_h)], fill=spec.accent + (195,), width=1)
        f_cap = FONTS["hud_sm"] if spec.compact else FONTS["hud"]
        scan_w = int(w * ((t * 0.42 + idx_seed * 0.19) % 1.0))
        od.line([(0, h - 2), (scan_w, h - 2)], fill=spec.accent + (245,), width=3)
        od.text((10, h - bar_h + 5), spec.caption_text, font=f_cap, fill=(248, 246, 240, 255))

    if spec.badge_text and h >= 70:
        f_b = FONTS["hud_sm"] if spec.compact else FONTS["hud"]
        bw_t = int(od.textlength(spec.badge_text, font=f_b)) + 30
        bh_t = 24 if spec.compact else 28
        od.rounded_rectangle([(8, 8), (min(w - 8, 8 + bw_t), 8 + bh_t)], radius=7, fill=(12, 14, 22, 228), outline=spec.accent + (220,), width=1)
        pulse_on = (math.sin(t * 7.5 + idx_seed) > -0.25)
        dot_col = (248, 62, 68, 255) if pulse_on else (140, 36, 40, 210)
        dy_c = 8 + bh_t // 2
        od.ellipse([(15, dy_c - 4), (23, dy_c + 4)], fill=dot_col)
        od.text((29, 8 + (3 if spec.compact else 4)), spec.badge_text, font=f_b, fill=(255, 242, 210, 255))

    if spec.stamp_alert and w >= 200 and h >= 118:
        f_st = FONTS["hud_sm"] if spec.compact else FONTS["hud"]
        sw_t = int(od.textlength(spec.stamp_alert, font=f_st)) + 20
        sh_t = 24 if spec.compact else 28
        sx0 = max(8, w - sw_t - 8)
        sy0 = h - bar_h - sh_t - 6 if spec.caption_text else h - sh_t - 8
        pulse_a = int(215 + 38 * math.sin(t * 6.0 + idx_seed))
        od.rounded_rectangle([(sx0, sy0), (w - 8, sy0 + sh_t)], radius=6, fill=(185, 26, 34, pulse_a), outline=(255, 215, 90, 245), width=2)
        od.text((sx0 + 10, sy0 + 3), spec.stamp_alert, font=f_st, fill=(255, 252, 245, 255))

    composed = Image.alpha_composite(rgba, ov).convert("RGB")
    mask = get_rounded_mask(w, h, spec.radius)
    frame.paste(composed, (x0, y0), mask)
    ImageDraw.Draw(frame).rounded_rectangle([(x0, y0), (x1 - 1, y1 - 1)], radius=spec.radius, outline=spec.accent, width=2)


def eval_quad_bezier(p0: tuple[float, float], p1: tuple[float, float], p2: tuple[float, float], t: float) -> tuple[float, float]:
    u = 1.0 - t
    return (
        u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
        u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1],
    )


def draw_glowing_arc(draw: ImageDraw.ImageDraw, p0: tuple[float, float], ctrl: tuple[float, float], p2: tuple[float, float], progress: float, color: tuple[int, int, int]) -> None:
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


class SchemeOBuilder:
    TOTAL_PAGES = 10

    def __init__(self, mode: str, by_bid: dict[str, dict]):
        assert mode in ("9x16", "16x9")
        self.mode = mode
        self.by_bid = by_bid
        if mode == "9x16":
            self.W, self.H = 1080, 1920
            self.BW, self.BH = 1156, 2056
            self.SAFE_L, self.SAFE_R = 80, 948
            self.SUB_TOP, self.SUB_BOT = 1422, 1534
        else:
            self.W, self.H = 1920, 1080
            self.BW, self.BH = 2056, 1156
            self.SAFE_L, self.SAFE_R = 96, 1824
            self.SUB_TOP, self.SUB_BOT = 910, 1016
        self.SAFE_W = self.SAFE_R - self.SAFE_L
        self.SAFE_CX = self.SAFE_L + self.SAFE_W // 2
        self.live_windows: dict[tuple[str, int], list[LiveMediaSpec]] = {}

    def new_rgba(self) -> Image.Image:
        return Image.new("RGBA", (self.W, self.H), (0, 0, 0, 0))

    def register_windows(self, pid: str, state_idx: int, specs: list[LiveMediaSpec]) -> None:
        for sp in specs:
            x0, y0, x1, y1 = sp.box
            if x0 < self.SAFE_L or x1 > self.SAFE_R or y1 > self.SUB_BOT:
                raise AssertionError(f"[{self.mode}] LiveMediaSpec out of safe zone on {pid}:{state_idx}: {sp.box}")
        self.live_windows[(pid, state_idx)] = specs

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
        stamp_text = "老雷拆暗账 · EP08"
        sw = int(draw.textlength(stamp_text, font=FONTS["stamp"])) + 44
        top_y = 44 if self.mode == "9x16" else 30
        draw.rounded_rectangle([(L, top_y), (L + sw, top_y + 44)], radius=10, fill=(18, 22, 32, 238), outline=accent + (235,), width=2)
        draw.ellipse([(L + 14, top_y + 16), (L + 26, top_y + 28)], fill=accent + (255,))
        draw.text((L + 34, top_y + 6), stamp_text, font=FONTS["stamp"], fill=(250, 245, 235, 255))

        ptxt = f"P{page_num:02d} / {self.TOTAL_PAGES:02d}"
        pw = int(draw.textlength(ptxt, font=FONTS["page_tag"])) + 28
        draw.rounded_rectangle([(R - pw, top_y + 2), (R, top_y + 42)], radius=9, fill=(18, 24, 34, 215), outline=(90, 105, 130, 165), width=1)
        draw.text((R - pw + 14, top_y + 8), ptxt, font=FONTS["page_tag"], fill=(185, 198, 220, 242))

        if self.mode == "9x16":
            if title:
                f_h = FONTS["h1"] if draw.textlength(title, font=FONTS["h1"]) <= self.SAFE_W else FONTS["h1_sm"]
                draw.text((L + 2, 104), title, font=f_h, fill=(248, 250, 255, 255))
            if subtitle:
                draw.text((L + 2, 162), subtitle, font=FONTS["kicker"], fill=(200, 210, 228, 228))
                draw.line([(L, 200), (R, 200)], fill=accent + (135,), width=2)
        else:
            if title:
                f_h = FONTS["h1"] if draw.textlength(title, font=FONTS["h1"]) <= self.SAFE_W * 0.62 else FONTS["h1_sm"]
                draw.text((L + 2, 84), title, font=f_h, fill=(248, 250, 255, 255))
            if subtitle:
                kw = draw.textlength(subtitle, font=FONTS["kicker"])
                draw.text((R - kw, 98), subtitle, font=FONTS["kicker"], fill=(200, 210, 228, 228))
            if title or subtitle:
                draw.line([(L, 144), (R, 144)], fill=accent + (135,), width=2)

    def build_persona_bar_overlay(self) -> Image.Image:
        im = self.new_rgba()
        d = ImageDraw.Draw(im)
        gold, red = (252, 198, 64), (238, 64, 64)
        txt = "★ 老雷拆暗账 · 专扒商业与宏观真账本 ★"
        tw = int(d.textlength(txt, font=FONTS["body_b"])) + 72
        pw = min(self.SAFE_W, tw)
        x0 = self.SAFE_CX - pw // 2
        y0 = 112 if self.mode == "9x16" else 36
        d.rounded_rectangle([(x0, y0), (x0 + pw, y0 + 58)], radius=29, fill=(24, 16, 12, 248), outline=gold + (255,), width=3)
        d.ellipse([(x0 + 18, y0 + 21), (x0 + 34, y0 + 37)], fill=red + (255,))
        d.text((self.SAFE_CX - d.textlength(txt, font=FONTS["body_b"]) / 2 + 8, y0 + 11), txt, font=FONTS["body_b"], fill=gold + (255,))
        self.audit_alpha("persona_bar_overlay", im)
        return im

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
            pw = min(self.SAFE_W, 1420) if self.mode == "16x9" else self.SAFE_W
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
            "P01": ("k_tokyo_shinjuku_night.jpg", (13, 14, 24), 0.66),
            "P02": ("k_boj_hq.jpg", (10, 16, 26), 0.70),
            "P03": ("k_tokyo_marunouchi.jpg", (12, 16, 25), 0.70),
            "P04": ("g_wall_street_wide.jpg", (11, 15, 25), 0.72),
            "P05": ("k_toranomon.jpg", (9, 15, 24), 0.72),
            "P06": ("k_kasumigaseki.jpg", (14, 13, 22), 0.71),
            "P07": ("k_yokohama_port.jpg", (10, 18, 24), 0.71),
            "P08": ("k_shibuya_crowd.jpg", (10, 19, 20), 0.72),
            "P09": ("l_shanghai_lujiazui.jpg", (12, 13, 22), 0.73),
            "P10": ("k_tokyo_bay_dawn.jpg", (10, 15, 24), 0.62),
        }
        return {pid: prepare_ken_burns_bg(fn, self.BW, self.BH, tint, oa) for pid, (fn, tint, oa) in specs.items()}

    # ---------------- P01: B01 0.00s GIANT HAMMER + LIVE NIKKEI/USDJPY -> B02 EP05 VERIFICATION ----------------
    def build_p01(self) -> tuple[Image.Image, Image.Image]:
        gold, red, green, cyan = (250, 192, 58), (240, 68, 68), (72, 232, 156), (72, 198, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        base = self.new_rgba()
        d0 = ImageDraw.Draw(base)
        self.draw_header(d0, 1, "", "", gold)

        if self.mode == "9x16":
            tag = "2026.12.18 日本央行议息落地 · 31年最高 1.5% 利率现场验账"
            tw = int(d0.textlength(tag, font=FONTS["small_b"])) + 44
            d0.rounded_rectangle([(CX - tw // 2, 212), (CX + tw // 2, 264)], radius=12, fill=(58, 18, 22, 236), outline=red + (235,), width=2)
            d0.text((CX - (tw - 44) / 2, 223), tag, font=FONTS["small_b"], fill=(255, 215, 205, 255))

            d0.rounded_rectangle([(L, 286), (R, 700)], radius=24, fill=(12, 16, 26, 240), outline=gold + (240,), width=3)
            d0.rectangle([(L, 318), (L + 12, 668)], fill=red + (255,))
            h1, h2 = "31年最高加息！", "日经反涨716点"
            d0.text((CX - d0.textlength(h1, font=FONTS["hammer"]) / 2, 332), h1, font=FONTS["hammer"], fill=gold + (255,))
            d0.line([(L + 56, 458), (R - 56, 458)], fill=(95, 110, 140, 165), width=2)
            d0.text((CX - d0.textlength(h2, font=FONTS["hammer"]) / 2, 490), h2, font=FONTS["hammer"], fill=green + (255,))
            sub_h = "日元死死卡在 161 · 听鬼故事做空追涨的人今天全傻眼了！"
            d0.text((CX - d0.textlength(sub_h, font=FONTS["body_b"]) / 2, 624), sub_h, font=FONTS["body_b"], fill=(235, 240, 250, 250))

            # l1 (B01): Live Dual Market Monitor (Nikkei +716 curve | USD/JPY 161 V-reversal K-line)
            l1 = base.copy()
            d1 = ImageDraw.Draw(l1)
            d1.rounded_rectangle([(L, 732), (R, 1372)], radius=22, fill=(14, 20, 32, 242), outline=cyan + (225,), width=2)
            d1.text((L + 28, 756), "东京证交所与外汇实时盘面 · 为什么加息反而股涨汇弱？", font=FONTS["card_title_sm"], fill=gold + (255,))
            win_b01 = LiveMediaSpec(
                box=(L + 24, 810, R - 24, 1212),
                primary_src="CHART_NIKKEI_716",
                secondary_src="CHART_USDJPY_V",
                badge_text="LIVE 东证大屏 & USD/JPY 实时K线",
                caption_text="左：日经225狂飙至 60,482 (+716.39)  |  右：日元冲160.78后吐回161",
                accent=cyan,
                split_mode="split_lr",
                stamp_alert="▲ 空头惨遭双向绞杀",
                start_t=0.0,
            )
            d1.rounded_rectangle([(L + 26, 1230), (CX - 10, 1348)], radius=14, fill=(16, 40, 32, 244), outline=green + (205,), width=2)
            d1.text((L + 46, 1244), "日经 225 收盘暴涨", font=FONTS["tiny_b"], fill=(200, 240, 220, 240))
            d1.text((L + 46, 1276), "+716.39 点", font=FONTS["med_num"], fill=green + (255,))
            d1.rounded_rectangle([(CX + 10, 1230), (R - 26, 1348)], radius=14, fill=(46, 18, 24, 244), outline=red + (210,), width=2)
            d1.text((CX + 30, 1244), "美元兑日元死死卡在", font=FONTS["tiny_b"], fill=(242, 200, 205, 240))
            d1.text((CX + 30, 1276), "161 区间", font=FONTS["med_num"], fill=gold + (255,))
            self.register_windows("P01", 0, [win_b01])

            # l2 (B02): EP05 Verification Live Screenshot Window
            l2 = base.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 732), (R, 1372)], radius=22, fill=(16, 20, 32, 244), outline=gold + (240,), width=3)
            d2.text((L + 28, 756), "翻牌验真账｜5天前 EP05 提前预判 · 今日盘面逐字应验！", font=FONTS["card_title_sm"], fill=gold + (255,))
            win_b02 = LiveMediaSpec(
                box=(L + 24, 810, R - 24, 1210),
                primary_src="ep05_tile_p01.jpg",
                secondary_src="ep05_tile_p09.jpg",
                badge_text="EP05 历史档案 · 5天前原片预判回放",
                caption_text="5天前预判：鸽派加息难改利差，警惕多空双向绞杀 · 今日精准命中",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="★ 预判 100% 应验",
                start_t=self.by_bid["B02"]["start_s"],
            )
            draw_wrapped(
                d2,
                "• 在老雷拆暗账这儿：从来不听公关稿与崩盘标题党，只扒央行真实利率、跨境利差与资金流底账！",
                FONTS["body_b"], L + 28, 1230, W_S - 56, (245, 242, 232, 250), line_gap=10, audit_tag=f"{self.mode}:P01_2",
            )
            self.register_windows("P01", 1, [win_b02])
        else:
            tag = "2026.12.18 日本央行议息落地 · 31年最高 1.5% 利率翻牌验真账"
            tw = int(d0.textlength(tag, font=FONTS["body_b"])) + 52
            d0.rounded_rectangle([(CX - tw // 2, 102), (CX + tw // 2, 154)], radius=12, fill=(58, 18, 22, 236), outline=red + (235,), width=2)
            d0.text((CX - (tw - 52) / 2, 111), tag, font=FONTS["body_b"], fill=(255, 215, 205, 255))

            d0.rounded_rectangle([(L, 174), (R, 502)], radius=24, fill=(12, 16, 26, 240), outline=gold + (240,), width=3)
            d0.rectangle([(L, 202), (L + 12, 474)], fill=red + (255,))
            h1, h2 = "31年最高加息！", "日经反涨716点 · 日元卡在161"
            d0.text((CX - d0.textlength(h1, font=FONTS["hammer_wide"]) / 2, 198), h1, font=FONTS["hammer_wide"], fill=gold + (255,))
            d0.line([(L + 120, 308), (R - 120, 308)], fill=(95, 110, 140, 165), width=2)
            d0.text((CX - d0.textlength(h2, font=FONTS["hammer_wide"]) / 2, 326), h2, font=FONTS["hammer_wide"], fill=green + (255,))
            sub_h = "全网喊了半个月崩盘 · 听鬼故事做空股市、追涨日元的人今天全傻眼了！"
            d0.text((CX - d0.textlength(sub_h, font=FONTS["body_b"]) / 2, 440), sub_h, font=FONTS["body_b"], fill=(230, 236, 248, 250))

            l1 = base.copy()
            d1 = ImageDraw.Draw(l1)
            d1.rounded_rectangle([(L, 526), (R, 882)], radius=22, fill=(14, 20, 32, 242), outline=cyan + (225,), width=2)
            win_b01_h = LiveMediaSpec(
                box=(L + 26, 548, L + 980, 860),
                primary_src="CHART_NIKKEI_716",
                secondary_src="CHART_USDJPY_V",
                badge_text="LIVE 东京证交所 & USD/JPY 实时K线",
                caption_text="左：日经225飙至 60,482 (+716.39)  |  右：日元探160.78后重回161",
                accent=cyan,
                split_mode="split_lr",
                stamp_alert="▲ 空头惨遭反杀",
                start_t=0.0,
            )
            rx = L + 1008
            d1.text((rx, 558), "魔幻盘面：加息落地反而股涨汇弱", font=FONTS["card_title"], fill=gold + (255,))
            bw_c = (R - 28 - rx - 20) // 2
            d1.rounded_rectangle([(rx, 618), (rx + bw_c, 756)], radius=14, fill=(16, 40, 32, 244), outline=green + (205,), width=2)
            d1.text((rx + 20, 634), "日经 225 单日暴涨", font=FONTS["small"], fill=(200, 240, 220, 240))
            d1.text((rx + 20, 678), "+716.39 点", font=FONTS["med_num"], fill=green + (255,))
            bx2 = rx + bw_c + 20
            d1.rounded_rectangle([(bx2, 618), (R - 28, 756)], radius=14, fill=(46, 18, 24, 244), outline=red + (210,), width=2)
            d1.text((bx2 + 20, 634), "美元兑日元死死卡在", font=FONTS["small"], fill=(242, 200, 205, 240))
            d1.text((bx2 + 20, 678), "161 区间", font=FONTS["med_num"], fill=gold + (255,))
            draw_wrapped(
                d1,
                "全网渲染“日元暴涨崩盘”鬼故事，结果真实资金流走出完全相反的逼空行情！",
                FONTS["body_sm"], rx, 776, R - 28 - rx, (220, 232, 248, 248), line_gap=8, audit_tag=f"{self.mode}:P01_1",
            )
            self.register_windows("P01", 0, [win_b01_h])

            l2 = base.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 526), (R, 882)], radius=22, fill=(16, 20, 32, 244), outline=gold + (240,), width=3)
            win_b02_h = LiveMediaSpec(
                box=(L + 26, 548, L + 920, 860),
                primary_src="ep05_tile_p01.jpg",
                secondary_src="ep05_tile_p09.jpg",
                badge_text="EP05 翻牌验真账 · 5天前原片预判截图",
                caption_text="5天前提前画好底账：鸽派加息难撼利差，警惕双向绞杀",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="★ 预判精准应验",
                start_t=self.by_bid["B02"]["start_s"],
            )
            rx2 = L + 950
            d2.text((rx2, 564), "翻牌验真账：五天前底账今日精准命中", font=FONTS["card_title"], fill=gold + (255,))
            draw_wrapped(
                d2,
                "五天前老雷在 EP05 明确预判：日本央行就算加到 1.5%，只要美日利差和负实际利率没变，日元绝不会单边暴涨！今天我们不听标题党，直接拆穿这场股涨汇弱大戏与 2027 真正的两颗暗雷！",
                FONTS["body"], rx2, 628, R - 30 - rx2, (238, 242, 250, 248), line_gap=13, audit_tag=f"{self.mode}:P01_2",
            )
            self.register_windows("P01", 1, [win_b02_h])

        self.audit_alpha("P01_1", l1)
        self.audit_alpha("P01_2", l2)
        return l1, l2

    # ---------------- P02: B03 1.5% 7:2 BOJ DECISION -> B04 UEDA PRESSER & USDJPY 160.78->161 V-REVERSAL ----------------
    def build_p02(self) -> tuple[Image.Image, Image.Image]:
        cyan, gold, red, green = (72, 198, 255), (250, 192, 58), (242, 76, 76), (72, 232, 156)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 2, "实况拆解：7:2 投票加息与发布会大变脸", "信源：日本银行 2026.12.18 政策决议 & 东京汇市/股市收盘实况", cyan)

        if self.mode == "9x16":
            win_boj = LiveMediaSpec(
                box=(L + 24, 242, R - 24, 466),
                primary_src="k_boj_hq.jpg",
                secondary_src="V_NEWS",
                badge_text="12月18日中午 · 日本央行议息决议现场",
                caption_text="1995年以来 31 年最高利率  |  1989年以来首次单年连加 3 次",
                accent=cyan,
                split_mode="pip",
                start_t=self.by_bid["B03"]["start_s"],
            )
            d1.rounded_rectangle([(L, 220), (R, 742)], radius=20, fill=(14, 20, 32, 244), outline=cyan + (235,), width=3)
            d1.rounded_rectangle([(L + 24, 484), (CX - 8, 646)], radius=14, fill=(18, 32, 50, 244), outline=gold + (210,), width=2)
            d1.text((L + 42, 500), "政策利率正式上调 25bp 至", font=FONTS["tiny_b"], fill=(200, 218, 240, 242))
            d1.text((L + 42, 540), "1.5% (31年新高)", font=FONTS["med_num"], fill=gold + (255,))
            d1.rounded_rectangle([(CX + 8, 484), (R - 24, 646)], radius=14, fill=(22, 30, 46, 244), outline=cyan + (205,), width=2)
            d1.text((CX + 26, 500), "政策委员会表决结果", font=FONTS["tiny_b"], fill=(200, 218, 240, 242))
            d1.text((CX + 26, 540), "7 赞成 : 2 反对", font=FONTS["med_num"], fill=cyan + (255,))
            d1.text((L + 28, 672), "历史纪录：自 1989 年泡沫顶峰以来，日本首次同一年内连续加息 3 次！", font=FONTS["small_b"], fill=(240, 245, 252, 248))
            self.register_windows("P02", 0, [win_boj])

            # l2 (B04): Pops Ueda Press Conference + Live USD/JPY 160.78->161 V-reversal K-line!
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 768), (R, 1384)], radius=20, fill=(26, 16, 24, 246), outline=gold + (245,), width=3)
            d2.text((L + 26, 790), "下午画风突变｜植田和男发布会一开口 · 汇市股市大逆转", font=FONTS["body_b"], fill=gold + (255,))
            win_ueda = LiveMediaSpec(
                box=(L + 24, 840, R - 24, 1118),
                primary_src="kazuo_ueda.jpg",
                secondary_src="CHART_USDJPY_V",
                badge_text="植田和男发布会 vs USD/JPY 分时V型反转",
                caption_text="决议初冲 160.78 → 发布会放鸽吐回全部涨幅重返 161 上方",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="日经狂飙 60,482",
                start_t=self.by_bid["B04"]["start_s"],
            )
            draw_wrapped(
                d2,
                "• 盘面实录：决议刚出美元兑日元短线砸至 160.78，下午发布会后日元尽数吐回涨幅重返 161 上方，日经 225 更顺势暴涨 716.39 点收于 60,482.35 点！",
                FONTS["body_sm"], L + 28, 1138, W_S - 56, (248, 242, 238, 250), line_gap=10, audit_tag=f"{self.mode}:P02_2",
            )
            self.register_windows("P02", 1, [win_boj, win_ueda])
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R
            hw = (cw - 52 - 18) // 2

            win_boj_h = LiveMediaSpec(
                box=(lx0 + 24, 196, lx1 - 24, 492),
                primary_src="k_boj_hq.jpg",
                secondary_src="V_NEWS",
                badge_text="12月18日实况 · 日本央行总部议息决议",
                caption_text="1995年以来31年新高  |  1989年以来首次单年连加3次",
                accent=cyan,
                split_mode="pip",
                start_t=self.by_bid["B03"]["start_s"],
            )
            d1.rounded_rectangle([(lx0, 172), (lx1, 880)], radius=20, fill=(14, 20, 32, 244), outline=cyan + (235,), width=3)
            d1.rounded_rectangle([(lx0 + 26, 514), (lx0 + 26 + hw, 696)], radius=14, fill=(18, 32, 50, 244), outline=gold + (210,), width=2)
            d1.text((lx0 + 44, 534), "加息 25 基点至", font=FONTS["small"], fill=(200, 218, 240, 242))
            d1.text((lx0 + 44, 588), "1.5% 新高", font=FONTS["med_num"], fill=gold + (255,))
            bx2 = lx0 + 26 + hw + 18
            d1.rounded_rectangle([(bx2, 514), (lx1 - 26, 696)], radius=14, fill=(22, 30, 46, 244), outline=cyan + (205,), width=2)
            d1.text((bx2 + 22, 534), "审议委员投票比", font=FONTS["small"], fill=(200, 218, 240, 242))
            d1.text((bx2 + 22, 588), "7 票 : 2 票", font=FONTS["med_num"], fill=cyan + (255,))
            draw_wrapped(
                d1,
                "• 创 1995 年以来 31 年最高利率纪录，也是 1989 年以来日本首次在同一年内连续三次加息！",
                FONTS["body"], lx0 + 28, 728, cw - 56, (232, 242, 252, 248), line_gap=12, audit_tag=f"{self.mode}:P02_1",
            )
            self.register_windows("P02", 0, [win_boj_h])

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 172), (rx1, 880)], radius=20, fill=(26, 16, 24, 246), outline=gold + (245,), width=3)
            d2.text((rx0 + 26, 196), "下午画风逆转｜植田发布会 × 汇股V型反转", font=FONTS["card_title_sm"], fill=gold + (255,))
            win_ueda_h = LiveMediaSpec(
                box=(rx0 + 24, 252, rx1 - 24, 558),
                primary_src="kazuo_ueda.jpg",
                secondary_src="CHART_USDJPY_V",
                badge_text="植田和男发布会 vs USD/JPY 日内V型反转K线",
                caption_text="短线猛砸 160.78 → 植田开口吐回全部涨幅重返 161",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="日经 60,482 (+716)",
                start_t=self.by_bid["B04"]["start_s"],
            )
            draw_wrapped(
                d2,
                "• 决议刚出时美元兑日元曾象征性砸至 160.78；可下午行长植田和男一开发布会，日元把涨幅全吐回去重跌回 161 上方，日经 225 更顺势狂飙 716.39 点冲上 60,482.35 点！",
                FONTS["body"], rx0 + 28, 584, cw - 56, (248, 242, 238, 250), line_gap=13, audit_tag=f"{self.mode}:P02_2",
            )
            self.register_windows("P02", 1, [win_boj_h, win_ueda_h])

        self.audit_alpha("P02_1", l1)
        self.audit_alpha("P02_2", l2)
        return l1, l2

    # ---------------- P03: B05 98% PRICED-IN TRAP -> B06 -1.1% NEGATIVE REAL RATE ----------------
    def build_p03(self) -> tuple[Image.Image, Image.Image]:
        amber, red, gold, cyan = (248, 172, 54), (242, 78, 78), (252, 198, 64), (72, 202, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 3, "底层拆账：加息 31 年最高为何反而跌日元？", "两笔残酷真账 · 预期差卖事实与负实际利率真相", gold)

        c1_desc = "决议前利率期货计价本次加息概率早已高达 98%！全市场提前半个月把加息买满了，消息正式落地的一瞬间，“利好出尽”直接变成多头获利盘反手砸盘的发令枪！"
        c2_desc = "日本 11 月核心通胀依然高达 2.6%！哪怕今天名义利率加到 1.5%，扣掉通胀后真实实际利率仍是 -1.1%——金融环境本质依然宽松，所以植田敢放鸽、日经敢暴涨 716 点！"

        if self.mode == "9x16":
            win_c1 = LiveMediaSpec(
                box=(L + 26, 312, R - 26, 516),
                primary_src="tokyo_stock_exchange.jpg",
                secondary_src="CHART_USDJPY_V",
                badge_text="市场定价监控 · 决议前加息预期已达 98%",
                caption_text="98% 预期提前吃干抹净  →  落地瞬间沦为获利盘砸盘提款机",
                accent=amber,
                split_mode="split_lr",
                stamp_alert="98% 提前计价",
                start_t=self.by_bid["B05"]["start_s"],
            )
            d1.rounded_rectangle([(L, 220), (R, 738)], radius=22, fill=(24, 18, 28, 244), outline=amber + (235,), width=3)
            d1.rounded_rectangle([(L + 26, 244), (L + 182, 296)], radius=10, fill=amber + (248,))
            d1.text((L + 44, 252), "真相一", font=FONTS["card_title_sm"], fill=(16, 14, 18, 255))
            d1.text((L + 202, 250), "98% 提前计价 = 利好出尽反手砸盘", font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
            draw_wrapped(d1, c1_desc, FONTS["body_sm"], L + 28, 532, W_S - 56, (244, 238, 242, 248), line_gap=10, audit_tag=f"{self.mode}:P03_1")
            self.register_windows("P03", 0, [win_c1])

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            win_c2 = LiveMediaSpec(
                box=(L + 26, 850, R - 26, 1050),
                primary_src="jp_supermarket.jpg",
                secondary_src="k_tokyo_marunouchi.jpg",
                badge_text="日本物价实景 · 11月核心 CPI 高达 2.6%",
                caption_text="超市米价物价高企 (2.6%) 远超名义政策利率 (1.5%)",
                accent=red,
                split_mode="split_lr",
                stamp_alert="实际利率 -1.1%",
                start_t=self.by_bid["B06"]["start_s"],
            )
            d2.rounded_rectangle([(L, 760), (R, 1388)], radius=22, fill=(30, 15, 22, 246), outline=red + (240,), width=3)
            d2.rounded_rectangle([(L + 26, 782), (L + 182, 834)], radius=10, fill=red + (248,))
            d2.text((L + 44, 790), "真相二", font=FONTS["card_title_sm"], fill=(255, 250, 245, 255))
            d2.text((L + 202, 788), "扣掉 2.6% 通胀，实际利率仍是 -1.1%！", font=FONTS["card_title_sm"], fill=gold + (255,))
            draw_wrapped(d2, c2_desc, FONTS["body_sm"], L + 28, 1066, W_S - 56, (248, 238, 240, 248), line_gap=9, audit_tag=f"{self.mode}:P03_2")

            d2.rounded_rectangle([(L + 28, 1236), (R - 28, 1366)], radius=14, fill=(48, 18, 26, 246), outline=gold + (225,), width=2)
            eq = "1.5% 名义利率 − 2.6% 核心通胀 = -1.1% 负实际利率"
            d2.text((CX - d2.textlength(eq, font=FONTS["body_b"]) / 2, 1256), eq, font=FONTS["body_b"], fill=gold + (255,))
            eq_sub = "真实资金成本依然为负 · 日本金融环境本质依旧大宽松！"
            d2.text((CX - d2.textlength(eq_sub, font=FONTS["small_b"]) / 2, 1310), eq_sub, font=FONTS["small_b"], fill=(255, 236, 232, 248))
            self.register_windows("P03", 1, [win_c1, win_c2])
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            win_c1_h = LiveMediaSpec(
                box=(lx0 + 26, 274, lx1 - 26, 534),
                primary_src="tokyo_stock_exchange.jpg",
                secondary_src="CHART_USDJPY_V",
                badge_text="预期差陷阱 · 决议前加息概率已达 98%",
                caption_text="利好提前吃干抹净 → 消息落地即触发多头获利了结",
                accent=amber,
                split_mode="split_lr",
                stamp_alert="98% 提前计价",
                start_t=self.by_bid["B05"]["start_s"],
            )
            d1.rounded_rectangle([(lx0, 172), (lx1, 880)], radius=22, fill=(24, 18, 28, 244), outline=amber + (235,), width=3)
            d1.rounded_rectangle([(lx0 + 26, 198), (lx0 + 178, 252)], radius=10, fill=amber + (248,))
            d1.text((lx0 + 44, 206), "真相一", font=FONTS["card_title_sm"], fill=(16, 14, 18, 255))
            d1.text((lx0 + 196, 204), "98% 提前计价 = 利好出尽", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            draw_wrapped(d1, c1_desc, FONTS["body"], lx0 + 28, 558, cw - 56, (244, 238, 242, 248), line_gap=13, audit_tag=f"{self.mode}:P03_1")
            d1.rounded_rectangle([(lx0 + 28, 768), (lx1 - 28, 854)], radius=14, fill=(48, 24, 28, 242), outline=amber + (195,), width=2)
            d1.text((lx0 + 46, 794), "交易铁律：买预期、卖事实，98%共识从不赚钱！", font=FONTS["body_b"], fill=gold + (255,))
            self.register_windows("P03", 0, [win_c1_h])

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            win_c2_h = LiveMediaSpec(
                box=(rx0 + 26, 274, rx1 - 26, 534),
                primary_src="jp_supermarket.jpg",
                secondary_src="CHART_NIKKEI_716",
                badge_text="日本通胀实景 (2.6%) vs 日经暴涨 (+716点)",
                caption_text="1.5% 利率跑不赢 2.6% 核心物价 · 实际利率仍为负",
                accent=red,
                split_mode="split_lr",
                stamp_alert="实际利率 -1.1%",
                start_t=self.by_bid["B06"]["start_s"],
            )
            d2.rounded_rectangle([(rx0, 172), (rx1, 880)], radius=22, fill=(30, 15, 22, 246), outline=red + (240,), width=3)
            d2.rounded_rectangle([(rx0 + 26, 198), (rx0 + 178, 252)], radius=10, fill=red + (248,))
            d2.text((rx0 + 44, 206), "真相二", font=FONTS["card_title_sm"], fill=(255, 250, 245, 255))
            d2.text((rx0 + 196, 204), "实际利率仍是 -1.1% 宽松！", font=FONTS["card_title"], fill=gold + (255,))
            draw_wrapped(d2, c2_desc, FONTS["body_sm"], rx0 + 28, 554, cw - 56, (248, 238, 240, 248), line_gap=11, audit_tag=f"{self.mode}:P03_2")
            d2.rounded_rectangle([(rx0 + 28, 744), (rx1 - 28, 856)], radius=14, fill=(48, 18, 26, 246), outline=gold + (225,), width=2)
            d2.text((rx0 + 46, 760), "1.5% 名义利率 − 2.6% 通胀 = -1.1% 实际利率", font=FONTS["body_b"], fill=gold + (255,))
            d2.text((rx0 + 46, 810), "真实借贷环境依然宽松 · 植田明言金融条件仍宽松！", font=FONTS["small_b"], fill=(255, 236, 232, 248))
            self.register_windows("P03", 1, [win_c1_h, win_c2_h])

        self.audit_alpha("P03_1", l1)
        self.audit_alpha("P03_2", l2)
        return l1, l2

    # ---------------- P04: B07 US-JP >2.5% RATE SPREAD + RULE 23 COLLECTION GUIDE & GOLDEN MAXIM CARD ----------------
    def build_p04(self) -> tuple[Image.Image, Image.Image]:
        cyan, gold, red = (72, 202, 255), (252, 198, 64), (244, 76, 82)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 4, "跨境总账：美日 2.5%+ 利差焊死套息盘", "美联储 4.00%–4.25%（明年点阵图 4.6%） vs 日本央行 1.50%", gold)

        if self.mode == "9x16":
            win_sp = LiveMediaSpec(
                box=(L + 26, 246, R - 26, 520),
                primary_src="h_fed_hq.jpg",
                secondary_src="k_boj_hq.jpg",
                badge_text="美日央行政策利差实景对比 · 资金为何不回流？",
                caption_text="左：美联储加至 4.00%–4.25% (点阵图4.6%)  |  右：日银仅 1.50%",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="利差焊死 >2.5%",
                start_t=self.by_bid["B07"]["start_s"],
            )
            d1.rounded_rectangle([(L, 222), (R, 886)], radius=22, fill=(14, 22, 34, 244), outline=cyan + (235,), width=3)
            d1.rounded_rectangle([(L + 26, 540), (CX - 10, 720)], radius=14, fill=(18, 34, 52, 244), outline=cyan + (205,), width=2)
            d1.text((L + 44, 558), "美联储最新利率 / 27年点阵图", font=FONTS["tiny_b"], fill=(195, 218, 242, 242))
            d1.text((L + 44, 602), "4.25% → 4.6%", font=FONTS["med_num"], fill=cyan + (255,))
            d1.text((L + 44, 672), "上周 FOMC 刚刚全票加息", font=FONTS["tiny_b"], fill=(220, 236, 250, 240))

            d1.rounded_rectangle([(CX + 10, 540), (R - 26, 720)], radius=14, fill=(46, 20, 24, 244), outline=gold + (220,), width=2)
            d1.text((CX + 28, 558), "美日无风险政策利差依然高达", font=FONTS["tiny_b"], fill=(242, 215, 198, 242))
            d1.text((CX + 28, 602), "> 2.5%", font=FONTS["big_num"], fill=gold + (255,))
            d1.text((CX + 28, 678), "借日元买美元资产照样稳吃息差", font=FONTS["tiny_b"], fill=(250, 235, 220, 240))

            draw_wrapped(
                d1,
                "• 资金真相：一边美联储高息吸金、点阵图指向 4.6%，一边日本实际利率 -1.1%，万亿套息资金根本没动力大规模撤回日本！",
                FONTS["body_sm"], L + 28, 742, W_S - 56, (235, 242, 252, 248), line_gap=10, audit_tag=f"{self.mode}:P04_1",
            )
            self.register_windows("P04", 0, [win_sp])

            # l2 (B07 46%..100%): Rule 23 Homepage Collection Guide + Golden Screenshot Maxim Card!
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 914), (R, 1382)], radius=22, fill=(42, 16, 22, 250), outline=gold + (255,), width=3)
            win_ep = LiveMediaSpec(
                box=(L + 26, 940, L + 296, 1130),
                primary_src="ep05_tile_p09.jpg",
                secondary_src="ep05_tile_p01.jpg",
                badge_text="主页合集三连篇",
                caption_text="EP04 + EP05 + EP08",
                accent=gold,
                split_mode="cycle",
                radius=12,
                compact=True,
                start_t=self.by_bid["B07"]["start_s"],
            )
            tx = L + 318
            d2.text((tx, 946), "▶ 主页合集三连篇 · 彻底打通宏观脉络", font=FONTS["body_b"], fill=gold + (255,))
            draw_wrapped(
                d2,
                "点进老雷主页合集连看前两期《美联储加息底账》与《日本 800 万亿套息假回流》，三期拼在一起全球资金流向一目了然！",
                FONTS["body_sm"], tx, 994, (R - 26) - tx, (250, 238, 225, 248), line_gap=9, audit_tag=f"{self.mode}:P04_2",
            )
            d2.line([(L + 30, 1156), (R - 30, 1156)], fill=gold + (180,), width=2)
            q_lbl = "★ 老雷拆暗账 · 核心防割金句（建议截图保存） ★"
            d2.text((CX - d2.textlength(q_lbl, font=FONTS["small_b"]) / 2, 1178), q_lbl, font=FONTS["small_b"], fill=(255, 224, 180, 245))
            maxim = "「看懂实际利率和利差，才不被鬼故事割韭菜」"
            d2.text((CX - d2.textlength(maxim, font=FONTS["card_title"]) / 2, 1236), maxim, font=FONTS["card_title"], fill=gold + (255,))
            m_sub = "名义加息 ≠ 资金回流 · 利差不缩窄日元就难有单边大牛市"
            d2.text((CX - d2.textlength(m_sub, font=FONTS["small"]) / 2, 1314), m_sub, font=FONTS["small"], fill=(245, 238, 235, 242))
            self.register_windows("P04", 1, [win_sp, win_ep])
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R
            hw = (cw - 52 - 18) // 2

            win_sp_h = LiveMediaSpec(
                box=(lx0 + 24, 196, lx1 - 24, 488),
                primary_src="h_fed_hq.jpg",
                secondary_src="k_boj_hq.jpg",
                badge_text="美日央行利差对决 · 4.25% vs 1.50%",
                caption_text="左：美联储高息+明年点阵图4.6%  |  右：日银加息后仍仅1.5%",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="利差焊死 >2.5%",
                start_t=self.by_bid["B07"]["start_s"],
            )
            d1.rounded_rectangle([(lx0, 172), (lx1, 880)], radius=22, fill=(14, 22, 34, 244), outline=cyan + (235,), width=3)
            d1.rounded_rectangle([(lx0 + 26, 510), (lx0 + 26 + hw, 692)], radius=14, fill=(18, 34, 52, 244), outline=cyan + (205,), width=2)
            d1.text((lx0 + 44, 530), "美联储利率 / 27点阵图", font=FONTS["small"], fill=(195, 218, 242, 242))
            d1.text((lx0 + 44, 584), "4.25% → 4.6%", font=FONTS["med_num"], fill=cyan + (255,))
            bx2 = lx0 + 26 + hw + 18
            d1.rounded_rectangle([(bx2, 510), (lx1 - 26, 692)], radius=14, fill=(46, 20, 24, 244), outline=gold + (220,), width=2)
            d1.text((bx2 + 22, 530), "美日政策利差焊死在", font=FONTS["small"], fill=(242, 215, 198, 242))
            d1.text((bx2 + 22, 580), "> 2.5%", font=FONTS["big_num_wide"], fill=gold + (255,))
            draw_wrapped(
                d1,
                "• 借便宜日元买高息美元资产照样稳赚息差，叠加日本实际利率 -1.1%，套息大军根本不愿撤回日本！",
                FONTS["body"], lx0 + 28, 722, cw - 56, (235, 242, 252, 248), line_gap=12, audit_tag=f"{self.mode}:P04_1",
            )
            self.register_windows("P04", 0, [win_sp_h])

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 172), (rx1, 880)], radius=22, fill=(42, 16, 22, 250), outline=gold + (255,), width=3)
            win_ep_h = LiveMediaSpec(
                box=(rx0 + 26, 198, rx1 - 26, 488),
                primary_src="ep05_tile_p01.jpg",
                secondary_src="ep05_tile_p09.jpg",
                badge_text="老雷主页合集 · 全球利率暗账三连篇",
                caption_text="连看《美联储加息》+《日本800万亿套息假回流》补齐全局",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="★ 主页合集必看",
                start_t=self.by_bid["B07"]["start_s"],
            )
            d2.text((rx0 + 28, 514), "▶ 点进主页合集补完前两期，宏观脉络彻底打通", font=FONTS["body_b"], fill=(255, 232, 196, 255))
            d2.rounded_rectangle([(rx0 + 26, 574), (rx1 - 26, 852)], radius=18, fill=(20, 14, 22, 248), outline=gold + (245,), width=3)
            q_lbl = "★ 老雷防割暴击卡（建议截图保存） ★"
            rcx = (rx0 + rx1) // 2
            d2.text((rcx - d2.textlength(q_lbl, font=FONTS["small_b"]) / 2, 602), q_lbl, font=FONTS["small_b"], fill=gold + (245,))
            d2.line([(rx0 + 56, 646), (rx1 - 56, 646)], fill=gold + (150,), width=1)
            draw_wrapped(
                d2,
                "「看懂实际利率和利差，才不被新闻鬼故事割韭菜」",
                FONTS["quote"], rx0 + 52, 676, cw - 104, (255, 255, 255, 255), line_gap=16, center_x=rcx,
            )
            self.register_windows("P04", 1, [win_sp_h, win_ep_h])

        self.audit_alpha("P04_1", l1)
        self.audit_alpha("P04_2", l2)
        return l1, l2

    # ---------------- P05: 4-NODE CLOCKWISE GLOWING TOPOLOGY (B08: #01->#02, B09: #03->#04) ----------------
    def get_p05_boxes(self) -> list[tuple[int, int, int, int]]:
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        if self.mode == "9x16":
            return [
                (CX - 284, 232, CX + 284, 444),
                (CX + 96, 674, R, 940),
                (CX - 284, 1168, CX + 284, 1380),
                (L, 674, CX - 96, 940),
            ]
        return [
            (CX - 334, 168, CX + 334, 356),
            (R - 580, 418, R, 634),
            (CX - 334, 696, CX + 334, 884),
            (L, 418, L + 580, 634),
        ]

    def get_p05_node_windows(self, step: int) -> list[LiveMediaSpec]:
        gold, amber, cyan, green = (250, 192, 58), (248, 148, 52), (72, 202, 255), (72, 232, 156)
        boxes = self.get_p05_boxes()
        srcs = [
            ("h_fed_hq.jpg", "利差>2.5%", gold),
            ("jp_supermarket.jpg", "实际-1.1%", amber),
            ("kazuo_ueda.jpg", "拒锁时间表", cyan),
            ("CHART_NIKKEI_716", "日经+716", green),
        ]
        out: list[LiveMediaSpec] = []
        for idx in range(min(4, step)):
            x0, y0, x1, y1 = boxes[idx]
            src, btxt, col = srcs[idx]
            if self.mode == "9x16" and idx in (1, 3):
                w_box = (x0 + 16, y0 + 60, x1 - 16, y0 + 150)
            else:
                w_box = (x0 + 16, y0 + 62, x0 + 198, y1 - 14)
            out.append(LiveMediaSpec(
                box=w_box,
                primary_src=src,
                secondary_src=None,
                badge_text=btxt,
                caption_text="",
                accent=col,
                radius=10,
                compact=True,
                start_t=self.by_bid["B08"]["start_s"],
            ))
        return out

    def get_p05_arcs(self) -> list[tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[int, int, int]]]:
        gold, amber, cyan, green = (250, 192, 58), (248, 148, 52), (72, 202, 255), (72, 232, 156)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        if self.mode == "9x16":
            return [
                ((CX + 284, 338), (R - 44, 455), (CX + 290, 670), amber),
                ((CX + 290, 944), (R - 44, 1155), (CX + 284, 1274), cyan),
                ((CX - 284, 1274), (L + 44, 1155), (CX - 290, 944), green),
                ((CX - 290, 670), (L + 44, 455), (CX - 284, 338), gold),
            ]
        return [
            ((CX + 334, 260), (R - 170, 260), (R - 290, 414), amber),
            ((R - 290, 638), (R - 170, 795), (CX + 334, 795), cyan),
            ((CX - 334, 795), (L + 170, 795), (L + 290, 638), green),
            ((L + 290, 414), (L + 170, 260), (CX - 334, 260), gold),
        ]

    def render_p05(self, base_hdr: Image.Image, step: int, step_prog: float) -> Image.Image:
        im = base_hdr.copy()
        d = ImageDraw.Draw(im)
        gold, amber, cyan, green = (250, 192, 58), (248, 148, 52), (72, 202, 255), (72, 232, 156)
        CX = self.SAFE_CX
        cy = 808 if self.mode == "9x16" else 526

        for r, a in ((102, 36), (88, 90)):
            d.ellipse([(CX - r, cy - r), (CX + r, cy + r)], outline=gold + (a,), width=2)
        d.ellipse([(CX - 80, cy - 80), (CX + 80, cy + 80)], fill=(18, 22, 34, 246), outline=gold + (245,), width=3)
        d.text((CX - d.textlength("资金流", font=FONTS["body_b"]) / 2, cy - 36), "资金流", font=FONTS["body_b"], fill=gold + (255,))
        d.text((CX - d.textlength("真账闭环", font=FONTS["body_b"]) / 2, cy + 4), "真账闭环", font=FONTS["body_b"], fill=(255, 255, 255, 255))

        boxes = self.get_p05_boxes()

        def draw_node(idx_n, badge, title, desc, col, alpha_scale=1.0):
            x0, y0, x1, y1 = boxes[idx_n]
            s = min(1.0, max(0.0, alpha_scale))
            if s <= 0.02:
                return
            a = int(244 * s)
            d.rounded_rectangle([(x0, y0), (x1, y1)], radius=18, fill=(16, 22, 34, a), outline=col + (int(242 * s),), width=3)
            bw = int(d.textlength(badge, font=FONTS["small"])) + 24
            d.rounded_rectangle([(x0 + 16, y0 + 14), (x0 + 16 + bw, y0 + 50)], radius=8, fill=col + (int(238 * s),))
            d.text((x0 + 28, y0 + 19), badge, font=FONTS["small"], fill=(12, 14, 20, int(255 * s)))
            if self.mode == "9x16" and idx_n in (1, 3):
                draw_wrapped(d, title, FONTS["small_b"], x0 + 16, y0 + 158, (x1 - x0) - 32, (255, 255, 255, int(255 * s)), line_gap=4)
                draw_wrapped(d, desc, FONTS["tiny"], x0 + 16, y1 - 44, (x1 - x0) - 32, (205, 218, 236, int(242 * s)), line_gap=3)
            else:
                tx = x0 + 214
                tw_n = (x1 - 16) - tx
                draw_wrapped(d, title, FONTS["body_b"], tx, y0 + 66, tw_n, (255, 255, 255, int(255 * s)), line_gap=6)
                draw_wrapped(d, desc, FONTS["tiny"], tx, y1 - 54, tw_n, (205, 218, 236, int(242 * s)), line_gap=4)

        arcs = self.get_p05_arcs()
        nodes_meta = [
            ("#01 美日利差>2.5%", "借日元买美元仍稳赚", "4.25%对1.5%息差悬殊", gold),
            ("#02 实际利率-1.1%", "国内借钱仍低于通胀", "资金不急撤回日本银行", amber),
            ("#03 植田拒锁时间表", "发布会只说逐次看数据", "彻底打消激进紧缩恐慌", cyan),
            ("#04 套息回补逼空", "日经暴涨716·日元回161", "完成新一轮多空收割闭环", green),
        ]

        if step >= 1:
            p = step_prog if step == 1 else 1.0
            draw_node(0, *nodes_meta[0], min(1.0, p * 2.5))
        if step >= 2:
            p = step_prog if step == 2 else 1.0
            draw_glowing_arc(d, *arcs[0][:3], min(1.0, p * 2.0), arcs[0][3])
            if p > 0.20:
                draw_node(1, *nodes_meta[1], min(1.0, (p - 0.20) * 2.2))
        if step >= 3:
            p = step_prog if step == 3 else 1.0
            draw_glowing_arc(d, *arcs[1][:3], min(1.0, p * 2.0), arcs[1][3])
            if p > 0.20:
                draw_node(2, *nodes_meta[2], min(1.0, (p - 0.20) * 2.2))
        if step >= 4:
            p = step_prog if step == 4 else 1.0
            draw_glowing_arc(d, *arcs[2][:3], min(1.0, p * 2.2), arcs[2][3])
            if p > 0.18:
                draw_node(3, *nodes_meta[3], min(1.0, (p - 0.18) * 2.4))
            if p > 0.45:
                draw_glowing_arc(d, *arcs[3][:3], min(1.0, (p - 0.45) * 2.0), arcs[3][3])
        return im

    # ---------------- P06: B10 7:2 DISSENT SIGNAL -> B11 TWO 2027 LANDMINES (SME WALL -> 162 MOF AMBUSH) ----------------
    def build_p06(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        amber, red, gold, cyan = (248, 168, 54), (242, 72, 78), (252, 198, 64), (72, 202, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 6, "2027 真暗雷：7:2 罕见分裂与 162 干预红线", "被媒体忽略的危险信号 · 中小企利息墙反噬与财务省深夜突袭", red)

        c0_desc = "9 名审议委员中，浅田统一郎与佐藤绫乃两位委员罕见投下反对票要求暂停观望；连植田和男也在发布会上反复点名：必须紧盯日本中小企业的利息支付负担！"
        m1_desc = "日本中小企与房贷家庭习惯了 30 年零利率！明年 3 月若按每季度一刀继续奔向 2%，高息墙将直接反噬本土企业与天量国债！"
        m2_desc = "日元卡在 161–162 敏感区，日本财务省随时可能深夜突袭抛美元拉日元，把高杠杆追空散户双向绞杀得渣都不剩！"

        if self.mode == "9x16":
            win_v72 = LiveMediaSpec(
                box=(L + 24, 294, R - 24, 488),
                primary_src="kazuo_ueda.jpg",
                secondary_src="k_boj_hq.jpg",
                badge_text="危险信号 · 7:2 分裂表决与植田发布会警告",
                caption_text="浅田统一郎、佐藤绫乃投反对票  |  植田罕见点名中小企利息负担",
                accent=amber,
                split_mode="split_lr",
                stamp_alert="7 : 2 内部裂痕",
                start_t=self.by_bid["B10"]["start_s"],
            )
            d1.rounded_rectangle([(L, 218), (R, 660)], radius=20, fill=(24, 18, 28, 244), outline=amber + (235,), width=3)
            d1.text((L + 26, 240), "决议隐藏警报｜两票公开反对 · 央行内部开始发抖", font=FONTS["card_title_sm"], fill=gold + (255,))
            draw_wrapped(d1, c0_desc, FONTS["body_sm"], L + 28, 504, W_S - 56, (244, 238, 242, 248), line_gap=9, audit_tag=f"{self.mode}:P06_1")
            self.register_windows("P06", 0, [win_v72])

            # l2 (B11 0%..62%): Landmine 01 (2027.03 -> 2% SME interest wall) ONLY!
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 684), (R, 1022)], radius=20, fill=(32, 16, 22, 246), outline=amber + (235,), width=3)
            d2.rounded_rectangle([(L + 22, 704), (L + 162, 752)], radius=9, fill=amber + (248,))
            d2.text((L + 38, 711), "暗雷 01", font=FONTS["body_b"], fill=(16, 14, 18, 255))
            d2.text((L + 178, 710), "2027.03 迈向 2%：中小企与国债利息墙", font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
            win_m1 = LiveMediaSpec(
                box=(L + 22, 768, L + 292, 1004),
                primary_src="machine_tool.jpg",
                secondary_src="jp_lawson.jpg",
                badge_text="日本中小企",
                caption_text="30年零息温水煮青蛙",
                accent=amber,
                split_mode="cycle",
                radius=12,
                compact=True,
                start_t=self.by_bid["B11"]["start_s"],
            )
            draw_wrapped(d2, m1_desc, FONTS["body_sm"], L + 312, 776, (R - 24) - (L + 312), (246, 238, 238, 248), line_gap=10, audit_tag=f"{self.mode}:P06_2")
            self.register_windows("P06", 1, [win_v72, win_m1])

            # l3 (B11 62%..100%): Appends Landmine 02 (161-162 MOF midnight FX intervention)
            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(L, 1044), (R, 1384)], radius=20, fill=(38, 14, 20, 248), outline=red + (245,), width=3)
            d3.rounded_rectangle([(L + 22, 1064), (L + 162, 1112)], radius=9, fill=red + (250,))
            d3.text((L + 38, 1071), "暗雷 02", font=FONTS["body_b"], fill=(255, 250, 245, 255))
            d3.text((L + 178, 1070), "161–162 敏感区：财务省随时深夜突袭干预", font=FONTS["card_title_sm"], fill=gold + (255,))
            win_m2 = LiveMediaSpec(
                box=(L + 22, 1128, L + 292, 1366),
                primary_src="CHART_WHIPSAW_162",
                secondary_src="k_mof_japan.jpg",
                badge_text="162 干预红线",
                caption_text="财务省深夜抛美元",
                accent=red,
                split_mode="cycle",
                radius=12,
                compact=True,
                start_t=self.by_bid["B11"]["start_s"] + 16.0,
            )
            draw_wrapped(d3, m2_desc, FONTS["body_sm"], L + 312, 1136, (R - 24) - (L + 312), (250, 238, 240, 250), line_gap=10, audit_tag=f"{self.mode}:P06_3")
            self.register_windows("P06", 2, [win_v72, win_m1, win_m2])
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            win_v72_h = LiveMediaSpec(
                box=(lx0 + 24, 254, lx1 - 24, 548),
                primary_src="kazuo_ueda.jpg",
                secondary_src="k_boj_hq.jpg",
                badge_text="7:2 罕见分裂 · 浅田统一郎与佐藤绫乃投反对票",
                caption_text="植田发布会罕见反复点名：紧盯日本中小企业利息负担",
                accent=amber,
                split_mode="split_lr",
                stamp_alert="7 : 2 内部裂痕",
                start_t=self.by_bid["B10"]["start_s"],
            )
            d1.rounded_rectangle([(lx0, 172), (lx1, 880)], radius=22, fill=(24, 18, 28, 244), outline=amber + (235,), width=3)
            d1.text((lx0 + 26, 198), "被忽视的警报｜7:2 分裂表决与利息警告", font=FONTS["card_title_sm"], fill=gold + (255,))
            draw_wrapped(d1, c0_desc, FONTS["body"], lx0 + 28, 576, cw - 56, (244, 238, 242, 248), line_gap=13, audit_tag=f"{self.mode}:P06_1")
            d1.rounded_rectangle([(lx0 + 28, 768), (lx1 - 28, 854)], radius=14, fill=(46, 24, 26, 242), outline=amber + (195,), width=2)
            d1.text((lx0 + 46, 794), "潜台词：30 年零利率温水煮青蛙已逼近实体承受极限！", font=FONTS["body_b"], fill=gold + (255,))
            self.register_windows("P06", 0, [win_v72_h])

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 172), (rx1, 514)], radius=20, fill=(32, 16, 22, 246), outline=amber + (235,), width=3)
            d2.rounded_rectangle([(rx0 + 22, 194), (rx0 + 158, 242)], radius=9, fill=amber + (248,))
            d2.text((rx0 + 38, 201), "暗雷 01", font=FONTS["body_b"], fill=(16, 14, 18, 255))
            d2.text((rx0 + 174, 200), "2027.03 奔向 2% 中小企利息墙", font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
            win_m1_h = LiveMediaSpec(
                box=(rx0 + 22, 258, rx0 + 296, 494),
                primary_src="machine_tool.jpg",
                secondary_src="jp_lawson.jpg",
                badge_text="日本中小企承压",
                caption_text="每季度一刀迈向2%",
                accent=amber,
                split_mode="cycle",
                radius=12,
                compact=True,
                start_t=self.by_bid["B11"]["start_s"],
            )
            draw_wrapped(d2, m1_desc, FONTS["body_sm"], rx0 + 316, 266, (rx1 - 24) - (rx0 + 316), (246, 238, 238, 248), line_gap=11, audit_tag=f"{self.mode}:P06_2")
            self.register_windows("P06", 1, [win_v72_h, win_m1_h])

            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(rx0, 536), (rx1, 880)], radius=20, fill=(38, 14, 20, 248), outline=red + (245,), width=3)
            d3.rounded_rectangle([(rx0 + 22, 558), (rx0 + 158, 606)], radius=9, fill=red + (250,))
            d3.text((rx0 + 38, 565), "暗雷 02", font=FONTS["body_b"], fill=(255, 250, 245, 255))
            d3.text((rx0 + 174, 564), "161–162 财务省深夜突袭干预", font=FONTS["card_title_sm"], fill=gold + (255,))
            win_m2_h = LiveMediaSpec(
                box=(rx0 + 22, 622, rx0 + 296, 860),
                primary_src="CHART_WHIPSAW_162",
                secondary_src="k_mof_japan.jpg",
                badge_text="162 干预警戒区",
                caption_text="财务省突袭双向绞杀",
                accent=red,
                split_mode="cycle",
                radius=12,
                compact=True,
                start_t=self.by_bid["B11"]["start_s"] + 16.0,
            )
            draw_wrapped(d3, m2_desc, FONTS["body_sm"], rx0 + 316, 630, (rx1 - 24) - (rx0 + 316), (250, 238, 240, 250), line_gap=11, audit_tag=f"{self.mode}:P06_3")
            self.register_windows("P06", 2, [win_v72_h, win_m1_h, win_m2_h])

        for idx, layer in enumerate((l1, l2, l3), 1):
            self.audit_alpha(f"P06_{idx}", layer)
        return l1, l2, l3

    # ---------------- P07: B12 TRANSITION BANNER (ZERO SPOILER) -> B13 ENTERPRISE OPP 01 -> OPP 02 ----------------
    def build_p07(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        gold, cyan = (250, 192, 58), (72, 202, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        # l0 (B12 transition): Shows header + live macro transition intro banner ONLY (cards 01 & 02 100% hidden!)
        l0 = self.new_rgba()
        d0 = ImageDraw.Draw(l0)
        self.draw_header(d0, 7, "老板必看：企业的 2 个确定性真机会", "行动指南（企业篇）· 趁日元 161 窗口锁成本、借日企承压抢份额", gold)

        if self.mode == "9x16":
            d0.rounded_rectangle([(L, 380), (R, 1080)], radius=24, fill=(14, 22, 36, 242), outline=gold + (235,), width=3)
            win_tr = LiveMediaSpec(
                box=(L + 28, 410, R - 28, 830),
                primary_src="k_yokohama_port.jpg",
                secondary_src="l_smart_factory.jpg",
                badge_text="全景推演 · 日本 1.5% 加息冲击波下的产业大洗牌",
                caption_text="谁能趁 161 低汇率窗口捡便宜？谁又能抢走日本本土承压产能？",
                accent=gold,
                split_mode="split_lr",
                start_t=self.by_bid["B12"]["start_s"],
            )
            t_q = "31 年最高加息落地：老板与企业如何抓准 2 个确定性红利？"
            d0.text((CX - d0.textlength(t_q, font=FONTS["body_b"]) / 2, 876), t_q, font=FONTS["body_b"], fill=gold + (255,))
            t_s = "一边锁定上游低日元采购红利 · 一边抢占欧美与东南亚日系替代窗口"
            d0.text((CX - d0.textlength(t_s, font=FONTS["small"]) / 2, 946), t_s, font=FONTS["small"], fill=(215, 228, 245, 245))
            self.register_windows("P07", 0, [win_tr])
        else:
            d0.rounded_rectangle([(L + 120, 206), (R - 120, 846)], radius=24, fill=(14, 22, 36, 242), outline=gold + (235,), width=3)
            win_tr_h = LiveMediaSpec(
                box=(L + 156, 236, R - 156, 680),
                primary_src="k_yokohama_port.jpg",
                secondary_src="l_smart_factory.jpg",
                badge_text="产业推演 · 日本 1.5% 加息落地后的企业破局之道",
                caption_text="左：跨境精密供应链锁汇采购窗口  |  右：中国高端制造抢占日系份额",
                accent=gold,
                split_mode="split_lr",
                start_t=self.by_bid["B12"]["start_s"],
            )
            t_q = "看懂底账与两颗暗雷：企业今年最确定的 2 个现实机会在哪？"
            d0.text((CX - d0.textlength(t_q, font=FONTS["card_title"]) / 2, 720), t_q, font=FONTS["card_title"], fill=gold + (255,))
            t_s = "不赌单边汇率涨跌 · 用供应链采购锁汇与国产替代吃下确定性利润"
            d0.text((CX - d0.textlength(t_s, font=FONTS["body"]) / 2, 782), t_s, font=FONTS["body"], fill=(215, 228, 245, 245))
            self.register_windows("P07", 0, [win_tr_h])

        c1_body = "做跨境供应链与精密设备采购的企业，趁日元仍滞留在 161 低位窗口，抓紧分批锁定日本上游精密设备、元器件与原料采购价；同时配好远期锁汇，防财务省在 162 突袭干预吞掉汇兑利润！"
        c2_body = "日本本土中小企业融资成本飙升、扩产承压，国内高端制造与国产替代迎来黄金窗口——高性价比工业母机、汽配与消费电子供应链，正当时加速抢占欧美与东南亚日系市场份额！"

        base_hdr = self.new_rgba()
        self.draw_header(ImageDraw.Draw(base_hdr), 7, "老板必看：企业的 2 个确定性真机会", "行动指南（企业篇）· 趁日元 161 窗口锁成本、借日企承压抢份额", gold)
        l1 = base_hdr.copy()
        d1 = ImageDraw.Draw(l1)

        if self.mode == "9x16":
            wins_v: list[LiveMediaSpec] = []

            def draw_ent_v(draw, y0, y1, num, title, body, foot, col, tag, m_cfg):
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=22, fill=(14, 24, 38, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(L + 26, y0 + 20), (L + 122, y0 + 80)], radius=12, fill=col + (248,))
                draw.text((L + 49, y0 + 26), num, font=FONTS["card_title"], fill=(10, 16, 24, 255))
                draw.text((L + 142, y0 + 28), title, font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                wins_v.append(LiveMediaSpec(
                    box=(L + 26, y0 + 94, R - 26, y0 + 284),
                    primary_src=m_cfg[0],
                    secondary_src=m_cfg[1],
                    badge_text=m_cfg[2],
                    caption_text=m_cfg[3],
                    accent=col,
                    split_mode=m_cfg[4],
                    start_t=self.by_bid["B13"]["start_s"],
                ))
                draw_wrapped(draw, body, FONTS["body_sm"], L + 28, y0 + 300, W_S - 56, (228, 240, 252, 248), line_gap=9, audit_tag=tag)
                draw.rounded_rectangle([(L + 28, y1 - 78), (R - 28, y1 - 20)], radius=12, fill=(22, 36, 56, 242), outline=col + (185,), width=1)
                draw.text((L + 48, y1 - 64), foot, font=FONTS["small_b"], fill=col + (255,))

            draw_ent_v(
                d1, 222, 788, "01", "趁 161 锁日本上游设备原料 + 远期锁汇", c1_body,
                "风控铁律：分批锁采购价 + 远期锁汇防 162 突袭反噬", gold, f"{self.mode}:P07_1",
                ("k_yokohama_port.jpg", "semiconductor_device_fabrication.jpg", "跨境采购 · 日本精密元器件与港口物流", "趁 161 低日元锁定上游成本 · 远期外汇对冲 162 干预风险", "split_lr"),
            )
            self.register_windows("P07", 1, list(wins_v))

            l2 = l1.copy()
            draw_ent_v(
                ImageDraw.Draw(l2), 812, 1380, "02", "借日系中小企扩产承压，抢占全球替代份额", c2_body,
                "出海窗口：工业母机 / 汽配 / 消费电子加速吃下日系份额", cyan, f"{self.mode}:P07_2",
                ("l_smart_factory.jpg", "V_FAC", "中国智造产线 · 高性价比高端替代出海", "日本本土中小企受困高息墙 · 国产硬科技抢占欧美东南亚", "pip"),
            )
            self.register_windows("P07", 2, list(wins_v))
        else:
            cw = (W_S - 32) // 2
            wins_h: list[LiveMediaSpec] = []

            def draw_ent_h(draw, idx, num, title, body, foot, col, tag, m_cfg):
                cx0 = L + idx * (cw + 32)
                cx1 = cx0 + cw
                draw.rounded_rectangle([(cx0, 174), (cx1, 880)], radius=22, fill=(14, 24, 38, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(cx0 + 26, 200), (cx0 + 120, 262)], radius=12, fill=col + (248,))
                draw.text((cx0 + 48, 206), num, font=FONTS["card_title"], fill=(10, 16, 24, 255))
                draw.text((cx0 + 140, 208), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                wins_h.append(LiveMediaSpec(
                    box=(cx0 + 26, 280, cx1 - 26, 530),
                    primary_src=m_cfg[0],
                    secondary_src=m_cfg[1],
                    badge_text=m_cfg[2],
                    caption_text=m_cfg[3],
                    accent=col,
                    split_mode=m_cfg[4],
                    start_t=self.by_bid["B13"]["start_s"],
                ))
                draw_wrapped(draw, body, FONTS["body_sm"], cx0 + 28, 550, cw - 56, (228, 240, 252, 248), line_gap=11, audit_tag=tag)
                draw.rounded_rectangle([(cx0 + 28, 766), (cx1 - 28, 854)], radius=14, fill=(22, 36, 56, 242), outline=col + (185,), width=2)
                draw.text((cx0 + 46, 792), foot, font=FONTS["body_b"], fill=col + (255,))

            draw_ent_h(
                d1, 0, "01", "趁 161 锁日本设备原料+远期锁汇", c1_body,
                "抓手：分批锁日本上游采购 + 远期锁汇防162反噬", gold, f"{self.mode}:P07_1",
                ("k_yokohama_port.jpg", "semiconductor_device_fabrication.jpg", "跨境供应链 · 精密元器件与港口采购", "趁日元 161 低位窗口锁成本 · 配远期锁汇防财务省突袭", "split_lr"),
            )
            self.register_windows("P07", 1, list(wins_h))

            l2 = l1.copy()
            draw_ent_h(
                ImageDraw.Draw(l2), 1, "02", "借日企加息承压抢占全球替代份额", c2_body,
                "赛道：工业母机 + 汽配 + 电子抢占欧美东南亚", cyan, f"{self.mode}:P07_2",
                ("l_smart_factory.jpg", "V_FAC", "中国高端制造 · 抢占欧美与东南亚日系份额", "日本中小企受困融资成本上升 · 国产供应链迎来替代黄金期", "pip"),
            )
            self.register_windows("P07", 2, list(wins_h))

        for idx, layer in enumerate((l0, l1, l2)):
            self.audit_alpha(f"P07_{idx}", layer)
        return l0, l1, l2

    # ---------------- P08: PERSONAL OPPORTUNITIES 01 (B14) -> 02 (B15a) -> 03 (B15b) ----------------
    def build_p08(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        green, red, gold = (72, 232, 156), (242, 78, 84), (250, 192, 58)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        cards = [
            (
                "01",
                "赴日旅游 / 留学 / 代购刚需：161 分 2–3 批锁汇",
                "有真实赴日消费或学费刚需的朋友，161 附近千万别死赌最低点！直接分 2–3 批换汇锁成本，防止财务省半夜突袭干预，一觉醒来换汇瞬间变贵 5%！",
                green,
                ("k_shibuya_crowd.jpg", "k_yen_notes.jpg", "赴日换汇刚需", "161分批锁汇防突袭贵5%", "split_lr", "★ 分2-3批锁汇"),
            ),
            (
                "02",
                "远离 161–162 高杠杆外汇与币圈单边赌博",
                "161 到 162 就是最典型的央行与财务省“多空双杀绞肉机”！散户千万别开高倍杠杆赌单边突破，管住手零杠杆观望，就已经赢过 80% 的冲动散户。",
                red,
                ("CHART_WHIPSAW_162", None, "多空绞肉机", "161-162双向插针爆仓区", "single", "【禁】严禁高杠杆"),
            ),
            (
                "03",
                "黄金与避险底仓：回调分批配，绝不追高梭哈",
                "日美同时维持高息周期、全球主权债利息压力越滚越大，黄金短线虽有震荡，但长线避险配置逻辑根本没破——只适合趁回调分批建底仓，绝不追高一把梭哈！",
                gold,
                ("gold_bullion.jpg", "k_us_treasury.jpg", "黄金避险底仓", "主权债高息承压支撑长线金价", "split_lr", "★ 回调分批配"),
            ),
        ]

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 8, "普通人的 5 个落地机会（上）：01–03", "行动指南（个人篇）· 换汇锁成本、远离高杠杆绞肉机与黄金底仓", green)

        if self.mode == "9x16":
            wins_v: list[LiveMediaSpec] = []

            def make_card_v(draw, idx, num, title, desc, col, m_cfg, tag_id):
                y0 = 224 + idx * 384
                y1 = y0 + 362
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=20, fill=(14, 26, 28, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(L + 22, y0 + 18), (L + 110, y0 + 74)], radius=12, fill=col + (248,))
                draw.text((L + 43, y0 + 23), num, font=FONTS["card_title"], fill=(12, 16, 18, 255))
                draw.text((L + 128, y0 + 26), title, font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw.line([(L + 22, y0 + 90), (R - 22, y0 + 90)], fill=(58, 92, 96, 185), width=1)

                wx0, wy0, wx1, wy1 = L + 22, y0 + 104, L + 306, y1 - 18
                wins_v.append(LiveMediaSpec(
                    box=(wx0, wy0, wx1, wy1),
                    primary_src=m_cfg[0],
                    secondary_src=m_cfg[1],
                    badge_text=m_cfg[2],
                    caption_text=m_cfg[3],
                    accent=col,
                    split_mode=m_cfg[4],
                    stamp_alert=m_cfg[5],
                    radius=12,
                    compact=True,
                    start_t=self.by_bid["B14"]["start_s"] + idx * 14.0,
                ))
                tx0 = wx1 + 22
                tw_col = (R - 24) - tx0
                draw_wrapped(draw, desc, FONTS["body_sm"], tx0, y0 + 112, tw_col, (232, 244, 242, 248), line_gap=11, audit_tag=tag_id)

            make_card_v(d1, 0, *cards[0], f"{self.mode}:P08_1")
            self.register_windows("P08", 0, list(wins_v))
            l2 = l1.copy()
            make_card_v(ImageDraw.Draw(l2), 1, *cards[1], f"{self.mode}:P08_2")
            self.register_windows("P08", 1, list(wins_v))
            l3 = l2.copy()
            make_card_v(ImageDraw.Draw(l3), 2, *cards[2], f"{self.mode}:P08_3")
            self.register_windows("P08", 2, list(wins_v))
        else:
            gap = 24
            cw3 = (W_S - 2 * gap) // 3
            short_ttls = ["161刚需分2-3批锁汇", "远离高杠杆多空绞肉机", "黄金底仓回调分批配"]
            wins_h: list[LiveMediaSpec] = []

            def make_card_h(draw, idx, num, _title, desc, col, m_cfg, tag_id):
                cx0 = L + idx * (cw3 + gap)
                cx1 = cx0 + cw3
                draw.rounded_rectangle([(cx0, 174), (cx1, 880)], radius=22, fill=(14, 26, 28, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(cx0 + 22, 198), (cx0 + 108, 256)], radius=12, fill=col + (248,))
                draw.text((cx0 + 43, 204), num, font=FONTS["card_title"], fill=(12, 16, 18, 255))
                draw.text((cx0 + 124, 208), short_ttls[idx], font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))

                wins_h.append(LiveMediaSpec(
                    box=(cx0 + 22, 276, cx1 - 22, 512),
                    primary_src=m_cfg[0],
                    secondary_src=m_cfg[1],
                    badge_text=m_cfg[2],
                    caption_text=m_cfg[3],
                    accent=col,
                    split_mode=m_cfg[4],
                    stamp_alert=m_cfg[5],
                    radius=12,
                    compact=True,
                    start_t=self.by_bid["B14"]["start_s"] + idx * 14.0,
                ))
                draw_wrapped(draw, desc, FONTS["body_sm"], cx0 + 24, 536, cw3 - 48, (232, 244, 242, 248), line_gap=13, audit_tag=tag_id)

            make_card_h(d1, 0, *cards[0], f"{self.mode}:P08_1")
            self.register_windows("P08", 0, list(wins_h))
            l2 = l1.copy()
            make_card_h(ImageDraw.Draw(l2), 1, *cards[1], f"{self.mode}:P08_2")
            self.register_windows("P08", 1, list(wins_h))
            l3 = l2.copy()
            make_card_h(ImageDraw.Draw(l3), 2, *cards[2], f"{self.mode}:P08_3")
            self.register_windows("P08", 2, list(wins_h))

        for idx, layer in enumerate((l1, l2, l3), 1):
            self.audit_alpha(f"P08_{idx}", layer)
        return l1, l2, l3

    # ---------------- P09: PERSONAL OPPS 04 (B16a) -> 05 (B16b) -> RULE 24 RED-GOLD-WHITE 【汇率避坑转发卡】 (B17) ----------------
    def build_p09(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        cyan, gold, red, white_c = (82, 206, 255), (252, 198, 64), (238, 58, 64), (252, 250, 246)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        c4_desc = "避开高度依赖低息外资的高估值纯概念股；一手拿稳高股息现金流资产当压舱石，一手重点关注受益于日系供应链份额替代的硬科技与高端制造！"
        c5_desc = "把「①实际利率（名义−通胀）+ ②跨境利差 + ③发布会措辞」三步验账法装进脑子，以后不管哪个央行发公告，先算两笔账，彻底免疫标题党收割！"

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 9, "普通人的 5 个机会（下）+ 汇率避坑转发卡", "行动指南 04–05 与社交防割对照卡 · 建议先收藏再转给朋友", gold)

        if self.mode == "9x16":
            wins_v: list[LiveMediaSpec] = []

            def draw_p09_v(draw, idx, num, title, desc, col, m_cfg, tag):
                y0 = 220 + idx * 334
                y1 = y0 + 314
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=20, fill=(14, 24, 34, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(L + 22, y0 + 16), (L + 110, y0 + 68)], radius=10, fill=col + (248,))
                draw.text((L + 43, y0 + 21), num, font=FONTS["card_title_sm"], fill=(10, 16, 22, 255))
                draw.text((L + 128, y0 + 22), title, font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw.line([(L + 22, y0 + 82), (R - 22, y0 + 82)], fill=(58, 86, 112, 185), width=1)
                wx0, wy0, wx1, wy1 = L + 22, y0 + 96, L + 292, y1 - 16
                wins_v.append(LiveMediaSpec(
                    box=(wx0, wy0, wx1, wy1),
                    primary_src=m_cfg[0],
                    secondary_src=m_cfg[1],
                    badge_text=m_cfg[2],
                    caption_text=m_cfg[3],
                    accent=col,
                    split_mode=m_cfg[4],
                    radius=12,
                    compact=True,
                    start_t=self.by_bid["B16"]["start_s"] + idx * 12.0,
                ))
                tx0 = wx1 + 22
                draw_wrapped(draw, desc, FONTS["body_sm"], tx0, y0 + 102, (R - 24) - tx0, (232, 242, 250, 248), line_gap=10, audit_tag=tag)

            draw_p09_v(
                d1, 0, "04", "A 股 / 港股哑铃底仓：高股息 + 日系替代硬科技", c4_desc, cyan,
                ("l_shanghai_lujiazui.jpg", "l_smart_factory.jpg", "哑铃配置策略", "高股息现金流 + 硬科技替代", "split_lr"),
                f"{self.mode}:P09_4",
            )
            self.register_windows("P09", 0, list(wins_v))

            l2 = l1.copy()
            draw_p09_v(
                ImageDraw.Draw(l2), 1, "05", "央行议息三步验账心法：彻底免疫新闻标题党", c5_desc, gold,
                ("k_boj_hq.jpg", "h_fed_hq.jpg", "三步验账工具", "实际利率 + 跨境利差 + 措辞", "split_lr"),
                f"{self.mode}:P09_5",
            )
            self.register_windows("P09", 1, list(wins_v))

            # l3 (B17): Prominent Red-Gold-White 【汇率避坑转发卡】 (Rule 24)
            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            fy0, fy1 = 890, 1384
            d3.rounded_rectangle([(L, fy0), (R, fy1)], radius=22, fill=(52, 12, 18, 252), outline=gold + (255,), width=4)
            d3.rounded_rectangle([(L + 16, fy0 + 16), (R - 16, fy0 + 68)], radius=12, fill=gold + (255,))
            badge = "★ 建议转给准备去日本旅游/留学，或爱盯汇率炒金的朋友 ★"
            d3.text((CX - d3.textlength(badge, font=FONTS["small_b"]) / 2, fy0 + 27), badge, font=FONTS["small_b"], fill=(20, 12, 12, 255))

            d3.text((L + 26, fy0 + 86), "老雷【2027 汇率与黄金避坑对照卡】3 句保命口诀：", font=FONTS["body_b"], fill=white_c + (255,))
            pills = [
                ("口诀 01｜161 分批锁汇", "旅游留学刚需分 2–3 批换，防半夜干预瞬间贵 5%"),
                ("口诀 02｜162 严防突袭", "财务省干预红线高危区，散户坚决零杠杆不赌单边"),
                ("口诀 03｜黄金回调分批", "日美高息主权债承压长线稳，只回调分批绝不梭哈"),
            ]
            for pi, (pt, ps) in enumerate(pills):
                py = fy0 + 136 + pi * 84
                d3.rounded_rectangle([(L + 24, py), (R - 24, py + 72)], radius=12, fill=(28, 12, 18, 248), outline=red + (240,), width=2)
                d3.rounded_rectangle([(L + 34, py + 12), (L + 296, py + 60)], radius=8, fill=red + (252,))
                d3.text((L + 48, py + 19), pt, font=FONTS["small_b"], fill=white_c + (255,))
                d3.text((L + 312, py + 20), ps, font=FONTS["small_b"], fill=gold + (255,))

            foot = "▶ 你劝他他嫌扫兴，直接把这张卡转给他看，省得冲进 162 当炮灰！"
            d3.text((CX - d3.textlength(foot, font=FONTS["small_b"]) / 2, fy1 - 44), foot, font=FONTS["small_b"], fill=white_c + (255,))
            self.register_windows("P09", 2, list(wins_v))
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R
            wins_h: list[LiveMediaSpec] = []

            def draw_p09_h(draw, cx0, cx1, num, title, desc, col, m_cfg, tag):
                draw.rounded_rectangle([(cx0, 168), (cx1, 566)], radius=20, fill=(14, 24, 34, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(cx0 + 22, 190), (cx0 + 108, 244)], radius=10, fill=col + (248,))
                draw.text((cx0 + 43, 196), num, font=FONTS["card_title_sm"], fill=(10, 16, 22, 255))
                draw.text((cx0 + 124, 198), title, font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                wins_h.append(LiveMediaSpec(
                    box=(cx0 + 22, 262, cx0 + 322, 544),
                    primary_src=m_cfg[0],
                    secondary_src=m_cfg[1],
                    badge_text=m_cfg[2],
                    caption_text=m_cfg[3],
                    accent=col,
                    split_mode=m_cfg[4],
                    radius=12,
                    compact=True,
                    start_t=self.by_bid["B16"]["start_s"],
                ))
                tx0 = cx0 + 342
                draw_wrapped(draw, desc, FONTS["body_sm"], tx0, 270, (cx1 - 24) - tx0, (232, 242, 250, 248), line_gap=11, audit_tag=tag)

            draw_p09_h(
                d1, lx0, lx1, "04", "A/港股哑铃底仓：高股息+替代硬科技", c4_desc, cyan,
                ("l_shanghai_lujiazui.jpg", "l_smart_factory.jpg", "哑铃底仓策略", "高股息 + 日系替代硬科技", "split_lr"),
                f"{self.mode}:P09_4",
            )
            self.register_windows("P09", 0, list(wins_h))

            l2 = l1.copy()
            draw_p09_h(
                ImageDraw.Draw(l2), rx0, rx1, "05", "三步验账心法：彻底免疫新闻标题党", c5_desc, gold,
                ("k_boj_hq.jpg", "h_fed_hq.jpg", "央行验账三指标", "实际利率+跨境利差+措辞", "split_lr"),
                f"{self.mode}:P09_5",
            )
            self.register_windows("P09", 1, list(wins_h))

            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            fy0, fy1 = 588, 882
            d3.rounded_rectangle([(L, fy0), (R, fy1)], radius=22, fill=(52, 12, 18, 252), outline=gold + (255,), width=4)
            d3.text((L + 28, fy0 + 20), "老雷防割清单｜【2027 汇率与黄金避坑转发卡】", font=FONTS["card_title"], fill=white_c + (255,))
            badge = "★ 建议转给准备去日本旅游/留学，或爱盯汇率炒金的朋友 ★"
            bw_b = int(d3.textlength(badge, font=FONTS["small_b"])) + 36
            d3.rounded_rectangle([(R - bw_b - 22, fy0 + 16), (R - 22, fy0 + 64)], radius=12, fill=gold + (255,))
            d3.text((R - bw_b - 4, fy0 + 26), badge, font=FONTS["small_b"], fill=(20, 12, 12, 255))

            gap = 20
            pw3 = (W_S - 52 - 2 * gap) // 3
            pills_h = [
                ("161 分2-3批锁汇", "旅游留学刚需分批换，防半夜干预变贵5%"),
                ("162 严防突袭干预", "财务省高危红线，远离高杠杆双向绞肉机"),
                ("黄金回调分批建仓", "主权债承压长线稳，回调分批配绝不梭哈"),
            ]
            for pi, (pt, ps) in enumerate(pills_h):
                px0 = L + 26 + pi * (pw3 + gap)
                px1 = px0 + pw3
                d3.rounded_rectangle([(px0, fy0 + 82), (px1, fy0 + 216)], radius=14, fill=(26, 12, 18, 248), outline=red + (240,), width=2)
                d3.rounded_rectangle([(px0 + 16, fy0 + 96), (px0 + 246, fy0 + 138)], radius=8, fill=red + (252,))
                d3.text((px0 + 30, fy0 + 103), pt, font=FONTS["small_b"], fill=white_c + (255,))
                draw_wrapped(d3, ps, FONTS["small"], px0 + 18, fy0 + 150, pw3 - 36, gold + (255,), line_gap=6)

            foot = "▶ 你劝他他嫌你扫兴，直接把这张避坑对照卡转给他看，省得他冲进 162 干预红线当炮灰！"
            d3.text((CX - d3.textlength(foot, font=FONTS["body_b"]) / 2, fy1 - 52), foot, font=FONTS["body_b"], fill=white_c + (255,))
            self.register_windows("P09", 2, list(wins_h))

        for idx, layer in enumerate((l1, l2, l3), 1):
            self.audit_alpha(f"P09_{idx}", layer)
        return l1, l2, l3

    # ---------------- P10: B18 CLOSING MAXIM FREEZE + 162 / MARCH WATCH COMMITMENT (RULE 15 & 25) ----------------
    def build_p10(self) -> Image.Image:
        gold, red, white_c = (252, 198, 64), (238, 62, 68), (252, 250, 246)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX
        im = self.new_rgba()
        d = ImageDraw.Draw(im)
        self.draw_header(d, 10, "终局思考：穿透标题党，盯紧真实利率与预期差", "老雷拆暗账 · 第一季 EP08 结语", gold)

        quote_txt = "金融市场从不为新闻标题的数字买单，它只为「预期差」和「实际利率」定价。"
        sig = "—— 老雷拆暗账 · 专扒商业与宏观真账本"

        if self.mode == "9x16":
            d.rounded_rectangle([(L, 246), (R, 1156)], radius=26, fill=(14, 19, 30, 244), outline=gold + (245,), width=3)
            win_p10 = LiveMediaSpec(
                box=(L + 28, 276, R - 28, 596),
                primary_src="k_tokyo_bay_dawn.jpg",
                secondary_src="CHART_USDJPY_V",
                badge_text="老雷持续盯盘 · 162 干预红线 & 2027.03 下次议息",
                caption_text="市场只认预期差与实际利率 · 守住底层账本稳稳避坑吃肉",
                accent=gold,
                split_mode="split_lr",
                start_t=self.by_bid["B18"]["start_s"],
            )
            self.register_windows("P10", 0, [win_p10])
            d.text((L + 44, 628), "“", font=FONTS["hammer"], fill=gold + (220,))
            draw_wrapped(
                d, quote_txt, FONTS["quote"],
                L + 46, 726, W_S - 92, (252, 248, 238, 255), line_gap=24, center_x=CX,
            )
            d.line([(CX - 190, 1034), (CX + 190, 1034)], fill=gold + (165,), width=2)
            d.text((CX - d.textlength(sig, font=FONTS["small_b"]) / 2, 1072), sig, font=FONTS["small_b"], fill=gold + (245,))

            # Rule 25 Watch-Market Follow Commitment Banner (Zero next-episode teaser!)
            d.rounded_rectangle([(L, 1192), (R, 1378)], radius=20, fill=(58, 16, 22, 252), outline=gold + (255,), width=3)
            f1 = "★ 点关注把老雷留在你的列表里 ★"
            d.text((CX - d.textlength(f1, font=FONTS["card_title_sm"]) / 2, 1218), f1, font=FONTS["card_title_sm"], fill=gold + (255,))
            f2 = "162 干预红线一触发 / 明年 3 月下一刀落地，第一时间回来替你拆真账！"
            d.text((CX - d.textlength(f2, font=FONTS["small_b"]) / 2, 1294), f2, font=FONTS["small_b"], fill=white_c + (255,))
        else:
            qx0, qx1 = L + 36, R - 36
            d.rounded_rectangle([(qx0, 174), (qx1, 724)], radius=26, fill=(14, 19, 30, 244), outline=gold + (245,), width=3)
            win_p10_h = LiveMediaSpec(
                box=(qx0 + 30, 204, qx0 + 650, 694),
                primary_src="k_tokyo_bay_dawn.jpg",
                secondary_src="CHART_USDJPY_V",
                badge_text="持续盯盘 · 162 红线与 2027.03 议息",
                caption_text="穿透新闻标题 · 紧盯预期差与真实资金账本",
                accent=gold,
                split_mode="split_lr",
                start_t=self.by_bid["B18"]["start_s"],
            )
            self.register_windows("P10", 0, [win_p10_h])
            tx0 = qx0 + 684
            tw_q = (qx1 - 36) - tx0
            tcx = tx0 + tw_q // 2
            d.text((tx0, 224), "“", font=FONTS["hammer_wide"], fill=gold + (220,))
            draw_wrapped(
                d, quote_txt, FONTS["quote"],
                tx0, 326, tw_q, (252, 248, 238, 255), line_gap=24, center_x=tcx,
            )
            d.line([(tcx - 210, 606), (tcx + 210, 606)], fill=gold + (165,), width=2)
            d.text((tcx - d.textlength(sig, font=FONTS["small_b"]) / 2, 638), sig, font=FONTS["small_b"], fill=gold + (245,))

            d.rounded_rectangle([(qx0, 746), (qx1, 878)], radius=20, fill=(58, 16, 22, 252), outline=gold + (255,), width=3)
            f1 = "★ 顺手点关注把老雷留在列表里 · 162 干预红线一触发或明年 3 月日本央行下一刀落地，第一时间替你拆真账！ ★"
            d.text((CX - d.textlength(f1, font=FONTS["body_b"]) / 2, 792), f1, font=FONTS["body_b"], fill=gold + (255,))

        self.audit_alpha("P10", im)
        return im


def resolve_sub_key(b_obj: dict, t: float) -> str:
    bid = b_obj["beat_id"]
    splits = INTRA_BEAT_SUBTITLE_SPLITS.get(bid)
    if not splits:
        return bid
    frac = (t - b_obj["start_s"]) / max(0.01, b_obj["duration_s"])
    for idx, (thresh, _) in enumerate(splits):
        if frac < thresh:
            return f"{bid}_s{idx}"
    return f"{bid}_s{len(splits) - 1}"


def prepare_scene_pack(mode: str, tl: dict) -> dict:
    tl = normalize_timeline(tl)
    by_bid = {b["beat_id"]: b for p in tl["pages"] for b in p["beats"]}
    builder = SchemeOBuilder(mode, by_bid)
    bgs = builder.build_backgrounds()
    persona_bar = CroppedLayer(builder.build_persona_bar_overlay())

    for rid in ("V_NEWS", "V_FAC"):
        sample_media_source(rid, 320, 180, 0.0, 0.0, 0.0)

    p01_layers = builder.build_p01()
    p02_layers = builder.build_p02()
    p03_layers = builder.build_p03()
    p04_layers = builder.build_p04()

    p05_hdr = builder.new_rgba()
    builder.draw_header(
        ImageDraw.Draw(p05_hdr), 5,
        "因果推演：套息资金不回流四步闭环",
        "资金流真账推演 · 讲到哪一环点亮哪一环",
        (250, 192, 58),
    )
    p05_full = builder.render_p05(p05_hdr, 4, 1.0)
    builder.audit_alpha("P05_full", p05_full)
    p05_steps = {
        s: [CroppedLayer(builder.render_p05(p05_hdr, s, i / 28.0)) for i in range(29)]
        for s in (1, 2, 3, 4)
    }
    for s in (1, 2, 3, 4):
        builder.register_windows("P05", s, builder.get_p05_node_windows(s))

    p05_arcs = builder.get_p05_arcs()
    pulse_sprites = [make_pulse_sprite(arc[3]) for arc in p05_arcs]

    p06_layers = builder.build_p06()
    p07_layers = builder.build_p07()
    p08_layers = builder.build_p08()
    p09_layers = builder.build_p09()
    p10_1 = builder.build_p10()

    page_accents = {
        "P01": (250, 192, 58), "P02": (72, 198, 255), "P03": (252, 198, 64),
        "P04": (252, 198, 64), "P05": (250, 192, 58), "P06": (242, 72, 78),
        "P07": (250, 192, 58), "P08": (72, 232, 156), "P09": (252, 198, 64),
        "P10": (252, 198, 64),
    }
    sub_layers = {}
    for p in tl["pages"]:
        acc = page_accents[p["page_id"]]
        for b in p["beats"]:
            bid = b["beat_id"]
            splits = INTRA_BEAT_SUBTITLE_SPLITS.get(bid)
            if splits:
                for idx, (_, stxt) in enumerate(splits):
                    sub_layers[f"{bid}_s{idx}"] = CroppedLayer(builder.make_subtitle(stxt, acc))
            else:
                sub_layers[bid] = CroppedLayer(builder.make_subtitle(b["subtitle"], acc))

    mode_audits = [row for row in CARD_FILL_AUDIT_LOG if row[0].startswith(f"{mode}:")]
    min_tag, min_ratio = min(((r[0], r[4]) for r in mode_audits), key=lambda x: x[1])
    assert min_ratio >= 0.82, f"[{mode}] Rule 18 card horizontal fill below 82% on {min_tag}: {min_ratio:.1%}"
    print(
        f"[{mode}] All 10 pages, {len(builder.live_windows)} live-video/K-line states & {len(sub_layers)} subtitles "
        f"passed Alpha safe-zone audit (SAFE_X={builder.SAFE_L}..{builder.SAFE_R}, SUB_Y={builder.SUB_TOP}..{builder.SUB_BOT}) "
        f"& Rule 18 card fill audit (min={min_ratio:.1%} on {min_tag}).",
        flush=True,
    )

    return {
        "builder": builder,
        "bgs": bgs,
        "persona_bar": persona_bar,
        "by_bid": by_bid,
        "p01": tuple(CroppedLayer(im) for im in p01_layers),
        "p02": tuple(CroppedLayer(im) for im in p02_layers),
        "p03": tuple(CroppedLayer(im) for im in p03_layers),
        "p04": tuple(CroppedLayer(im) for im in p04_layers),
        "p05_steps": p05_steps,
        "p05_arcs": p05_arcs,
        "pulse_sprites": pulse_sprites,
        "p06": tuple(CroppedLayer(im) for im in p06_layers),
        "p07": tuple(CroppedLayer(im) for im in p07_layers),
        "p08": tuple(CroppedLayer(im) for im in p08_layers),
        "p09": tuple(CroppedLayer(im) for im in p09_layers),
        "p10": CroppedLayer(p10_1),
        "subs": sub_layers,
    }


def is_persona_bar_active(b02: dict, t: float) -> bool:
    # Rule 22: 2.6s gold persona bar when narrator says "在老雷拆暗账这儿，咱们从来不听公关稿和标题党..." (~24.0s..26.6s)
    t0 = b02["start_s"] + 5.0
    return t0 <= t <= t0 + 2.6


def select_fg_key(pid: str, beats: list[dict], t: float) -> int:
    if pid == "P01":
        return 0 if t < beats[1]["start_s"] else 1
    if pid == "P02":
        return 0 if t < beats[1]["start_s"] else 1
    if pid == "P03":
        return 0 if t < beats[1]["start_s"] else 1
    if pid == "P04":
        b07 = beats[0]
        return 0 if t < b07["start_s"] + b07["duration_s"] * 0.46 else 1
    if pid == "P06":
        b10, b11 = beats[0], beats[1]
        if t < b11["start_s"]:
            return 0
        if t < b11["start_s"] + b11["duration_s"] * 0.62:
            return 1
        return 2
    if pid == "P07":
        b12, b13 = beats[0], beats[1]
        if t < b13["start_s"]:
            return 0
        if t < b13["start_s"] + b13["duration_s"] * 0.52:
            return 1
        return 2
    if pid == "P08":
        b14, b15 = beats[0], beats[1]
        if t < b15["start_s"]:
            return 0
        if t < b15["start_s"] + b15["duration_s"] * 0.44:
            return 1
        return 2
    if pid == "P09":
        b16, b17 = beats[0], beats[1]
        if t < b16["start_s"] + b16["duration_s"] * 0.52:
            return 0
        if t < b17["start_s"]:
            return 1
        return 2
    return 0


def compose_frame_at(t: float, pack: dict, page_spans: list, p_idx: int, sub_key: str | None) -> tuple[Image.Image, int]:
    builder: SchemeOBuilder = pack["builder"]
    w, h = builder.W, builder.H
    bw, bh = builder.BW, builder.BH

    while p_idx < len(page_spans) - 1 and t >= page_spans[p_idx][1]:
        p_idx += 1
    s_t, e_t, p_obj = page_spans[p_idx]
    pid = p_obj["page_id"]
    p_prog = min(1.0, max(0.0, (t - s_t) / max(0.1, e_t - s_t)))

    dx = int(round((bw - w) * (0.12 + 0.76 * p_prog)))
    dy = int(round((bh - h) * (0.12 + 0.76 * p_prog)))
    frame = pack["bgs"][pid].crop((dx, dy, dx + w, dy + h))
    beats = p_obj["beats"]

    active_pulses = []
    live_specs: list[LiveMediaSpec] = []
    if pid in ("P01", "P02", "P03", "P04", "P06", "P07", "P08", "P09"):
        k = select_fg_key(pid, beats, t)
        fg = pack[pid.lower()][k]
        live_specs = builder.live_windows.get((pid, k), [])
    elif pid == "P05":
        b08, b09 = beats[0], beats[1]
        t_step2 = b08["start_s"] + b08["duration_s"] * 0.52
        t_step3 = b09["start_s"]
        t_step4 = b09["start_s"] + b09["duration_s"] * 0.48
        if t < t_step2:
            step, sp = 1, min(1.0, max(0.0, (t - b08["start_s"]) / 1.1))
        elif t < t_step3:
            step, sp = 2, min(1.0, max(0.0, (t - t_step2) / 1.3))
            if sp >= 0.5:
                active_pulses.append((0, (t * 0.75) % 1.0))
        elif t < t_step4:
            step, sp = 3, min(1.0, max(0.0, (t - t_step3) / 1.3))
            active_pulses.append((0, (t * 0.75) % 1.0))
            if sp >= 0.5:
                active_pulses.append((1, ((t + 0.3) * 0.75) % 1.0))
        else:
            step, sp = 4, min(1.0, max(0.0, (t - t_step4) / 1.6))
            active_pulses.append((0, (t * 0.75) % 1.0))
            active_pulses.append((1, ((t + 0.3) * 0.75) % 1.0))
            if sp >= 0.46:
                active_pulses.append((2, ((t + 0.6) * 0.75) % 1.0))
            if sp >= 0.95:
                active_pulses.append((3, ((t + 0.9) * 0.75) % 1.0))
        fg = pack["p05_steps"][step][int(round(sp * 28))]
        vis_step = step if (step == 1 and sp >= 0.35) or (step > 1 and sp >= 0.55) else max(0, step - 1)
        live_specs = builder.live_windows.get(("P05", vis_step), [])
    else:
        fg = pack["p10"]
        live_specs = builder.live_windows.get(("P10", 0), [])

    fg.paste_onto(frame)

    for idx_w, sp_w in enumerate(live_specs):
        render_live_media_window(frame, sp_w, t, idx_seed=idx_w + p_idx * 3)

    if pid == "P01" and is_persona_bar_active(beats[1], t):
        pack["persona_bar"].paste_onto(frame)

    if active_pulses:
        arcs = pack["p05_arcs"]
        sprites = pack["pulse_sprites"]
        for arc_idx, u in active_pulses:
            gx, gy = eval_quad_bezier(arcs[arc_idx][0], arcs[arc_idx][1], arcs[arc_idx][2], u)
            s_rgb, s_a = sprites[arc_idx]
            frame.paste(s_rgb, (int(round(gx)) - 12, int(round(gy)) - 12), s_a)

    if sub_key is not None and sub_key in pack["subs"]:
        pack["subs"][sub_key].paste_onto(frame)

    return frame, p_idx


def generate_preview_grid(mode: str, tl: dict) -> Path:
    tl = normalize_timeline(tl)
    pack = prepare_scene_pack(mode, tl)
    builder: SchemeOBuilder = pack["builder"]
    pages = tl["pages"]
    total_dur = float(tl["total_duration_s"])
    page_spans = [
        (0.0 if idx == 0 else float(p["render_start_s"]),
         float(pages[idx + 1]["render_start_s"]) if idx + 1 < len(pages) else total_dur,
         p)
        for idx, p in enumerate(pages)
    ]
    by_bid = pack["by_bid"]

    def at_frac(bid: str, frac: float) -> tuple[float, str]:
        b = by_bid[bid]
        ts = round(b["start_s"] + b["duration_s"] * frac, 3)
        return (ts, resolve_sub_key(b, ts))

    samples = [
        (3.5, "B01"),                                   # P01 Hammer + Live Nikkei/USDJPY K-line
        (25.0, resolve_sub_key(by_bid["B02"], 25.0)),   # P01 Gold Persona Bar + EP05 Verification
        at_frac("B03", 0.50),                           # P02 BOJ 1.5% 7:2 ONLY
        at_frac("B04", 0.70),                           # P02 + Ueda Presser & V-reversal K-line
        at_frac("B05", 0.50),                           # P03 98% Priced-in ONLY
        at_frac("B06", 0.65),                           # P03 + -1.1% Real Rate & Supermarket
        at_frac("B07", 0.30),                           # P04 US-JP >2.5% Spread ONLY
        at_frac("B07", 0.75),                           # P04 + EP04/EP05 Collection & Golden Maxim
        at_frac("B08", 0.75),                           # P05 Loop #01 -> #02 ONLY
        at_frac("B09", 0.85),                           # P05 Full 4-Node Loop Closed
        at_frac("B10", 0.50),                           # P06 7:2 Dissent ONLY
        at_frac("B11", 0.80),                           # P06 + Both 2027 Landmines (SME + 162)
        at_frac("B12", 0.50),                           # P07 Transition Banner (Zero Card Spoiler!)
        at_frac("B13", 0.30),                           # P07 Enterprise Opp 01 ONLY
        at_frac("B13", 0.80),                           # P07 Enterprise Opp 01 + 02
        at_frac("B15", 0.75),                           # P08 Personal Opps 01 + 02 + 03 (Gold Bullion)
        at_frac("B17", 0.55),                           # P09 Opps 04 + 05 + Red-Gold-White Forward Card
        at_frac("B18", 0.60),                           # P10 Closing Maxim + 162 Watch Commitment
    ]
    tw = 360 if mode == "9x16" else 480
    th = int(round(tw * builder.H / builder.W))
    cols, rows = 6, 3
    grid = Image.new("RGB", (cols * tw, rows * th), (8, 10, 16))
    for idx, (ts, skey) in enumerate(samples):
        fr, _ = compose_frame_at(ts, pack, page_spans, 0, skey)
        thumb = fr.resize((tw, th), Image.Resampling.LANCZOS)
        r, c = divmod(idx, cols)
        grid.paste(thumb, (c * tw, r * th))

    out_p = INTER_DIR / f"preview_O_{mode}_grid.png"
    grid.save(out_p)
    print(f"[{mode}] Saved 18-state EP08 progressive audit grid -> {out_p}", flush=True)
    return out_p


def render_aspect_video(mode: str, tl_path: Path, audio_path: Path | None, out_mp4: Path, qa_png: Path, chunk_prefix: str) -> dict:
    t0 = time.time()
    tl = normalize_timeline(json.loads(tl_path.read_text(encoding="utf-8")))
    total_dur = float(tl["total_duration_s"])
    n_frames = int(round(total_dur * FPS))
    pages = tl["pages"]

    pack = prepare_scene_pack(mode, tl)
    builder: SchemeOBuilder = pack["builder"]
    w, h = builder.W, builder.H

    sub_lookup: list[str | None] = [None] * n_frames
    for p in pages:
        for b in p["beats"]:
            sf = max(0, int(round(b["start_s"] * FPS)))
            ef = min(n_frames, int(round(b["end_s"] * FPS)))
            for fi in range(sf, ef):
                sub_lookup[fi] = resolve_sub_key(b, fi / FPS)

    page_spans = [
        (0.0 if idx == 0 else float(p["render_start_s"]),
         float(pages[idx + 1]["render_start_s"]) if idx + 1 < len(pages) else total_dur,
         p)
        for idx, p in enumerate(pages)
    ]

    out_mp4.parent.mkdir(parents=True, exist_ok=True)
    qa_png.parent.mkdir(parents=True, exist_ok=True)

    maxrate = "3000k" if mode == "9x16" else "3200k"
    bufsize = "6000k" if mode == "9x16" else "6400k"

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
    ]
    if audio_path and audio_path.exists():
        cmd += ["-i", str(audio_path), "-map", "0:v:0", "-map", "1:a:0"]
    else:
        cmd += ["-an"]
    cmd += [
        "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.2",
        "-crf", "19", "-maxrate", maxrate, "-bufsize", bufsize, "-pix_fmt", "yuv420p",
    ]
    if audio_path and audio_path.exists():
        cmd += ["-c:a", "copy", "-shortest"]
    cmd += ["-movflags", "+faststart", str(out_mp4)]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    p_idx = 0
    last_sig = None
    last_bytes = None
    for fi in range(n_frames):
        t = fi / FPS
        while p_idx < len(page_spans) - 1 and t >= page_spans[p_idx][1]:
            p_idx += 1
        _, _, p_obj = page_spans[p_idx]
        pid = p_obj["page_id"]
        skey = sub_lookup[fi]
        fg_k = select_fg_key(pid, p_obj["beats"], t) if pid != "P05" else -1
        pbar = is_persona_bar_active(pack["by_bid"]["B02"], t) if pid == "P01" else False
        sig = (pid, fg_k, pbar, skey, fi // 2)
        if pid != "P05" and sig == last_sig and last_bytes is not None:
            proc.stdin.write(last_bytes)
        else:
            frame, p_idx = compose_frame_at(t, pack, page_spans, p_idx, skey)
            last_bytes = frame.tobytes()
            last_sig = sig
            proc.stdin.write(last_bytes)
        if fi % 3000 == 0:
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
    assert abs(actual_dur - total_dur) <= 0.08, f"[{mode}] Duration error > 0.08s: {actual_dur} vs {total_dur}"
    assert total_bytes < MAX_MP4_BYTES, f"[{mode}] File size exceeds 95 MiB cap!"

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
        "video_filename": "output.mp4" if mode == "9x16" else "output_16x9.mp4",
        "repo_target_path": "episodes/scheme_O/output.mp4" if mode == "9x16" else "episodes/scheme_O/output_16x9.mp4",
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
        "qa_sheet": "qa_5x5.png" if mode == "9x16" else "qa_5x5_16x9.png",
        "repo_qa_target_path": "episodes/scheme_O/qa_5x5.png" if mode == "9x16" else "episodes/scheme_O/qa_5x5_16x9.png",
        "qa_sheet_bytes": qa_png.stat().st_size,
        "qa_sheet_sha256": sha256_file(qa_png),
        "parts": parts,
        "part_details": part_details,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--mode", choices=["9x16", "16x9", "both"], default="9x16")
    parser.add_argument("--timeline", default=str(SCHEME_O_DIR / "audio_timeline_v1.json"))
    parser.add_argument("--audio", default=str(SCHEME_O_DIR / "mixed_audio.m4a"))
    parser.add_argument("--prefix", default="scheme_O")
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
        out_mp4 = OUT_DIR / ("scheme_O_output.mp4" if m == "9x16" else "scheme_O_output_16x9.mp4")
        qa_png = OUT_DIR / ("scheme_O_qa_5x5.png" if m == "9x16" else "scheme_O_qa_5x5_16x9.png")
        res = render_aspect_video(m, tl_path, audio_path, out_mp4, qa_png, chunk_prefix=args.prefix)
        results[key] = res
        gc.collect()

    script_path = Path(__file__).resolve()
    manifest = {
        "scheme_id": "O",
        "episode": tl.get("episode", "EP08_BOJ_1_5_Rate_Hike_Verification_Ledger"),
        "version": "v1_live_documentary_kline_monitors_hd30",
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
            "filename": "render.py",
            "bytes": script_path.stat().st_size,
            "sha256": sha256_file(script_path),
        },
        "videos": results,
    }
    manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(manifest, ensure_ascii=False, indent=2), flush=True)


if __name__ == "__main__":
    main()
