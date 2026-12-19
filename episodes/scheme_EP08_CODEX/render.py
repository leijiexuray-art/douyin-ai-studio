"""Rebuild the 30 fps vertical cut from draft.json, mixed_audio.m4a and the unbundled originals.
Run python3 render.py --proof to check framing or python3 render.py to encode.
The 1080p master stays in .preview/master.mp4. Only output.mp4 is the hosted cut.
Place Mixkit clips in .preview/<id>.mp4 (use the links in footage.json) and render
the two Bank of Japan originals there as policy.png (page 6, 225 dpi) and fx.png (210 dpi).
"""

import glob
import json
import subprocess
import sys
import time
from bisect import bisect_right
from functools import lru_cache
from math import cos, pi, sin
from pathlib import Path

import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parent
MEDIA = ROOT / ".preview"
DATA = json.loads((ROOT / "draft.json").read_text())
B = DATA["beats"]
W, H, FPS = 1080, 1920, 30
DUR = DATA["duration"]
cv.setNumThreads(3)
# Cut / original / in / optical centre in and out / speed / push.
cuts = [
    (0, 42108, 5.1, 0.513, 0.550, 1.07, 0.095),
    (2.85, 2561, 2, 0.55, 0.46, 1.08, 0.14),
    (5.63, 4401, 1.5, 0.57, 0.51, 1.55, 0.10),
    (8.96, 4454, 1, 0.48, 0.535, 1.15, 0.075),
    (11.86, 41183, 0.6, 0.5, 0.5, 0.82, 0.06),
    (17.07, 28893, 0.2, 0.43, 0.55, 1.24, 0.17),
    (20.21, 4449, 0.4, 0.59, 0.47, 1.32, 0.03),
    (21.78, 4442, 1, 0.65, 0.54, 1.18, 0.10),
    (24.20, 101088, 1, 0.53, 0.45, 1.25, 0.13),
    (26.18, 101098, 2, 0.53, 0.58, 0.87, 0.08),
    (28.06, 4401, 10, 0.47, 0.43, 2.1, 0.18),
    (31.05, 4231, 2, 0.53, 0.48, 0.92, 0.03),
    (34.11, 42108, 9, 0.43, 0.51, 0.8, 0.09),
    (36.88, 101549, 2, 0.26, 0.34, 1.02, 0.14),
    (39.26, 41646, 6, 0.45, 0.58, 1, 0.15),
    (41.26, 4455, 3, 0.62, 0.49, 1.24, 0.13),
    (45.15, 44076, 0.6, 0.44, 0.48, 0.87, 0.13),
    (47.59, 4632, 1, 0.31, 0.35, 1, 0.10),
    (50.54, 44049, 2, 0.525, 0.515, 0.86, 0.16),
    (52.63, 4453, 3.4, 0.56, 0.52, 1.2, 0.06),
    (55.46, 4447, 5, 0.71, 0.6, 1.13, 0.13),
    (56.77, 4401, 3, 0.36, 0.46, 1.32, 0.06),
    (59.02, 4451, 7, 0.38, 0.44, 0.94, 0.06),
    (61.68, 4450, 4, 0.32, 0.48, 1.14, 0.09),
    (64.51, 18304, 1, 0.53, 0.58, 0.79, 0.13),
    (67.40, 241, 3, 0.23, 0.32, 0.83, 0.04),
    (71.99, 41183, 1, 0.5, 0.5, 0.82, 0.02),
    (74.31, 101542, 0.6, 0.5, 0.5, 1, 0.11),
    (77.98, 18261, 1, 0.54, 0.49, 0.64, 0.04),
    (80.97, 18296, 4, 0.44, 0.52, 0.83, 0.11),
    (83.98, 4450, 13, 0.72, 0.63, 1, 0.07),
    (86.18, 4451, 13, 0.62, 0.57, 1.15, 0.12),
    (90.13, 3650, 1, 0.34, 0.44, 0.89, 0.066),
    (92.04, 18304, 6, 0.55, 0.48, 0.93, 0.13),
    (94.79, 41646, 1, 0.41, 0.53, 0.85, 0.05),
    (97.02, 4231, 11, 0.41, 0.55, 1.3, 0.14),
    (100.73, 4449, 3.4, 0.42, 0.55, 1.01, 0.09),
    (104.15, 2561, 9, 0.36, 0.45, 0.73, 0.06),
    (105.45, 4383, 10, 0.52, 0.44, 1.18, 0.16),
]
cutTimes = [j[0] for j in cuts] + [DUR]
starts = [x["start"] for x in B]
assert all(B[j - 1]["end"] + 0.60 <= B[j]["start"] for j in range(1, len(B)))
assert all(a["captions"][0][0] == 0 and a["captions"][-1][0] < a["end"] - a["start"] for a in B)
assert cutTimes == sorted(cutTimes)


