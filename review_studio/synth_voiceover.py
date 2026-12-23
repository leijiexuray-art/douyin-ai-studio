#!/usr/bin/env python3
"""Permanent reusable cloned-voiceover + pure-instrumental-BGM synthesizer.
Enforces Rule 5: ZERO tail silenceremove, >=0.60s intra-page breath, >=0.95s cross-page breath.
Usage: python3 review_studio/synth_voiceover.py <scheme_dir_name>  (e.g. scheme_N)
"""
from __future__ import annotations
import base64
import io
import json
import os
import re
import subprocess
import sys
import time
import wave
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ENV_FILE = REPO / "review_studio/.env.local"
VOICE_TOKEN = "voice_9fdiq02z6rzt"
DEFAULT_TTS_STYLE = (
    "Standard Beijing Putonghua Mandarin pronunciation (strictly remove any regional or dialectal accent, "
    "clear retroflex/nasal finals and crisp articulation), delivered in a natural, lively, expressive "
    "conversational storytelling tone (emo1_lively, matching Scheme A): preserve the speaker's authentic timbre "
    "with bright vocal energy, clear pitch inflection, emphasized punchwords on hooks and key numbers, "
    "and engaging pacing. Do NOT use regional accent and do NOT use flat documentary delivery."
)

# Rule 5 natural human breathing pauses (never rushed!)
MIN_INTRO_PAD_S = 0.45
MIN_INTRA_PAGE_GAP_S = 0.60
MIN_PAGE_TRANSITION_GAP_S = 0.95
MIN_TAIL_PAD_S = 1.50


def get_api_key() -> str:
    if ENV_FILE.exists():
        for line in ENV_FILE.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("GEMINI_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return os.environ.get("GEMINI_API_KEY", "").strip()


def pcm_or_wav_to_wav_bytes(raw: bytes, mime: str) -> bytes:
    if raw[:4] == b"RIFF":
        return raw
    rate = 24000
    m = re.search(r"rate=(\d+)", mime or "")
    if m:
        rate = int(m.group(1))
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(raw)
    return buf.getvalue()


def ffprobe_duration(path: Path) -> float:
    return float(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            text=True,
        ).strip()
    )


def synthesize_beat(api_key: str, text: str, raw_wav: Path, clean_wav: Path, work_dir: Path, preferred_model: str = "gemini-3.8-flash-tts") -> float:
    if not (raw_wav.exists() and raw_wav.stat().st_size > 10000):
        url = f"https://generativelanguage.googleapis.com/v1beta/interactions?key={api_key}"
        models_to_try = [preferred_model]
        if "gemini-3.8-flash-lite-tts" not in models_to_try:
            models_to_try.append("gemini-3.8-flash-lite-tts")

        last_err = ""
        cur_model_idx = 0
        for attempt in range(1, 6):
            cur_model = models_to_try[min(cur_model_idx, len(models_to_try) - 1)]
            payload = {
                "model": cur_model,
                "input": [{
                    "type": "user_input",
                    "content": [{
                        "type": "text",
                        "text": text,
                        "annotations": [{"type": "speech_metadata", "style": DEFAULT_TTS_STYLE}],
                    }],
                }],
                "response_format": {"type": "audio"},
                "generation_config": {"speech_config": [{"voice": VOICE_TOKEN}]},
            }
            req_f = work_dir / f"{raw_wav.stem}_req.json"
            resp_f = work_dir / f"{raw_wav.stem}_resp.json"
            req_f.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
            try:
                subprocess.run(
                    ["curl", "-sS", "--max-time", "90", "-H", "Content-Type: application/json", "-d", f"@{req_f}", "-o", str(resp_f), url],
                    check=True,
                )
                resp = json.loads(resp_f.read_text(encoding="utf-8"))
                audio_b64, mime = "", ""
                out_audio = resp.get("output_audio") or {}
                if out_audio.get("data"):
                    audio_b64 = out_audio["data"]
                    mime = out_audio.get("mime_type") or out_audio.get("mimeType") or ""
                if not audio_b64:
                    for step in resp.get("steps", []):
                        if step.get("type") == "model_output":
                            for item in step.get("content", []):
                                if item.get("type") == "audio" and item.get("data"):
                                    audio_b64 = item["data"]
                                    mime = item.get("mime_type") or item.get("mimeType") or mime
                if audio_b64:
                    raw_wav.write_bytes(pcm_or_wav_to_wav_bytes(base64.b64decode(audio_b64), mime))
                    break
                last_err = json.dumps(resp, ensure_ascii=False)[:300]
                if "too_many_requests" in last_err or "Rate limit" in last_err:
                    if cur_model_idx + 1 < len(models_to_try) and "per day" in last_err:
                        cur_model_idx += 1
                        continue
                    time.sleep(15 * attempt)
                    continue
            except Exception as exc:
                last_err = str(exc)
            time.sleep(2 * attempt)
        else:
            raise RuntimeError(f"TTS failed on {raw_wav.stem}: {last_err}")

    # Rule 5: NEVER trim the tail! Only remove pure digital silence (< -60dB) at the start + 20ms smooth tail fade.
    raw_d = ffprobe_duration(raw_wav)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(raw_wav),
            "-af", f"silenceremove=start_periods=1:start_duration=0.01:start_threshold=-60dB,afade=t=out:st={max(0.0, raw_d - 0.02):.3f}:d=0.02,aresample=48000",
            "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(clean_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    return ffprobe_duration(clean_wav)


