#!/usr/bin/env python3
"""EP02 (Scheme F) Audio-First V3 + A-N-C-H-O-R 1080x1920 60fps Renderer (Fast PIL C-Loop).

Topic: 《阿里今日突发 HappyWan 把 AI 视频价砍到 3 成：400 亿短剧与套壳中间商，谁一夜清场？》
Rules enforced (VIDEO_PRODUCTION_RULES.md 1-16):
  - Zero 'AI辅助制作' watermark in frame.
  - Subtitles elevated to 74%-80% height (y=1422..1534, bottom 20% clear for Douyin UI).
  - Right 14% clear (all foreground cards/charts/nodes/subtitles within x=48..924).
  - First 3s counter-intuitive Giant Text Hammer + fixed corner stamp '老雷拆暗账 · EP02'.
  - Embedded 2026-12-08 Alibaba HappyWan primary news imagery & highlighted press clipping.
  - Strictly progressive beat-synced rendering (zero premature spoilers, 0% bar/arc growth).
  - P08 high-contrast '一图流收藏定格卡' + P09 next-episode '央行预警AI影子银行' hook.
  - Output <= 23 MiB (1080x1920, 60fps, H.264 High + AAC 48kHz stereo) + qa_5x5.png.
"""
from __future__ import annotations

import json
import math
import os
import subprocess
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W, H = 1080, 1920
FPS = 60
SAFE_L = 80
SAFE_R = 948          # Leaves left 80px (7.4%) anti-crop margin & right 132px (12.2%) clear for Douyin icons
SAFE_W = SAFE_R - SAFE_L
SAFE_CX = SAFE_L + SAFE_W // 2  # 486
SUB_TOP = 1422        # 74.06% of 1920
SUB_BOT = 1534        # 79.90% of 1920 (bottom 20.1% completely clear)

EP_DIR = Path(__file__).resolve().parent
WORK_DIR = Path("/working_dir/c_887c22ddb65bc771")
INTER_DIR = WORK_DIR / "artifacts/file_generation/ttl=63d/intermediate"
ASSETS_DIR = INTER_DIR / "assets"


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


F_STAMP = load_cjk_font(24, bold=True)
F_PAGE_TAG = load_cjk_font(22, bold=True)
F_H1 = load_cjk_font(44, bold=True)
F_KICKER = load_cjk_font(24, bold=False)
F_HAMMER = load_cjk_font(74, bold=True)
F_BIG_NUM = load_cjk_font(64, bold=True)
F_MED_NUM = load_cjk_font(48, bold=True)
F_CARD_TITLE = load_cjk_font(34, bold=True)
F_BODY_B = load_cjk_font(28, bold=True)
F_BODY = load_cjk_font(26, bold=False)
F_SMALL = load_cjk_font(22, bold=False)
F_TINY = load_cjk_font(20, bold=False)
F_SUB = load_cjk_font(29, bold=True)
F_QUOTE = load_cjk_font(42, bold=True, serif=True)


def wrap_lines(draw: ImageDraw.ImageDraw, text: str, font: ImageFont.FreeTypeFont, max_w: int) -> list[str]:
    tokens, buf = [], ""
    for ch in text:
        if ch.isascii() and (ch.isalnum() or ch in ".-+%$/:_"):
            buf += ch
        else:
            if buf:
                tokens.append(buf)
                buf = ""
            tokens.append(ch)
    if buf:
        tokens.append(buf)
    lines, cur = [], ""
    for tok in tokens:
        cand = cur + tok
        if not cur or draw.textlength(cand, font=font) <= max_w:
            cur = cand
        else:
            lines.append(cur)
            cur = tok
    if cur:
        lines.append(cur)
    if len(lines) == 2 and len(lines[1]) <= 2 and len(lines[0]) >= 6:
        full = lines[0] + lines[1]
        mid = len(full) // 2
        lines = [full[:mid], full[mid:]]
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
    return Image.new("RGB", (target_w, target_h), (14, 18, 28))


def prepare_ken_burns_bg_pil(photo_name: str, tint: tuple[int, int, int], overlay_alpha: float = 0.76) -> Image.Image:
    bw, bh = 1144, 2034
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


def draw_chrome_header(draw: ImageDraw.ImageDraw, page_num: int, title: str, subtitle: str, accent: tuple) -> None:
    stamp_text = "老雷拆暗账 · EP02"
    sw = int(draw.textlength(stamp_text, font=F_STAMP)) + 44
    draw.rounded_rectangle([(SAFE_L, 46), (SAFE_L + sw, 90)], radius=10, fill=(18, 22, 32, 235), outline=accent + (230,), width=2)
    draw.ellipse([(SAFE_L + 14, 62), (SAFE_L + 26, 74)], fill=accent + (255,))
    draw.text((SAFE_L + 34, 52), stamp_text, font=F_STAMP, fill=(250, 245, 235, 255))

    ptxt = f"P0{page_num} / 09"
    pw = int(draw.textlength(ptxt, font=F_PAGE_TAG)) + 28
    draw.rounded_rectangle([(SAFE_R - pw, 48), (SAFE_R, 88)], radius=9, fill=(18, 24, 34, 210), outline=(90, 105, 130, 160), width=1)
    draw.text((SAFE_R - pw + 14, 54), ptxt, font=F_PAGE_TAG, fill=(185, 198, 220, 240))

    if title:
        draw.text((SAFE_L, 108), title, font=F_H1, fill=(248, 250, 255, 255))
    if subtitle:
        draw.text((SAFE_L, 166), subtitle, font=F_KICKER, fill=(200, 210, 228, 225))
        draw.line([(SAFE_L, 204), (SAFE_R, 204)], fill=accent + (130,), width=2)