def path(i):
    return MEDIA / f"{i}.mp4"


def clipCheck():
    for k, (t, i, ss, *_) in enumerate(cuts):
        c = cv.VideoCapture(str(path(i)))
        assert c.isOpened(), i
        end = ss + (cutTimes[k + 1] - t) * cuts[k][5]
        assert end <= c.get(7) / c.get(5) + 0.02, (k, i, end, c.get(7) / c.get(5))
        c.release()


def clamp(u):
    return max(0, min(1, u))


def ease(u):
    return 1 - (1 - clamp(u)) ** 3


def slide(u):
    u = clamp(u)
    return u * u * (3 - 2 * u)


class Reel:
    index = -1

    def get(self, t):
        k = bisect_right(cutTimes, t) - 1
        start, i, ss, x0, x1, speed, z = cuts[k]
        u = (t - start) / (cutTimes[k + 1] - start)
        if self.index != k:
            if self.index >= 0:
                self.reader.release()
            self.reader = cv.VideoCapture(str(path(i)))
            self.fps = self.reader.get(5)
            self.index = k
            self.n = -100
        n = round((ss + (t - start) * speed) * self.fps)
        if n > self.n + 8:
            self.reader.set(1, n)
            self.n = n - 1
        while self.n < n:
            ok, f = self.reader.read()
            assert ok, (i, n, t)
            self.base = f
            self.n += 1
        h, w = self.base.shape[:2]
        zoom = 1 + z * (0.6 * u + 0.4 * ease(u))
        if k == 0:
            zoom += 0.12 * (1 - ease(t / 0.58))
        if cutTimes[k + 1] in (2.85, 11.86, 24.2, 41.26, 55.46, 67.4, 80.97, 105.45):
            zoom += 0.15 * slide((t - cutTimes[k + 1] + 0.20) / 0.2)
        cx = x0 + (x1 - x0) * (0.65 * u + 0.35 * slide(u))
        ratio = min(w / W, h / H) / zoom
        ox = max(0, min(w - W * ratio, w * cx - W * ratio / 2))
        oy = (h - H * ratio) * 0.43
        M = np.float32([[ratio, 0, ox], [0, ratio, oy]])
        shot = cv.warpAffine(
            self.base,
            M,
            (W, H),
            flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP,
            borderMode=cv.BORDER_REPLICATE,
        )
        return cv.LUT(shot, lut)


r = Reel()
c = np.arange(256, dtype="float32")
lut = (
    np.stack([c * 0.92 + 11, c * 0.98 + 3, c * 1.025 - 2], axis=1)
    .clip(0, 255)
    .astype("uint8")
    .reshape(1, 256, 3)
)
# Luminous type is composited directly over the moving footage.
ping = glob.glob("/System/Library/AssetsV2/com_apple_MobileAsset_Font*/*/AssetData/PingFang.ttc")[0]
fbase = "/System/Library/Fonts/Supplemental/"


@lru_cache(None)
def font(n, f):
    fn, idx = {
        "c": (ping, 11),
        "n": (ping, 7),
        "b": (fbase + "DIN Alternate Bold.ttf", 0),
        "s": (fbase + "Songti.ttc", 0),
        "d": (fbase + "DIN Condensed Bold.ttf", 0),
    }[f]
    return ImageFont.truetype(fn, n, index=idx)


gold = "#ffb22e"
white = "#fffaf1"
ice = "#9ae7e1"
ash = "#dae4e5"


