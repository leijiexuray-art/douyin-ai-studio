#!/usr/bin/env python3
"""EP15 (scheme_V) renderer: full-bleed scenes, one idea per screen, motion every few seconds.

Usage: python3 episodes/scheme_V/render_v.py [--preview SECONDS] [--frames t1,t2,...]
Reads audio_timeline_v1.json + mixed_audio.m4a in this folder, writes output.mp4 (9:16 master).
"""
from __future__ import annotations

import json
import math
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

EP = Path(__file__).resolve().parent
ASSETS = EP / "assets"
W, H, FPS = 1080, 1920, 30
L, R = 80, 948               # Douyin safe area (right side holds like/comment buttons)
CX = (L + R) // 2            # visual centre of the safe area
SUB_Y = 1478                 # subtitle centre (74%-80% band)

WHITE = (255, 255, 255)
AMBER = (255, 159, 28)
RED = (255, 72, 72)          # China: red = up
GREEN = (38, 214, 120)       # China: green = down
TEAL = (64, 214, 200)
GRAY = (170, 176, 186)
INK = (28, 30, 36)

FONT_BOLD = ("/System/Library/Fonts/Hiragino Sans GB.ttc", 2)
FONT_REG = ("/System/Library/Fonts/Hiragino Sans GB.ttc", 0)
_fc: dict = {}


def font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    k = (size, bold)
    if k not in _fc:
        p, i = FONT_BOLD if bold else FONT_REG
        _fc[k] = ImageFont.truetype(p, size, index=i)
    return _fc[k]


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ease(x):
    x = clamp(x)
    return 1 - (1 - x) ** 3


def ease_back(x):
    x = clamp(x)
    c1, c3 = 1.70158, 2.70158
    return 1 + c3 * (x - 1) ** 3 + c1 * (x - 1) ** 2


# ---------------------------------------------------------------- timeline
TL = json.loads((EP / "audio_timeline_v1.json").read_text(encoding="utf-8"))
BEATS = {b["id"]: b for b in TL["beats"]}
TOTAL = float(TL["total_duration_s"])
PUNCT = "，。；：？！、"


def _weights(text):
    return [2.2 if ch in PUNCT else 1.0 for ch in text]


def pt(bid: str, phrase: str | None = None, lag: float = 0.06) -> float:
    """Time at which `phrase` starts being spoken inside beat `bid` (char-weighted estimate)."""
    b = BEATS[bid]
    if not phrase:
        return b["start_s"]
    text = b["narration"]
    i = text.find(phrase)
    assert i >= 0, (bid, phrase)
    w = _weights(text)
    frac = sum(w[:i]) / sum(w)
    return b["start_s"] + frac * b["duration_s"] + lag


def beat_end(bid):
    return BEATS[bid]["end_s"]


def subtitle_chunks():
    out = []
    ids = [b["id"] for b in TL["beats"]]
    for n, bid in enumerate(ids):
        b = BEATS[bid]
        text = b["narration"]
        w = _weights(text)
        tot = sum(w)
        pieces, cur, start_i = [], "", 0
        for i, ch in enumerate(text):
            if ch in PUNCT:
                if cur:
                    pieces.append((cur, start_i))
                cur, start_i = "", i + 1
            else:
                cur += ch
        if cur:
            pieces.append((cur, start_i))
        nxt = BEATS[ids[n + 1]]["start_s"] if n + 1 < len(ids) else TOTAL
        hold_end = min(nxt, b["end_s"] + 0.9)
        for k, (s, si) in enumerate(pieces):
            t0 = b["start_s"] + sum(w[:si]) / tot * b["duration_s"]
            if k + 1 < len(pieces):
                t1 = b["start_s"] + sum(w[: pieces[k + 1][1]]) / tot * b["duration_s"]
            else:
                t1 = hold_end
            out.append((t0, t1, s))
    return out


SUB_DIGITS = [
    ("一千一百一十块", "1110块"), ("一千五百六", "1560"), ("一千四百五", "1450"), ("一百一", "110"),
    ("一千一", "1100"), ("十万面值", "10万面值"), ("十年国债", "10年国债"), ("十年", "10年"),
    ("百分之一点五", "1.5%"), ("零点一个百分点", "0.1个百分点"), ("百分之一", "1%"),
    ("千分之一到千分之三", "0.1%到0.3%"), ("一个月", "1个月"),
]


def sub_display(s):
    for a, b in SUB_DIGITS:
        s = s.replace(a, b)
    return s