def fmt_ts(sec: float) -> str:
    s = int(round(sec))
    return f"{s // 60:02d}:{s % 60:02d}"


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: synth_voiceover.py <scheme_dir_name>", file=sys.stderr)
        return 1
    scheme_name = sys.argv[1]
    ep_dir = REPO / "episodes" / scheme_name
    draft_json = ep_dir / "audio_timeline_draft.json"
    out_json = ep_dir / "audio_timeline_v1.json"
    out_m4a = ep_dir / "mixed_audio.m4a"
    work_dir = Path(f"/tmp/{scheme_name}_tts_work")
    work_dir.mkdir(parents=True, exist_ok=True)

    api_key = get_api_key()
    if not api_key:
        raise SystemExit("Missing GEMINI_API_KEY")

    data = json.loads(draft_json.read_text(encoding="utf-8"))
    beats = data["beats"]
    existing_tr = data.get("timing_rules") or {}
    intro_pad_s = float(existing_tr.get("intro_pad_s", MIN_INTRO_PAD_S))
    intra_gap_s = max(MIN_INTRA_PAGE_GAP_S, float(existing_tr.get("intra_page_gap_s", MIN_INTRA_PAGE_GAP_S)))
    page_gap_s = max(MIN_PAGE_TRANSITION_GAP_S, float(existing_tr.get("page_transition_gap_s", MIN_PAGE_TRANSITION_GAP_S)))
    tail_pad_s = float(existing_tr.get("tail_pad_s", MIN_TAIL_PAD_S))
    data["timing_rules"] = {
        "intro_pad_s": intro_pad_s,
        "intra_page_gap_s": intra_gap_s,
        "page_transition_gap_s": page_gap_s,
        "tail_pad_s": tail_pad_s,
    }

    beat_files = []
    cur = intro_pad_s
    prev_page = None
    prev_post_gap = 0.0
    beat_start_map = {}

    preferred_model = data.get("voice_model") or "gemini-3.8-flash-tts"
    for idx, b in enumerate(beats):
        bid = b.get("id") or b.get("beat_id") or f"B{idx+1:02d}"
        page = b.get("page", "")
        text = b.get("narration") or b.get("text")
        raw_wav = work_dir / f"{bid}_raw.wav"
        clean_wav = work_dir / f"{bid}_clean.wav"
        dur = synthesize_beat(api_key, text, raw_wav, clean_wav, work_dir, preferred_model=preferred_model)
        if idx > 0:
            default_gap = page_gap_s if page != prev_page else intra_gap_s
            cur += max(default_gap, prev_post_gap)
        start_s = round(cur, 3)
        end_s = round(cur + dur, 3)
        b["start_s"], b["end_s"], b["duration_s"] = start_s, end_s, round(dur, 3)
        beat_start_map[bid] = start_s
        beat_files.append((bid, clean_wav, start_s, dur))
        cur = end_s
        prev_page = page
        prev_post_gap = float(b.get("post_gap_s") or 0.0)

    # Rule 5 Automated Assertion: verify every single inter-beat gap >= 0.55s
    for i in range(len(beat_files) - 1):
        gap = beat_files[i + 1][2] - (beat_files[i][2] + beat_files[i][3])
        assert gap >= 0.55, f"Gap too short after {beat_files[i][0]}: {gap:.3f}s"

    total_dur = round(cur + max(tail_pad_s, prev_post_gap), 3)
    data["total_duration_s"] = total_dur
    data["version"] = "v1_real_deaccent_fulltail_natural_breath"

    for ch in data.get("chapters", []):
        sb = ch.get("start_beat")
        if sb in beat_start_map:
            s = 0.0 if sb == beats[0].get("id") else beat_start_map[sb]
            ch["start_s"] = round(s, 3)
            ch["timestamp"] = fmt_ts(s)
            ch["label"] = f"{ch['timestamp']} {ch['title']}"

    out_json.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

    # Assemble voiceover with adelay + amix (zero drift, zero tail chop)
    cmd = ["ffmpeg", "-y"]
    fc_parts, mix_inputs = [], []
    for idx, (_, p, start_s, _) in enumerate(beat_files):
        cmd += ["-i", str(p)]
        ms = int(round(start_s * 1000))
        fc_parts.append(f"[{idx}:a]adelay={ms}|{ms}[a{idx}]")
        mix_inputs.append(f"[a{idx}]")
    fc_parts.append(f"{''.join(mix_inputs)}amix=inputs={len(beat_files)}:duration=longest:normalize=0,apad=whole_dur={total_dur:.3f},atrim=0:{total_dur:.3f}[vo]")
    vo_full = work_dir / "voiceover_full.wav"
    cmd += ["-filter_complex", ";".join(fc_parts), "-map", "[vo]", "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(vo_full)]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    bgm_wav = work_dir / "pure_instrumental_bgm.wav"
    subprocess.run(
        [
            "ffmpeg", "-y", "-f", "lavfi",
            "-i", f"aevalsrc=0.28*sin(2*PI*55*t)+0.22*sin(2*PI*110*t)+0.16*sin(2*PI*164.81*t)+0.10*sin(2*PI*220*t)*(0.6+0.4*sin(2*PI*0.12*t)):s=48000:d={total_dur:.3f}",
            "-af", f"lowpass=f=420,highpass=f=40,volume=-22dB,afade=t=in:st=0:d=1.5,afade=t=out:st={max(0, total_dur-2.5):.3f}:d=2.5",
            "-ac", "2", "-ar", "48000", "-c:a", "pcm_s16le", str(bgm_wav),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )

    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(vo_full), "-i", str(bgm_wav),
            "-filter_complex",
            "[0:a]loudnorm=I=-15:TP=-1.5:LRA=9,aformat=channel_layouts=stereo,asplit=2[vo_out][vo_sc];"
            "[1:a][vo_sc]sidechaincompress=threshold=0.02:ratio=6:attack=40:release=350[bgm_duck];"
            "[vo_out][bgm_duck]amix=inputs=2:duration=first:dropout_transition=2:normalize=0,"
            "loudnorm=I=-15:TP=-1.5:LRA=10[mix]",
            "-map", "[mix]", "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-ac", "2",
            str(out_m4a),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )
    print(f"OK: {out_m4a} ({out_m4a.stat().st_size / 1024 / 1024:.2f} MiB, {total_dur:.3f}s)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
