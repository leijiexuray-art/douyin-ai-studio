#!/usr/bin/env python3
"""Local HTTP server for the GitHub-MCP-Synced 5-Scheme Douyin Review & Voice Studio."""
from __future__ import annotations

import base64
import io
import json
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
import wave
from datetime import datetime
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlparse

if __package__:
    from .build_cloudflare_dist import review_drafts
else:
    from build_cloudflare_dist import review_drafts

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
STATIC_DIR = BASE_DIR / "static"
VIDEOS_DIR = REPO_ROOT / "gemini_outputs"
EPISODES_DIR = REPO_ROOT / "episodes"
USER_DOWNLOADS_DIR = Path.home() / "Downloads"
VOICE_DIR = BASE_DIR / "voice_profile"
SCHEMES_PATH = BASE_DIR / "schemes_data.json"
FEEDBACK_PATH = BASE_DIR / "feedback.json"
JOBS_PATH = BASE_DIR / "revision_jobs.json"
RULES_PATH = REPO_ROOT / "VIDEO_PRODUCTION_RULES.md"
ENV_LOCAL_PATH = BASE_DIR / ".env.local"
CLONE_META_PATH = VOICE_DIR / "google_voice_clone.json"
MANDARIN_CONSENT_PHRASE = "I am the owner of this voice and I consent to Google using this voice to create a synthetic voice model."
DEFAULT_TTS_TEST_TEXT = "大家好，我是老雷。现在你听到的，就是通过谷歌 Gemini 声音模型复刻并去除方言口音、做过标准普通话润色后的真实声音。全球最赚钱的科技巨头，今年却在资本市场排队借钱。"
DEFAULT_TTS_STYLE = (
    "Standard Beijing Putonghua Mandarin pronunciation (strictly remove any regional or dialectal accent, "
    "clear retroflex/nasal finals and crisp articulation), delivered in a natural, lively, expressive "
    "conversational storytelling tone (emo1_lively, matching Scheme A): preserve the speaker's authentic timbre "
    "with bright vocal energy, clear pitch inflection, emphasized punchwords on hooks and key numbers, "
    "and engaging pacing. Do NOT use regional accent and do NOT use flat documentary delivery."
)


def read_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def write_json(path: Path, payload: dict) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def send_macos_notification(title: str, subtitle: str, message: str) -> None:
    """Fire an immediate macOS desktop banner notification with Glass sound."""
    script = (
        f"display notification {json.dumps(message, ensure_ascii=False)} "
        f"with title {json.dumps(title, ensure_ascii=False)} "
        f"subtitle {json.dumps(subtitle, ensure_ascii=False)} "
        f'sound name "Glass"'
    )
    subprocess.run(["osascript", "-e", script], check=False, capture_output=True)


def run_git(args: list[str]) -> tuple[int, str]:
    proc = subprocess.run(
        ["git", "-C", str(REPO_ROOT), *args],
        capture_output=True,
        text=True,
    )
    out = (proc.stdout + ("\n" + proc.stderr if proc.stderr else "")).strip()
    return proc.returncode, out


def get_git_status() -> dict:
    if not (REPO_ROOT / ".git").exists():
        return {"initialized": False, "branch": "", "remote_url": "", "dirty_count": 0, "commits": []}

    _, branch = run_git(["rev-parse", "--abbrev-ref", "HEAD"])
    rc_rem, remote_url = run_git(["remote", "get-url", "origin"])
    if rc_rem != 0:
        remote_url = ""
    _, porcelain = run_git(["status", "--porcelain"])
    dirty_count = len([ln for ln in porcelain.splitlines() if ln.strip()])

    rc_log, log_out = run_git([
        "log", "-n", "12", "--pretty=format:%H%x09%h%x09%ad%x09%s", "--date=format:%m-%d %H:%M"
    ])
    commits = []
    if rc_log == 0 and log_out:
        for ln in log_out.splitlines():
            parts = ln.split("\t", 3)
            if len(parts) == 4:
                commits.append({
                    "hash": parts[0],
                    "short_hash": parts[1],
                    "date": parts[2],
                    "subject": parts[3],
                })
    return {
        "initialized": True,
        "branch": branch or "main",
        "remote_url": remote_url,
        "dirty_count": dirty_count,
        "commits": commits,
    }


def get_gemini_api_key() -> str:
    env_key = (os.environ.get("GEMINI_API_KEY") or "").strip()
    if env_key:
        return env_key
    if ENV_LOCAL_PATH.exists():
        for line in ENV_LOCAL_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line.startswith("GEMINI_API_KEY="):
                return line.split("=", 1)[1].strip().strip('"').strip("'")
    return ""