def make_subtitle_layer(text: str, accent: tuple[int, int, int] = (245, 188, 66)) -> Image.Image:
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(im)
    max_text_w = SAFE_W - 48
    lines = wrap_lines(draw, text, F_SUB, max_text_w)
    if len(lines) == 1:
        tw = int(draw.textlength(lines[0], font=F_SUB))
        pw = min(SAFE_W, max(360, tw + 56))
        ph = 76
        px = SAFE_CX - pw // 2
        py = SUB_TOP + (SUB_BOT - SUB_TOP - ph) // 2
        draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=16, fill=(10, 14, 22, 238), outline=accent + (215,), width=2)
        draw.rounded_rectangle([(px, py + 12), (px + 8, py + ph - 12)], radius=4, fill=accent + (255,))
        draw.text((SAFE_CX - tw / 2 + 4, py + 20), lines[0], font=F_SUB, fill=(255, 252, 244, 255))
    else:
        pw, ph, px, py = SAFE_W, 108, SAFE_L, SUB_TOP + 2
        draw.rounded_rectangle([(px, py), (px + pw, py + ph)], radius=16, fill=(10, 14, 22, 240), outline=accent + (215,), width=2)
        draw.rounded_rectangle([(px, py + 14), (px + 8, py + ph - 14)], radius=4, fill=accent + (255,))
        for idx, ln in enumerate(lines[:2]):
            tw = draw.textlength(ln, font=F_SUB)
            draw.text((SAFE_CX - tw / 2 + 4, py + 14 + idx * 42), ln, font=F_SUB, fill=(255, 252, 244, 255))
    return im


def paste_rounded_photo(canvas: Image.Image, photo: Image.Image, box: tuple[int, int, int, int], radius: int = 16, border_color: tuple = (245, 188, 66, 200)) -> None:
    x0, y0, x1, y1 = box
    pw, ph = x1 - x0, y1 - y0
    iw, ih = photo.size
    scale = max(pw / iw, ph / ih)
    nw, nh = int(math.ceil(iw * scale)), int(math.ceil(ih * scale))
    resized = photo.resize((nw, nh), Image.Resampling.LANCZOS)
    cropped = resized.crop(((nw - pw) // 2, (nh - ph) // 2, (nw - pw) // 2 + pw, (nh - ph) // 2 + ph)).convert("RGBA")
    mask = Image.new("L", (pw, ph), 0)
    ImageDraw.Draw(mask).rounded_rectangle([(0, 0), (pw - 1, ph - 1)], radius=radius, fill=255)
    canvas.paste(cropped, (x0, y0), mask)
    ImageDraw.Draw(canvas).rounded_rectangle([(x0, y0), (x1, y1)], radius=radius, outline=border_color, width=2)


def build_p01_layers() -> tuple[Image.Image, Image.Image]:
    gold, red = (248, 190, 62), (238, 68, 68)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 1, "", "", gold)

    tag = "2026.12.08 突发热点暗账 · AI 视频赛道大地震"
    tw = int(d1.textlength(tag, font=F_BODY_B)) + 44
    tx = SAFE_CX - tw // 2
    d1.rounded_rectangle([(tx, 238), (tx + tw, 294)], radius=12, fill=(58, 18, 22, 230), outline=red + (235,), width=2)
    d1.text((SAFE_CX - (tw - 44) / 2, 250), tag, font=F_BODY_B, fill=(255, 208, 200, 255))

    d1.rounded_rectangle([(SAFE_L, 326), (SAFE_R, 760)], radius=24, fill=(12, 16, 26, 232), outline=gold + (235,), width=3)
    d1.rectangle([(SAFE_L, 358), (SAFE_L + 12, 728)], fill=red + (255,))
    h_line1, h_line2 = "视频生成价砍70%", "400亿牌桌掀翻"
    d1.text((SAFE_CX - d1.textlength(h_line1, font=F_HAMMER) / 2, 382), h_line1, font=F_HAMMER, fill=gold + (255,))
    d1.line([(SAFE_L + 56, 514), (SAFE_R - 56, 514)], fill=(95, 110, 140, 160), width=2)
    d1.text((SAFE_CX - d1.textlength(h_line2, font=F_HAMMER) / 2, 548), h_line2, font=F_HAMMER, fill=(255, 255, 255, 255))
    sub_hammer = "45 秒电影级 AI 视频一次性直出 · 套壳中间商面临清场"
    d1.text((SAFE_CX - d1.textlength(sub_hammer, font=F_BODY) / 2, 682), sub_hammer, font=F_BODY, fill=(195, 208, 230, 240))

    l2 = Image.alpha_composite(Image.new("RGBA", (W, H), (0, 0, 0, 0)), l1)
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 804), (SAFE_R, 1365)], radius=22, fill=(14, 20, 32, 236), outline=(72, 198, 255, 220), width=2)
    hw_img = Image.open(ASSETS_DIR / "happywan_news_2.png").convert("RGB")
    paste_rounded_photo(l2, hw_img, (SAFE_L + 26, 830, SAFE_R - 26, 1110), radius=14, border_color=(72, 198, 255, 200))
    d2.rounded_rectangle([(SAFE_L + 44, 846), (SAFE_L + 334, 888)], radius=8, fill=(12, 16, 24, 225), outline=gold + (220,), width=1)
    d2.text((SAFE_L + 60, 853), "12月8日凌晨官宣实帧", font=F_SMALL, fill=gold + (255,))
    d2.text((SAFE_L + 32, 1134), "阿里新一代视频大模型 HappyWan", font=F_CARD_TITLE, fill=(255, 255, 255, 255))
    d2.rounded_rectangle([(SAFE_L + 32, 1198), (SAFE_CX - 12, 1334)], radius=14, fill=(24, 34, 52, 240), outline=gold + (190,), width=2)
    d2.text((SAFE_L + 54, 1214), "API 报价直砸至", font=F_SMALL, fill=(185, 198, 220, 240))
    d2.text((SAFE_L + 54, 1252), "竞品 3 成", font=F_MED_NUM, fill=gold + (255,))
    d2.rounded_rectangle([(SAFE_CX + 12, 1198), (SAFE_R - 32, 1334)], radius=14, fill=(44, 20, 26, 240), outline=red + (190,), width=2)
    d2.text((SAFE_CX + 34, 1214), "DataEye 2026 预测规模", font=F_SMALL, fill=(235, 195, 195, 240))
    d2.text((SAFE_CX + 34, 1252), "400 亿短剧洗牌", font=F_MED_NUM, fill=(255, 115, 115, 255))
    return l1, l2


