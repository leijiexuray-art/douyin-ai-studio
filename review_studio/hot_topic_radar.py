#!/usr/bin/env python3
"""Zero-Antigravity-Quota 10-Minute Blockbuster AI/Business Hot-Topic Radar & Email Approval Loop.

Architecture:
  - Runs every 10 minutes via macOS launchd (0 Antigravity tokens consumed).
  - Uses GEMINI_API_KEY + Google Search grounding (gemini-2.5-flash) to scan the last 24h for
    tier-1 blockbuster events strictly within '老雷拆暗账' scope (major flagship model launches by
    OpenAI/Google/Anthropic/Alibaba/DeepSeek/ByteDance/Meta/xAI, >=50% API price cuts, Nvidia/compute
    supply shocks, central bank / SEC / multi-billion capital bombshells).
  - Filters out all routine/minor news (only score >= 9 and is_blockbuster=true pass).
  - Sends approval email to leijiexuray@gmail.com via official `gmail` CLI (or Gmail API) and polls
    thread replies every 10 minutes:
      * Reply '可以做' -> triggers immediate episode synthesis & Gemini Carbon cloud render dispatch.
      * Reply '不要做' -> marks rejected permanently.
  - Daily 17:30 fallback: if no blockbuster was approved today, queues the next systematic evergreen
    scheme (B -> C -> D -> E) so the daily 18:30-20:30 cadence never breaks.
"""
from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
STATE_PATH = BASE_DIR / "radar_state.json"
NOTIFY_EMAIL = "leijiexuray@gmail.com"
EVERGREEN_QUEUE = ["B", "C", "D", "E"]

sys.path.insert(0, str(BASE_DIR))
import server as rs  # noqa: E402


def load_state() -> dict:
    return rs.read_json(STATE_PATH, {
        "seen_ids": [],
        "pending_approvals": {},   # topic_id -> {title, hook_3s, angle, thread_id, sent_at, status}
        "published_evergreen": ["A"],
        "last_daily_fallback_date": "",
        "last_scan_at": "",
    })


def save_state(st: dict) -> None:
    rs.write_json(STATE_PATH, st)


def curl_gemini_grounding(prompt: str) -> dict:
    key = rs.get_gemini_api_key()
    if not key:
        raise RuntimeError("Missing GEMINI_API_KEY in review_studio/.env.local")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.5-flash:generateContent?key={key}"
    payload = {
        "contents": [{"parts": [{"text": prompt}]}],
        "tools": [{"google_search": {}}],
        "generationConfig": {"temperature": 0.2},
    }
    tmp = Path("/tmp/_radar_payload.json")
    tmp.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
    proxy_args = ["--proxy", "http://127.0.0.1:7897"] if _port_open(7897) else []
    proc = subprocess.run(
        ["curl", "-sS", "--max-time", "60", *proxy_args,
         "-X", "POST", "-H", "Content-Type: application/json",
         "--data-binary", f"@{tmp}", "--config", "-"],
        input=f'url = "{url}"\n',
        text=True,
        capture_output=True,
        check=True,
    )
    return json.loads(proc.stdout)


def _port_open(port: int) -> bool:
    import socket
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.3)
        return s.connect_ex(("127.0.0.1", port)) == 0


def find_gmail_cli() -> str | None:
    for p in (
        shutil.which("gmail"),
        str(Path.home() / ".local/bin/gmail"),
        "/opt/homebrew/bin/gmail",
    ):
        if p and os.path.exists(p):
            return p
    return None


def send_gmail(subject: str, body: str) -> str:
    cli = find_gmail_cli()
    if not cli:
        raise RuntimeError("gmail CLI not installed yet; install Gmail plugin in Antigravity.")
    proc = subprocess.run(
        [cli, "send", "--to", NOTIFY_EMAIL, "--subject", subject, "--body", body, "--json"],
        text=True,
        capture_output=True,
        check=True,
    )
    try:
        data = json.loads(proc.stdout)
        return data.get("threadId") or data.get("id") or ""
    except Exception:
        return proc.stdout.strip()[:64]


