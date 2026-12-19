"""Run python3 render.py [--proof] with the Mixkit originals in .preview/<id>.mp4.
The adjacent EP08 renderer provides the camera, type and the two BOJ document scans.
Source sizes for the scans are given in that renderer. No network or voice API is used.
"""

import importlib.util
import json
import subprocess
import sys
from bisect import bisect_right
from math import sin, atan2, cos
from pathlib import Path
import cv2 as cv
import numpy as np
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parent
media = root / ".preview"
spec = importlib.util.spec_from_file_location("camera", root.parent / "scheme_EP08_CODEX/render.py")
v = importlib.util.module_from_spec(spec)
spec.loader.exec_module(v)
data = json.loads((root / "draft.json").read_text())
B, dur = data["beats"], data["duration"]
starts = [p["start"] for p in B]
pages = [0, 2, 5, 8, 12, 14, 16, 19, 22, 25]
assert 180 <= dur <= 300 and len(B) == 26
for i, b in enumerate(B):
    assert b["captions"][0][0] == 0 and b["captions"][-1][0] < b["end"] - b["start"]
    if i:
        assert starts[i] - B[i - 1]["end"] >= (0.95 if i in pages else 0.6)
assert round(297.73 + 59.87, 2) == 357.6 and round(716.39 - 357.6, 2) == 358.79
debt = round(1610000 * 1.015)
assert [10400 * p - debt for p in (161, 155)] == [40250, -22150] and round(debt / 10400, 2) == 157.13
assert round(1000000 * 0.14 / 161) == 870

# Each shot starts inside a spoken beat. In points are in seconds of source footage.
shots = [
    [(0, 42108, 4.7), (3.5, 4401, 2), (5.45, 101098, 1), (6.68, 1384, 0.3)],
    [(0, 1384, 1.8), (6.1, 101088, 2)],
    [(0, 101549, 1), (3.41, 4401, 9), (7.55, 4455, 2)],
    [(0, 4453, 1), (3.88, 4231, 1)],
    [(0, 101542, 1), (5.03, 4454, 1)],
    [(0, 42108, 8), (3.85, 4449, 0.6), (7.47, 3650, 0.5)],
    [(0, 28893, 1), (3.1, 4401, 0.6), (6.32, 44076, 1)],
    [(0, 41183, 0.1), (5, 4451, 1), (9, 2561, 0.7)],
    [(0, 41646, 0.8), (4.64, 44049, 2), (8, 101549, 8)],
    [(0, 4455, 5), (2.2, 4442, 2), (4.78, 4449, 2), (6.1, 101088, 6), (8.7, 101098, 4.2)],
    [(0, 4454, 5), (3.15, 4451, 10), (6.77, 241, 1)],
    [(0, 101549, 5), (3.8, 41646, 4)],
    [(0, 42108, 1), (2.6, 4447, 4)],
    [(0, 101542, 2), (5.77, 18304, 1), (9.45, 4450, 5)],
    [(0, 4383, 2), (3.79, 4442, 0.1), (8.5, 42108, 10)],
    [(0, 4455, 1), (4, 18261, 2), (7.12, 4453, 6)],
    [(0, 18304, 6), (4.26, 241, 6.5)],
    [(0, 4451, 7), (3.5, 18296, 1), (6.85, 18261, 5), (9, 18304, 3)],
    [(0, 241, 10), (4.75, 101542, 4), (8.6, 18296, 5.5)],
    [(0, 28893, 6), (3.31, 18304, 0.1), (6.89, 41646, 0.5), (9.51, 4450, 11)],
    [(0, 2561, 4), (3, 41183, 0.2), (6.45, 3650, 5), (9.18, 4231, 8)],
    [(0, 4449, 1.4), (4.52, 4442, 4), (8, 4401, 4), (11.33, 4453, 12)],
    [(0, 4231, 13), (1.7, 21589, 1), (5, 21595, 5), (8.52, 18264, 0.4)],
    [(0, 18261, 7), (3.81, 21595, 10), (7.21, 18264, 3.2)],
    [(0, 21589, 8), (3.33, 18264, 5.3), (7.54, 4451, 16)],
    [(0, 4383, 11), (2.52, 21595, 16), (5.06, 44049, 7), (8.81, 4455, 7)],
]
v.MEDIA = media
v.cuts = []
for j, group in enumerate(shots):
    for delta, clip, ss in group:
        start = starts[j] + delta if v.cuts else 0
        k = len(v.cuts)
        x = 0.51 + 0.062 * sin(k * 1.9)
        v.cuts.append((start, clip, ss, x, 1.01 - x, 1, 0.09 + 0.04 * sin(k)))