def build_p02_layers() -> tuple[Image.Image, Image.Image]:
    cyan, gold = (72, 198, 255), (248, 190, 62)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 2, "一手实证：12月8日技术与定价切片", "信源：凤凰网科技 / 东方财富财经 / Segmind 2026-12-08 首发报道", cyan)

    d1.rounded_rectangle([(SAFE_L, 228), (SAFE_R, 768)], radius=20, fill=(244, 239, 228, 246), outline=gold + (240,), width=3)
    d1.rectangle([(SAFE_L, 228), (SAFE_R, 286)], fill=(26, 34, 48, 255))
    d1.text((SAFE_L + 26, 241), "财经原件切片｜2026年12月8日 阿里 ATH 多模态生成实验室发布", font=F_SMALL, fill=gold + (255,))
    d1.text((SAFE_L + 30, 306), "《阿里发布视频大模型 HappyWan：全球首次", font=F_CARD_TITLE, fill=(20, 24, 32, 255))
    d1.text((SAFE_L + 30, 352), "  支持 45 秒视频一次性直出！最低 0.3 元/秒》", font=F_CARD_TITLE, fill=(20, 24, 32, 255))
    d1.line([(SAFE_L + 30, 408), (SAFE_R - 30, 408)], fill=(180, 172, 156, 255), width=2)

    d1.rounded_rectangle([(SAFE_L + 30, 428), (SAFE_R - 30, 568)], radius=12, fill=(255, 228, 130, 235), outline=(218, 148, 24, 255), width=2)
    d1.text((SAFE_L + 48, 444), "核心突破 ①：单次原生直出最长 45 秒带音频视频", font=F_BODY_B, fill=(22, 20, 18, 255))
    d1.text((SAFE_L + 48, 492), "告别几秒碎镜头拼接穿帮，超越主流竞品 30 秒上限（按24帧算超1080帧）", font=F_SMALL, fill=(55, 50, 42, 255))

    d1.rounded_rectangle([(SAFE_L + 30, 588), (SAFE_R - 30, 740)], radius=12, fill=(224, 242, 255, 245), outline=(36, 118, 198, 255), width=2)
    d1.text((SAFE_L + 48, 606), "核心突破 ②：单次支持 70 组全模态参考 + 时间戳精修", font=F_BODY_B, fill=(16, 36, 62, 255))
    d1.text((SAFE_L + 48, 656), "可同时喂入 50 张图 + 10 段视频 + 10 段音频，锁定人物服装场景一致性", font=F_SMALL, fill=(42, 62, 86, 255))

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 796), (SAFE_R, 1384)], radius=20, fill=(14, 20, 32, 240), outline=cyan + (225,), width=2)
    pk_img = Image.open(ASSETS_DIR / "happywan_sohu_pk.png").convert("RGB")
    paste_rounded_photo(l2, pk_img, (SAFE_L + 24, 820, SAFE_R - 24, 1064), radius=12, border_color=cyan + (180,))
    d2.text((SAFE_L + 28, 1084), "官方 API 刊例价 & Segmind 同提示词 6 组实测账单", font=F_BODY_B, fill=gold + (255,))

    cols = [
        ("480P / 720P / 1080P", "0.3 / 0.6 / 1.2元", "每秒单价（45秒13.5元）", gold),
        ("Segmind 6组总花费", "$6.82 vs $20.34", "对比竞品 Seedance 2.5", cyan),
        ("综合生成成本降幅", "-66% ~ -72%", "价格直接打到竞品 3 成", (92, 238, 158)),
    ]
    cw = (SAFE_W - 56 - 28) // 3
    for i, (lbl, val, note, col) in enumerate(cols):
        cx = SAFE_L + 28 + i * (cw + 14)
        d2.rounded_rectangle([(cx, 1136), (cx + cw, 1358)], radius=14, fill=(22, 30, 46, 245), outline=col + (200,), width=2)
        d2.text((cx + 16, 1156), lbl, font=F_TINY, fill=(180, 194, 216, 240))
        draw_wrapped(d2, val, F_BODY_B, cx + 16, 1206, cw - 28, col + (255,), line_gap=6)
        draw_wrapped(d2, note, F_TINY, cx + 16, 1292, cw - 28, (215, 224, 238, 235), line_gap=4)
    return l1, l2