def _post_google_json(url: str, payload: dict) -> dict:
    raw = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=raw,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            return json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        detail = exc.read().decode("utf-8", errors="replace")
        try:
            err_msg = json.loads(detail).get("error", {}).get("message", detail)
        except Exception:
            err_msg = detail
        raise RuntimeError(f"HTTP {exc.code}: {err_msg}") from exc


def pcm_or_wav_to_wav_bytes(raw_bytes: bytes, mime_type: str) -> bytes:
    if raw_bytes[:4] == b"RIFF":
        return raw_bytes
    m = re.search(r"rate=(\d+)", mime_type or "")
    rate = int(m.group(1)) if m else 24000
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(raw_bytes)
    return buf.getvalue()


def _extract_voice_token(resp: dict) -> str:
    voice_obj = resp.get("voice") if isinstance(resp.get("voice"), dict) else resp
    for container in (resp, voice_obj):
        for k in ("id", "key", "voiceKey", "voice_key", "name"):
            val = (container.get(k) or "").strip()
            if val:
                if k == "name" and val.startswith("voices/"):
                    return val.split("/", 1)[1]
                return val
    return ""


def create_google_replicated_voice(source_wav: Path, consent_wav: Path) -> dict:
    key = get_gemini_api_key()
    if not key:
        raise RuntimeError("未找到 GEMINI_API_KEY，请检查 review_studio/.env.local")
    src_b64 = base64.b64encode(source_wav.read_bytes()).decode("ascii")
    con_b64 = base64.b64encode(consent_wav.read_bytes()).decode("ascii")
    url = f"https://generativelanguage.googleapis.com/v1beta/voices?key={key}"

    last_err = ""
    for store_flag in (True, False):
        voice_payload = {
            "model": "gemini-3.8-flash-tts",
            "type": "replicated",
            "replicated": {
                "source_audio": {"mime_type": "audio/wav", "data": src_b64},
                "consent_audio": {"mime_type": "audio/wav", "data": con_b64},
            },
        }
        if store_flag:
            voice_payload["display_name"] = "LaoLei Mandarin Voice"
        payload = {
            "store": store_flag,
            "voice": voice_payload,
        }
        try:
            resp = _post_google_json(url, payload)
            token = _extract_voice_token(resp)
            if not token:
                raise RuntimeError(f"谷歌接口未返回 voice_token: {json.dumps(resp, ensure_ascii=False)[:300]}")
            meta = {
                "voice_token": token,
                "mode": "stateful" if store_flag else "stateless",
                "display_name": "LaoLei Mandarin Voice",
                "updated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "last_error": "",
            }
            VOICE_DIR.mkdir(parents=True, exist_ok=True)
            write_json(CLONE_META_PATH, meta)
            return meta
        except Exception as exc:
            last_err = str(exc)
            if store_flag and any(w in last_err.lower() for w in ("store", "billing", "permission", "403", "400")):
                continue
            break

    meta = read_json(CLONE_META_PATH, {})
    meta["last_error"] = last_err
    meta["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    VOICE_DIR.mkdir(parents=True, exist_ok=True)
    write_json(CLONE_META_PATH, meta)
    raise RuntimeError(last_err)


def synthesize_google_tts(text: str, voice_token: str, out_wav: Path, style: str = DEFAULT_TTS_STYLE) -> None:
    key = get_gemini_api_key()
    if not key:
        raise RuntimeError("未找到 GEMINI_API_KEY")

    # Primary: /v1beta/interactions supports speech_metadata.style for Putonghua de-accent & delivery steering
    inter_url = f"https://generativelanguage.googleapis.com/v1beta/interactions?key={key}"
    content_item: dict = {"type": "text", "text": text}
    if style.strip():
        content_item["annotations"] = [{"type": "speech_metadata", "style": style.strip()}]
    inter_payload = {
        "model": "gemini-3.8-flash-tts",
        "input": [{
            "type": "user_input",
            "content": [content_item],
        }],
        "response_format": {"type": "audio"},
        "generation_config": {
            "speech_config": [{"voice": voice_token}],
        },
    }
    try:
        resp = _post_google_json(inter_url, inter_payload)
        out_audio = resp.get("output_audio") or {}
        audio_b64 = out_audio.get("data") or ""
        mime = out_audio.get("mime_type") or out_audio.get("mimeType") or ""
        if not audio_b64:
            for step in resp.get("steps", []):
                if step.get("type") == "model_output":
                    for item in step.get("content", []):
                        if item.get("type") == "audio" and item.get("data"):
                            audio_b64 = item["data"]
                            mime = item.get("mime_type") or item.get("mimeType") or mime
        if audio_b64:
            out_wav.write_bytes(pcm_or_wav_to_wav_bytes(base64.b64decode(audio_b64), mime))
            return
    except Exception:
        pass

    # Fallback: generateContent endpoint
    gc_url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-3.8-flash-tts:generateContent?key={key}"
    gc_payload = {
        "contents": [{"parts": [{"text": text}]}],
        "generationConfig": {
            "responseModalities": ["AUDIO"],
            "speechConfig": {
                "voiceConfig": {
                    "voice": voice_token,
                }
            },
        },
    }
    resp = _post_google_json(gc_url, gc_payload)
    parts = resp.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    inline = next((p["inlineData"] for p in parts if "inlineData" in p), None)
    if not inline or not inline.get("data"):
        raise RuntimeError(f"TTS 响应缺少音频数据: {json.dumps(resp, ensure_ascii=False)[:300]}")
    wav_bytes = pcm_or_wav_to_wav_bytes(base64.b64decode(inline["data"]), inline.get("mimeType", ""))
    out_wav.write_bytes(wav_bytes)


def get_voice_profile() -> dict:
    clean_wav = VOICE_DIR / "my_voice_clean.wav"
    consent_wav = VOICE_DIR / "consent_clean.wav"
    sample_wav = VOICE_DIR / "clone_sample_test.wav"
    clone_meta = read_json(CLONE_META_PATH, {})
    recorded = clean_wav.is_file()
    dur = 0.0
    if recorded:
        try:
            dur = float(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "csv=p=0", str(clean_wav),
            ], text=True).strip())
        except Exception:
            dur = 0.0
    return {
        "recorded": recorded,
        "duration_sec": round(dur, 2),
        "url": f"/voice/my_voice_clean.wav?v={int(clean_wav.stat().st_mtime)}" if recorded else None,
        "api_key_configured": bool(get_gemini_api_key()),
        "consent_phrase": MANDARIN_CONSENT_PHRASE,
        "consent_recorded": consent_wav.is_file(),
        "consent_url": f"/voice/consent_clean.wav?v={int(consent_wav.stat().st_mtime)}" if consent_wav.is_file() else None,
        "clone_ready": bool(clone_meta.get("voice_token")),
        "clone_mode": clone_meta.get("mode", ""),
        "clone_error": clone_meta.get("last_error", ""),
        "default_style": DEFAULT_TTS_STYLE,
        "sample_tts_url": f"/voice/clone_sample_test.wav?v={int(sample_wav.stat().st_mtime)}" if sample_wav.is_file() else None,
    }


