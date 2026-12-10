#!/usr/bin/env python3
"""Auto-publish an approved scheme to Douyin (9:16), Xiaohongshu (9:16), and Bilibili (16:9). Skips Kuaishou."""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS_PATH = ROOT / "review_studio" / "revision_jobs.json"
SCHEMES_PATH = ROOT / "review_studio" / "schemes_data.json"


def update_job(sid: str, **fields) -> None:
    jobs = json.loads(JOBS_PATH.read_text(encoding="utf-8")) if JOBS_PATH.exists() else {"batch_status": "idle", "schemes": {}}
    jobs["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sjob = jobs.setdefault("schemes", {}).setdefault(sid, {})
    sjob.update(fields)
    sjob["updated_at"] = datetime.now().strftime("%H:%M:%S")
    JOBS_PATH.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: auto_publish.py <scheme_id>", file=sys.stderr)
        return 1
    sid = sys.argv[1]
    schemes = json.loads(SCHEMES_PATH.read_text(encoding="utf-8")).get("schemes", [])
    scheme = next((s for s in schemes if s["id"] == sid), None)
    if not scheme:
        update_job(sid, status="error", stage=f"未找到方案 {sid}")
        return 1

    repo_path = ROOT / scheme["repo_path"]
    v9x16 = str(repo_path / "output.mp4")
    v16x9 = str(repo_path / "output_16x9.mp4")
    meta = scheme.get("douyin_meta", {})
    title = meta.get("title", scheme["topic_title"])[:30]
    tags = meta.get("hashtags", "")
    desc = f"{scheme.get('topic_title', title)} {tags}".strip()
    xhs_title = title[:20]

    js_script = f"""
let task;
try {{ task = await takeOverTaskSpace(7); }} catch (e) {{ task = await taskSpace(7); }}
const pages = await task.pages();
const byLabel = Object.fromEntries(pages.map(p => [p.label, p]));
const v9x16 = {json.dumps(v9x16)};
const v16x9 = {json.dumps(v16x9)};
const title = {json.dumps(title, ensure_ascii=False)};
const xhsTitle = {json.dumps(xhs_title, ensure_ascii=False)};
const desc = {json.dumps(desc, ensure_ascii=False)};

const dy = byLabel.p3 || task.page("dy_pub");
await dy.goto("https://creator.douyin.com/creator-micro/content/upload", {{ waitUntil: "domcontentloaded" }});
await dy.waitForTimeout(2000);
await dy.setInputFiles('input[type="file"]', v9x16);

const xhs = byLabel.p7 || task.page("xhs_pub");
await xhs.goto("https://creator.xiaohongshu.com/publish/publish", {{ waitUntil: "domcontentloaded" }});
await xhs.waitForTimeout(2000);
await xhs.setInputFiles('input[type="file"]', v9x16);

const bili = byLabel.p4 || task.page("bili_pub");
await bili.goto("https://member.bilibili.com/platform/upload/video/frame", {{ waitUntil: "domcontentloaded" }});
await bili.waitForTimeout(2000);
await bili.evaluate(() => {{
  const el = Array.from(document.querySelectorAll('input[type="file"]')).find(i => (i.accept || '').includes('mp4'));
  if (el) el.setAttribute('data-auto-pub', '1');
}});
await bili.setInputFiles('input[type="file"][data-auto-pub="1"]', v16x9);

await dy.waitForTimeout(5000);
await dy.fill('input[placeholder="填写作品标题，为作品获得更多流量"]', title);
await dy.fill('div[contenteditable="true"]', desc);
await xhs.fill('input[placeholder="填写标题会有更多赞哦"]', xhsTitle);
await xhs.fill('div[contenteditable="true"]', desc);
await bili.fill('input[placeholder="请输入稿件标题"]', title);
await bili.fill('div[contenteditable="true"]', desc);
await task.handOff();
"""
    r = subprocess.run(["ego-browser", "nodejs"], input=js_script, text=True, capture_output=True)
    if r.returncode != 0:
        update_job(sid, status="error", stage=f"三平台自动上传异常: {r.stderr.strip()[:120]}")
        return 1

    update_job(sid, status="published", stage="✓ 已推送至抖音(9:16)、小红书(9:16)、B站(16:9)（已跳过快手）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
