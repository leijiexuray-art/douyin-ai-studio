#!/usr/bin/env python3
"""Generate neural TTS audio + tailored procedural BGM + synced timelines for schemes A-E."""
from __future__ import annotations

import asyncio
import json
import math
import shutil
import subprocess
import sys
import wave
from pathlib import Path

import edge_tts
import numpy as np

BASE_DIR = Path(__file__).resolve().parent
DATA_PATH = BASE_DIR / "schemes_data.json"
AUDIO_DIR = BASE_DIR / "static" / "audio"
SAMPLE_RATE = 44100


def get_duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
        text=True,
    )
    return float(out.strip())


async def synth_jobs(jobs: list[tuple[str, str, str, Path]]) -> None:
    for text, voice, rate, out in jobs:
        await edge_tts.Communicate(text, voice, rate=rate).save(str(out))


def make_bgm(scheme_id: str, n_samples: int) -> np.ndarray:
    t = np.arange(n_samples, dtype=np.float32) / SAMPLE_RATE
    bgm = np.zeros(n_samples, dtype=np.float32)

    if scheme_id == "A":
        # Tight financial terminal sub-bass + 120bpm subtle pulse
        bgm += 0.07 * np.sin(2 * np.pi * 55.0 * t)
        for bt in np.arange(0.5, n_samples / SAMPLE_RATE - 0.5, 0.5):
            i = int(bt * SAMPLE_RATE)
            dur = min(n_samples - i, int(0.16 * SAMPLE_RATE))
            lt = np.arange(dur, dtype=np.float32) / SAMPLE_RATE
            bgm[i:i + dur] += 0.16 * np.sin(2 * np.pi * (88 * np.exp(-lt * 16) + 42) * lt) * np.exp(-lt * 15)
    elif scheme_id == "B":
        # Warm cinema chord drone
        for f in (130.81, 196.0, 246.94):
            bgm += 0.045 * np.sin(2 * np.pi * f * t) * (0.85 + 0.15 * np.sin(2 * np.pi * 0.2 * t))
    elif scheme_id == "C":
        # Crisp editorial percussive tick every 0.4s
        bgm += 0.045 * np.sin(2 * np.pi * 65.4 * t)
        for idx, bt in enumerate(np.arange(0.4, n_samples / SAMPLE_RATE - 0.4, 0.4)):
            i = int(bt * SAMPLE_RATE)
            dur = min(n_samples - i, int(0.08 * SAMPLE_RATE))
            lt = np.arange(dur, dtype=np.float32) / SAMPLE_RATE
            freq = 620.0 if idx % 2 == 0 else 440.0
            bgm[i:i + dur] += 0.08 * np.sin(2 * np.pi * freq * lt) * np.exp(-lt * 32)
    elif scheme_id == "D":
        # Clean sci-fi arpeggio pulse
        notes = [220.0, 277.18, 329.63, 440.0]
        step = 0.25
        for idx, bt in enumerate(np.arange(0.25, n_samples / SAMPLE_RATE - 0.5, step)):
            i = int(bt * SAMPLE_RATE)
            dur = min(n_samples - i, int(0.22 * SAMPLE_RATE))
            lt = np.arange(dur, dtype=np.float32) / SAMPLE_RATE
            f = notes[idx % len(notes)]
            bgm[i:i + dur] += 0.06 * np.sin(2 * np.pi * f * lt) * np.exp(-lt * 10)
    else:
        # Minimalist warm marimba-like plucks
        notes = [261.63, 329.63, 392.0, 493.88, 392.0, 329.63]
        for idx, bt in enumerate(np.arange(0.35, n_samples / SAMPLE_RATE - 0.5, 0.45)):
            i = int(bt * SAMPLE_RATE)
            dur = min(n_samples - i, int(0.35 * SAMPLE_RATE))
            lt = np.arange(dur, dtype=np.float32) / SAMPLE_RATE
            f = notes[idx % len(notes)]
            bgm[i:i + dur] += 0.075 * np.sin(2 * np.pi * f * lt) * np.exp(-lt * 9)

    return bgm