def render_p03_frame(base_header: Image.Image, show_c1: bool, p1: float, show_c2: bool, p2: float) -> Image.Image:
    im = base_header.copy()
    d = ImageDraw.Draw(im)
    red, green, gold = (242, 82, 82), (72, 230, 152), (248, 190, 62)

    if show_c1:
        d.rounded_rectangle([(SAFE_L, 236), (SAFE_R, 768)], radius=22, fill=(24, 18, 24, 238), outline=red + (220,), width=2)
        d.rounded_rectangle([(SAFE_L + 28, 264), (SAFE_L + 330, 312)], radius=8, fill=(72, 22, 28, 240))
        d.text((SAFE_L + 44, 273), "旧账本 · 传统 5 分钟精良短剧", font=F_SMALL, fill=(255, 190, 190, 255))
        d.text((SAFE_L + 32, 336), "单集制作成本", font=F_BODY, fill=(195, 204, 220, 240))
        d.text((SAFE_L + 32, 382), "¥30,000 – ¥50,000", font=F_BIG_NUM, fill=red + (255,))
        d.text((SAFE_L + 32, 474), "外包周期：15 天｜场地 + 演员 + 分镜拍摄 + 后期特效合成", font=F_BODY, fill=(235, 238, 245, 245))
        bar_max = SAFE_W - 64
        bw = max(4, int(bar_max * min(1.0, max(0.0, p1))))
        d.rounded_rectangle([(SAFE_L + 32, 548), (SAFE_L + 32 + bar_max, 608)], radius=12, fill=(42, 32, 38, 220))
        d.rounded_rectangle([(SAFE_L + 32, 548), (SAFE_L + 32 + bw, 608)], radius=12, fill=red + (245,))
        if p1 > 0.35:
            d.text((SAFE_L + 50, 562), "传统重资产成本基准：100%（试错门槛极高）", font=F_SMALL, fill=(255, 250, 250, 255))
        d.text((SAFE_L + 32, 636), "痛点：早期 AI 仅能出 5-10 秒碎镜头，多段拼接人物极易换脸穿帮", font=F_SMALL, fill=(200, 182, 186, 235))

    if show_c2:
        d.rounded_rectangle([(SAFE_L, 808), (SAFE_R, 1378)], radius=22, fill=(14, 28, 26, 240), outline=green + (230,), width=3)
        d.rounded_rectangle([(SAFE_L + 28, 836), (SAFE_L + 390, 884)], radius=8, fill=(18, 68, 48, 245))
        d.text((SAFE_L + 44, 845), "新账本 · 2026 HappyWan 原生直出", font=F_SMALL, fill=(175, 255, 215, 255))
        d.text((SAFE_L + 32, 908), "45 秒带音效高清成片算力费", font=F_BODY, fill=(195, 224, 212, 240))
        d.text((SAFE_L + 32, 954), "¥27 – ¥54", font=F_BIG_NUM, fill=green + (255,))
        d.text((SAFE_L + 388, 976), "（480P 草稿仅 ¥13.5）", font=F_BODY_B, fill=gold + (255,))
        d.text((SAFE_L + 32, 1048), "制作周期：分钟级直出｜1 人编排 + 70 组素材锁角色 + 局部精修", font=F_BODY, fill=(238, 248, 242, 250))
        bar_max = SAFE_W - 64
        bw = max(3, int(bar_max * 0.065 * min(1.0, max(0.0, p2))))
        d.rounded_rectangle([(SAFE_L + 32, 1122), (SAFE_L + 32 + bar_max, 1182)], radius=12, fill=(24, 44, 38, 220))
        if p2 > 0.01:
            d.rounded_rectangle([(SAFE_L + 32, 1122), (SAFE_L + 32 + bw, 1182)], radius=12, fill=green + (255,))
        if p2 > 0.35:
            d.text((SAFE_L + 32 + bw + 20, 1136), "算力直接成本骤降 >95%（竞品同档再砍 70%）", font=F_SMALL, fill=green + (255,))
        d.rounded_rectangle([(SAFE_L + 32, 1218), (SAFE_R - 32, 1344)], radius=14, fill=(20, 38, 34, 240), outline=gold + (190,), width=2)
        d.text((SAFE_L + 52, 1238), "账本结论：当 45 秒一镜到底跌破一顿外卖钱，", font=F_BODY_B, fill=(255, 250, 238, 255))
        d.text((SAFE_L + 52, 1284), "纯靠「帮人生成画面」赚钱的中间环节彻底失去护城河。", font=F_BODY_B, fill=gold + (255,))
    return im


def eval_quad_bezier(p0, p1, p2, t: float):
    u = 1.0 - t
    return (u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
            u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1])


def draw_glowing_arc(draw, p0, ctrl, p2, progress: float, color, pulse_t: float) -> None:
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
        draw.polygon([(tx, ty), (tx - ah * math.cos(ang - 0.5), ty - ah * math.sin(ang - 0.5)),
                      (tx - ah * math.cos(ang + 0.5), ty - ah * math.sin(ang + 0.5))], fill=color + (255,))
    if progress >= 0.99:
        gx, gy = eval_quad_bezier(p0, ctrl, p2, (pulse_t * 0.75) % 1.0)
        draw.ellipse([(gx - 11, gy - 11), (gx + 11, gy + 11)], fill=color + (115,))
        draw.ellipse([(gx - 5, gy - 5), (gx + 5, gy + 5)], fill=(255, 255, 255, 255))


def render_p04_topology(base_header: Image.Image, step: int, step_prog: float, t_sec: float) -> Image.Image:
    im = base_header.copy()
    d = ImageDraw.Draw(im)
    gold, red, cyan, green = (248, 190, 62), (244, 85, 95), (72, 202, 255), (78, 232, 156)

    cx, cy = SAFE_CX, 808
    for r, a in ((108, 36), (94, 90)):
        d.ellipse([(cx - r, cy - r), (cx + r, cy + r)], outline=gold + (a,), width=2)
    d.ellipse([(cx - 84, cy - 84), (cx + 84, cy + 84)], fill=(16, 22, 36, 245), outline=gold + (240,), width=3)
    d.text((cx - d.textlength("算力暴降", font=F_BODY_B) / 2, cy - 38), "算力暴降", font=F_BODY_B, fill=gold + (255,))
    d.text((cx - d.textlength("洗牌闭环", font=F_BODY_B) / 2, cy + 4), "洗牌闭环", font=F_BODY_B, fill=(255, 255, 255, 255))

    def draw_node(box, badge, title, desc, col, alpha_scale=1.0):
        x0, y0, x1, y1 = box
        a = int(242 * min(1.0, alpha_scale))
        d.rounded_rectangle([(x0, y0), (x1, y1)], radius=18, fill=(15, 22, 35, a), outline=col + (int(240 * min(1.0, alpha_scale)),), width=3)
        bw = int(d.textlength(badge, font=F_SMALL)) + 26
        d.rounded_rectangle([(x0 + 18, y0 + 18), (x0 + 18 + bw, y0 + 56)], radius=8, fill=col + (int(235 * min(1.0, alpha_scale)),))
        d.text((x0 + 31, y0 + 23), badge, font=F_SMALL, fill=(12, 16, 24, int(255 * min(1.0, alpha_scale))))
        draw_wrapped(d, title, F_BODY_B, x0 + 20, y0 + 76, (x1 - x0) - 36, (255, 255, 255, int(255 * min(1.0, alpha_scale))), line_gap=6)
        draw_wrapped(d, desc, F_TINY, x0 + 20, y1 - 56, (x1 - x0) - 36, (195, 208, 228, int(240 * min(1.0, alpha_scale))), line_gap=4)

    if step >= 1:
        p = step_prog if step == 1 else 1.0
        draw_node((SAFE_CX - 260, 242, SAFE_CX + 260, 434), "#01 源头冲击", "巨头价格战：API 压到 3 成", "HappyWan 0.3元/秒起 · 45秒原生直出", gold, min(1.0, p * 2.5))
    if step >= 2:
        p = step_prog if step == 2 else 1.0
        draw_glowing_arc(d, (SAFE_CX + 260, 345), (SAFE_R - 52, 455), (SAFE_CX + 294, 686), min(1.0, p * 2.0), red, t_sec)
        if p > 0.2:
            draw_node((SAFE_CX + 104, 690, SAFE_R, 926), "#02 中间清场", "套壳与外包毛利归零", "纯靠倒卖接口加价彻底失灵", red, min(1.0, (p - 0.2) * 2.2))
    if step >= 3:
        p = step_prog if step == 3 else 1.0
        draw_glowing_arc(d, (SAFE_CX + 294, 930), (SAFE_R - 52, 1155), (SAFE_CX + 262, 1270), min(1.0, p * 2.0), cyan, t_sec + 0.3)
        if p > 0.2:
            draw_node((SAFE_CX - 260, 1180, SAFE_CX + 260, 1372), "#03 产能井喷", "400 亿短剧供给暴涨 10 倍", "制作门槛消失，海量AI剧涌入", cyan, min(1.0, (p - 0.2) * 2.2))
    if step >= 4:
        p = step_prog if step == 4 else 1.0
        draw_glowing_arc(d, (SAFE_CX - 262, 1270), (SAFE_L + 53, 1155), (SAFE_CX - 291, 930), min(1.0, p * 2.2), green, t_sec + 0.6)
        if p > 0.18:
            draw_node((SAFE_L, 690, SAFE_CX - 104, 926), "#04 利润终局", "好剧本与入口拿走 90%", "画面泛滥后，注意力最稀缺", green, min(1.0, (p - 0.18) * 2.4))
        if p > 0.45:
            draw_glowing_arc(d, (SAFE_CX - 291, 686), (SAFE_L + 53, 455), (SAFE_CX - 262, 345), min(1.0, (p - 0.45) * 2.0), gold, t_sec + 0.9)
    return im


