#!/usr/bin/env python3
"""Pure-Douyin One-Click Auto-Publisher (ego-browser v2.3.1).

Publishes an approved episode ONLY to Douyin (Xiaohongshu, Bilibili, and Kuaishou permanently disabled):
1. Uploads local 1080x1920 30fps full-HD master (output.mp4);
2. Fills <=30-char title, video chapters, and up to 5 interactive #hashtag pills;
3. Selects collection 《老雷拆暗账 · 第一季》;
4. Uploads both vertical 3:4 (cover_9x16.png) and horizontal 4:3 (cover_16x9.png) viral covers;
5. Asserts ZERO AI-generation declaration (Rule 1) and clicks 发布;
6. Opens the newly published Douyin video URL, posts the natural starter comment, closes temporary tab,
   marks status="published" in schemes_data.json, rebuilds cloud_dist, git pushes, and fires macOS notification.
"""
from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
JOBS_PATH = ROOT / "review_studio" / "revision_jobs.json"
SCHEMES_PATH = ROOT / "review_studio" / "schemes_data.json"
BUILD_DIST_PY = ROOT / "review_studio" / "build_cloudflare_dist.py"

LAUNCH_ENV = dict(os.environ)
LAUNCH_ENV["PATH"] = (
    f"{Path.home() / '.local/bin'}:/opt/homebrew/bin:/usr/local/bin:"
    + LAUNCH_ENV.get("PATH", "/usr/bin:/bin:/usr/sbin:/sbin")
)


def notify_macos(subtitle: str, message: str) -> None:
    script = (
        f'display notification {json.dumps(message, ensure_ascii=False)} '
        f'with title "老雷拆暗账 · 抖音发布" '
        f'subtitle {json.dumps(subtitle, ensure_ascii=False)} sound name "Glass"'
    )
    subprocess.run(["osascript", "-e", script], check=False, capture_output=True, env=LAUNCH_ENV)


