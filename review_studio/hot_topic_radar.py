#!/usr/bin/env python3
"""Zero-Antigravity-Quota 10-Minute Blockbuster AI/Business Hot-Topic Radar & Email Approval Loop.

Architecture:
  - Runs every 10 minutes via macOS launchd (0 Antigravity tokens consumed).
  - Uses GEMINI_API_KEY + Google Search grounding (gemini-2.5-flash) to scan the last 12h for
    tier-1 blockbuster events strictly within '老雷拆暗账' scope (score >= 9.0, is_blockbuster=true).
  - Sends approval email to leijiexuray@gmail.com via standard Gmail SMTP (smtp.gmail.com:587 STARTTLS)
    and polls replies every 10 minutes via Gmail IMAP (imap.gmail.com:993 SSL), tunneling cleanly
    through Clash local proxy 127.0.0.1:7897 using GMAIL_APP_PASSWORD from review_studio/.env.local.
  - Reply actions:
      * Reply '可以做' -> writes to approved_hot_topic_queue.json & fires macOS notification + auto-trigger.
      * Reply '不要做' -> marks rejected permanently.
  - Daily 17:30 fallback: if no blockbuster was approved today, emails a reminder to publish the next
    systematic evergreen scheme (B -> C -> D -> E) so the daily 18:30-20:30 cadence never breaks.
"""
from __future__ import annotations

import email
from email.header import decode_header
from email.message import EmailMessage
import hashlib
import imaplib
import json
import os
import smtplib
import socket
import ssl
import subprocess
import sys
from datetime import datetime
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
REPO_ROOT = BASE_DIR.parent
STATE_PATH = BASE_DIR / "radar_state.json"
ENV_LOCAL_PATH = BASE_DIR / ".env.local"
NOTIFY_EMAIL = "jesse_ray34@163.com"
EVERGREEN_QUEUE = ["B", "C", "D", "E"]
PROXY_HOST, PROXY_PORT = "127.0.0.1", 7897

sys.path.insert(0, str(BASE_DIR))
import server as rs  # noqa: E402


def get_env_var(name: str) -> str:
    val = os.environ.get(name, "").strip()
    if val:
        return val
    if ENV_LOCAL_PATH.exists():
        for line in ENV_LOCAL_PATH.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            if k.strip() == name:
                return v.strip().strip('"').strip("'").replace(" ", "")
    return ""


def _port_open(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.4)
        return s.connect_ex((PROXY_HOST, port)) == 0


def _open_tunnel_socket(host: str, port: int, timeout: float = 20.0) -> socket.socket:
    if _port_open(PROXY_PORT):
        sock = socket.create_connection((PROXY_HOST, PROXY_PORT), timeout=timeout)
        req = f"CONNECT {host}:{port} HTTP/1.1\r\nHost: {host}:{port}\r\n\r\n".encode("ascii")
        sock.sendall(req)
        buf = b""
        while b"\r\n\r\n" not in buf:
            chunk = sock.recv(1024)
            if not chunk:
                sock.close()
                raise ConnectionError(f"Proxy closed during CONNECT to {host}:{port}")
            buf += chunk
        status_line = buf.split(b"\r\n", 1)[0].decode("ascii", errors="replace")
        if " 200 " not in status_line:
            sock.close()
            raise ConnectionError(f"Proxy CONNECT failed: {status_line}")
        return sock
    return socket.create_connection((host, port), timeout=timeout)


class ProxiedSMTP(smtplib.SMTP):
    def _get_socket(self, host: str, port: int, timeout: float):
        return _open_tunnel_socket(host, port, timeout)


class ProxiedIMAP4_SSL(imaplib.IMAP4_SSL):
    def _create_socket(self, timeout):
        raw = _open_tunnel_socket(self.host, self.port, timeout or 20.0)
        return self.ssl_context.wrap_socket(raw, server_hostname=self.host)


def send_gmail(subject: str, body: str) -> str:
    app_pw = get_env_var("GMAIL_APP_PASSWORD")
    if not app_pw:
        raise RuntimeError("Missing GMAIL_APP_PASSWORD in review_studio/.env.local")
    msg = EmailMessage()
    msg["From"] = f"老雷拆暗账热点雷达 <{NOTIFY_EMAIL}>"
    msg["To"] = NOTIFY_EMAIL
    msg["Subject"] = subject
    msg.set_content(body)

    ctx = ssl.create_default_context()
    with ProxiedSMTP("smtp.gmail.com", 587, timeout=25) as smtp:
        smtp.ehlo()
        smtp.starttls(context=ctx)
        smtp.ehlo()
        smtp.login(NOTIFY_EMAIL, app_pw)
        smtp.send_message(msg)
    return subject