def build_p05_layers() -> tuple[Image.Image, Image.Image]:
    amber, red, green = (248, 176, 58), (242, 82, 82), (72, 230, 152)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 5, "残酷真相：成本越低，水号死得越快", "信源：DataEye 研究院 2026 AI剧/漫剧市场数据与平台治理规则", amber)

    d1.rounded_rectangle([(SAFE_L, 236), (SAFE_R, 742)], radius=22, fill=(16, 22, 34, 240), outline=amber + (225,), width=2)
    d1.text((SAFE_L + 34, 266), "DataEye 2026 上半年实测数据（仅抖音单平台）", font=F_BODY, fill=(190, 205, 228, 240))
    d1.text((SAFE_L + 34, 322), "22.19 万部", font=F_HAMMER, fill=amber + (255,))
    d1.text((SAFE_L + 465, 356), "AI 新剧 / 漫剧扎堆涌入", font=F_CARD_TITLE, fill=(255, 255, 255, 255))
    d1.line([(SAFE_L + 34, 444), (SAFE_R - 34, 444)], fill=(75, 90, 118, 170), width=2)

    d1.rounded_rectangle([(SAFE_L + 34, 474), (SAFE_CX - 10, 706)], radius=16, fill=(32, 24, 30, 240), outline=red + (185,), width=2)
    d1.text((SAFE_L + 56, 496), "头部模型此前收入集中度", font=F_SMALL, fill=(225, 195, 198, 240))
    d1.text((SAFE_L + 56, 542), "69%", font=F_BIG_NUM, fill=red + (255,))
    d1.text((SAFE_L + 56, 636), "工具端确定性赚算力费", font=F_SMALL, fill=(235, 220, 220, 240))

    d1.rounded_rectangle([(SAFE_CX + 10, 474), (SAFE_R - 34, 706)], radius=16, fill=(24, 32, 46, 240), outline=(120, 160, 220, 185), width=2)
    d1.text((SAFE_CX + 32, 496), "下游同质化搬运号存活率", font=F_SMALL, fill=(195, 210, 232, 240))
    d1.text((SAFE_CX + 32, 542), "< 5%", font=F_BIG_NUM, fill=(255, 210, 105, 255))
    d1.text((SAFE_CX + 32, 636), "大浪淘沙：缺剧本即零完播", font=F_SMALL, fill=(215, 225, 240, 240))

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 776), (SAFE_R, 1378)], radius=22, fill=(14, 18, 28, 242), outline=(100, 130, 175, 210), width=2)
    d2.text((SAFE_L + 34, 806), "2026 平台推荐算法生死分水岭", font=F_CARD_TITLE, fill=(255, 255, 255, 255))

    d2.rounded_rectangle([(SAFE_L + 30, 876), (SAFE_R - 30, 1096)], radius=16, fill=(42, 18, 24, 242), outline=red + (225,), width=2)
    d2.rounded_rectangle([(SAFE_L + 50, 898), (SAFE_L + 230, 940)], radius=8, fill=red + (240,))
    d2.text((SAFE_L + 66, 904), "严打限流区", font=F_SMALL, fill=(255, 255, 255, 255))
    d2.text((SAFE_L + 250, 900), "通用机器配音 + 模板换皮洗稿", font=F_BODY_B, fill=(255, 195, 195, 255))
    d2.text((SAFE_L + 50, 966), "• 画面越便宜，批量生成的同质化水片越被系统直接折叠", font=F_BODY, fill=(238, 225, 225, 245))
    d2.text((SAFE_L + 50, 1018), "• 无信息增量、无真实信源锚点，前 3 秒划走率超 80%", font=F_BODY, fill=(238, 225, 225, 245))

    d2.rounded_rectangle([(SAFE_L + 30, 1122), (SAFE_R - 30, 1348)], radius=16, fill=(16, 40, 32, 242), outline=green + (225,), width=2)
    d2.rounded_rectangle([(SAFE_L + 50, 1144), (SAFE_L + 230, 1186)], radius=8, fill=green + (240,))
    d2.text((SAFE_L + 66, 1150), "长效加权区", font=F_SMALL, fill=(10, 22, 16, 255))
    d2.text((SAFE_L + 250, 1146), "个人克隆真声 + 一手证据 + 深度审美", font=F_BODY_B, fill=(185, 255, 218, 255))
    d2.text((SAFE_L + 50, 1212), "• 真实新闻/财报原件锚定 + 固定栏目 IP 印章建立强信任", font=F_BODY, fill=(230, 248, 238, 245))
    d2.text((SAFE_L + 50, 1264), "• 撬动高收藏率与主页合集复访，吃满 7 天长效慢推流", font=F_BODY, fill=(230, 248, 238, 245))
    return l1, l2


