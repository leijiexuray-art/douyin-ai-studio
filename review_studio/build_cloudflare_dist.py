#!/usr/bin/env python3
"""Build static Cloudflare Pages bundle (cloud_dist/) for silklab-studio.pages.dev."""
from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
STATIC_DIR = BASE_DIR / "static"
EPISODES_DIR = REPO_ROOT / "episodes"
DIST_DIR = REPO_ROOT / "cloud_dist"
MAX_CF_FILE_BYTES = 24 * 1024 * 1024


def read_json(path: Path, default):
    if not path.exists():
        return default
    return json.loads(path.read_text(encoding="utf-8"))


def copy_or_preview_mp4(src: Path, dst: Path) -> None:
    """Copy MP4 directly if < 24 MiB; otherwise build a crisp 720p preview < 24 MiB for Cloudflare Pages while keeping full-HD master untouched."""
    if src.stat().st_size < 24 * 1024 * 1024:
        shutil.copy2(src, dst)
        return
    # Auto-generate crisp 720p30 preview for Cloudflare Pages only (never touches master src!)
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(src),
            "-vf", "scale='if(gt(iw,ih),1280,-2)':'if(gt(iw,ih),-2,1280)'",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "26", "-maxrate", "420k", "-bufsize", "1200k",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "96k", "-movflags", "+faststart",
            str(dst),
        ],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    )


def review_drafts():
    # Only these previews are cleared for sharing. Other local episodes stay private.
    drafts = []
    for sid in ("EP08_CODEX_V2", "EP08_CODEX", "EP09_V2", "EP09_DY", "EP08_V6", "EP08_V5", "EP08_V4", "EP08_V3", "EP08_V2", "EP08_DY"):
        folder = EPISODES_DIR / f"scheme_{sid}"
        draft = read_json(folder / "draft.json", None)
        if not draft or not (folder / "output.mp4").is_file():
            raise FileNotFoundError(f"Missing draft or preview in {folder}")
        assert draft["douyin_meta"]["status"] == "draft" and draft["id"] == sid
        if sid == "EP08_DY":
            draft["short_name"] = "无人直播 · 初版"
        draft["video_url"] = f"/episodes/{folder.name}/output.mp4"
        draft["cover_url"] = f"/episodes/{folder.name}/cover_9x16.png"
        drafts.append(draft)
    return drafts


