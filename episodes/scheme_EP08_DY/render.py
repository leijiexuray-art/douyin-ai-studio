"""Render the vertical ledger preview from the approved timing and mixed narration."""
from functools import lru_cache
from pathlib import Path
import json
import math
import re
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
draft = json.loads((ROOT / "draft.json").read_text())
beats = draft["beats"]
duration = draft["duration"]
assert len(beats) == 9 and beats[0]["start"] == 0
assert all(b["start"] < b["end"] <= nxt for b, nxt in zip(
    beats, [b["start"] for b in beats[1:]] + [duration]))
ink, paper, yellow, mint, hot = "#111F2B", "#FFFAEF", "#FFCE48", "#58E2C0", "#CE4029"
bg = Image.new("RGB", (1080, 1920), ink)
grid = ImageDraw.Draw(bg)
for x in range(0, 1920, 60):
    grid.line((x, 0, x, 1920), "#192B38", 2)
    grid.line((0, x, 1080, x), "#192B38", 2)
source = Image.open(ROOT / "source.png").convert("RGB").resize((796, 154))


@lru_cache(None)
def font(size, digits):
    if digits:
        return ImageFont.truetype("/System/Library/Fonts/Supplemental/DIN Alternate Bold.ttf", size)
    return ImageFont.truetype("/System/Library/Fonts/Hiragino Sans GB.ttc", size, index=1)


def label(draw, x, y, text, size, color=ink, width=810, align="m", weight=0):
    digits = bool(re.fullmatch(r"[0-9,.]+", text))
    face = font(size, digits)
    if face.getlength(text) > width:
        face = font(int(size * width / face.getlength(text)), digits)
    draw.text((x, y), text, color, font=face, anchor=align+"m", stroke_width=weight)


def ease(x):
    return 1 - (1 - min(1, max(0, x))) ** 3


def frame(t):
    i = max(j for j, b in enumerate(beats) if b["start"] <= t)
    b = beats[i]
    dt = t - b["start"]
    frac = min(1, dt / (b["end"] - b["start"]))
    im = bg.copy()
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((94, 138, 410, 210), 12, fill=mint)
    label(d, 252, 173, "老雷拆暗账 · 08", 36)
    label(d, 932, 174, f"0{i+1}  /  09", 35, paper, align="r")
    for j in range(9):
        left = 95 + j * 94
        d.rectangle((left, 241, left+83, 249), "#3E515D")
        if j <= i:
            d.rectangle((left, 241, left+83*(frac if i == j else 1), 249), mint)
    label(d, 515, 383, b["title"], 105 if i == 0 else 86, paper, weight=2)
    label(d, 515, 558, b["focus"], 148 if i == 0 else 119, yellow, weight=3)
    # A torn receipt slides up. Keep all numerals away from the Douyin side rail.
    y = 714 + int((1 - ease(dt / .35)) * (0 if i == 0 else 54))
    d.rectangle((95, y, 935, 1290), paper)
    for x in range(95, 935, 28):
        d.polygon([(x, 1290), (x+14, 1306), (x+28, 1290)], fill=paper)
    label(d, 515, y+66, b["note"], 44, hot, width=770)
    for x in range(132, 904, 25):
        d.line((x, y+124, x+12, y+124), "#B3ADA3", 3)
    if i == 0:
        for j, (left, txt) in enumerate([(142, "无人"), (572, "招人")]):
            d.rounded_rectangle((left,y+192,left+315,y+440), 24, fill=ink if not j else hot)
            label(d,left+157,y+310,txt,109,paper)
        label(d,515,y+311,"≠",70,ink)
        d.arc((558,y+168,904,y+463), -75, -75+354*ease(dt/1.25), fill=hot, width=8)
        label(d,515,y+506,"AI 数字人直播加盟",36)
    elif i in (1, 2):
        if i == 2:
            im.paste(source,(117,y+152))
            label(d,515,y+342,"潮新闻   /   2025.04.14",30)
            for j, txt in enumerate(["设备","场地","招人"]):
                x = 142+j*255
                on = frac > [.52,.71,.82][j]
                d.rounded_rectangle((x,y+395,x+231,y+489),12,fill=ink if on else "#E6E2D9")
                label(d,x+116,y+441,txt,50,paper if on else ink)
        else:
            for j, (name, amt) in enumerate([("加盟费","98,000"),("其他投入","110,000"),("合计","208,000")]):
                yy = y + 210 + 135*j
                label(d,148,yy,name,50,align="l")
                label(d,880,yy,amt,92,hot if j==2 else ink,align="r")
            d.line((146,y+410,146+730*ease(frac*1.6),y+410),hot,6)
    elif 3 <= i <= 6:
        for j, amount in enumerate([98000,208000]):
            yy = y + 207 + j*183
            label(d,142,yy,["仅加盟费","全部投入"][j],46,align="l")
            value = f"{amount:,} 元" if i==3 else f"{round(amount/90):,} 元 / 天"
            label(d,890,yy,value,50,align="r")
            d.rounded_rectangle((142,yy+51,890,yy+99),9,fill="#E8E3D8")
            w = 748 * amount/208000 * ease((dt-.14*j)/.85)
            if w > 1:
                d.rounded_rectangle((142,yy+51,142+w,yy+99),9,fill=hot if j else "#168E79")
    elif i == 7:
        for j, txt in enumerate(["开张前，一共掏多少？","扣完开销，每天剩多少？"]):
            yy = y+244+165*j
            d.rounded_rectangle((146,yy-29,205,yy+30),7,outline=ink,width=4)
            if frac > .28+j*.37:
                d.line([(155,yy),(178,yy+21),(222,yy-34)],hot,10)
            label(d,247,yy,txt,52,align="l",width=630)
    else:
        for j in range(90):
            x, yy = 155+(j%15)*48, y+165+(j//15)*50
            d.rounded_rectangle((x,yy,x+37,yy+37),6,fill=hot if j>=90-round(10*ease(frac)) else ink)
        label(d,515,y+503,"90 天   →   80 天",50,hot)
    # Split captions at speech pauses and distribute time by text length.
    parts = re.findall(r'[^，。？！]+[，。？！]?', b["narration"])
    n = len(b["narration"]) * frac
    for part in parts:
        n -= len(part)
        if n <= 0:
            break
    label(d,515,1376, "假设测算  /  未计实际收益" if i>=3 else "潮新闻报道  /  当事人自述",32,mint)
    label(d,515,1471,part.rstrip("，。"),61,paper,weight=1)
    return im


if __name__ == "__main__":
    frame(1.6).save(ROOT / "cover_9x16.png")
    with subprocess.Popen([
        "ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1080x1920",
        "-r","30","-i","-","-i",str(ROOT / "mixed_audio.m4a"),"-c:v","libx264",
        "-crf","19","-preset","veryfast","-pix_fmt","yuv420p","-c:a","copy",
        "-movflags","+faststart",str(ROOT / "output.mp4")], stdin=subprocess.PIPE) as enc:
        for f in range(math.ceil(duration*30)):
            enc.stdin.write(frame(f/30).tobytes())
        enc.stdin.close()
        assert enc.wait() == 0