def _decode_mime_words(s: str) -> str:
    if not s:
        return ""
    out = []
    for part, enc in decode_header(s):
        if isinstance(part, bytes):
            out.append(part.decode(enc or "utf-8", errors="replace"))
        else:
            out.append(part)
    return "".join(out)


def _extract_plain_body(msg: email.message.Message) -> str:
    if msg.is_multipart():
        for part in msg.walk():
            ctype = part.get_content_type()
            disp = str(part.get("Content-Disposition") or "")
            if ctype == "text/plain" and "attachment" not in disp:
                payload = part.get_payload(decode=True) or b""
                charset = part.get_content_charset() or "utf-8"
                return payload.decode(charset, errors="replace")
    else:
        payload = msg.get_payload(decode=True) or b""
        charset = msg.get_content_charset() or "utf-8"
        return payload.decode(charset, errors="replace")
    return ""


def check_gmail_replies(st: dict) -> list[dict]:
    """Poll INBOX via IMAP for user replies ('可以做' or '不要做') on pending #TID threads."""
    app_pw = get_env_var("GMAIL_APP_PASSWORD")
    if not app_pw:
        return []
    pending = {tid: v for tid, v in st.get("pending_approvals", {}).items() if v.get("status") == "pending"}
    if not pending:
        return []

    approved_now = []
    ctx = ssl.create_default_context()
    with ProxiedIMAP4_SSL("imap.gmail.com", 993, ssl_context=ctx) as imap:
        imap.login(NOTIFY_EMAIL, app_pw)
        imap.select("INBOX")
        typ, data = imap.search(None, "ALL")
        if typ != "OK" or not data or not data[0]:
            return []
        # Check last 40 messages in INBOX for speed
        msg_ids = data[0].split()[-40:]
        for mid in reversed(msg_ids):
            t2, mdata = imap.fetch(mid, "(RFC822)")
            if t2 != "OK" or not mdata or not isinstance(mdata[0], tuple):
                continue
            msg = email.message_from_bytes(mdata[0][1])
            subj = _decode_mime_words(msg.get("Subject", ""))
            # Only consider reply emails (Re: / 回复:)
            if not any(subj.lower().startswith(p) for p in ("re:", "回复:", "回复：")):
                continue
            for tid, item in pending.items():
                if item.get("status") != "pending":
                    continue
                if f"#{tid}" not in subj:
                    continue
                # Extract only the newly typed top reply (before quoted '>' or 'On ... wrote:')
                full_body = _extract_plain_body(msg)
                top_lines = []
                for ln in full_body.splitlines():
                    s_ln = ln.strip()
                    if s_ln.startswith(">") or "wrote:" in s_ln or "写道：" in s_ln or "老雷拆暗账热点雷达" in s_ln:
                        break
                    top_lines.append(s_ln)
                reply_text = "\n".join(top_lines)
                if "不要做" in reply_text or "不做" in reply_text:
                    item["status"] = "rejected"
                    item["decided_at"] = datetime.now().isoformat(timespec="seconds")
                    print(f"[Radar] Topic #{tid} REJECTED by email reply.")
                elif "可以做" in reply_text:
                    item["status"] = "approved"
                    item["decided_at"] = datetime.now().isoformat(timespec="seconds")
                    approved_now.append({"topic_id": tid, **item})
                    print(f"[Radar] Topic #{tid} APPROVED by email reply!")
    return approved_now