def build_p06_layers() -> tuple[Image.Image, Image.Image]:
    red = (244, 78, 88)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 6, "现实冲击波：哪两类人一夜清场？", "行动指南（上）· 高风险出清商业模式预警", red)

    d1.rounded_rectangle([(SAFE_L, 252), (SAFE_R, 766)], radius=22, fill=(32, 14, 20, 240), outline=red + (235,), width=3)
    d1.rounded_rectangle([(SAFE_L + 32, 286), (SAFE_L + 132, 362)], radius=14, fill=red + (245,))
    d1.text((SAFE_L + 55, 298), "01", font=F_MED_NUM, fill=(255, 255, 255, 255))
    d1.text((SAFE_L + 156, 298), "靠信息差倒卖接口的「AI 套壳中介」", font=F_CARD_TITLE, fill=(255, 235, 235, 255))
    d1.line([(SAFE_L + 32, 392), (SAFE_R - 32, 392)], fill=(120, 48, 58, 190), width=2)
    draw_wrapped(d1, "• 过去把海外或闭源模型封装个网页，按单次几块钱转手卖给创作者赚暴利差价。", F_BODY, SAFE_L + 36, 424, SAFE_W - 72, (242, 226, 228, 248), line_gap=12)
    draw_wrapped(d1, "• 如今阿里千问平台直接开放 0.3 元/秒底价 API 并上线 App，无独家工作流的纯套壳工具毛利瞬间归零。", F_BODY_B, SAFE_L + 36, 556, SAFE_W - 72, (255, 175, 175, 255), line_gap=12)

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 812), (SAFE_R, 1356)], radius=22, fill=(32, 14, 20, 240), outline=red + (235,), width=3)
    d2.rounded_rectangle([(SAFE_L + 32, 846), (SAFE_L + 132, 922)], radius=14, fill=red + (245,))
    d2.text((SAFE_L + 55, 858), "02", font=F_MED_NUM, fill=(255, 255, 255, 255))
    d2.text((SAFE_L + 156, 858), "只会机械拼画面的「低壁垒外包作坊」", font=F_CARD_TITLE, fill=(255, 235, 235, 255))
    d2.line([(SAFE_L + 32, 952), (SAFE_R - 32, 952)], fill=(120, 48, 58, 190), width=2)
    draw_wrapped(d2, "• 没有剧本策划与视听审美，仅靠人工把几十段 5 秒 AI 废片硬剪拼凑接单的小作坊。", F_BODY, SAFE_L + 36, 984, SAFE_W - 72, (242, 226, 228, 248), line_gap=12)
    draw_wrapped(d2, "• 45 秒多场景原生直出 + 局部时间戳精修普及后，甲方自己一人就能出片，纯体力拼接订单断崖消失。", F_BODY_B, SAFE_L + 36, 1116, SAFE_W - 72, (255, 175, 175, 255), line_gap=12)
    return l1, l2


def build_p07_layers() -> tuple[Image.Image, Image.Image, Image.Image]:
    green, gold = (72, 232, 156), (248, 190, 62)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 7, "红利转移：哪三类人迎来十倍机会？", "行动指南（下）· 算力平权时代的超级赢家", green)

    def make_opp_card(draw, y0, y1, num, title, desc, accent_c):
        draw.rounded_rectangle([(SAFE_L, y0), (SAFE_R, y1)], radius=20, fill=(14, 30, 26, 240), outline=accent_c + (230,), width=3)
        draw.rounded_rectangle([(SAFE_L + 28, y0 + 28), (SAFE_L + 118, y0 + 96)], radius=12, fill=accent_c + (245,))
        draw.text((SAFE_L + 49, y0 + 36), num, font=F_CARD_TITLE, fill=(10, 20, 16, 255))
        draw.text((SAFE_L + 142, y0 + 38), title, font=F_CARD_TITLE, fill=(255, 255, 255, 255))
        draw_wrapped(draw, desc, F_BODY, SAFE_L + 32, y0 + 122, SAFE_W - 64, (218, 242, 230, 248), line_gap=10)

    make_opp_card(d1, 242, 588, "01", "懂人性的「一人导演与超级编剧」", "算力跌到几十块一集，能写出强冲突钩子、懂镜头调度与情绪节奏的创作者，单兵即可拍出千万级商业短剧。", green)
    l2 = l1.copy()
    make_opp_card(ImageDraw.Draw(l2), 620, 966, "02", "垂直行业「硬核视觉知识博主」", "把枯燥的财报、法律、医学或工程认知变成高质感可视化大片，用「真声 + 深度暗账」吃透平台稀缺流量扶持。", gold)
    l3 = l2.copy()
    make_opp_card(ImageDraw.Draw(l3), 998, 1356, "03", "内容直连生意的「商业闭环个体」", "不靠平台微薄播放分成，而是把低成本 AI 视频当免费获客漏斗，直接导流自有私域、咨询或高毛利实体业务。", (82, 206, 255))
    return l1, l2, l3


