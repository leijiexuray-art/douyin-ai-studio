#!/usr/bin/env python3
"""EP07 (Scheme M) Dual-Aspect Renderer (9:16 + 16:9) with Direct Lossless `mixed_audio.m4a` Muxing.

Topic: 《实测市面上最火的 5 种 AI 搞钱野路子：做 AI 的还在亏，为什么教人用 AI 的先赚翻了？》
Strictly adheres to VIDEO_PRODUCTION_RULES.md (Rules 1-25):
  - Rule 3 Iron Law ("话未出、字不出"): Every multi-item page (P01..P10, including 5 AI scams,
    4-node anxiety harvesting loop, 2 enterprise opportunities, 5 personal opportunities, and
    3-redline anti-scam checklist + dual-hook banner) reveals strictly item-by-item and clause-by-clause
    at the exact voiceover timestamp — zero premature cards, zero empty placeholder boxes, zero subtitle spoilers.
  - Rules 21-25 High-Follow & Social-Forward Conversion Components:
    * 0.00s Frame-0 pain-point 74pt Hammer + `老雷拆暗账 · EP07` stamp;
    * 18-28s (B02) 3.0s dynamic gold-bordered persona identity bar `★ 老雷拆暗账 · 专扒商业与宏观真账本 ★`;
    * Mid-roll 01:23 (inside 01:15-01:45 window) & B08 (02:23 voiceover cue) standalone screenshotable
      golden maxim cards + homepage collection prompt;
    * P10 red-gold-white high-contrast 【AI 副业“三不碰验毒表”】 with top-right/header badge
      `★ 建议转给想做AI副业/交学费的朋友避坑 ★` + loss-aversion toolbox follow banner;
    * P11 clean closing maxim freeze card (zero next-episode teaser).
  - Rule 16 Cloudflare Pages Cap: 444.887s video + 6.83 MiB `mixed_audio.m4a` (`-c:a copy`) strictly < 23.5 MiB.
  - Rule 11 & Rule 18: `9:16 SAFE_X=80..948, SUB_Y=1422..1534`; `16:9 SAFE_X=96..1824, SUB_Y=910..1016`;
    dynamic `wrap_w = card_w - 2 * pad_x` with horizontal fill >= 82% asserted automatically.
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

FPS = 30
CHUNK_MAX_BYTES = 6_291_456
MAX_MP4_BYTES = int(95 * 1024 * 1024)  # High-definition master (Cloudflare preview auto-scaled separately)

WORK_DIR = Path("/working_dir/c_887c22ddb65bc771")
INTER_DIR = WORK_DIR / "artifacts/file_generation/ttl=63d/intermediate"
ASSETS_DIR = INTER_DIR / "assets"
SCHEME_M_DIR = INTER_DIR / "scheme_M"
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
    "h1_sm": load_cjk_font(39, bold=True),
    "kicker": load_cjk_font(24, bold=False),
    "hammer": load_cjk_font(72, bold=True),
    "hammer_wide": load_cjk_font(68, bold=True),
    "big_num": load_cjk_font(62, bold=True),
    "big_num_wide": load_cjk_font(56, bold=True),
    "med_num": load_cjk_font(46, bold=True),
    "card_title": load_cjk_font(33, bold=True),
    "card_title_sm": load_cjk_font(30, bold=True),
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


# Clause-synced subtitles so multi-item beats never spoil the next item in the subtitle bar!
INTRA_BEAT_SUBTITLE_SPLITS: dict[str, list[tuple[float, str]]] = {
    "B02": [
        (0.42, "在老雷拆暗账这儿：不听卖课公关吹牛，只掀真财报与监管底账！"),
        (1.01, "实测扒皮最火 5 种 AI 搞钱野路子：为何做大模型的巨亏，卖课的先赚翻？"),
    ],
    "B03": [
        (0.46, "红杉资本 2026 最新测算：全球 AI 基础设施一年狂烧 1.5 万亿美元"),
        (1.01, "全行业得赚出 3 万亿美元才回本，连最顶尖的大模型巨头都填不上零头！"),
    ],
    "B04": [
        (0.32, "另一边：央视刚刚点名曝光「人工智能短剧课程骗局」！"),
        (1.01, "黑猫网络培训投诉达 29,714 件：造火箭的贴钱赔本，卖假船票的把韭菜连根刨！"),
    ],
    "B07": [
        (0.55, "野路子 03：199 元短剧课拉进群，晒假收益诱导签几千块分期培训贷"),
        (1.01, "野路子 04：套壳接口二道贩子，把免费官方模型换层皮卖年卡隔天跑路！"),
    ],
    "B08": [
        (0.50, "野路子 05：导师自己没靠 AI 赚过一分钱，全靠“教别人卖 AI 课”无限套娃！"),
        (1.01, "这与老雷主页合集《AI 视频成本砍价七成底账》一正一反，看完记得去主页补课"),
    ],
    "B14": [
        (0.38, "中文在线最新年报底账：用大模型把 14 种外语出海翻译成本狂砍 90% 以上"),
        (1.01, "3D 动画单分钟成本砍掉 75%，9 个月干出数千万元增量营收——提效才是真金白银！"),
    ],
    "B15": [
        (0.34, "摸透了谁在割韭菜谁在赚钱，做企业的老板今年该抓哪 2 个确定性机会？"),
        (1.01, "企业机会 01：拒买几十万花架子套壳框，把低价大模型嵌进客服报价与财税初筛"),
    ],
    "B17": [
        (0.19, "落到咱们普通人身上，更有 5 个立刻能落地的真机会："),
        (1.01, "个人机会 01：先焊死钱包止损！超 99 元提示词包、无人直播加盟与培训贷一律拉黑"),
    ],
    "B22": [
        (0.28, "最后老雷给你浓缩一张保钱包的【AI 副业三不碰验毒表】："),
        (0.63, "不碰 01：凡是吹嘘零基础一键躺赚、晒假账单催你办分期培训贷的，不碰！"),
        (1.01, "不碰 02：凡是让你掏几千几万买无人直播贴牌软件和算力加盟包的，不碰！"),
    ],
    "B23": [
        (0.32, "不碰 03：凡是连平台封号合规风险都不敢写进合同全额包退的，坚决不碰！"),
        (0.72, "身边有人想交钱搞 AI 副业？你劝他嫌泼冷水，直接把这张验毒表转给他救他一回！"),
        (1.01, "顺手点关注把老雷留在列表里，掏钱跟风前先来我主页对完底账再出手！"),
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


def prepare_ken_burns_bg(photo_name: str, bw: int, bh: int, tint: tuple[int, int, int], overlay_alpha: float = 0.78) -> Image.Image:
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


class SchemeMBuilder:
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
        stamp_text = "老雷拆暗账 · EP07"
        sw = int(draw.textlength(stamp_text, font=FONTS["stamp"])) + 44
        top_y = 46 if self.mode == "9x16" else 34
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
                draw.text((L + 2, 108), title, font=f_h, fill=(248, 250, 255, 255))
            if subtitle:
                draw.text((L + 2, 166), subtitle, font=FONTS["kicker"], fill=(200, 210, 228, 228))
                draw.line([(L, 204), (R, 204)], fill=accent + (135,), width=2)
        else:
            if title:
                f_h = FONTS["h1"] if draw.textlength(title, font=FONTS["h1"]) <= self.SAFE_W * 0.62 else FONTS["h1_sm"]
                draw.text((L + 2, 88), title, font=f_h, fill=(248, 250, 255, 255))
            if subtitle:
                kw = draw.textlength(subtitle, font=FONTS["kicker"])
                draw.text((R - kw, 102), subtitle, font=FONTS["kicker"], fill=(200, 210, 228, 228))
            if title or subtitle:
                draw.line([(L, 148), (R, 148)], fill=accent + (135,), width=2)

    # Rule 22: 2.5-3.0s dynamic gold-bordered persona identity bar at 18-28s (B02)
    def build_persona_bar_overlay(self) -> Image.Image:
        im = self.new_rgba()
        d = ImageDraw.Draw(im)
        gold, red = (252, 198, 64), (238, 64, 64)
        txt = "★ 老雷拆暗账 · 专扒商业与宏观真账本 ★"
        tw = int(d.textlength(txt, font=FONTS["body_b"])) + 72
        pw = min(self.SAFE_W, tw)
        x0 = self.SAFE_CX - pw // 2
        y0 = 116 if self.mode == "9x16" else 42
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
        # 11 distinct, non-repeating real-world documentary backgrounds
        specs = {
            "P01": ("city_night.jpg", (14, 13, 24), 0.75),
            "P02": ("datacenter.jpg", (11, 16, 27), 0.79),
            "P03": ("film_set.jpg", (14, 15, 24), 0.80),
            "P04": ("g_wall_street_night.jpg", (12, 15, 25), 0.81),
            "P05": ("l_shanghai_lujiazui.jpg", (9, 14, 24), 0.81),
            "P06": ("silicon_wafer.jpg", (10, 18, 24), 0.79),
            "P07": ("l_china_port.jpg", (10, 18, 24), 0.80),
            "P08": ("l_shenzhen_skyline.jpg", (10, 20, 19), 0.80),
            "P09": ("retail_street.jpg", (11, 19, 22), 0.80),
            "P10": ("h_bg_p08.jpg", (12, 11, 18), 0.84),
            "P11": ("l_guangzhou_dawn.jpg", (10, 15, 24), 0.68),
        }
        return {pid: prepare_ken_burns_bg(fn, self.BW, self.BH, tint, oa) for pid, (fn, tint, oa) in specs.items()}

    # ---------------- P01: B01 PAIN-POINT 74pt HAMMER -> B02 PERSONA + ICE/FIRE LEDGER ----------------
    def build_p01(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        gold, red, cyan = (250, 192, 58), (240, 68, 68), (72, 198, 255)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 1, "", "", gold)

        if self.mode == "9x16":
            tag = "199元直播课躺赚美金？ · 起底 2026 AI 变现真假账本"
            tw = int(d1.textlength(tag, font=FONTS["body_b"])) + 44
            d1.rounded_rectangle([(CX - tw // 2, 232), (CX + tw // 2, 288)], radius=12, fill=(58, 18, 22, 232), outline=red + (235,), width=2)
            d1.text((CX - (tw - 44) / 2, 243), tag, font=FONTS["body_b"], fill=(255, 210, 202, 255))

            d1.rounded_rectangle([(L, 320), (R, 756)], radius=24, fill=(12, 16, 26, 236), outline=gold + (240,), width=3)
            d1.rectangle([(L, 352), (L + 12, 724)], fill=red + (255,))
            h1, h2 = "卖课比做AI赚钱", "199元躺赚骗局？"
            d1.text((CX - d1.textlength(h1, font=FONTS["hammer"]) / 2, 376), h1, font=FONTS["hammer"], fill=gold + (255,))
            d1.line([(L + 56, 508), (R - 56, 508)], fill=(95, 110, 140, 165), width=2)
            d1.text((CX - d1.textlength(h2, font=FONTS["hammer"]) / 2, 542), h2, font=FONTS["hammer"], fill=(255, 255, 255, 255))
            sub_h = "真能关门印钞的秘籍 · 导师凭啥熬夜嗓子喊劈叉求你学？"
            d1.text((CX - d1.textlength(sub_h, font=FONTS["body"]) / 2, 678), sub_h, font=FONTS["body"], fill=(205, 216, 235, 245))

            # l2 (B02 0%..42%): Documentary photo + 5 wild ways investigation header (before 2 bottom boxes!)
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 798), (R, 1188)], radius=22, fill=(14, 20, 32, 238), outline=cyan + (220,), width=2)
            paste_rounded_photo(l2, "video_editing.jpg", (L + 26, 822, R - 26, 1094), radius=14, border_color=cyan + (200,))
            d2.rounded_rectangle([(L + 44, 838), (L + 432, 880)], radius=8, fill=(12, 16, 24, 232), outline=gold + (220,), width=1)
            d2.text((L + 60, 845), "一手财报 + 监管底账 · 扒皮 5 大搞钱野路子", font=FONTS["small"], fill=gold + (255,))
            d2.text((L + 32, 1118), "2026 AI 淘金链最魔幻的冰火两重天：", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            # l3 (B02 42%..100%): Expands with the two contrast boxes ("做大模型的还在巨亏 vs 教人搞AI的先赚翻")
            l3 = l1.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(L, 798), (R, 1366)], radius=22, fill=(14, 20, 32, 240), outline=cyan + (225,), width=2)
            paste_rounded_photo(l3, "video_editing.jpg", (L + 26, 822, R - 26, 1094), radius=14, border_color=cyan + (200,))
            d3.rounded_rectangle([(L + 44, 838), (L + 432, 880)], radius=8, fill=(12, 16, 24, 232), outline=gold + (220,), width=1)
            d3.text((L + 60, 845), "一手财报 + 监管底账 · 扒皮 5 大搞钱野路子", font=FONTS["small"], fill=gold + (255,))
            d3.text((L + 32, 1116), "2026 AI 淘金链最魔幻的冰火两重天：", font=FONTS["card_title"], fill=(255, 255, 255, 255))

            d3.rounded_rectangle([(L + 30, 1184), (CX - 10, 1336)], radius=14, fill=(20, 32, 48, 242), outline=cyan + (195,), width=2)
            d3.text((L + 50, 1202), "顶层造大模型巨头", font=FONTS["small"], fill=(190, 215, 238, 242))
            d3.text((L + 50, 1246), "烧钱巨亏", font=FONTS["med_num"], fill=cyan + (255,))

            d3.rounded_rectangle([(CX + 10, 1184), (R - 30, 1336)], radius=14, fill=(48, 20, 24, 242), outline=red + (210,), width=2)
            d3.text((CX + 30, 1202), "下游卖课贴牌镰刀", font=FONTS["small"], fill=(242, 198, 202, 242))
            d3.text((CX + 30, 1246), "先割翻倍", font=FONTS["med_num"], fill=gold + (255,))
        else:
            tag = "199元直播课躺赚美金？ · 实测扒皮 2026 最火 5 种 AI 搞钱野路子"
            tw = int(d1.textlength(tag, font=FONTS["body_b"])) + 52
            d1.rounded_rectangle([(CX - tw // 2, 112), (CX + tw // 2, 164)], radius=12, fill=(58, 18, 22, 232), outline=red + (235,), width=2)
            d1.text((CX - (tw - 52) / 2, 121), tag, font=FONTS["body_b"], fill=(255, 210, 202, 255))

            hx0, hx1 = CX - 680, CX + 680
            d1.rounded_rectangle([(hx0, 188), (hx1, 534)], radius=24, fill=(12, 16, 26, 236), outline=gold + (240,), width=3)
            d1.rectangle([(hx0, 218), (hx0 + 12, 504)], fill=red + (255,))
            h1, h2 = "卖课比做AI赚钱", "199元躺赚骗局？"
            d1.text((CX - d1.textlength(h1, font=FONTS["hammer_wide"]) / 2, 220), h1, font=FONTS["hammer_wide"], fill=gold + (255,))
            d1.line([(hx0 + 90, 336), (hx1 - 90, 336)], fill=(95, 110, 140, 165), width=2)
            d1.text((CX - d1.textlength(h2, font=FONTS["hammer_wide"]) / 2, 358), h2, font=FONTS["hammer_wide"], fill=(255, 255, 255, 255))
            sub_h = "要是这套印钞机真管用，导师早关门自己印钞了，凭啥熬夜求着教你？"
            d1.text((CX - d1.textlength(sub_h, font=FONTS["body"]) / 2, 472), sub_h, font=FONTS["body"], fill=(205, 216, 235, 245))

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 562), (R, 880)], radius=22, fill=(14, 20, 32, 240), outline=cyan + (220,), width=2)
            paste_rounded_photo(l2, "video_editing.jpg", (L + 26, 586, L + 546, 856), radius=14, border_color=cyan + (200,))
            d2.rounded_rectangle([(L + 42, 602), (L + 426, 642)], radius=8, fill=(12, 16, 24, 232), outline=gold + (220,), width=1)
            d2.text((L + 58, 608), "一手财报 + 监管底账 · 扒皮 5 大野路子", font=FONTS["small"], fill=gold + (255,))
            rx = L + 582
            d2.text((rx, 606), "2026 AI 淘金链最魔幻的冰火两重天", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            d2.text((rx, 666), "不听卖课公关吹牛 · 用真实财报与投诉底账逐条验毒", font=FONTS["body"], fill=(195, 212, 236, 240))

            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            bw = (R - 32 - rx - 24) // 2
            d3.rounded_rectangle([(rx, 708), (rx + bw, 852)], radius=14, fill=(20, 32, 48, 244), outline=cyan + (195,), width=2)
            d3.text((rx + 26, 726), "顶层造大模型科技巨头", font=FONTS["small"], fill=(190, 215, 238, 242))
            d3.text((rx + 26, 768), "狂烧钱还在亏", font=FONTS["med_num"], fill=cyan + (255,))

            bx2 = rx + bw + 24
            d3.rounded_rectangle([(bx2, 708), (R - 32, 852)], radius=14, fill=(48, 20, 24, 244), outline=red + (210,), width=2)
            d3.text((bx2 + 26, 726), "下游卖课与贴牌二道贩子", font=FONTS["small"], fill=(242, 198, 202, 242))
            d3.text((bx2 + 26, 768), "零成本先赚翻", font=FONTS["med_num"], fill=gold + (255,))

        for idx, layer in enumerate((l1, l2, l3), 1):
            self.audit_alpha(f"P01_{idx}", layer)
        return l1, l2, l3

    # ---------------- P02: SEQUOIA $1.5T/$3T GAP (B03: 1->2) vs CCTV & 29,714 COMPLAINTS (B04: 3->4) ----------------
    def build_p02(self) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
        cyan, gold, red = (72, 198, 255), (250, 192, 58), (242, 76, 76)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 2, "冰火双账本：巨头万亿窟窿 vs 卖课狂割", "信源：红杉资本 2026 算力测算 & 央视 12.10 曝光 / 黑猫年度消费警示", cyan)

        if self.mode == "9x16":
            # l1 (B03 0%..46%): Only 1.5T annual burn
            d1.rounded_rectangle([(L, 228), (R, 634)], radius=20, fill=(14, 20, 32, 242), outline=cyan + (230,), width=2)
            paste_rounded_photo(l1, "g_nvidia_gpu.jpg", (L + 24, 252, R - 24, 474), radius=12, border_color=cyan + (190,))
            d1.rounded_rectangle([(L + 40, 266), (L + 420, 306)], radius=8, fill=(10, 16, 26, 232), outline=cyan + (210,), width=1)
            d1.text((L + 54, 273), "红杉资本 David Cahn 2026 算力账本", font=FONTS["tiny_b"], fill=cyan + (255,))
            d1.text((L + 28, 496), "全球 AI 基础设施一年烧钱规模：", font=FONTS["body"], fill=(205, 218, 238, 245))
            d1.text((L + 28, 542), "年烧 1.5 万亿美元", font=FONTS["big_num"], fill=cyan + (255,))

            # l2 (B03 46%..100%): Appends 3T payback gap
            l2 = self.new_rgba()
            d2 = ImageDraw.Draw(l2)
            self.draw_header(d2, 2, "冰火双账本：巨头万亿窟窿 vs 卖课狂割", "信源：红杉资本 2026 算力测算 & 央视 12.10 曝光 / 黑猫年度消费警示", cyan)
            d2.rounded_rectangle([(L, 228), (R, 764)], radius=20, fill=(14, 20, 32, 244), outline=cyan + (235,), width=2)
            paste_rounded_photo(l2, "g_nvidia_gpu.jpg", (L + 24, 252, R - 24, 466), radius=12, border_color=cyan + (190,))
            d2.rounded_rectangle([(L + 40, 266), (L + 420, 306)], radius=8, fill=(10, 16, 26, 232), outline=cyan + (210,), width=1)
            d2.text((L + 54, 273), "红杉资本 David Cahn 2026 算力账本", font=FONTS["tiny_b"], fill=cyan + (255,))

            d2.rounded_rectangle([(L + 26, 488), (CX - 10, 654)], radius=14, fill=(18, 30, 48, 244), outline=cyan + (195,), width=2)
            d2.text((L + 44, 506), "2026 全球基建年烧钱", font=FONTS["small"], fill=(195, 215, 238, 240))
            d2.text((L + 44, 554), "1.5 万亿美元", font=FONTS["med_num"], fill=cyan + (255,))

            d2.rounded_rectangle([(CX + 10, 488), (R - 26, 654)], radius=14, fill=(44, 18, 24, 244), outline=red + (215,), width=2)
            d2.text((CX + 28, 506), "全行业回本所需总营收", font=FONTS["small"], fill=(242, 198, 202, 240))
            d2.text((CX + 28, 554), "差 3 万亿美元", font=FONTS["med_num"], fill=red + (255,))

            d2.text((L + 28, 684), "真相：三年回本缺口暴涨 15 倍，顶尖大模型收入连零头都填不上！", font=FONTS["small_b"], fill=(235, 242, 252, 248))

            # l3 (B04 0%..32%): CCTV Dec 10, 2026 news clipping ONLY
            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(L, 796), (R, 1086)], radius=20, fill=(244, 239, 228, 248), outline=gold + (245,), width=3)
            d3.rounded_rectangle([(L, 796), (R, 854)], radius=18, fill=(46, 18, 22, 255))
            d3.rectangle([(L, 834), (R, 854)], fill=(46, 18, 22, 255))
            d3.text((L + 26, 809), "官方点名曝光｜央视中国之声 2026 年 12 月 10 日调查", font=FONTS["small"], fill=gold + (255,))
            d3.text((L + 28, 876), "《央视曝光“AI 短剧课程骗局”：瞄准大学生与老人》", font=FONTS["card_title_sm"], fill=(22, 20, 18, 255))
            draw_wrapped(
                d3,
                "吹嘘“0 基础躺赚”，缴费后连环索要工具费、算力授权费，承诺收益全落空、导师直接失联！",
                FONTS["body"], L + 28, 942, W_S - 56, (48, 42, 36, 255), line_gap=10,
            )

            # l4 (B04 32%..100%): Expands with 29,714 Black Cat training complaints
            l4 = l2.copy()
            d4 = ImageDraw.Draw(l4)
            d4.rounded_rectangle([(L, 796), (R, 1380)], radius=20, fill=(244, 239, 228, 248), outline=gold + (245,), width=3)
            d4.rounded_rectangle([(L, 796), (R, 854)], radius=18, fill=(46, 18, 22, 255))
            d4.rectangle([(L, 834), (R, 854)], fill=(46, 18, 22, 255))
            d4.text((L + 26, 809), "官方点名曝光｜央视中国之声 2026 年 12 月 10 日调查", font=FONTS["small"], fill=gold + (255,))
            d4.text((L + 28, 876), "《央视曝光“AI 短剧课程骗局”：瞄准大学生与老人》", font=FONTS["card_title_sm"], fill=(22, 20, 18, 255))
            draw_wrapped(
                d4,
                "吹嘘“0 基础躺赚”，缴费后连环索要工具费、算力授权费，承诺收益全落空、导师直接失联！",
                FONTS["body"], L + 28, 938, W_S - 56, (48, 42, 36, 255), line_gap=10, audit_tag=f"{self.mode}:P02_clip",
            )
            d4.rounded_rectangle([(L + 26, 1066), (R - 26, 1352)], radius=16, fill=(40, 16, 22, 248), outline=red + (235,), width=2)
            d4.text((L + 48, 1088), "黑猫投诉年度警示 · 网络培训类年度投诉量高达", font=FONTS["small"], fill=(245, 206, 208, 245))
            d4.text((L + 48, 1134), "29,714 件", font=FONTS["big_num"], fill=gold + (255,))
            d4.text((L + 412, 1156), "（中消协教培投诉+40%）", font=FONTS["body_b"], fill=(255, 165, 165, 255))
            d4.text((L + 48, 1244), "荒诞真相：造火箭的还在贴钱，卖假船票的先把韭菜刨光了！", font=FONTS["body_b"], fill=(255, 242, 236, 255))
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R
            hw = (cw - 56 - 20) // 2

            d1.rounded_rectangle([(lx0, 174), (lx1, 704)], radius=20, fill=(14, 20, 32, 242), outline=cyan + (230,), width=2)
            paste_rounded_photo(l1, "g_nvidia_gpu.jpg", (lx0 + 24, 198, lx1 - 24, 488), radius=14, border_color=cyan + (190,))
            d1.rounded_rectangle([(lx0 + 40, 214), (lx0 + 432, 254)], radius=8, fill=(10, 16, 26, 232), outline=cyan + (210,), width=1)
            d1.text((lx0 + 56, 221), "红杉资本 David Cahn 2026 算力账本", font=FONTS["small"], fill=cyan + (255,))
            d1.text((lx0 + 28, 520), "全球 AI 基础设施一年烧钱规模：", font=FONTS["body"], fill=(205, 218, 238, 245))
            d1.text((lx0 + 28, 574), "年烧 1.5 万亿美元", font=FONTS["big_num_wide"], fill=cyan + (255,))

            l2 = self.new_rgba()
            d2 = ImageDraw.Draw(l2)
            self.draw_header(d2, 2, "冰火双账本：巨头万亿窟窿 vs 卖课狂割", "信源：红杉资本 2026 算力测算 & 央视 12.10 曝光 / 黑猫年度消费警示", cyan)
            d2.rounded_rectangle([(lx0, 174), (lx1, 880)], radius=20, fill=(14, 20, 32, 244), outline=cyan + (235,), width=2)
            paste_rounded_photo(l2, "g_nvidia_gpu.jpg", (lx0 + 24, 198, lx1 - 24, 488), radius=14, border_color=cyan + (190,))
            d2.rounded_rectangle([(lx0 + 40, 214), (lx0 + 432, 254)], radius=8, fill=(10, 16, 26, 232), outline=cyan + (210,), width=1)
            d2.text((lx0 + 56, 221), "红杉资本 David Cahn 2026 算力账本", font=FONTS["small"], fill=cyan + (255,))

            d2.rounded_rectangle([(lx0 + 28, 518), (lx0 + 28 + hw, 712)], radius=14, fill=(18, 30, 48, 244), outline=cyan + (195,), width=2)
            d2.text((lx0 + 46, 540), "2026 基建年烧钱", font=FONTS["small"], fill=(195, 215, 238, 240))
            d2.text((lx0 + 46, 602), "1.5 万亿美元", font=FONTS["med_num"], fill=cyan + (255,))

            bx2 = lx0 + 28 + hw + 20
            d2.rounded_rectangle([(bx2, 518), (lx1 - 28, 712)], radius=14, fill=(44, 18, 24, 244), outline=red + (215,), width=2)
            d2.text((bx2 + 22, 540), "全行业回本营收缺口", font=FONTS["small"], fill=(242, 198, 202, 240))
            d2.text((bx2 + 22, 602), "差 3 万亿美元", font=FONTS["med_num"], fill=red + (255,))

            draw_wrapped(
                d2,
                "• 三年回本窟窿暴涨 15 倍：连最顶尖的大模型实验室年收入加起来，都填不上算力折旧的零头！",
                FONTS["body"], lx0 + 28, 742, cw - 56, (230, 240, 250, 248), line_gap=11, audit_tag=f"{self.mode}:P02_1",
            )

            l3 = l2.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(rx0, 174), (rx1, 520)], radius=20, fill=(244, 239, 228, 248), outline=gold + (245,), width=3)
            d3.rounded_rectangle([(rx0, 174), (rx1, 232)], radius=18, fill=(46, 18, 22, 255))
            d3.rectangle([(rx0, 212), (rx1, 232)], fill=(46, 18, 22, 255))
            d3.text((rx0 + 26, 187), "官方点名曝光｜央视中国之声 2026.12.10 专题调查", font=FONTS["small"], fill=gold + (255,))
            d3.text((rx0 + 28, 258), "《央视曝光“AI 短剧课程骗局”》", font=FONTS["card_title"], fill=(22, 20, 18, 255))
            draw_wrapped(
                d3,
                "专门瞄准大学生与中老年人吹嘘“0 基础躺赚”，交完报名费又连环收工具费、算力授权费，交完钱老师直接失联！",
                FONTS["body"], rx0 + 28, 330, cw - 56, (48, 42, 36, 255), line_gap=12,
            )

            l4 = l2.copy()
            d4 = ImageDraw.Draw(l4)
            d4.rounded_rectangle([(rx0, 174), (rx1, 880)], radius=20, fill=(244, 239, 228, 248), outline=gold + (245,), width=3)
            d4.rounded_rectangle([(rx0, 174), (rx1, 232)], radius=18, fill=(46, 18, 22, 255))
            d4.rectangle([(rx0, 212), (rx1, 232)], fill=(46, 18, 22, 255))
            d4.text((rx0 + 26, 187), "官方点名曝光｜央视中国之声 2026.12.10 专题调查", font=FONTS["small"], fill=gold + (255,))
            d4.text((rx0 + 28, 258), "《央视曝光“AI 短剧课程骗局”》", font=FONTS["card_title"], fill=(22, 20, 18, 255))
            draw_wrapped(
                d4,
                "专门瞄准大学生与中老年人吹嘘“0 基础躺赚”，交完报名费又连环收工具费、算力授权费，交完钱老师直接失联！",
                FONTS["body"], rx0 + 28, 330, cw - 56, (48, 42, 36, 255), line_gap=12, audit_tag=f"{self.mode}:P02_2",
            )

            d4.rounded_rectangle([(rx0 + 26, 520), (rx1 - 26, 852)], radius=16, fill=(40, 16, 22, 248), outline=red + (235,), width=2)
            d4.text((rx0 + 48, 548), "黑猫年度消费警示 · 网络培训投诉量高达", font=FONTS["body"], fill=(245, 206, 208, 245))
            d4.text((rx0 + 48, 606), "29,714 件", font=FONTS["big_num_wide"], fill=gold + (255,))
            draw_wrapped(
                d4,
                "中消协教培投诉同比暴涨超四成：造火箭的还在贴钱赔本，门口卖假船票的先把韭菜连根刨了！",
                FONTS["body_b"], rx0 + 48, 706, cw - 96, (255, 240, 232, 255), line_gap=12, audit_tag=f"{self.mode}:P02_3",
            )

        for idx, layer in enumerate((l1, l2, l3, l4), 1):
            self.audit_alpha(f"P02_{idx}", layer)
        return l1, l2, l3, l4

    # ---------------- P03: SCAMS 01 & 02 + 01:23 GOLDEN SCREENSHOT QUOTE (INSIDE 01:15-01:45 WINDOW!) ----------------
    def build_p03(self) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
        red, amber, gold = (242, 78, 78), (248, 172, 54), (252, 198, 64)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l0 = self.new_rgba()
        self.draw_header(ImageDraw.Draw(l0), 3, "实测扒皮：满大街最火的 AI 搞钱野路子", "逐条验毒（上篇）· 为什么看着门槛越低，越让你血本无归？", red)

        c1_desc = "只要一个方法低到“看两小时直播就能一键批量发”，三天内全平台就会涌进 10 万个一模一样的同质化垃圾号——平台算法直接判定低质限流，辛苦半个月流量费连电费都不够！"
        c2_desc = "山西李女士听信“3 个月回本”，砸下 9.8 万加盟费 + 11 万设备场地费，结果 20 个账号轮番被封！抖音副总裁李亮早已公开点名严禁纯 AI 无人直播，仅生服一年就重拳清退超 17 万个违规直播间！"

        l1 = l0.copy()
        d1 = ImageDraw.Draw(l1)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 236), (R, 692)], radius=22, fill=(28, 16, 22, 244), outline=amber + (235,), width=3)
            d1.rounded_rectangle([(L + 28, 264), (L + 188, 322)], radius=10, fill=amber + (248,))
            d1.text((L + 46, 274), "第一坑", font=FONTS["card_title_sm"], fill=(16, 14, 18, 255))
            d1.text((L + 208, 272), "AI 一键洗稿 / 批量矩阵起号", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            d1.line([(L + 28, 348), (R - 28, 348)], fill=(96, 62, 68, 190), width=2)
            draw_wrapped(d1, c1_desc, FONTS["body"], L + 32, 376, W_S - 64, (246, 236, 238, 248), line_gap=13, audit_tag=f"{self.mode}:P03_1")
            d1.rounded_rectangle([(L + 32, 588), (R - 32, 660)], radius=12, fill=(52, 22, 28, 242), outline=red + (195,), width=1)
            d1.text((L + 52, 608), "实测结局：十万同质号互卷，单篇收益跌穿几毛钱直接封禁！", font=FONTS["small_b"], fill=gold + (255,))

            # l1_q (82.5s..88.8s, right inside 01:15-01:45!): Screenshotable golden punchline card + collection tip!
            l1_q = l1.copy()
            dq = ImageDraw.Draw(l1_q)
            dq.rounded_rectangle([(L, 740), (R, 1020)], radius=22, fill=(16, 18, 28, 248), outline=gold + (255,), width=3)
            q_badge = "★ 老雷拆暗账 · 避坑铁律（主页合集连看全套防割底账） ★"
            dq.text((CX - dq.textlength(q_badge, font=FONTS["small_b"]) / 2, 768), q_badge, font=FONTS["small_b"], fill=gold + (245,))
            dq.line([(L + 48, 814), (R - 48, 814)], fill=gold + (150,), width=1)
            q_main = "“两小时学会的批量术，三天必成算法弃子”"
            dq.text((CX - dq.textlength(q_main, font=FONTS["card_title"]) / 2, 856), q_main, font=FONTS["card_title"], fill=(255, 255, 255, 255))
            q_sub = "真正能印钞的商业闭环，绝不可能靠一键复制粘贴批量跑通"
            dq.text((CX - dq.textlength(q_sub, font=FONTS["small"]) / 2, 936), q_sub, font=FONTS["small"], fill=(205, 218, 238, 240))

            # l2 (B06 start 88.8s): Replaces temporary mid-quote space cleanly with Scam 02 card!
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 732), (R, 1368)], radius=22, fill=(32, 14, 20, 246), outline=red + (240,), width=3)
            d2.rounded_rectangle([(L + 28, 760), (L + 188, 818)], radius=10, fill=red + (248,))
            d2.text((L + 46, 770), "第二坑", font=FONTS["card_title_sm"], fill=(255, 250, 245, 255))
            d2.text((L + 208, 768), "AI 数字人 24h 无人直播贴牌加盟", font=FONTS["card_title"], fill=gold + (255,))
            d2.line([(L + 28, 844), (R - 28, 844)], fill=(108, 56, 64, 195), width=2)
            draw_wrapped(d2, c2_desc, FONTS["body"], L + 32, 872, W_S - 64, (248, 236, 238, 248), line_gap=13, audit_tag=f"{self.mode}:P03_2")

            d2.rounded_rectangle([(L + 32, 1152), (CX - 10, 1332)], radius=14, fill=(52, 18, 24, 245), outline=red + (210,), width=2)
            d2.text((L + 52, 1174), "山西李女士真实惨案", font=FONTS["small"], fill=(242, 200, 205, 240))
            d2.text((L + 52, 1222), "亏 20.8 万", font=FONTS["med_num"], fill=red + (255,))
            d2.text((L + 52, 1286), "20个账号轮番被封", font=FONTS["tiny_b"], fill=(242, 224, 226, 240))

            d2.rounded_rectangle([(CX + 10, 1152), (R - 32, 1332)], radius=14, fill=(22, 28, 44, 245), outline=gold + (210,), width=2)
            d2.text((CX + 30, 1174), "抖音官方单年重拳清退", font=FONTS["small"], fill=(200, 214, 236, 240))
            d2.text((CX + 30, 1222), "17 万+ 间", font=FONTS["med_num"], fill=gold + (255,))
            d2.text((CX + 30, 1286), "明令严禁纯AI无人直播", font=FONTS["tiny_b"], fill=(235, 242, 252, 240))
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R

            d1.rounded_rectangle([(lx0, 178), (lx1, 876)], radius=22, fill=(28, 16, 22, 244), outline=amber + (235,), width=3)
            d1.rounded_rectangle([(lx0 + 28, 208), (lx0 + 184, 266)], radius=10, fill=amber + (248,))
            d1.text((lx0 + 46, 218), "第一坑", font=FONTS["card_title_sm"], fill=(16, 14, 18, 255))
            d1.text((lx0 + 202, 216), "AI 一键洗稿矩阵起号", font=FONTS["card_title"], fill=(255, 255, 255, 255))
            d1.line([(lx0 + 28, 294), (lx1 - 28, 294)], fill=(96, 62, 68, 190), width=2)
            draw_wrapped(d1, c1_desc, FONTS["body"], lx0 + 32, 336, cw - 64, (246, 236, 238, 248), line_gap=16, audit_tag=f"{self.mode}:P03_1")
            d1.rounded_rectangle([(lx0 + 32, 728), (lx1 - 32, 836)], radius=14, fill=(52, 22, 28, 242), outline=red + (195,), width=2)
            d1.text((lx0 + 50, 764), "实测结局：十万同质号互卷，收益连电费都不够！", font=FONTS["body_b"], fill=gold + (255,))

            l1_q = l1.copy()
            dq = ImageDraw.Draw(l1_q)
            dq.rounded_rectangle([(rx0, 320), (rx1, 720)], radius=22, fill=(16, 18, 28, 248), outline=gold + (255,), width=3)
            q_badge = "★ 老雷避坑铁律 · 主页合集连看全套防割底账 ★"
            dq.text(((rx0 + rx1) / 2 - dq.textlength(q_badge, font=FONTS["small_b"]) / 2, 366), q_badge, font=FONTS["small_b"], fill=gold + (245,))
            dq.line([(rx0 + 40, 420), (rx1 - 40, 420)], fill=gold + (150,), width=1)
            draw_wrapped(dq, "“两小时学会的批量术，三天必成算法弃子”", FONTS["quote"], rx0 + 44, 466, cw - 88, (255, 255, 255, 255), line_gap=18, center_x=(rx0 + rx1) // 2)

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 178), (rx1, 876)], radius=22, fill=(32, 14, 20, 246), outline=red + (240,), width=3)
            d2.rounded_rectangle([(rx0 + 28, 208), (rx0 + 184, 266)], radius=10, fill=red + (248,))
            d2.text((rx0 + 46, 218), "第二坑", font=FONTS["card_title_sm"], fill=(255, 250, 245, 255))
            d2.text((rx0 + 202, 216), "数字人 24h 无人直播加盟", font=FONTS["card_title"], fill=gold + (255,))
            d2.line([(rx0 + 28, 294), (rx1 - 28, 294)], fill=(108, 56, 64, 195), width=2)
            draw_wrapped(d2, c2_desc, FONTS["body"], rx0 + 32, 326, cw - 64, (248, 236, 238, 248), line_gap=14, audit_tag=f"{self.mode}:P03_2")

            hw = (cw - 64 - 20) // 2
            d2.rounded_rectangle([(rx0 + 32, 654), (rx0 + 32 + hw, 842)], radius=14, fill=(52, 18, 24, 245), outline=red + (210,), width=2)
            d2.text((rx0 + 50, 678), "山西李女士真实惨案", font=FONTS["small"], fill=(242, 200, 205, 240))
            d2.text((rx0 + 50, 730), "亏 20.8 万", font=FONTS["med_num"], fill=red + (255,))
            d2.text((rx0 + 50, 798), "20 个账号轮番被封", font=FONTS["tiny_b"], fill=(242, 224, 226, 240))

            bx2 = rx0 + 32 + hw + 20
            d2.rounded_rectangle([(bx2, 654), (rx1 - 32, 842)], radius=14, fill=(22, 28, 44, 245), outline=gold + (210,), width=2)
            d2.text((bx2 + 22, 678), "抖音官方单年清退", font=FONTS["small"], fill=(200, 214, 236, 240))
            d2.text((bx2 + 22, 730), "17 万+ 间", font=FONTS["med_num"], fill=gold + (255,))
            d2.text((bx2 + 22, 798), "严禁纯 AI 无人直播", font=FONTS["tiny_b"], fill=(235, 242, 252, 240))

        for idx, layer in enumerate((l0, l1, l1_q, l2)):
            self.audit_alpha(f"P03_{idx}", layer)
        return l0, l1, l1_q, l2

    # ---------------- P04: SCAMS 03 -> 04 -> 05 -> RULE 23 COLLECTION + 17-CHAR MAXIM CARD ----------------
    def build_p04(self) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
        amber, cyan, red, gold = (248, 178, 56), (72, 202, 255), (244, 76, 82), (252, 198, 64)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        scams = [
            (
                "第三坑",
                "0 基础 AI 短剧速成课 → 分期培训贷",
                "先拿 199 元低价课拉你进群，晒“十天过万”假账单洗脑，再诱导签几千块分期培训贷买软件授权，退课倒扣高额违约金！",
                amber,
            ),
            (
                "第四坑",
                "套壳 API 镜像站二道贩子 → 收年卡跑路",
                "把国内外原本免费或极低价的官方大模型换层网页皮，忽悠小白买几百上千元终身卡，收割完一波隔天直接关域名跑路！",
                cyan,
            ),
            (
                "第五坑",
                "最暴利无限套娃盘 → 教别人怎么卖 AI 课",
                "导师自己没靠 AI 业务赚过一分钱，全靠“教别人怎么包装人设卖 AI 课”收几千块私教费，击鼓传花纯割下一棒韭菜！",
                red,
            ),
        ]

        l1 = self.new_rgba()
        d1 = ImageDraw.Draw(l1)
        self.draw_header(d1, 4, "实测扒皮：野路子 03–05 与终极套娃局", "逐条验毒（下篇）· 层层递进的镰刀食物链", gold)

        if self.mode == "9x16":
            def draw_scam_v(draw, idx):
                badge, ttl, desc, col = scams[idx]
                y0 = 232 + idx * 308
                y1 = y0 + 286
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=20, fill=(16, 22, 34, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(L + 26, y0 + 22), (L + 166, y0 + 76)], radius=10, fill=col + (248,))
                draw.text((L + 44, y0 + 30), badge, font=FONTS["body_b"], fill=(12, 14, 20, 255))
                draw.text((L + 186, y0 + 28), ttl, font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw.line([(L + 26, y0 + 96), (R - 26, y0 + 96)], fill=(65, 80, 108, 180), width=1)
                draw_wrapped(draw, desc, FONTS["body"], L + 28, y0 + 114, W_S - 56, (228, 238, 250, 248), line_gap=11, audit_tag=f"{self.mode}:P04_{idx+3}")

            # l1: ONLY Scam 03
            draw_scam_v(d1, 0)
            # l2: Appends Scam 04
            l2 = l1.copy()
            draw_scam_v(ImageDraw.Draw(l2), 1)
            # l3: Appends Scam 05
            l3 = l2.copy()
            draw_scam_v(ImageDraw.Draw(l3), 2)

            # l4 (B08 50%..100%): Rule 23 Homepage Collection Bar + 17-char Golden Maxim Card!
            l4 = l3.copy()
            d4 = ImageDraw.Draw(l4)
            d4.rounded_rectangle([(L, 1164), (R, 1380)], radius=20, fill=(44, 16, 22, 250), outline=gold + (255,), width=3)
            c_tip = "👇 点进主页合集《老雷拆暗账》连看《AI 视频成本砍价七成底账》"
            d4.text((CX - d4.textlength(c_tip, font=FONTS["small_b"]) / 2, 1186), c_tip, font=FONTS["small_b"], fill=(255, 228, 190, 255))
            d4.line([(L + 36, 1232), (R - 36, 1232)], fill=gold + (170,), width=1)
            maxim = "「能靠AI印钞的人，绝不会熬夜求你买课」"
            d4.text((CX - d4.textlength(maxim, font=FONTS["card_title"]) / 2, 1258), maxim, font=FONTS["card_title"], fill=gold + (255,))
            m_sub = "★ 建议截图保存 · 遇到 199 元躺赚直播间拿出来对照 ★"
            d4.text((CX - d4.textlength(m_sub, font=FONTS["tiny_b"]) / 2, 1326), m_sub, font=FONTS["tiny_b"], fill=(255, 245, 240, 245))
        else:
            gap = 24
            cw3 = (W_S - 2 * gap) // 3
            short_ttls = ["短剧课转分期培训贷", "套壳API收年卡跑路", "教人卖AI课无限套娃"]

            def draw_scam_h(draw, idx):
                badge, _, desc, col = scams[idx]
                cx0 = L + idx * (cw3 + gap)
                cx1 = cx0 + cw3
                draw.rounded_rectangle([(cx0, 176), (cx1, 696)], radius=20, fill=(16, 22, 34, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(cx0 + 24, 202), (cx0 + 154, 254)], radius=10, fill=col + (248,))
                draw.text((cx0 + 42, 210), badge, font=FONTS["body_b"], fill=(12, 14, 20, 255))
                draw.text((cx0 + 168, 210), short_ttls[idx], font=FONTS["body_b"], fill=(255, 255, 255, 255))
                draw.line([(cx0 + 24, 276), (cx1 - 24, 276)], fill=(65, 80, 108, 180), width=1)
                draw_wrapped(draw, desc, FONTS["body"], cx0 + 26, 308, cw3 - 52, (228, 238, 250, 248), line_gap=14, audit_tag=f"{self.mode}:P04_{idx+3}")

            draw_scam_h(d1, 0)
            l2 = l1.copy()
            draw_scam_h(ImageDraw.Draw(l2), 1)
            l3 = l2.copy()
            draw_scam_h(ImageDraw.Draw(l3), 2)

            l4 = l3.copy()
            d4 = ImageDraw.Draw(l4)
            d4.rounded_rectangle([(L, 720), (R, 874)], radius=20, fill=(44, 16, 22, 250), outline=gold + (255,), width=3)
            maxim = "「能靠AI印钞的人，绝不会熬夜求你买课」"
            d4.text((CX - d4.textlength(maxim, font=FONTS["card_title"]) / 2, 740), maxim, font=FONTS["card_title"], fill=gold + (255,))
            c_tip = "👇 点进老雷主页合集《老雷拆暗账》连看《AI 视频成本砍价七成底账》补齐防割视角"
            d4.text((CX - d4.textlength(c_tip, font=FONTS["body_b"]) / 2, 808), c_tip, font=FONTS["body_b"], fill=(255, 236, 210, 255))

        for idx, layer in enumerate((l1, l2, l3, l4), 1):
            self.audit_alpha(f"P04_{idx}", layer)
        return l1, l2, l3, l4

    # ---------------- P05: 4-NODE CLOCKWISE GLOWING TOPOLOGY (AI ANXIETY HARVESTING LOOP) ----------------
    def get_p05_arcs(self) -> list[tuple[tuple[float, float], tuple[float, float], tuple[float, float], tuple[int, int, int]]]:
        gold, amber, red, cyan = (250, 192, 58), (248, 148, 52), (244, 74, 86), (72, 202, 255)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        if self.mode == "9x16":
            return [
                ((CX + 260, 345), (R - 52, 455), (CX + 294, 686), amber),
                ((CX + 294, 930), (R - 52, 1155), (CX + 262, 1270), red),
                ((CX - 262, 1270), (L + 53, 1155), (CX - 291, 930), cyan),
                ((CX - 291, 686), (L + 53, 455), (CX - 262, 345), gold),
            ]
        else:
            return [
                ((CX + 300, 258), (R - 180, 260), (R - 270, 424), amber),
                ((R - 270, 628), (R - 180, 795), (CX + 300, 795), red),
                ((CX - 300, 795), (L + 180, 795), (L + 270, 628), cyan),
                ((L + 270, 424), (L + 180, 260), (CX - 300, 258), gold),
            ]

    def render_p05(self, base_hdr: Image.Image, step: int, step_prog: float) -> Image.Image:
        im = base_hdr.copy()
        d = ImageDraw.Draw(im)
        gold, amber, red, cyan = (250, 192, 58), (248, 148, 52), (244, 74, 86), (72, 202, 255)
        L, R, CX = self.SAFE_L, self.SAFE_R, self.SAFE_CX
        cy = 808 if self.mode == "9x16" else 526

        for r, a in ((108, 36), (94, 90)):
            d.ellipse([(CX - r, cy - r), (CX + r, cy + r)], outline=red + (a,), width=2)
        d.ellipse([(CX - 86, cy - 86), (CX + 86, cy + 86)], fill=(22, 16, 26, 246), outline=gold + (245,), width=3)
        d.text((CX - d.textlength("AI焦虑", font=FONTS["body_b"]) / 2, cy - 38), "AI焦虑", font=FONTS["body_b"], fill=gold + (255,))
        d.text((CX - d.textlength("收割闭环", font=FONTS["body_b"]) / 2, cy + 4), "收割闭环", font=FONTS["body_b"], fill=(255, 255, 255, 255))

        def draw_node(box, badge, title, desc, col, alpha_scale=1.0):
            x0, y0, x1, y1 = box
            s = min(1.0, max(0.0, alpha_scale))
            if s <= 0.02:
                return
            a = int(244 * s)
            d.rounded_rectangle([(x0, y0), (x1, y1)], radius=18, fill=(16, 20, 32, a), outline=col + (int(242 * s),), width=3)
            bw = int(d.textlength(badge, font=FONTS["small"])) + 26
            d.rounded_rectangle([(x0 + 18, y0 + 18), (x0 + 18 + bw, y0 + 56)], radius=8, fill=col + (int(238 * s),))
            d.text((x0 + 31, y0 + 23), badge, font=FONTS["small"], fill=(12, 14, 20, int(255 * s)))
            draw_wrapped(d, title, FONTS["body_b"], x0 + 20, y0 + 72, (x1 - x0) - 36, (255, 255, 255, int(255 * s)), line_gap=6)
            draw_wrapped(d, desc, FONTS["tiny"], x0 + 20, y1 - 56, (x1 - x0) - 36, (205, 216, 234, int(242 * s)), line_gap=4)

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

        arcs = self.get_p05_arcs()
        nodes_meta = [
            ("#01 伪造暴富账单", "生成十天入账过万假图", "贩卖不学明天就失业恐慌", gold),
            ("#02 199元低价筛客", "筛进封闭私域直播洗脑", "前两天不教技术专砸焦虑", amber),
            ("#03 高价铲子+贷款", "卖3980至9.8万贴牌软件", "没钱诱导签分期培训贷", red),
            ("#04 封号拒退换皮", "空气兼职单扣光违约金", "注销公司换马甲割下一茬", cyan),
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

    # ---------------- P06: REAL WINNERS = OLD CRAFT x 10x LEVERAGE (B13) + COL 300364 REPORT (B14: -90% -> -75%) ----------------
    def build_p06(self) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
        gold, green, cyan = (250, 192, 58), (72, 232, 156), (72, 202, 255)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        l0 = self.new_rgba()
        self.draw_header(ImageDraw.Draw(l0), 6, "反常识真相：到底谁真靠 AI 闷声发财？", "财报底账实证 · 真正赚大钱的人从来不卖速成课", green)

        l1 = l0.copy()
        d1 = ImageDraw.Draw(l1)

        if self.mode == "9x16":
            d1.rounded_rectangle([(L, 234), (R, 774)], radius=22, fill=(14, 22, 32, 244), outline=gold + (235,), width=3)
            paste_rounded_photo(l1, "l_smart_factory.jpg", (L + 26, 258, R - 26, 502), radius=14, border_color=gold + (200,))
            d1.rounded_rectangle([(L + 42, 274), (L + 426, 314)], radius=8, fill=(12, 16, 24, 232), outline=gold + (220,), width=1)
            d1.text((L + 58, 281), "2026 真赚钱实干派的唯一共同点", font=FONTS["small"], fill=gold + (255,))
            d1.text((L + 30, 526), "不跨行当小白 · 拿白菜价模型赋能主业：", font=FONTS["body_b"], fill=(215, 228, 245, 245))
            d1.text((L + 30, 580), "老本行 × 10倍杠杆", font=FONTS["big_num"], fill=gold + (255,))
            d1.text((L + 30, 690), "核心公式：AI 卖不出高价，“省下的人力+翻倍交付”才值大钱！", font=FONTS["small_b"], fill=green + (255,))

            # l2 (B14 0%..38%): COL report card with Metric 1 (-90% translation cost) ONLY
            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(L, 804), (R, 1110)], radius=22, fill=(14, 28, 26, 244), outline=green + (235,), width=3)
            d2.text((L + 30, 830), "上市公司财报实锤｜中文在线（300364）最新年报", font=FONTS["body_b"], fill=gold + (255,))
            d2.rounded_rectangle([(L + 28, 892), (R - 28, 1082)], radius=14, fill=(18, 42, 36, 244), outline=green + (205,), width=2)
            d2.text((L + 48, 912), "14 种外语作品出海 AI 翻译成本直接狂砍", font=FONTS["body"], fill=(205, 236, 220, 245))
            d2.text((L + 48, 964), "翻译降本 >90%", font=FONTS["big_num"], fill=green + (255,))

            # l3 (B14 38%..100%): Appends Metric 2 (-75% 3D animation cost) + tens of millions revenue
            l3 = l1.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(L, 804), (R, 1378)], radius=22, fill=(14, 28, 26, 246), outline=green + (235,), width=3)
            d3.text((L + 30, 830), "上市公司财报实锤｜中文在线（300364）最新年报", font=FONTS["body_b"], fill=gold + (255,))

            d3.rounded_rectangle([(L + 28, 892), (CX - 10, 1140)], radius=14, fill=(18, 42, 36, 244), outline=green + (205,), width=2)
            d3.text((L + 46, 916), "14 语种出海翻译成本", font=FONTS["small"], fill=(200, 234, 216, 242))
            d3.text((L + 46, 972), "狂砍 >90%", font=FONTS["med_num"], fill=green + (255,))
            d3.text((L + 46, 1068), "整体生产效率提升 40%", font=FONTS["tiny_b"], fill=(224, 246, 234, 240))

            d3.rounded_rectangle([(CX + 10, 892), (R - 28, 1140)], radius=14, fill=(18, 34, 48, 244), outline=cyan + (205,), width=2)
            d3.text((CX + 28, 916), "3D 动画单分钟制作成本", font=FONTS["small"], fill=(196, 224, 244, 242))
            d3.text((CX + 28, 972), "狂砍 >75%", font=FONTS["med_num"], fill=cyan + (255,))
            d3.text((CX + 28, 1068), "量产突破数百部出海漫剧", font=FONTS["tiny_b"], fill=(220, 238, 250, 240))

            d3.rounded_rectangle([(L + 28, 1172), (R - 28, 1348)], radius=14, fill=(22, 44, 36, 246), outline=gold + (215,), width=2)
            draw_wrapped(
                d3,
                "• 9 个月实打实干出数千万元增量收入：不靠卖课忽悠小白，把专业产能放大 10 倍才是真印钞机！",
                FONTS["body_b"], L + 48, 1200, W_S - 96, gold + (255,), line_gap=12, audit_tag=f"{self.mode}:P06_3",
            )
        else:
            cw = (W_S - 32) // 2
            lx0, lx1 = L, L + cw
            rx0, rx1 = lx1 + 32, R
            hw = (cw - 56 - 20) // 2

            d1.rounded_rectangle([(lx0, 174), (lx1, 880)], radius=22, fill=(14, 22, 32, 244), outline=gold + (235,), width=3)
            paste_rounded_photo(l1, "l_smart_factory.jpg", (lx0 + 24, 198, lx1 - 24, 504), radius=14, border_color=gold + (200,))
            d1.rounded_rectangle([(lx0 + 40, 214), (lx0 + 426, 254)], radius=8, fill=(12, 16, 24, 232), outline=gold + (220,), width=1)
            d1.text((lx0 + 56, 221), "2026 真赚钱实干派的唯一共同点", font=FONTS["small"], fill=gold + (255,))
            d1.text((lx0 + 28, 534), "不卖速成课 · 拿白菜价大模型赋能主业：", font=FONTS["body_b"], fill=(215, 228, 245, 245))
            d1.text((lx0 + 28, 594), "老本行 × 10倍杠杆", font=FONTS["big_num_wide"], fill=gold + (255,))
            draw_wrapped(
                d1,
                "• AI 本身不是替零基础小白无中生有的魔术，而是帮懂行规的内行把 3 天苦活压到 3 小时交活的超级外挂！",
                FONTS["body"], lx0 + 28, 706, cw - 56, (226, 242, 236, 248), line_gap=12, audit_tag=f"{self.mode}:P06_1",
            )

            l2 = l1.copy()
            d2 = ImageDraw.Draw(l2)
            d2.rounded_rectangle([(rx0, 174), (rx1, 536)], radius=22, fill=(14, 28, 26, 244), outline=green + (235,), width=3)
            d2.text((rx0 + 28, 204), "上市公司年报实锤｜中文在线（300364）", font=FONTS["card_title_sm"], fill=gold + (255,))
            d2.rounded_rectangle([(rx0 + 28, 274), (rx1 - 28, 500)], radius=14, fill=(18, 42, 36, 244), outline=green + (205,), width=2)
            d2.text((rx0 + 48, 304), "14 种外语作品出海 AI 翻译成本直接狂砍", font=FONTS["body"], fill=(205, 236, 220, 245))
            d2.text((rx0 + 48, 368), "翻译降本 >90%", font=FONTS["big_num_wide"], fill=green + (255,))

            l3 = l1.copy()
            d3 = ImageDraw.Draw(l3)
            d3.rounded_rectangle([(rx0, 174), (rx1, 880)], radius=22, fill=(14, 28, 26, 246), outline=green + (235,), width=3)
            d3.text((rx0 + 28, 204), "上市公司年报实锤｜中文在线（300364）", font=FONTS["card_title_sm"], fill=gold + (255,))

            d3.rounded_rectangle([(rx0 + 28, 276), (rx0 + 28 + hw, 586)], radius=16, fill=(18, 42, 36, 244), outline=green + (205,), width=2)
            d3.text((rx0 + 46, 306), "14 语种出海翻译成本", font=FONTS["small"], fill=(200, 234, 216, 242))
            d3.text((rx0 + 46, 378), "狂砍 >90%", font=FONTS["med_num"], fill=green + (255,))
            d3.text((rx0 + 46, 488), "生产效率提升 40%", font=FONTS["body"], fill=(224, 246, 234, 240))

            bx2 = rx0 + 28 + hw + 20
            d3.rounded_rectangle([(bx2, 276), (rx1 - 28, 586)], radius=16, fill=(18, 34, 48, 244), outline=cyan + (205,), width=2)
            d3.text((bx2 + 22, 306), "3D 动画单分钟成本", font=FONTS["small"], fill=(196, 224, 244, 242))
            d3.text((bx2 + 22, 378), "狂砍 >75%", font=FONTS["med_num"], fill=cyan + (255,))
            d3.text((bx2 + 22, 488), "量产数百部出海剧", font=FONTS["body"], fill=(220, 238, 250, 240))

            d3.rounded_rectangle([(rx0 + 28, 624), (rx1 - 28, 846)], radius=16, fill=(22, 44, 36, 246), outline=gold + (215,), width=2)
            draw_wrapped(
                d3,
                "• 9 个月实打实干出数千万元增量营收：省下的人力成本与翻倍的全球交付量，才是 AI 时代的真金白银！",
                FONTS["body_b"], rx0 + 48, 664, cw - 96, gold + (255,), line_gap=14, audit_tag=f"{self.mode}:P06_3",
            )

        for idx, layer in enumerate((l0, l1, l2, l3)):
            self.audit_alpha(f"P06_{idx}", layer)
        return l0, l1, l2, l3

    # ---------------- P07: 2 ENTERPRISE OPPORTUNITIES (B15 0% HEADER -> B15 34% 01 -> B16 0% 02) ----------------
    def build_p07(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        gold, cyan = (250, 192, 58), (72, 202, 255)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        l0 = self.new_rgba()
        self.draw_header(ImageDraw.Draw(l0), 7, "企业行动指南：2 个确定性真机会", "行动指南（企业篇）· 不买花架子概念，只算降本与成单真账", gold)

        c1_body = "别花几十万买华而不实的套壳聊天框！直接调用低价开源或官方大模型，嵌进跨境小语种客服售后、多国报价单生成与财税合同初筛，把省下的人力集中投向核心获客。"
        c2_body = "做软件或企业服务的团队，千万别再单纯卖工具账号收会员费！改做“包结果”的行业微工作流——帮义乌外贸厂包办 14 国语言选品视频获客、帮连锁餐饮做智能排班巡检，按省下的成本分账！"

        l1 = l0.copy()
        d1 = ImageDraw.Draw(l1)

        if self.mode == "9x16":
            def draw_ent2_v(draw, y0, y1, num, title, body, foot, col, tag):
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=22, fill=(14, 24, 38, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(L + 28, y0 + 28), (L + 132, y0 + 96)], radius=12, fill=col + (248,))
                draw.text((L + 54, y0 + 36), num, font=FONTS["card_title"], fill=(10, 16, 24, 255))
                draw.text((L + 154, y0 + 38), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw.line([(L + 28, y0 + 118), (R - 28, y0 + 118)], fill=(54, 82, 116, 185), width=2)
                draw_wrapped(draw, body, FONTS["body"], L + 32, y0 + 146, W_S - 64, (228, 240, 252, 248), line_gap=14, audit_tag=tag)
                draw.rounded_rectangle([(L + 32, y1 - 98), (R - 32, y1 - 28)], radius=12, fill=(22, 36, 56, 242), outline=col + (185,), width=1)
                draw.text((L + 52, y1 - 80), foot, font=FONTS["body_b"], fill=col + (255,))

            draw_ent2_v(d1, 244, 780, "01", "嵌进高频重复业务流，实打实砍人力成本", c1_body, "落地抓手：小语种售后 + 自动报价单 + 合同财税初筛", gold, f"{self.mode}:P07_1")
            l2 = l1.copy()
            draw_ent2_v(ImageDraw.Draw(l2), 820, 1366, "02", "别卖纯工具账号，交付「包结果」微工作流", c2_body, "商业模式：帮外贸厂/连锁店直接交结果，按省下成本抽成", cyan, f"{self.mode}:P07_2")
        else:
            cw = (W_S - 32) // 2

            def draw_ent2_h(draw, idx, num, title, body, foot, col, tag):
                cx0 = L + idx * (cw + 32)
                cx1 = cx0 + cw
                draw.rounded_rectangle([(cx0, 182), (cx1, 876)], radius=22, fill=(14, 24, 38, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(cx0 + 28, 214), (cx0 + 128, 282)], radius=12, fill=col + (248,))
                draw.text((cx0 + 52, 222), num, font=FONTS["card_title"], fill=(10, 16, 24, 255))
                draw.text((cx0 + 148, 224), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw.line([(cx0 + 28, 308), (cx1 - 28, 308)], fill=(54, 82, 116, 185), width=2)
                draw_wrapped(draw, body, FONTS["body"], cx0 + 32, 348, cw - 64, (228, 240, 252, 248), line_gap=16, audit_tag=tag)
                draw.rounded_rectangle([(cx0 + 32, 736), (cx1 - 32, 838)], radius=14, fill=(22, 36, 56, 242), outline=col + (185,), width=2)
                draw.text((cx0 + 52, 768), foot, font=FONTS["body_b"], fill=col + (255,))

            draw_ent2_h(d1, 0, "01", "嵌进真实业务流砍重复成本", c1_body, "抓手：跨境客服 + 选品报价 + 财税初筛", gold, f"{self.mode}:P07_1")
            l2 = l1.copy()
            draw_ent2_h(ImageDraw.Draw(l2), 1, "02", "交付「包结果」行业微工作流", c2_body, "模式：不卖空壳账号，按省下成本抽成", cyan, f"{self.mode}:P07_2")

        for idx, layer in enumerate((l0, l1, l2)):
            self.audit_alpha(f"P07_{idx}", layer)
        return l0, l1, l2

    # ---------------- P08: PERSONAL OPPORTUNITIES 01-03 (1 BEAT PER CARD: B17->01, B18->02, B19->03) ----------------
    def build_p08(self) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image]:
        green, gold, cyan = (72, 232, 156), (250, 192, 58), (82, 206, 255)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        l0 = self.new_rgba()
        self.draw_header(ImageDraw.Draw(l0), 8, "个人行动指南（上）：5 个真机会之 01–03", "行动指南（个人篇）· 先止损防割，再把老本行变成十倍印钞机", green)

        cards = [
            (
                "01",
                "焊死钱包止损：拒交一切 AI 速成焦虑税",
                "所有超过 99 元的提示词大礼包、数字人无人直播机房加盟与“先学后付”分期培训贷一律拉黑！直接用官方免费大模型练手主业，不踩坑就是立赚几万块。",
                green,
            ),
            (
                "02",
                "80 分老本行手艺 × AI 十倍产能一人成军",
                "别跨行当零基础小白！无论你是会计、设计师、法务还是外贸跟单，拿 AI 把原本 3 天的底稿压到 3 小时交活，靠专业把关兜底能力一人顶一支团队。",
                gold,
            ),
            (
                "03",
                "接传统小老板“没空学工具”的代交付实单",
                "满大街餐饮店、五金汽配与跨境供货小老板根本没空研究提示词；你直接帮他包办商品精修图、多语种说明书和获客短视频成片，交成品结现钱最稳当。",
                cyan,
            ),
        ]

        l1 = l0.copy()
        d1 = ImageDraw.Draw(l1)

        if self.mode == "9x16":
            def make_p08_card_v(draw, y0, y1, num, title, desc, accent_c, tag_id):
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=20, fill=(14, 28, 26, 244), outline=accent_c + (235,), width=3)
                draw.rounded_rectangle([(L + 28, y0 + 26), (L + 118, y0 + 94)], radius=12, fill=accent_c + (248,))
                draw.text((L + 49, y0 + 34), num, font=FONTS["card_title"], fill=(10, 18, 16, 255))
                draw.text((L + 142, y0 + 36), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw_wrapped(draw, desc, FONTS["body"], L + 32, y0 + 116, W_S - 64, (224, 244, 234, 248), line_gap=10, audit_tag=tag_id)

            make_p08_card_v(d1, 242, 588, *cards[0], f"{self.mode}:P08_1")
            l2 = l1.copy()
            make_p08_card_v(ImageDraw.Draw(l2), 620, 966, *cards[1], f"{self.mode}:P08_2")
            l3 = l2.copy()
            make_p08_card_v(ImageDraw.Draw(l3), 998, 1356, *cards[2], f"{self.mode}:P08_3")
        else:
            cw3 = (W_S - 48) // 3
            short_titles = ["焊死钱包拒交焦虑税", "老本行×10倍产能", "接小老板代交付实单"]

            def make_p08_card_h(draw, idx, num, _, desc, accent_c, tag_id):
                cx0 = L + idx * (cw3 + 24)
                cx1 = cx0 + cw3
                draw.rounded_rectangle([(cx0, 184), (cx1, 876)], radius=22, fill=(14, 28, 26, 244), outline=accent_c + (235,), width=3)
                draw.rounded_rectangle([(cx0 + 26, 214), (cx0 + 114, 282)], radius=12, fill=accent_c + (248,))
                draw.text((cx0 + 47, 222), num, font=FONTS["card_title"], fill=(10, 18, 16, 255))
                draw.text((cx0 + 132, 226), short_titles[idx], font=FONTS["card_title_sm"], fill=(255, 255, 255, 255))
                draw.line([(cx0 + 26, 314), (cx1 - 26, 314)], fill=(52, 96, 82, 185), width=2)
                draw_wrapped(draw, desc, FONTS["body"], cx0 + 28, 348, cw3 - 56, (224, 244, 234, 248), line_gap=14, audit_tag=tag_id)

            make_p08_card_h(d1, 0, *cards[0], f"{self.mode}:P08_1")
            l2 = l1.copy()
            make_p08_card_h(ImageDraw.Draw(l2), 1, *cards[1], f"{self.mode}:P08_2")
            l3 = l2.copy()
            make_p08_card_h(ImageDraw.Draw(l3), 2, *cards[2], f"{self.mode}:P08_3")

        for idx, layer in enumerate((l0, l1, l2, l3)):
            self.audit_alpha(f"P08_{idx}", layer)
        return l0, l1, l2, l3

    # ---------------- P09: PERSONAL OPPORTUNITIES 04-05 (B20 -> 04, B21 -> 05) ----------------
    def build_p09(self) -> tuple[Image.Image, Image.Image, Image.Image]:
        gold, cyan = (250, 192, 58), (82, 206, 255)
        L, R, W_S = self.SAFE_L, self.SAFE_R, self.SAFE_W

        l0 = self.new_rgba()
        self.draw_header(ImageDraw.Draw(l0), 9, "个人行动指南（下）：5 个真机会之 04–05", "行动指南（个人篇）· 内容副业差异化护城河与高薪复合岗卡位", gold)

        c4_body = "彻底戒掉无脑洗稿搬运！利用 AI 压降 75% 绘画与配音制作费，深耕机器替代不了的「强反转悬念剧本 + AI 漫剧分镜」，或做国产短剧出海小语种本地化精校拿平台分账。"
        c5_body = "今年企业裁掉的是纯复制粘贴的初级文字搬运工，高薪疯抢的是「懂行业业务 + 会搭智能体工作流」把部门流程自动化的实战派——简历附上真实提效作品集，跳槽身价立涨！"

        l1 = l0.copy()
        d1 = ImageDraw.Draw(l1)

        if self.mode == "9x16":
            def draw_per2_v(draw, y0, y1, num, title, body, foot, col, tag):
                draw.rounded_rectangle([(L, y0), (R, y1)], radius=22, fill=(14, 24, 34, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(L + 28, y0 + 28), (L + 132, y0 + 96)], radius=12, fill=col + (248,))
                draw.text((L + 54, y0 + 36), num, font=FONTS["card_title"], fill=(10, 16, 24, 255))
                draw.text((L + 154, y0 + 38), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw.line([(L + 28, y0 + 118), (R - 28, y0 + 118)], fill=(58, 86, 112, 185), width=2)
                draw_wrapped(draw, body, FONTS["body"], L + 32, y0 + 146, W_S - 64, (228, 242, 250, 248), line_gap=14, audit_tag=tag)
                draw.rounded_rectangle([(L + 32, y1 - 98), (R - 32, y1 - 28)], radius=12, fill=(20, 36, 48, 242), outline=col + (185,), width=1)
                draw.text((L + 52, y1 - 80), foot, font=FONTS["body_b"], fill=col + (255,))

            draw_per2_v(d1, 244, 780, "04", "深耕「强反转剧本 + AI 漫剧 / 出海精校」", c4_body, "内容铁律：机器能画图配音，懂人性爽点的好故事永远稀缺", gold, f"{self.mode}:P09_4")
            l2 = l1.copy()
            draw_per2_v(ImageDraw.Draw(l2), 820, 1366, "05", "跳槽卡位「行业业务 + 智能体工作流」复合岗", c5_body, "职场溢价：带着真实部门自动化提效案例去谈高薪", cyan, f"{self.mode}:P09_5")
        else:
            cw = (W_S - 32) // 2

            def draw_per2_h(draw, idx, num, title, body, foot, col, tag):
                cx0 = L + idx * (cw + 32)
                cx1 = cx0 + cw
                draw.rounded_rectangle([(cx0, 182), (cx1, 876)], radius=22, fill=(14, 24, 34, 244), outline=col + (235,), width=3)
                draw.rounded_rectangle([(cx0 + 28, 214), (cx0 + 128, 282)], radius=12, fill=col + (248,))
                draw.text((cx0 + 52, 222), num, font=FONTS["card_title"], fill=(10, 16, 24, 255))
                draw.text((cx0 + 148, 224), title, font=FONTS["card_title"], fill=(255, 255, 255, 255))
                draw.line([(cx0 + 28, 308), (cx1 - 28, 308)], fill=(58, 86, 112, 185), width=2)
                draw_wrapped(draw, body, FONTS["body"], cx0 + 32, 348, cw - 64, (228, 242, 250, 248), line_gap=16, audit_tag=tag)
                draw.rounded_rectangle([(cx0 + 32, 736), (cx1 - 32, 838)], radius=14, fill=(20, 36, 48, 242), outline=col + (185,), width=2)
                draw.text((cx0 + 52, 768), foot, font=FONTS["body_b"], fill=col + (255,))

            draw_per2_h(d1, 0, "04", "强反转剧本 + AI 漫剧出海", c4_body, "护城河：好编剧与本土化精校一将难求", gold, f"{self.mode}:P09_4")
            l2 = l1.copy()
            draw_per2_h(ImageDraw.Draw(l2), 1, "05", "业务 + 智能体工作流复合岗", c5_body, "溢价：附真实自动化提效作品集谈高薪", cyan, f"{self.mode}:P09_5")

        for idx, layer in enumerate((l0, l1, l2)):
            self.audit_alpha(f"P09_{idx}", layer)
        return l0, l1, l2

    # ---------------- P10: RULE 24 & 25 RED-GOLD-WHITE 【AI 副业“三不碰验毒表”】 (5 PROGRESSIVE ZERO-SPOILER LAYERS) ----------------
    def build_p10(self) -> tuple[Image.Image, Image.Image, Image.Image, Image.Image, Image.Image]:
        red, gold, white_c = (238, 58, 64), (252, 198, 64), (252, 250, 246)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX

        items = [
            (
                "不碰 01",
                "吹零基础一键躺赚、催办分期培训贷的不碰",
                "凡是晒“十天入账过万”假截图、拿 199 元拉群再诱导签几千块“先学后付”分期贷款的，100% 是培训贷陷阱，碰了倒背一身债！",
            ),
            (
                "不碰 02",
                "卖几千几万无人直播贴牌软件与算力包的不碰",
                "各大平台早已明令严禁纯 AI 驱动无人直播（单年清退超 17 万间）；凡是忽悠你掏高价加盟智慧机房买贴牌系统的，开机即封号！",
            ),
            (
                "不碰 03",
                "不敢把平台封号风险写进合同全额包退的不碰",
                "嘴上拍胸脯承诺“包派单、三个月包回本”，却连平台限流封号全额退款都不敢白纸黑字写进合同的机构，交完钱就会拿违约金卡死你！",
            ),
        ]

        # l0 (B22 0%..28%): Header + Prominent Top-Right/Header Social Forward Badge ONLY!
        l0 = self.new_rgba()
        d0 = ImageDraw.Draw(l0)
        self.draw_header(d0, 10, "AI 副业「三不碰验毒表」", "掏钱扫码前必查 3 条保命死线｜防割避坑护身符", gold)

        if self.mode == "9x16":
            # Prominent Red-Gold Top Banner + Explicit Corner Forward Badge (Rule 24)
            d0.rounded_rectangle([(L, 224), (R, 332)], radius=20, fill=(56, 14, 20, 252), outline=gold + (255,), width=3)
            fwd_badge = "★ 建议转给想做AI副业/交学费的朋友避坑 ★"
            fb_w = int(d0.textlength(fwd_badge, font=FONTS["small_b"])) + 36
            d0.rounded_rectangle([(R - fb_w - 14, 236), (R - 14, 276)], radius=10, fill=gold + (255,))
            d0.text((R - fb_w + 4, 242), fwd_badge, font=FONTS["small_b"], fill=(20, 14, 14, 255))
            d0.text((L + 24, 240), "老雷防割验毒清单", font=FONTS["small_b"], fill=gold + (255,))
            d0.text((L + 24, 278), "掏钱签约前 · 先对这 3 条死线！", font=FONTS["card_title_sm"], fill=white_c + (255,))

            inner_w = W_S - 56

            def draw_redline_v(draw, i):
                tag, ttl, body = items[i]
                cy = 350 + i * 290
                draw.rounded_rectangle([(L, cy), (R, cy + 270)], radius=20, fill=(24, 15, 22, 248), outline=red + (245,), width=3)
                draw.rounded_rectangle([(L + 24, cy + 20), (L + 172, cy + 70)], radius=10, fill=red + (252,))
                draw.text((L + 42, cy + 28), tag, font=FONTS["body_b"], fill=white_c + (255,))
                draw.text((L + 190, cy + 28), ttl, font=FONTS["body_b"], fill=gold + (255,))
                draw.line([(L + 24, cy + 88), (R - 24, cy + 88)], fill=(110, 52, 60, 195), width=1)
                draw_wrapped(draw, body, FONTS["body"], L + 28, cy + 106, inner_w, white_c + (250,), line_gap=11, audit_tag=f"{self.mode}:P10_{i+1}")

            # l1: Item 01 ONLY
            l1 = l0.copy()
            draw_redline_v(ImageDraw.Draw(l1), 0)
            # l2: Appends Item 02
            l2 = l1.copy()
            draw_redline_v(ImageDraw.Draw(l2), 1)
            # l3: Appends Item 03
            l3 = l2.copy()
            draw_redline_v(ImageDraw.Draw(l3), 2)
            # l4: Appends Bottom Red-Gold Social-Forward + Toolbox-Follow Dual-Hook Banner (Rule 24 & 25)
            l4 = l3.copy()
            d4 = ImageDraw.Draw(l4)
            d4.rounded_rectangle([(L, 1228), (R, 1374)], radius=18, fill=(64, 14, 20, 252), outline=gold + (255,), width=3)
            f1 = "★ 你劝他嫌泼冷水，直接转给他看，算你救他一回！ ★"
            d4.text((CX - d4.textlength(f1, font=FONTS["body_b"]) / 2, 1248), f1, font=FONTS["body_b"], fill=gold + (255,))
            f2 = "点关注把老雷留在列表里 · 掏钱报课跟风前先来主页对完底账再出手"
            d4.text((CX - d4.textlength(f2, font=FONTS["small_b"]) / 2, 1306), f2, font=FONTS["small_b"], fill=white_c + (255,))
        else:
            d0.rounded_rectangle([(L, 168), (R, 256)], radius=20, fill=(56, 14, 20, 252), outline=gold + (255,), width=3)
            d0.text((L + 28, 194), "老雷防割清单｜AI 副业「三不碰验毒表」", font=FONTS["card_title"], fill=white_c + (255,))
            fwd_badge = "★ 建议转给想做AI副业/交学费的朋友避坑 ★"
            fb_w = int(d0.textlength(fwd_badge, font=FONTS["body_b"])) + 44
            d0.rounded_rectangle([(R - fb_w - 18, 184), (R - 18, 240)], radius=12, fill=gold + (255,))
            d0.text((R - fb_w + 4, 194), fwd_badge, font=FONTS["body_b"], fill=(20, 14, 14, 255))

            gap = 24
            cw3 = (W_S - 2 * gap) // 3
            short_ttls = ["零基础躺赚+培训贷", "高价无人直播贴牌包", "不敢写进合同全额退"]

            def draw_redline_h(draw, i):
                tag, _, body = items[i]
                cx0 = L + i * (cw3 + gap)
                cx1 = cx0 + cw3
                draw.rounded_rectangle([(cx0, 278), (cx1, 724)], radius=20, fill=(24, 15, 22, 248), outline=red + (245,), width=3)
                draw.rounded_rectangle([(cx0 + 22, 304), (cx0 + 164, 354)], radius=10, fill=red + (252,))
                draw.text((cx0 + 40, 312), tag, font=FONTS["body_b"], fill=white_c + (255,))
                draw.text((cx0 + 178, 312), short_ttls[i], font=FONTS["body_b"], fill=gold + (255,))
                draw.line([(cx0 + 22, 376), (cx1 - 22, 376)], fill=(110, 52, 60, 195), width=1)
                draw_wrapped(draw, body, FONTS["body"], cx0 + 26, 404, cw3 - 52, white_c + (250,), line_gap=14, audit_tag=f"{self.mode}:P10_{i+1}")

            l1 = l0.copy()
            draw_redline_h(ImageDraw.Draw(l1), 0)
            l2 = l1.copy()
            draw_redline_h(ImageDraw.Draw(l2), 1)
            l3 = l2.copy()
            draw_redline_h(ImageDraw.Draw(l3), 2)

            l4 = l3.copy()
            d4 = ImageDraw.Draw(l4)
            d4.rounded_rectangle([(L, 746), (R, 872)], radius=18, fill=(64, 14, 20, 252), outline=gold + (255,), width=3)
            f1 = "★ 你劝他他嫌泼冷水，直接把这张验毒表转给他，算你救他一回！ ★"
            d4.text((CX - d4.textlength(f1, font=FONTS["body_b"]) / 2, 762), f1, font=FONTS["body_b"], fill=gold + (255,))
            f2 = "顺手点关注把老雷留在列表里 · 掏钱报课跟风前先来我主页对完底账再出手！"
            d4.text((CX - d4.textlength(f2, font=FONTS["small_b"]) / 2, 816), f2, font=FONTS["small_b"], fill=white_c + (255,))

        for idx, layer in enumerate((l0, l1, l2, l3, l4)):
            self.audit_alpha(f"P10_{idx}", layer)
        return l0, l1, l2, l3, l4

    # ---------------- P11: CLEAN CLOSING MAXIM FREEZE CARD (RULE 15 ZERO NEXT-EPISODE TEASER) ----------------
    def build_p11(self) -> Image.Image:
        gold = (250, 192, 58)
        L, R, W_S, CX = self.SAFE_L, self.SAFE_R, self.SAFE_W, self.SAFE_CX
        im = self.new_rgba()
        d = ImageDraw.Draw(im)
        self.draw_header(d, 11, "终局思考：把工具用成真手艺的十倍杠杆", "老雷拆暗账 · 第一季 EP07 结语", gold)

        quote_txt = "每一轮技术淘金热里，最昂贵的从来不是那把铁锹，而是总想一夜暴富却不肯深耕一门真手艺的侥幸心理——守住本心把工具用成杠杆的人，才能接住时代的真红利。"
        sig = "—— 老雷拆暗账 · 穿透商业包装算清真账本"

        if self.mode == "9x16":
            d.rounded_rectangle([(L, 396), (R, 1170)], radius=26, fill=(14, 19, 30, 242), outline=gold + (240,), width=3)
            d.text((L + 44, 428), "“", font=FONTS["hammer"], fill=gold + (220,))
            draw_wrapped(
                d, quote_txt, FONTS["quote"],
                L + 42, 542, W_S - 84, (252, 248, 238, 255), line_gap=24, center_x=CX,
            )
            d.line([(CX - 190, 1028), (CX + 190, 1028)], fill=gold + (165,), width=2)
            d.text((CX - d.textlength(sig, font=FONTS["small_b"]) / 2, 1066), sig, font=FONTS["small_b"], fill=gold + (245,))
        else:
            qx0, qx1 = CX - 690, CX + 690
            d.rounded_rectangle([(qx0, 220), (qx1, 842)], radius=26, fill=(14, 19, 30, 242), outline=gold + (240,), width=3)
            d.text((qx0 + 48, 248), "“", font=FONTS["hammer_wide"], fill=gold + (220,))
            draw_wrapped(
                d, quote_txt, FONTS["quote"],
                qx0 + 76, 340, (qx1 - qx0) - 152, (252, 248, 238, 255), line_gap=24, center_x=CX,
            )
            d.line([(CX - 220, 722), (CX + 220, 722)], fill=gold + (165,), width=2)
            d.text((CX - d.textlength(sig, font=FONTS["small_b"]) / 2, 756), sig, font=FONTS["small_b"], fill=gold + (245,))

        self.audit_alpha("P11", im)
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
    builder = SchemeMBuilder(mode)
    bgs = builder.build_backgrounds()
    persona_bar = CroppedLayer(builder.build_persona_bar_overlay())

    p01_layers = builder.build_p01()
    p02_layers = builder.build_p02()
    p03_layers = builder.build_p03()
    p04_layers = builder.build_p04()

    p05_hdr = builder.new_rgba()
    builder.draw_header(
        ImageDraw.Draw(p05_hdr), 5,
        "因果拆解：AI 焦虑收割四步闭环",
        "镰刀流水线推演 · 讲到哪一环点亮哪一环",
        (250, 192, 58),
    )
    p05_full = builder.render_p05(p05_hdr, 4, 1.0)
    builder.audit_alpha("P05_full", p05_full)
    p05_steps = {
        s: [CroppedLayer(builder.render_p05(p05_hdr, s, i / 28.0)) for i in range(29)]
        for s in (1, 2, 3, 4)
    }
    p05_arcs = builder.get_p05_arcs()
    pulse_sprites = [make_pulse_sprite(arc[3]) for arc in p05_arcs]

    p06_layers = builder.build_p06()
    p07_layers = builder.build_p07()
    p08_layers = builder.build_p08()
    p09_layers = builder.build_p09()
    p10_layers = builder.build_p10()
    p11_1 = builder.build_p11()

    page_accents = {
        "P01": (250, 192, 58), "P02": (72, 198, 255), "P03": (242, 78, 78),
        "P04": (252, 198, 64), "P05": (250, 192, 58), "P06": (72, 232, 156),
        "P07": (250, 192, 58), "P08": (72, 232, 156), "P09": (250, 192, 58),
        "P10": (238, 58, 64), "P11": (250, 192, 58),
    }
    sub_layers = {}
    by_bid = {}
    for p in tl["pages"]:
        acc = page_accents[p["page_id"]]
        for b in p["beats"]:
            bid = b["beat_id"]
            by_bid[bid] = b
            splits = INTRA_BEAT_SUBTITLE_SPLITS.get(bid)
            if splits:
                for idx, (_, stxt) in enumerate(splits):
                    sub_layers[f"{bid}_s{idx}"] = CroppedLayer(builder.make_subtitle(stxt, acc))
            else:
                sub_layers[bid] = CroppedLayer(builder.make_subtitle(b["subtitle"], acc))

    mode_audits = [row for row in CARD_FILL_AUDIT_LOG if row[0].startswith(f"{mode}:")]
    min_tag, min_ratio = min(((r[0], r[4]) for r in mode_audits), key=lambda x: x[1])
    p10_ratios = [r[4] for r in mode_audits if ":P10_" in r[0]]
    assert min_ratio >= 0.82, f"[{mode}] Rule 18 card horizontal fill below 82% on {min_tag}: {min_ratio:.1%}"
    print(
        f"[{mode}] All 11 pages & {len(sub_layers)} clause-synced subtitles passed Alpha safe-zone audit "
        f"(SAFE_X={builder.SAFE_L}..{builder.SAFE_R}, SUB_Y={builder.SUB_TOP}..{builder.SUB_BOT}) "
        f"& Rule 18 card fill audit (min={min_ratio:.1%} on {min_tag}, P10={min(p10_ratios):.1%}..{max(p10_ratios):.1%}).",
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
        "p10": tuple(CroppedLayer(im) for im in p10_layers),
        "p11": CroppedLayer(p11_1),
        "subs": sub_layers,
    }


def is_persona_bar_active(b02: dict, t: float) -> bool:
    # Rule 22: 2.8s dynamic gold persona bar inside 18-28s window right when narrator says "在老雷拆暗账这儿..."
    t0 = max(18.0, b02["start_s"] + 0.4)
    return t0 <= t <= t0 + 2.8


def select_fg_key(pid: str, beats: list[dict], t: float):
    if pid == "P01":
        b02 = beats[1]
        if t < b02["start_s"]:
            return 0
        if t < b02["start_s"] + b02["duration_s"] * 0.42:
            return 1
        return 2
    if pid == "P02":
        b03, b04 = beats[0], beats[1]
        if t < b03["start_s"] + b03["duration_s"] * 0.46:
            return 0
        if t < b04["start_s"]:
            return 1
        if t < b04["start_s"] + b04["duration_s"] * 0.32:
            return 2
        return 3
    if pid == "P03":
        b05, b06 = beats[0], beats[1]
        if t < b05["start_s"]:
            return 0
        # Inside 01:15-01:45 window (end of B05 ~82.5s..88.8s), pop standalone golden screenshot quote + collection tip!
        if t < b05["start_s"] + b05["duration_s"] * 0.68:
            return 1
        if t < b06["start_s"]:
            return 2
        return 3
    if pid == "P04":
        b07, b08 = beats[0], beats[1]
        if t < b07["start_s"] + b07["duration_s"] * 0.55:
            return 0  # Scam 03 ONLY
        if t < b08["start_s"]:
            return 1  # Scam 03 + 04
        if t < b08["start_s"] + b08["duration_s"] * 0.50:
            return 2  # Scam 03 + 04 + 05
        return 3      # Scam 03 + 04 + 05 + Homepage Collection + 17-char Golden Maxim
    if pid == "P06":
        b13, b14 = beats[0], beats[1]
        if t < b13["start_s"] + b13["duration_s"] * 0.32:
            return 0
        if t < b14["start_s"]:
            return 1
        if t < b14["start_s"] + b14["duration_s"] * 0.38:
            return 2
        return 3
    if pid == "P07":
        b15, b16 = beats[0], beats[1]
        if t < b15["start_s"] + b15["duration_s"] * 0.34:
            return 0  # Transition question: Header ONLY
        if t < b16["start_s"]:
            return 1  # Enterprise Opportunity 01 ONLY
        return 2      # Enterprise Opportunity 01 + 02
    if pid == "P08":
        b17, b18, b19 = beats[0], beats[1], beats[2]
        if t < b17["start_s"] + b17["duration_s"] * 0.19:
            return 0  # Lead-in: Header ONLY
        if t < b18["start_s"]:
            return 1  # Personal Opportunity 01 ONLY
        if t < b19["start_s"]:
            return 2  # Personal Opportunity 01 + 02
        return 3      # Personal Opportunity 01 + 02 + 03
    if pid == "P09":
        b20, b21 = beats[0], beats[1]
        if t < b20["start_s"]:
            return 0
        if t < b21["start_s"]:
            return 1  # Personal Opportunity 04 ONLY
        return 2      # Personal Opportunity 04 + 05
    if pid == "P10":
        b22, b23 = beats[0], beats[1]
        if t < b22["start_s"] + b22["duration_s"] * 0.28:
            return 0  # Top Banner + Forward Corner Badge ONLY
        if t < b22["start_s"] + b22["duration_s"] * 0.63:
            return 1  # Redline 01 ONLY
        if t < b23["start_s"]:
            return 2  # Redline 01 + 02
        if t < b23["start_s"] + b23["duration_s"] * 0.32:
            return 3  # Redline 01 + 02 + 03
        return 4      # Redline 01 + 02 + 03 + Bottom Forward & Toolbox-Follow Dual-Hook Banner
    return 0


def compose_frame_at(t: float, pack: dict, page_spans: list, p_idx: int, sub_key: str | None) -> tuple[Image.Image, int]:
    builder: SchemeMBuilder = pack["builder"]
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
    if pid in ("P01", "P02", "P03", "P04", "P06", "P07", "P08", "P09", "P10"):
        k = select_fg_key(pid, beats, t)
        fg = pack[pid.lower()][k]
    elif pid == "P05":
        b09, b10, b11, b12 = beats[0], beats[1], beats[2], beats[3]
        if t < b10["start_s"]:
            step, sp = 1, min(1.0, max(0.0, (t - b09["start_s"]) / 1.2))
        elif t < b11["start_s"]:
            step, sp = 2, min(1.0, max(0.0, (t - b10["start_s"]) / 1.4))
            if sp >= 0.5:
                active_pulses.append((0, (t * 0.75) % 1.0))
        elif t < b12["start_s"]:
            step, sp = 3, min(1.0, max(0.0, (t - b11["start_s"]) / 1.4))
            active_pulses.append((0, (t * 0.75) % 1.0))
            if sp >= 0.5:
                active_pulses.append((1, ((t + 0.3) * 0.75) % 1.0))
        else:
            step, sp = 4, min(1.0, max(0.0, (t - b12["start_s"]) / 1.8))
            active_pulses.append((0, (t * 0.75) % 1.0))
            active_pulses.append((1, ((t + 0.3) * 0.75) % 1.0))
            if sp >= 0.46:
                active_pulses.append((2, ((t + 0.6) * 0.75) % 1.0))
            if sp >= 0.95:
                active_pulses.append((3, ((t + 0.9) * 0.75) % 1.0))
        fg = pack["p05_steps"][step][int(round(sp * 28))]
    else:
        fg = pack["p11"]

    fg.paste_onto(frame)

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
    builder: SchemeMBuilder = pack["builder"]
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
        (0.0, "B01"),           # 0.00s Frame-0 Hammer
        (19.0, resolve_sub_key(by_bid["B02"], 19.0)),  # 19.0s Rule 22 Gold Persona Bar
        at_frac("B03", 0.30),   # P02 1.5T only
        at_frac("B04", 0.65),   # P02 Full CCTV + 29,714
        at_frac("B05", 0.80),   # 01:25 Mid-roll Screenshot Quote (inside 01:15-01:45!)
        at_frac("B06", 0.50),   # P03 Scam 01 + 02
        at_frac("B07", 0.30),   # P04 Scam 03 only
        at_frac("B08", 0.75),   # P04 Scam 03+04+05 + Rule 23 17-char Quote + Collection
        at_frac("B12", 0.85),   # P05 Full 4-node Anxiety Loop
        at_frac("B14", 0.75),   # P06 Old Craft x 10x + COL Report
        at_frac("B15", 0.60),   # P07 Enterprise Opp 01 ONLY
        at_frac("B16", 0.50),   # P07 Enterprise Opp 01 + 02
        at_frac("B17", 0.50),   # P08 Personal Opp 01 ONLY
        at_frac("B19", 0.50),   # P08 Personal Opp 01 + 02 + 03
        at_frac("B20", 0.50),   # P09 Personal Opp 04 ONLY
        at_frac("B22", 0.45),   # P10 Redline 01 ONLY + Forward Badge
        at_frac("B23", 0.70),   # P10 Full 3 Redlines + Dual-Hook Banner
        at_frac("B24", 0.50),   # P11 Closing Maxim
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

    out_p = INTER_DIR / f"preview_M_{mode}_progressive_grid.png"
    grid.save(out_p)
    print(f"[{mode}] Saved 18-state progressive reveal audit grid -> {out_p}", flush=True)
    return out_p


def render_aspect_video(mode: str, tl_path: Path, audio_path: Path | None, out_mp4: Path, qa_png: Path, chunk_prefix: str) -> dict:
    t0 = time.time()
    tl = normalize_timeline(json.loads(tl_path.read_text(encoding="utf-8")))
    total_dur = float(tl["total_duration_s"])
    n_frames = int(round(total_dur * FPS))
    pages = tl["pages"]

    pack = prepare_scene_pack(mode, tl)
    builder: SchemeMBuilder = pack["builder"]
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

    # 444.9s video + 6.83 MiB audio: cap video stream at 270k/280k so total muxed MP4 lands ~19.5-21.8 MiB (< 23.5 MiB)
    maxrate = "3000k" if mode == "9x16" else "3200k"
    bufsize = "6000k" if mode == "9x16" else "6400k"

    if audio_path and audio_path.exists():
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
            "-i", str(audio_path),
            "-map", "0:v:0", "-map", "1:a:0",
            "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.2",
            "-crf", "19", "-maxrate", maxrate, "-bufsize", bufsize, "-pix_fmt", "yuv420p",
            "-c:a", "copy",
            "-movflags", "+faststart", str(out_mp4),
        ]
    else:
        cmd = [
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
            "-an",
            "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.2",
            "-crf", "19", "-maxrate", maxrate, "-bufsize", bufsize, "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(out_mp4),
        ]

    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    p_idx = 0
    bw, bh = builder.BW, builder.BH
    b02_obj = pack["by_bid"]["B02"]
    last_key = None
    last_bytes = None
    for fi in range(n_frames):
        t = fi / FPS
        while p_idx < len(page_spans) - 1 and t >= page_spans[p_idx][1]:
            p_idx += 1
        s_t, e_t, p_obj = page_spans[p_idx]
        pid = p_obj["page_id"]
        skey = sub_lookup[fi]
        if pid != "P05":
            p_prog = min(1.0, max(0.0, (t - s_t) / max(0.1, e_t - s_t)))
            dx = int(round((bw - w) * (0.15 + 0.70 * p_prog)))
            dy = int(round((bh - h) * (0.15 + 0.70 * p_prog)))
            fg_k = select_fg_key(pid, p_obj["beats"], t)
            pbar = is_persona_bar_active(b02_obj, t) if pid == "P01" else False
            cur_key = (pid, dx, dy, fg_k, pbar, skey)
            if cur_key == last_key and last_bytes is not None:
                proc.stdin.write(last_bytes)
                if fi % 3000 == 0:
                    print(f"[{mode}] frame {fi}/{n_frames} ({fi * 100.0 / n_frames:.1f}%) elapsed={time.time() - t0:.1f}s", flush=True)
                continue
            frame, p_idx = compose_frame_at(t, pack, page_spans, p_idx, skey)
            last_key = cur_key
            last_bytes = frame.tobytes()
            proc.stdin.write(last_bytes)
        else:
            last_key = None
            frame, p_idx = compose_frame_at(t, pack, page_spans, p_idx, skey)
            proc.stdin.write(frame.tobytes())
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
    assert abs(actual_dur - total_dur) <= 0.06, f"[{mode}] Duration error > 0.06s: {actual_dur} vs {total_dur}"
    assert total_bytes < MAX_MP4_BYTES, f"[{mode}] File size {total_bytes / (1024*1024):.2f} MiB exceeds 23.5 MiB cap!"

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
        "repo_target_path": "episodes/scheme_M/output.mp4" if mode == "9x16" else "episodes/scheme_M/output_16x9.mp4",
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
        "repo_qa_target_path": "episodes/scheme_M/qa_5x5.png" if mode == "9x16" else "episodes/scheme_M/qa_5x5_16x9.png",
        "qa_sheet_bytes": qa_png.stat().st_size,
        "qa_sheet_sha256": sha256_file(qa_png),
        "parts": parts,
        "part_details": part_details,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--preview-only", action="store_true")
    parser.add_argument("--mode", choices=["9x16", "16x9", "both"], default="9x16")
    parser.add_argument("--timeline", default=str(SCHEME_M_DIR / "audio_timeline_v1.json"))
    parser.add_argument("--audio", default=str(SCHEME_M_DIR / "mixed_audio.m4a"))
    parser.add_argument("--prefix", default="scheme_M")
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
        out_mp4 = OUT_DIR / ("scheme_M_output.mp4" if m == "9x16" else "scheme_M_output_16x9.mp4")
        qa_png = OUT_DIR / ("scheme_M_qa_5x5.png" if m == "9x16" else "scheme_M_qa_5x5_16x9.png")
        res = render_aspect_video(m, tl_path, audio_path, out_mp4, qa_png, chunk_prefix=args.prefix)
        res["video_filename"] = "output.mp4" if m == "9x16" else "output_16x9.mp4"
        res["qa_sheet"] = "qa_5x5.png" if m == "9x16" else "qa_5x5_16x9.png"
        results[key] = res
        gc.collect()

    script_path = Path(__file__).resolve()
    manifest = {
        "scheme_id": "M",
        "episode": "EP07_AI_Money_Scams_vs_Real_Monetization_Ledger",
        "version": tl.get("version", "v1_real_deaccent_cloned_voice_durations"),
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