v.cutTimes = [s[0] for s in v.cuts] + [dur]
assert sorted(v.cutTimes) == v.cutTimes
# Never hold a last frame or loop a shot.
for k, (t, clip, ss, x, y, speed, z) in enumerate(v.cuts):
    reader = cv.VideoCapture(str(v.path(clip)))
    assert reader.isOpened(), clip
    length = reader.get(7) / reader.get(5)
    reader.release()
    speed = min(
        1.35 if clip in (4401, 4454, 4453, 4231, 4442) else 1,
        (length - ss - 0.17) / (v.cutTimes[k + 1] - t),
    )
    assert speed > 0.61, (k, clip, speed)
    v.cuts[k] = (t, clip, ss, x, y, speed, z)
assert {str(c[1]) for c in v.cuts} == set(json.loads((root / "footage.json").read_text()))
print(len(v.cuts), "shots", dur, "s", flush=True)
gold, green, red, blue, white, gray = "#ffc554", "#61ebae", "#ff726f", "#7cd6ff", "#fffcf4", "#d3dfeb"
ink = (8, 16, 28, 229)
label, ease, slide = v.label, v.ease, v.slide


def box(x, y, r, b, edge=gold, fill=ink, radius=18, w=2):
    v.draw.rounded_rectangle((x, y, r, b), radius, fill, edge, w)


def txt(s, y, n=54, color=white, x=514, width=802, face="c", a=1, align="m"):
    label(s, x, y, n, color, face, width, 1 if n >= 40 else 0, align, a)


def ribbon(s, y, color=gold):
    box(102, y - 57, 926, y + 57, color, (8, 15, 26, 236), 15)
    txt(s, y, 47, color, width=773)