def check_gmail_replies(st: dict) -> list[dict]:
    """Poll pending threads for user's reply ('可以做' or '不要做')."""
    cli = find_gmail_cli()
    if not cli:
        return []
    approved_now = []
    for tid, item in list(st["pending_approvals"].items()):
        if item.get("status") != "pending":
            continue
        query = f'subject:"#{tid}"'
        proc = subprocess.run(
            [cli, "search", "--query", query, "--json"],
            text=True,
            capture_output=True,
            check=False,
        )
        if proc.returncode != 0:
            continue
        txt = proc.stdout
        if "不要做" in txt or "不做" in txt:
            item["status"] = "rejected"
            item["decided_at"] = datetime.now().isoformat(timespec="seconds")
            print(f"[Radar] Topic #{tid} REJECTED by user email reply.")
        elif "可以做" in txt:
            item["status"] = "approved"
            item["decided_at"] = datetime.now().isoformat(timespec="seconds")
            approved_now.append({"topic_id": tid, **item})
            print(f"[Radar] Topic #{tid} APPROVED by user email reply!")
    return approved_now


def scan_blockbuster_news(seen_titles: list[str]) -> list[dict]:
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    prompt = f"""当前时间：{today}（北京时间）。你是抖音财经科技账号「老雷拆暗账」的总编雷达。
请联网检索过去 12 小时内全球与中国刚刚突发的最重磅 AI / 科技商业新闻，严格按以下标准筛选：
1. 【账号范围与重磅门槛（缺一不可）】：
   - 必须是头部大厂（OpenAI、Google、Anthropic、阿里、DeepSeek、字节、腾讯、Meta、英伟达、xAI、微软、苹果）正式发布新一代旗舰大模型/颠覆性产品、API价格腰斩级价格战、百亿美元级算力/并购/表外资本暗账，或央行/SEC/监管层罕见点名警告。
   - 一般性行业资讯、小版本更新、普通融资传闻、泛科技鸡汤一律直接过滤，返回空数组 []！宁缺毋滥（score 必须 >= 9 才可入选）。
   - 排除已处理过的话题：{json.dumps(seen_titles[-20:], ensure_ascii=False)}
2. 只输出纯 JSON 数组（无 markdown 代码块包裹），每项格式：
[
  {{
    "event_key": "唯一英文短标识，如 deepseek_v4_launch_202612",
    "score": 9.5,
    "is_blockbuster": true,
    "headline": "新闻一手事实标题（含具体日期与主体）",
    "hook_3s": "黄金前3秒反常识暴击开场白（一句抓死观众）",
    "ledger_angle": "老雷拆暗账核心利益闭环与普通人避坑/红利切入点（80字内）",
    "source": "权威信源名称与发布时间"
  }}
]"""
    resp = curl_gemini_grounding(prompt)
    parts = resp.get("candidates", [{}])[0].get("content", {}).get("parts", [])
    raw_text = "".join(p.get("text", "") for p in parts).strip()
    if "```" in raw_text:
        raw_text = raw_text.split("```")[1]
        if raw_text.startswith("json"):
            raw_text = raw_text[4:]
    start = raw_text.find("[")
    end = raw_text.rfind("]")
    if start == -1 or end == -1:
        return []
    items = json.loads(raw_text[start:end + 1])
    return [x for x in items if x.get("is_blockbuster") and float(x.get("score", 0)) >= 9.0]


def trigger_approved_topic(topic: dict) -> None:
    queue_file = BASE_DIR / "approved_hot_topic_queue.json"
    q = rs.read_json(queue_file, [])
    q.append(topic)
    rs.write_json(queue_file, q)
    rs.send_macos_notification(
        "老雷拆暗账 · 邮件已拍板开拍",
        f"选题 #{topic['topic_id']}",
        topic["headline"][:60],
    )