def build_all() -> None:
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    AUDIO_DIR.mkdir(parents=True, exist_ok=True)
    tmp = AUDIO_DIR / ".tmp_tts"
    if tmp.exists():
        shutil.rmtree(tmp)
    tmp.mkdir(parents=True)

    voice_map = {
        "A": ("zh-CN-YunxiNeural", "+8%"),
        "B": ("zh-CN-YunjianNeural", "+5%"),
        "C": ("zh-CN-YunyangNeural", "+8%"),
        "D": ("zh-CN-YunxiNeural", "+9%"),
        "E": ("zh-CN-XiaoxiaoNeural", "+6%"),
    }

    jobs = []
    for s in data["schemes"]:
        sid = s["id"]
        voice, rate = voice_map[sid]
        for idx, line in enumerate(s["lines"]):
            jobs.append((line["text"], voice, rate, tmp / f"{sid}_{idx:02d}.mp3"))

    print(f"Synthesizing {len(jobs)} TTS clips via edge_tts...")
    asyncio.run(synth_jobs(jobs))

    timelines = {}
    for s in data["schemes"]:
        sid = s["id"]
        cursor = 0.45
        events = []
        for idx, line in enumerate(s["lines"]):
            mp3 = tmp / f"{sid}_{idx:02d}.mp3"
            dur = get_duration(mp3)
            events.append({
                "index": idx,
                "scene": line["scene"],
                "text": line["text"],
                "label": line["label"],
                "start": round(cursor, 3),
                "end": round(cursor + dur, 3),
                "mp3": str(mp3),
            })
            cursor += dur + 0.28

        total_dur = round(cursor + 1.6, 3)
        n_samples = int(math.ceil(total_dur * SAMPLE_RATE))
        voice_buf = np.zeros(n_samples, dtype=np.float32)

        for ev in events:
            raw = subprocess.check_output([
                "ffmpeg", "-v", "quiet", "-i", ev["mp3"],
                "-f", "s16le", "-ac", "1", "-ar", str(SAMPLE_RATE), "-"
            ])
            samples = np.frombuffer(raw, dtype=np.int16).astype(np.float32) / 32768.0
            s_i = int(ev["start"] * SAMPLE_RATE)
            e_i = min(n_samples, s_i + len(samples))
            voice_buf[s_i:e_i] += samples[: e_i - s_i]
            del ev["mp3"]

        bgm = make_bgm(sid, n_samples)
        env = np.convolve(np.abs(voice_buf), np.ones(2048, dtype=np.float32) / 2048.0, mode="same")
        duck = np.clip(1.0 - env * 2.4, 0.32, 1.0)
        mixed = np.clip(voice_buf * 0.94 + bgm * duck, -0.98, 0.98)
        fade = min(n_samples, SAMPLE_RATE)
        mixed[-fade:] *= np.linspace(1.0, 0.0, fade, dtype=np.float32)

        wav_path = tmp / f"scheme_{sid}.wav"
        with wave.open(str(wav_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes((mixed * 32767.0).astype(np.int16).tobytes())

        out_mp3 = AUDIO_DIR / f"scheme_{sid}.mp3"
        subprocess.run([
            "ffmpeg", "-y", "-v", "error", "-i", str(wav_path),
            "-c:a", "libmp3lame", "-b:a", "192k", str(out_mp3),
        ], check=True)

        timelines[sid] = {
            "duration": total_dur,
            "audio_url": f"/audio/scheme_{sid}.mp3",
            "events": events,
        }
        print(f"Built Scheme {sid}: {total_dur:.2f}s -> {out_mp3.name}")

    (AUDIO_DIR / "timelines.json").write_text(json.dumps(timelines, ensure_ascii=False, indent=2), encoding="utf-8")
    shutil.rmtree(tmp, ignore_errors=True)
    print("All 5 scheme audios + timelines.json built successfully.")


if __name__ == "__main__":
    build_all()
