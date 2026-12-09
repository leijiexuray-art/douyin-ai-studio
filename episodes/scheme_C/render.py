#!/usr/bin/env python3
"""Scheme C V3 Audio-First + A-N-C-H-O-R 1080x1920 60fps Renderer (Fast PIL C-Loop).

Topic: 《卖爆了却狂亏：切开网红爆款与平台补贴暗账》
Fixes & Rules enforced (VIDEO_PRODUCTION_RULES.md 1-16 + feedback.json C_1796659550600):
  - Fixes 00:39 pending note: speaks & titles '看这张流量抽水闭环' directly (no '顺时针' prefix).
  - Subtitles elevated to 74%-80% height (y=1422..1534, bottom 20% clear for Douyin UI).
  - Right 14% clear (all foreground cards/charts/nodes/subtitles within x=48..924).
  - First 3s counter-intuitive Giant Text Hammer ('日卖3000杯 / 日净利<400元') + '老雷拆暗账 · 实体暗账'.
  - Adds P08 high-contrast '一图流收藏定格卡' + P09 unit economics closing & collection hook.
  - Zero 'AI辅助制作' watermark, zero premature spoilers, <= 23 MiB 1080x1920 60fps MP4 + qa_5x5.png.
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
SAFE_L = 48
SAFE_R = 924
SAFE_W = SAFE_R - SAFE_L
SAFE_CX = SAFE_L + SAFE_W // 2  # 486
SUB_TOP = 1422
SUB_BOT = 1534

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
F_H1 = load_cjk_font(43, bold=True)
F_KICKER = load_cjk_font(23, bold=False)
F_HAMMER = load_cjk_font(72, bold=True)
F_BIG_NUM = load_cjk_font(62, bold=True)
F_MED_NUM = load_cjk_font(46, bold=True)
F_CARD_TITLE = load_cjk_font(33, bold=True)
F_BODY_B = load_cjk_font(28, bold=True)
F_BODY = load_cjk_font(25, bold=False)
F_SMALL = load_cjk_font(22, bold=False)
F_TINY = load_cjk_font(20, bold=False)
F_SUB = load_cjk_font(29, bold=True)
F_QUOTE = load_cjk_font(40, bold=True, serif=True)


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


def draw_wrapped(draw, text, font, x, y, max_w, fill, line_gap=10, center_x=None) -> int:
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
        return im.crop(((nw - target_w) // 2, (nh - target_h) // 2, (nw - target_w) // 2 + target_w, (nh - target_h) // 2 + target_h))
    return Image.new("RGB", (target_w, target_h), (12, 16, 24))


def prepare_ken_burns_bg_pil(photo_name: str, tint: tuple[int, int, int], overlay_alpha: float = 0.78) -> Image.Image:
    bw, bh = 1144, 2034
    base = load_cover_image(ASSETS_DIR / photo_name, bw, bh).filter(ImageFilter.GaussianBlur(radius=1.8))
    arr = np.asarray(base, dtype=np.float32)
    lum = 0.299 * arr[:, :, 0] + 0.587 * arr[:, :, 1] + 0.114 * arr[:, :, 2]
    arr = 0.62 * arr + 0.38 * np.stack([lum, lum, lum], axis=-1)
    tint_arr = np.array(tint, dtype=np.float32).reshape((1, 1, 3))
    arr = arr * (1.0 - overlay_alpha) + tint_arr * overlay_alpha
    ys = np.linspace(0.0, 1.0, bh, dtype=np.float32).reshape((bh, 1, 1))
    vig = np.where(ys < 0.16, 0.72 + 0.28 * (ys / 0.16), 1.0)
    vig = np.where(ys > 0.74, vig * (1.0 - 0.42 * ((ys - 0.74) / 0.26)), vig)
    return Image.fromarray(np.clip(arr * vig, 0, 255).astype(np.uint8), "RGB")


def draw_chrome_header(draw: ImageDraw.ImageDraw, page_num: int, title: str, subtitle: str, accent: tuple) -> None:
    stamp_text = "老雷拆暗账 · 实体暗账"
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
    gold, red, cyan = (248, 190, 62), (242, 78, 82), (72, 202, 255)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 1, "", "", gold)

    barista = Image.open(ASSETS_DIR / "c_barista_clean.jpg").convert("RGB")
    paste_rounded_photo(l1, barista, (SAFE_L, 224, SAFE_R, 560), radius=18, border_color=gold + (215,))
    d1.rounded_rectangle([(SAFE_L + 20, 242), (SAFE_L + 332, 286)], radius=8, fill=(14, 18, 26, 228), outline=red + (220,), width=1)
    d1.text((SAFE_L + 38, 249), "● 现场纪实 · 爆单茶饮档口", font=F_SMALL, fill=(255, 210, 210, 255))

    d1.rounded_rectangle([(SAFE_L, 588), (SAFE_R, 1020)], radius=24, fill=(12, 16, 26, 238), outline=gold + (240,), width=3)
    d1.rectangle([(SAFE_L, 618), (SAFE_L + 12, 990)], fill=red + (255,))
    h1, h2 = "日卖 3,000 杯", "日净利 < 400 元"
    d1.text((SAFE_CX - d1.textlength(h1, font=F_HAMMER) / 2, 628), h1, font=F_HAMMER, fill=cyan + (255,))
    d1.line([(SAFE_L + 56, 756), (SAFE_R - 56, 756)], fill=(85, 102, 130, 170), width=2)
    d1.text((SAFE_CX - d1.textlength(h2, font=F_HAMMER) / 2, 788), h2, font=F_HAMMER, fill=red + (255,))
    sub = "打票机连轴转十几个小时 · 月底算账甚至不够交下月房租"
    d1.text((SAFE_CX - d1.textlength(sub, font=F_SMALL) / 2, 938), sub, font=F_SMALL, fill=(200, 212, 232, 240))

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 1054), (SAFE_R, 1368)], radius=20, fill=(16, 24, 38, 242), outline=cyan + (220,), width=2)
    d2.text((SAFE_L + 32, 1084), "2026 现制茶饮与外卖补贴大战底牌", font=F_CARD_TITLE, fill=gold + (255,))
    draw_wrapped(d2, "核心追问：消费者付出的每一杯钱，究竟流进了谁的口袋？切开三巨头与上市茶饮最新财报，拆穿「卖爆却狂亏」的利益锁链。", F_BODY, SAFE_L + 32, 1148, SAFE_W - 64, (228, 236, 248, 248), line_gap=12)
    return l1, l2


def build_p02_layers() -> tuple[Image.Image, Image.Image]:
    cyan, red, green = (72, 202, 255), (242, 82, 86), (72, 232, 156)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 2, "三巨头烧钱停火，平台率先扭亏", "信源：汇丰研究测算（2026-11-30）× 美团 2026Q3 财报（2026-11-27）", cyan)

    riders = Image.open(ASSETS_DIR / "c_riders_clean.jpg").convert("RGB")
    paste_rounded_photo(l1, riders, (SAFE_L, 224, SAFE_R, 520), radius=18, border_color=cyan + (200,))

    d1.rounded_rectangle([(SAFE_L, 548), (SAFE_R, 826)], radius=20, fill=(26, 16, 22, 240), outline=red + (225,), width=2)
    d1.text((SAFE_L + 30, 574), "汇丰研究测算 / 21财经报道（2026-11-30）", font=F_SMALL, fill=(245, 185, 190, 240))
    d1.text((SAFE_L + 30, 622), "补贴战全行业合计亏损：", font=F_BODY_B, fill=(255, 255, 255, 255))
    d1.text((SAFE_L + 30, 672), "-1,730 亿元", font=F_BIG_NUM, fill=red + (255,))
    d1.text((SAFE_L + 30, 764), "美团 + 阿里 + 京东营销费激增 1,568 亿元后，2026 下半年同步退补", font=F_SMALL, fill=(215, 205, 210, 240))

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 856), (SAFE_R, 1372)], radius=20, fill=(14, 26, 36, 244), outline=green + (230,), width=3)
    d2.text((SAFE_L + 30, 884), "财报原件实证｜美团（03690.HK）2026Q3 季报", font=F_SMALL, fill=cyan + (255,))
    d2.text((SAFE_L + 30, 932), "佣金 + 在线营销服务收入", font=F_BODY, fill=(198, 214, 232, 240))
    d2.text((SAFE_L + 30, 976), "434.0 亿元", font=F_BIG_NUM, fill=(255, 214, 92, 255))
    d2.text((SAFE_L + 430, 1004), "（单季总营收 1,155.6 亿 +21.1%）", font=F_SMALL, fill=(210, 224, 242, 240))
    d2.line([(SAFE_L + 30, 1084), (SAFE_R - 30, 1084)], fill=(58, 92, 112, 180), width=2)
    d2.text((SAFE_L + 30, 1112), "退补后单季净利润（去年同期亏损 -186.3 亿）", font=F_SMALL, fill=(195, 235, 215, 240))
    d2.text((SAFE_L + 30, 1158), "+20.7 亿元", font=F_BIG_NUM, fill=green + (255,))
    d2.text((SAFE_L + 30, 1256), "营销开支占比由 35.9% 骤降至 23.4%：平台收缩补贴率先上岸", font=F_BODY, fill=(235, 246, 240, 245))
    return l1, l2


def build_p03_layers() -> tuple[Image.Image, Image.Image]:
    cyan, red, gold = (72, 202, 255), (242, 82, 86), (248, 190, 62)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 3, "总部靠卖原料旱涝保收，门店承压", "信源：蜜雪集团 2026 中报（02097.HK）× 瑞幸咖啡 2026Q3 财报", gold)

    d1.rounded_rectangle([(SAFE_L, 236), (SAFE_R, 826)], radius=22, fill=(14, 24, 38, 242), outline=cyan + (230,), width=3)
    d1.text((SAFE_L + 32, 266), "财报原件实证｜蜜雪集团（02097.HK）2026 中期报告", font=F_SMALL, fill=cyan + (255,))
    d1.text((SAFE_L + 32, 320), "2026 上半年总营收：", font=F_BODY, fill=(205, 218, 236, 240))
    d1.text((SAFE_L + 300, 308), "152.16 亿元", font=F_MED_NUM, fill=(255, 255, 255, 255))
    d1.line([(SAFE_L + 32, 388), (SAFE_R - 32, 388)], fill=(62, 88, 122, 180), width=2)
    d1.text((SAFE_L + 32, 418), "向加盟商销售商品与设备收入占比", font=F_BODY, fill=(195, 214, 236, 240))
    d1.text((SAFE_L + 32, 470), "97.3%", font=F_HAMMER, fill=gold + (255,))
    d1.text((SAFE_L + 330, 504), "高达 147.98 亿元来自卖原料设备", font=F_BODY_B, fill=(240, 246, 255, 250))
    d1.rounded_rectangle([(SAFE_L + 32, 608), (SAFE_R - 32, 786)], radius=16, fill=(22, 34, 52, 245), outline=gold + (185,), width=2)
    draw_wrapped(d1, "商业本质：品牌总部本质是「供应链工厂」——无论终端门店赚不赚钱，只要还开门进货，总部就能稳赚供应链毛利（30%~33%）。", F_BODY, SAFE_L + 50, 634, SAFE_W - 100, (235, 242, 252, 248), line_gap=10)

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 864), (SAFE_R, 1372)], radius=22, fill=(32, 16, 22, 244), outline=red + (235,), width=3)
    d2.text((SAFE_L + 32, 894), "退补冲击实证｜瑞幸咖啡 2026Q3 业绩报告（2026-11-03）", font=F_SMALL, fill=(255, 185, 190, 245))
    d2.text((SAFE_L + 32, 948), "外卖补贴退潮后 · 自营门店同店销售增长率", font=F_BODY, fill=(235, 215, 220, 245))
    d2.text((SAFE_L + 32, 1002), "-11.1%", font=F_HAMMER, fill=red + (255,))
    d2.text((SAFE_L + 365, 1036), "（上年补贴高峰期为 +14.3%）", font=F_BODY_B, fill=(255, 215, 215, 245))
    draw_wrapped(d2, "残酷现实：当平台收回低价补贴券，靠补贴撑起的单店虚假爆单量立刻大幅回落，高房租与人工全压在一线加盟商肩上。", F_BODY, SAFE_L + 32, 1152, SAFE_W - 64, (242, 226, 228, 248), line_gap=10)
    return l1, l2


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
    cyan, gold, green, red = (72, 202, 255), (248, 190, 62), (72, 232, 156), (244, 78, 86)

    cx, cy = SAFE_CX, 808
    for r, a in ((108, 36), (94, 90)):
        d.ellipse([(cx - r, cy - r), (cx + r, cy + r)], outline=gold + (a,), width=2)
    d.ellipse([(cx - 84, cy - 84), (cx + 84, cy + 84)], fill=(16, 22, 36, 246), outline=gold + (245,), width=3)
    d.text((cx - d.textlength("流量抽水", font=F_BODY_B) / 2, cy - 38), "流量抽水", font=F_BODY_B, fill=gold + (255,))
    d.text((cx - d.textlength("闭环", font=F_BODY_B) / 2, cy + 4), "闭环", font=F_BODY_B, fill=(255, 255, 255, 255))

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
        draw_node((226, 242, 746, 434), "起点 · 终端流水", "门店爆单：每杯 19 元进账", "外卖活动凑单爆量，账面流水热闹非凡", cyan, min(1.0, p * 2.5))
    if step >= 2:
        p = step_prog if step == 2 else 1.0
        draw_glowing_arc(d, (746, 345), (868, 455), (780, 686), min(1.0, p * 2.0), gold, t_sec)
        if p > 0.2:
            draw_node((592, 690, 922, 926), "#01 流量平台", "先抽走 34.8%", "技术佣金 + 强制买流 + 骑手配送", gold, min(1.0, (p - 0.2) * 2.2))
    if step >= 3:
        p = step_prog if step == 3 else 1.0
        draw_glowing_arc(d, (780, 930), (868, 1155), (748, 1270), min(1.0, p * 2.0), green, t_sec + 0.3)
        if p > 0.2:
            draw_node((226, 1180, 746, 1372), "#02 品牌总部", "再抽走 24.7% 供应链税", "原材料 + 包材设备加价绑定供应", green, min(1.0, (p - 0.2) * 2.2))
    if step >= 4:
        p = step_prog if step == 4 else 1.0
        draw_glowing_arc(d, (224, 1270), (105, 1155), (195, 930), min(1.0, p * 2.2), red, t_sec + 0.6)
        if p > 0.18:
            draw_node((50, 690, 380, 926), "#03 一线门店", "硬扛 40%+ 净亏 0.81元", "房租人工刚性 + 满减补贴分摊", red, min(1.0, (p - 0.18) * 2.4))
    if step >= 5:
        p = step_prog
        draw_glowing_arc(d, (195, 686), (105, 455), (224, 345), min(1.0, p * 2.0), red, t_sec + 0.9)
        if p > 0.35:
            d.rounded_rectangle([(52, 482), (334, 566)], radius=12, fill=(68, 16, 22, 246), outline=red + (245,), width=2)
            d.text((72, 496), "#04 死循环反噬", font=F_SMALL, fill=(255, 210, 210, 255))
            d.text((72, 528), "被迫买流冲单 · 越卖越亏", font=F_TINY, fill=(255, 155, 155, 255))
    return im


def render_p05_waterfall(base_header: Image.Image, step: int, prog: float) -> Image.Image:
    im = base_header.copy()
    d = ImageDraw.Draw(im)
    cyan, gold, red = (72, 202, 255), (248, 190, 62), (244, 78, 86)

    cup = Image.open(ASSETS_DIR / "c_milktea_clean.jpg").convert("RGB")
    paste_rounded_photo(im, cup, (SAFE_L, 226, 456, 466), radius=16, border_color=gold + (200,))
    d.rounded_rectangle([(478, 226), (SAFE_R, 466)], radius=16, fill=(18, 24, 38, 242), outline=gold + (220,), width=2)
    d.text((502, 248), "第一财经实测账单样本", font=F_SMALL, fill=gold + (255,))
    d.text((502, 290), "标价 19.00 元外卖奶茶", font=F_BODY_B, fill=(255, 255, 255, 255))
    d.text((502, 340), "扣完补贴与平台履约后：", font=F_SMALL, fill=(195, 208, 228, 240))
    d.text((502, 380), "门店实收 5.99 元", font=F_CARD_TITLE, fill=cyan + (255,))

    bar_w = SAFE_W - 64
    d.rounded_rectangle([(SAFE_L, 492), (SAFE_R, 616)], radius=16, fill=(14, 22, 34, 238), outline=cyan + (190,), width=2)
    d.text((SAFE_L + 28, 510), "终端菜单标价（流水起点 100%）", font=F_SMALL, fill=(205, 220, 240, 240))
    d.text((SAFE_R - 178, 504), "19.00 元", font=F_CARD_TITLE, fill=cyan + (255,))
    d.rounded_rectangle([(SAFE_L + 28, 558), (SAFE_L + 28 + bar_w, 592)], radius=8, fill=cyan + (235,))

    cuts = [
        ("① 扣商家满减补贴分摊（占比 33.7%）", "-6.40 元", 0.337, gold, 640),
        ("② 扣平台佣金与骑手配送费（占比 34.8%）", "-6.61 元", 0.348, (250, 132, 68), 792),
        ("③ 扣总部原料包材 4.70 + 房租人工 2.10", "-6.80 元", 0.358, red, 944),
    ]
    max_idx = 2 if step == 1 else 3
    for idx in range(max_idx):
        lbl, val, ratio, col, cy = cuts[idx]
        p = min(1.0, max(0.0, prog)) if ((step == 1 and idx < 2) or (step == 2 and idx == 2)) else 1.0
        d.rounded_rectangle([(SAFE_L, cy), (SAFE_R, cy + 130)], radius=16, fill=(18, 20, 30, 240), outline=col + (210,), width=2)
        d.text((SAFE_L + 28, cy + 18), lbl, font=F_BODY_B, fill=(244, 246, 252, 255))
        d.text((SAFE_R - 178, cy + 14), val, font=F_CARD_TITLE, fill=col + (255,))
        d.rounded_rectangle([(SAFE_L + 28, cy + 74), (SAFE_L + 28 + bar_w, cy + 108)], radius=8, fill=(36, 42, 56, 220))
        fill_w = max(4, int(bar_w * ratio * p))
        d.rounded_rectangle([(SAFE_L + 28, cy + 74), (SAFE_L + 28 + fill_w, cy + 108)], radius=8, fill=col + (245,))

    if step >= 2 and prog > 0.35:
        d.rounded_rectangle([(SAFE_L, 1104), (SAFE_R, 1372)], radius=20, fill=(44, 14, 20, 246), outline=red + (245,), width=3)
        d.text((SAFE_L + 32, 1134), "单杯最终真实净利润（Unit Economics）", font=F_BODY, fill=(255, 205, 208, 245))
        d.text((SAFE_L + 32, 1184), "-0.81 元 / 杯", font=F_BIG_NUM, fill=red + (255,))
        d.text((SAFE_L + 458, 1208), "卖 1,000 杯倒贴 810 元！", font=F_BODY_B, fill=gold + (255,))
        d.text((SAFE_L + 32, 1298), "真相：热闹的爆单流水只是过路财神，门店成了平台与总部的免息提款机。", font=F_SMALL, fill=(248, 232, 234, 245))
    return im


def build_p06_layers() -> tuple[Image.Image, Image.Image]:
    red, gold, green = (244, 78, 86), (248, 190, 62), (72, 232, 156)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 6, "一年闭店超 11 万家，监管重拳出手", "信源：窄门餐眼 2026H1 监测 × 国家市场监管总局 2026.06 公告", red)

    d1.rounded_rectangle([(SAFE_L, 232), (SAFE_CX - 12, 462)], radius=18, fill=(32, 16, 22, 242), outline=red + (225,), width=2)
    d1.text((SAFE_L + 26, 258), "过去一年全国茶饮闭店数", font=F_SMALL, fill=(240, 195, 200, 240))
    d1.text((SAFE_L + 26, 308), "> 11.0 万家", font=F_MED_NUM, fill=red + (255,))
    d1.text((SAFE_L + 26, 396), "全国现存总量回落至 38.91 万家", font=F_TINY, fill=(215, 195, 200, 235))

    d1.rounded_rectangle([(SAFE_CX + 12, 232), (SAFE_R, 462)], radius=18, fill=(28, 22, 18, 242), outline=gold + (225,), width=2)
    d1.text((SAFE_CX + 38, 258), "连锁品牌门店规模收缩面", font=F_SMALL, fill=(240, 222, 190, 240))
    d1.text((SAFE_CX + 38, 308), "62.0%", font=F_MED_NUM, fill=gold + (255,))
    d1.text((SAFE_CX + 38, 396), "全行业年度闭店率高达 16.2%", font=F_TINY, fill=(225, 215, 195, 235))

    d1.rounded_rectangle([(SAFE_L, 488), (SAFE_R, 826)], radius=18, fill=(14, 20, 32, 240), outline=(90, 110, 145, 200), width=2)
    d1.text((SAFE_L + 28, 512), "全国重点监测茶饮品牌生存矩阵（每格代表 1% 品牌样本）", font=F_SMALL, fill=(210, 222, 240, 245))
    gx0, gy0 = SAFE_L + 36, 562
    cell_w, cell_h = 72, 16
    for r in range(10):
        for c in range(10):
            idx = r * 10 + c
            col = red if idx < 16 else (gold if idx < 62 else green)
            cx = gx0 + c * (cell_w + 8)
            cy = gy0 + r * (cell_h + 6)
            d1.rounded_rectangle([(cx, cy), (cx + cell_w, cy + cell_h)], radius=4, fill=col + (225,))
    d1.text((SAFE_L + 36, 788), "● 红：已闭店出清 16%    ● 黄：门店净收缩 46%    ● 绿：稳健存活 38%", font=F_TINY, fill=(210, 220, 236, 240))

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 856), (SAFE_R, 1372)], radius=20, fill=(16, 24, 38, 245), outline=(72, 202, 255, 230), width=3)
    d2.text((SAFE_L + 30, 884), "政策重拳｜国家市场监管总局 2026 年 6 月公开征求意见", font=F_SMALL, fill=(72, 202, 255, 255))
    d2.text((SAFE_L + 30, 930), "《外卖平台补贴行为规范十条》直击内卷", font=F_CARD_TITLE, fill=(255, 255, 255, 255))

    d2.rounded_rectangle([(SAFE_L + 28, 998), (SAFE_R - 28, 1156)], radius=14, fill=(36, 18, 24, 242), outline=red + (210,), width=2)
    d2.text((SAFE_L + 48, 1018), "监管红线 #01：严禁长期大额补贴恶性竞争", font=F_BODY_B, fill=(255, 195, 195, 255))
    d2.text((SAFE_L + 48, 1072), "明确平台不得通过长期非理性低价补贴排挤和限制正常市场价格秩序。", font=F_SMALL, fill=(238, 224, 226, 245))

    d2.rounded_rectangle([(SAFE_L + 28, 1180), (SAFE_R - 28, 1344)], radius=14, fill=(36, 18, 24, 242), outline=gold + (210,), width=2)
    d2.text((SAFE_L + 48, 1200), "监管红线 #02：严禁强制商家分摊补贴成本", font=F_BODY_B, fill=gold + (255,))
    d2.text((SAFE_L + 48, 1254), "不得变相捆绑流量强迫中小商户参加满减，更不得将补贴转嫁给商户与骑手。", font=F_SMALL, fill=(242, 236, 222, 245))
    return l1, l2


def build_p07_layers() -> tuple[Image.Image, Image.Image]:
    red, green = (244, 78, 86), (72, 232, 156)
    l1 = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d1 = ImageDraw.Draw(l1)
    draw_chrome_header(d1, 7, "行业洗牌：谁受冲击 vs 谁迎机会？", "2026 实体与餐饮经营者生存分水岭", green)

    d1.rounded_rectangle([(SAFE_L, 236), (SAFE_R, 774)], radius=22, fill=(32, 14, 20, 242), outline=red + (235,), width=3)
    d1.rounded_rectangle([(SAFE_L + 28, 264), (SAFE_L + 236, 314)], radius=10, fill=red + (245,))
    d1.text((SAFE_L + 48, 274), "谁将受冲击", font=F_BODY_B, fill=(255, 255, 255, 255))
    d1.text((SAFE_L + 258, 274), "两类高危经营模式首当其冲", font=F_BODY_B, fill=(255, 200, 200, 255))

    d1.rounded_rectangle([(SAFE_L + 28, 342), (SAFE_R - 28, 534)], radius=14, fill=(44, 20, 28, 240), outline=(140, 58, 68, 200), width=1)
    d1.text((SAFE_L + 48, 364), "01  迷信「日销千单」盲目加盟的创业新手", font=F_BODY_B, fill=(255, 245, 245, 255))
    draw_wrapped(d1, "只看表面排队流水、不算扣完补贴后的真实毛利，极易在 12 个月内亏光几十万加盟本金。", F_SMALL, SAFE_L + 48, 418, SAFE_W - 96, (235, 215, 218, 245), line_gap=8)

    d1.rounded_rectangle([(SAFE_L + 28, 556), (SAFE_R - 28, 746)], radius=14, fill=(44, 20, 28, 240), outline=(140, 58, 68, 200), width=1)
    d1.text((SAFE_L + 48, 578), "02  靠低价满减买流量维系的纯外卖档口", font=F_BODY_B, fill=(255, 245, 245, 255))
    draw_wrapped(d1, "毫无自然复购与品牌溢价，一旦平台退补或停止投流，订单立刻断崖归零。", F_SMALL, SAFE_L + 48, 632, SAFE_W - 96, (235, 215, 218, 245), line_gap=8)

    l2 = l1.copy()
    d2 = ImageDraw.Draw(l2)
    d2.rounded_rectangle([(SAFE_L, 806), (SAFE_R, 1372)], radius=22, fill=(14, 30, 26, 244), outline=green + (235,), width=3)
    d2.rounded_rectangle([(SAFE_L + 28, 834), (SAFE_L + 236, 884)], radius=10, fill=green + (245,))
    d2.text((SAFE_L + 48, 844), "谁将迎机会", font=F_BODY_B, fill=(10, 22, 16, 255))
    d2.text((SAFE_L + 258, 844), "两大长期主义确定性赢家", font=F_BODY_B, fill=(185, 255, 220, 255))

    d2.rounded_rectangle([(SAFE_L + 28, 912), (SAFE_R - 28, 1118)], radius=14, fill=(18, 42, 36, 240), outline=(58, 138, 102, 200), width=1)
    d2.text((SAFE_L + 48, 934), "01  锁死社区与写字楼私域复购的精品独立店", font=F_BODY_B, fill=(255, 255, 255, 255))
    draw_wrapped(d2, "跳出平台竞价买流泥潭，靠口碑产品与熟客社群复购守住 20%+ 真实净利率。", F_SMALL, SAFE_L + 48, 988, SAFE_W - 96, (218, 242, 230, 245), line_gap=8)

    d2.rounded_rectangle([(SAFE_L + 28, 1140), (SAFE_R - 28, 1344)], radius=14, fill=(18, 42, 36, 240), outline=(58, 138, 102, 200), width=1)
    d2.text((SAFE_L + 48, 1162), "02  高周转数字化供应链 & 算清真实 UE 的经营者", font=F_BODY_B, fill=(255, 255, 255, 255))
    draw_wrapped(d2, "深耕原料直采与集约化出品效率，每一单上线前先算清盈亏平衡红线。", F_SMALL, SAFE_L + 48, 1216, SAFE_W - 96, (218, 242, 230, 245), line_gap=8)
    return l1, l2


def build_p08_save_card() -> Image.Image:
    gold = (250, 196, 66)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_chrome_header(d, 8, "建议先收藏 · 实体开店保命清单", "一图流备忘定格卡｜签加盟合同或上活动前逐条对照", gold)

    d.rounded_rectangle([(SAFE_L, 236), (SAFE_R, 1380)], radius=26, fill=(11, 15, 24, 248), outline=gold + (255,), width=4)
    d.rounded_rectangle([(SAFE_L + 4, 240), (SAFE_R - 4, 344)], radius=22, fill=gold + (255,))
    hdr = "★ 2026 实体与餐饮开店 3 条保命铁律 ★"
    d.text((SAFE_CX - d.textlength(hdr, font=F_CARD_TITLE) / 2, 270), hdr, font=F_CARD_TITLE, fill=(14, 16, 22, 255))

    items = [
        ("铁律 01", "只认实收单价，绝不迷信账面流水", "扣完满减补贴、平台佣金与买流费后，到手实收毛利率低于 55% 的活动一律不接。", (250, 196, 66)),
        ("铁律 02", "签约前先查「供应链税」与真实闭店率", "问清总部强制采购包材原料加价率，实地蹲点 3 家老店工作日晚高峰真实出杯量。", (78, 232, 156)),
        ("铁律 03", "外卖只当引流漏斗，利润必须锁在私域", "用外卖首单把周边 1.5 公里熟客沉淀进企微社群与小程序自提，拿回终端定价权。", (82, 206, 255)),
    ]
    for i, (tag, ttl, body, col) in enumerate(items):
        cy = 376 + i * 310
        d.rounded_rectangle([(SAFE_L + 28, cy), (SAFE_R - 28, cy + 282)], radius=18, fill=(20, 27, 42, 245), outline=col + (215,), width=2)
        d.rounded_rectangle([(SAFE_L + 50, cy + 22), (SAFE_L + 188, cy + 68)], radius=10, fill=col + (245,))
        d.text((SAFE_L + 70, cy + 30), tag, font=F_BODY_B, fill=(12, 16, 24, 255))
        d.text((SAFE_L + 206, cy + 28), ttl, font=F_BODY_B, fill=(255, 255, 255, 255))
        d.line([(SAFE_L + 50, cy + 88), (SAFE_R - 50, cy + 88)], fill=(65, 80, 108, 180), width=1)
        draw_wrapped(d, body, F_BODY, SAFE_L + 50, cy + 110, SAFE_W - 104, (222, 232, 246, 248), line_gap=12)

    footer = "★ 收藏本页防踩坑 · 老雷拆暗账 实体商业底牌 ★"
    d.text((SAFE_CX - d.textlength(footer, font=F_SMALL) / 2, 1322), footer, font=F_SMALL, fill=gold + (255,))
    return im


def build_p09_closing() -> Image.Image:
    gold, cyan = (248, 190, 62), (72, 202, 255)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    draw_chrome_header(d, 9, "泡沫散去：算清每一单真实利润", "老雷拆暗账 · 实体单店生存铁律落版", gold)

    d.rounded_rectangle([(SAFE_L, 244), (SAFE_R, 594)], radius=22, fill=(14, 22, 36, 242), outline=cyan + (225,), width=2)
    t0 = "实体单店生存第一性公式（Unit Economics）"
    d.text((SAFE_CX - d.textlength(t0, font=F_BODY_B) / 2, 276), t0, font=F_BODY_B, fill=cyan + (255,))
    f1 = "单杯真实净利 ="
    f2 = "实收净额 - 原料包材 - 平台履约 - 房租人工折旧 > 0"
    d.text((SAFE_CX - d.textlength(f1, font=F_CARD_TITLE) / 2, 348), f1, font=F_CARD_TITLE, fill=(255, 255, 255, 255))
    d.text((SAFE_CX - d.textlength(f2, font=F_BODY_B) / 2, 412), f2, font=F_BODY_B, fill=gold + (255,))
    note = "没有正向单杯利润的「爆单」，本质是用自有本金替平台与总部买单"
    d.text((SAFE_CX - d.textlength(note, font=F_SMALL) / 2, 514), note, font=F_SMALL, fill=(195, 208, 228, 240))

    d.rounded_rectangle([(SAFE_L, 634), (SAFE_R, 1146)], radius=24, fill=(18, 22, 32, 246), outline=gold + (245,), width=3)
    q_hdr = "守住终端定价权"
    d.text((SAFE_CX - d.textlength(q_hdr, font=F_BIG_NUM) / 2, 686), q_hdr, font=F_BIG_NUM, fill=gold + (255,))
    draw_wrapped(d, "“当烧钱换规模的流量泡沫彻底散去，算清每一单真实利润，才是商业唯一的活路。”",
                 F_QUOTE, SAFE_L + 52, 816, SAFE_W - 104, (252, 248, 238, 255), line_gap=18, center_x=SAFE_CX)
    src = "信源核验：美团2026Q3 / 蜜雪2026中报 / 瑞幸2026Q3 / 窄门餐眼 / 第一财经"
    d.text((SAFE_CX - d.textlength(src, font=F_TINY) / 2, 1084), src, font=F_TINY, fill=(170, 185, 210, 230))

    d.rounded_rectangle([(SAFE_L, 1196), (SAFE_R, 1356)], radius=18, fill=gold + (245,))
    cta1 = "▶ 点进主页合集《老雷拆暗账 · 第一季》"
    cta2 = "每晚 19:30 日更 · 带你穿透表象算清时代利益暗账"
    d.text((SAFE_CX - d.textlength(cta1, font=F_CARD_TITLE) / 2, 1222), cta1, font=F_CARD_TITLE, fill=(14, 16, 22, 255))
    d.text((SAFE_CX - d.textlength(cta2, font=F_SMALL) / 2, 1290), cta2, font=F_SMALL, fill=(32, 34, 42, 255))
    return im


def split_rgb_a(rgba: Image.Image) -> tuple[Image.Image, Image.Image]:
    return rgba.convert("RGB"), rgba.getchannel("A")


def main() -> None:
    tl_path = EP_DIR / "audio_timeline_v3.json"
    master_wav = INTER_DIR / "master_C_48k.wav"
    out_mp4 = EP_DIR / "output.mp4"
    qa_png = EP_DIR / "qa_5x5.png"

    tl = json.loads(tl_path.read_text(encoding="utf-8"))
    total_dur = tl["total_duration_s"]
    n_frames = int(round(total_dur * FPS))
    pages = tl["pages"]

    bgs = {
        "P01": prepare_ken_burns_bg_pil("c_barista_clean.jpg", (10, 14, 22), 0.78),
        "P02": prepare_ken_burns_bg_pil("c_riders_clean.jpg", (10, 16, 26), 0.78),
        "P03": prepare_ken_burns_bg_pil("retail_street.jpg", (12, 16, 26), 0.78),
        "P04": prepare_ken_burns_bg_pil("city_night.jpg", (9, 14, 24), 0.81),
        "P05": prepare_ken_burns_bg_pil("tea_shop.jpg", (12, 15, 24), 0.80),
        "P06": prepare_ken_burns_bg_pil("retail_street.jpg", (18, 11, 16), 0.81),
        "P07": prepare_ken_burns_bg_pil("c_barista_clean.jpg", (10, 18, 18), 0.79),
        "P08": prepare_ken_burns_bg_pil("city_night.jpg", (9, 12, 20), 0.84),
        "P09": prepare_ken_burns_bg_pil("city_night.jpg", (10, 15, 24), 0.78),
    }

    p01_1, p01_2 = map(split_rgb_a, build_p01_layers())
    p02_1, p02_2 = map(split_rgb_a, build_p02_layers())
    p03_1, p03_2 = map(split_rgb_a, build_p03_layers())

    p04_hdr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_chrome_header(ImageDraw.Draw(p04_hdr), 4, "利益链解剖：流量抽水闭环", "每杯 19 元终端流水的真实去向 · 逐节点因果推演", (248, 190, 62))

    p05_hdr = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw_chrome_header(ImageDraw.Draw(p05_hdr), 5, "层层扒皮后，每卖一杯倒贴 0.81 元", "第一财经 19 元外卖奶茶实测拆账瀑布图", (244, 78, 86))
    p05_s1 = [split_rgb_a(render_p05_waterfall(p05_hdr, 1, i / 36.0)) for i in range(37)]
    p05_s2 = [split_rgb_a(render_p05_waterfall(p05_hdr, 2, i / 36.0)) for i in range(37)]

    p06_1, p06_2 = map(split_rgb_a, build_p06_layers())
    p07_1, p07_2 = map(split_rgb_a, build_p07_layers())
    p08_1 = split_rgb_a(build_p08_save_card())
    p09_1 = split_rgb_a(build_p09_closing())

    page_accents = {
        "P01": (248, 190, 62), "P02": (72, 202, 255), "P03": (248, 190, 62),
        "P04": (248, 190, 62), "P05": (244, 78, 86), "P06": (244, 78, 86),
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
            fg = p03_1 if t < beats[1]["start_s"] else p03_2
        elif pid == "P04":
            b7, b8, b9, b10 = beats[0], beats[1], beats[2], beats[3]
            b10_mid = b10["start_s"] + b10["duration_s"] * 0.48
            if t < b8["start_s"]:
                step, sp = 1, min(1.0, max(0.0, (t - b7["start_s"]) / 1.2))
            elif t < b9["start_s"]:
                step, sp = 2, min(1.0, max(0.0, (t - b8["start_s"]) / 1.3))
            elif t < b10["start_s"]:
                step, sp = 3, min(1.0, max(0.0, (t - b9["start_s"]) / 1.3))
            elif t < b10_mid:
                step, sp = 4, min(1.0, max(0.0, (t - b10["start_s"]) / 1.4))
            else:
                step, sp = 5, min(1.0, max(0.0, (t - b10_mid) / 1.4))
            if fi % 2 == 0 or last_p04 is None:
                last_p04 = split_rgb_a(render_p04_topology(p04_hdr, step, sp, t))
            fg = last_p04
        elif pid == "P05":
            if t < beats[1]["start_s"]:
                g = min(1.0, max(0.0, (t - beats[0]["start_s"]) / 1.6))
                fg = p05_s1[int(round(g * 36))]
            else:
                g = min(1.0, max(0.0, (t - beats[1]["start_s"]) / 1.4))
                fg = p05_s2[int(round(g * 36))]
        elif pid == "P06":
            fg = p06_1 if t < beats[1]["start_s"] else p06_2
        elif pid == "P07":
            b15 = beats[0]
            fg = p07_1 if t < b15["start_s"] + b15["duration_s"] * 0.46 else p07_2
        elif pid == "P08":
            fg = p08_1
        else:
            fg = p09_1

        frame.paste(fg[0], (0, 0), fg[1])
        bid = beat_lookup[fi]
        if bid is not None:
            s_rgb, s_a = sub_layers[bid]
            frame.paste(s_rgb, (0, 0), s_a)

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError("FFmpeg encode failed for Scheme C")

    interval = total_dur / 25.0
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(out_mp4),
        "-vf", f"fps=1/{interval:.4f},scale=360:-1,tile=5x5",
        "-frames:v", "1", str(qa_png),
    ], check=True)
    print(f"[Scheme C V3] DONE -> {out_mp4} ({out_mp4.stat().st_size / (1024 * 1024):.2f} MiB)")


if __name__ == "__main__":
    main()