def refresh_scheme_discovery() -> dict:
    """Auto-discover episode MP4s, render.py scripts, and qa_5x5.png under episodes/."""
    data = read_json(SCHEMES_PATH, {"schemes": []})
    changed = False
    for s in data["schemes"]:
        sid = s["id"]
        ep_dir = EPISODES_DIR / f"scheme_{sid}"
        ep_mp4 = ep_dir / "output.mp4"
        legacy_fname = s.get("expected_filename")
        legacy_mp4 = VIDEOS_DIR / legacy_fname if legacy_fname else None

        if ep_mp4.is_file():
            url = f"/episodes/scheme_{sid}/output.mp4?v={int(ep_mp4.stat().st_mtime)}"
            if s.get("video_url") != url:
                s["video_url"] = url
                changed = True
            s["has_render_py"] = (ep_dir / "render.py").is_file()
            s["has_qa_png"] = (ep_dir / "qa_5x5.png").is_file()
        elif legacy_mp4 and legacy_mp4.is_file():
            ep_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(legacy_mp4, ep_mp4)
            s["video_url"] = f"/episodes/scheme_{sid}/output.mp4?v={int(ep_mp4.stat().st_mtime)}"
            s["has_render_py"] = (ep_dir / "render.py").is_file()
            s["has_qa_png"] = (ep_dir / "qa_5x5.png").is_file()
            changed = True
        else:
            s["has_render_py"] = (ep_dir / "render.py").is_file()
            s["has_qa_png"] = (ep_dir / "qa_5x5.png").is_file()
    if changed:
        SCHEMES_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def auto_commit_review_files(message: str) -> tuple[bool, str]:
    if not (REPO_ROOT / ".git").exists():
        return False, "git not initialized"
    candidates = [
        "review_studio/schemes_data.json",
        "review_studio/feedback.json",
        "review_studio/revision_jobs.json",
        "VIDEO_PRODUCTION_RULES.md",
    ]
    existing = [rel for rel in candidates if (REPO_ROOT / rel).exists()]
    if existing:
        run_git(["add", *existing])
    _, diff_stat = run_git(["diff", "--cached", "--name-only"])
    if not diff_stat.strip():
        return True, "no review changes to commit"
    rc, out = run_git(["commit", "-m", message])
    return rc == 0, out