def rail(y, x2, c, amount, height=13, x=130):
    if amount > 0:
        v.draw.rounded_rectangle((x, y, x + (x2 - x) * ease(amount), y + height), height // 2, c)


def panel(tag, number, y, color=gold, sub="", a=1):
    if a <= 0:
        return
    dy = round(39 * (1 - ease(a)))
    y += dy
    box(88, y, 941, y + (355 if sub else 282), color)
    v.draw.rounded_rectangle((88, y + 29, 98, y + 113), 4, color)
    txt(tag, y + 66, 41, gray, x=133, align="l", width=760, a=a)
    txt(number, y + 184, 104, color, width=767, a=a)
    if sub:
        txt(sub, y + 300, 36, white, width=772, a=a)


def live(tag, t, y=292, h=370, color=gold):
    # Reframe the original landscape take to show context lost in the portrait crop.
    src = v.r.base
    H, W = src.shape[:2]
    scale = min(W / 850, H / h) / (1.02 + 0.075 * slide((t % 20) / 14))
    M = np.float32([[scale, 0, (W - 850 * scale) * 0.5], [0, scale, (H - scale * h) * 0.46]])
    img = cv.warpAffine(src, M, (850, h), flags=cv.INTER_LINEAR | cv.WARP_INVERSE_MAP)
    if v.cuts[v.r.index][1] == 1384:
        img = cv.convertScaleAbs(img, alpha=1.68, beta=4)
    v.frame.paste(Image.fromarray(cv.cvtColor(img, cv.COLOR_BGR2RGB)), (90, y))
    v.draw.rectangle((90, y + 2, 939, y + 66), (4, 11, 22, 192))
    v.draw.rectangle((88, y - 2, 941, y + h + 1), None, color, 3)
    txt(tag, y + 34, 33, white, 116, 794, align="l")


def split(y, left, right, a=1, c1=gold, c2=blue):
    for k, (tag, num), col in [(0, left, c1), (1, right, c2)]:
        if k and a <= 0:
            continue
        x = 89 + k * 438
        box(x, y, x + 413, y + 226, col)
        txt(tag, y + 57, 35, gray, x + 206, 370)
        txt(num, y + 151, 65, col, x + 206, 375, a=(a if k else 1))


def line(x, y, X, Y, c, u):
    if u <= 0:
        return
    a = atan2(Y - y, X - x)
    X = x + (X - x) * slide(u)
    Y = y + (Y - y) * slide(u)
    for w, color in [(22, (242, 184, 70, 63)), (7, c)]:
        v.draw.line((x, y, X, Y), color, w)
    if u > 0.85:
        v.draw.polygon([(X, Y)] + [(X - 27 * cos(a + d), Y - 27 * sin(a + d)) for d in (-0.52, 0.52)], c)


def deck(page, j, t):
    color = [gold, gold, blue, gold, blue, gold, blue, red, gold, gold][page]
    box(83, 75, 396, 130, color, (6, 14, 24, 233), 10)
    txt("◆ 老雷拆暗账 · EP08", 102, 30, white, 239, 286)
    box(780, 75, 944, 130, "#5b6573", (6, 14, 24, 220), 10, 1)
    txt(f"P{page + 1:02} / 10", 102, 31, white, 862, 150)
    if page:
        txt(B[j]["focus"], 191, 56, white, 86, 857, align="l")
        sources = [
            "",
            "来源 · FISCO 收盘贡献榜 / 日经指数编制规则",
            "东京时间 · 日本央行决议 / 日本交易所 / 路透",
            "2026.12.18 · 日经225现货 / 路透",
            "日本央行 · 12月18日东京外汇市况",
            "12月政策决定 · 美联储 / 日本央行",
            "假设算例 · 一年单利  |  未锁汇  |  不计费用",
            "假设算例 · 美元兑日元  |  非实际报价",
            "家庭账单 · 假设换汇场景",
            "老雷拆暗账  ·  东京市场与家庭账单",
        ]
        txt("机制示意 · 国际清算银行 BIS" if j == 21 else sources[page], 249, 31, gray, 87, 852, align="l")
        v.rule(84, 275, 943, color, 2)
    cap = next(s for time, s in reversed(B[j]["captions"]) if max(0, t) >= time)
    box(84, 1422, 943, 1533, color, (4, 10, 18, 246), 13)
    v.draw.rounded_rectangle((84, 1430, 94, 1525), 4, color)
    txt(cap, 1476, 49, white, width=810)


def equities(j, t):
    if j == 0:
        box(167, 238, 861, 305, "#f58d78", (60, 16, 23, 235), 12)
        txt("2026.12.18  日本央行利率决议", 272, 36, white, width=648)
        box(84, 334, 943, 764)
        v.draw.rounded_rectangle((84, 363, 96, 735), 5, red)
        txt("日本加息", 450, 99, gold)
        v.rule(145, 544, 882, "#5c6268", 2)
        txt("日经反涨716点", 643, 99, white)
        if t >= 3.5:
            ribbon("谁扛起了近一半？", 890)
        if t >= 5.44:
            live("情景镜头   /   半导体测试" if t < 6.68 else "情景镜头   /   服装零售", t, 999, 341)
    elif j == 1:
        live("服装零售   /   情景画面" if t < 6.1 else "半导体   ·   芯片测试", t, 214, 443)
        if t > 2.4:
            box(87, 703, 942, 1003, gold)
            txt("迅销   /   9983", 770, 48)
            txt(
                "优衣库母公司" if t < 4 else "+59.87 点",
                901,
                82,
                gold,
                a=(t - (2.4 if t < 4 else 4)) / 0.23,
            )
            rail(970, 265, gold, (t - 4) / 0.42)
        if t > 6.15:
            box(87, 1040, 942, 1340, blue)
            txt("爱德万测试   /   6857", 1107, 48)
            txt(
                "半导体测试" if t < 8 else "+297.73 点",
                1231,
                82,
                blue,
                a=(t - (6.15 if t < 8 else 8)) / 0.23,
            )
            rail(1300, 802, blue, (t - 8) / 0.42)
    elif j == 2:
        live("日经225  /  对收盘净涨点数的贡献", t, 319, 335)
        box(87, 694, 942, 1140)
        for k, (name, val, c, a) in enumerate(
            [("两家公司", "+357.60", gold, 0.18), ("其余223家", "+358.79", blue, 3.53)]
        ):
            if t < a:
                continue
            y = 799 + 194 * k
            txt("两家  49.92%" if not k else name, y, 45, white, 131, 341, align="l")
            txt(val + " 点", y, 62, c, 894, 419, a=(t - a - (3.96 if k else 0)) / 0.31, align="r")
            rail(y + 64, 888 - (2.5 if k == 0 else 0), c, (t - a) / (4 if k else 0.91), 23)
        if 1 < t < 7.65:
            txt("357.60 ÷ 716.39  ≈  49.92%", 1262, 54, gold, a=(t - 1) / 0.32)
        if t >= 7.68:
            ribbon("223家只多了 1.19 点", 1262)
    elif j == 3:
        box(88, 326, 940, 1200, blue, (7, 15, 27, 200))
        txt("日经225   /   每个方块代表一家公司", 398, 41)
        n = round(225 * ease(t / 2.1))
        for k in range(n):
            x = 161 + (k % 15) * 48
            y = 474 + (k // 15) * 46
            col = "#354354"
            if t > 2.65 + k * 0.013:
                col = green if k < 174 else red if k < 224 else gray
            v.draw.rounded_rectangle((x, y, x + 36, y + 34), 6, col)
        if t >= 3.7:
            for x, s, c in [(230, "174 家上涨", green), (517, "50 家下跌", red), (797, "1 家持平", white)]:
                txt(s, 1281, 43, c, x, 254, a=(t - 3.7) / 0.28)
    elif j == 4:
        live("日经225    /    价格加权", t, 308, 351)
        if t >= 2.2:
            box(87, 702, 942, 1179)
            txt("假设两只股票的调整后股价", 772, 42)
            for k, (p, c) in enumerate([("100 日元", blue), ("1,000 日元", gold)]):
                y = 884 + k * 156
                txt(p, y, 47, white, 131, 385, align="l")
                txt(
                    "涨 1%    +" + ("1" if k == 0 else "10") + " 日元",
                    y,
                    44,
                    c,
                    892,
                    403,
                    a=(t - 5.13) / 0.35,
                    align="r",
                )
                rail(y + 52, 130 + [76, 760][k], c, (t - 2.45 - k * 0.5) / 1.2, 19)
            if t >= 8.1:
                ribbon("涨幅一样，对指数的推力差10倍", 1284)
    elif j == 5:
        if t < 7.52:
            live("日本央行    ·    12月18日决定", t, 311, 389, blue)
            panel(
                "政策利率目标",
                "1.25%  →  1.50%",
                752,
                gold,
                "7 票赞成  /  2 票反对    ·    12月21日起执行",
                t / 0.38,
            )
            if t >= 5.14:
                ribbon("借钱更贵了，股票怎么还涨？", 1240, blue)
        else:
            a = slide((t - 7.55) / 3.25)
            tm = 930 - round(240 * a)
            v.clock(t - 7.5, "%02d:%02d" % divmod(tm, 60), -a * 120)
            txt("东京交易所  ·  当天收盘往前拨", 370, 43, gold)
    elif j == 6:
        live("东京交易所    /    现货上午交易时段", t, 313, 400, blue)
        panel("东京时间    ·    上午收盘", "11:30", 758, blue, a=(t - 0.97) / 0.3)
        if t >= 3.45:
            txt("比前收盘高 586.23 点", 1141, 66, gold, a=(t - 3.45) / 0.36)
            if t >= 6.54:
                txt("日本央行，几点发的公告？", 1282, 45)
    elif j == 7:
        txt("日本央行决议原件   ·   第 6 页", 371, 44, gold)
        if t >= 2.15:
            split(1023, ("午盘", "11:30"), ("决议公布", "11:53"), (t - 2.15) / 0.32, blue, gold)
        if t >= 5.23:
            txt("586.23 ÷ 716.39  ≈  81.83%", 1328, 57, gold, a=(t - 5.23) / 0.3)
    elif j == 8:
        live("起点不同，看到的盈亏就不同", t, 309, 294)
        box(87, 632, 942, 1190)
        for k, (tag, num, col, a) in enumerate(
            [
                ("上午高点", "60,915.44", red, 1.22),
                ("当天收盘", "60,482.35", white, 3.55),
                ("前一日收盘", "59,765.96", green, 4.99),
            ]
        ):
            y = 722 + 181 * k
            if t > a:
                txt(tag, y, 43, gray, 132, 326, align="l")
                txt(num, y, 67, col, 892, 472, "b", (t - a) / 0.26, "r")
                if k < 2:
                    v.rule(131, y + 92, 891, "#374659", 2)
        if t >= 5.45:
            s = "比前收   +716.39 点" if t < 8.08 else "从高点到收盘   −433.09 点"
            ribbon(s, 1299, green if t < 8.08 else red)
    elif j == 9:
        live(
            ["东京   /   上午", "纽约   /   前一交易日", "东京   /   开市", "半导体   /   芯片测试"][
                sum(t >= k for k in [2.2, 4.78, 6.1])
            ],
            t,
            319,
            502,
        )
        if t > 2.32:
            txt("美股科技股走强", 923, 65, gold, a=(t - 2.32) / 0.35)
        if t > 4.8:
            line(513, 992, 513, 1076, blue, (t - 4.8) / 0.51)
            txt("东京开盘" if t < 6 else "AI、半导体股活跃", 1160, 62)
        if t >= 8.75:
            txt("爱德万测试   ·   当日贡献第一", 1312, 47, blue)
    elif j == 10:
        live(
            "利率预期    /    消息落地前，市场已经在定价" if t < 3.2 else "打个比方   ·   续租合同",
            t,
            319,
            480,
        )
        if t >= 3.37:
            split(865, ("房租预算", "+1,000 元"), ("合同涨租", "+1,000 元"), (t - 6.9) / 0.36)
        if t >= 9.18:
            ribbon("超出预算的部分    0 元", 1231)
    elif j == 11:
        live("路透    /    东京市场交易时序", t, 320, 429)
        panel("午休  ·  宣布加息后", "股指期货一度走高", 801, gold, a=(t - 1.95) / 0.4)
        if t >= 4.46:
            txt("午后现货  12:30 — 15:30", 1177, 47, blue)
            txt("没超过早盘高点  60,915.44", 1302, 53, a=(t - 5.89) / 0.4)


def currency(j, t):
    if j == 12:
        live("东京外汇市场  /  1 美元能换多少日元", t, 320, 471, blue)
        if t >= 2.72:
            split(843, ("早上  09:00", "161"), ("下午  17:00", "161"), (t - 4.37) / 0.34, blue, blue)
        if t >= 5.41:
            ribbon("只看整数，够吗？", 1221)
    elif j == 13:
        txt("日本央行原表   ·   同一侧报价", 373, 44, blue)
        if t >= 2.33:
            split(1020, ("09:00", "161.46"), ("17:00", "161.13"), (t - 6.46) / 0.32, blue, gold)
        if t >= 9.72:
            txt("1 美元少换 0.33 日元", 1321, 57, gold)
    elif j == 14:
        live(
            "美日政策利率   /   看两端"
            if t < 3.9
            else ("纽约   ·   美联储" if t < 8.5 else "东京   ·   日本央行"),
            t,
            317,
            421,
        )
        panel("12月9日  ·  美联储宣布", "+0.25 个百分点", 789, blue, a=(t - 4.02) / 0.32)
        if t > 8.42:
            txt("12月18日  ·  日本央行宣布", 1155, 42)
            txt("+0.25 个百分点", 1278, 74, gold, a=(t - 8.9) / 0.31)
    elif j == 15:
        box(88, 325, 940, 1151)
        txt("美联储目标区间取下沿", 401, 46)
        for k, (tag, l, r, c) in enumerate(
            [("美国", "3.75%", "4.00%", blue), ("日本", "1.25%", "1.50%", gold)]
        ):
            y = 524 + 294 * k
            a = (t - 3.95 - k * 1.43) / 0.85
            txt(tag, y, 43, c, 142, 139, align="l")
            txt(l, y, 56, white, 426, 240)
            if a > 0:
                line(564, y, 658, y, c, a * 2)
                txt(r, y, 61, c, 794, 233, a=a * 2 - 0.75)
            rail(y + 84, 142 + float(l[:-1]) * 179, c, t - 0.39 - k * 0.48, 27, 142)
            if a > 0:
                rail(y + 84, 142 + float(l[:-1]) * 179 + 44.75, white, a, 27, 142 + float(l[:-1]) * 179)
        txt("美国上限 4.25%    ·    日本新利率12月21日生效", 1054, 35, gray, a=(t - 5.36) / 0.25)
        if t > 7.21:
            ribbon("相差 2.50 个百分点" if t < 9.7 else "加息前后，差距一样宽", 1278)
    elif j == 16:
        live("情景推演    /    一张日元借条", t, 316, 485, blue)
        txt("借日元", 926, 71, gold, 290, 355)
        line(457, 924, 569, 924, gold, (t - 1.12) / 0.45)
        txt("换美元", 926, 71, blue, 746, 340, a=(t - 1.28) / 0.35)
        if t > 2.17:
            txt("能躺着吃利差吗？", 1104, 71)
        if t > 5.86:
            ribbon("固定年息  ·  不计手续费  ·  不锁汇", 1280, blue)
    elif j == 17:
        live("借款日   /   资金去向" if t < 6.86 else "一年后   /   先看美元这边", t, 318, 361, blue)
        if t < 6.85:
            panel("借入日元", "1,610,000 日元", 721, gold, "年息 1.5%" if t > 1.98 else "")
            if t > 3.61:
                txt("÷ 161   =   10,000 美元", 1233, 62, blue, a=(t - 3.61) / 0.5)
        else:
            panel(
                "美元本金    ×    假设年利率",
                "10,000 × 4%",
                721,
                blue,
                "一年利息   400 美元",
                a=(t - 6.85) / 0.37,
            )
            if t > 9.16:
                ribbon("美元本息合计   10,400 美元", 1236, blue)
    elif j == 18:
        live("一年后    /    再看日元这边", t, 316, 327)
        box(89, 692, 940, 1182)
        for k, (tag, val, c, at) in enumerate(
            [
                ("本金", "1,610,000 日元", white, 0),
                ("一年利息", "24,150 日元", gold, 1.3),
                ("合计要还", "1,634,150 日元", gold, 2.73),
            ]
        ):
            if t >= at:
                y = 780 + 151 * k
                txt(tag, y, 43, c, 132, 233, align="l")
                txt(val, y, 55, c, 892, 552, a=(t - at) / 0.35, align="r")
                if k == 1:
                    v.rule(130, y + 75, 890, "#6f6e64", 2)
        if t > 6.58:
            ribbon(
                "汇率 161   ·   换回 1,674,400 日元" if t < 9 else "还款后剩下   +40,250 日元", 1285, green
            )
    elif j == 19:
        live("同一笔 10,400 美元    /    换回日元还债", t, 320, 323)
        box(87, 688, 942, 1167)
        txt("1 美元能换的日元数", 762, 43, gray)
        txt("161", 897, 118, gold, 283, 278, "b")
        line(443, 897, 568, 897, red, (t - 3.36) / 0.98)
        txt("155", 897, 118, red, 734, 298, "b", (t - 4.77) / 0.35)
        if t >= 6.79:
            txt("10,400 × 155  =  1,612,000", 1064, 54, a=(t - 6.79) / 0.35)
        if 7.25 < t < 9.72:
            txt("要还 1,634,150 日元", 1297, 54, white)
        if t > 9.72:
            ribbon("还款缺口    −22,150 日元", 1297, red)
    elif j == 20:
        box(86, 322, 943, 825)
        txt("这张借条的盈亏平衡点", 413, 50)
        txt("1,634,150 日元", 539, 65, gold, a=(t - 3.05) / 0.3)
        rail(620, 833, gray, (t - 4.59) / 0.5, 3, 195)
        txt("10,400 美元", 711, 65, blue, a=(t - 4.82) / 0.34)
        if t > 6.57:
            txt("≈ 157.13", 973, 144, white, a=(t - 6.57) / 0.31)
            txt("只适用于这笔假设借款", 1100, 36, gray)
        if t > 9.65:
            ribbon("从 161 回落约 2.40%   ·   利差耗尽", 1263, red)
    elif j == 21:
        txt("套息交易   /   还债时钱往哪走", 398, 49, gold)
        for k, (x, y, at, name) in enumerate(
            [
                (296, 628, 2.08, "借入日元"),
                (732, 628, 3.75, "卖日元买美元"),
                (732, 1053, 6, "若日元升值"),
                (296, 1053, 8.12, "买回日元还债"),
            ]
        ):
            if t < at:
                continue
            c = [gold, blue, red, gold][k]
            box(x - 177, y - 129, x + 177, y + 129, c)
            txt(f"0{k + 1}", y - 47, 64, c, x, 330, "b", (t - at) / 0.31)
            txt(name, y + 51, 44, white, x, 327, a=(t - at) / 0.34)
        line(480, 630, 547, 630, gold, (t - 3.36) / 0.44)
        if t >= 5.8:
            for y in (783, 817, 851, 885):
                v.draw.line((733, y, 733, y + 15), gray, 4)
            txt("假如", 846, 36, white, 812, 118)
        line(547, 1053, 480, 1053, red, (t - 8.73) / 0.74)
        if t > 11.26:
            u = slide((t - 11.26) / 0.72)
            v.draw.line((296, 1183, 296, 1219), gold, 6)
            v.draw.line((296, 1219, 296 + 436 * u, 1219), gold, 6)
            line(732, 1221, 732, 1183, gold, (t - 11.97) / 0.28)
        if t > 11.52:
            ribbon("集中买回日元，可能加剧升值", 1308)
    elif j == 22:
        live("东京   /   留学家庭的一笔开销", t, 324, 465)
        panel("学校要求足额到账", "1,000,000 日元", 841, gold, a=(t - 3.13) / 0.33)
        if t >= 5:
            ribbon("只盯美元兑日元 161，够吗？", 1264, blue)
    elif j == 23:
        box(88, 320, 940, 663)
        txt("100万日元学费，换算成人民币", 402, 45)
        txt("1,000,000 ÷ 161 × 美元价格", 526, 58, gold)
        txt("固定美元兑日元    ·    忽略手续费", 612, 33, gray)
        for k, (rate, rmb, c, at) in enumerate(
            [("7.00", "43,478.26", blue, 2.26), ("7.14", "44,347.83", gold, 4.01)]
        ):
            if t <= at:
                continue
            y = 720 + k * 233
            box(87, y, 942, y + 202, c)
            txt("1 美元 = " + rate + " 元人民币", y + 59, 41, gray, a=(t - at) / 0.25)
            txt(rmb + " 元", y + 143, 62, c, a=(t - 5.42 - 0.69 * k) / 0.27)
        if t >= 7.46:
            ribbon("相差 869.57 元  ≈  870 元", 1286, red)
    elif j == 24:
        live("留学缴费    ·    同样的到账金额再比价", t, 318, 444)
        box(86, 826, 942, 1312)
        txt("问银行的这一句", 906, 46, gold)
        txt("算上手续费，", 1024, 59, a=(t - 2.63) / 0.33)
        txt("足额到账100万日元，", 1123, 59, a=(t - 3.76) / 0.33)
        txt("总共扣多少人民币？", 1223, 62, gold, a=(t - 5.07) / 0.31)
    else:
        if t < 5.15:
            panel("日经收涨716点", "买在高点，仍可能亏", 383, gold, "比较的起点不同")
            panel("美元兑日元没动", "人民币学费仍可能涨", 828, blue, "付款用的货币不同", (t - 2.6) / 0.41)
        else:
            box(88, 391, 940, 1170, gold, (6, 12, 21, 209))
            txt("“", 531, 126, gold, 195, 135, "s")
            txt("新闻里报的是行情，", 705, 69, a=(t - 6.7) / 0.4)
            txt("银行卡里扣的，", 849, 69, a=(t - 9) / 0.37)
            txt("才是你的成本。", 978, 76, gold, a=(t - 10.6) / 0.37)
            txt("—   老雷拆暗账   —", 1097, 35, gray)


def render(T):
    j = max(0, bisect_right(starts, T) - 1)
    page = bisect_right(pages, j) - 1
    t = T - starts[j]
    shot = v.r.get(T)
    bg = cv.multiply(shot, v.grade, scale=0.72 / 255)
    if j == 7:
        v.original(bg, 0, min(5.2, max(0, t * 1.22)))
    if j == 13:
        v.original(bg, 1, min(9, max(0, t)))
    v.frame = Image.fromarray(cv.cvtColor(bg, cv.COLOR_BGR2RGB))
    v.draw = ImageDraw.Draw(v.frame, "RGBA")
    (equities if j < 12 else currency)(j, t)
    deck(page, j, t)
    if T > dur - 0.5:
        v.frame = Image.blend(Image.new("RGB", (1080, 1920)), v.frame, slide((dur - T) / 0.5))
    return v.frame


if __name__ == "__main__":
    if "--proof" in sys.argv:
        for group in (0, 1):
            sheet = Image.new("RGB", (6 * 216, 5 * 384))
            n = 0
            for j in range(group * 13, group * 13 + 13):
                for dt in [0, 3.9, 6.22] if j == 0 else [2.98, B[j]["end"] - starts[j] - 0.25]:
                    T = 0 if j == 0 and dt == 0 else starts[j] + dt
                    f = render(T)
                    if j in (7, 13) and dt < 3:
                        f.save(media / f"doc{j}.jpg", quality=94)
                    sheet.paste(f.resize((216, 384), Image.Resampling.LANCZOS), (n % 6 * 216, n // 6 * 384))
                    n += 1
            sheet.save(media / f"check{group}.jpg", quality=93)
        sys.exit()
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
        str(root / "mixed_audio.m4a"),
    ]
    for preview in (False, True):
        cmd += [
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-t",
            str(dur),
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-threads",
            "4",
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
            cap = int(23.4 * 1024 * 1024 * 8 / 1000 / dur - 124)
            cmd += [
                "-vf",
                "scale=720:1280:out_color_matrix=bt709",
                "-crf",
                "22",
                "-maxrate",
                f"{cap}k",
                "-bufsize",
                "1450k",
                "-c:a",
                "aac",
                "-b:a",
                "112k",
                str(root / "output.mp4"),
            ]
        else:
            cmd += [
                "-vf",
                "scale=out_color_matrix=bt709",
                "-crf",
                "19",
                "-maxrate",
                "5200k",
                "-bufsize",
                "9400k",
                "-c:a",
                "copy",
                str(media / "master.mp4"),
            ]
    enc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    try:
        for i in range(round(dur * 30)):
            enc.stdin.write(render(i / 30).tobytes())
            if i % 450 == 0:
                print(i, flush=True)
    finally:
        enc.stdin.close()
        assert enc.wait() == 0
    assert (root / "output.mp4").stat().st_size < 24 * 1024 * 1024
