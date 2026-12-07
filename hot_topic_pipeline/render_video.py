#!/usr/bin/env python3
"""Local 5-act hot-topic investigation video renderer (1080p60 Python + FFmpeg).

Replicates the audio-first, single-timeline, 5-act visual documentary workflow:
  1. Synthesize Chinese narration + optional English analyst quote via edge_tts.
  2. Measure exact durations with ffprobe and lock timeline.json.
  3. Synthesize procedural suspense drum/bass BGM via numpy and mix master audio.
  4. Render 5 visual acts directly to FFmpeg rawvideo pipe at 60fps:
     - Acts 1-2: Warm ivory newspaper front-page theme + metric cards + subtle zoom.
     - Act 3: Shattered-screen transition into black/blood-red alert + node cards.
     - Act 4: Drum-synced fast cuts + live bilingual waveform card + 60fps cliff chart.
     - Act 5: Dark atmospheric night scene + centered closing quote + black outro.
  5. Validate output with ffprobe, export 5x5 QA contact sheet, and clean .tmp/.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import math
import os
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/System/Library/Fonts/STHeiti Medium.ttc"
FONT_LIGHT = "/System/Library/Fonts/STHeiti Light.ttc"
FONT_SERIF = "/System/Library/Fonts/Supplemental/Songti.ttc"

FPS = 60
SAMPLE_RATE = 44100


def load_font(path: str, size: int) -> ImageFont.FreeTypeFont:
    for candidate in (path, FONT_BOLD, FONT_LIGHT, FONT_SERIF):
        if os.path.exists(candidate):
            try:
                return ImageFont.truetype(candidate, size=size)
            except OSError:
                continue
    return ImageFont.load_default()


def ffprobe_json(path: Path) -> dict:
    cmd = [
        "ffprobe", "-v", "quiet", "-print_format", "json",
        "-show_format", "-show_streams", str(path),
    ]
    out = subprocess.check_output(cmd, text=True)
    return json.loads(out)


def get_audio_duration(path: Path) -> float:
    info = ffprobe_json(path)
    return float(info["format"]["duration"])


async def synth_tts_async(jobs: list[tuple[str, str, Path, str]]) -> None:
    for text, voice, out_path, rate in jobs:
        comm = edge_tts.Communicate(text, voice, rate=rate)
        await comm.save(str(out_path))


def synthesize_audio_assets(topic: dict, tmp_dir: Path) -> tuple[dict, Path]:
    """Synthesize all voice lines, build locked timeline, and mix master WAV."""
    tts_dir = tmp_dir / "tts"
    tts_dir.mkdir(parents=True, exist_ok=True)

    jobs = []
    line_records = []
    idx = 0
    for act in topic["acts"]:
        act_num = act["act"]
        for line in act["lines"]:
            idx += 1
            mp3_path = tts_dir / f"line_{idx:02d}.mp3"
            jobs.append((line["text"], "zh-CN-YunxiNeural", mp3_path, "+6%"))
            line_records.append({
                "id": idx,
                "act": act_num,
                "text": line["text"],
                "mp3": str(mp3_path),
            })

    en_quote = topic.get("english_quote")
    en_path = None
    if en_quote and en_quote.get("en_text"):
        en_path = tts_dir / "en_quote.mp3"
        jobs.append((en_quote["en_text"], "en-US-ChristopherNeural", en_path, "+0%"))

    asyncio.run(synth_tts_async(jobs))

    # Build locked timeline
    cursor = 0.6  # intro breath
    timeline_events = []
    act_spans = {}

    # Insert English quote at start of Act 4 before Act 4 narration lines
    en_inserted = False
    for rec in line_records:
        act_num = rec["act"]
        if act_num == 4 and en_path is not None and not en_inserted:
            en_dur = get_audio_duration(en_path)
            en_start = cursor
            en_end = en_start + en_dur
            timeline_events.append({
                "kind": "en_quote",
                "act": 4,
                "start": round(en_start, 3),
                "end": round(en_end, 3),
                "duration": round(en_dur, 3),
                "audio": str(en_path),
                "en_text": en_quote["en_text"],
                "zh_text": en_quote["zh_text"],
                "speaker": en_quote.get("speaker", "ANALYST"),
            })
            act_spans.setdefault(4, [en_start, en_end])[1] = en_end
            cursor = en_end + 0.35
            en_inserted = True

        dur = get_audio_duration(Path(rec["mp3"]))
        start = cursor
        end = start + dur
        timeline_events.append({
            "kind": "zh_line",
            "id": rec["id"],
            "act": act_num,
            "start": round(start, 3),
            "end": round(end, 3),
            "duration": round(dur, 3),
            "audio": rec["mp3"],
            "text": rec["text"],
        })
        if act_num not in act_spans:
            act_spans[act_num] = [start, end]
        else:
            act_spans[act_num][1] = end

        # Short pause between lines; slightly longer between acts
        cursor = end + 0.28

    # Extend act spans to touch seamlessly and add Act 5 outro tail
    act_ranges = {}
    prev_end = 0.0
    for act_num in sorted(act_spans.keys()):
        s, e = act_spans[act_num]
        start_bound = prev_end if act_num > 1 else 0.0
        end_bound = e + (0.45 if act_num < 5 else 2.6)
        act_ranges[act_num] = {"start": round(start_bound, 3), "end": round(end_bound, 3)}
        prev_end = end_bound

    total_duration = round(prev_end, 3)

    # Decode each speech MP3 to float32 mono 44.1kHz and mix into voice track
    n_samples = int(math.ceil(total_duration * SAMPLE_RATE))
    voice_buf = np.zeros(n_samples, dtype=np.float32)
    en_wave_samples = np.zeros(n_samples, dtype=np.float32)

    for ev in timeline_events:
        raw = subprocess.check_output([
            "ffmpeg", "-v", "quiet", "-i", ev["audio"],
            "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"
        ])
        samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
        s_idx = int(ev["start"] * SAMPLE_RATE)
        end_idx = min(n_samples, s_idx + len(samples))
        seg = samples[: end_idx - s_idx]
        voice_buf[s_idx:end_idx] += seg
        if ev["kind"] == "en_quote":
            en_wave_samples[s_idx:end_idx] += seg

    # Procedural suspense drum + sub-bass BGM aligned to act transitions
    t = np.arange(n_samples, dtype=np.float32) / SAMPLE_RATE
    bgm = np.zeros(n_samples, dtype=np.float32)

    # Subtle sub-bass drone
    drone = 0.08 * np.sin(2 * np.pi * 55.0 * t) + 0.04 * np.sin(2 * np.pi * 82.5 * t)
    bgm += drone

    # Pulse kick every 0.5s in Acts 3-4, softer pulse in Acts 1-2
    act3_start = act_ranges[3]["start"]
    act5_start = act_ranges[5]["start"]
    beat_times = np.arange(0.5, total_duration - 1.2, 0.5)
    for bt in beat_times:
        b_idx = int(bt * SAMPLE_RATE)
        dur_s = int(0.18 * SAMPLE_RATE)
        e_idx = min(n_samples, b_idx + dur_s)
        lt = np.arange(e_idx - b_idx, dtype=np.float32) / SAMPLE_RATE
        freq = 95.0 * np.exp(-lt * 18.0) + 42.0
        amp = 0.24 if (act3_start <= bt < act5_start) else 0.09
        kick = amp * np.sin(2 * np.pi * freq * lt) * np.exp(-lt * 16.0)
        bgm[b_idx:e_idx] += kick

    # Glass shatter / tension sting at Act 3 start
    s3_idx = int(act3_start * SAMPLE_RATE)
    sting_len = min(n_samples - s3_idx, int(0.7 * SAMPLE_RATE))
    if sting_len > 0:
        lt = np.arange(sting_len, dtype=np.float32) / SAMPLE_RATE
        rng = np.random.default_rng(42)
        noise = rng.normal(0, 1, sting_len).astype(np.float32)
        sting = (0.35 * noise * np.exp(-lt * 8.0)) + (0.28 * np.sin(2 * np.pi * 110.0 * lt) * np.exp(-lt * 4.0))
        bgm[s3_idx:s3_idx + sting_len] += sting

    # Duck BGM where voice is active
    voice_env = np.convolve(np.abs(voice_buf), np.ones(2048, dtype=np.float32) / 2048.0, mode="same")
    duck = np.clip(1.0 - voice_env * 2.2, 0.35, 1.0)
    master = np.clip(voice_buf * 0.92 + bgm * duck, -0.98, 0.98)

    # Fade out last 1.0s
    fade_len = min(n_samples, SAMPLE_RATE)
    master[-fade_len:] *= np.linspace(1.0, 0.0, fade_len, dtype=np.float32)

    master_wav = tmp_dir / "master_audio.wav"
    pcm = (master * 32767.0).astype(np.int16)
    with wave.open(str(master_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm.tobytes())

    # Compute per-frame RMS envelope for Act 4 waveform animation
    samples_per_frame = SAMPLE_RATE // FPS
    n_frames = int(math.ceil(total_duration * FPS))
    en_env = []
    for fi in range(n_frames):
        a = fi * samples_per_frame
        b = min(n_samples, a + samples_per_frame)
        chunk = en_wave_samples[a:b]
        rms = float(np.sqrt(np.mean(chunk ** 2))) if len(chunk) else 0.0
        en_env.append(round(min(1.0, rms * 4.5), 4))

    timeline = {
        "title": topic["title"],
        "total_duration": total_duration,
        "fps": FPS,
        "n_frames": n_frames,
        "acts": act_ranges,
        "events": timeline_events,
        "en_waveform_env": en_env,
    }
    timeline_path = tmp_dir / "timeline.json"
    timeline_path.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    return timeline, master_wav


def draw_wrapped_text(
    draw: ImageDraw.ImageDraw,
    text: str,
    font: ImageFont.FreeTypeFont,
    max_width: int,
    xy: tuple[int, int],
    fill: tuple[int, int, int] | tuple[int, int, int, int],
    line_gap: int = 12,
    center_x: int | None = None,
) -> int:
    tokens = []
    ascii_buf = ""
    for ch in text:
        if ch.isascii() and (ch.isalnum() or ch in "'-.,:;!?\"/"):
            ascii_buf += ch
        else:
            if ascii_buf:
                tokens.append(ascii_buf)
                ascii_buf = ""
            tokens.append(ch)
    if ascii_buf:
        tokens.append(ascii_buf)

    lines = []
    cur = ""
    for tok in tokens:
        test = cur + tok
        w = draw.textlength(test, font=font)
        if w <= max_width or not cur:
            cur = test
        else:
            lines.append(cur.rstrip())
            cur = tok.lstrip()
    if cur:
        lines.append(cur.rstrip())

    x, y = xy
    bbox = font.getbbox("测试Ag")
    lh = (bbox[3] - bbox[1]) + line_gap
    for ln in lines:
        if center_x is not None:
            lw = draw.textlength(ln, font=font)
            draw.text((center_x - lw / 2, y), ln, font=font, fill=fill)
        else:
            draw.text((x, y), ln, font=font, fill=fill)
        y += lh
    return y


def make_newspaper_act_bg(w: int, h: int, act_cfg: dict, topic: dict, act_num: int) -> Image.Image:
    """Acts 1-2: Warm ivory newspaper front-page theme with metric cards."""
    img = Image.new("RGB", (w, h), (245, 240, 230))
    draw = ImageDraw.Draw(img)

    # Subtle paper grid lines
    for gx in range(0, w, 64):
        draw.line([(gx, 0), (gx, h)], fill=(236, 230, 218), width=1)
    for gy in range(0, h, 64):
        draw.line([(0, gy), (w, gy)], fill=(236, 230, 218), width=1)

    pad = int(w * 0.06)
    ink = (26, 24, 22)
    muted = (110, 102, 92)
    accent = (178, 38, 34) if act_num == 2 else (28, 78, 128)

    # Top masthead
    f_kicker = load_font(FONT_BOLD, max(20, int(h * 0.022)))
    f_title = load_font(FONT_SERIF, max(44, int(w * 0.038)))
    f_sub = load_font(FONT_LIGHT, max(22, int(h * 0.024)))

    draw.line([(pad, int(h * 0.07)), (w - pad, int(h * 0.07))], fill=ink, width=4)
    draw.text((pad, int(h * 0.085)), act_cfg.get("kicker", "SPECIAL REPORT"), font=f_kicker, fill=accent)
    draw.text((w - pad - 340, int(h * 0.085)), "DATA BRIEF // 2026", font=f_kicker, fill=muted)
    draw.line([(pad, int(h * 0.13)), (w - pad, int(h * 0.13))], fill=ink, width=2)

    y = draw_wrapped_text(draw, act_cfg["headline"], f_title, w - 2 * pad, (pad, int(h * 0.16)), ink, line_gap=14)
    draw_wrapped_text(draw, topic["title"], f_sub, w - 2 * pad, (pad, y + 12), muted, line_gap=8)

    # Two comparison metric cards
    cards = act_cfg.get("cards", [])
    card_top = int(h * 0.40)
    card_h = int(h * 0.34)
    gap = int(w * 0.04)
    is_vertical = h > w
    f_clabel = load_font(FONT_BOLD, max(24, int(w * 0.018)))
    f_cval = load_font(FONT_BOLD, max(56, int(w * 0.055)))
    f_cnote = load_font(FONT_LIGHT, max(20, int(w * 0.016)))

    if is_vertical:
        cw = w - 2 * pad
        ch = int(h * 0.16)
        for ci, card in enumerate(cards[:2]):
            cy = card_top + ci * (ch + 28)
            draw.rounded_rectangle([(pad, cy), (pad + cw, cy + ch)], radius=16, fill=(255, 252, 245), outline=ink, width=3)
            draw.rectangle([(pad, cy), (pad + 14, cy + ch)], fill=accent)
            draw.text((pad + 38, cy + 28), card["label"], font=f_clabel, fill=muted)
            draw.text((pad + 38, cy + 78), card["value"], font=f_cval, fill=accent)
            draw.text((pad + 38, cy + ch - 52), card["note"], font=f_cnote, fill=ink)
    else:
        cw = (w - 2 * pad - gap) // 2
        for ci, card in enumerate(cards[:2]):
            cx = pad + ci * (cw + gap)
            draw.rounded_rectangle([(cx, card_top), (cx + cw, card_top + card_h)], radius=18, fill=(255, 252, 245), outline=ink, width=3)
            draw.rectangle([(cx, card_top), (cx + cw, card_top + 12)], fill=accent)
            draw.text((cx + 38, card_top + 38), card["label"], font=f_clabel, fill=muted)
            draw.text((cx + 38, card_top + 105), card["value"], font=f_cval, fill=accent)
            draw.text((cx + 38, card_top + card_h - 68), card["note"], font=f_cnote, fill=ink)

    return img


def make_alert_act_bg(w: int, h: int, act_cfg: dict) -> Image.Image:
    """Act 3: Black/blood-red alert with crash node cards."""
    img = Image.new("RGB", (w, h), (13, 13, 16))
    draw = ImageDraw.Draw(img)
    pad = int(w * 0.06)
    red = (217, 38, 38)
    white = (244, 244, 248)
    muted = (170, 170, 182)

    # Top hazard bar
    draw.rectangle([(0, 0), (w, 12)], fill=red)
    f_kicker = load_font(FONT_BOLD, max(22, int(w * 0.017)))
    f_title = load_font(FONT_BOLD, max(44, int(w * 0.036)))
    draw.text((pad, int(h * 0.09)), act_cfg.get("kicker", "RED ALERT"), font=f_kicker, fill=red)
    draw_wrapped_text(draw, act_cfg["headline"], f_title, w - 2 * pad, (pad, int(h * 0.14)), white, line_gap=12)

    nodes = act_cfg.get("crash_nodes", [])
    is_vertical = h > w
    f_time = load_font(FONT_BOLD, max(22, int(w * 0.018)))
    f_evt = load_font(FONT_BOLD, max(28, int(w * 0.022)))
    f_delta = load_font(FONT_BOLD, max(44, int(w * 0.038)))

    top_y = int(h * 0.36)
    if is_vertical:
        cw = w - 2 * pad
        ch = int(h * 0.13)
        for i, node in enumerate(nodes[:3]):
            ny = top_y + i * (ch + 24)
            draw.rounded_rectangle([(pad, ny), (pad + cw, ny + ch)], radius=14, fill=(28, 16, 18), outline=red, width=2)
            draw.text((pad + 32, ny + 22), node["time"], font=f_time, fill=red)
            draw.text((pad + 32, ny + 68), node["event"], font=f_evt, fill=white)
            dw = draw.textlength(node["delta"], font=f_delta)
            draw.text((pad + cw - dw - 32, ny + 54), node["delta"], font=f_delta, fill=red)
    else:
        gap = int(w * 0.03)
        cw = (w - 2 * pad - 2 * gap) // 3
        ch = int(h * 0.36)
        for i, node in enumerate(nodes[:3]):
            nx = pad + i * (cw + gap)
            draw.rounded_rectangle([(nx, top_y), (nx + cw, top_y + ch)], radius=16, fill=(26, 15, 17), outline=red, width=2)
            draw.rectangle([(nx, top_y), (nx + cw, top_y + 8)], fill=red)
            draw.text((nx + 28, top_y + 34), node["time"], font=f_time, fill=red)
            draw_wrapped_text(draw, node["event"], f_evt, cw - 56, (nx + 28, top_y + 92), white, line_gap=8)
            draw.text((nx + 28, top_y + ch - 88), node["delta"], font=f_delta, fill=red)
    return img


def make_act4_base(w: int, h: int, topic: dict) -> Image.Image:
    """Act 4 base canvas: dark slate command board ready for waveform & 60fps cliff chart."""
    img = Image.new("RGB", (w, h), (11, 14, 20))
    draw = ImageDraw.Draw(img)
    pad = int(w * 0.055)
    f_kicker = load_font(FONT_BOLD, max(20, int(w * 0.015)))
    f_title = load_font(FONT_BOLD, max(36, int(w * 0.028)))
    draw.text((pad, int(h * 0.07)), "ACT 04 // LIVE SIGNAL & 60FPS CLIFF METRICS", font=f_kicker, fill=(86, 180, 255))
    draw.text((pad, int(h * 0.115)), topic["acts"][3]["headline"], font=f_title, fill=(242, 245, 250))

    # Waveform card frame (left or top)
    eq = topic.get("english_quote", {})
    is_vertical = h > w
    f_spk = load_font(FONT_BOLD, max(18, int(w * 0.014)))
    f_en = load_font(FONT_LIGHT, max(22, int(w * 0.016)))
    f_zh = load_font(FONT_BOLD, max(24, int(w * 0.018)))

    if is_vertical:
        wx, wy, ww, wh = pad, int(h * 0.19), w - 2 * pad, int(h * 0.25)
    else:
        wx, wy, ww, wh = pad, int(h * 0.21), int(w * 0.41), int(h * 0.56)

    draw.rounded_rectangle([(wx, wy), (wx + ww, wy + wh)], radius=18, fill=(20, 25, 36), outline=(56, 98, 150), width=2)
    draw.text((wx + 28, wy + 24), f"AUDIO INTERCEPT // {eq.get('speaker', 'DESK')}", font=f_spk, fill=(86, 180, 255))
    y_after_en = draw_wrapped_text(draw, f"\"{eq.get('en_text', '')}\"", f_en, ww - 56, (wx + 28, wy + 68), (210, 224, 242), line_gap=8)
    draw_wrapped_text(draw, eq.get("zh_text", ""), f_zh, ww - 56, (wx + 28, y_after_en + 14), (255, 212, 110), line_gap=8)
    return img


def render_cliff_chart_rgba(cw: int, ch: int, chart_data: dict, progress: float) -> Image.Image:
    """Render smooth 60fps cliff chart overlay using matplotlib."""
    dpi = 100
    fig, ax = plt.subplots(figsize=(cw / dpi, ch / dpi), dpi=dpi)
    fig.patch.set_facecolor("#141924")
    ax.set_facecolor("#141924")

    vals = chart_data["values"]
    labels = chart_data["labels"]
    xs = np.linspace(0, len(vals) - 1, 240)
    ys = np.interp(xs, np.arange(len(vals)), vals)
    cut = max(2, int(len(xs) * min(1.0, max(0.02, progress))))

    ax.plot(xs[:cut], ys[:cut], color="#ff4757", linewidth=3.5)
    ax.fill_between(xs[:cut], ys[:cut], min(vals) - 5, color="#ff4757", alpha=0.18)
    ax.scatter([xs[cut - 1]], [ys[cut - 1]], color="#ffd166", s=65, zorder=5)

    ax.set_xlim(0, len(vals) - 1)
    ax.set_ylim(min(vals) - 5, max(vals) + 4)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels, color="#9fb0c7", fontsize=11)
    ax.tick_params(axis="y", colors="#9fb0c7", labelsize=11)
    ax.grid(color="#263147", linestyle="--", linewidth=0.8, alpha=0.7)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("bottom", "left"):
        ax.spines[spine].set_color("#394b6b")
    ax.set_title("72H INDEX TRAJECTORY", color="#e6eef8", fontsize=13, fontweight="bold", pad=12)
    plt.tight_layout()

    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba())
    plt.close(fig)
    return Image.fromarray(buf)


def make_act5_bg(w: int, h: int, closing: dict) -> Image.Image:
    """Act 5: Dark atmospheric night scene with centered closing quote."""
    img = Image.new("RGB", (w, h), (8, 10, 16))
    draw = ImageDraw.Draw(img)

    # Atmospheric soft skyline glow
    for r in range(280, 20, -20):
        c = int(12 + (280 - r) * 0.08)
        draw.ellipse([(w // 2 - r * 2, int(h * 0.58) - r // 2), (w // 2 + r * 2, int(h * 0.58) + r // 2)], fill=(c, c + 6, c + 20))

    f_quote = load_font(FONT_SERIF, max(40, int(w * 0.032)))
    f_sub = load_font(FONT_LIGHT, max(20, int(w * 0.015)))
    draw_wrapped_text(
        draw,
        f"“{closing['quote']}”",
        f_quote,
        int(w * 0.78),
        (0, int(h * 0.42)),
        (246, 242, 232),
        line_gap=16,
        center_x=w // 2,
    )
    sw = draw.textlength(closing.get("sub", ""), font=f_sub)
    draw.text(((w - sw) / 2, int(h * 0.62)), closing.get("sub", ""), font=f_sub, fill=(130, 146, 175))
    return img


def make_subtitle_overlay(w: int, h: int, text: str) -> Image.Image:
    overlay = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    draw = ImageDraw.Draw(overlay)
    f_sub = load_font(FONT_BOLD, max(32, int(w * 0.025)))
    tw = draw.textlength(text, font=f_sub)
    bh = int(h * 0.075)
    bw = min(int(w * 0.88), int(tw + 64))
    bx = (w - bw) // 2
    by = int(h * 0.84)
    draw.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=14, fill=(10, 12, 16, 195))
    draw.text(((w - tw) / 2, by + (bh - f_sub.size) // 2 - 2), text, font=f_sub, fill=(255, 255, 255, 255))
    return overlay


def choose_h264_encoder() -> list[str]:
    encoders = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True)
    if "h264_videotoolbox" in encoders:
        return ["-c:v", "h264_videotoolbox", "-b:v", "8M", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "19", "-pix_fmt", "yuv420p"]


def render_video(topic: dict, timeline: dict, master_wav: Path, out_path: Path, w: int, h: int) -> None:
    out_path.parent.mkdir(parents=True, exist_ok=True)
    n_frames = timeline["n_frames"]
    act_ranges = {int(k): v for k, v in timeline["acts"].items()}
    events = timeline["events"]
    en_env = timeline["en_waveform_env"]

    # Pre-render static act backgrounds
    bg1 = make_newspaper_act_bg(w, h, topic["acts"][0], topic, 1)
    bg2 = make_newspaper_act_bg(w, h, topic["acts"][1], topic, 2)
    bg3 = make_alert_act_bg(w, h, topic["acts"][2])
    bg4 = make_act4_base(w, h, topic)
    bg5 = make_act5_bg(w, h, topic["closing_quote"])
    black_outro = Image.new("RGB", (w, h), (0, 0, 0))

    # Pre-render subtitle layers keyed by event id
    sub_cache = {}
    for ev in events:
        if ev["kind"] == "zh_line" and ev["act"] != 5:
            sub_cache[ev["id"]] = make_subtitle_overlay(w, h, ev["text"])

    # Pre-render chart sequence at 12fps and map to 60fps for smooth cliff curve without slow per-frame matplotlib overhead
    is_vertical = h > w
    if is_vertical:
        chart_box = (int(w * 0.055), int(h * 0.47), int(w * 0.89), int(h * 0.32))
        wave_box = (int(w * 0.08), int(h * 0.365), int(w * 0.84), int(h * 0.055))
    else:
        chart_box = (int(w * 0.49), int(h * 0.21), int(w * 0.455), int(h * 0.56))
        wave_box = (int(w * 0.075), int(h * 0.61), int(w * 0.37), int(h * 0.12))

    chart_steps = 60
    chart_frames = [
        render_cliff_chart_rgba(chart_box[2], chart_box[3], topic["chart_data"], (i + 1) / chart_steps)
        for i in range(chart_steps)
    ]

    # Compliance AI badge
    f_badge = load_font(FONT_BOLD, max(18, int(w * 0.013)))
    badge_text = topic.get("ai_badge", "AI辅助制作")

    # Build active line lookup by frame
    active_sub = [None] * n_frames
    for ev in events:
        if ev["kind"] == "zh_line" and ev["act"] != 5:
            s_f = max(0, int(ev["start"] * FPS))
            e_f = min(n_frames, int(ev["end"] * FPS))
            ov = sub_cache[ev["id"]]
            for fi in range(s_f, e_f):
                active_sub[fi] = ov

    enc_flags = choose_h264_encoder()
    cmd = [
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(FPS), "-i", "-",
        "-i", str(master_wav),
        *enc_flags,
        "-c:a", "aac", "-b:a", "192k", "-shortest", str(out_path),
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    a2_s = act_ranges[2]["start"]
    a3_s = act_ranges[3]["start"]
    a4_s = act_ranges[4]["start"]
    a4_e = act_ranges[4]["end"]
    a5_s = act_ranges[5]["start"]
    total_d = timeline["total_duration"]

    for fi in range(n_frames):
        t = fi / FPS
        if t < a2_s:
            frame = bg1.copy()
        elif t < a3_s:
            frame = bg2.copy()
        elif t < a4_s:
            dt = t - a3_s
            if dt < 0.25:
                # Shattered-screen flash transition into black/red alert
                frame = Image.blend(bg2, bg3, min(1.0, dt / 0.25))
                d = ImageDraw.Draw(frame)
                for k in range(8):
                    d.line([(w // 2, h // 2), ((k * 271) % w, (k * 419) % h)], fill=(255, 90, 90), width=4)
            else:
                frame = bg3.copy()
        elif t < a5_s:
            frame = bg4.copy()
            prog = (t - a4_s) / max(0.1, (a4_e - a4_s))
            c_idx = min(chart_steps - 1, max(0, int(prog * chart_steps)))
            frame.paste(chart_frames[c_idx], (chart_box[0], chart_box[1]), chart_frames[c_idx])

            # Live waveform bars
            d = ImageDraw.Draw(frame)
            wx, wy, ww, wh = wave_box
            amp = max(0.12, en_env[fi])
            n_bars = 28
            bw = max(4, ww // (n_bars * 2))
            for bi in range(n_bars):
                phase = math.sin(fi * 0.28 + bi * 0.55) * 0.5 + 0.5
                bh = int(wh * (0.15 + 0.85 * amp * phase))
                bx = wx + bi * (ww // n_bars)
                by = wy + (wh - bh) // 2
                d.rounded_rectangle([(bx, by), (bx + bw, by + bh)], radius=3, fill=(86, 200, 255))
        elif t < total_d - 1.0:
            frame = bg5.copy()
        else:
            alpha = min(1.0, (t - (total_d - 1.0)) / 1.0)
            frame = Image.blend(bg5, black_outro, alpha)

        # Compliance badge top-right
        d = ImageDraw.Draw(frame)
        btw = d.textlength(badge_text, font=f_badge)
        bx = w - int(btw) - 42
        d.rounded_rectangle([(bx - 12, 24), (w - 24, 58)], radius=8, fill=(20, 22, 28))
        d.text((bx, 29), badge_text, font=f_badge, fill=(215, 220, 230))

        sub_ov = active_sub[fi]
        if sub_ov is not None:
            frame = Image.alpha_composite(frame.convert("RGBA"), sub_ov).convert("RGB")

        proc.stdin.write(frame.tobytes())

    proc.stdin.close()
    rc = proc.wait()
    if rc != 0:
        raise RuntimeError(f"FFmpeg encode failed with code {rc}")


def generate_qa_sheet(video_path: Path, qa_path: Path, duration: float) -> None:
    interval = max(0.2, duration / 25.0)
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(video_path),
        "-vf", f"fps=1/{interval:.3f},scale=384:-1,tile=5x5",
        "-frames:v", "1", str(qa_path),
    ], check=True)


def main() -> int:
    parser = argparse.ArgumentParser(description="Render 5-act 1080p60 hot-topic documentary video.")
    parser.add_argument("topic_json", type=Path, help="Path to topic JSON file")
    parser.add_argument("--output", "-o", type=Path, required=True, help="Output MP4 path")
    parser.add_argument("--aspect", choices=["16:9", "9:16"], default=None, help="Override aspect ratio")
    args = parser.parse_args()

    topic = json.loads(args.topic_json.read_text(encoding="utf-8"))
    aspect = args.aspect or topic.get("aspect", "16:9")
    w, h = (1920, 1080) if aspect == "16:9" else (1080, 1920)

    tmp_dir = args.output.parent / ".tmp"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    tmp_dir.mkdir(parents=True, exist_ok=True)

    print("[1/4] Synthesizing audio & locking timeline...")
    timeline, master_wav = synthesize_audio_assets(topic, tmp_dir)
    timeline_out = args.output.with_suffix(".timeline.json")
    timeline_out.write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")

    print(f"[2/4] Rendering {timeline['n_frames']} frames ({timeline['total_duration']}s @ {FPS}fps, {w}x{h})...")
    render_video(topic, timeline, master_wav, args.output, w, h)

    print("[3/4] Running ffprobe & generating 5x5 QA contact sheet...")
    qa_path = args.output.parent / "qa_5x5.png"
    generate_qa_sheet(args.output, qa_path, timeline["total_duration"])
    info = ffprobe_json(args.output)
    v_stream = next(s for s in info["streams"] if s["codec_type"] == "video")
    a_stream = next(s for s in info["streams"] if s["codec_type"] == "audio")
    print(f"QA OK: {v_stream['width']}x{v_stream['height']} @ {v_stream['r_frame_rate']}, "
          f"audio={a_stream['codec_name']} {a_stream['sample_rate']}Hz, "
          f"duration={float(info['format']['duration']):.2f}s")

    print("[4/4] Cleaning .tmp/ ...")
    shutil.rmtree(tmp_dir, ignore_errors=True)
    print(f"Done: {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