def load_state() -> dict:
    return rs.read_json(STATE_PATH, {
        "seen_ids": [],
        "pending_approvals": {},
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
    proxy_args = ["--proxy", f"http://{PROXY_HOST}:{PROXY_PORT}"] if _port_open(PROXY_PORT) else []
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


def scan_blockbuster_news(seen_titles: list[str]) -> list[dict]:
    today = datetime.now().strftime("%Y-%m-%d %H:%M")
    prompt = f"""当前时间：{today}（北京时间）。你是财经科技深度调查账号「老雷拆暗账」的总编雷达。
请联网检索过去 12 小时内全球与中国刚刚突发的最重磅 AI / 科技商业新闻，严格按以下标准筛选：
1. 【账号范围与重磅门槛（缺一不可）】：
   - 必须是头部大厂（OpenAI、Google、Anthropic、阿里、DeepSeek、字节、腾讯、Meta、英伟达、xAI、微软、苹果）正式发布新一代旗舰大模型/颠覆性产品、API价格腰斩级价格战、百亿美元级算力/并购/表外资本暗账，或央行/SEC/监管层罕见点名警告。
   - 一般性行业资讯、小版本更新、普通融资传闻、泛科技软文一律直接过滤，返回空数组 []！宁缺毋滥（score 必须 >= 9.0 才可入选）。
   - 排除已处理过的话题：{json.dumps(seen_titles[-25:], ensure_ascii=False)}
2. 只输出纯 JSON 数组（无 markdown 代码块包裹），每项格式：
[
  {{
    "event_key": "唯一英文短标识，如 openai_gpt6_launch_202612",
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
        "老雷拆暗账 · 邮件已拍板「可以做」",
        f"选题 #{topic['topic_id']} 已入队",
        topic["headline"][:60],
    )
    send_gmail(
        f"[老雷热点雷达 · 已启动制作 #{topic['topic_id']}] {topic['headline']}",
        f"已收到你的「可以做」回复！\n\n选题 #{topic['topic_id']}《{topic['headline']}》已自动加入出片队列（approved_hot_topic_queue.json），将按最新 17 条规范（前3秒强钩子 + 克隆原声 emo1_lively + 风险过渡句 + 无片尾预告 + 9:16/16:9 双画幅）出片并部署审阅台。"
    )


def check_daily_fallback(st: dict) -> None:
    now = datetime.now()
    today_str = now.strftime("%Y-%m-%d")
    if now.hour < 17 or (now.hour == 17 and now.minute < 30):
        return
    if st.get("last_daily_fallback_date") == today_str:
        return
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
    tid = f"FB{now.strftime('%m%d')}{next_scheme}"
    subj = f"[老雷日更兜底 · 待拍板 #{tid}] 今日无9分爆炸性突发，建议18:30按序发库存方案 {next_scheme}"
    body = (
        f"老雷你好：\n\n截至今日 {now.strftime('%H:%M')}，全网暂无达到 9/10 重磅门槛的突发大模型/算力资本大事件。\n"
        f"按日更系统节奏，今晚 18:30–20:30 档期建议按序推进精品库存【方案 {next_scheme}】。\n\n"
        f"👉 直接回复本邮件「可以做」：确认今晚采用库存方案 {next_scheme}；\n"
        f"👉 直接回复本邮件「不要做」：今日跳过。"
    )
    try:
        send_gmail(subj, body)
        st["pending_approvals"][tid] = {
            "headline": f"库存方案 {next_scheme} 日更兜底发布",
            "scheme_id": next_scheme,
            "sent_at": now.isoformat(timespec="seconds"),
            "status": "pending",
        }
    except Exception as exc:
        print(f"[Radar] Fallback email note: {exc}")


def run_once() -> None:
    st = load_state()
    st["last_scan_at"] = datetime.now().isoformat(timespec="seconds")

    for approved in check_gmail_replies(st):
        trigger_approved_topic(approved)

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
            send_gmail(subj, body)
            st["seen_ids"].append(ekey)
            st["pending_approvals"][tid] = {
                **hit,
                "sent_at": datetime.now().isoformat(timespec="seconds"),
                "status": "pending",
            }
            print(f"[Radar] Sent blockbuster alert #{tid}: {hit['headline']}")
        except Exception as exc:
            print(f"[Radar] Email send skipped ({exc})")

    check_daily_fallback(st)
    save_state(st)


if __name__ == "__main__":
    if "--test-email" in sys.argv:
        send_gmail(
            "[老雷热点雷达 · 连通性测试 #TEST01] 10分钟重磅热点监控已就绪",
            "老雷你好！\n\n你的 10 分钟重磅 AI/商业热点雷达已连通 leijiexuray@gmail.com：\n"
            "1. 每 10 分钟联网扫描一次（仅 >=9/10 重磅新模型/腰斩价格战/资本暗雷才发信，0 消耗 Antigravity 额度）；\n"
            "2. 回复「可以做」即入队启动制作，回复「不要做」永久过滤；\n"
            "3. 若当日 17:30 前无重磅突发，自动发信提醒按序推进下一个库存方案（B -> C -> D -> E）。"
        )
        print("Test email sent successfully to", NOTIFY_EMAIL)
    else:
        run_once()