@lru_cache(225)
def typeset(text, size, col, face, maxw, weight):
    ft = font(size, face)
    while ft.getlength(text) > maxw:
        size -= 1
        ft = font(size, face)
    l, top, right, bot = ft.getbbox(text, stroke_width=weight)
    pad = 24
    im = Image.new("RGBA", (right - l + pad * 2, bot - top + pad * 2))

    def paint(x, y, fill, sw):
        ImageDraw.Draw(im).text(
            (pad - l + x, pad - top + y), text, font=ft, fill=fill, stroke_width=sw, stroke_fill=fill
        )

    paint(1, 5, (0, 2, 4, 230), weight + 3)
    im = im.filter(ImageFilter.GaussianBlur(7))
    paint(0, 2, (4, 11, 19, 230), weight + 1)
    paint(0, 0, col, weight)
    return im


def label(s, x, y, size, col=white, face="c", width=884, weight=1, align="m", appear=1):
    if appear <= 0:
        return
    tmp = typeset(s, size, col, face, width, weight)
    x = round(x - {"l": 24, "m": tmp.width / 2, "r": tmp.width - 24}[align])
    y = round(y - tmp.height / 2 + (1 - ease(appear)) * 45)
    if appear < 1:
        tmp = tmp.copy()
        tmp.putalpha(tmp.getchannel(3).point(lambda a: a * ease(appear)))
    frame.paste(tmp, (x, y), tmp)


def rule(x, y, x2, color=gold, w=5):
    draw.line((int(x), int(y), int(x2), int(y)), fill=color, width=w)


def key(t, small, big, y=978, col=gold, face="b", size=195):
    if t < 0:
        return
    label(small, 77, y - 153, 48, white, "c", 845, 1, "l", t / 0.28)
    label(big, 69, y, size, col, face, 859, 2, "l", (t - 0.06) / 0.32)
    rule(80, y + size * 0.47, 80 + 172 * ease((t - 0.12) / 0.38))


def clock(t, txt, angle=0):
    x, y = 519, 894
    for j in range(60):
        a = pi * j / 30 - pi / 2
        boundary = clamp(t * 2.1) * 60
        if j > boundary:
            break
        v = 380 if j % 5 == 0 else 399
        draw.line(
            (x + v * cos(a), y + v * sin(a), x + 412 * cos(a), y + 412 * sin(a)),
            fill=gold if j % 5 == 0 else ash,
            width=4 if j % 5 == 0 else 2,
        )
    a = (angle + t) * pi / 30 - pi / 2
    draw.line(
        (x + 351 * cos(a), y + 351 * sin(a), x + 428 * cos(a), y + 428 * sin(a)), fill="#ff5634", width=9
    )
    label(txt, x, y, 234, white, "b", 715, 2, appear=t / 0.23)


def note(s):
    label(s, 76, 1290, 35, ash, "n", 860, 0, "l")


def startTitle():
    label("日本宣布加息前", 75, 787, 116, white, "c", 856, 4, "l")
    label("日经已涨586点", 72, 958, 140, gold, "c", 873, 5, "l")
    rule(80, 1105, 263)


def stamp():
    draw.rounded_rectangle((75, 139, 346, 207), radius=10, fill="#0d141e", outline="#e5a63b", width=2)
    draw.rectangle((94, 160, 100, 186), fill=gold)
    draw.text((119, 171), "老雷拆暗账", font=font(39, "c"), anchor="lm", fill=white)
    label("EP 08   /   复盘", 943, 174, 35, white, "n", 340, 0, "r")


# A virtual rostrum camera over high resolution central bank pages.
docs = [cv.imread(str(MEDIA / (name + ".png"))) for name in ("policy", "fx")]


