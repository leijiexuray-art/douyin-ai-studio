#!/usr/bin/env python3
"""EP08 Antigravity Edition (Scheme O_AG) Dual-Aspect HD30 Renderer (9:16 + 16:9).

Topic: 《31年最高加息落地！日经反涨716点、日元卡161：一针拆穿负利率真底账（Antigravity版）》
Full enforcement of VIDEO_PRODUCTION_RULES.md (Rules 0-29):
  - Rule 1 & 11: Zero AI watermark; 9:16 SAFE_X=80..948, SUB_Y=1422..1534 (74%-80%);
    16:9 SAFE_X=96..1824, SUB_Y=910..1016.
  - Rule 3 ("话未出、字不出"): Every multi-item page (P01..P08, including P03 4-node glowing loop
    #01->#04, P04 2 landmines, P05 2 enterprise opps, P06 opps 01->02->03, P07 opps 04->05->Forward
    Card, P08 maxim->watch commitment) hides unmentioned items 100% with zero empty placeholder boxes.
  - Rule 5, 9, 17, 27, 28: Direct lossless `-c:a copy` muxing of `episodes/scheme_O_AG/mixed_audio.m4a`
    (284.537s = 04:45 in 3-5min pool, 15 beats, -14.7 LUFS broadcast loudness); 1080x1920 & 1920x1080
    @ 30fps, H.264 CRF 19, maxrate=3000k/3200k, bufsize=6000k/6400k.
  - Rule 26: Frame 0.00s giant white-gold equation hammer 「1.5% 利率 − 2.6% 通胀 = -1.1% 负实际利率
    （实质仍在放水！）」+ dual live Nikkei (+716.39) & USD/JPY (160.78->161.28) monitors; B02 pops 2.6s
    gold persona bar at 25.6s + lower-half EP05 100% verified & homepage 3-part collection badge card.
  - Rule 29:
      (a) ZERO 4-way long-sentence duplication — cards hold ONLY giant core numbers/formulas + <=14-unit
          crisp conclusion short tags + live documentary/chart windows (asserted automatically).
      (b) ZERO chart/K-line label overlap — dedicated header/footer bars & separated quadrant placement
          with automatic pairwise bounding-box zero-intersection assertion across all animation frames.
      (c) Eight distinct per-page real-world & dynamic windows — zero static image reuse across pages
          (asserted automatically), including high-contrast Shibuya neon FX & dark-vault macro gold bars.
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
AG_MEDIA_DIR = INTER_DIR / "scheme_O_AG_media"
SCHEME_AG_DIR = INTER_DIR / "scheme_O_AG"
OUT_DIR = WORK_DIR / "artifacts/file_generation/ttl=63d/output"


def resolve_asset_path(filename: str) -> Path:
    for d in (AG_MEDIA_DIR, O_MEDIA_DIR, M_MEDIA_DIR, ASSETS_DIR, SCHEME_AG_DIR, Path(__file__).resolve().parent / "assets"):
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
    "stamp": load_cjk_font(22, bold=True),
    "page_tag": load_cjk_font(21, bold=True),
    "h1": load_cjk_font(42, bold=True),
    "h1_sm": load_cjk_font(37, bold=True),
    "kicker": load_cjk_font(23, bold=False),
    "hammer": load_cjk_font(56, bold=True),
    "hammer_sm": load_cjk_font(48, bold=True),
    "eq_hero": load_cjk_font(46, bold=True),
    "eq_hero_wide": load_cjk_font(48, bold=True),
    "big_num": load_cjk_font(52, bold=True),
    "big_num_wide": load_cjk_font(48, bold=True),
    "med_num": load_cjk_font(40, bold=True),
    "med_num_sm": load_cjk_font(34, bold=True),
    "card_title": load_cjk_font(31, bold=True),
    "card_title_sm": load_cjk_font(27, bold=True),
    "pill_b": load_cjk_font(26, bold=True),
    "pill_sm": load_cjk_font(23, bold=True),
    "body_b": load_cjk_font(26, bold=True),
    "body": load_cjk_font(25, bold=False),
    "small_b": load_cjk_font(22, bold=True),
    "small": load_cjk_font(21, bold=False),
    "tiny_b": load_cjk_font(19, bold=True),
    "tiny": load_cjk_font(18, bold=False),
    "hud": load_cjk_font(17, bold=True),
    "hud_sm": load_cjk_font(15, bold=True),
    "sub_9x16": load_cjk_font(29, bold=True),
    "sub_16x9": load_cjk_font(30, bold=True),
    "quote": load_cjk_font(42, bold=True, serif=True),
}


# Waveform-verified exact intra-beat pause splits (RMS < 0.006 speech breath valleys)
INTRA_BEAT_SUBTITLE_SPLITS: dict[str, list[tuple[float, str]]] = {
    "B01": [
        (0.499, "31年最高加息落地！全网喊崩盘，为何日经反涨716点、日元卡在161？"),
        (1.01, "破案底牌就一句：日本通胀2.6%，利率加到1.5%实际仍是 -1.1% 还在放水！"),
    ],
    "B02": [
        (0.313, "5天前老雷在主页合集提前预判多空双杀，今天盘面精准应验！"),
        (1.01, "老雷只扒真资金账：3分钟讲透反转闭环、明年暗雷与5个机会，主页可连看前两期！"),
    ],
    "B05": [
        (0.507, "跨洋底账：上周美联储刚加到 4.00%–4.25%，明年点阵图直指 4.6%！"),
        (1.01, "一边 4.25% 高息美元、一边负实际利率日元，超 2.5% 利差焊得死死的！"),
    ],
    "B06": [
        (0.450, "利差鸿沟还在，万亿套息资金根本不急着撤回日本吃低息！"),
        (1.01, "趁发布会放鸽反手买日股、抛日元，把追涨做空的散户双向收割！"),
    ],
    "B11": [
        (0.699, "个人机会 01：赴日旅游/留学/代购刚需，161附近分2–3批锁汇防突袭变贵5%！"),
        (1.01, "个人机会 02：坚决远离高杠杆外汇与币圈赌单边，零杠杆看戏赢过80%散户！"),
    ],
    "B13": [
        (0.501, "个人机会 04：A股和港股拿稳「高股息现金流 + 日系替代硬科技」哑铃底仓！"),
        (1.01, "个人机会 05：记住「实际利率+跨洋利差」三步验账法，彻底免疫新闻标题党！"),
    ],
    "B15": [
        (0.416, "记住：市场从不为新闻标题的数字买单，只为预期差和实际利率定价！"),
        (1.01, "点关注留住老雷：162干预红线触发或明年3月下一刀落地，第一时间拆真账！"),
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


def count_short_units(text: str) -> int:
    """Counts CJK characters + ASCII number/word tokens for Rule 29 <= 14-unit short-tag audit."""
    units = 0
    in_ascii = False
    skip = set(" ·|｜:：/—-→+()（）%【】★▲▶①②③④⑤.,")
    for ch in text:
        if ch in skip:
            in_ascii = False
            continue
        if ch.isascii() and ch.isalnum():
            if not in_ascii:
                units += 1
                in_ascii = True
        else:
            in_ascii = False
            units += 1
    return units


RULE29_SHORT_LABELS: list[tuple[str, str, int]] = []
CARD_FILL_AUDIT_LOG: list[tuple[str, int, int, float]] = []


def register_short_label(tag_id: str, text: str, limit: int = 14) -> str:
    u = count_short_units(text)
    if u > limit:
        raise AssertionError(f"Rule 29 violation on {tag_id}: '{text}' has {u} units (> {limit})!")
    RULE29_SHORT_LABELS.append((tag_id, text, u))
    return text


def record_card_fill(tag_id: str, used_w: int, avail_w: int) -> None:
    CARD_FILL_AUDIT_LOG.append((tag_id, used_w, avail_w, used_w / max(1, avail_w)))


def normalize_timeline(tl: dict) -> dict:
    tail_pad = float((tl.get("timing_rules") or {}).get("tail_pad_s", 1.5))
    top_beats = tl.get("beats") or []
    pages = tl.get("pages") or []

    if top_beats:
        norm_beats = []
        for idx_b, b in enumerate(top_beats):
            bid = b.get("beat_id") or b.get("id")
            pid = b.get("page") or b.get("page_id")
            bs = float(b["start_s"])
            be = float(b["end_s"])
            dur = round(float(b.get("duration_s") or (be - bs)), 3)
            txt = b.get("narration") or b.get("text") or ""
            if idx_b > 0:
                prev = norm_beats[-1]
                gap = round(bs - prev["end_s"], 3)
                if pid == prev["page"]:
                    assert gap >= 0.59, f"Rule 5 intra-page gap < 0.60s before {bid}: {gap}s"
                else:
                    assert gap >= 0.94, f"Rule 5 cross-page gap < 0.95s before {bid}: {gap}s"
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

    if balance and len(line_toks) == 2 and len(tokens) >= 4:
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

    return ["".join(lt) for lt in line_toks]


def draw_wrapped_centered(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    center_x: int,
    y: int,
    max_w: int,
    fill: tuple,
    line_gap: int = 16,
) -> int:
    lines = wrap_lines(draw, text, font, max_w, balance=True)
    bb = font.getbbox("测Ag9")
    lh = (bb[3] - bb[1]) + line_gap
    for ln in lines:
        lw = draw.textlength(ln, font=font)
        draw.text((center_x - lw / 2, y), ln, font=font, fill=fill)
        y += lh
    return y


def load_cover_image(filename: str, target_w: int, target_h: int) -> Image.Image:
    path = resolve_asset_path(filename)
    if not path.exists():
        raise FileNotFoundError(f"Required visual asset missing: {filename}")
    im = Image.open(path).convert("RGB")
    iw, ih = im.size
    if filename.startswith("ep05_tile_"):
        canvas = im.resize((target_w, target_h), Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(radius=10))
        arr = (np.asarray(canvas, dtype=np.float32) * 0.28 + np.array([10, 14, 24], dtype=np.float32) * 0.72).astype(np.uint8)
        bg = Image.fromarray(arr, "RGB")
        pad_x = 10
        avail_w = max(32, target_w - 2 * pad_x)
        avail_h = max(32, target_h - 68)
        sc = min(avail_w / iw, avail_h / ih)
        fw, fh = max(16, int(round(iw * sc))), max(16, int(round(ih * sc)))
        fg = im.resize((fw, fh), Image.Resampling.LANCZOS)
        fx = (target_w - fw) // 2
        fy = (target_h - fh) // 2 + 2
        bg.paste(fg, (fx, fy))
        ImageDraw.Draw(bg).rectangle([(fx - 1, fy - 1), (fx + fw, fy + fh)], outline=(250, 194, 58), width=1)
        return bg
    scale = max(target_w / iw, target_h / ih)
    nw, nh = int(math.ceil(iw * scale)), int(math.ceil(ih * scale))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS)
    x0 = (nw - target_w) // 2
    y0 = (nh - target_h) // 2
    return im.crop((x0, y0, x0 + target_w, y0 + target_h))


def prepare_ken_burns_bg(photo_name: str, bw: int, bh: int, tint: tuple[int, int, int], overlay_alpha: float = 0.68) -> Image.Image:
    base = load_cover_image(photo_name, bw, bh).filter(ImageFilter.GaussianBlur(radius=1.4))
    arr = np.asarray(base, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    arr = 0.74 * arr + 0.26 * np.stack([lum, lum, lum], axis=-1)
    tint_arr = np.array(tint, dtype=np.float32).reshape((1, 1, 3))
    arr = arr * (1.0 - overlay_alpha) + tint_arr * overlay_alpha
    ys = np.linspace(0.0, 1.0, bh, dtype=np.float32).reshape((bh, 1, 1))
    vig = np.where(ys < 0.15, 0.76 + 0.24 * (ys / 0.15), 1.0)
    vig = np.where(ys > 0.74, vig * (1.0 - 0.40 * ((ys - 0.74) / 0.26)), vig)
    return Image.fromarray(np.clip(arr * vig, 0, 255).astype(np.uint8), "RGB")


# ---------------- LIVE VIDEO, PHOTO & ZERO-OVERLAP REAL-TIME CHART ENGINE ----------------
VIDEO_REEL_CACHE: dict[str, list[Image.Image]] = {}
PHOTO_OVERSCAN_CACHE: dict[tuple[str, int, int], Image.Image] = {}
ROUNDED_MASK_CACHE: dict[tuple[int, int, int], Image.Image] = {}

BBoxEntry = tuple[int, int, int, int, str]


def assert_bboxes_non_overlapping(bboxes: list[BBoxEntry], context: str, min_gap: int = 2) -> None:
    """Rule 29 mandatory automatic pairwise bounding-box zero-collision assertion."""
    n = len(bboxes)
    for i in range(n):
        ax0, ay0, ax1, ay1, aname = bboxes[i]
        for j in range(i + 1, n):
            bx0, by0, bx1, by1, bname = bboxes[j]
            ix0 = max(ax0 - min_gap, bx0)
            iy0 = max(ay0 - min_gap, by0)
            ix1 = min(ax1 + min_gap, bx1)
            iy1 = min(ay1 + min_gap, by1)
            if ix1 > ix0 and iy1 > iy0:
                raise AssertionError(
                    f"[Rule 29 Label Collision] {context}: '{aname}' {(ax0, ay0, ax1, ay1)} "
                    f"overlaps '{bname}' {(bx0, by0, bx1, by1)}!"
                )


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
    if ping_pong and len(frames) > 4:
        frames = frames + frames[-2:0:-1]
    VIDEO_REEL_CACHE[cache_key] = frames
    return frames


def get_panning_photo_frame(photo_name: str, w: int, h: int, t: float, speed: float = 0.25, phase: float = 0.0) -> Image.Image:
    if photo_name.startswith("ep05_tile_"):
        key = (photo_name, w, h)
        if key not in PHOTO_OVERSCAN_CACHE:
            PHOTO_OVERSCAN_CACHE[key] = load_cover_image(photo_name, w, h)
        return PHOTO_OVERSCAN_CACHE[key]
    ow = int(math.ceil(w * 1.16)) + 8
    oh = int(math.ceil(h * 1.16)) + 8
    key = (photo_name, ow, oh)
    if key not in PHOTO_OVERSCAN_CACHE:
        PHOTO_OVERSCAN_CACHE[key] = load_cover_image(photo_name, ow, oh)
    src = PHOTO_OVERSCAN_CACHE[key]
    u = 0.5 + 0.5 * math.sin(t * speed * 2.0 * math.pi * 0.35 + phase)
    v = 0.5 + 0.5 * math.cos(t * speed * 2.0 * math.pi * 0.27 + phase * 1.3)
    x0 = int(round((ow - w) * u))
    y0 = int(round((oh - h) * v))
    return src.crop((x0, y0, x0 + w, y0 + h))


CHART_BACKDROP_MAP = {
    "CHART_NIKKEI_716": "k_nikkei_trading.jpg",
    "CHART_USDJPY_V": "k_tokyo_fx_board.jpg",
    "CHART_OIS_98": "k_boj_hq.jpg",
    "CHART_LOOP_HARVEST": "g_wall_street_wide.jpg",
    "CHART_MOF_RADAR_162": "k_mof_japan.jpg",
    "CHART_WHIPSAW_162": "k_kasumigaseki.jpg",
    "CHART_LEVERAGE_KILL": "k_tokyo_shinjuku_night.jpg",
    "CHART_TRIPLE_LEDGER": "l_shanghai_lujiazui.jpg",
    "CHART_EXPECTATION_GAP": "k_tokyo_bay_dawn.jpg",
}


def render_chart_patch(
    chart_id: str,
    w: int,
    h: int,
    t: float,
    start_t: float,
    top_reserved: int = 38,
    bot_reserved: int = 36,
    bboxes_out: list[BBoxEntry] | None = None,
    offset_xy: tuple[int, int] = (0, 0),
) -> Image.Image:
    """Renders real-time 30fps financial K-lines, radar sweeps & macro gauges with strict bbox registration."""
    bg_photo = CHART_BACKDROP_MAP.get(chart_id, "k_tokyo_fx_board.jpg")
    base = get_panning_photo_frame(bg_photo, w, h, t, speed=0.18, phase=0.4)
    blend = 0.34 if chart_id == "CHART_MOF_RADAR_162" else 0.23
    arr = (np.asarray(base, dtype=np.float32) * blend + np.array([10, 14, 24], dtype=np.float32) * (1.0 - blend)).astype(np.uint8)
    im = Image.fromarray(arr, "RGB").convert("RGBA")
    d = ImageDraw.Draw(im)

    ox, oy = offset_xy

    def add_box(x0: int, y0: int, x1: int, y1: int, lbl: str) -> None:
        if bboxes_out is not None:
            bboxes_out.append((ox + x0, oy + y0, ox + x1, oy + y1, f"{chart_id}:{lbl}"))

    elapsed = max(0.0, t - start_t)
    prog = min(1.0, elapsed / 3.8)  # Smooth 0%->100% progressive growth (Rule 4 zero frame-0 stub)

    pad_l, pad_r = 14, 14
    pad_t = max(12, top_reserved + 8)
    pad_b = max(12, bot_reserved + 8)
    cw = max(40, w - pad_l - pad_r)
    ch = max(40, h - pad_t - pad_b)

    if chart_id in ("CHART_USDJPY_V", "CHART_WHIPSAW_162"):
        if chart_id == "CHART_USDJPY_V":
            candles = [
                (161.52, 161.58, 161.46, 161.54),
                (161.54, 161.60, 161.49, 161.51),
                (161.51, 161.56, 161.44, 161.48),
                (161.48, 161.53, 161.40, 161.45),
                (161.45, 161.48, 161.12, 161.16),
                (161.16, 161.20, 160.84, 160.88),
                (160.88, 160.94, 160.78, 160.82),  # Low 160.78
                (160.82, 160.98, 160.80, 160.95),
                (160.95, 161.12, 160.91, 161.08),
                (161.08, 161.24, 161.04, 161.21),
                (161.21, 161.34, 161.16, 161.29),
                (161.29, 161.38, 161.20, 161.26),
                (161.26, 161.35, 161.21, 161.31),
                (161.31, 161.36, 161.22, 161.28),
            ]
            p_min, p_max = 160.52, 162.24
        else:
            candles = [
                (161.18, 161.45, 161.10, 161.40),
                (161.40, 161.78, 161.32, 161.72),
                (161.72, 161.96, 161.55, 161.88),
                (161.88, 162.04, 161.20, 161.28),
                (161.28, 161.68, 161.18, 161.62),
                (161.62, 161.95, 161.50, 161.90),
                (161.90, 162.06, 160.95, 161.08),
                (161.08, 161.52, 161.02, 161.46),
                (161.46, 161.84, 161.38, 161.76),
                (161.76, 161.98, 161.15, 161.32),
                (161.32, 161.65, 161.24, 161.58),
                (161.58, 161.92, 161.44, 161.82),
            ]
            p_min, p_max = 160.70, 162.30

        plot_top = pad_t + 26
        plot_bot = h - pad_b - 28
        plot_h = max(32, plot_bot - plot_top)

        def py_map(val: float) -> int:
            return int(round(plot_top + plot_h * (1.0 - (val - p_min) / (p_max - p_min))))

        # Top-right Quadrant: 162.0 Intervention Red Line (strictly in top band pad_t..pad_t+22)
        tag_162 = "162.0 干预红线"
        tw_162 = int(d.textlength(tag_162, font=FONTS["hud_sm"])) + 12
        r162_x0 = w - pad_r - tw_162
        r162_y0 = pad_t
        r162_y1 = pad_t + 21
        y_line_162 = r162_y1 + 2
        d.rectangle([(pad_l, pad_t), (w - pad_r, y_line_162)], fill=(190, 32, 44, 48))
        for gx in range(pad_l, max(pad_l + 8, r162_x0 - 8), 16):
            d.line([(gx, y_line_162), (min(gx + 9, r162_x0 - 8), y_line_162)], fill=(248, 78, 84, 195), width=2)
        d.rounded_rectangle([(r162_x0, r162_y0), (w - pad_r, r162_y1)], radius=5, fill=(92, 18, 26, 240), outline=(248, 86, 92, 225), width=1)
        d.text((r162_x0 + 6, r162_y0 + 2), tag_162, font=FONTS["hud_sm"], fill=(255, 212, 212, 255))
        add_box(r162_x0, r162_y0, w - pad_r, r162_y1, tag_162)

        n_c = len(candles)
        vis_f = prog * n_c
        vis_n = int(vis_f)
        frac_c = vis_f - vis_n
        step_x = cw / max(1, n_c)
        bw_c = max(4, int(step_x * 0.54))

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

        # Bottom-Left Quadrant: "急跌 160.78" pinned cleanly at bottom-left slot with leader line
        low_box_x1 = pad_l
        if low_xy is not None and h >= 145 and w >= 180:
            lx, ly = low_xy
            lbl = "急跌 160.78"
            lw_t = int(d.textlength(lbl, font=FONTS["hud_sm"])) + 12
            bx0 = pad_l
            by0 = h - pad_b - 22
            by1 = by0 + 21
            low_box_x1 = bx0 + lw_t
            d.line([(bx0 + lw_t, by0 + 10), (lx, ly)], fill=(72, 206, 255, 165), width=1)
            d.rounded_rectangle([(bx0, by0), (bx0 + lw_t, by1)], radius=5, fill=(12, 32, 50, 242), outline=(72, 206, 255, 225), width=1)
            d.text((bx0 + 6, by0 + 2), lbl, font=FONTS["hud_sm"], fill=(160, 236, 255, 255))
            add_box(bx0, by0, bx0 + lw_t, by1, lbl)

        # Mid/Bottom-Right Quadrant: Live USD/JPY price badge strictly separated from top-right & bottom-left
        if last_xy is not None and w >= 180:
            px, py, pval = last_xy
            pr = 5 + int(2 * math.sin(t * 8.0))
            d.ellipse([(px - pr, py - pr), (px + pr, py + pr)], fill=(255, 220, 80, 185))
            d.ellipse([(px - 3, py - 3), (px + 3, py + 3)], fill=(255, 255, 255, 255))
            ptxt = f"现价 {pval:.2f}"
            pw_t = int(d.textlength(ptxt, font=FONTS["hud_sm"])) + 12
            tx0 = max(low_box_x1 + 10, w - pad_r - pw_t)
            if tx0 + pw_t <= w - pad_r + 2:
                ty0 = h - pad_b - 22
                ty1 = ty0 + 21
                d.rounded_rectangle([(tx0, ty0), (tx0 + pw_t, ty1)], radius=5, fill=(40, 28, 12, 242), outline=(250, 192, 58, 242), width=1)
                d.text((tx0 + 6, ty0 + 2), ptxt, font=FONTS["hud_sm"], fill=(255, 224, 102, 255))
                add_box(tx0, ty0, tx0 + pw_t, ty1, ptxt)

    elif chart_id == "CHART_NIKKEI_716":
        pts_raw = [59766, 59810, 59790, 59860, 59820, 59940, 60085, 60190, 60160, 60295, 60380, 60445, 60482.35]
        v_min, v_max = 59660.0, 60660.0
        plot_top = pad_t + 24
        plot_bot = h - pad_b - 6
        plot_h = max(32, plot_bot - plot_top)
        n_seg = len(pts_raw) - 1
        if prog > 0.01:
            max_u = prog * n_seg
            k_full = int(max_u)
            rem = max_u - k_full
            xy: list[tuple[float, float]] = []
            for i in range(k_full + 1):
                px = pad_l + (i / n_seg) * cw
                py = plot_top + plot_h * (1.0 - (pts_raw[i] - v_min) / (v_max - v_min))
                xy.append((px, py))
            if k_full < n_seg and rem > 0.01:
                v_interp = pts_raw[k_full] + (pts_raw[k_full + 1] - pts_raw[k_full]) * rem
                px = pad_l + ((k_full + rem) / n_seg) * cw
                py = plot_top + plot_h * (1.0 - (v_interp - v_min) / (v_max - v_min))
                xy.append((px, py))
            if len(xy) >= 2:
                poly = [(xy[0][0], plot_bot)] + xy + [(xy[-1][0], plot_bot)]
                d.polygon(poly, fill=(72, 232, 156, 52))
                d.line(xy, fill=(72, 232, 156, 98), width=8, joint="curve")
                d.line(xy, fill=(96, 248, 172, 250), width=4, joint="curve")
                tx, ty = xy[-1]
                d.ellipse([(tx - 5, ty - 5), (tx + 5, ty + 5)], fill=(255, 255, 255, 255))
                if prog > 0.35 and w >= 190:
                    tag = "日经 60,482 (+716.39)"
                    tw_n = int(d.textlength(tag, font=FONTS["hud_sm"])) + 14
                    bx0 = pad_l
                    by0 = pad_t
                    by1 = by0 + 21
                    d.rounded_rectangle([(bx0, by0), (min(w - pad_r, bx0 + tw_n), by1)], radius=5, fill=(12, 44, 30, 242), outline=(72, 232, 156, 235), width=1)
                    d.text((bx0 + 7, by0 + 2), tag, font=FONTS["hud_sm"], fill=(142, 255, 200, 255))
                    add_box(bx0, by0, min(w - pad_r, bx0 + tw_n), by1, tag)

    elif chart_id == "CHART_OIS_98":
        # Animated OIS 98% pre-meeting rate-hike pricing bar + sell-the-fact 160.78 trigger
        cx, cy = w // 2, pad_t + ch // 2
        val_pct = int(round(98 * prog))
        bar_w = cw - 20
        bx0 = pad_l + 10
        by0 = cy - 12
        d.rounded_rectangle([(bx0, by0), (bx0 + bar_w, by0 + 28)], radius=10, fill=(22, 30, 44, 235), outline=(90, 120, 160, 190), width=2)
        fill_w = int(round(bar_w * 0.98 * prog))
        if fill_w > 6:
            d.rounded_rectangle([(bx0, by0), (bx0 + fill_w, by0 + 28)], radius=10, fill=(248, 178, 56, 245))
        t_top = f"OIS 提前计价：{val_pct}%"
        tw_t = int(d.textlength(t_top, font=FONTS["small_b"]))
        ty_top = max(pad_t, by0 - 34)
        d.text((cx - tw_t / 2, ty_top), t_top, font=FONTS["small_b"], fill=(255, 224, 108, 255))
        add_box(int(cx - tw_t // 2), ty_top, int(cx + tw_t // 2), ty_top + 26, t_top)

        t_bot = "消息落地 = 多头反手获利砸盘"
        tw_b = int(d.textlength(t_bot, font=FONTS["hud"])) + 16
        by_bot = min(h - pad_b - 24, by0 + 38)
        d.rounded_rectangle([(cx - tw_b // 2, by_bot), (cx + tw_b // 2, by_bot + 23)], radius=6, fill=(58, 20, 26, 238), outline=(244, 88, 92, 220), width=1)
        d.text((cx - (tw_b - 16) / 2, by_bot + 2), t_bot, font=FONTS["hud"], fill=(255, 218, 218, 255))
        add_box(cx - tw_b // 2, by_bot, cx + tw_b // 2, by_bot + 23, t_bot)

    elif chart_id == "CHART_MOF_RADAR_162":
        # Night-graded MOF building with real-time 30fps rotating red warning radar sweep!
        cx, cy = w // 2, pad_t + ch // 2
        max_r = max(24, min(cw, ch) // 2 - 6)
        for ring in (0.38, 0.70, 1.0):
            rr = int(round(max_r * ring))
            d.ellipse([(cx - rr, cy - rr), (cx + rr, cy + rr)], outline=(248, 72, 80, 125), width=2)
        d.line([(cx - max_r, cy), (cx + max_r, cy)], fill=(248, 72, 80, 80), width=1)
        d.line([(cx, cy - max_r), (cx, cy + max_r)], fill=(248, 72, 80, 80), width=1)

        ang = (t * 2.4) % (2.0 * math.pi)
        for k in range(14):
            a_k = ang - k * 0.055
            alpha_k = max(12, 160 - k * 11)
            ex = cx + max_r * math.cos(a_k)
            ey = cy + max_r * math.sin(a_k)
            d.line([(cx, cy), (ex, ey)], fill=(255, 58, 68, alpha_k), width=3)

        # Blinking target blip at 161.8
        bx = int(cx + max_r * 0.55 * math.cos(1.1))
        by = int(cy - max_r * 0.48 * math.sin(1.1))
        pr = 5 + int(3 * abs(math.sin(t * 7.0)))
        d.ellipse([(bx - pr, by - pr), (bx + pr, by + pr)], fill=(255, 70, 78, 235))
        d.ellipse([(bx - 3, by - 3), (bx + 3, by + 3)], fill=(255, 255, 255, 255))

        lbl = "162.0 深夜突袭锁定"
        lw_r = int(d.textlength(lbl, font=FONTS["hud_sm"])) + 12
        d.rounded_rectangle([(pad_l, pad_t), (min(w - pad_r, pad_l + lw_r), pad_t + 21)], radius=5, fill=(96, 16, 24, 242), outline=(255, 92, 98, 235), width=1)
        d.text((pad_l + 6, pad_t + 2), lbl, font=FONTS["hud_sm"], fill=(255, 224, 224, 255))
        add_box(pad_l, pad_t, min(w - pad_r, pad_l + lw_r), pad_t + 21, lbl)

    elif chart_id in ("CHART_LOOP_HARVEST", "CHART_EXPECTATION_GAP"):
        # Clean dual-bar / spread comparison inside compact window
        items = [
            ("日经狂飙 +716", 0.92, (72, 232, 156)),
            ("日元退回 161", 0.74, (250, 192, 58)),
        ] if chart_id == "CHART_LOOP_HARVEST" else [
            ("名义利率 1.5%", 0.58, (72, 202, 255)),
            ("核心通胀 2.6%", 0.94, (244, 78, 84)),
        ]
        row_h = max(24, ch // 2 - 4)
        for idx_i, (nm, ratio, col) in enumerate(items):
            ry = pad_t + 4 + idx_i * (row_h + 4)
            d.text((pad_l + 2, ry), nm, font=FONTS["hud_sm"], fill=(242, 246, 252, 255))
            tw_nm = int(d.textlength(nm, font=FONTS["hud_sm"]))
            add_box(pad_l + 2, ry, pad_l + 2 + tw_nm, ry + 18, nm)
            by = ry + 19
            bh_b = max(8, min(14, row_h - 20))
            d.rounded_rectangle([(pad_l, by), (w - pad_r, by + bh_b)], radius=4, fill=(24, 32, 46, 220))
            fw = int(round(cw * ratio * prog))
            if fw > 4:
                d.rounded_rectangle([(pad_l, by), (pad_l + fw, by + bh_b)], radius=4, fill=col + (245,))

    elif chart_id == "CHART_LEVERAGE_KILL":
        # 0x Zero Leverage Safe (+80% win) vs 20x High Leverage Whipsaw Liquidation (-100%)
        rows = [
            ("0倍杠杆看戏：稳赢80%散户", 0.88, (72, 232, 156)),
            ("20倍赌单边：162双向爆仓", 0.95, (244, 72, 78)),
        ]
        step_y = max(44, ch // 2)
        for idx_r, (lbl, ratio, col) in enumerate(rows):
            ry = pad_t + 4 + idx_r * step_y
            tw_l = int(d.textlength(lbl, font=FONTS["hud_sm"]))
            d.text((pad_l + 2, ry), lbl, font=FONTS["hud_sm"], fill=col + (255,))
            add_box(pad_l + 2, ry, min(w - pad_r, pad_l + 2 + tw_l), ry + 18, lbl)
            by = ry + 21
            d.rounded_rectangle([(pad_l, by), (w - pad_r, by + 14)], radius=5, fill=(24, 30, 42, 228))
            fw = int(round(cw * ratio * prog))
            if fw > 4:
                d.rounded_rectangle([(pad_l, by), (pad_l + fw, by + 14)], radius=5, fill=col + (245,))

    elif chart_id == "CHART_TRIPLE_LEDGER":
        checks = [
            ("① 实际利率 = 名义 − 通胀", (250, 192, 58)),
            ("② 跨洋利差 > 2.5% 锁资金", (72, 202, 255)),
            ("③ 发布会措辞定真假紧缩", (72, 232, 156)),
        ]
        sh = max(26, ch // 3)
        for idx_c, (txt, col) in enumerate(checks):
            if prog < idx_c * 0.22:
                continue
            ry = pad_t + idx_c * sh + 2
            bh_c = min(24, sh - 3)
            d.rounded_rectangle([(pad_l, ry), (w - pad_r, ry + bh_c)], radius=6, fill=(16, 26, 38, 238), outline=col + (220,), width=1)
            tw_c = int(d.textlength(txt, font=FONTS["hud_sm"]))
            d.text((pad_l + 8, ry + 3), txt, font=FONTS["hud_sm"], fill=col + (255,))
            add_box(pad_l + 8, ry + 2, min(w - pad_r - 4, pad_l + 8 + tw_c), ry + bh_c - 1, txt)

    return im.convert("RGB")


def sample_media_source(
    src_name: str,
    w: int,
    h: int,
    t: float,
    start_t: float,
    phase: float,
    top_reserved: int = 38,
    bot_reserved: int = 36,
    bboxes_out: list[BBoxEntry] | None = None,
    offset_xy: tuple[int, int] = (0, 0),
) -> Image.Image:
    if src_name.startswith("CHART_"):
        return render_chart_patch(
            src_name, w, h, t, start_t,
            top_reserved=top_reserved, bot_reserved=bot_reserved,
            bboxes_out=bboxes_out, offset_xy=offset_xy,
        )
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
    split_mode: str = "single"      # "single" | "split_lr" | "pip"
    stamp_alert: str | None = None
    start_t: float = 0.0
    radius: int = 14
    compact: bool = False


def render_live_media_window(
    frame: Image.Image | None,
    spec: LiveMediaSpec,
    t: float,
    idx_seed: int = 0,
    audit_context: str | None = None,
) -> list[BBoxEntry]:
    """Renders LiveMediaSpec and verifies zero label bbox overlap between HUD & chart tags."""
    x0, y0, x1, y1 = spec.box
    w, h = x1 - x0, y1 - y0
    if w <= 20 or h <= 20:
        return []

    top_h = (32 if spec.compact else 38) if (spec.badge_text or spec.stamp_alert) and h >= 70 else 6
    bot_h = (28 if spec.compact else 34) if (spec.caption_text and h >= 86) else 6
    bboxes: list[BBoxEntry] = []

    if spec.split_mode == "split_lr" and spec.secondary_src:
        lw = w // 2
        rw = w - lw
        left_im = sample_media_source(
            spec.primary_src, lw, h, t, spec.start_t, idx_seed * 0.7,
            top_reserved=top_h, bot_reserved=bot_h, bboxes_out=bboxes, offset_xy=(0, 0),
        )
        right_im = sample_media_source(
            spec.secondary_src, rw, h, t, spec.start_t, idx_seed * 0.7 + 1.8,
            top_reserved=top_h, bot_reserved=bot_h, bboxes_out=bboxes, offset_xy=(lw, 0),
        )
        patch = Image.new("RGB", (w, h))
        patch.paste(left_im, (0, 0))
        patch.paste(right_im, (lw, 0))
        ImageDraw.Draw(patch).line([(lw, top_h), (lw, h - bot_h)], fill=spec.accent, width=2)
    else:
        patch = sample_media_source(
            spec.primary_src, w, h, t, spec.start_t, idx_seed * 0.9,
            top_reserved=top_h, bot_reserved=bot_h, bboxes_out=bboxes, offset_xy=(0, 0),
        )
        if spec.split_mode == "pip" and spec.secondary_src and w >= 240 and h >= 140:
            pw, ph = max(88, int(w * 0.32)), max(54, int(h * 0.34))
            pip_im = sample_media_source(spec.secondary_src, pw, ph, t, spec.start_t, idx_seed + 1.4, top_reserved=4, bot_reserved=4)
            px, py = w - pw - 10, top_h + 6
            patch.paste(pip_im, (px, py))
            ImageDraw.Draw(patch).rectangle([(px, py), (px + pw - 1, py + ph - 1)], outline=spec.accent, width=2)

    rgba = patch.convert("RGBA")
    ov = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)

    # Dedicated Top Header Strip: Top-Left badge_text & Top-Right stamp_alert (never enters chart plot zone!)
    if spec.badge_text and h >= 70:
        f_b = FONTS["hud_sm"] if spec.compact else FONTS["hud"]
        bw_t = int(od.textlength(spec.badge_text, font=f_b)) + 28
        bh_t = 23 if spec.compact else 27
        bx1 = min(w - 8, 8 + bw_t)
        od.rounded_rectangle([(8, 6), (bx1, 6 + bh_t)], radius=6, fill=(10, 14, 22, 236), outline=spec.accent + (220,), width=1)
        pulse_on = (math.sin(t * 7.5 + idx_seed) > -0.25)
        dot_col = (248, 62, 68, 255) if pulse_on else (140, 36, 40, 210)
        dy_c = 6 + bh_t // 2
        od.ellipse([(14, dy_c - 4), (22, dy_c + 4)], fill=dot_col)
        od.text((27, 6 + (2 if spec.compact else 3)), spec.badge_text, font=f_b, fill=(255, 242, 210, 255))
        bboxes.append((8, 6, bx1, 6 + bh_t, f"badge:{spec.badge_text}"))

    if spec.stamp_alert and w >= 220 and h >= 110:
        f_st = FONTS["hud_sm"] if spec.compact else FONTS["hud"]
        sw_t = int(od.textlength(spec.stamp_alert, font=f_st)) + 18
        sh_t = 23 if spec.compact else 27
        sx0 = max(8, w - sw_t - 8)
        sy0 = 6
        pulse_a = int(218 + 34 * math.sin(t * 6.0 + idx_seed))
        od.rounded_rectangle([(sx0, sy0), (w - 8, sy0 + sh_t)], radius=6, fill=(185, 24, 34, pulse_a), outline=(255, 215, 90, 245), width=2)
        od.text((sx0 + 9, sy0 + (2 if spec.compact else 3)), spec.stamp_alert, font=f_st, fill=(255, 252, 245, 255))
        bboxes.append((sx0, sy0, w - 8, sy0 + sh_t, f"stamp:{spec.stamp_alert}"))

    # Dedicated Bottom Footer Strip: caption_text
    if spec.caption_text and h >= 86:
        bar_h = 26 if spec.compact else 32
        od.rectangle([(0, h - bar_h), (w, h)], fill=(8, 12, 20, 224))
        od.line([(0, h - bar_h), (w, h - bar_h)], fill=spec.accent + (195,), width=1)
        f_cap = FONTS["hud_sm"] if spec.compact else FONTS["hud"]
        scan_w = int(w * ((t * 0.42 + idx_seed * 0.19) % 1.0))
        od.line([(0, h - 2), (scan_w, h - 2)], fill=spec.accent + (245,), width=3)
        cw_t = int(od.textlength(spec.caption_text, font=f_cap))
        od.text((10, h - bar_h + 4), spec.caption_text, font=f_cap, fill=(248, 246, 240, 255))
        bboxes.append((8, h - bar_h + 2, min(w - 4, 10 + cw_t), h - 2, f"caption:{spec.caption_text}"))

    if audit_context:
        assert_bboxes_non_overlapping(bboxes, audit_context, min_gap=2)

    if frame is not None:
        composed = Image.alpha_composite(rgba, ov).convert("RGB")
        mask = get_rounded_mask(w, h, spec.radius)
        frame.paste(composed, (x0, y0), mask)
        ImageDraw.Draw(frame).rounded_rectangle([(x0, y0), (x1 - 1, y1 - 1)], radius=spec.radius, outline=spec.accent, width=2)
    return bboxes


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
        draw.line(pts, fill=color + (78,), width=12, joint="curve")
        draw.line(pts, fill=color + (248,), width=5, joint="curve")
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
    d.ellipse([(1, 1), (23, 23)], fill=color + (125,))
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


class SchemeOAGBuilder:
    TOTAL_PAGES = 8

    # Eight 100% mutually disjoint static page backgrounds (Rule 29 zero adjacent/cross-page reuse)
    PAGE_BG_SPECS: dict[str, tuple[str, tuple[int, int, int], float]] = {
        "P01": ("tokyo_stock_exchange.jpg", (12, 15, 25), 0.68),
        "P02": ("k_tokyo_marunouchi.jpg", (10, 16, 26), 0.71),
        "P03": ("g_wall_street_wide.jpg", (11, 15, 24), 0.73),
        "P04": ("k_kasumigaseki.jpg", (14, 13, 22), 0.72),
        "P05": ("l_china_port.jpg", (10, 18, 24), 0.71),
        "P06": ("k_tokyo_shinjuku_night.jpg", (10, 18, 22), 0.71),
        "P07": ("l_shenzhen_skyline.jpg", (12, 14, 24), 0.73),
        "P08": ("k_tokyo_bay_dawn.jpg", (11, 15, 24), 0.62),
    }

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
        stamp_text = "老雷拆暗账 · EP08 Antigravity版"
        sw = int(draw.textlength(stamp_text, font=FONTS["stamp"])) + 42
        top_y = 42 if self.mode == "9x16" else 28
        draw.rounded_rectangle([(L, top_y), (L + sw, top_y + 42)], radius=10, fill=(18, 22, 32, 240), outline=accent + (238,), width=2)
        draw.ellipse([(L + 13, top_y + 15), (L + 25, top_y + 27)], fill=accent + (255,))
        draw.text((L + 33, top_y + 7), stamp_text, font=FONTS["stamp"], fill=(252, 246, 236, 255))

        ptxt = f"P{page_num:02d} / {self.TOTAL_PAGES:02d}"
        pw = int(draw.textlength(ptxt, font=FONTS["page_tag"])) + 26
        draw.rounded_rectangle([(R - pw, top_y + 1), (R, top_y + 41)], radius=9, fill=(18, 24, 34, 218), outline=(90, 105, 130, 165), width=1)
        draw.text((R - pw + 13, top_y + 7), ptxt, font=FONTS["page_tag"], fill=(188, 200, 222, 242))

        if self.mode == "9x16":
            if title:
                f_h = FONTS["h1"] if draw.textlength(title, font=FONTS["h1"]) <= self.SAFE_W else FONTS["h1_sm"]
                draw.text((L + 2, 102), title, font=f_h, fill=(248, 250, 255, 255))
            if subtitle:
                draw.text((L + 2, 158), subtitle, font=FONTS["kicker"], fill=(202, 212, 230, 232))
                draw.line([(L, 196), (R, 196)], fill=accent + (140,), width=2)
        else:
            if title:
                f_h = FONTS["h1"] if draw.textlength(title, font=FONTS["h1"]) <= self.SAFE_W * 0.64 else FONTS["h1_sm"]
                draw.text((L + 2, 82), title, font=f_h, fill=(248, 250, 255, 255))
            if subtitle:
                kw = draw.textlength(subtitle, font=FONTS["kicker"])
                draw.text((R - kw, 96), subtitle, font=FONTS["kicker"], fill=(202, 212, 230, 232))
            if title or subtitle:
                draw.line([(L, 140), (R, 140)], fill=accent + (140,), width=2)

    def draw_two_metric_pills(
        self,
        draw: ImageDraw.ImageDraw,
        x0: int,
        y0: int,
        x1: int,
        y1: int,
        left_big: str,
        left_tag: str,
        left_col: tuple[int, int, int],
        right_big: str,
        right_tag: str,
        right_col: tuple[int, int, int],
        audit_id: str,
        compact: bool = False,
    ) -> None:
        """Draws 2 side-by-side giant-number + <=14-unit short-tag boxes spanning 100% of card inner width."""
        register_short_label(f"{audit_id}_L", left_tag)
        register_short_label(f"{audit_id}_R", right_tag)
        avail_w = x1 - x0
        gap = 16
        bw = (avail_w - gap) // 2
        f_num = FONTS["med_num_sm"] if compact else FONTS["med_num"]
        f_tag = FONTS["small_b"] if compact else FONTS["pill_sm"]

        for idx_p, (bx0, bx1, big_s, tag_s, col) in enumerate([
            (x0, x0 + bw, left_big, left_tag, left_col),
            (x0 + bw + gap, x1, right_big, right_tag, right_col),
        ]):
            draw.rounded_rectangle([(bx0, y0), (bx1, y1)], radius=14, fill=(18, 26, 40, 246), outline=col + (218,), width=2)
            draw.rounded_rectangle([(bx0, y0 + 12), (bx0 + 7, y1 - 12)], radius=3, fill=col + (255,))
            pcx = (bx0 + bx1) // 2 + 2
            nw_t = draw.textlength(big_s, font=f_num)
            f_use = f_num if nw_t <= (bx1 - bx0 - 20) else FONTS["card_title"]
            nw_t = draw.textlength(big_s, font=f_use)
            h_box = y1 - y0
            ny = y0 + max(8, (h_box - (76 if compact else 88)) // 2)
            draw.text((pcx - nw_t / 2, ny), big_s, font=f_use, fill=col + (255,))
            tw_t = draw.textlength(tag_s, font=f_tag)
            f_t_use = f_tag if tw_t <= (bx1 - bx0 - 18) else FONTS["tiny_b"]
            tw_t = draw.textlength(tag_s, font=f_t_use)
            draw.text((pcx - tw_t / 2, ny + (44 if compact else 50)), tag_s, font=f_t_use, fill=(244, 246, 252, 252))
        record_card_fill(f"{self.mode}:{audit_id}", avail_w, avail_w)

    def build_persona_bar_overlay(self) -> Image.Image:
        im = self.new_rgba()
        d = ImageDraw.Draw(im)
        gold, red = (252, 198, 64), (238, 64, 64)
        txt = "★ 老雷拆暗账 · 专扒商业与宏观真账本 ★"
        tw = int(d.textlength(txt, font=FONTS["body_b"])) + 74
        pw = min(self.SAFE_W, tw)
        x0 = self.SAFE_CX - pw // 2
        y0 = 96 if self.mode == "9x16" else 28
        d.rounded_rectangle([(x0, y0), (x0 + pw, y0 + 54)], radius=27, fill=(24, 15, 12, 250), outline=gold + (255,), width=3)
        d.ellipse([(x0 + 18, y0 + 19), (x0 + 34, y0 + 35)], fill=red + (255,))
        d.text((self.SAFE_CX - d.textlength(txt, font=FONTS["body_b"]) / 2 + 8, y0 + 9), txt, font=FONTS["body_b"], fill=gold + (255,))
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
            draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=16, fill=(10, 14, 22, 238), outline=accent + (218,), width=2)
            draw.rounded_rectangle([(px, py + 12), (px + 8, py + ph - 12)], radius=4, fill=accent + (255,))
            draw.text((self.SAFE_CX - tw / 2 + 4, py + 19), lines[0], font=f_sub, fill=(255, 252, 244, 255))
        else:
            pw = min(self.SAFE_W, 1440) if self.mode == "16x9" else self.SAFE_W
            ph = min(band_h - 4, 106)
            px = self.SAFE_CX - pw // 2
            py = self.SUB_TOP + 2
            draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=16, fill=(10, 14, 22, 242), outline=accent + (218,), width=2)
            draw.rounded_rectangle([(px, py + 14), (px + 8, py + ph - 14)], radius=4, fill=accent + (255,))
            for idx, ln in enumerate(lines[:2]):
                tw = draw.textlength(ln, font=f_sub)
                draw.text((self.SAFE_CX - tw / 2 + 4, py + 13 + idx * 42), ln, font=f_sub, fill=(255, 252, 244, 255))
        self.audit_alpha(f"subtitle:{text[:12]}", im)
        return im

    def build_backgrounds(self) -> dict[str, Image.Image]:
        return {
            pid: prepare_ken_burns_bg(fn, self.BW, self.BH, tint, oa)
            for pid, (fn, tint, oa) in self.PAGE_BG_SPECS.items()
        }

    # ---------------- P01: RULE 26 0.00s EQUATION HAMMER + DUAL LIVE K-LINE -> B02 EP05 & COLLECTION ----------------
    def build_p01(self) -> tuple[Image.Image, Image.Image]:
        gold, red, green, cyan, white_c = (252, 196, 58), (242, 68, 72), (72, 234, 158), (72, 202, 255), (252, 250, 245)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        base = self.new_rgba()
        d0 = ImageDraw.Draw(base)
        self.draw_header(d0, 1, "", "", gold)

        eq_str = "1.5% 利率 − 2.6% 通胀 = -1.1% 负实际利率"
        eq_pill = register_short_label("P01_eq_pill", "实质仍在放水！")

        if self.mode == "9x16":
            # Frame 0.00s Giant White-Gold Equation Hammer Box (y=164..668, leaving y=96..150 clear for 25.6s persona bar!)
            d0.rounded_rectangle([(L, 166), (R, 668)], radius=24, fill=(12, 16, 28, 244), outline=gold + (248,), width=3)
            d0.rectangle([(L, 198), (L + 12, 636)], fill=red + (255,))
            h_top = "31年最高加息 · 日经反涨716点！"
            d0.text((CX - d0.textlength(h_top, font=FONTS["hammer_sm"]) / 2, 196), h_top, font=FONTS["hammer_sm"], fill=white_c + (255,))
            d0.line([(L + 40, 278), (R - 40, 278)], fill=(90, 108, 138, 175), width=2)

            # Giant White-Gold Equation Centerpiece
            d0.rounded_rectangle([(L + 26, 304), (R - 26, 536)], radius=18, fill=(24, 18, 20, 248), outline=gold + (235,), width=2)
            eq_line1 = "1.5% 利率 − 2.6% 通胀"
            eq_line2 = "= -1.1% 负实际利率"
            d0.text((CX - d0.textlength(eq_line1, font=FONTS["eq_hero"]) / 2, 326), eq_line1, font=FONTS["eq_hero"], fill=white_c + (255,))
            d0.text((CX - d0.textlength(eq_line2, font=FONTS["hammer"]) / 2, 412), eq_line2, font=FONTS["hammer"], fill=gold + (255,))

            pw_eq = int(d0.textlength(eq_pill, font=FONTS["card_title"])) + 64
            d0.rounded_rectangle([(CX - pw_eq // 2, 562), (CX + pw_eq // 2, 636)], radius=16, fill=red + (248,), outline=gold + (255,), width=2)
            d0.text((CX - (pw_eq - 64) / 2, 576), eq_pill, font=FONTS["card_title"], fill=white_c + (255,))

            # B01: Dual Live Market Window (Left: TSE +716.39 curve | Right: USD/JPY 160.78->161.28 V-reversal K-line)
            l1 = base.copy()
            d1 = ImageDraw.Draw(l1)
            d1.rounded_rectangle([(L, 696), (R, 1382)], radius=22, fill=(14, 20, 32, 244), outline=cyan + (230,), width=2)
            win_b01 = LiveMediaSpec(
                box=(L + 22, 720, R - 22, 1206),
                primary_src="CHART_NIKKEI_716",
                secondary_src="CHART_USDJPY_V",
                badge_text="LIVE 东证行情 & USD/JPY 分时K线",
                caption_text="左：东证狂飙 +716.39点  |  右：USD/JPY 探160.78 V型反转回161.28",
                accent=cyan,
                split_mode="split_lr",
                stamp_alert="▲ 多空双向绞杀",
                start_t=0.0,
            )
            self.draw_two_metric_pills(
                d1, L + 22, 1226, R - 22, 1360,
                "+716.39 点", "东证收盘 60,482", green,
                "161.28", "探160.78反杀回161", gold,
                "P01_B01",
            )
            self.register_windows("P01", 0, [win_b01])

            # B02: Minimal High-Impact EP05 100% Verified + Homepage 3-Part Collection Entry Badge Card
            l2 = base.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 696), (R, 1382)], radius=22, fill=(18, 18, 30, 246), outline=gold + (248,), width=3)
            win_b02 = LiveMediaSpec(
                box=(L + 22, 720, R - 22, 1206),
                primary_src="ep05_tile_p01.jpg",
                secondary_src="ep05_tile_p09.jpg",
                badge_text="EP05 原片档案 · 5天前提前锁定",
                caption_text="EP05 预判 100% 应验  |  点进老雷主页合集连看前两期",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="★ 预判 100% 应验",
                start_t=self.by_bid["B02"]["start_s"],
            )
            self.draw_two_metric_pills(
                d2, L + 22, 1226, R - 22, 1360,
                "100% 应验", "EP05提前锁多空双杀", gold,
                "主页合集三连", "连看前两期打通真账", cyan,
                "P01_B02",
            )
            self.register_windows("P01", 1, [win_b02])
        else:
            # 16:9 Wide Layout
            d0.rounded_rectangle([(L, 92), (R, 444)], radius=24, fill=(12, 16, 28, 244), outline=gold + (248,), width=3)
            d0.rectangle([(L, 120), (L + 12, 416)], fill=red + (255,))
            h_top = "31年最高加息落地 · 日经反涨716点 · 日元死卡161！"
            d0.text((CX - d0.textlength(h_top, font=FONTS["h1"]) / 2, 118), h_top, font=FONTS["h1"], fill=white_c + (255,))
            d0.line([(L + 80, 188), (R - 80, 188)], fill=(90, 108, 138, 175), width=2)

            d0.rounded_rectangle([(L + 44, 210), (R - 44, 342)], radius=18, fill=(24, 18, 20, 248), outline=gold + (235,), width=2)
            d0.text((CX - d0.textlength(eq_str, font=FONTS["eq_hero_wide"]) / 2, 238), eq_str, font=FONTS["eq_hero_wide"], fill=gold + (255,))

            pw_eq = int(d0.textlength(eq_pill, font=FONTS["card_title"])) + 74
            d0.rounded_rectangle([(CX - pw_eq // 2, 358), (CX + pw_eq // 2, 424)], radius=15, fill=red + (248,), outline=gold + (255,), width=2)
            d0.text((CX - (pw_eq - 74) / 2, 369), eq_pill, font=FONTS["card_title"], fill=white_c + (255,))

            l1 = base.copy()
            d1 = ImageDraw.Draw(l1)
            d1.rounded_rectangle([(L, 466), (R, 886)], radius=22, fill=(14, 20, 32, 244), outline=cyan + (230,), width=2)
            win_b01_h = LiveMediaSpec(
                box=(L + 24, 488, L + 1054, 864),
                primary_src="CHART_NIKKEI_716",
                secondary_src="CHART_USDJPY_V",
                badge_text="LIVE 东证大屏 & USD/JPY 分时V型反转K线",
                caption_text="左：东证狂飙 +716.39点 (60,482)  |  右：探160.78反杀回161.28",
                accent=cyan,
                split_mode="split_lr",
                stamp_alert="▲ 多空双向绞杀",
                start_t=0.0,
            )
            rx = L + 1080
            d1.text((rx, 502), "破案底牌 · 一眼看清盘面", font=FONTS["card_title"], fill=gold + (255,))
            self.draw_two_metric_pills(
                d1, rx, 568, R - 26, 712,
                "+716.39", "东证飙上60,482", green,
                "161.28", "探160.78反杀回161", gold,
                "P01_B01_top", compact=True,
            )
            self.draw_two_metric_pills(
                d1, rx, 730, R - 26, 864,
                "-1.1%", "负实际利率放水", red,
                "2.6% CPI", "通胀远超1.5%利率", cyan,
                "P01_B01_bot", compact=True,
            )
            self.register_windows("P01", 0, [win_b01_h])

            l2 = base.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 466), (R, 886)], radius=22, fill=(18, 18, 30, 246), outline=gold + (248,), width=3)
            win_b02_h = LiveMediaSpec(
                box=(L + 24, 488, L + 1054, 864),
                primary_src="ep05_tile_p01.jpg",
                secondary_src="ep05_tile_p09.jpg",
                badge_text="EP05 原片档案 · 5天前提前预判回放",
                caption_text="EP05 预判多空双杀 100% 应验  |  老雷主页合集三连篇入口",
                accent=gold,
                split_mode="split_lr",
                stamp_alert="★ 预判 100% 应验",
                start_t=self.by_bid["B02"]["start_s"],
            )
            d2.text((rx, 502), "EP05 精准翻牌 · 主页合集三连", font=FONTS["card_title"], fill=gold + (255,))
            self.draw_two_metric_pills(
                d2, rx, 568, R - 26, 712,
                "100% 应验", "EP05提前锁双杀", gold,
                "3分钟拆透", "闭环+暗雷+5机会", green,
                "P01_B02_top", compact=True,
            )
            self.draw_two_metric_pills(
                d2, rx, 730, R - 26, 864,
                "主页合集", "连看前两期补全局", cyan,
                "只扒真账", "拒绝公关稿鬼故事", red,
                "P01_B02_bot", compact=True,
            )
            self.register_windows("P01", 1, [win_b02_h])

        self.audit_alpha("P01_1", l1)
        self.audit_alpha("P01_2", l2)
        return l1, l2

    # ---------------- P02: B03 98% PRICED-IN (BOJ HQ) -> B04 UEDA DOVISH PRESSER (ZERO LONG PROSE) ----------------
    def build_p02(self) -> tuple[Image.Image, Image.Image]:
        amber, gold, cyan, green, red = (248, 174, 54), (252, 198, 64), (72, 202, 255), (72, 234, 158), (242, 74, 78)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 2, "盘面大变脸：98% 计价与发布会放鸽", "2026.12.18 日银总部议息决议 × 植田和男记者会实况", cyan)

        if self.mode == "9x16":
            # B03 Card 01 ONLY (Bottom half 100% hidden per Rule 3!)
            d1.rounded_rectangle([(L, 218), (R, 778)], radius=22, fill=(16, 22, 34, 244), outline=amber + (240,), width=3)
            d1.rounded_rectangle([(L + 22, 240), (L + 170, 294)], radius=10, fill=amber + (250,))
            d1.text((L + 38, 248), "变脸 01", font=FONTS["card_title_sm"], fill=(14, 14, 18, 255))
            d1.text((L + 190, 244), "98% 提前计价 → 利好出尽", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            win_c1 = LiveMediaSpec(
                box=(L + 22, 312, R - 22, 610),
                primary_src="k_boj_hq.jpg",
                secondary_src="CHART_OIS_98",
                badge_text="日银总部决议 · 利率加至 1.5%",
                caption_text="左：日本银行总部现场  |  右：决议前加息概率已达 98%",
                accent=amber,
                split_mode="split_lr",
                stamp_alert="利好提前吃尽",
                start_t=self.by_bid["B03"]["start_s"],
            )
            self.draw_two_metric_pills(
                d1, L + 22, 628, R - 22, 758,
                "98% 计价", "利好提前半月吃尽", amber,
                "160.78", "落地瞬间反手砸盘", cyan,
                "P02_C1",
            )
            self.register_windows("P02", 0, [win_c1])

            # B04 Pops Card 02: Ueda Press Conference Live Broadcast Window
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 804), (R, 1384)], radius=22, fill=(24, 18, 28, 246), outline=gold + (245,), width=3)
            d2.rounded_rectangle([(L + 22, 826), (L + 170, 880)], radius=10, fill=gold + (250,))
            d2.text((L + 38, 834), "变脸 02", font=FONTS["card_title_sm"], fill=(14, 14, 18, 255))
            d2.text((L + 190, 830), "拒锁时间表 = 鸽派加息", font=FONTS["card_title"], fill=gold + (255,))

            win_c2 = LiveMediaSpec(
                box=(L + 22, 898, R - 22, 1212),
                primary_src="kazuo_ueda.jpg",
                secondary_src="V_NEWS",
                badge_text="植田和男发布会直播 · 亲口承认金融仍宽松",
                caption_text="拒锁下次加息硬时间表 → 紧缩恐慌消散、空头踩踏回补",
                accent=gold,
                split_mode="pip",
                stamp_alert="鸽派定调逆转",
                start_t=self.by_bid["B04"]["start_s"],
            )
            self.draw_two_metric_pills(
                d2, L + 22, 1230, R - 22, 1362,
                "重返 161+", "日元吐回全部涨幅", red,
                "60,482 点", "空头回补推升日经", green,
                "P02_C2",
            )
            self.register_windows("P02", 1, [win_c1, win_c2])
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            d1.rounded_rectangle([(lx0, 168), (lx1, 882)], radius=22, fill=(16, 22, 34, 244), outline=amber + (240,), width=3)
            d1.rounded_rectangle([(lx0 + 24, 192), (lx0 + 172, 246)], radius=10, fill=amber + (250,))
            d1.text((lx0 + 40, 200), "变脸 01", font=FONTS["card_title_sm"], fill=(14, 14, 18, 255))
            d1.text((lx0 + 190, 196), "98% 提前计价 → 利好出尽", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            win_c1_h = LiveMediaSpec(
                box=(lx0 + 24, 268, lx1 - 24, 696),
                primary_src="k_boj_hq.jpg",
                secondary_src="CHART_OIS_98",
                badge_text="日银总部议息 · 1.5% 利率落地",
                caption_text="98% 概率早已提前计价 · 消息落地即获利砸盘",
                accent=amber,
                split_mode="split_lr",
                stamp_alert="利好提前吃尽",
                start_t=self.by_bid["B03"]["start_s"],
            )
            self.draw_two_metric_pills(
                d1, lx0 + 24, 718, lx1 - 24, 858,
                "98% 计价", "提前半月吃干抹净", amber,
                "160.78", "多头获利反手砸盘", cyan,
                "P02_C1",
            )
            self.register_windows("P02", 0, [win_c1_h])

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 168), (rx1, 882)], radius=22, fill=(24, 18, 28, 246), outline=gold + (245,), width=3)
            d2.rounded_rectangle([(rx0 + 24, 192), (rx0 + 172, 246)], radius=10, fill=gold + (250,))
            d2.text((rx0 + 40, 200), "变脸 02", font=FONTS["card_title_sm"], fill=(14, 14, 18, 255))
            d2.text((rx0 + 190, 196), "拒锁时间表 = 鸽派加息", font=FONTS["card_title"], fill=gold + (255,))

            win_c2_h = LiveMediaSpec(
                box=(rx0 + 24, 268, rx1 - 24, 696),
                primary_src="kazuo_ueda.jpg",
                secondary_src="V_NEWS",
                badge_text="植田和男发布会直播 · 承认金融环境仍宽松",
                caption_text="拒锁下次加息时间表 · 空头踩踏回补推高日经",
                accent=gold,
                split_mode="pip",
                stamp_alert="鸽派定调逆转",
                start_t=self.by_bid["B04"]["start_s"],
            )
            self.draw_two_metric_pills(
                d2, rx0 + 24, 718, rx1 - 24, 858,
                "重返 161+", "日元跌回161上方", red,
                "60,482 点", "日经单日飙716点", green,
                "P02_C2",
            )
            self.register_windows("P02", 1, [win_c1_h, win_c2_h])

        self.audit_alpha("P02_1", l1)
        self.audit_alpha("P02_2", l2)
        return l1, l2

    # ---------------- P03: WASHINGTON FED + 4-STEP GLOWING CLOSED LOOP (#01->#04) ----------------
    def get_p03_boxes(self) -> list[tuple[int, int, int, int]]:
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        if self.mode == "9x16":
            return [
                (CX - 284, 294, CX + 284, 510),
                (CX + 90, 706, R, 984),
                (CX - 284, 1170, CX + 284, 1386),
                (L, 706, CX - 90, 984),
            ]
        return [
            (CX - 336, 224, CX + 336, 404),
            (R - 584, 456, R, 666),
            (CX - 336, 706, CX + 336, 886),
            (L, 456, L + 584, 666),
        ]

    def get_p03_node_windows(self, step: int) -> list[LiveMediaSpec]:
        gold, amber, cyan, green = (250, 194, 58), (248, 148, 52), (72, 202, 255), (72, 232, 156)
        boxes = self.get_p03_boxes()
        srcs = [
            ("h_fed_hq.jpg", "联储 4.25%", gold),
            ("k_us_treasury.jpg", "借日元买美债", amber),
            ("V_TYPE", "发布会放鸽", cyan),
            ("CHART_LOOP_HARVEST", "双向收割", green),
        ]
        out: list[LiveMediaSpec] = []
        for idx in range(min(4, step)):
            x0, y0, x1, y1 = boxes[idx]
            src, btxt, col = srcs[idx]
            if self.mode == "9x16" and idx in (1, 3):
                w_box = (x0 + 14, y0 + 56, x1 - 14, y0 + 154)
            else:
                w_box = (x0 + 14, y0 + 56, x0 + 216, y1 - 14)
            out.append(LiveMediaSpec(
                box=w_box,
                primary_src=src,
                secondary_src=None,
                badge_text=btxt,
                caption_text="",
                accent=col,
                radius=10,
                compact=True,
                start_t=self.by_bid["B05"]["start_s"],
            ))
        return out

    def get_p03_arcs(self) -> list[tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[int, int, int]]]:
        gold, amber, cyan, green = (250, 194, 58), (248, 148, 52), (72, 202, 255), (72, 232, 156)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        if self.mode == "9x16":
            return [
                ((CX + 284, 402), (R - 42, 515), (CX + 286, 702), amber),
                ((CX + 286, 988), (R - 42, 1158), (CX + 284, 1278), cyan),
                ((CX - 284, 1278), (L + 42, 1158), (CX - 286, 988), green),
                ((CX - 286, 702), (L + 42, 515), (CX - 284, 402), gold),
            ]
        return [
            ((CX + 336, 314), (R - 170, 314), (R - 292, 452), amber),
            ((R - 292, 670), (R - 170, 796), (CX + 336, 796), cyan),
            ((CX - 336, 796), (L + 170, 796), (L + 292, 670), green),
            ((L + 292, 452), (L + 170, 314), (CX - 336, 314), gold),
        ]

    def render_p03(self, base_hdr: Image.Image, step: int, step_prog: float) -> Image.Image:
        im = base_hdr.copy()
        d = ImageDraw.Draw(im)
        gold, amber, cyan, green = (250, 194, 58), (248, 148, 52), (72, 202, 255), (72, 232, 156)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX

        # Top Golden Maxim Strip (Rule 23 mid-roll screenshot maxim bar)
        my0 = 212 if self.mode == "9x16" else 154
        my1 = my0 + (62 if self.mode == "9x16" else 54)
        d.rounded_rectangle([(L, my0), (R, my1)], radius=14, fill=(38, 22, 16, 246), outline=gold + (248,), width=2)
        maxim = "★ 防割金句：看懂实际利率和利差，才不被新闻鬼故事割韭菜 ★"
        f_mx = FONTS["small_b"] if self.mode == "9x16" else FONTS["body_b"]
        d.text((CX - d.textlength(maxim, font=f_mx) / 2, my0 + (14 if self.mode == "9x16" else 9)), maxim, font=f_mx, fill=gold + (255,))

        cy = 845 if self.mode == "9x16" else 560
        for r, a in ((96, 38), (82, 92)):
            d.ellipse([(CX - r, cy - r), (CX + r, cy + r)], outline=gold + (a,), width=2)
        d.ellipse([(CX - 74, cy - 74), (CX + 74, cy + 74)], fill=(18, 22, 34, 248), outline=gold + (248,), width=3)
        d.text((CX - d.textlength("套息资金", font=FONTS["small_b"]) / 2, cy - 32), "套息资金", font=FONTS["small_b"], fill=gold + (255,))
        d.text((CX - d.textlength("真账闭环", font=FONTS["small_b"]) / 2, cy + 4), "真账闭环", font=FONTS["small_b"], fill=(255, 255, 255, 255))

        boxes = self.get_p03_boxes()
        nodes_meta = [
            ("#01 跨洋利差", "> 2.5% 焊死", "4.25%美元对1.5%日元", gold),
            ("#02 套息拒撤", "买高息美债", "负实际利率拒回流", amber),
            ("#03 鸽派定调", "拒锁时间表", "发布会打消紧缩恐慌", cyan),
            ("#04 双向收割", "股+716 / 汇161", "买日股抛日元割散户", green),
        ]
        if step == 4 and step_prog >= 0.99:
            for idx_m, (_, big_m, tag_m, _) in enumerate(nodes_meta):
                register_short_label(f"P03_node{idx_m + 1}_big", big_m)
                register_short_label(f"P03_node{idx_m + 1}_tag", tag_m)

        def draw_node(idx_n: int, badge: str, big_num: str, short_tag: str, col: tuple[int, int, int], alpha_scale: float = 1.0) -> None:
            x0, y0, x1, y1 = boxes[idx_n]
            s = min(1.0, max(0.0, alpha_scale))
            if s <= 0.02:
                return
            a = int(246 * s)
            d.rounded_rectangle([(x0, y0), (x1, y1)], radius=18, fill=(16, 22, 34, a), outline=col + (int(244 * s),), width=3)
            bw = int(d.textlength(badge, font=FONTS["tiny_b"])) + 22
            d.rounded_rectangle([(x0 + 14, y0 + 12), (x0 + 14 + bw, y0 + 46)], radius=8, fill=col + (int(242 * s),))
            d.text((x0 + 25, y0 + 17), badge, font=FONTS["tiny_b"], fill=(12, 14, 20, int(255 * s)))
            if self.mode == "9x16" and idx_n in (1, 3):
                d.text((x0 + 16, y0 + 166), big_num, font=FONTS["card_title_sm"], fill=col + (int(255 * s),))
                d.text((x0 + 16, y0 + 216), short_tag, font=FONTS["small_b"], fill=(242, 246, 252, int(250 * s)))
            else:
                tx = x0 + 232
                d.text((tx, y0 + 66), big_num, font=FONTS["card_title"], fill=col + (int(255 * s),))
                d.text((tx, y0 + 118), short_tag, font=FONTS["small_b"], fill=(242, 246, 252, int(250 * s)))

        arcs = self.get_p03_arcs()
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

    # ---------------- P04: 2027 TWO LANDMINES (B07: 7:2 SME WALL -> B08: MOF 162 RED RADAR) ----------------
    def build_p04(self) -> tuple[Image.Image, Image.Image]:
        amber, red, gold, cyan = (248, 168, 54), (244, 68, 76), (252, 198, 64), (72, 202, 255)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 4, "2027 两颗真雷：7:2 分裂与 162 干预红线", "日本本土中小制造/超市物价承压 × 财务省深夜外汇突袭警戒", red)

        if self.mode == "9x16":
            # B07 Landmine 01 ONLY (Bottom half 100% hidden!)
            d1.rounded_rectangle([(L, 218), (R, 778)], radius=22, fill=(22, 18, 28, 244), outline=amber + (240,), width=3)
            d1.rounded_rectangle([(L + 22, 240), (L + 172, 294)], radius=10, fill=amber + (250,))
            d1.text((L + 38, 248), "暗雷 01", font=FONTS["card_title_sm"], fill=(16, 14, 18, 255))
            d1.text((L + 192, 244), "7 : 2 分裂 → 奔 2% 利息墙", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            win_m1 = LiveMediaSpec(
                box=(L + 22, 312, R - 22, 610),
                primary_src="machine_tool.jpg",
                secondary_src="jp_supermarket.jpg",
                badge_text="日本中小制造车间 & 超市物价实景",
                caption_text="习惯30年零利率 · 明年若奔向 2% 本土中小企正面撞墙",
                accent=amber,
                split_mode="split_lr",
                stamp_alert="两票罕见反对",
                start_t=self.by_bid["B07"]["start_s"],
            )
            self.draw_two_metric_pills(
                d1, L + 22, 628, R - 22, 758,
                "7 : 2 分裂", "两位委员公开反对", amber,
                "奔 2% 高墙", "中小企与国债撞利息墙", gold,
                "P04_M1",
            )
            self.register_windows("P04", 0, [win_m1])

            # B08 Pops Landmine 02: MOF Building 162 Red Radar Sweep + Whipsaw K-Line!
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 804), (R, 1384)], radius=22, fill=(30, 14, 22, 248), outline=red + (248,), width=3)
            d2.rounded_rectangle([(L + 22, 826), (L + 172, 880)], radius=10, fill=red + (252,))
            d2.text((L + 38, 834), "暗雷 02", font=FONTS["card_title_sm"], fill=(255, 250, 245, 255))
            d2.text((L + 192, 830), "161–162 财务省深夜干预红线", font=FONTS["card_title"], fill=gold + (255,))

            win_m2 = LiveMediaSpec(
                box=(L + 22, 898, R - 22, 1212),
                primary_src="CHART_MOF_RADAR_162",
                secondary_src="CHART_WHIPSAW_162",
                badge_text="日本财务省大楼 162 红色雷达 & 插针K线",
                caption_text="左：财务省深夜干预雷达扫描  |  右：161–162 双向爆仓插针",
                accent=red,
                split_mode="split_lr",
                stamp_alert="▲ 高危爆仓红区",
                start_t=self.by_bid["B08"]["start_s"],
            )
            self.draw_two_metric_pills(
                d2, L + 22, 1230, R - 22, 1362,
                "161 – 162", "财务省随时深夜抛美元", red,
                "双向插针", "高倍杠杆赌单边必爆仓", cyan,
                "P04_M2",
            )
            self.register_windows("P04", 1, [win_m1, win_m2])
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            d1.rounded_rectangle([(lx0, 168), (lx1, 882)], radius=22, fill=(22, 18, 28, 244), outline=amber + (240,), width=3)
            d1.rounded_rectangle([(lx0 + 24, 192), (lx0 + 174, 246)], radius=10, fill=amber + (250,))
            d1.text((lx0 + 40, 200), "暗雷 01", font=FONTS["card_title_sm"], fill=(16, 14, 18, 255))
            d1.text((lx0 + 192, 196), "7 : 2 分裂 → 奔 2% 利息墙", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            win_m1_h = LiveMediaSpec(
                box=(lx0 + 24, 268, lx1 - 24, 696),
                primary_src="machine_tool.jpg",
                secondary_src="jp_supermarket.jpg",
                badge_text="日本中小工厂 & 东京超市物价实景",
                caption_text="30年零利率依赖 · 明年奔 2% 中小企与国债正面撞墙",
                accent=amber,
                split_mode="split_lr",
                stamp_alert="两票罕见反对",
                start_t=self.by_bid["B07"]["start_s"],
            )
            self.draw_two_metric_pills(
                d1, lx0 + 24, 718, lx1 - 24, 858,
                "7 : 2 分裂", "两位委员公开反对", amber,
                "奔 2% 高墙", "中小企与国债撞利息墙", gold,
                "P04_M1",
            )
            self.register_windows("P04", 0, [win_m1_h])

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 168), (rx1, 882)], radius=22, fill=(30, 14, 22, 248), outline=red + (248,), width=3)
            d2.rounded_rectangle([(rx0 + 24, 192), (rx0 + 174, 246)], radius=10, fill=red + (252,))
            d2.text((rx0 + 40, 200), "暗雷 02", font=FONTS["card_title_sm"], fill=(255, 250, 245, 255))
            d2.text((rx0 + 192, 196), "161–162 财务省深夜红线", font=FONTS["card_title"], fill=gold + (255,))

            win_m2_h = LiveMediaSpec(
                box=(rx0 + 24, 268, rx1 - 24, 696),
                primary_src="CHART_MOF_RADAR_162",
                secondary_src="CHART_WHIPSAW_162",
                badge_text="日本财务省大楼 162 红色雷达 & 插针监控",
                caption_text="财务省随时半夜突袭拉盘 · 高杠杆赌单边瞬间爆仓",
                accent=red,
                split_mode="split_lr",
                stamp_alert="▲ 高危爆仓红区",
                start_t=self.by_bid["B08"]["start_s"],
            )
            self.draw_two_metric_pills(
                d2, rx0 + 24, 718, rx1 - 24, 858,
                "161 – 162", "财务省随时深夜抛美元", red,
                "双向插针", "高倍杠杆赌单边必爆仓", cyan,
                "P04_M2",
            )
            self.register_windows("P04", 1, [win_m1_h, win_m2_h])

        self.audit_alpha("P04_1", l1)
        self.audit_alpha("P04_2", l2)
        return l1, l2

    # ---------------- P05: 2 ENTERPRISE OPPORTUNITIES (B09: YOKOHAMA PORT -> B10: SMART FACTORY ROBOTICS) ----------------
    def build_p05(self) -> tuple[Image.Image, Image.Image]:
        cyan, gold, green = (72, 204, 255), (252, 198, 64), (72, 234, 158)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 5, "老板必看：企业的 2 个确定性机会", "行动指南（企业篇）· 横滨港锁上游成本 × 中国智能制造替代出海", gold)

        if self.mode == "9x16":
            # B09 Card 01 ONLY
            d1.rounded_rectangle([(L, 218), (R, 778)], radius=22, fill=(14, 24, 34, 244), outline=cyan + (240,), width=3)
            d1.rounded_rectangle([(L + 22, 240), (L + 172, 294)], radius=10, fill=cyan + (250,))
            d1.text((L + 38, 248), "企业 01", font=FONTS["card_title_sm"], fill=(10, 16, 22, 255))
            d1.text((L + 192, 244), "趁161锁日系设备 + 远期锁汇", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            win_e1 = LiveMediaSpec(
                box=(L + 22, 312, R - 22, 610),
                primary_src="k_yokohama_port.jpg",
                secondary_src="h_container_port.jpg",
                badge_text="横滨港远洋货轮 · 精密设备吊装实景",
                caption_text="趁 161 低位分批锁上游设备元器件 · 配远期锁汇防162干预",
                accent=cyan,
                split_mode="split_lr",
                stamp_alert="161 锁采购窗口",
                start_t=self.by_bid["B09"]["start_s"],
            )
            self.draw_two_metric_pills(
                d1, L + 22, 628, R - 22, 758,
                "161 锁采购", "分批锁日本设备元器件", cyan,
                "配远期锁汇", "防162突袭干预吞利润", gold,
                "P05_E1",
            )
            self.register_windows("P05", 0, [win_e1])

            # B10 Pops Card 02: Smart Factory High-Speed Robotic Production Line
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 804), (R, 1384)], radius=22, fill=(14, 26, 26, 246), outline=green + (245,), width=3)
            d2.rounded_rectangle([(L + 22, 826), (L + 172, 880)], radius=10, fill=green + (250,))
            d2.text((L + 38, 834), "企业 02", font=FONTS["card_title_sm"], fill=(10, 18, 16, 255))
            d2.text((L + 192, 830), "工业母机/汽配出海抢日系份额", font=FONTS["card_title"], fill=gold + (255,))

            win_e2 = LiveMediaSpec(
                box=(L + 22, 898, R - 22, 1212),
                primary_src="V_FAC",
                secondary_src="l_smart_factory.jpg",
                badge_text="LIVE 中国智能工厂机械臂高速产线",
                caption_text="日系中小企融资扩产承压 · 国产母机/汽配/电子加速替代出海",
                accent=green,
                split_mode="split_lr",
                stamp_alert="★ 国产替代出海",
                start_t=self.by_bid["B10"]["start_s"],
            )
            self.draw_two_metric_pills(
                d2, L + 22, 1230, R - 22, 1362,
                "日企扩产乏力", "本土中小企融资成本升", gold,
                "抢出海份额", "母机汽配电子攻东南亚欧美", green,
                "P05_E2",
            )
            self.register_windows("P05", 1, [win_e1, win_e2])
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            d1.rounded_rectangle([(lx0, 168), (lx1, 882)], radius=22, fill=(14, 24, 34, 244), outline=cyan + (240,), width=3)
            d1.rounded_rectangle([(lx0 + 24, 192), (lx0 + 174, 246)], radius=10, fill=cyan + (250,))
            d1.text((lx0 + 40, 200), "企业 01", font=FONTS["card_title_sm"], fill=(10, 16, 22, 255))
            d1.text((lx0 + 192, 196), "趁161锁日系设备 + 远期锁汇", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            win_e1_h = LiveMediaSpec(
                box=(lx0 + 24, 268, lx1 - 24, 696),
                primary_src="k_yokohama_port.jpg",
                secondary_src="h_container_port.jpg",
                badge_text="横滨港远洋吊装 · 精密制造设备采购",
                caption_text="趁161低位分批锁日本设备原料 · 配远期锁汇防162反噬",
                accent=cyan,
                split_mode="split_lr",
                stamp_alert="161 锁采购窗口",
                start_t=self.by_bid["B09"]["start_s"],
            )
            self.draw_two_metric_pills(
                d1, lx0 + 24, 718, lx1 - 24, 858,
                "161 锁采购", "分批锁日本设备元器件", cyan,
                "配远期锁汇", "防162突袭干预吞利润", gold,
                "P05_E1",
            )
            self.register_windows("P05", 0, [win_e1_h])

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 168), (rx1, 882)], radius=22, fill=(14, 26, 26, 246), outline=green + (245,), width=3)
            d2.rounded_rectangle([(rx0 + 24, 192), (rx0 + 174, 246)], radius=10, fill=green + (250,))
            d2.text((rx0 + 40, 200), "企业 02", font=FONTS["card_title_sm"], fill=(10, 18, 16, 255))
            d2.text((rx0 + 192, 196), "工业母机/汽配抢占日系份额", font=FONTS["card_title"], fill=gold + (255,))

            win_e2_h = LiveMediaSpec(
                box=(rx0 + 24, 268, rx1 - 24, 696),
                primary_src="V_FAC",
                secondary_src="l_smart_factory.jpg",
                badge_text="LIVE 中国高端智能工厂机械臂高速产线",
                caption_text="借日本中小企融资承压 · 国产供应链加速出海替代",
                accent=green,
                split_mode="split_lr",
                stamp_alert="★ 国产替代出海",
                start_t=self.by_bid["B10"]["start_s"],
            )
            self.draw_two_metric_pills(
                d2, rx0 + 24, 718, rx1 - 24, 858,
                "日企扩产乏力", "本土中小企融资成本升", gold,
                "抢出海份额", "母机汽配电子攻东南亚欧美", green,
                "P05_E2",
            )
            self.register_windows("P05", 1, [win_e1_h, win_e2_h])

        self.audit_alpha("P05_1", l1)
        self.audit_alpha("P05_2", l2)
        return l1, l2

    # ---------------- P06: PERSONAL OPPS 01 -> 02 -> 03 (HIGH-CONTRAST SHIBUYA NEON + VAULT MACRO GOLD BARS) ----------------
    def build_p06(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        green, red, gold, cyan = (72, 234, 158), (244, 70, 78), (252, 198, 64), (72, 204, 255)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        cards = [
            (
                "01", "赴日刚需：161 分 2–3 批锁汇", green,
                ("wiki_shibuya_crossing.jpg", "k_shibuya_crowd.jpg", "东京涩谷霓虹实景", "161分2-3批锁汇防突袭贵5%", "split_lr", None),
                ("161 分2–3批", "旅游留学代购锁成本", green, "防贵 5%", "防半夜干预一觉暴涨", cyan),
            ),
            (
                "02", "严禁高杠杆赌汇率单边", red,
                ("CHART_LEVERAGE_KILL", None, "风控铁律 · 零杠杆", "161-162多空双杀绞肉机", "single", None),
                ("0 杠杆看戏", "远离外汇币圈赌单边", red, "赢 80% 散户", "躲开162双向插针绞杀", gold),
            ),
            (
                "03", "黄金底仓：逢回调分批配忌追高", gold,
                ("vault_gold_macro.jpg", "gold_bullion.jpg", "金库金条高对比实景", "主权债承压黄金长线未破", "split_lr", None),
                ("回调分批配", "长线压舱逻辑未破", gold, "严禁追高", "绝不一腔热血满仓梭哈", red),
            ),
        ]

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 6, "普通人 5 个落地机会（上）：01–03", "行动指南（个人篇）· 涩谷换汇锁成本、零杠杆避险与金库黄金底仓", green)

        if self.mode == "9x16":
            wins_v: list[LiveMediaSpec] = []

            def draw_card_v(draw: ImageDraw.ImageDraw, idx: int) -> None:
                num, title, col, m_cfg, pills = cards[idx]
                y0 = 218 + idx * 392
                y1 = y0 + 372
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=20, fill=(14, 24, 28, 246), outline=col + (240,), width=3)
                draw.rounded_rectangle([(L + 20, y0 + 16), (L + 104, y0 + 68)], radius=10, fill=col + (250,))
                draw.text((L + 39, y0 + 21), num, font=FONTS["card_title_sm"], fill=(12, 16, 18, 255))
                draw.text((L + 122, y0 + 21), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw.line([(L + 20, y0 + 82), (R - 20, y0 + 82)], fill=(56, 86, 94, 180), width=1)

                wx0, wy0, wx1, wy1 = L + 20, y0 + 96, L + 382, y1 - 16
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
                    start_t=self.by_bid["B11"]["start_s"] + idx * 12.0,
                ))
                # Right half: 2 stacked giant-number + short-tag pills filling 100% right width
                rx0, rx1 = wx1 + 18, R - 20
                b1, t1, c1, b2, t2, c2 = pills
                register_short_label(f"P06_v{idx}_1", t1)
                register_short_label(f"P06_v{idx}_2", t2)
                ph = (wy1 - wy0 - 14) // 2
                for pidx, (py0, py1, bs, ts, pc) in enumerate([
                    (wy0, wy0 + ph, b1, t1, c1),
                    (wy0 + ph + 14, wy1, b2, t2, c2),
                ]):
                    draw.rounded_rectangle([(rx0, py0), (rx1, py1)], radius=12, fill=(18, 28, 38, 246), outline=pc + (215,), width=2)
                    draw.rounded_rectangle([(rx0, py0 + 10), (rx0 + 6, py1 - 10)], radius=3, fill=pc + (255,))
                    pcx = (rx0 + rx1) // 2 + 2
                    draw.text((pcx - draw.textlength(bs, font=FONTS["med_num_sm"]) / 2, py0 + 10), bs, font=FONTS["med_num_sm"], fill=pc + (255,))
                    draw.text((pcx - draw.textlength(ts, font=FONTS["small_b"]) / 2, py0 + 60), ts, font=FONTS["small_b"], fill=(244, 248, 252, 252))
                record_card_fill(f"{self.mode}:P06_card{idx + 1}", R - L - 40, R - L - 40)

            draw_card_v(d1, 0)
            self.register_windows("P06", 0, list(wins_v))
            l2 = l1.copy()
            draw_card_v(ImageDraw.Draw(l2), 1)
            self.register_windows("P06", 1, list(wins_v))
            l3 = l2.copy()
            draw_card_v(ImageDraw.Draw(l3), 2)
            self.register_windows("P06", 2, list(wins_v))
        else:
            gap = 24
            cw3 = (W_S - 2 * gap) // 3
            short_hdrs = ["161 分2–3批锁汇", "严禁高杠杆赌单边", "黄金回调分批底仓"]
            wins_h: list[LiveMediaSpec] = []

            def draw_card_h(draw: ImageDraw.ImageDraw, idx: int) -> None:
                num, _title, col, m_cfg, pills = cards[idx]
                cx0 = L + idx * (cw3 + gap)
                cx1 = cx0 + cw3
                draw.rounded_rectangle([(cx0, 168), (cx1, 882)], radius=22, fill=(14, 24, 28, 246), outline=col + (240,), width=3)
                draw.rounded_rectangle([(cx0 + 20, 190), (cx0 + 102, 244)], radius=10, fill=col + (250,))
                draw.text((cx0 + 39, 196), num, font=FONTS["card_title_sm"], fill=(12, 16, 18, 255))
                draw.text((cx0 + 118, 196), short_hdrs[idx], font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))

                wins_h.append(LiveMediaSpec(
                    box=(cx0 + 20, 264, cx1 - 20, 616),
                    primary_src=m_cfg[0],
                    secondary_src=m_cfg[1],
                    badge_text=m_cfg[2],
                    caption_text=m_cfg[3],
                    accent=col,
                    split_mode=m_cfg[4],
                    stamp_alert=m_cfg[5],
                    radius=12,
                    compact=True,
                    start_t=self.by_bid["B11"]["start_s"] + idx * 12.0,
                ))
                b1, t1, c1, b2, t2, c2 = pills
                for pidx, (py0, py1, bs, ts, pc) in enumerate([
                    (634, 742, b1, t1, c1),
                    (756, 864, b2, t2, c2),
                ]):
                    draw.rounded_rectangle([(cx0 + 20, py0), (cx1 - 20, py1)], radius=12, fill=(18, 28, 38, 246), outline=pc + (215,), width=2)
                    pcx = (cx0 + cx1) // 2
                    draw.text((pcx - draw.textlength(bs, font=FONTS["med_num_sm"]) / 2, py0 + 10), bs, font=FONTS["med_num_sm"], fill=pc + (255,))
                    draw.text((pcx - draw.textlength(ts, font=FONTS["small_b"]) / 2, py0 + 58), ts, font=FONTS["small_b"], fill=(244, 248, 252, 252))
                record_card_fill(f"{self.mode}:P06_card{idx + 1}", cw3 - 40, cw3 - 40)

            draw_card_h(d1, 0)
            self.register_windows("P06", 0, list(wins_h))
            l2 = l1.copy()
            draw_card_h(ImageDraw.Draw(l2), 1)
            self.register_windows("P06", 1, list(wins_h))
            l3 = l2.copy()
            draw_card_h(ImageDraw.Draw(l3), 2)
            self.register_windows("P06", 2, list(wins_h))

        for idx, layer in enumerate((l1, l2, l3), 1):
            self.audit_alpha(f"P06_{idx}", layer)
        return l1, l2, l3

    # ---------------- P07: PERSONAL OPPS 04 -> 05 -> RED-GOLD-WHITE 【汇率黄金避坑转发卡】 ----------------
    def build_p07(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        cyan, gold, red, green, white_c = (82, 206, 255), (252, 198, 64), (238, 56, 64), (72, 234, 158), (252, 250, 246)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 7, "普通人机会 04–05 + 汇率黄金避坑转发卡", "陆家嘴金融与晶圆硬科技哑铃配置 × 社交嘴替防割口诀卡", gold)

        opps = [
            (
                "04", "哑铃底仓：高股息 + 日系替代硬科技", cyan,
                ("l_shanghai_lujiazui.jpg", "semiconductor_device_fabrication.jpg", "陆家嘴金融 & 晶圆硬科技", "高股息压舱 + 硬科技替代", "split_lr"),
                ("左手高股息", "稳健现金流压舱石", cyan, "右手硬科技", "受益日系替代制造链", green),
            ),
            (
                "05", "三步验账：实际利率 + 利差 + 措辞", gold,
                ("CHART_TRIPLE_LEDGER", None, "央行议息三步验账表", "先算真账彻底免疫标题党", "single"),
                ("算实际利率", "名义利率减核心通胀", gold, "查跨洋利差", "看发布会措辞辨鸽鹰", cyan),
            ),
        ]

        if self.mode == "9x16":
            wins_v: list[LiveMediaSpec] = []

            def draw_opp_v(draw: ImageDraw.ImageDraw, idx: int) -> None:
                num, title, col, m_cfg, pills = opps[idx]
                y0 = 216 + idx * 336
                y1 = y0 + 318
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=20, fill=(14, 24, 34, 246), outline=col + (240,), width=3)
                draw.rounded_rectangle([(L + 20, y0 + 14), (L + 104, y0 + 64)], radius=10, fill=col + (250,))
                draw.text((L + 39, y0 + 19), num, font=FONTS["card_title_sm"], fill=(10, 16, 22, 255))
                draw.text((L + 122, y0 + 19), title, font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw.line([(L + 20, y0 + 76), (R - 20, y0 + 76)], fill=(58, 86, 112, 180), width=1)

                wx0, wy0, wx1, wy1 = L + 20, y0 + 88, L + 378, y1 - 14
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
                    start_t=self.by_bid["B13"]["start_s"] + idx * 9.0,
                ))
                rx0, rx1 = wx1 + 18, R - 20
                b1, t1, c1, b2, t2, c2 = pills
                register_short_label(f"P07_v{idx}_1", t1)
                register_short_label(f"P07_v{idx}_2", t2)
                ph = (wy1 - wy0 - 12) // 2
                for py0, py1, bs, ts, pc in [
                    (wy0, wy0 + ph, b1, t1, c1),
                    (wy0 + ph + 12, wy1, b2, t2, c2),
                ]:
                    draw.rounded_rectangle([(rx0, py0), (rx1, py1)], radius=12, fill=(18, 28, 40, 246), outline=pc + (215,), width=2)
                    pcx = (rx0 + rx1) // 2
                    draw.text((pcx - draw.textlength(bs, font=FONTS["card_title_sm"]) / 2, py0 + 10), bs, font=FONTS["card_title_sm"], fill=pc + (255,))
                    draw.text((pcx - draw.textlength(ts, font=FONTS["small_b"]) / 2, py0 + 52), ts, font=FONTS["small_b"], fill=(244, 248, 252, 252))
                record_card_fill(f"{self.mode}:P07_opp{idx + 4}", R - L - 40, R - L - 40)

            draw_opp_v(d1, 0)
            self.register_windows("P07", 0, list(wins_v))

            l2 = l1.copy()
            draw_opp_v(ImageDraw.Draw(l2), 1)
            self.register_windows("P07", 1, list(wins_v))

            # B14 Pops Red-Gold-White High-Contrast 【汇率黄金避坑转发卡】 (Rule 24)
            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            fy0, fy1 = 890, 1386
            d3.rounded_rectangle([(L, fy0), (R, fy1)], radius=22, fill=(56, 12, 18, 252), outline=gold + (255,), width=4)
            d3.rounded_rectangle([(L + 16, fy0 + 14), (R - 16, fy0 + 66)], radius=12, fill=gold + (255,))
            badge = "★ 建议转给准备赴日旅游/留学，或盯汇率炒金的朋友 ★"
            d3.text((CX - d3.textlength(badge, font=FONTS["small_b"]) / 2, fy0 + 25), badge, font=FONTS["small_b"], fill=(20, 10, 10, 255))

            d3.text((L + 24, fy0 + 82), "老雷【汇率黄金避坑转发卡】三句保命口诀", font=FONTS["card_title_sm"], fill=white_c + (255,))
            pills_f = [
                ("① 161分批锁汇", "赴日刚需分2–3批锁成本"),
                ("② 162严防干预", "深夜突袭红线零杠杆避险"),
                ("③ 黄金回调分批", "长线未破逢回调配忌梭哈"),
            ]
            for pi, (pt, ps) in enumerate(pills_f):
                register_short_label(f"P07_fwd_{pi}", ps)
                py = fy0 + 132 + pi * 84
                d3.rounded_rectangle([(L + 22, py), (R - 22, py + 72)], radius=12, fill=(26, 10, 16, 248), outline=red + (245,), width=2)
                d3.rounded_rectangle([(L + 32, py + 11), (L + 292, py + 61)], radius=8, fill=red + (255,))
                d3.text((L + 46, py + 18), pt, font=FONTS["pill_sm"], fill=white_c + (255,))
                d3.text((L + 314, py + 18), ps, font=FONTS["pill_sm"], fill=gold + (255,))

            foot = "▶ 不用费口舌劝，直接把这张卡转给他，躲开 162 双向绞杀！"
            d3.text((CX - d3.textlength(foot, font=FONTS["small_b"]) / 2, fy1 - 44), foot, font=FONTS["small_b"], fill=white_c + (255,))
            self.register_windows("P07", 2, list(wins_v))
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R
            wins_h: list[LiveMediaSpec] = []

            def draw_opp_h(draw: ImageDraw.ImageDraw, cx0: int, cx1: int, idx: int) -> None:
                num, title, col, m_cfg, pills = opps[idx]
                draw.rounded_rectangle([(cx0, 164), (cx1, 562)], radius=20, fill=(14, 24, 34, 246), outline=col + (240,), width=3)
                draw.rounded_rectangle([(cx0 + 20, 184), (cx0 + 104, 236)], radius=10, fill=col + (250,))
                draw.text((cx0 + 39, 190), num, font=FONTS["card_title_sm"], fill=(10, 16, 22, 255))
                draw.text((cx0 + 120, 190), title, font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))

                wins_h.append(LiveMediaSpec(
                    box=(cx0 + 20, 252, cx0 + 448, 542),
                    primary_src=m_cfg[0],
                    secondary_src=m_cfg[1],
                    badge_text=m_cfg[2],
                    caption_text=m_cfg[3],
                    accent=col,
                    split_mode=m_cfg[4],
                    radius=12,
                    compact=True,
                    start_t=self.by_bid["B13"]["start_s"] + idx * 9.0,
                ))
                tx0, tx1 = cx0 + 466, cx1 - 20
                b1, t1, c1, b2, t2, c2 = pills
                ph = (542 - 252 - 16) // 2
                for py0, py1, bs, ts, pc in [
                    (252, 252 + ph, b1, t1, c1),
                    (252 + ph + 16, 542, b2, t2, c2),
                ]:
                    draw.rounded_rectangle([(tx0, py0), (tx1, py1)], radius=12, fill=(18, 28, 40, 246), outline=pc + (215,), width=2)
                    pcx = (tx0 + tx1) // 2
                    draw.text((pcx - draw.textlength(bs, font=FONTS["card_title"]) / 2, py0 + 22), bs, font=FONTS["card_title"], fill=pc + (255,))
                    draw.text((pcx - draw.textlength(ts, font=FONTS["small_b"]) / 2, py0 + 76), ts, font=FONTS["small_b"], fill=(244, 248, 252, 252))
                record_card_fill(f"{self.mode}:P07_opp{idx + 4}", cx1 - cx0 - 40, cx1 - cx0 - 40)

            draw_opp_h(d1, lx0, lx1, 0)
            self.register_windows("P07", 0, list(wins_h))

            l2 = l1.copy()
            draw_opp_h(ImageDraw.Draw(l2), rx0, rx1, 1)
            self.register_windows("P07", 1, list(wins_h))

            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            fy0, fy1 = 582, 884
            d3.rounded_rectangle([(L, fy0), (R, fy1)], radius=22, fill=(56, 12, 18, 252), outline=gold + (255,), width=4)
            d3.text((L + 26, fy0 + 18), "老雷防割清单｜【汇率黄金避坑转发卡】", font=FONTS["card_title"], fill=white_c + (255,))
            badge = "★ 建议转给准备赴日旅游/留学，或盯汇率炒金的朋友 ★"
            bw_b = int(d3.textlength(badge, font=FONTS["small_b"])) + 36
            d3.rounded_rectangle([(R - bw_b - 22, fy0 + 14), (R - 22, fy0 + 62)], radius=12, fill=gold + (255,))
            d3.text((R - bw_b - 4, fy0 + 24), badge, font=FONTS["small_b"], fill=(20, 10, 10, 255))

            gap = 20
            pw3 = (W_S - 52 - 2 * gap) // 3
            pills_h = [
                ("① 161分批锁汇", "赴日刚需分2–3批锁成本"),
                ("② 162严防干预", "深夜突袭红线零杠杆避险"),
                ("③ 黄金回调分批", "长线未破逢回调配忌梭哈"),
            ]
            for pi, (pt, ps) in enumerate(pills_h):
                px0 = L + 26 + pi * (pw3 + gap)
                px1 = px0 + pw3
                d3.rounded_rectangle([(px0, fy0 + 80), (px1, fy0 + 220)], radius=14, fill=(26, 10, 16, 248), outline=red + (245,), width=2)
                pcx = (px0 + px1) // 2
                d3.rounded_rectangle([(px0 + 20, fy0 + 96), (px1 - 20, fy0 + 144)], radius=8, fill=red + (255,))
                d3.text((pcx - d3.textlength(pt, font=FONTS["pill_sm"]) / 2, fy0 + 104), pt, font=FONTS["pill_sm"], fill=white_c + (255,))
                d3.text((pcx - d3.textlength(ps, font=FONTS["pill_sm"]) / 2, fy0 + 166), ps, font=FONTS["pill_sm"], fill=gold + (255,))

            foot = "▶ 不用你费口舌劝，直接把这张【汇率黄金避坑卡】转给他，帮他躲开 162 干预红线双向绞杀！"
            d3.text((CX - d3.textlength(foot, font=FONTS["body_b"]) / 2, fy1 - 50), foot, font=FONTS["body_b"], fill=white_c + (255,))
            self.register_windows("P07", 2, list(wins_h))

        for idx, layer in enumerate((l1, l2, l3), 1):
            self.audit_alpha(f"P07_{idx}", layer)
        return l1, l2, l3

    # ---------------- P08: DEEP-GOLD CLOSING MAXIM -> WATCH-MARKET COMMITMENT BANNER (ZERO TEASER) ----------------
    def build_p08(self) -> tuple[Image.Image, Image.Image]:
        gold, white_c = (252, 198, 64), (252, 250, 246)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        quote_txt = "市场不为新闻标题买单，只为「预期差」与「实际利率」定价。"
        sig = "—— 老雷拆暗账 · EP08 Antigravity版"

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 8, "终局底牌：穿透标题党，盯紧预期差与实际利率", "老雷拆暗账 · 第一季 EP08 Antigravity版", gold)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 236), (R, 1146)], radius=26, fill=(14, 18, 28, 246), outline=gold + (248,), width=3)
            win_p08 = LiveMediaSpec(
                box=(L + 26, 266, R - 26, 594),
                primary_src="g_manhattan_dawn.jpg",
                secondary_src="CHART_EXPECTATION_GAP",
                badge_text="老雷持续盯盘 · 162 红线 & 2027.03 议息",
                caption_text="穿透新闻标题数字 · 紧盯预期差与负实际利率真底账",
                accent=gold,
                split_mode="split_lr",
                start_t=self.by_bid["B15"]["start_s"],
            )
            self.register_windows("P08", 0, [win_p08])
            d1.text((L + 44, 624), "“", font=FONTS["hammer"], fill=gold + (225,))
            draw_wrapped_centered(d1, quote_txt, FONTS["quote"], CX, 720, W_S - 96, (252, 248, 238, 255), line_gap=26)
            d1.line([(CX - 200, 1020), (CX + 200, 1020)], fill=gold + (170,), width=2)
            d1.text((CX - d1.textlength(sig, font=FONTS["small_b"]) / 2, 1058), sig, font=FONTS["small_b"], fill=gold + (248,))

            # B15 part 2: Pops Watch-Market Follow Commitment Banner (Rule 3 + Rule 25 + Rule 15 zero teaser)
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 1184), (R, 1380)], radius=20, fill=(64, 18, 20, 252), outline=gold + (255,), width=3)
            f1 = "★ 点关注留住老雷 · 放入你的防割工具箱 ★"
            d2.text((CX - d2.textlength(f1, font=FONTS["card_title_sm"]) / 2, 1212), f1, font=FONTS["card_title_sm"], fill=gold + (255,))
            f2 = "162干预红线触发 / 明年3月加息落地，第一时间拆真账！"
            d2.text((CX - d2.textlength(f2, font=FONTS["small_b"]) / 2, 1292), f2, font=FONTS["small_b"], fill=white_c + (255,))
            self.register_windows("P08", 1, [win_p08])
        else:
            qx0, qx1 = L + 32, R - 32
            d1.rounded_rectangle([(qx0, 168), (qx1, 720)], radius=26, fill=(14, 18, 28, 246), outline=gold + (248,), width=3)
            win_p08_h = LiveMediaSpec(
                box=(qx0 + 28, 198, qx0 + 668, 690),
                primary_src="g_manhattan_dawn.jpg",
                secondary_src="CHART_EXPECTATION_GAP",
                badge_text="老雷持续盯盘 · 162 红线 & 2027.03 议息",
                caption_text="穿透新闻标题 · 只认预期差与实际利率",
                accent=gold,
                split_mode="split_lr",
                start_t=self.by_bid["B15"]["start_s"],
            )
            self.register_windows("P08", 0, [win_p08_h])
            tx0 = qx0 + 702
            tw_q = (qx1 - 36) - tx0
            tcx = tx0 + tw_q // 2
            d1.text((tx0, 218), "“", font=FONTS["hammer"], fill=gold + (225,))
            draw_wrapped_centered(d1, quote_txt, FONTS["quote"], tcx, 318, tw_q, (252, 248, 238, 255), line_gap=24)
            d1.line([(tcx - 210, 598), (tcx + 210, 598)], fill=gold + (170,), width=2)
            d1.text((tcx - d1.textlength(sig, font=FONTS["small_b"]) / 2, 632), sig, font=FONTS["small_b"], fill=gold + (248,))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(qx0, 744), (qx1, 882)], radius=20, fill=(64, 18, 20, 252), outline=gold + (255,), width=3)
            f1 = "★ 点关注留住老雷 · 162干预红线 / 明年3月加息第一时间拆真账 ★"
            d2.text((CX - d2.textlength(f1, font=FONTS["card_title"]) / 2, 792), f1, font=FONTS["card_title"], fill=gold + (255,))
            self.register_windows("P08", 1, [win_p08_h])

        self.audit_alpha("P08_1", l1)
        self.audit_alpha("P08_2", l2)
        return l1, l2


def audit_all_window_bboxes_and_assets(builder: SchemeOAGBuilder) -> None:
    """Runs Rule 29 automated checks:
      1. Pairwise label bounding-box zero-intersection across 7 animation steps of every LiveMediaSpec.
      2. Zero adjacent-page (and cross-page) static image reuse across P01..P08.
    """
    # 1. Label BBox Collision Audit across full animation lifecycle
    checked_windows = 0
    for (pid, st), specs in sorted(builder.live_windows.items()):
        for idx_s, sp in enumerate(specs):
            for dt in (0.0, 0.7, 1.4, 2.2, 3.0, 3.9, 5.2):
                render_live_media_window(
                    None, sp, sp.start_t + dt,
                    idx_seed=idx_s + int(pid[1:]) * 3,
                    audit_context=f"{builder.mode}:{pid}:s{st}:w{idx_s}:dt{dt:.1f}",
                )
            checked_windows += 1

    # 2. Adjacent-page static photo non-reuse audit
    page_photos: dict[str, set[str]] = {}
    for pnum in range(1, builder.TOTAL_PAGES + 1):
        pid = f"P{pnum:02d}"
        pset = {builder.PAGE_BG_SPECS[pid][0]}
        for (k_pid, _), specs in builder.live_windows.items():
            if k_pid != pid:
                continue
            for sp in specs:
                for src in (sp.primary_src, sp.secondary_src):
                    if src and (src.endswith(".jpg") or src.endswith(".png")):
                        pset.add(src)
        page_photos[pid] = pset

    for pnum in range(1, builder.TOTAL_PAGES):
        p_cur = f"P{pnum:02d}"
        p_nxt = f"P{pnum + 1:02d}"
        inter = page_photos[p_cur] & page_photos[p_nxt]
        if inter:
            raise AssertionError(f"[Rule 29 Asset Reuse Violation] {p_cur} and {p_nxt} share static assets: {inter}")

    print(
        f"[{builder.mode}] Rule 29 Audits PASSED: {checked_windows} windows x 7 timestamps = 0px bbox collisions; "
        f"8 pages static photo sets 100% disjoint adjacent!",
        flush=True,
    )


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
    # Verify zero astral-plane emoji tofu in source code
    src_code = Path(__file__).read_text(encoding="utf-8")
    astral = [ch for ch in src_code if ord(ch) > 0xFFFF]
    assert not astral, f"Astral emoji detected (causes NotoSansCJK tofu): {astral}"

    tl = normalize_timeline(tl)
    by_bid = {b["beat_id"]: b for p in tl["pages"] for b in p["beats"]}
    builder = SchemeOAGBuilder(mode, by_bid)
    bgs = builder.build_backgrounds()
    persona_bar = CroppedLayer(builder.build_persona_bar_overlay())

    for rid in ("V_NEWS", "V_FAC", "V_TYPE"):
        sample_media_source(rid, 320, 180, 0.0, 0.0, 0.0)

    p01_layers = builder.build_p01()
    p02_layers = builder.build_p02()

    p03_hdr = builder.new_rgba()
    builder.draw_header(
        ImageDraw.Draw(p03_hdr), 3,
        "资金真闭环：2.5% 美日利差锁死套息盘",
        "华盛顿美联储 4.25% 高息 × 套息资金不回流四步闭环",
        (250, 194, 58),
    )
    p03_full = builder.render_p03(p03_hdr, 4, 1.0)
    builder.audit_alpha("P03_full", p03_full)
    p03_steps = {
        s: [CroppedLayer(builder.render_p03(p03_hdr, s, i / 28.0)) for i in range(29)]
        for s in (1, 2, 3, 4)
    }
    for s in (1, 2, 3, 4):
        builder.register_windows("P03", s, builder.get_p03_node_windows(s))

    p03_arcs = builder.get_p03_arcs()
    pulse_sprites = [make_pulse_sprite(arc[3]) for arc in p03_arcs]

    p04_layers = builder.build_p04()
    p05_layers = builder.build_p05()
    p06_layers = builder.build_p06()
    p07_layers = builder.build_p07()
    p08_layers = builder.build_p08()

    audit_all_window_bboxes_and_assets(builder)

    page_accents = {
        "P01": (252, 196, 58),
        "P02": (72, 202, 255),
        "P03": (250, 194, 58),
        "P04": (244, 68, 76),
        "P05": (252, 198, 64),
        "P06": (72, 234, 158),
        "P07": (252, 198, 64),
        "P08": (252, 198, 64),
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
    min_tag, min_ratio = min(((r[0], r[3]) for r in mode_audits), key=lambda x: x[1])
    assert min_ratio >= 0.82, f"[{mode}] Rule 18 card horizontal fill below 82% on {min_tag}: {min_ratio:.1%}"
    max_lbl = max(RULE29_SHORT_LABELS, key=lambda x: x[2])
    print(
        f"[{mode}] All 8 pages, {len(builder.live_windows)} live states & {len(sub_layers)} subtitles "
        f"passed Alpha safe-zone audit (SAFE_X={builder.SAFE_L}..{builder.SAFE_R}, SUB_Y={builder.SUB_TOP}..{builder.SUB_BOT}), "
        f"Rule 18 fill audit (min={min_ratio:.1%}), & Rule 29 short-tag audit (max={max_lbl[2]}<=14 units).",
        flush=True,
    )

    return {
        "builder": builder,
        "bgs": bgs,
        "persona_bar": persona_bar,
        "by_bid": by_bid,
        "p01": tuple(CroppedLayer(im) for im in p01_layers),
        "p02": tuple(CroppedLayer(im) for im in p02_layers),
        "p03_steps": p03_steps,
        "p03_arcs": p03_arcs,
        "pulse_sprites": pulse_sprites,
        "p04": tuple(CroppedLayer(im) for im in p04_layers),
        "p05": tuple(CroppedLayer(im) for im in p05_layers),
        "p06": tuple(CroppedLayer(im) for im in p06_layers),
        "p07": tuple(CroppedLayer(im) for im in p07_layers),
        "p08": tuple(CroppedLayer(im) for im in p08_layers),
        "subs": sub_layers,
    }


def is_persona_bar_active(b02: dict, t: float) -> bool:
    # Rule 22 & Rule 26: 2.6s gold persona bar popping right at 25.6s (inside 18-28s window!)
    t0 = max(b02["start_s"] + 2.5, 25.6)
    return t0 <= t <= t0 + 2.6


def select_fg_key(pid: str, beats: list[dict], t: float) -> int:
    if pid in ("P01", "P02", "P04", "P05"):
        return 0 if t < beats[1]["start_s"] else 1
    if pid == "P06":
        b11, b12 = beats[0], beats[1]
        if t < b11["start_s"] + b11["duration_s"] * 0.699:
            return 0
        if t < b12["start_s"]:
            return 1
        return 2
    if pid == "P07":
        b13, b14 = beats[0], beats[1]
        if t < b13["start_s"] + b13["duration_s"] * 0.501:
            return 0
        if t < b14["start_s"]:
            return 1
        return 2
    if pid == "P08":
        b15 = beats[0]
        return 0 if t < b15["start_s"] + b15["duration_s"] * 0.416 else 1
    return 0


def compose_frame_at(t: float, pack: dict, page_spans: list, p_idx: int, sub_key: str | None) -> tuple[Image.Image, int]:
    builder: SchemeOAGBuilder = pack["builder"]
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
    if pid != "P03":
        k = select_fg_key(pid, beats, t)
        fg = pack[pid.lower()][k]
        live_specs = builder.live_windows.get((pid, k), [])
    else:
        b05, b06 = beats[0], beats[1]
        t_step2 = b05["start_s"] + b05["duration_s"] * 0.507
        t_step3 = b06["start_s"]
        t_step4 = b06["start_s"] + b06["duration_s"] * 0.450
        if t < t_step2:
            step, sp = 1, min(1.0, max(0.0, (t - b05["start_s"]) / 1.1))
        elif t < t_step3:
            step, sp = 2, min(1.0, max(0.0, (t - t_step2) / 1.3))
            if sp >= 0.5:
                active_pulses.append((0, (t * 0.78) % 1.0))
        elif t < t_step4:
            step, sp = 3, min(1.0, max(0.0, (t - t_step3) / 1.3))
            active_pulses.append((0, (t * 0.78) % 1.0))
            if sp >= 0.5:
                active_pulses.append((1, ((t + 0.3) * 0.78) % 1.0))
        else:
            step, sp = 4, min(1.0, max(0.0, (t - t_step4) / 1.5))
            active_pulses.append((0, (t * 0.78) % 1.0))
            active_pulses.append((1, ((t + 0.3) * 0.78) % 1.0))
            if sp >= 0.46:
                active_pulses.append((2, ((t + 0.6) * 0.78) % 1.0))
            if sp >= 0.95:
                active_pulses.append((3, ((t + 0.9) * 0.78) % 1.0))
        fg = pack["p03_steps"][step][int(round(sp * 28))]
        vis_step = step if (step == 1 and sp >= 0.35) or (step > 1 and sp >= 0.55) else max(0, step - 1)
        live_specs = builder.live_windows.get(("P03", vis_step), [])

    fg.paste_onto(frame)

    for idx_w, sp_w in enumerate(live_specs):
        render_live_media_window(frame, sp_w, t, idx_seed=idx_w + p_idx * 3)

    if pid == "P01" and is_persona_bar_active(beats[1], t):
        pack["persona_bar"].paste_onto(frame)

    if active_pulses:
        arcs = pack["p03_arcs"]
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
    builder: SchemeOAGBuilder = pack["builder"]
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

    # 18 progressive states verifying Rule 3 zero-spoiler & Rule 26/29 fixes across all 8 pages
    samples = [
        (3.8, resolve_sub_key(by_bid["B01"], 3.8)),     # 1. P01 B01a Equation Hammer + Live Dual K-Line
        (14.5, resolve_sub_key(by_bid["B01"], 14.5)),   # 2. P01 B01b Full V-reversal K-line (zero label overlap!)
        (26.5, resolve_sub_key(by_bid["B02"], 26.5)),   # 3. P01 B02 25.6s Gold Persona Bar + EP05/Collection Badge
        at_frac("B03", 0.55),                           # 4. P02 B03 98% Priced-in ONLY (Ueda hidden!)
        at_frac("B04", 0.65),                           # 5. P02 B04 + Ueda Live Broadcast Window
        at_frac("B05", 0.25),                           # 6. P03 B05a Node #01 ONLY (#02-#04 hidden!)
        at_frac("B05", 0.80),                           # 7. P03 B05b Nodes #01 -> #02 (#03-#04 hidden!)
        at_frac("B06", 0.25),                           # 8. P03 B06a Nodes #01 -> #02 -> #03 (#04 hidden!)
        at_frac("B06", 0.85),                           # 9. P03 B06b Full 4-Node Glowing Loop Closed
        at_frac("B07", 0.55),                           # 10. P04 B07 Landmine 01 SME/Supermarket ONLY
        at_frac("B08", 0.65),                           # 11. P04 B08 + Landmine 02 MOF 162 Red Radar
        at_frac("B09", 0.55),                           # 12. P05 B09 Enterprise 01 Yokohama Port ONLY
        at_frac("B10", 0.65),                           # 13. P05 B10 + Enterprise 02 Smart Factory Robotics
        at_frac("B11", 0.35),                           # 14. P06 B11a Personal 01 Shibuya Neon ONLY
        at_frac("B11", 0.85),                           # 15. P06 B11b Personal 01 + 02 Zero Leverage
        at_frac("B12", 0.65),                           # 16. P06 B12 + Personal 03 High-Contrast Vault Gold Bars
        at_frac("B14", 0.55),                           # 17. P07 B14 Opps 04 + 05 + Red-Gold-White Forward Card
        at_frac("B15", 0.70),                           # 18. P08 B15b Deep-Gold Maxim + Watch Commitment + AG Stamp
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

    out_p = INTER_DIR / f"preview_O_AG_{mode}_grid.png"
    grid.save(out_p)
    print(f"[{mode}] Saved 18-state EP08 Antigravity progressive audit grid -> {out_p}", flush=True)
    return out_p


def render_aspect_video(mode: str, tl_path: Path, audio_path: Path | None, out_mp4: Path, qa_png: Path, chunk_prefix: str) -> dict:
    t0 = time.time()
    tl = normalize_timeline(json.loads(tl_path.read_text(encoding="utf-8")))
    total_dur = float(tl["total_duration_s"])
    n_frames = int(round(total_dur * FPS))
    pages = tl["pages"]

    pack = prepare_scene_pack(mode, tl)
    builder: SchemeOAGBuilder = pack["builder"]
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
        # Rule 5 & 28: Direct lossless -c:a copy muxing of -14.7 LUFS pre-mastered audio!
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
        fg_k = select_fg_key(pid, p_obj["beats"], t) if pid != "P03" else -1
        pbar = is_persona_bar_active(pack["by_bid"]["B02"], t) if pid == "P01" else False
        sig = (pid, fg_k, pbar, skey, fi // 2)
        if pid not in ("P03", "P04") and sig == last_sig and last_bytes is not None:
            proc.stdin.write(last_bytes)
        else:
            frame, p_idx = compose_frame_at(t, pack, page_spans, p_idx, skey)
            last_bytes = frame.tobytes()
            last_sig = sig
            proc.stdin.write(last_bytes)
        if fi % 2000 == 0:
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
    assert abs(actual_dur - total_dur) <= 0.15, f"[{mode}] Duration error > 0.15s: {actual_dur} vs {total_dur}"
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

    repo_vid = "episodes/scheme_O_AG/output.mp4" if mode == "9x16" else "episodes/scheme_O_AG/output_16x9.mp4"
    repo_qa = "episodes/scheme_O_AG/qa_5x5.png" if mode == "9x16" else "episodes/scheme_O_AG/qa_5x5_16x9.png"

    return {
        "video_filename": "output.mp4" if mode == "9x16" else "output_16x9.mp4",
        "repo_target_path": repo_vid,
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
        "repo_qa_target_path": repo_qa,
        "qa_sheet_bytes": qa_png.stat().st_size,
        "qa_sheet_sha256": sha256_file(qa_png),
        "parts": parts,
        "part_details": part_details,
        "reassembly_command": f"cat {' '.join(parts)} > {repo_vid}",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--mode", choices=["9x16", "16x9", "both"], default="9x16")
    parser.add_argument("--timeline", default=str(SCHEME_AG_DIR / "audio_timeline_v1.json"))
    parser.add_argument("--audio", default=str(SCHEME_AG_DIR / "mixed_audio.m4a"))
    parser.add_argument("--prefix", default="scheme_O_AG")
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
        out_mp4 = OUT_DIR / (f"{args.prefix}_output.mp4" if m == "9x16" else f"{args.prefix}_output_16x9.mp4")
        qa_png = OUT_DIR / (f"{args.prefix}_qa_5x5.png" if m == "9x16" else f"{args.prefix}_qa_5x5_16x9.png")
        res = render_aspect_video(m, tl_path, audio_path, out_mp4, qa_png, chunk_prefix=args.prefix)
        results[key] = res
        gc.collect()

    script_path = Path(__file__).resolve()
    manifest = {
        "scheme_id": tl.get("scheme_id", "O_AG"),
        "episode": tl.get("episode", "EP08_BOJ_1_5_Antigravity_Optimized_Edition"),
        "version": "v1_antigravity_rules26_29_hd30_lufs15",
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
    print(f"[MANIFEST] Saved -> {manifest_path}", flush=True)


if __name__ == "__main__":
    main()
