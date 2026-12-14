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
    if not Path(v16x9).exists():
        v16x9 = v9x16
    c9x16 = str(repo_path / "cover_9x16.png") if (repo_path / "cover_9x16.png").exists() else ""
    c16x9 = str(repo_path / "cover_16x9.png") if (repo_path / "cover_16x9.png").exists() else ""

    meta = scheme.get("douyin_meta", {})
    full_title = meta.get("title") or scheme["topic_title"]
    dy_title = full_title[:30]
    xhs_title = full_title[:20]
    tags = meta.get("hashtags", "")
    chapters = "\n".join(scheme.get("chapters") or [])
    desc_parts = [scheme.get("topic_title", full_title)]
    if chapters:
        desc_parts.append(chapters)
    if tags:
        desc_parts.append(tags)
    desc = "\n".join(desc_parts).strip()
    bili_tags = [t.lstrip("#").strip() for t in tags.split() if t.strip()][:5] or ["宏观暗账", "老雷拆暗账", "财经"]

    update_job(sid, status="publishing", stage="1/3 正在上传至抖音(9:16)、小红书(9:16)、B站(16:9)...")

    js_script = f"""
let task;
for (const id of ["auto-publish", 19, 8, 7]) {{
  try {{ task = await takeOverTaskSpace(id); break; }} catch (_) {{}}
}}
if (!task) {{
  task = await taskSpace("auto-publish");
  if (task.ownership === "user") {{
    task = await takeOverTaskSpace(task.spaceId);
  }}
}}
const pages = await task.pages();
const urls = await Promise.all(pages.map(async p => ({{ label: p.label, url: await p.url() }})));

async function getOrOpen(match, targetUrl) {{
  const found = urls.find(u => u.url.includes(match));
  const p = found ? pages.find(x => x.label === found.label) : await task.newPage();
  await p.goto(targetUrl, {{ waitUntil: "domcontentloaded", timeout: 25000 }});
  return p;
}}

const v9x16 = {json.dumps(v9x16)};
const v16x9 = {json.dumps(v16x9)};
const c9x16 = {json.dumps(c9x16)};
const c16x9 = {json.dumps(c16x9)};
const dyTitle = {json.dumps(dy_title, ensure_ascii=False)};
const fullTitle = {json.dumps(full_title, ensure_ascii=False)};
const xhsTitle = {json.dumps(xhs_title, ensure_ascii=False)};
const desc = {json.dumps(desc, ensure_ascii=False)};
const biliTags = {json.dumps(bili_tags, ensure_ascii=False)};

const dy = await getOrOpen("creator.douyin.com", "https://creator.douyin.com/creator-micro/content/upload");
const xhs = await getOrOpen("creator.xiaohongshu.com", "https://creator.xiaohongshu.com/publish/publish");
const bili = await getOrOpen("member.bilibili.com", "https://member.bilibili.com/platform/upload/video/frame");
await dy.waitForTimeout(3000);

await dy.setInputFiles('input[type="file"]', v9x16);
await xhs.setInputFiles('input[type="file"]', v9x16);
await bili.evaluate(() => {{
  const el = Array.from(document.querySelectorAll('input[type="file"]')).find(i => (i.accept || '').includes('mp4'));
  if (el) el.setAttribute('data-auto-pub', '1');
}});
await bili.setInputFiles('input[type="file"][data-auto-pub="1"]', v16x9);
await dy.waitForTimeout(10000);

// 1. Xiaohongshu fill & submit
await xhs.fill('input[placeholder="填写标题会有更多赞哦"]', xhsTitle);
await xhs.fill('div[contenteditable="true"]', desc);
await xhs.waitForTimeout(600);
await xhs.evaluate(() => {{
  const sp = Array.from(document.querySelectorAll('span.btn-text')).find(e => e.innerText && e.innerText.trim() === '发布笔记');
  if (sp) (sp.closest('button') || sp).click();
}});
await xhs.waitForTimeout(3000);
console.log("XHS_URL:", await xhs.url());

// 2. Bilibili fill, cover & submit
await bili.fill('input[placeholder="请输入稿件标题"]', fullTitle);
await bili.fill('div[contenteditable="true"]', desc);
await bili.click('input[placeholder="请选择符合您视频内容的创作声明"]', {{ label: "Select Bilibili AI declaration" }});
await bili.waitForTimeout(500);
await bili.evaluate(() => {{
  const items = Array.from(document.querySelectorAll('.bcc-select-item, .drop-list-item, li, [role="option"]')).filter(e => e.offsetParent !== null);
  const ai = items.find(e => (e.innerText || '').includes('含AI生成内容'));
  if (ai) ai.click();
}});
for (const tag of biliTags) {{
  await bili.fill('input[placeholder="按回车键Enter创建标签"]', tag);
  await bili.press('input[placeholder="按回车键Enter创建标签"]', "Enter");
  await bili.waitForTimeout(200);
}}
await bili.evaluate(() => window.scrollTo(0, 200));
await bili.waitForTimeout(800);
await bili.mouse.click(575, 520, {{ label: "Select Bilibili cover" }});
await bili.waitForTimeout(1000);
await bili.evaluate(() => {{
  const el = document.querySelector('.submit-add');
  if (el) el.scrollIntoView({{ block: 'center' }});
}});
await bili.waitForTimeout(500);
await bili.click('.submit-add', {{ label: "Submit Bilibili video" }});
await bili.waitForTimeout(3000);
const bOk = await bili.evaluate(() => (document.body.innerText || "").includes("稿件投递成功"));
console.log("BILI_OK:", bOk);

// 3. Douyin wait for upload completion, fill, collection, AI declaration & submit
await dy.fill('input[placeholder="填写作品标题，为作品获得更多流量"]', dyTitle);
await dy.fill('div[contenteditable="true"]', desc);
for (let i = 0; i < 20; i++) {{
  const ready = await dy.evaluate(() => {{
    const t = document.body.innerText || "";
    return t.includes("上传成功") || t.includes("重新上传");
  }});
  if (ready) break;
  await dy.waitForTimeout(2000);
}}
await dy.evaluate(() => {{
  const col = Array.from(document.querySelectorAll('span, div')).find(e => e.offsetParent !== null && e.innerText && e.innerText.trim() === '请选择合集');
  if (col) col.click();
}});
await dy.waitForTimeout(600);
await dy.evaluate(() => {{
  const item = Array.from(document.querySelectorAll('span, div, li')).find(e => e.offsetParent !== null && e.innerText && e.innerText.includes('老雷拆暗账'));
  if (item) item.click();
}});
await dy.waitForTimeout(500);
await dy.evaluate(() => {{
  const decl = Array.from(document.querySelectorAll('span, div')).find(e => e.offsetParent !== null && e.innerText && e.innerText.trim() === '请选择自主声明');
  if (decl) decl.click();
}});
await dy.waitForTimeout(800);
await dy.evaluate(() => {{
  const ai = Array.from(document.querySelectorAll('span, div, label')).find(e => e.offsetParent !== null && e.innerText && (e.innerText.trim() === '内容由AI生成' || e.innerText.trim().includes('由AI生成')));
  if (ai) ai.click();
}});
await dy.waitForTimeout(500);
await dy.evaluate(() => {{
  const ok = Array.from(document.querySelectorAll('button')).find(b => b.offsetParent !== null && (b.innerText || '').trim() === '确定');
  if (ok) ok.click();
}});
await dy.waitForTimeout(800);
// Upload viral 3:4 custom cover (Rule 20) if present
if (c9x16) {{
  await dy.mouse.click(20, 200);
  await dy.waitForTimeout(400);
  const rect = await dy.evaluate(() => {{
    const el = [...document.querySelectorAll("div")].find(d => (d.innerText || "").includes("竖封面3:4") && d.className.includes("coverControl"));
    if (!el) return null;
    el.scrollIntoView({{ block: "center" }});
    const r = el.getBoundingClientRect();
    return {{ x: r.left + r.width / 2, y: r.top + r.height / 2 }};
  }});
  if (rect) {{
    await dy.mouse.move(rect.x, rect.y);
    await dy.waitForTimeout(400);
    await dy.mouse.click(rect.x, rect.y, {{ label: "Open Douyin 3:4 cover modal" }});
    await dy.waitForTimeout(1800);
    await dy.evaluate(() => {{
      const tabs = [...document.querySelectorAll("div, span, button")].filter(el => /上传封面/.test((el.innerText || "").trim()) && el.innerText.trim().length < 12 && el.getBoundingClientRect().width > 0);
      tabs.sort((a, b) => a.innerHTML.length - b.innerHTML.length);
      if (tabs[0]) tabs[0].click();
    }});
    await dy.waitForTimeout(800);
    const hasImg = await dy.evaluate(() => {{
      const dropEl = [...document.querySelectorAll("div, span")].find(d => (d.innerText || "").includes("点击上传文件") && d.innerText.length < 40 && d.getBoundingClientRect().width > 0);
      let cur = dropEl;
      for (let i = 0; i < 6 && cur; i++) {{
        const inp = cur.querySelector('input[type="file"]');
        if (inp) {{ inp.setAttribute("data-dy-cover", "1"); return true; }}
        cur = cur.parentElement;
      }}
      return false;
    }});
    if (hasImg) {{
      await dy.setInputFiles('input[data-dy-cover="1"]', c9x16);
      await dy.waitForTimeout(3000);
      await dy.evaluate(() => {{
        const btns = [...document.querySelectorAll("button")].filter(b => (b.innerText || "").trim() === "完成" && b.getBoundingClientRect().width > 0 && !b.disabled);
        if (btns.length > 0) btns[btns.length - 1].click();
      }});
      await dy.waitForTimeout(1500);
    }}
  }}
}}
await dy.evaluate(() => {{
  const pub = Array.from(document.querySelectorAll('button')).find(b => b.offsetParent !== null && (b.innerText || '').trim() === '发布');
  if (pub) pub.click();
}});
await dy.waitForTimeout(4000);
console.log("DOUYIN_URL:", await dy.url());
await task.handOff();
"""
    r = subprocess.run(["ego-browser", "nodejs"], input=js_script, text=True, capture_output=True)
    print(r.stdout)
    if r.returncode != 0:
        print(r.stderr, file=sys.stderr)
        update_job(sid, status="error", stage=f"三平台发布异常: {r.stderr.strip()[:140]}")
        return 1

    update_job(sid, status="published", stage="✓ 已发布至抖音(9:16)、小红书(9:16)、B站(16:9)（已跳过快手）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