def original(img, kind, t):
    page = docs[kind]
    if kind == 0:
        u = slide((t - 0.55) / 2.40)
        cx, cy, scale = 952 + 393 * u, 1820 + 92 * u, 0.53 + u * 0.99 + 0.068 * t
        hi = (1086, 1890, 1548, 1940)
        amt = ease((t - 2.57) / 0.57)
        angle = -4.1 + u * 2.4
    else:
        u = slide((t - 0.49) / 1.75)
        q = slide((t - 6.3) / 0.82)
        cx, cy, scale = 840 - 361 * u, 617 + 191 * u + 122 * q, 0.66 + 0.56 * u + 0.014 * t
        hi = (182, 774, 714, 863) if not q else (182, 914, 714, 1005)
        amt = ease((t - 2.26) / 1.0) if not q else ease((t - 6.88) / 0.78)
        angle = 3.1 - 2.7 * u - 0.8 * q
    src = page.copy()
    a, b, x, y = hi
    if amt > 0:
        section = src[b:y, a : a + int((x - a) * amt)]
        if section.size:
            section[:] = cv.multiply(section, (0.31, 0.83, 1, 0))
    M = cv.getRotationMatrix2D((cx, cy), angle, scale)
    M[:, 2] += [537 - cx, 837 - cy + 410 * (1 - ease(t / 0.43))]
    paper = cv.warpAffine(src, M, (W, 1080), borderValue=(0, 0, 0))
    mask = cv.warpAffine(docmask[kind], M, (W, 1080), borderValue=0)
    mask = cv.multiply(mask, feather, scale=ease(t / 0.32) / 255)
    alpha = cv.cvtColor(mask, cv.COLOR_GRAY2BGR)
    p = img[:1080]
    p[:] = cv.add(
        cv.multiply(p, cv.bitwise_not(alpha), scale=1 / 255), cv.multiply(paper, alpha, scale=1 / 255)
    )


docmask = [np.full(pic.shape[:2], 255, np.uint8) for pic in docs]
feather = np.repeat(
    np.interp(np.arange(1080), [0, 410, 548, 932, 1079], [0, 0, 255, 255, 0]).astype("uint8")[:, None],
    W,
    axis=1,
)