def update_job(sid: str, **fields) -> None:
    jobs = (
        json.loads(JOBS_PATH.read_text(encoding="utf-8"))
        if JOBS_PATH.exists()
        else {"batch_status": "idle", "schemes": {}}
    )
    now_full = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    jobs["updated_at"] = now_full
    if fields.get("status") in ("published", "error"):
        jobs["batch_status"] = "idle"
    else:
        jobs["batch_status"] = "running"
    sjob = jobs.setdefault("schemes", {}).setdefault(sid, {})
    sjob.update(fields)
    sjob["updated_at"] = datetime.now().strftime("%H:%M:%S")
    JOBS_PATH.write_text(json.dumps(jobs, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def extract_ego_error(proc: subprocess.CompletedProcess, fallback: str) -> str:
    combined = ((proc.stderr or "") + "\n" + (proc.stdout or "")).strip()
    lines = [
        ln.strip()
        for ln in combined.splitlines()
        if ln.strip()
        and not ln.strip().startswith("[ego-browser:")
        and not re.match(r"^\[\d+\s+\"", ln.strip())
        and not ln.strip().startswith("at ")
    ]
    for ln in lines:
        if "Error" in ln or "失败" in ln or "未登录" in ln:
            return ln[:150]
    return (lines[-1][:150] if lines else fallback)
def run_ego(code: str, timeout_s: int = 180) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["ego-browser", "nodejs", "-e", code],
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        timeout=timeout_s,
        env=LAUNCH_ENV,
    )


def main() -> int:
    if len(sys.argv) < 2:
        print("Usage: auto_publish.py <scheme_id>", file=sys.stderr)
        return 1
    sid = sys.argv[1]
    data = json.loads(SCHEMES_PATH.read_text(encoding="utf-8"))
    schemes = data.get("schemes", [])
    scheme = next((s for s in schemes if s["id"] == sid), None)
    if not scheme:
        update_job(sid, status="error", stage=f"未找到方案 {sid}")
        return 1

    repo_path = ROOT / scheme["repo_path"]
    v9x16_p = repo_path / "output.mp4"
    if not v9x16_p.is_file():
        v9x16_p = repo_path / "preview.mp4"
    if not v9x16_p.is_file():
        update_job(sid, status="error", stage=f"未找到本机视频文件: {repo_path}/output.mp4")
        return 1

    c9_p = repo_path / "cover_9x16.jpg"
    if not c9_p.is_file() and (repo_path / "cover_9x16.png").is_file():
        from PIL import Image
        Image.open(repo_path / "cover_9x16.png").convert("RGB").save(c9_p, "JPEG", quality=96)
    c16_p = repo_path / "cover_16x9.jpg"
    if not c16_p.is_file() and (repo_path / "cover_16x9.png").is_file():
        from PIL import Image
        Image.open(repo_path / "cover_16x9.png").convert("RGB").save(c16_p, "JPEG", quality=96)
    c9x16 = str(c9_p) if c9_p.is_file() else ""
    c16x9 = str(c16_p) if c16_p.is_file() else c9x16

    meta = scheme.get("douyin_meta", {})
    full_title = (meta.get("title") or scheme.get("topic_title") or scheme.get("short_name") or "").strip()
    dy_title = full_title[:30]
    lead_desc = (meta.get("description") or scheme.get("topic_title") or full_title).strip()
    chapters = [c.strip() for c in (scheme.get("chapters") or []) if c.strip()]
    body_lines = "\n".join([lead_desc, *chapters]).strip() + "\n"

    raw_tags = meta.get("hashtags", "")
    tags = [t.lstrip("#").strip() for t in re.split(r"[\s#]+", raw_tags) if t.lstrip("#").strip()][:5]
    pinned_comment = (meta.get("pinned_comment") or "").strip()
    space_name = f"dy-pub-{sid.lower()}-{int(time.time())}"

    try:
        # Stage 1: Upload HD master video (wait explicitly for React <input type="file"> to mount!)
        update_job(sid, status="publishing", stage="1/4 正在上传本机 1080p30 高清母版至抖音创作者中心...")
        js_upload = f"""
const task = await createTaskSpace({json.dumps(space_name)});
const dy = task.page("p1");
await dy.goto("https://creator.douyin.com/creator-micro/content/upload");
await dy.waitForFunction(
  () => location.href.includes("login") || !!document.querySelector('input[type="file"]'),
  undefined,
  {{ timeout: 25000 }}
);
if ((await dy.url()).includes("login") || !(await dy.evaluate(() => !!document.querySelector('input[type="file"]')))) {{
  throw new Error("抖音创作者中心未登录，请先在 ego-browser 登录 creator.douyin.com");
}}
await dy.waitForSelector("input[type=file]", {{ state: "attached", timeout: 15000 }});
await dy.setInputFiles("input[type=file]", {json.dumps(str(v9x16_p))});
await dy.waitForFunction(
  () => {{
    const t = document.body.innerText || "";
    return (t.includes("重新上传") || t.includes("上传成功")) && !!document.querySelector('input[placeholder*="作品标题"]');
  }},
  undefined,
  {{ timeout: 120000 }}
);
console.log("UPLOAD_READY");
"""
        r1 = run_ego(js_upload, timeout_s=160)
        if r1.returncode != 0 or "UPLOAD_READY" not in r1.stdout:
            raise RuntimeError(f"上传阶段失败: {extract_ego_error(r1, '上传超时')}")

        # Stage 2: Fill title, chapters, 5 hashtags, collection & upload 3:4 + 4:3 viral covers
        update_job(sid, status="publishing", stage="2/4 母版上传完成，正在填写标题章节、挂载合集与竖/横双封面...")
        js_fill_and_submit = f"""
const task = await useTaskSpace({json.dumps(space_name)});
const dy = task.page("p1");

await dy.fill('css=input[placeholder*="填写作品标题"]', {json.dumps(dy_title, ensure_ascii=False)});
await dy.click('css=div[contenteditable="true"]');
await dy.keyboard.insertText({json.dumps(body_lines, ensure_ascii=False)});
for (const tg of {json.dumps(tags, ensure_ascii=False)}) {{
  await dy.keyboard.insertText("#" + tg);
  await dy.keyboard.press("Space");
}}
await dy.click('css=input[placeholder*="填写作品标题"]');

// Mount collection 《老雷拆暗账》 if available via real mouse.click inside Semi portal
const colPos = await dy.evaluate(() => {{
  const els = [...document.querySelectorAll("div, span")].filter(
    e => (e.innerText || "").trim() === "请选择合集" && e.getBoundingClientRect().width > 20
  );
  els.sort((a, b) => a.innerHTML.length - b.innerHTML.length);
  const el = els[0];
  if (!el) return null;
  el.scrollIntoView({{ block: "center" }});
  const r = el.getBoundingClientRect();
  return {{ x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }};
}});
if (colPos) {{
  await dy.mouse.click(colPos.x, colPos.y);
  await dy.waitForFunction(
    () => [...document.querySelectorAll(".semi-portal div, .semi-portal li, .semi-select-option")].some(
      e => e.getBoundingClientRect().width > 10 && (e.innerText || "").includes("老雷拆暗账")
    ),
    undefined,
    {{ timeout: 6000 }}
  ).catch(() => {{}});
  const optPos = await dy.evaluate(() => {{
    const opts = [...document.querySelectorAll(".semi-portal div, .semi-portal li, .semi-select-option")].filter(
      e => e.getBoundingClientRect().width > 10 && (e.innerText || "").includes("老雷拆暗账") && (e.innerText || "").trim().length < 30
    );
    opts.sort((a, b) => a.innerHTML.length - b.innerHTML.length);
    const o = opts[0];
    if (!o) return null;
    const r = o.getBoundingClientRect();
    return {{ x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }};
  }});
  if (optPos) {{
    await dy.mouse.click(optPos.x, optPos.y);
    await new Promise(r => setTimeout(r, 500));
  }}
}}

async function uploadCover(isVertical, filePath) {{
  if (!filePath) return;
  const labelText = isVertical ? "竖封面3:4" : "横封面4:3";

  // Wait for Douyin to finish generating initial cover thumbnails (90x120 portrait & 160x120 landscape)
  await dy.waitForFunction(
    (vert) => {{
      const coverRow = [...document.querySelectorAll("div, span")].find(e => (e.innerText || "").trim() === "设置封面");
      const scope = (coverRow && coverRow.parentElement) ? coverRow.parentElement : document.body;
      return [...scope.querySelectorAll("img")].some(im => {{
        const r = im.getBoundingClientRect();
        return vert ? (r.width >= 75 && r.width <= 110 && r.height > r.width) : (r.width >= 130 && r.width > r.height);
      }});
    }},
    isVertical,
    {{ timeout: 30000 }}
  );

  const thumbInfo = await dy.evaluate((vert) => {{
    const coverRow = [...document.querySelectorAll("div, span")].find(e => (e.innerText || "").trim() === "设置封面");
    const scope = (coverRow && coverRow.parentElement) ? coverRow.parentElement : document.body;
    const im = [...scope.querySelectorAll("img")].find(el => {{
      const r = el.getBoundingClientRect();
      return vert ? (r.width >= 75 && r.width <= 110 && r.height > r.width) : (r.width >= 130 && r.width > r.height);
    }});
    if (!im) return null;
    im.scrollIntoView({{ block: "center" }});
    const r = im.getBoundingClientRect();
    return {{
      x: Math.round(r.left + r.width / 2),
      y: Math.round(r.top + r.height / 2),
      oldSrc: (im.src || "").split("?")[0]
    }};
  }}, isVertical);
  if (!thumbInfo) throw new Error("未找到封面缩略图入口: " + labelText);

  await dy.mouse.move(thumbInfo.x, thumbInfo.y, {{ label: "hover " + labelText }});
  await dy.mouse.click(thumbInfo.x, thumbInfo.y, {{ label: "open " + labelText }});

  // Wait for Semi UI modal entrance animation AND canvas initialization ("完成" exists on both publish & edit modals)
  await dy.waitForFunction(
    () => {{
      const dlg = document.querySelector("[role=dialog]");
      if (!dlg) return false;
      const btns = [...dlg.querySelectorAll("button")].filter(b => (b.innerText || "").trim() === "完成" && b.getBoundingClientRect().width > 0);
      const doneBtn = btns[btns.length - 1];
      return doneBtn && !doneBtn.disabled && doneBtn.getBoundingClientRect().height >= 28;
    }},
    undefined,
    {{ timeout: 20000 }}
  );

  // Click visible "+ 上传封面" button via native FileChooser (works identically for 3:4 vertical and 4:3 horizontal)
  const upBtn = await dy.evaluate(() => {{
    const dlg = document.querySelector("[role=dialog]");
    if (!dlg) return null;
    const els = [...dlg.querySelectorAll("div, span, button")].filter(el => {{
      const t = (el.innerText || "").replace(/\\s+/g, "");
      const r = el.getBoundingClientRect();
      return t === "上传封面" && r.width > 40 && r.width < 180 && r.height > 30 && r.height < 130;
    }});
    if (!els.length) return null;
    els[els.length - 1].scrollIntoView({{ block: "center" }});
    const r = els[els.length - 1].getBoundingClientRect();
    return {{ x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }};
  }});
  if (!upBtn) throw new Error("封面弹窗未找到「+ 上传封面」按钮: " + labelText);

  const chooserPromise = dy.waitForFileChooser({{ timeout: 10000 }});
  await dy.mouse.click(upBtn.x, upBtn.y, {{ label: "click + 上传封面 for " + labelText }});
  const chooser = await chooserPromise;
  await chooser.setFiles(filePath);

  // Wait for FileReader + WebGL/2D canvas to render the uploaded image ("完成" is already !disabled from default frame)
  await new Promise(r => setTimeout(r, 2500));

  // Scroll "完成" into viewport (on 685px-tall viewports, modal bottom sits at y~722 outside viewport!) before clicking
  const donePos = await dy.evaluate(() => {{
    const dlg = document.querySelector("[role=dialog]");
    if (!dlg) return null;
    const btns = [...dlg.querySelectorAll("button")].filter(
      x => (x.innerText || "").trim() === "完成" && !x.disabled && x.getBoundingClientRect().width > 0
    );
    const btn = btns[btns.length - 1];
    if (!btn) return null;
    btn.scrollIntoView({{ block: "center" }});
    const r = btn.getBoundingClientRect();
    return {{ x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }};
  }});
  if (!donePos) throw new Error("封面弹窗未找到可用「完成」按钮: " + labelText);

  await dy.mouse.click(donePos.x, donePos.y, {{ label: "click 完成 for " + labelText }});
  // On fresh publish page, clicking 完成 on 竖封面3:4 pops up secondary "设置横封面获更多流量 [暂不设置]" modal; dismiss it cleanly
  for (let k = 0; k < 40; k++) {{
    await new Promise(r => setTimeout(r, 500));
    const state = await dy.evaluate(() => {{
      const dlgs = [...document.querySelectorAll("[role=dialog]")];
      if (!dlgs.length) return {{ closed: true }};
      const skipBtns = [...document.querySelectorAll("[role=dialog] button")].filter(
        b => (b.innerText || "").trim() === "暂不设置" && b.getBoundingClientRect().width > 0
      );
      const sb = skipBtns[skipBtns.length - 1];
      if (!sb) return {{ closed: false, skip: null }};
      sb.scrollIntoView({{ block: "center" }});
      const r = sb.getBoundingClientRect();
      return {{ closed: false, skip: {{ x: Math.round(r.left + r.width / 2), y: Math.round(r.top + r.height / 2) }} }};
    }});
    if (state.closed) break;
    if (state.skip) {{
      await dy.mouse.click(state.skip.x, state.skip.y, {{ label: "dismiss 设置横封面获更多流量 prompt" }});
    }}
  }}
  await dy.waitForFunction(() => !document.querySelector("[role=dialog]"), undefined, {{ timeout: 10000 }});

  // Assert the publish form thumbnail IMG src actually mounted & updated on TOS before proceeding
  await dy.waitForFunction(
    (arg) => {{
      const coverRow = [...document.querySelectorAll("div, span")].find(e => (e.innerText || "").trim() === "设置封面");
      const scope = (coverRow && coverRow.parentElement) ? coverRow.parentElement : document.body;
      const im = [...scope.querySelectorAll("img")].find(el => {{
        const r = el.getBoundingClientRect();
        return arg.vert ? (r.width >= 75 && r.width <= 110 && r.height > r.width) : (r.width >= 130 && r.width > r.height);
      }});
      const cur = im ? (im.src || "").split("?")[0] : "";
      return cur.startsWith("http") && (!arg.oldSrc || cur !== arg.oldSrc);
    }},
    {{ vert: isVertical, oldSrc: thumbInfo.oldSrc }},
    {{ timeout: 15000 }}
  );
}}

const c9 = {json.dumps(c9x16)};
const c16 = {json.dumps(c16x9)};
if (c9) {{
  await uploadCover(true, c9);
}}
if (c16) {{
  await uploadCover(false, c16);
}}

// Rule 1 safety assertion: NEVER select AI generation declaration
const aiDeclared = await dy.evaluate(() => {{
  const body = document.body.innerText || "";
  return body.includes("内容由AI生成") && !body.includes("请选择自主声明");
}});
if (aiDeclared) throw new Error("检测到意外勾选AI声明，已自动拦截发布");

// Ensure video upload finished 100% before clicking 发布
await dy.waitForFunction(
  () => {{
    const t = document.body.innerText || "";
    return t.includes("重新上传") || t.includes("上传成功");
  }},
  undefined,
  {{ timeout: 90000 }}
);

await dy.click('loc=role:button[name="发布"]');
await dy.waitForFunction(
  () => location.href.includes("/content/manage") || (document.body.innerText || "").includes("发布成功"),
  undefined,
  {{ timeout: 45000 }}
);
console.log("PUBLISHED_OK");
"""
        r2 = run_ego(js_fill_and_submit, timeout_s=180)
        if r2.returncode != 0 or "PUBLISHED_OK" not in r2.stdout:
            raise RuntimeError(f"封面/提交阶段失败: {extract_ego_error(r2, '提交失败')}")

        # Stage 3: Locate live video URL on profile & post natural starter comment
        update_job(sid, status="publishing", stage="3/4 抖音已发布成功！正在获取线上链接并写入自然首评...")
        title_key = dy_title[:8]
        video_url = ""
        js_comment = f"""
const task = await useTaskSpace({json.dumps(space_name)});
const dy = task.page("p1");
const kw = {json.dumps(title_key, ensure_ascii=False)};
let hit = null;
for (let round = 0; round < 4 && !hit; round++) {{
  await dy.goto("https://www.douyin.com/user/self?showTab=post");
  await dy.waitForFunction(
    (k) => [...document.querySelectorAll('a[href*="/video/"]')].some(a => (a.innerText || "").includes(k)),
    kw,
    {{ timeout: 15000 }}
  ).catch(() => {{}});
  hit = await dy.evaluate((k) => {{
    const links = [...document.querySelectorAll('a[href*="/video/"]')].map(a => ({{
      href: a.href.split("?")[0],
      text: (a.innerText || "").trim(),
    }}));
    return links.find(x => x.text.includes(k)) || null;
  }}, kw);
  if (!hit) await new Promise(r => setTimeout(r, 4000));
}}
if (hit && hit.href) {{
  console.log("LIVE_VIDEO_URL=" + hit.href);
  const cmt = {json.dumps(pinned_comment, ensure_ascii=False)};
  if (cmt) {{
    await dy.goto(hit.href);
    await dy.waitForFunction(
      () => (document.body.innerText || "").includes("留下你的精彩评论") || !!document.querySelector("div.comment-input-inner-container"),
      undefined,
      {{ timeout: 25000 }}
    );
    await dy.click("css=div.comment-input-inner-container");
    await dy.waitForSelector('css=div.comment-input-inner-container div[contenteditable="true"]', {{ timeout: 8000 }});
    await dy.keyboard.paste(cmt);
    await dy.keyboard.press("Enter");
    await dy.waitForFunction(
      (frag) => {{
        const items = [...document.querySelectorAll('[data-e2e="comment-item"], div')];
        return items.some(el => !el.closest('.comment-input-inner-container') && (el.innerText || "").includes(frag));
      }},
      cmt.slice(0, 10),
      {{ timeout: 15000 }}
    ).catch(() => {{}});
    await new Promise(r => setTimeout(r, 2000));
  }}
}}
"""
        r3 = run_ego(js_comment, timeout_s=100)
        for ln in (r3.stdout or "").splitlines():
            if ln.startswith("LIVE_VIDEO_URL="):
                video_url = ln.split("=", 1)[1].strip()

        # Always close temporary ego-browser TaskSpace cleanly
        run_ego(f'const task = await useTaskSpace({json.dumps(space_name)}); await task.finish({{ keep: [] }});', timeout_s=20)

        # Stage 4: Update schemes_data.json -> published, rebuild cloud_dist & git push
        update_job(sid, status="publishing", stage="4/4 正在回写线上状态并同步审片台...")
        fresh = json.loads(SCHEMES_PATH.read_text(encoding="utf-8"))
        for item in fresh.get("schemes", []):
            if item.get("id") == sid:
                item.setdefault("douyin_meta", {})["status"] = "published"
                item["douyin_meta"]["published_at"] = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if video_url:
                    item["douyin_meta"]["published_url"] = video_url
        SCHEMES_PATH.write_text(json.dumps(fresh, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")

        done_msg = f"✓ 已发布至抖音{(' · ' + video_url) if video_url else ''}"
        update_job(sid, status="published", stage=done_msg, published_url=video_url)

        subprocess.run([sys.executable, str(BUILD_DIST_PY)], cwd=str(ROOT), check=False, env=LAUNCH_ENV)
        subprocess.run(["git", "-C", str(ROOT), "add", "review_studio/schemes_data.json", "review_studio/revision_jobs.json"], check=False, env=LAUNCH_ENV)
        subprocess.run(["git", "-C", str(ROOT), "commit", "-m", f"chore(publish): mark scheme_{sid} as published on Douyin"], check=False, env=LAUNCH_ENV)
        subprocess.run(["git", "-C", str(ROOT), "push", "origin", "main"], check=False, env=LAUNCH_ENV)
        notify_macos(f"{scheme.get('short_name', sid)} 发布完成", done_msg)
        return 0

    except Exception as exc:
        try:
            run_ego(f'const task = await useTaskSpace({json.dumps(space_name)}); await task.finish({{ keep: [] }});', timeout_s=15)
        except Exception:
            pass
        err_msg = f"抖音发布失败: {str(exc)[:160]}"
        update_job(sid, status="error", stage=err_msg)
        notify_macos(f"{scheme.get('short_name', sid)} 发布异常", err_msg)
        print(err_msg, file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