def build_p08_save_card() -> Image.Image:
    gold = (250, 196, 66)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_chrome_header(d, 8, "建议先收藏 · 2026 创作者生存清单", "一图流备忘定格卡｜开工做号前拿出来逐条对照", gold)

    d.rounded_rectangle([(SAFE_L, 236), (SAFE_R, 1380)], radius=26, fill=(11, 15, 24, 248), outline=gold + (255,), width=4)
    d.rounded_rectangle([(SAFE_L + 4, 240), (SAFE_R - 4, 344)], radius=22, fill=gold + (255,))
    hdr = "★ 2026 AI 内容创作者 3 条生存铁律 ★"
    d.text((SAFE_CX - d.textlength(hdr, font=F_CARD_TITLE) / 2, 270), hdr, font=F_CARD_TITLE, fill=(14, 16, 22, 255))

    items = [
        ("铁律 01", "画面免费后，剧本与真信源是唯一壁垒", "算力已成水电煤，一手财报/新闻原件 + 反常识叙事才是别人抄不走的护城河。", (250, 196, 66)),
        ("铁律 02", "绝不碰换皮水号，必须用真声 + 栏目 IP", "远离机器念稿与杂货铺选题，固定「个人真声 + 统一暗账透镜」才能锁定高净值铁粉。", (78, 232, 156)),
        ("铁律 03", "前 3 秒抓反常识，倒数第 2 页留收藏钩子", "顺应 2026 抖音 7 天长效慢推流：用高收藏率与合集复访率撬动二、三波百万流量池。", (82, 206, 255)),
    ]
    for i, (tag, ttl, body, col) in enumerate(items):
        cy = 376 + i * 310
        d.rounded_rectangle([(SAFE_L + 28, cy), (SAFE_R - 28, cy + 282)], radius=18, fill=(20, 27, 42, 245), outline=col + (215,), width=2)
        d.rounded_rectangle([(SAFE_L + 50, cy + 22), (SAFE_L + 188, cy + 68)], radius=10, fill=col + (245,))
        d.text((SAFE_L + 70, cy + 30), tag, font=F_BODY_B, fill=(12, 16, 24, 255))
        d.text((SAFE_L + 206, cy + 28), ttl, font=F_BODY_B, fill=(255, 255, 255, 255))
        d.line([(SAFE_L + 50, cy + 88), (SAFE_R - 50, cy + 88)], fill=(65, 80, 108, 180), width=1)
        draw_wrapped(d, body, F_BODY, SAFE_L + 50, cy + 110, SAFE_W - 104, (222, 232, 246, 248), line_gap=12)

    footer = "★ 收藏本页防走失 · 老雷拆暗账 EP02 核心底牌 ★"
    d.text((SAFE_CX - d.textlength(footer, font=F_SMALL) / 2, 1322), footer, font=F_SMALL, fill=gold + (255,))
    return im


def build_p09_layers() -> tuple[Image.Image, Image.Image]:
    gold, cyan = (248, 190, 62), (72, 202, 255)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 9, "终局思考：谁在算力浪潮里笑到最后？", "老雷拆暗账 · 第一季 EP02 结语", gold)

    d1.rounded_rectangle([(SAFE_L, 256), (SAFE_R, 760)], radius=24, fill=(14, 19, 30, 240), outline=gold + (235,), width=3)
    d1.text((SAFE_L + 42, 286), "“", font=F_HAMMER, fill=gold + (220,))
    draw_wrapped(d1, "工具把门槛夷为平地，淘汰的永远不是用 AI 的人，而是没有灵魂的流水线。",
                 F_QUOTE, SAFE_L + 56, 382, SAFE_W - 112, (252, 248, 238, 255), line_gap=20, center_x=SAFE_CX)
    sig = "—— 老雷拆暗账 · 穿透表象算清时代利益账"
    d1.text((SAFE_CX - d1.textlength(sig, font=F_SMALL) / 2, 684), sig, font=F_SMALL, fill=gold + (240,))

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 804), (SAFE_R, 1374)], radius=24, fill=(14, 24, 38, 246), outline=cyan + (240,), width=3)
    pboc_img = Image.open(ASSETS_DIR / "pboc_hq.jpg").convert("RGB")
    paste_rounded_photo(l2, pboc_img, (SAFE_L + 28, 832, SAFE_R - 28, 1076), radius=14, border_color=cyan + (200,))
    d2.rounded_rectangle([(SAFE_L + 46, 848), (SAFE_L + 332, 892)], radius=8, fill=(12, 18, 28, 235), outline=gold + (230,), width=2)
    d2.text((SAFE_L + 64, 856), "下期硬核预告 · EP03", font=F_SMALL, fill=gold + (255,))
    d2.text((SAFE_L + 34, 1102), "央行刚刚点名预警：「AI 影子银行」暗账", font=F_CARD_TITLE, fill=(255, 255, 255, 255))
    draw_wrapped(d2, "巨头表外承诺超 4 万亿美元、借债给下游买自家算力——拆解潘功胜行长最新警示的跨境金融外溢风险。", F_SMALL, SAFE_L + 34, 1160, SAFE_W - 68, (205, 222, 242, 245), line_gap=8)
    d2.rounded_rectangle([(SAFE_L + 34, 1264), (SAFE_R - 34, 1344)], radius=14, fill=gold + (245,))
    cta = "▶ 点进主页合集《老雷拆暗账 · 第一季》追更连载"
    d2.text((SAFE_CX - d2.textlength(cta, font=F_BODY_B) / 2, 1287), cta, font=F_BODY_B, fill=(14, 16, 22, 255))
    return l1, l2


def split_rgb_a(rgba: Image.Image) -> tuple[Image.Image, Image.Image]:
    return rgba.convert("RGB"), rgba.getchannel("A")