class ReviewHandler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args) -> None:
        pass

    def _send_cors_headers(self) -> None:
        origin = self.headers.get("Origin") or "*"
        self.send_header("Access-Control-Allow-Origin", origin)
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.send_header("Access-Control-Allow-Private-Network", "true")
        self.send_header("Vary", "Origin")

    def do_OPTIONS(self) -> None:
        self.send_response(HTTPStatus.NO_CONTENT)
        self._send_cors_headers()
        self.end_headers()

    def _send_json(self, code: int, payload: dict) -> None:
        raw = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(code)
        self._send_cors_headers()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(raw)

    def _read_body(self) -> dict:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def _serve_file_with_range(self, target: Path, default_type: str = "application/octet-stream") -> None:
        size = target.stat().st_size
        ctype, _ = mimetypes.guess_type(str(target))
        ctype = ctype or default_type
        range_hdr = self.headers.get("Range")

        if range_hdr:
            m = re.match(r"bytes=(\d+)-(\d*)", range_hdr)
            if m:
                start = int(m.group(1))
                end = int(m.group(2)) if m.group(2) else size - 1
                end = min(end, size - 1)
                if start >= size or start > end:
                    self.send_response(HTTPStatus.REQUESTED_RANGE_NOT_SATISFIABLE)
                    self.send_header("Content-Range", f"bytes */{size}")
                    self.end_headers()
                    return
                length = end - start + 1
                self.send_response(HTTPStatus.PARTIAL_CONTENT)
                self._send_cors_headers()
                self.send_header("Content-Type", ctype)
                self.send_header("Content-Range", f"bytes {start}-{end}/{size}")
                self.send_header("Content-Length", str(length))
                self.send_header("Accept-Ranges", "bytes")
                self.end_headers()
                with target.open("rb") as f:
                    f.seek(start)
                    remaining = length
                    while remaining > 0:
                        chunk = f.read(min(65536, remaining))
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        remaining -= len(chunk)
                return

        self.send_response(HTTPStatus.OK)
        self._send_cors_headers()
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(size))
        self.send_header("Accept-Ranges", "bytes")
        self.end_headers()
        with target.open("rb") as f:
            while True:
                chunk = f.read(65536)
                if not chunk:
                    break
                self.wfile.write(chunk)

    def do_GET(self) -> None:
        parsed = urlparse(self.path)
        path = unquote(parsed.path)

        if path == "/api/state":
            schemes = refresh_scheme_discovery()
            feedback = read_json(FEEDBACK_PATH, {})
            jobs = read_json(JOBS_PATH, {"batch_status": "idle", "schemes": {}})
            rules_md = RULES_PATH.read_text(encoding="utf-8") if RULES_PATH.exists() else ""
            self._send_json(HTTPStatus.OK, {
                "schemes": review_drafts() + schemes["schemes"],
                "feedback": feedback,
                "jobs": jobs,
                "rules_markdown": rules_md,
                "voice_profile": get_voice_profile(),
                "git": get_git_status(),
            })
            return

        if path == "/api/jobs":
            self._send_json(HTTPStatus.OK, read_json(JOBS_PATH, {"batch_status": "idle", "schemes": {}}))
            return

        if path == "/api/git/status":
            self._send_json(HTTPStatus.OK, get_git_status())
            return

        if path.startswith("/episodes/"):
            rel = path[len("/episodes/"):]
            target = (EPISODES_DIR / rel).resolve()
            if not str(target).startswith(str(EPISODES_DIR.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "Episode asset not found")
                return
            self._serve_file_with_range(target, mimetypes.guess_type(target.name)[0] or "application/octet-stream")
            return

        if path.startswith("/videos/"):
            rel = path[len("/videos/"):]
            target = (VIDEOS_DIR / rel).resolve()
            if not str(target).startswith(str(VIDEOS_DIR.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "Video not found")
                return
            self._serve_file_with_range(target, "video/mp4")
            return

        if path.startswith("/voice/"):
            rel = path[len("/voice/"):]
            target = (VOICE_DIR / rel).resolve()
            if not str(target).startswith(str(VOICE_DIR.resolve())) or not target.is_file():
                self.send_error(HTTPStatus.NOT_FOUND, "Voice file not found")
                return
            self._serve_file_with_range(target, "audio/wav")
            return

        rel = "index.html" if path in ("/", "") else path.lstrip("/")
        target = (STATIC_DIR / rel).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self.send_error(HTTPStatus.NOT_FOUND, "Not Found")
            return
        self._serve_file_with_range(target)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)
        body = self._read_body()

        if parsed.path == "/api/feedback":
            sid = body.get("scheme_id")
            text = (body.get("text") or "").strip()
            timecode = body.get("timecode", "00:00")
            if not sid or not text:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "scheme_id and text required"})
                return
            fb = read_json(FEEDBACK_PATH, {})
            entry = {
                "id": f"{sid}_{int(datetime.now().timestamp()*1000)}",
                "timecode": timecode,
                "text": text,
                "created_at": datetime.now().strftime("%H:%M:%S"),
                "status": "pending",
            }
            fb.setdefault(sid, []).insert(0, entry)
            write_json(FEEDBACK_PATH, fb)

            if body.get("add_to_global_rules") and RULES_PATH.exists():
                cur_rules = RULES_PATH.read_text(encoding="utf-8").rstrip()
                stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
                cur_rules += f"\n- **[{stamp} · 方案 {sid} 追加规范]** {text}\n"
                RULES_PATH.write_text(cur_rules, encoding="utf-8")

            data = read_json(SCHEMES_PATH, {"schemes": []})
            for s in data["schemes"]:
                if s["id"] == sid:
                    s["douyin_meta"]["status"] = "needs_revision"
            write_json(SCHEMES_PATH, data)
            auto_commit_review_files(f"chore(review): add feedback for scheme {sid} at {timecode}")

            jobs = read_json(JOBS_PATH, {"batch_status": "idle", "summary": "", "schemes": {}})
            jobs["batch_status"] = "running"
            jobs["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            jobs["summary"] = f"已自动派发方案 {sid} 至云端 Gemini Carbon 修改，完成后将弹窗提醒您复核"
            sjob = jobs.setdefault("schemes", {}).setdefault(sid, {})
            sjob.update({
                "status": "cloud_rendering",
                "stage": "已提交修改意见并自动派发 Gemini Carbon 修改中，完成后将提醒您复核",
                "updated_at": datetime.now().strftime("%H:%M:%S"),
            })
            write_json(JOBS_PATH, jobs)

            subprocess.Popen(
                [sys.executable, str(BASE_DIR / "dispatch_carbon.py"), sid],
                cwd=str(REPO_ROOT),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._send_json(HTTPStatus.OK, {
                "ok": True,
                "dispatched": True,
                "entry": entry,
                "feedback": fb,
                "jobs": jobs,
                "git": get_git_status(),
            })
            return

        if parsed.path == "/api/publish":
            sid = body.get("scheme_id")
            if not sid:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "scheme_id required"})
                return
            jobs = read_json(JOBS_PATH, {"batch_status": "idle", "summary": "", "schemes": {}})
            existing_job = jobs.get("schemes", {}).get(sid, {})
            if existing_job.get("status") == "publishing":
                self._send_json(HTTPStatus.OK, {
                    "ok": True,
                    "message": f"方案 {sid} 正在发布中，请稍候",
                    "jobs": jobs,
                })
                return

            # Persist any copy edits (title / description / hashtags / chapters / pinned_comment) made on Review Studio page
            edits = body.get("edits")
            if isinstance(edits, dict):
                data = read_json(SCHEMES_PATH, {"schemes": []})
                for s in data.get("schemes", []):
                    if s.get("id") == sid:
                        m = s.setdefault("douyin_meta", {})
                        for k in ("title", "description", "hashtags", "pinned_comment"):
                            if isinstance(edits.get(k), str) and edits[k].strip():
                                m[k] = edits[k].strip()
                        if isinstance(edits.get("chapters"), str):
                            s["chapters"] = [ln.strip() for ln in edits["chapters"].splitlines() if ln.strip()]
                        break
                write_json(SCHEMES_PATH, data)

            jobs["batch_status"] = "running"
            jobs["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            jobs["summary"] = f"方案 {sid} 已确认，正在后台自动发布至抖音（1080p30母版 + 竖/横双封面 + 零AI声明）"
            sjob = jobs.setdefault("schemes", {}).setdefault(sid, {})
            sjob.update({
                "status": "publishing",
                "stage": "1/4 已启动本机抖音直发通道，正在准备上传 1080p30 高清母版...",
                "updated_at": datetime.now().strftime("%H:%M:%S"),
            })
            write_json(JOBS_PATH, jobs)
            subprocess.Popen(
                [sys.executable, str(BASE_DIR / "auto_publish.py"), sid],
                cwd=str(REPO_ROOT),
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            self._send_json(HTTPStatus.OK, {
                "ok": True,
                "message": f"方案 {sid} 已确认，正在后台自动发布至抖音",
                "jobs": jobs,
                "git": get_git_status(),
            })
            return

        if parsed.path == "/api/rules":
            rules_md = body.get("rules_markdown")
            append_rule = (body.get("append_rule") or "").strip()
            if rules_md is not None:
                RULES_PATH.write_text(rules_md, encoding="utf-8")
            elif append_rule:
                cur = RULES_PATH.read_text(encoding="utf-8").rstrip() if RULES_PATH.exists() else "# 全局视频制作规范库"
                stamp = datetime.now().strftime("%Y-%m-%d %H:%M")
                RULES_PATH.write_text(cur + f"\n- **[{stamp} · 用户追加规范]** {append_rule}\n", encoding="utf-8")
            else:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "rules_markdown or append_rule required"})
                return
            auto_commit_review_files("chore(rules): update VIDEO_PRODUCTION_RULES.md")
            self._send_json(HTTPStatus.OK, {
                "ok": True,
                "rules_markdown": RULES_PATH.read_text(encoding="utf-8"),
                "git": get_git_status(),
            })
            return

        if parsed.path == "/api/jobs/update":
            jobs = read_json(JOBS_PATH, {"batch_status": "idle", "summary": "", "schemes": {}})
            now_str = datetime.now().strftime("%H:%M:%S")
            jobs["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            if "batch_status" in body:
                jobs["batch_status"] = body["batch_status"]
            if "summary" in body:
                jobs["summary"] = body["summary"]

            sid = body.get("scheme_id")
            if sid:
                sjob = jobs.setdefault("schemes", {}).setdefault(sid, {})
                for k in ("status", "version", "stage", "changelog", "drive_file_id"):
                    if k in body:
                        sjob[k] = body[k]
                sjob["updated_at"] = now_str

                if body.get("mark_feedback_resolved"):
                    fb = read_json(FEEDBACK_PATH, {})
                    res_text = body.get("resolution_summary") or "v2 云端重制已按全局规范与本条意见完成修复"
                    for item in fb.get(sid, []):
                        item["status"] = "resolved"
                        item["resolved_at"] = now_str
                        item["resolution"] = res_text
                    write_json(FEEDBACK_PATH, fb)

                if body.get("scheme_status") or body.get("duration_label"):
                    data = read_json(SCHEMES_PATH, {"schemes": []})
                    for s in data["schemes"]:
                        if s["id"] == sid:
                            if body.get("duration_label"):
                                s["duration_label"] = body["duration_label"]
                            if body.get("scheme_status"):
                                s["douyin_meta"]["status"] = body["scheme_status"]
                    write_json(SCHEMES_PATH, data)

            write_json(JOBS_PATH, jobs)
            refresh_scheme_discovery()

            if body.get("notify"):
                ntitle = body.get("notify_title") or "抖音 AI 审阅台 · 云端改片进度提醒"
                nsub = body.get("notify_subtitle") or (f"方案 {sid} 更新" if sid else "全部方案批处理更新")
                nmsg = body.get("notify_message") or jobs.get("summary") or "进度已更新"
                send_macos_notification(ntitle, nsub, nmsg)

            self._send_json(HTTPStatus.OK, {"ok": True, "jobs": jobs})
            return

        if parsed.path == "/api/feedback/clear":
            sid = body.get("scheme_id")
            fb = read_json(FEEDBACK_PATH, {})
            if sid:
                fb[sid] = []
            else:
                fb = {}
            FEEDBACK_PATH.write_text(json.dumps(fb, ensure_ascii=False, indent=2), encoding="utf-8")
            auto_commit_review_files(f"chore(review): clear feedback for scheme {sid or 'all'}")
            self._send_json(HTTPStatus.OK, {"ok": True, "feedback": fb, "git": get_git_status()})
            return

        if parsed.path == "/api/meta":
            sid = body.get("scheme_id")
            data = read_json(SCHEMES_PATH, {"schemes": []})
            updated = None
            for s in data["schemes"]:
                if s["id"] == sid:
                    meta = s["douyin_meta"]
                    for k in ("title", "hashtags", "pinned_comment", "ai_declaration", "status"):
                        if k in body:
                            meta[k] = body[k]
                    updated = meta
                    break
            if updated is None:
                self._send_json(HTTPStatus.NOT_FOUND, {"error": "scheme not found"})
                return
            SCHEMES_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            auto_commit_review_files(f"chore(meta): update douyin config for scheme {sid}")
            self._send_json(HTTPStatus.OK, {"ok": True, "douyin_meta": updated, "git": get_git_status()})
            return

        if parsed.path == "/api/import_downloads":
            data = read_json(SCHEMES_PATH, {"schemes": []})
            imported = []
            VIDEOS_DIR.mkdir(parents=True, exist_ok=True)
            for s in data["schemes"]:
                fname = s.get("expected_filename")
                if not fname:
                    continue
                ep_dir = EPISODES_DIR / f"scheme_{s['id']}"
                ep_dir.mkdir(parents=True, exist_ok=True)
                ep_mp4 = ep_dir / "output.mp4"
                src = USER_DOWNLOADS_DIR / fname
                if src.is_file() and not ep_mp4.is_file():
                    shutil.copy2(src, ep_mp4)
                if ep_mp4.is_file():
                    s["video_url"] = f"/episodes/scheme_{s['id']}/output.mp4?v={int(ep_mp4.stat().st_mtime)}"
                    imported.append(s["id"])
            SCHEMES_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
            self._send_json(HTTPStatus.OK, {"ok": True, "imported": imported})
            return

        if parsed.path == "/api/episode/rerender":
            sid = body.get("scheme_id")
            ep_dir = EPISODES_DIR / f"scheme_{sid}"
            render_py = ep_dir / "render.py"
            if not render_py.is_file():
                self._send_json(HTTPStatus.NOT_FOUND, {"error": f"episodes/scheme_{sid}/render.py 尚未从 GitHub 拉取"})
                return
            cmd = ["python3", str(render_py)]
            clean_wav = VOICE_DIR / "my_voice_clean.wav"
            if clean_wav.is_file():
                cmd += ["--voice", str(clean_wav)]
            proc = subprocess.run(cmd, cwd=str(ep_dir), capture_output=True, text=True)
            if proc.returncode != 0:
                self._send_json(HTTPStatus.INTERNAL_SERVER_ERROR, {"error": proc.stderr or proc.stdout})
                return
            refresh_scheme_discovery()
            self._send_json(HTTPStatus.OK, {"ok": True, "output": proc.stdout[-400:]})
            return

        if parsed.path == "/api/git/remote":
            url = (body.get("remote_url") or "").strip()
            if not url or not re.match(r"^(https://|git@)[A-Za-z0-9._:/-]+$", url):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "请输入合法的 GitHub 仓库地址 (https://... 或 git@...)"})
                return
            rc_get, _ = run_git(["remote", "get-url", "origin"])
            rc, out = run_git(["remote", "set-url" if rc_get == 0 else "add", "origin", url])
            self._send_json(HTTPStatus.OK if rc == 0 else HTTPStatus.BAD_REQUEST, {
                "ok": rc == 0,
                "message": out or f"已绑定 origin -> {url}",
                "git": get_git_status(),
            })
            return

        if parsed.path == "/api/git/sync":
            st = get_git_status()
            if not st["initialized"]:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "Git 仓库尚未初始化"})
                return
            auto_commit_review_files("chore(sync): auto-commit local review & meta")
            if not st["remote_url"]:
                refresh_scheme_discovery()
                self._send_json(HTTPStatus.OK, {
                    "ok": True,
                    "log": "已完成本地 Git 提交；尚未绑定 GitHub 远程仓库地址，暂未执行远端 pull/push。",
                    "git": get_git_status(),
                })
                return
            branch = st["branch"]
            rc_pull, out_pull = run_git(["pull", "--rebase", "origin", branch])
            rc_push, out_push = run_git(["push", "-u", "origin", branch])
            refresh_scheme_discovery()
            ok = rc_pull == 0 and rc_push == 0
            self._send_json(HTTPStatus.OK if ok else HTTPStatus.BAD_GATEWAY, {
                "ok": ok,
                "log": f"[pull]\n{out_pull}\n[push]\n{out_push}",
                "git": get_git_status(),
            })
            return

        if parsed.path == "/api/git/rollback":
            commit_hash = (body.get("commit_hash") or "").strip()
            if not re.match(r"^[0-9a-f]{7,40}$", commit_hash):
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "无效的 commit hash"})
                return
            rc_chk, out_chk = run_git(["checkout", commit_hash, "--", "episodes", "review_studio/schemes_data.json"])
            if rc_chk != 0:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": out_chk})
                return
            run_git(["add", "episodes", "review_studio/schemes_data.json"])
            rc_cm, out_cm = run_git(["commit", "-m", f"revert: rollback episodes & meta to {commit_hash[:7]}"])
            refresh_scheme_discovery()
            self._send_json(HTTPStatus.OK, {
                "ok": rc_cm == 0,
                "message": out_cm or f"已回滚至 {commit_hash[:7]}",
                "git": get_git_status(),
            })
            return

        if parsed.path == "/api/voice/upload":
            b64 = body.get("audio_base64") or ""
            ext = re.sub(r"[^a-zA-Z0-9]", "", body.get("ext") or "webm") or "webm"
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            if not b64:
                self._send_json(HTTPStatus.BAD_REQUEST, {"error": "audio_base64 required"})
                return
            VOICE_DIR.mkdir(parents=True, exist_ok=True)
            raw_path = VOICE_DIR / f"raw_upload.{ext}"
            raw_path.write_bytes(base64.b64decode(b64))
            clean_wav = VOICE_DIR / "my_voice_clean.wav"
            subprocess.run([
                "ffmpeg", "-y", "-v", "error", "-i", str(raw_path),
                "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(clean_wav),
            ], check=True)
            self._send_json(HTTPStatus.OK, {"ok": True, "voice_profile": get_voice_profile()})
            return

        if parsed.path == "/api/voice/consent":
            b64 = body.get("audio_base64") or ""
            ext = re.sub(r"[^a-zA-Z0-9]", "", body.get("ext") or "webm") or "webm"
            if "," in b64:
                b64 = b64.split(",", 1)[1]
            if not b64:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "audio_base64 required", "voice_profile": get_voice_profile()})
                return
            clean_wav = VOICE_DIR / "my_voice_clean.wav"
            if not clean_wav.is_file():
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "请先完成第 1 步：录制或上传参考干声", "voice_profile": get_voice_profile()})
                return
            VOICE_DIR.mkdir(parents=True, exist_ok=True)
            raw_path = VOICE_DIR / f"consent_raw.{ext}"
            raw_path.write_bytes(base64.b64decode(b64))
            consent_wav = VOICE_DIR / "consent_clean.wav"
            subprocess.run([
                "ffmpeg", "-y", "-v", "error", "-i", str(raw_path),
                "-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", str(consent_wav),
            ], check=True)
            try:
                meta = create_google_replicated_voice(clean_wav, consent_wav)
                synthesize_google_tts(DEFAULT_TTS_TEST_TEXT, meta["voice_token"], VOICE_DIR / "clone_sample_test.wav")
                self._send_json(HTTPStatus.OK, {"ok": True, "voice_profile": get_voice_profile()})
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc), "voice_profile": get_voice_profile()})
            return

        if parsed.path == "/api/voice/test_tts":
            clone_meta = read_json(CLONE_META_PATH, {})
            token = (clone_meta.get("voice_token") or "").strip()
            if not token:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": "尚未生成 Google 克隆音色，请先录制 5 秒授权声明", "voice_profile": get_voice_profile()})
                return
            text = (body.get("text") or "").strip() or DEFAULT_TTS_TEST_TEXT
            style = body.get("style") if body.get("style") is not None else DEFAULT_TTS_STYLE
            try:
                synthesize_google_tts(text, token, VOICE_DIR / "clone_sample_test.wav", style=style)
                self._send_json(HTTPStatus.OK, {"ok": True, "voice_profile": get_voice_profile()})
            except Exception as exc:
                self._send_json(HTTPStatus.BAD_REQUEST, {"ok": False, "error": str(exc), "voice_profile": get_voice_profile()})
            return

        self.send_error(HTTPStatus.NOT_FOUND, "Unknown endpoint")


def main() -> None:
    port = 8765
    server = ThreadingHTTPServer(("127.0.0.1", port), ReviewHandler)
    print(f"Douyin GitHub-MCP Review Studio running at http://127.0.0.1:{port}", flush=True)
    server.serve_forever()


if __name__ == "__main__":
    main()