def graphics(j, t, T):
    stamp()
    if j == 0:
        if T < 2.85:
            startTitle()
            label("东京   /   2026.12.18", 79, 1190, 43, white, "n", 800, 0, "l")
        else:
            label("把钟拨回去", 514, 936, 110, white, "s", 847, 1, appear=(T - 2.85) / 0.25)
            rule(320, 1046, 320 + 383 * ease((T - 3) / 0.6))
    elif j == 1:
        if t < 3.22:
            clock(t, "11:30", 29)
            label("东 京  ·  午 间 收 盘", 517, 1117, 44, gold)
        elif t < 6.1:
            key(t - 3.22, "日经225    /    午盘较前收盘", "+586.23", 1020)
            note("单位  点     ·     路透东京午盘报道")
        elif t < 11.3:
            label("日本央行    /    12月18日决议    P.06", 72, 324, 44, white, "c", 858, 0, "l")
            if t > 9.16:
                label("11:53", 71, 1158, 167, gold, "b", 552, 1, "l", (t - 9.16) / 0.31)
                label("公布加息决定", 521, 1185, 48, white, "c", 404, 1, "l", (t - 9.18) / 0.32)
        else:
            a = t - 11.3
            label("11:30", 80, 764, 130, white, "b", 350, 1, "l")
            label("11:53", 936, 764, 130, white, "b", 350, 1, "r")
            rule(412, 761, 414 + 185 * ease(a / 0.51))
            label("相差 23 分钟", 506, 1020, 133, gold, "c", 860, 4, appear=(a - 0.16) / 0.32)
    elif j == 2:
        if t < 1.5:
            pass
        elif t < 3.95:
            key(t - 1.52, "前一交易日    /    纽约", "科技股走强", 1060, white, "s", 101)
        elif t < 7.78:
            key(t - 4.2, "东京早盘", "AI 与半导体", 1082, gold, "c", 107)
        else:
            key(t - 7.78, "日经225    /    早盘一度上涨", "1,149 点", 1000, gold, "c", 163)
            note("路透    ·    盘中高点 60,915.44")
    elif j == 3:
        if t < 2.84:
            label("加息，怎么还涨？", 510, 989, 104, white, "s", 869, 1, appear=t / 0.26)
        elif t < 5.69:
            key(t - 2.94, "政策利率    /    12月21日起生效", "1.25% → 1.5%", 976, gold, "c", 121)
            note("日本央行决议     ·     表决 7 票赞成、2 票反对")
        elif t > 7.24:
            key(t - 7.24, "午休时段   /   决议公布后", "股指期货一度走高", 1072, white, "s", 99)
            note("路透    ·    东京市场收盘报道")
    elif j == 4:
        if t < 3.79:
            key(t, "15:30   /   日经225收盘涨幅", "+716.39", 959)
            note("单位  点     ·     路透东京收盘报道")
        elif t < 6.22:
            pass
        elif t < 9.1:
            key(t - 6.22, "同一时刻    /    记者会开始", "15:30", 963, white)
            note("来源  TBS    ·    会场为情景示意")
        else:
            label("15:30", 78, 680, 125, white, "b", 379, 1, "l")
            label("现货收盘", 528, 690, 67, white, "c", 382, 1, "l")
            rule(81, 809, 81 + 805 * ease((t - 9.2) / 0.42), gold, 4)
            label("15:30", 78, 944, 125, gold, "b", 379, 1, "l", (t - 9.41) / 0.24)
            label("记者会开始", 528, 954, 67, gold, "c", 387, 1, "l", (t - 9.42) / 0.24)
            note("东京时间    /    日本交易所集团、TBS")
    elif j == 5:
        if 1.1 < t < 6.02:
            label("09:00   东京" if t < 3.39 else "17:00   东京", 510, 669, 53, white)
            label("161", 495, 931, 364, gold, "b", 645, 2, appear=(t - 1.1) / 0.24)
            if t > 3.39:
                label(". . .", 824, 1024, 92, white, "b", 181, 1, appear=(t - 3.39) / 0.45)
            note("美元兑日元    ·    暂时只看整数部分")
        elif 6.02 <= t < 8.89:
            key(t - 6.04, "假设收到一笔美元货款", "$100,000", 990, gold, "b", 177)
        elif t >= 8.89:
            label("161", 392, 945, 254, white, "b", 529, 1, appear=(t - 8.89) / 0.23)
            label(".??", 700, 945, 254, gold, "b", 403, 1, appear=(t - 9.19) / 0.24)
    elif j == 6:
        label("日本央行   /   外汇市况   2026.12.18", 72, 324, 42, white, "c", 869, 1, "l")
        if t >= 2.47:
            label("09:00" if t < 6.85 else "17:00", 80, 1166, 84, white, "b", 311, 1, "l")
            label("161.46" if t < 6.85 else "161.13", 930, 1148, 149, gold, "b", 504, 1, "r")
        note("1 美元兑日元     ·     取原表左侧报价")
    elif j == 7:
        if t < 2.9:
            key(t, "161.46  −  161.13", "0.33 日元", 987, white, "c", 154)
        elif t < 5.88:
            label("100,000 美元   ×   0.33", 77, 840, 54, white, "c", 858, 1, "l", (t - 2.9) / 0.3)
            label("少换 33,000 日元", 70, 995, 114, gold, "c", 859, 2, "l", (t - 3.94) / 0.28)
            rule(80, 1085, 80 + 178 * ease((t - 4.05) / 0.36))
            note("参考报价算例    ·    未计费用，非实际成交价")
        elif t < 8.04:
            key(t - 5.88, "相对上午9点    /    美元兑日元", "161.46 → 161.13", 1029, white, "c", 107)
        else:
            key(t - 8.04, "从盘中高位回落后", "日元仍比早上强", 1040, gold, "s", 102)
    elif j == 8:
        if 1.83 < t < 6.7:
            key(t - 1.83, "更正   01    /    套息", "利差抵不过汇损？", 1007, white, "s", 107)
            if t > 4.36:
                note("汇率波动可能抵消利息收入")
        elif t >= 6.7:
            key(t - 6.7, "更正   02    /    美元兑日元", "162 并非官方红线", 1031, gold, "c", 102)
            note("日本财务省    /    未确认具体干预点位")
    elif j == 9:
        if t < 4.61:
            pass
        else:
            label("消息几点发的？", 73, 819, 110, white, "s", 856, 2, "l", (t - 4.61) / 0.26)
            if t > 6.26:
                label("钱几点动的？", 73, 989, 129, gold, "s", 851, 2, "l", (t - 6.26) / 0.28)
                rule(78, 1138, 80 + 223 * ease((t - 6.3) / 0.53))
                label(
                    "老雷拆暗账   /   先查时间，再谈原因",
                    78,
                    1218,
                    41,
                    white,
                    "c",
                    821,
                    0,
                    "l",
                    (t - 7.4) / 0.46,
                )
    cap = next(x for a, x in reversed(B[j]["captions"]) if a <= max(0, t))
    if j == 9 and t >= 4.61 or j == 0 and t < 2.79:
        return
    if T < B[j]["end"] + 0.23:
        label(cap, 511, 1455, 60, white, "c", 846, 2)