def build() -> None:
    if DIST_DIR.exists():
        shutil.rmtree(DIST_DIR)
    DIST_DIR.mkdir(parents=True, exist_ok=True)

    for asset in ("index.html", "show.css", "show.js", "review.html", "app.js", "styles.css"):
        shutil.copy2(STATIC_DIR / asset, DIST_DIR / asset)

    for folder in ("film", "motion"):
        shutil.copytree(STATIC_DIR / folder, DIST_DIR / folder)

    schemes_payload = read_json(BASE_DIR / "schemes_data.json", {"schemes": []})
    feedback_payload = read_json(BASE_DIR / "feedback.json", {})
    jobs_payload = read_json(BASE_DIR / "revision_jobs.json", {"batch_status": "idle", "schemes": {}})
    rules_path = REPO_ROOT / "VIDEO_PRODUCTION_RULES.md"
    rules_md = rules_path.read_text(encoding="utf-8") if rules_path.exists() else ""

    schemes = []
    for item in review_drafts() + schemes_payload.get("schemes", []):
        sid = item["id"]
        ep_dir = EPISODES_DIR / f"scheme_{sid}"
        dst_ep_dir = DIST_DIR / "episodes" / f"scheme_{sid}"
        dst_ep_dir.mkdir(parents=True, exist_ok=True)

        mp4 = ep_dir / "output.mp4"
        mp4_16x9 = ep_dir / "output_16x9.mp4"
        qa_png = ep_dir / "qa_5x5.png"
        qa_16x9_png = ep_dir / "qa_5x5_16x9.png"
        cover_9x16 = ep_dir / "cover_9x16.png"
        cover_16x9 = ep_dir / "cover_16x9.png"
        v3_json = ep_dir / "audio_timeline_v3.json"
        article_md = ep_dir / "xiaolin_article.md"

        entry = dict(item)
        preview_9 = ep_dir / "preview.mp4"
        if mp4.exists():
            if preview_9.exists() and mp4.stat().st_size >= 24 * 1024 * 1024:
                shutil.copy2(preview_9, dst_ep_dir / "output.mp4")
            else:
                copy_or_preview_mp4(mp4, dst_ep_dir / "output.mp4")
            entry["video_url"] = f"/episodes/scheme_{sid}/output.mp4?v={int(mp4.stat().st_mtime)}"
        elif preview_9.exists():
            shutil.copy2(preview_9, dst_ep_dir / "output.mp4")
            entry["video_url"] = f"/episodes/scheme_{sid}/output.mp4?v={int(preview_9.stat().st_mtime)}"

        preview_16 = ep_dir / "preview_16x9.mp4"
        if mp4_16x9.exists():
            if preview_16.exists() and mp4_16x9.stat().st_size >= 24 * 1024 * 1024:
                shutil.copy2(preview_16, dst_ep_dir / "output_16x9.mp4")
            else:
                copy_or_preview_mp4(mp4_16x9, dst_ep_dir / "output_16x9.mp4")
            entry["video_16x9_url"] = f"/episodes/scheme_{sid}/output_16x9.mp4?v={int(mp4_16x9.stat().st_mtime)}"
        elif preview_16.exists():
            shutil.copy2(preview_16, dst_ep_dir / "output_16x9.mp4")
            entry["video_16x9_url"] = f"/episodes/scheme_{sid}/output_16x9.mp4?v={int(preview_16.stat().st_mtime)}"
        if cover_9x16.exists():
            shutil.copy2(cover_9x16, dst_ep_dir / "cover_9x16.png")
            entry["cover_url"] = f"/episodes/scheme_{sid}/cover_9x16.png?v={int(cover_9x16.stat().st_mtime)}"
        if cover_16x9.exists():
            shutil.copy2(cover_16x9, dst_ep_dir / "cover_16x9.png")
            entry["cover_16x9_url"] = f"/episodes/scheme_{sid}/cover_16x9.png?v={int(cover_16x9.stat().st_mtime)}"
        if qa_png.exists():
            shutil.copy2(qa_png, dst_ep_dir / "qa_5x5.png")
            entry["has_qa_png"] = True
        if qa_16x9_png.exists():
            shutil.copy2(qa_16x9_png, dst_ep_dir / "qa_5x5_16x9.png")
            entry["has_qa_16x9_png"] = True
        if v3_json.exists():
            shutil.copy2(v3_json, dst_ep_dir / "audio_timeline_v3.json")
        if article_md.exists():
            shutil.copy2(article_md, dst_ep_dir / "xiaolin_article.md")
            entry["article_url"] = f"/episodes/scheme_{sid}/xiaolin_article.md"
            entry["article_markdown"] = article_md.read_text(encoding="utf-8")
        schemes.append(entry)

    state = {
        "schemes": schemes,
        "feedback": feedback_payload,
        "jobs": jobs_payload,
        "rules_markdown": rules_md,
        "voice_profile": {"recorded": False},
        "git": {
            "initialized": True,
            "branch": "main (Cloudflare Pages)",
            "remote_url": "https://github.com/leijiexuray-art/douyin-ai-studio",
            "dirty_count": 0,
            "commits": [],
        },
    }
    (DIST_DIR / "state.json").write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")

    # Verify Cloudflare Pages 24 MiB limit per file
    oversized = []
    total_bytes = 0
    file_count = 0
    for p in sorted(DIST_DIR.rglob("*")):
        if p.is_file():
            sz = p.stat().st_size
            total_bytes += sz
            file_count += 1
            if sz >= MAX_CF_FILE_BYTES:
                oversized.append((str(p.relative_to(DIST_DIR)), sz))
    if oversized:
        raise RuntimeError(f"Files exceed 24 MiB Cloudflare Pages limit: {oversized}")

    print(f"Built {DIST_DIR}: {file_count} files, {total_bytes / (1024 * 1024):.2f} MiB total (all < 24 MiB)")


if __name__ == "__main__":
    build()
