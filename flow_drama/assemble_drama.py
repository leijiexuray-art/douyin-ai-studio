#!/usr/bin/env python3
"""Assemble Google Flow 720p 8s clips into a 1080x1920 vertical Douyin AI short drama.

Features:
- Distinct edge_tts character voices (Lin Qingyan, Gu Chenzhou, Lu Ye, Narrator)
- Clean PIL-rendered Chinese subtitles + persistent "AI生成内容" compliance badge
- Upscaled 1080x1920 @ 30fps encoding + subtle atmospheric BGM ducked under dialogue
- 5x5 QA contact sheet + ffprobe validation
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
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_BOLD = "/System/Library/Fonts/STHeiti Medium.ttc"
SAMPLE_RATE = 44100
W, H = 1080, 1920
FPS = 30

VOICE_MAP = {
    "narrator": ("zh-CN-YunxiNeural", "+8%"),
    "lin_qingyan": ("zh-CN-XiaoxiaoNeural", "+6%"),
    "gu_chenzhou": ("zh-CN-YunjianNeural", "+4%"),
    "lu_ye": ("zh-CN-YunyangNeural", "+8%"),
}


def load_font(size: int) -> ImageFont.FreeTypeFont:
    if os.path.exists(FONT_BOLD):
        return ImageFont.truetype(FONT_BOLD, size=size)
    return ImageFont.load_default()


def ffprobe_json(path: Path) -> dict:
    out = subprocess.check_output(
        ["ffprobe", "-v", "quiet", "-print_format", "json", "-show_format", "-show_streams", str(path)],
        text=True,
    )
    return json.loads(out)


async def synth_all(jobs: list[tuple[str, str, str, Path]]) -> None:
    for text, voice, rate, out in jobs:
        await edge_tts.Communicate(text, voice, rate=rate).save(str(out))


def make_overlay_png(line: str, speaker: str, out_png: Path, is_first_clip: bool) -> None:
    """Create transparent 1080x1920 PNG with AI disclosure badge and wrapped Chinese subtitle."""
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Persistent compliance AI badge top-right
    f_badge = load_font(26)
    badge = "AI生成内容 · 剧情纯属虚构" if is_first_clip else "AI生成内容"
    btw = draw.textlength(badge, font=f_badge)
    bx = W - int(btw) - 48
    draw.rounded_rectangle([(bx - 16, 48), (W - 28, 96)], radius=10, fill=(12, 14, 18, 195))
    draw.text((bx, 56), badge, font=f_badge, fill=(235, 240, 248, 255))

    # Wrapped Chinese subtitle near bottom (above Douyin bottom UI safe zone)
    speaker_labels = {
        "lin_qingyan": "林清晏",
        "gu_chenzhou": "顾沉舟",
        "lu_ye": "陆野",
        "narrator": "",
    }
    prefix = f"【{speaker_labels[speaker]}】" if speaker_labels.get(speaker) else ""
    full_text = f"{prefix}{line}"
    f_sub = load_font(38)
    max_w = W - 120
    lines = []
    cur = ""
    for ch in full_text:
        if draw.textlength(cur + ch, font=f_sub) <= max_w or not cur:
            cur += ch
        else:
            lines.append(cur)
            cur = ch
    if cur:
        lines.append(cur)

    lh = 50
    box_h = len(lines) * lh + 32
    y_start = H - 360 - box_h
    draw.rounded_rectangle([(48, y_start), (W - 48, y_start + box_h)], radius=16, fill=(10, 12, 16, 185))
    y = y_start + 16
    for ln in lines:
        lw = draw.textlength(ln, font=f_sub)
        draw.text(((W - lw) / 2, y), ln, font=f_sub, fill=(255, 255, 255, 255))
        y += lh

    img.save(out_png)


def choose_encoder() -> list[str]:
    encoders = subprocess.check_output(["ffmpeg", "-hide_banner", "-encoders"], text=True)
    if "h264_videotoolbox" in encoders:
        return ["-c:v", "h264_videotoolbox", "-b:v", "6M", "-pix_fmt", "yuv420p"]
    return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p"]


def synthesize_pad_bgm(duration: float, voice_pcm: np.ndarray, out_wav: Path) -> None:
    """Create warm/suspenseful piano-pad style chord progression ducked under dialogue."""
    n = len(voice_pcm)
    t = np.arange(n, dtype=np.float32) / SAMPLE_RATE
    # Am - F - C - G emotional suspense progression (4s per chord)
    chords = [
        [220.0, 261.63, 329.63],
        [174.61, 220.0, 261.63],
        [196.0, 261.63, 329.63],
        [196.0, 246.94, 293.66],
    ]
    bgm = np.zeros(n, dtype=np.float32)
    chord_len = int(4.0 * SAMPLE_RATE)
    for start in range(0, n, chord_len):
        end = min(n, start + chord_len)
        lt = np.arange(end - start, dtype=np.float32) / SAMPLE_RATE
        env = np.minimum(1.0, lt / 0.25) * np.exp(-lt * 0.45)
        freqs = chords[(start // chord_len) % len(chords)]
        seg = sum(0.055 * np.sin(2 * np.pi * f * lt) for f in freqs) * env
        bgm[start:end] += seg.astype(np.float32)

    voice_env = np.convolve(np.abs(voice_pcm), np.ones(2048, dtype=np.float32) / 2048.0, mode="same")
    duck = np.clip(1.0 - voice_env * 2.5, 0.30, 1.0)
    mixed = np.clip(voice_pcm * 0.94 + bgm * duck, -0.98, 0.98)
    fade = min(n, SAMPLE_RATE)
    mixed[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)

    pcm16 = (mixed * 32767.0).astype(np.int16)
    with wave.open(str(out_wav), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(pcm16.tobytes())


def main() -> int:
    parser = argparse.ArgumentParser(description="Assemble Flow clips into 1080x1920 vertical drama.")
    parser.add_argument("--storyboard", type=Path, default=Path("/Users/trunk/Documents/douyin/flow_drama/episode01_storyboard.json"))
    parser.add_argument("--clips-dir", type=Path, default=Path("/Users/trunk/Documents/douyin/flow_drama/clips"))
    parser.add_argument("--output", type=Path, default=Path("/Users/trunk/Documents/douyin/flow_drama/output/episode01_final.mp4"))
    args = parser.parse_args()

    sb = json.loads(args.storyboard.read_text(encoding="utf-8"))
    clips_meta = sb["clips"]
    available = []
    for c in clips_meta:
        p = args.clips_dir / f"clip_{c['id']:02d}.mp4"
        if p.exists():
            available.append((c, p))
    if not available:
        print(f"ERROR: No clip_XX.mp4 files found in {args.clips_dir}", file=sys.stderr)
        return 1

    print(f"Found {len(available)}/{len(clips_meta)} clips in {args.clips_dir}")
    tmp_dir = args.output.parent / ".tmp_drama"
    if tmp_dir.exists():
        shutil.rmtree(tmp_dir)
    (tmp_dir / "tts").mkdir(parents=True, exist_ok=True)
    (tmp_dir / "seg").mkdir(parents=True, exist_ok=True)
    (tmp_dir / "ov").mkdir(parents=True, exist_ok=True)

    # 1. Synthesize TTS for available clips
    jobs = []
    tts_paths = {}
    for c, _ in available:
        voice, rate = VOICE_MAP.get(c["speaker"], VOICE_MAP["narrator"])
        out_mp3 = tmp_dir / "tts" / f"line_{c['id']:02d}.mp3"
        jobs.append((c["line"], voice, rate, out_mp3))
        tts_paths[c["id"]] = out_mp3
    asyncio.run(synth_all(jobs))

    enc_flags = choose_encoder()
    seg_files = []
    voice_chunks = []

    # 2. Render per-clip 1080x1920 video segments (matching max(clip_dur, tts_dur + 0.5))
    for idx, (c, clip_path) in enumerate(available):
        cid = c["id"]
        v_info = ffprobe_json(clip_path)
        v_dur = float(v_info["format"]["duration"])
        a_info = ffprobe_json(tts_paths[cid])
        a_dur = float(a_info["format"]["duration"])

        target_dur = max(v_dur, a_dur + 0.55)
        ov_png = tmp_dir / "ov" / f"ov_{cid:02d}.png"
        make_overlay_png(c["line"], c["speaker"], ov_png, is_first_clip=(idx == 0))

        seg_mp4 = tmp_dir / "seg" / f"seg_{cid:02d}.mp4"
        pts_factor = target_dur / max(0.1, v_dur)
        vf = (
            f"[0:v]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},"
            f"setpts={pts_factor:.5f}*PTS,fps={FPS}[bg];"
            f"[bg][1:v]overlay=0:0:format=auto[out]"
        )
        subprocess.run([
            "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
            "-i", str(clip_path), "-i", str(ov_png),
            "-filter_complex", vf, "-map", "[out]", "-an",
            "-t", f"{target_dur:.3f}", *enc_flags, str(seg_mp4),
        ], check=True)
        seg_files.append(seg_mp4)

        # Decode TTS into padded float32 slice of exact target_dur
        raw_a = subprocess.check_output([
            "ffmpeg", "-v", "quiet", "-i", str(tts_paths[cid]),
            "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-",
        ])
        a_samples = np.frombuffer(raw_a, dtype=np.int16).astype(np.float32) / 32768.0
        n_seg = int(round(target_dur * SAMPLE_RATE))
        buf = np.zeros(n_seg, dtype=np.float32)
        offset = int(0.25 * SAMPLE_RATE)
        end_i = min(n_seg, offset + len(a_samples))
        buf[offset:end_i] = a_samples[: end_i - offset]
        voice_chunks.append(buf)

    # 3. Concatenate video segments & mix master audio
    concat_txt = tmp_dir / "concat.txt"
    concat_txt.write_text("\n".join(f"file '{p}'" for p in seg_files), encoding="utf-8")
    raw_concat = tmp_dir / "video_only.mp4"
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-f", "concat", "-safe", "0", "-i", str(concat_txt), "-c", "copy", str(raw_concat),
    ], check=True)

    full_voice = np.concatenate(voice_chunks)
    total_dur = len(full_voice) / SAMPLE_RATE
    master_wav = tmp_dir / "master_drama.wav"
    synthesize_pad_bgm(total_dur, full_voice, master_wav)

    args.output.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(raw_concat), "-i", str(master_wav),
        "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(args.output),
    ], check=True)

    qa_path = args.output.parent / "qa_5x5.png"
    interval = max(0.2, total_dur / 25.0)
    subprocess.run([
        "ffmpeg", "-y", "-hide_banner", "-loglevel", "error",
        "-i", str(args.output),
        "-vf", f"fps=1/{interval:.3f},scale=270:-1,tile=5x5",
        "-frames:v", "1", str(qa_path),
    ], check=True)

    out_info = ffprobe_json(args.output)
    vs = next(s for s in out_info["streams"] if s["codec_type"] == "video")
    aus = next(s for s in out_info["streams"] if s["codec_type"] == "audio")
    print(f"Drama QA OK: {vs['width']}x{vs['height']} @ {vs['r_frame_rate']}, "
          f"audio={aus['codec_name']} {aus['sample_rate']}Hz, "
          f"duration={float(out_info['format']['duration']):.2f}s")
    shutil.rmtree(tmp_dir, ignore_errors=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