Y = np.linspace(0, 1, H)[:, None]
X = np.linspace(-1, 1, W)[None, :]
strength = (
    np.interp(
        Y,
        [0, 0.08, 0.25, 0.43, 0.55, 0.68, 0.76, 0.87, 1],
        [0.41, 0.56, 0.93, 0.78, 0.63, 0.64, 0.38, 0.55, 0.34],
    )
    - 0.10 * X**2
)


def fade(m):
    return cv.cvtColor((m * 255).clip(0, 255).astype("uint8"), cv.COLOR_GRAY2BGR)


grade = fade(strength)
cleansteps = [fade(strength + j * 0.018) for j in range(1, 11)]


def render(T):
    global frame, draw
    j = max(0, bisect_right(starts, T) - 1)
    t = T - starts[j]
    shot = r.get(T)
    g = grade
    if j in (2, 3, 4, 8, 9) and 0 <= t < 1.5:
        g = cleansteps[round(9 * slide((1.5 - t) / 0.6))]
    bg = cv.multiply(shot, g, scale=1 / 255)
    if j == 1 and 6.1 <= t < 11.3:
        original(bg, 0, t - 6.1)
    if j == 6:
        original(bg, 1, t + 0.15)
    frame = Image.fromarray(cv.cvtColor(bg, cv.COLOR_BGR2RGB))
    draw = ImageDraw.Draw(frame)
    graphics(j, t, T)
    if T > DUR - 0.43:
        frame = Image.blend(Image.new("RGB", (W, H)), frame, slide((DUR - T) / 0.43))
    return frame


def main():
    clipCheck()
    if "--proof" in sys.argv:
        times = [
            0,
            1.73,
            3.82,
            7.4,
            9.86,
            13.14,
            15.68,
            18.51,
            22.62,
            25.65,
            29.51,
            32.5,
            35.57,
            39.86,
            43.65,
            46.82,
            49.62,
            52.57,
            57.91,
            60.28,
            63.02,
            66,
            68.58,
            72.36,
            76.21,
            79.83,
            82.81,
            84.85,
            87.46,
            93.5,
            98.61,
            102.24,
            104.92,
            106.9,
            109.2,
        ]
        sheet = Image.new("RGB", (1080, 384 * 7))
        for i, T in enumerate(times):
            f = render(T)
            f.thumbnail((216, 384))
            sheet.paste(f, (216 * (i % 5), 384 * (i // 5)))
        sheet.save(MEDIA / "proof.jpg", quality=92)
        return
    cmd = [
        "ffmpeg",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1080x1920",
        "-r",
        "30",
        "-i",
        "pipe:0",
        "-i",
        str(ROOT / "mixed_audio.m4a"),
    ]
    for preview in [False, True]:
        cmd += [
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-colorspace",
            "bt709",
            "-color_primaries",
            "bt709",
            "-color_trc",
            "bt709",
            "-g",
            "60",
            "-movflags",
            "+faststart",
        ]
        if preview:
            cmd += [
                "-vf",
                "scale=720:1280:out_color_matrix=bt709",
                "-crf",
                "21",
                "-maxrate",
                "1490k",
                "-bufsize",
                "2800k",
                "-c:a",
                "aac",
                "-b:a",
                "128k",
                str(ROOT / "output.mp4"),
            ]
        else:
            cmd += [
                "-vf",
                "scale=out_color_matrix=bt709",
                "-crf",
                "19",
                "-maxrate",
                "5600k",
                "-bufsize",
                "9000k",
                "-c:a",
                "copy",
                str(MEDIA / "master.mp4"),
            ]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(round(DUR * FPS)):
            enc.stdin.write(render(i / FPS).tobytes())
            if i % 300 == 0:
                print(i, "frames", time.ctime(), flush=True)
    finally:
        enc.stdin.close()
        assert enc.wait() == 0
    assert (ROOT / "output.mp4").stat().st_size < 24 * 1024 * 1024


if __name__ == "__main__":
    main()