def check_daily_fallback(st: dict) -> None:
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    if now.hour < 17 or (now.hour == 17 and now.minute < 30):
        return
    if st.get("last_daily_fallback_date") == today_str:
        return
    # Check if any blockbuster was approved today
    approved_today = any(
        v.get("status") == "approved" and str(v.get("decided_at", "")).startswith(today_str)
        for v in st.get("pending_approvals", {}).values()
    )
    st["last_daily_fallback_date"] = today_str
    if approved_today:
        return
    next_scheme = next((s for s in EVERGREEN_QUEUE if s not in st.get("published_evergreen", [])), None)
    if not next_scheme:
        return
    subj = f"[老雷日更节奏兜底 · {today_str}] 今日无9分爆炸性突发，建议18:30按序发库存方案 {next_scheme}"
    body = (
        f"老雷你好：\n\n截至今日 {now.strftime('%H:%M')}，全网暂无达到 9/10 重磅门槛的突发大模型/算力资本大事件。\n"
        f"按日更系统节奏，今晚 18:30–20:30 档期建议直接发布已备好的精品库存【方案 {next_scheme}】。\n\n"
        f"回复本邮件「可以做」即可自动为你全平台定时/直发方案 {next_scheme}；回复「不要做」则今日休更。"
    )
    try:
        tid = f"fallback_{today_str}_{next_scheme}"
        thread_id = send_gmail(subj, body)
        st["pending_approvals"][tid] = {
            "headline": f"库存方案 {next_scheme} 日更兜底发布",
            "scheme_id": next_scheme,
            "thread_id": thread_id,
            "sent_at": now.isoformat(timespec="seconds"),
            "status": "pending",
        }
    except Exception as exc:
        print(f"[Radar] Fallback email note: {exc}")


def run_once() -> None:
    st = load_state()
    st["last_scan_at"] = datetime.now().isoformat(timespec="seconds")

    # 1. Poll user email replies first
    for approved in check_gmail_replies(st):
        trigger_approved_topic(approved)

    # 2. Scan breaking blockbuster news
    seen_titles = [v.get("headline", "") for v in st["pending_approvals"].values()]
    try:
        hits = scan_blockbuster_news(seen_titles)
    except Exception as exc:
        print(f"[Radar] Grounding scan error: {exc}")
        hits = []

    for hit in hits:
        ekey = hit.get("event_key") or hashlib.md5(hit["headline"].encode()).hexdigest()[:10]
        if ekey in st["seen_ids"]:
            continue
        tid = hashlib.md5(ekey.encode()).hexdigest()[:6].upper()
        subj = f"[老雷热点雷达 · 待拍板 #{tid}] {hit['headline']}"
        body = (
            f"检测到重磅突发选题（重磅度 {hit.get('score')}/10）：\n\n"
            f"【事件】{hit['headline']}\n"
            f"【信源】{hit.get('source', '')}\n"
            f"【黄金前3秒钩子】{hit.get('hook_3s', '')}\n"
            f"【暗账拆解切口】{hit.get('ledger_angle', '')}\n\n"
            f"👉 直接回复本邮件「可以做」：立即启动克隆原声合成 + Gemini Carbon 云端双画幅（9:16 + B站16:9）出片；\n"
            f"👉 直接回复本邮件「不要做」：永久忽略该话题。"
        )
        try:
            thread_id = send_gmail(subj, body)
            st["seen_ids"].append(ekey)
            st["pending_approvals"][tid] = {
                **hit,
                "thread_id": thread_id,
                "sent_at": datetime.now().isoformat(timespec="seconds"),
                "status": "pending",
            }
            print(f"[Radar] Sent blockbuster alert #{tid}: {hit['headline']}")
        except Exception as exc:
            print(f"[Radar] Pending Gmail plugin setup to send #{tid} ({hit['headline']}): {exc}")

    # 3. Daily 17:30 systematic fallback check
    check_daily_fallback(st)
    save_state(st)


if __name__ == "__main__":
    run_once()