SUBS = [(a, b, sub_display(s)) for a, b, s in subtitle_chunks()]


# ---------------------------------------------------------------- drawing helpers
def text_sprite(text, size, color=WHITE, bold=True, stroke=0, shadow=True, max_w=None):
    f = font(size, bold)
    if max_w and f.getlength(text) > max_w:
        while size > 20 and font(size, bold).getlength(text) > max_w:
            size -= 2
        f = font(size, bold)
    bbox = f.getbbox(text, stroke_width=stroke)
    tw, th = bbox[2] - bbox[0], bbox[3] - bbox[1]
    pad = 24
    img = Image.new("RGBA", (tw + pad * 2, th + pad * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ox, oy = pad - bbox[0], pad - bbox[1]
    if shadow:
        sh = Image.new("RGBA", img.size, (0, 0, 0, 0))
        ImageDraw.Draw(sh).text((ox + 4, oy + 6), text, font=f, fill=(0, 0, 0, 200), stroke_width=stroke, stroke_fill=(0, 0, 0, 200))
        sh = sh.filter(ImageFilter.GaussianBlur(7))
        img.alpha_composite(sh)
    d.text((ox, oy), text, font=f, fill=color, stroke_width=stroke, stroke_fill=(0, 0, 0))
    return img


def rich_line(parts, size, bold=True, gap=10):
    """parts: [(text, color)] laid out on one line."""
    sprites = [text_sprite(t, size, c, bold) for t, c in parts]
    w = sum(s.width for s in sprites) - 48 * (len(sprites) - 1) + gap * (len(sprites) - 1)
    h = max(s.height for s in sprites)
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    x = 0
    for s in sprites:
        img.alpha_composite(s, (x, (h - s.height) // 2))
        x += s.width - 48 + gap
    return img


def rounded(size, radius, fill, outline=None, width=0):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    ImageDraw.Draw(img).rounded_rectangle([0, 0, size[0] - 1, size[1] - 1], radius, fill=fill, outline=outline, width=width)
    return img


def paste_alpha(base, sprite, xy, alpha=1.0):
    if alpha <= 0.001:
        return
    if alpha < 0.999:
        sprite = sprite.copy()
        a = sprite.getchannel("A").point(lambda v: int(v * alpha))
        sprite.putalpha(a)
    base.alpha_composite(sprite, (int(xy[0]), int(xy[1])))


class El:
    """Static sprite with entrance (rise / pop / fade) and optional exit."""

    def __init__(self, sprite, x, y, t0, t1=None, anim="rise", anchor="c"):
        self.s, self.t0, self.t1, self.anim = sprite, t0, t1, anim
        self.x = x - sprite.width // 2 if anchor == "c" else x
        self.y = y

    def draw(self, base, t):
        if t < self.t0:
            return
        a = 1.0 if self.t0 <= 0 else ease((t - self.t0) / 0.35)
        if self.t1 is not None:
            if t > self.t1 + 0.3:
                return
            a *= 1 - clamp((t - self.t1) / 0.3)
        if self.anim == "pop" and self.t0 > 0:
            k = ease_back((t - self.t0) / 0.42)
            sc = 0.55 + 0.45 * k
            if abs(sc - 1) > 0.005:
                s = self.s.resize((max(1, int(self.s.width * sc)), max(1, int(self.s.height * sc))), Image.BILINEAR)
                cx, cy = self.x + self.s.width / 2, self.y + self.s.height / 2
                paste_alpha(base, s, (cx - s.width / 2, cy - s.height / 2), clamp(a * 1.4))
                return
        dy = (1 - a) * 40 if self.anim == "rise" else 0
        paste_alpha(base, self.s, (self.x, self.y + dy), a)


class Dyn:
    def __init__(self, fn, t0, t1=None):
        self.fn, self.t0, self.t1 = fn, t0, t1

    def draw(self, base, t):
        if t < self.t0:
            return
        a = 1.0
        if self.t1 is not None:
            if t > self.t1 + 0.3:
                return
            a = 1 - clamp((t - self.t1) / 0.3)
        if self.t0 > 0:
            a *= ease((t - self.t0) / 0.35)
        layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        self.fn(layer, t)
        paste_alpha(base, layer, (0, 0), a)


# ---------------------------------------------------------------- backgrounds
class BG:
    def __init__(self, name, extra_dark=0.0, blur=0):
        src = Image.open(ASSETS / name).convert("RGB")
        sw, sh = src.size
        tw, th = int(W * 1.1), int(H * 1.1)
        s = max(tw / sw, th / sh)
        src = src.resize((int(sw * s) + 1, int(sh * s) + 1), Image.LANCZOS)
        left, top = (src.width - tw) // 2, (src.height - th) // 2
        img = src.crop((left, top, left + tw, top + th))
        if blur:
            img = img.filter(ImageFilter.GaussianBlur(blur))
        grad = Image.new("L", (1, th))
        for y in range(th):
            yy = y / th
            if yy < 0.36:
                v = 0.78
            elif yy < 0.6:
                v = 0.78 - (yy - 0.36) / 0.24 * 0.36
            else:
                v = 0.42 + (yy - 0.6) / 0.4 * 0.22
            grad.putpixel((0, y), int(255 * clamp(v + extra_dark)))
        grad = grad.resize((tw, th))
        black = Image.new("RGB", (tw, th), (6, 8, 12))
        self.img = Image.composite(black, img, grad)

    def frame(self, p):
        z = 1.0 + 0.07 * clamp(p)
        cw = int(self.img.width / z)
        ch = int(self.img.height / z)
        x0 = (self.img.width - cw) // 2
        y0 = int((self.img.height - ch) * 0.45)
        return self.img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.BILINEAR).convert("RGBA")


# ---------------------------------------------------------------- dynamic pieces
def phone_fn(t0):
    def fn(layer, t):
        d = ImageDraw.Draw(layer)
        fy = 6 * math.sin(t * 1.3)
        x0, y0, x1, y1 = 254, 640 + fy, 774, 1370 + fy
        d.rounded_rectangle([x0 - 14, y0 - 14, x1 + 14, y1 + 14], 70, fill=(14, 16, 20, 255), outline=(70, 74, 82, 255), width=3)
        d.rounded_rectangle([x0, y0, x1, y1], 56, fill=(16, 22, 30, 255))
        d.rounded_rectangle([CX - 70 + 0, y0 + 16, CX + 70, y0 + 44], 14, fill=(6, 8, 10, 255))
        d.text((x0 + 44, y0 + 92), "稳健纯债理财", font=font(46), fill=WHITE)
        d.text((x0 + 44, y0 + 156), "中低风险 · 每日更新净值", font=font(28, False), fill=GRAY)
        d.text((x1 - 98, y0 + 100), "示意", font=font(24, False), fill=(120, 126, 136))
        d.text((x0 + 44, y0 + 236), "近7日涨跌", font=font(32, False), fill=GRAY)
        k = ease((t - 0.15) / 1.4)
        v = -0.01 - 0.07 * k
        col = GREEN
        d.text((x0 + 40, y0 + 282), f"{v:+.2f}%", font=font(128), fill=col)
        # NAV line: long red climb, recent green dip
        gx0, gx1, gy0, gy1 = x0 + 40, x1 - 40, y0 + 470, y0 + 680
        pts = []
        n = 40
        for i in range(n + 1):
            u = i / n
            yv = 0.15 + 0.62 * (u / 0.82) if u <= 0.82 else 0.77 - (u - 0.82) / 0.18 * 0.22
            yv += 0.03 * math.sin(i * 1.7)
            pts.append((gx0 + u * (gx1 - gx0), gy1 - yv * (gy1 - gy0)))
        m = int(clamp((t - 0.2) / 1.6) * n)
        for i in range(min(m, n)):
            c = RED if i < int(0.82 * n) else GREEN
            d.line([pts[i], pts[i + 1]], fill=c + (255,), width=7)
        d.line([gx0, gy1 + 8, gx1, gy1 + 8], fill=(60, 66, 76, 255), width=2)
    return fn


def price_tag_fn(t_in):
    vals = ["100.94", "101.02", "101.18", "101.05", "101.11"]

    def fn(layer, t):
        d = ImageDraw.Draw(layer)
        x0, y0, x1, y1 = CX - 300, 760, CX + 300, 1060
        d.rounded_rectangle([x0, y0, x1, y1], 34, fill=(20, 24, 30, 235), outline=AMBER + (255,), width=4)
        d.ellipse([x0 + 26, y0 + 26, x0 + 58, y0 + 58], outline=AMBER + (255,), width=5)
        d.text((x0 + 86, y0 + 22), "今日标价（每百元面值）", font=font(34, False), fill=GRAY)
        i = int(max(0.0, t - t_in) / 0.7)
        cur, prev = vals[i % len(vals)], vals[(i - 1) % len(vals)]
        col = AMBER if i == 0 else (RED if float(cur) >= float(prev) else GREEN)
        ph = clamp(((t - t_in) % 0.7) / 0.18)
        f = font(150)
        tw = f.getlength(cur)
        d.text((CX - tw / 2, y0 + 92 + (1 - ease(ph)) * 22), cur, font=f, fill=col + (int(255 * ease(ph)),))
    return fn


def seesaw_fn(tdown, tup):
    def fn(layer, t):
        d = ImageDraw.Draw(layer)
        ang = 0.0
        if t >= tdown:
            ang = 13 * ease((t - tdown) / 0.6)
        if t >= tup:
            ang = 13 - 26 * ease((t - tup) / 0.6)
        a = math.radians(ang)
        px, py, half = CX, 1010, 360
        lx, ly = px - half * math.cos(a), py + half * math.sin(a)
        rx, ry = px + half * math.cos(a), py - half * math.sin(a)
        d.polygon([(px, py + 6), (px - 70, py + 150), (px + 70, py + 150)], fill=(90, 96, 108, 255))
        d.line([(lx, ly), (rx, ry)], fill=(220, 224, 232, 255), width=18)
        for (x, y, label, col) in ((lx, ly, "利率", AMBER), (rx, ry, "价格", WHITE)):
            d.rounded_rectangle([x - 100, y - 150, x + 100, y - 34], 26, fill=(18, 22, 28, 240), outline=col + (255,), width=4)
            f = font(58)
            d.text((x - f.getlength(label) / 2, y - 134), label, font=f, fill=col)
        if t >= tdown:
            up_down = t < tup
            col = RED if up_down else GREEN
            tag = "涨" if up_down else "绿"
            tt = tdown if up_down else tup
            k = ease((t - tt - 0.3) / 0.35)
            if k > 0:
                f = font(130)
                d.text((rx - f.getlength(tag) / 2, ry - 330 + (1 - k) * 30), tag, font=f, fill=col + (int(255 * k),))
    return fn


def stack_fn(t_start, t_end, t_total):
    def fn(layer, t):
        d = ImageDraw.Draw(layer)
        n = 10
        base_y = 1290
        span = (R - 30) - (L + 30)
        step = span / n
        shown = int(clamp((t - t_start) / max(0.1, (t_end - t_start))) * n + 0.999) if t >= t_start else 0
        for i in range(n):
            x = L + 30 + step * i + step / 2
            if i >= shown:
                d.ellipse([x - 30, base_y - 12, x + 30, base_y + 12], outline=(80, 86, 96, 255), width=2)
                continue
            for c in range(6):
                y = base_y - c * 20
                d.ellipse([x - 34, y - 13, x + 34, y + 13], fill=(196, 146, 52, 255), outline=(255, 214, 120, 255), width=3)
            f = font(26, False)
            lab = f"第{i + 1}年"
            d.text((x - f.getlength(lab) / 2, base_y + 26), lab, font=f, fill=GRAY)
        total = 110 * shown
        if t >= t_total:
            s, col = "≈ 1,100元", AMBER
        else:
            s, col = f"110 × {shown} = {total:,}元", WHITE
        f = font(84)
        d.text((CX - f.getlength(s) / 2, 520), s, font=f, fill=col)
    return fn


def bars_fn(t_a, t_b):
    def fn(layer, t):
        d = ImageDraw.Draw(layer)
        rows = [("老债每年利息", 1560, AMBER, t_a), ("按现价买，相当于", 1450, (120, 170, 255), t_b)]
        for k, (lab, v, col, tt) in enumerate(rows):
            if t < tt:
                continue
            y = 300 + k * 230
            d.text((L, y), lab, font=font(44, False), fill=WHITE)
            g = ease((t - tt) / 0.7)
            full = (R - L - 230) * v / 1560
            d.rounded_rectangle([L, y + 70, L + max(20, full * g), y + 150], 20, fill=col + (255,))
            s = f"{int(v * g):,}元"
            d.text((L + full * g + 20, y + 72), s, font=font(64), fill=col)
    return fn


def yield_chart_fn(t_a, t_b):
    def fn(layer, t):
        d = ImageDraw.Draw(layer)
        x0, y0, x1, y1 = L, 400, R, 980
        d.rounded_rectangle([x0, y0, x1, y1], 30, fill=(10, 14, 20, 215), outline=(70, 80, 96, 255), width=2)
        d.text((x0 + 36, y0 + 28), "10年国债收益率（示意）", font=font(36, False), fill=GRAY)
        gx0, gx1, gy0, gy1 = x0 + 60, x1 - 60, y0 + 120, y1 - 70
        def Y(v):
            return gy1 - (v - 1.44) / (1.66 - 1.44) * (gy1 - gy0)
        yl = Y(1.50)
        for xx in range(int(gx0), int(gx1), 26):
            d.line([xx, yl, xx + 13, yl], fill=(200, 200, 210, 200), width=3)
        d.text((gx1 - 80, yl - 48), "1.5%", font=font(34), fill=(220, 220, 230))
        down = [(0.0, 1.63), (0.12, 1.61), (0.25, 1.62), (0.38, 1.58), (0.5, 1.55), (0.6, 1.52), (0.68, 1.49)]
        up = [(0.68, 1.49), (0.76, 1.50), (0.85, 1.52), (0.93, 1.51), (1.0, 1.53)]
        def P(u, v):
            return (gx0 + u * (gx1 - gx0), Y(v))
        k1 = clamp((t - t_a) / 1.0)
        segs = len(down) - 1
        for i in range(segs):
            if k1 * segs > i:
                d.line([P(*down[i]), P(*down[i + 1])], fill=(120, 170, 255, 255), width=8)
        if k1 >= 1:
            px, py = P(*down[-1])
            d.ellipse([px - 11, py - 11, px + 11, py + 11], fill=WHITE)
            d.text((px - 110, py + 18), "跌破1.5%", font=font(34), fill=WHITE)
        if t >= t_b:
            k2 = clamp((t - t_b) / 0.9)
            segs2 = len(up) - 1
            for i in range(segs2):
                if k2 * segs2 > i:
                    d.line([P(*up[i]), P(*up[i + 1])], fill=AMBER + (255,), width=9)
            if k2 >= 1:
                px, py = P(*up[-1])
                d.ellipse([px - 12, py - 12, px + 12, py + 12], fill=AMBER)
                lab = "又回到1.5%上方"
                f = font(36)
                d.text((px - f.getlength(lab) + 10, py - 88), lab, font=f, fill=AMBER)
    return fn


def two_bars_fn(t_a, t_b):
    def fn(layer, t):
        d = ImageDraw.Draw(layer)
        base = 1210
        items = [(CX - 210, "10年国债", "≈1%", 360, AMBER, t_a), (CX + 210, "纯债理财", "0.1%~0.3%", 70, TEAL, t_b)]
        for x, lab, val, hgt, col, tt in items:
            if t < tt:
                continue
            g = ease((t - tt) / 0.6)
            hh = max(8, hgt * g)
            d.rounded_rectangle([x - 90, base - hh, x + 90, base], 18, fill=col + (255,))
            f = font(56)
            d.text((x - f.getlength(val) / 2, base - hh - 78), val, font=f, fill=col)
            f2 = font(40, False)
            d.text((x - f2.getlength(lab) / 2, base + 18), lab, font=f2, fill=WHITE)
    return fn


# ---------------------------------------------------------------- sprites
def doc_card(title, date, amount, w=410, h=440):
    img = rounded((w, h), 22, (243, 239, 230, 255))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, w - 1, 70], 22, fill=(196, 38, 38, 255))
    d.rectangle([0, 40, w - 1, 70], fill=(196, 38, 38, 255))
    d.text((26, 14), "财政部公告", font=font(38), fill=WHITE)
    d.text((26, 96), title, font=font(36), fill=INK)
    d.text((26, 146), date, font=font(32, False), fill=(90, 92, 100))
    d.text((26, 214), "十万面值要付", font=font(30, False), fill=(90, 92, 100))
    d.text((22, 262), amount, font=font(64), fill=INK)
    d.line([26, 360, w - 26, 360], fill=(200, 196, 186), width=2)
    d.text((26, 376), "票面利率 1.56%", font=font(32), fill=(120, 60, 20))
    return img


def card(w, h, strip, title, lines, badge=None, badge_col=None, title_col=WHITE, title_size=60):
    img = rounded((w, h), 30, (14, 18, 26, 232), outline=strip + (255,), width=3)
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([0, 0, 18, h - 1], 9, fill=strip + (255,))
    d.text((48, 30 + (60 - title_size) // 2), title, font=font(title_size), fill=title_col)
    y = 118
    for ln in lines:
        d.text((50, y), ln, font=font(44, False), fill=(226, 230, 236))
        y += 64
    if badge:
        f = font(46)
        bw = f.getlength(badge) + 56
        bx = w - bw - 30
        d.rounded_rectangle([bx, 34, bx + bw, 104], 35, fill=badge_col + (255,))
        d.text((bx + 28, 44), badge, font=f, fill=(10, 12, 16))
    return img


def pill(text, size, bg, fg=(10, 12, 16)):
    f = font(size)
    w = int(f.getlength(text) + size * 1.4)
    h = int(size * 1.9)
    img = rounded((w, h), h // 2, bg + (255,))
    ImageDraw.Draw(img).text((size * 0.7, size * 0.38), text, font=f, fill=fg)
    return img


def stamp(text, size, col, angle=-6):
    f = font(size)
    tw = int(f.getlength(text))
    img = Image.new("RGBA", (tw + 80, size + 70), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle([6, 6, img.width - 6, img.height - 6], 20, outline=col + (255,), width=8, fill=(20, 8, 8, 170))
    d.text((40, 22), text, font=f, fill=col)
    return img.rotate(angle, expand=True, resample=Image.BICUBIC)


def strike_fn(t0, x0, x1, y):
    def fn(layer, t):
        k = ease((t - t0) / 0.4)
        if k > 0:
            ImageDraw.Draw(layer).line([x0, y, x0 + (x1 - x0) * k, y], fill=RED + (255,), width=14)
    return fn


# ---------------------------------------------------------------- scenes
def build_scenes():
    S = []
    b = BEATS

    # P1 hook -----------------------------------------------------------
    s1 = dict(start=0.0, bg=BG("v_phone_sofa.jpg"), els=[])
    s1["els"] += [
        El(text_sprite("没暴雷", 150, WHITE, stroke=3), CX, 190, -1),
        El(text_sprite("为啥绿了？", 150, AMBER, stroke=3), CX, 370, -1),
        Dyn(phone_fn(0), -1),
    ]
    S.append(s1)

    # P2 not a deposit, a re-priced IOU ---------------------------------
    t2 = b["B02"]["start_s"] - 0.45
    tb3 = b["B03"]["start_s"]
    s2 = dict(start=t2, bg=BG("v_iou_desk.jpg"), els=[])
    sp = text_sprite("不是存款", 140, WHITE, stroke=3)
    s2["els"] += [
        El(sp, CX, 200, pt("B02", "不是存款", 0.0), tb3 - 0.2),
        Dyn(strike_fn(pt("B02", "存款", 0.25), CX - 20, CX + sp.width // 2 - 30, 290), pt("B02", "存款", 0.2), tb3 - 0.2),
        El(text_sprite("是一张", 70, WHITE), CX, 430, pt("B02", "是一张"), tb3 - 0.2),
        El(text_sprite("每天重新标价的借条", 92, AMBER, stroke=2, max_w=R - L), CX, 520, pt("B02", "每天重新标价"), tb3 - 0.2),
        Dyn(price_tag_fn(pt("B02", "每天重新标价")), pt("B02", "每天重新标价"), tb3 - 0.2),
        El(rich_line([("利率", AMBER), ("↓", AMBER), ("  价格", WHITE), ("↑", RED)], 100), CX, 260, pt("B03", "利率往下走"), pt("B03", "利率往上弹") - 0.15),
        El(rich_line([("利率", AMBER), ("↑", AMBER), ("  价格", WHITE), ("↓", GREEN)], 100), CX, 260, pt("B03", "利率往上弹")),
        Dyn(seesaw_fn(pt("B03", "利率往下走", 0.3), pt("B03", "利率往上弹", 0.3)), tb3 - 0.05),
    ]
    S.append(s2)

    # P3a two MOF announcements ----------------------------------------
    t3 = b["B04"]["start_s"] - 0.45
    s3 = dict(start=t3, bg=BG("v_mof_docs.jpg", extra_dark=0.12, blur=3), els=[])
    s3["els"] += [
        El(text_sprite("同一张10年国债 · 10万面值", 62, WHITE, max_w=R - L), CX, 190, pt("B04", "同一张")),
        El(doc_card("第202号", "11月24日", "100,070元"), L, 320, pt("B04", "财政部两份公告"), anim="rise", anchor="l"),
        El(doc_card("第219号", "12月18日", "101,180元"), R - 410, 320, pt("B04", "十万面值"), anim="rise", anchor="l"),
        El(text_sprite("不到1个月", 50, WHITE), CX, 790, pt("B04", "不到一个月")),
        El(stamp("+1,110元", 140, RED), CX, 860, pt("B04", "贵了"), anim="pop"),
        El(rich_line([("每年利息  ", WHITE), ("1,560元", AMBER), ("  没变", TEAL)], 72), CX, 1150, pt("B05", "利息一分没多")),
    ]
    S.append(s3)

    # P3b where the 1,110 goes -----------------------------------------
    t4 = b["B06"]["start_s"] - 0.4
    tb7, tb8 = b["B07"]["start_s"], b["B08"]["start_s"]
    s4 = dict(start=t4, bg=BG("v_coins_years.jpg", extra_dark=0.1), els=[])
    s4["els"] += [
        El(text_sprite("按现价买，收益变少了", 64, WHITE, max_w=R - L), CX, 170, pt("B06", "按现在的价格买"), tb7 - 0.2),
        Dyn(bars_fn(pt("B06", "按现在的价格买"), pt("B06", "一千四百五", -0.3)), pt("B06", "按现在的价格买"), tb7 - 0.2),
        El(rich_line([("老债每年多拿 ", WHITE), ("110元", RED)], 88), CX, 300, tb7 + 0.05, tb8 - 0.2),
        Dyn(stack_fn(pt("B07", "剩下差不多十年"), pt("B07", "加起来"), pt("B07", "差不多一千一", -0.2)), pt("B07", "剩下")),
        El(rich_line([("多掏的 ", WHITE), ("1,110元", RED)], 92), CX, 190, pt("B08", "多掏的"), anim="rise"),
        El(text_sprite("＝ 未来10年多拿的利息", 66, WHITE, max_w=R - L), CX, 340, pt("B08", "未来十年")),
        El(stamp("提前一次付清", 104, AMBER, angle=-4), CX, 640, pt("B08", "提前一次付清"), anim="pop"),
        El(text_sprite("约数：未计折现与应计利息 · 据财政部2026年第202、219号公告", 26, GRAY, bold=False, shadow=False, max_w=R - L), CX, 1352, pt("B08", "提前")),
    ]
    S.append(s4)

    # P4 the mirror: rates bounce, NAV goes green ----------------------
    t5 = b["B09"]["start_s"] - 0.45
    tb10, tb11 = b["B10"]["start_s"], b["B11"]["start_s"]
    s5 = dict(start=t5, bg=BG("v_bond_screen.jpg", extra_dark=0.12, blur=2), els=[])
    s5["els"] += [
        El(text_sprite("反过来也一样", 96, WHITE, stroke=2), CX, 200, pt("B09", "反过来"), tb10 - 0.2),
        Dyn(yield_chart_fn(pt("B09", "这几天"), pt("B09", "又回到")), pt("B09", "这几天"), tb10 - 0.2),
        El(rich_line([("利率", AMBER), ("↑ → ", AMBER), ("价格", WHITE), ("↓ → ", GREEN), ("理财小绿", GREEN)], 58), CX, 1040, pt("B09", "价格就跌"), tb10 - 0.2),
        El(text_sprite("记住这句", 64, AMBER), CX, 180, pt("B10", "记一句口诀")),
        El(rounded((R - L, 420), 34, (12, 16, 24, 236), outline=AMBER + (255,), width=4), CX, 300, pt("B10", "利率动")),
        El(rich_line([("利率动 ", WHITE), ("0.1个百分点", AMBER)], 66), CX, 330, pt("B10", "利率动")),
        El(text_sprite("↓", 80, WHITE, shadow=False), CX, 432, pt("B10", "价格反着动")),
        El(rich_line([("10年国债价格反向 ", WHITE), ("≈1%", AMBER)], 66), CX, 560, pt("B10", "价格反着动")),
        Dyn(two_bars_fn(pt("B11", "纯债理财"), pt("B11", "千分之一")), pt("B11", "纯债理财")),
        El(stamp("小绿很正常", 84, TEAL, angle=-3), CX, 1270, pt("B11", "小绿很正常"), anim="pop"),
    ]
    S.append(s5)

    # P5 family checklist ---------------------------------------------
    t6 = b["B12"]["start_s"] - 0.45
    s6 = dict(start=t6, bg=BG("v_bank_counter.jpg", extra_dark=0.15, blur=2), els=[])
    s6["els"] += [
        El(text_sprite("家里的债，对号入座", 76, WHITE, stroke=2), CX, 170, pt("B12", None, 0.0)),
        El(card(R - L, 270, TEAL, "柜台储蓄国债", ["不上市交易", "不每天标价"], "不会绿", TEAL), L, 330, pt("B12", "柜台"), anchor="l"),
        El(card(R - L, 270, AMBER, "记账式国债·纯债理财", ["每天按市价报账"], "会红会绿", AMBER, title_size=48), L, 640, pt("B13", "记账式国债"), anchor="l"),
        El(card(R - L, 330, RED, "真要担心的", ["① 连续几周往下跌", "② 底层踩了信用债的雷"], "去看持仓", RED, title_col=RED), L, 950, pt("B14", "真要担心"), anchor="l"),
    ]
    S.append(s6)

    # P6 close ----------------------------------------------------------
    t7 = b["B15"]["start_s"] - 0.45
    s7 = dict(start=t7, bg=BG("v_family_table.jpg"), els=[])
    s7["els"] += [
        El(text_sprite("绿一天别慌", 130, WHITE, stroke=3), CX, 200, pt("B15", "绿一天")),
        El(text_sprite("看懂它为啥绿", 84, AMBER, stroke=2), CX, 400, pt("B15", "看懂")),
        El(text_sprite("才不会割在最低点", 84, WHITE, stroke=2), CX, 520, pt("B15", "才不会")),
        El(pill("老雷拆暗账 · 帮你把账算到个位", 46, AMBER), CX, 1290, pt("B15", "我是老雷"), anim="pop"),
    ]
    S.append(s7)

    for i, s in enumerate(S):
        s["end"] = S[i + 1]["start"] if i + 1 < len(S) else TOTAL
    return S


SCENES = build_scenes()
TOP_PILL = pill("老雷拆暗账 · 理财为啥绿", 30, (255, 122, 26))


def draw_subtitle(base, t):
    cur = None
    for t0, t1, s in SUBS:
        if t0 <= t < t1:
            cur = s
    if not cur:
        return
    f = font(54)
    lines = [cur]
    if f.getlength(cur) > (R - L - 60):
        mid = len(cur) // 2
        lines = [cur[:mid], cur[mid:]]
    lh = 74
    total_h = lh * len(lines) + 30
    y0 = SUB_Y - total_h // 2
    wmax = max(f.getlength(x) for x in lines) + 60
    band = rounded((int(wmax), total_h), 22, (0, 0, 0, 150))
    base.alpha_composite(band, (int(CX - wmax / 2), y0))
    d = ImageDraw.Draw(base)
    for i, ln in enumerate(lines):
        d.text((CX - f.getlength(ln) / 2, y0 + 12 + i * lh), ln, font=f, fill=WHITE, stroke_width=2, stroke_fill=(0, 0, 0))


def render_scene(s, t):
    p = (t - s["start"]) / max(0.1, s["end"] - s["start"])
    base = s["bg"].frame(p)
    for e in s["els"]:
        e.draw(base, t)
    return base


def render_frame(t):
    idx = 0
    for i, s in enumerate(SCENES):
        if t >= s["start"]:
            idx = i
    cur = render_scene(SCENES[idx], t)
    xf = 0.35
    if idx > 0 and t - SCENES[idx]["start"] < xf:
        prev = render_scene(SCENES[idx - 1], t)
        cur = Image.blend(prev, cur, ease((t - SCENES[idx]["start"]) / xf))
    cur.alpha_composite(TOP_PILL, (L, 100))
    draw_subtitle(cur, t)
    return cur.convert("RGB")


def main():
    args = sys.argv[1:]
    if args and args[0] == "--frames":
        for ts in args[1].split(","):
            render_frame(float(ts)).save(f"/tmp/v_frame_{float(ts):06.2f}.png")
        print("frames ok")
        return 0
    limit = float(args[1]) if args and args[0] == "--preview" else TOTAL
    out = EP / ("preview_test.mp4" if limit < TOTAL else "output.mp4")
    n = int(math.ceil(limit * FPS))
    cmd = [
        "ffmpeg", "-y", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", str(EP / "mixed_audio.m4a"),
        "-map", "0:v", "-map", "1:a", "-t", f"{limit:.3f}",
        "-c:v", "libx264", "-preset", "medium", "-crf", "19", "-maxrate", "9M", "-bufsize", "18M",
        "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(out),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        proc.stdin.write(render_frame(i / FPS).tobytes())
        if i % 300 == 0:
            print(f"{i}/{n}", flush=True)
    proc.stdin.close()
    proc.wait()
    print("OK", out)
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