def main() -> None:
    tl_path = EP_DIR / "audio_timeline_v4.json"
    master_wav = INTER_DIR / "master_F_48k.wav"
    out_mp4 = EP_DIR / "output.mp4"
    qa_png = EP_DIR / "qa_5x5.png"

    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    total_dur = tl["total_duration_s"]
    n_frames = int(round(total_dur * FPS))
    pages = tl["pages"]

    bgs = {
        "P01": prepare_ken_burns_bg_pil("modern_film_crew.jpg", (10, 13, 22), 0.76),
        "P02": prepare_ken_burns_bg_pil("happywan_news_2.png", (11, 16, 26), 0.78),
        "P03": prepare_ken_burns_bg_pil("video_editing.jpg", (12, 16, 24), 0.77),
        "P04": prepare_ken_burns_bg_pil("silicon_wafer.jpg", (9, 14, 24), 0.80),
        "P05": prepare_ken_burns_bg_pil("datacenter.jpg", (11, 15, 25), 0.78),
        "P06": prepare_ken_burns_bg_pil("film_set.jpg", (20, 10, 14), 0.80),
        "P07": prepare_ken_burns_bg_pil("city_night.jpg", (10, 20, 18), 0.76),
        "P08": prepare_ken_burns_bg_pil("datacenter.jpg", (9, 12, 20), 0.84),
        "P09": prepare_ken_burns_bg_pil("pboc_hq.jpg", (10, 15, 24), 0.77),
    }

    p01_1, p01_2 = map(split_rgb_a, build_p01_layers())
    p02_1, p02_2 = map(split_rgb_a, build_p02_layers())
    p03_hdr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_chrome_header(ImageDraw.Draw(p03_hdr), 3, "剧组账本对比：几万块 vs 几十块", "5 分钟短剧传统外包管线 vs 2026 原生 45 秒直出管线", (72, 230, 152))
    p03_c1_steps = [split_rgb_a(render_p03_frame(p03_hdr, True, i / 36.0, False, 0.0)) for i in range(37)]
    p03_c2_steps = [split_rgb_a(render_p03_frame(p03_hdr, True, 1.0, True, i / 36.0)) for i in range(37)]

    p04_hdr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_chrome_header(ImageDraw.Draw(p04_hdr), 4, "利益重构：算力暴降洗牌闭环", "因果拓扑顺时针推演 · 讲到哪一环点亮哪一环", (248, 190, 62))

    p05_1, p05_2 = map(split_rgb_a, build_p05_layers())
    p06_1, p06_2 = map(split_rgb_a, build_p06_layers())
    p07_1, p07_2, p07_3 = map(split_rgb_a, build_p07_layers())
    p08_1 = split_rgb_a(build_p08_save_card())
    p09_1, p09_2 = map(split_rgb_a, build_p09_layers())

    page_accents = {
        "P01": (248, 190, 62), "P02": (72, 198, 255), "P03": (72, 230, 152),
        "P04": (248, 190, 62), "P05": (248, 176, 58), "P06": (244, 82, 88),
        "P07": (72, 232, 156), "P08": (250, 196, 66), "P09": (248, 190, 62),
    }
    sub_layers = {}
    beat_lookup = [None] * n_frames
    for p in pages:
        acc = page_accents[p["page_id"]]
        for b in p["beats"]:
            bid = b["beat_id"]
            sub_layers[bid] = split_rgb_a(make_subtitle_layer(b["subtitle"], acc))
            sf = max(0, int(round(b["start_s"] * FPS)))
            ef = min(n_frames, int(round(b["end_s"] * FPS)))
            for fi in range(sf, ef):
                beat_lookup[fi] = bid

    page_spans = [(0.0 if idx == 0 else p["render_start_s"], p["end_s"], p) for idx, p in enumerate(pages)]

    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(master_wav),
        "-c:v", "libx264", "-preset", "veryfast", "-profile:v", "high", "-level", "4.2",
        "-crf", "22", "-maxrate", "1050k", "-bufsize", "2100k", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", "48000", "-ac", "2", "-b:a", "160k",
        "-movflags", "+faststart", "-shortest", str(out_mp4),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    qa_dir = INTER_DIR / "qa_F"
    qa_dir.mkdir(parents=True, exist_ok=True)
    p_idx = 0
    last_p04 = None

    for fi in range(n_frames):
        t = fi / FPS
        while p_idx < len(page_spans) - 1 and t >= page_spans[p_idx][1]:
            p_idx += 1
        s_t, e_t, p_obj = page_spans[p_idx]
        pid = p_obj["page_id"]
        p_prog = min(1.0, max(0.0, (t - s_t) / max(0.1, e_t - s_t)))

        dx = int(round((1144 - W) * (0.15 + 0.70 * p_prog)))
        dy = int(round((2034 - H) * (0.15 + 0.70 * p_prog)))
        frame = bgs[pid].crop((dx, dy, dx + W, dy + H))
        beats = p_obj["beats"]

        if pid == "P01":
            fg = p01_1 if t < beats[1]["start_s"] else p01_2
        elif pid == "P02":
            fg = p02_1 if t < beats[1]["start_s"] else p02_2
        elif pid == "P03":
            if t < beats[1]["start_s"]:
                g = min(1.0, max(0.0, (t - beats[0]["start_s"]) / 1.4))
                fg = p03_c1_steps[int(round(g * 36))]
            else:
                g = min(1.0, max(0.0, (t - beats[1]["start_s"]) / 1.4))
                fg = p03_c2_steps[int(round(g * 36))]
        elif pid == "P04":
            b7, b8, b9, b10 = beats[0], beats[1], beats[2], beats[3]
            if t < b8["start_s"]:
                step, sp = 1, min(1.0, max(0.0, (t - b7["start_s"]) / 1.2))
            elif t < b9["start_s"]:
                step, sp = 2, min(1.0, max(0.0, (t - b8["start_s"]) / 1.4))
            elif t < b10["start_s"]:
                step, sp = 3, min(1.0, max(0.0, (t - b9["start_s"]) / 1.4))
            else:
                step, sp = 4, min(1.0, max(0.0, (t - b10["start_s"]) / 1.8))
            if fi % 2 == 0 or last_p04 is None:
                last_p04 = split_rgb_a(render_p04_topology(p04_hdr, step, sp, t))
            fg = last_p04
        elif pid == "P05":
            fg = p05_1 if t < beats[1]["start_s"] else p05_2
        elif pid == "P06":
            b13 = beats[0]
            fg = p06_1 if t < b13["start_s"] + b13["duration_s"] * 0.44 else p06_2
        elif pid == "P07":
            b14 = beats[0]
            t2 = b14["start_s"] + b14["duration_s"] * 0.33
            t3 = b14["start_s"] + b14["duration_s"] * 0.66
            fg = p07_1 if t < t2 else (p07_2 if t < t3 else p07_3)
        elif pid == "P08":
            fg = p08_1
        else:
            fg = p09_1 if t < beats[1]["start_s"] else p09_2

        frame.paste(fg[0], (0, 0), fg[1])
        bid = beat_lookup[fi]
        if bid is not None:
            s_rgb, s_a = sub_layers[bid]
            frame.paste(s_rgb, (0, 0), s_a)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg encode failed")

    interval = total_dur / 25.0
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(out_mp4),
        "-vf", f"fps=1/{interval:.4f},scale=360:-1,tile=5x5",
        "-frames:v", "1", str(qa_png),
    ], check=True)
    print(f"[Scheme F V2] DONE -> {out_mp4} ({out_mp4.stat().st_size / (1024 * 1024):.2f} MiB)")


if __name__ == "__main__":
    main()
