#!/usr/bin/env python3
"""Push latest review feedback & rules to GitHub and dispatch revision to Gemini Carbon."""
import json
import subprocess
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS_PATH = ROOT / "review_studio" / "revision_jobs.json"
SCHEMES_PATH = ROOT / "review_studio" / "schemes_data.json"
FEEDBACK_PATH = ROOT / "review_studio" / "feedback.json"


def update_job(sid: str, **fields) -> None:
    jobs = json.loads(JOBS_PATH.read_text(encoding="utf-8")) if JOBS_PATH.exists() else {"batch_status": "running", "schemes": {}}
    jobs["updated_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    sjob = jobs.setdefault("schemes", {}).setdefault(sid, {})
    sjob.update(fields)
    sjob["updated_at"] = datetime.now().strftime("%H:%M:%S")
    JOBS_PATH.write_text(json.dumps(jobs, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: dispatch_carbon.py <scheme_id>", file=sys.stderr)
        return 1
    sid = sys.argv[1]
    schemes = json.loads(SCHEMES_PATH.read_text(encoding="utf-8")).get("schemes", [])
    scheme = next((s for s in schemes if s["id"] == sid), None)
    if not scheme:
        update_job(sid, status="error", stage=f"未找到方案 {sid}")
        return 1

    fb = json.loads(FEEDBACK_PATH.read_text(encoding="utf-8")) if FEEDBACK_PATH.exists() else {}
    pending = [x for x in fb.get(sid, []) if x.get("status") != "resolved"]
    fb_lines = "\n".join(f"- [{x.get('timecode', '00:00')}] {x.get('text', '')}" for x in pending) or "- 请按最新全局规范优化"

    # Push committed feedback & rules to origin/main so GitHub MCP sees them
    update_job(sid, status="cloud_rendering", stage="1/3 正在推送最新修改意见与全局规范到 GitHub...")
    subprocess.run(["git", "-C", str(ROOT), "push", "origin", "main"], check=False)

    prompt = (
        f"@GitHub MCP Server 请读取 leijiexuray-art/douyin-ai-studio main 最新提交的 "
        f"VIDEO_PRODUCTION_RULES.md、review_studio/schemes_data.json 与 review_studio/feedback.json。\n"
        f"针对【{scheme['name']}（{scheme.get('repo_path', '')}）】按以下最新修改意见在云端完成修复与双画幅重渲染"
        f"（9:16 `output.mp4` + 16:9 `output_16x9.mp4` + 5×5 质检拼图 + manifest）：\n{fb_lines}\n"
        f"完成后请将成品分片与 manifest 上传 Google Drive，并在对话中返回 file_id 与 SHA-256。"
    )

    update_job(sid, status="cloud_rendering", stage="2/3 正在打开网页端 Gemini Carbon 并提交修改指令...")
    js_script = f"""
let task;
for (const id of [8, 7]) {{
  try {{ task = await takeOverTaskSpace(id); break; }} catch (_) {{}}
  try {{ task = await taskSpace(id); break; }} catch (_) {{}}
}}
if (!task) task = await taskSpace("carbon-dispatch");
const pages = await task.pages();
const urls = await Promise.all(pages.map(async p => ({{ label: p.label, url: await p.url() }})));
const target = urls.find(u => u.url.includes("887c22ddb65bc771")) || urls.find(u => u.url.includes("gemini.google.com"));
const gem = target ? pages.find(p => p.label === target.label) : (pages[0] || await task.newPage());
if (!target) {{
  await gem.goto("https://gemini.google.com/app/887c22ddb65bc771", {{ waitUntil: "domcontentloaded", timeout: 35000 }});
  await gem.waitForTimeout(4000);
}}
const prompt = {json.dumps(prompt, ensure_ascii=False)};
const tb = 'div[role="textbox"], rich-textarea div[contenteditable="true"]';
await gem.click(tb, {{ label: "Focus Gemini Carbon input" }});
await gem.fill(tb, prompt);
await gem.waitForTimeout(800);
await gem.evaluate(() => {{
  const btns = Array.from(document.querySelectorAll('button'));
  const sendBtn = btns.find(b => b.offsetParent !== null && ((b.getAttribute('aria-label') || '').includes('发送') || (b.getAttribute('aria-label') || '').toLowerCase().includes('send')) && !b.disabled);
  if (sendBtn) sendBtn.click();
}});
await gem.waitForTimeout(4000);
await task.handOff();
"""
    r = subprocess.run(["ego-browser", "nodejs"], input=js_script, text=True, capture_output=True)
    if r.returncode != 0:
        update_job(sid, status="error", stage=f"派发 Carbon 失败: {r.stderr.strip()[:160]}")
        return 1

    update_job(sid, status="cloud_rendering", stage="3/3 ✓ 已送达 Gemini Carbon 执行中，改完后自动刷新页面提醒")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
