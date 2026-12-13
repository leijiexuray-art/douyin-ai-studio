/* Controller for GitHub-MCP-Synced 5-Scheme Review & Voice Studio */
let state = { schemes: [], feedback: {}, jobs: { batch_status: "idle", schemes: {} }, rules_markdown: "", voice_profile: { recorded: false }, git: {} };
let currentId = "A";
let mediaRecorder = null;
let recordedChunks = [];
let consentRecorder = null;
let consentChunks = [];
let knownJobStatuses = {};
let pollInitialized = false;

const IS_LOCAL_HOST = location.hostname === "127.0.0.1" || location.hostname === "localhost";
const API_BASE = IS_LOCAL_HOST ? "" : "http://127.0.0.1:8765";
let localServerAlive = IS_LOCAL_HOST;
const blobUrlCache = {};
function apiUrl(path) { return API_BASE + path; }

const videoEl = document.getElementById("stageVideo");
const phCard = document.getElementById("placeholderCard");

function fmtTime(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const m = String(Math.floor(s / 60)).padStart(2, "0");
  const r = String(s % 60).padStart(2, "0");
  return `${m}:${r}`;
}

function statusLabel(st) {
  if (st === "approved") return "已确认 · 直接发布";
  if (st === "pending_review") return "✨ 已改完待复核";
  if (st === "needs_revision") return "需修改";
  return "待审核";
}

function jobStatusText(st) {
  if (st === "completed") return "✓ 已改完待复核";
  if (st === "cloud_rendering") return "⚡ 云端 Carbon 重制中";
  if (st === "syncing_drive") return "⇄ Drive 拉片质检中";
  if (st === "publishing") return "🚀 正在发布（抖/红/B站）";
  if (st === "published") return "✓ 已发布三平台";
  if (st === "error") return "⚠ 异常需排查";
  return "⏳ 已入队等待";
}

function playChime() {
  try {
    const ctx = new (window.AudioContext || window.webkitAudioContext)();
    [523.25, 659.25, 783.99].forEach((freq, idx) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.frequency.value = freq;
      osc.type = "sine";
      gain.gain.setValueAtTime(0.08, ctx.currentTime + idx * 0.08);
      gain.gain.exponentialRampToValueAtTime(0.001, ctx.currentTime + idx * 0.08 + 0.35);
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(ctx.currentTime + idx * 0.08);
      osc.stop(ctx.currentTime + idx * 0.08 + 0.36);
    });
  } catch (_) {}
}

function showToast(title, body) {
  const stack = document.getElementById("toastStack");
  if (!stack) return;
  const el = document.createElement("div");
  el.className = "toast-item";
  el.innerHTML = `<div style="font-weight:700;margin-bottom:3px;color:#34d399;">${title}</div><div>${body}</div>`;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 9000);
}

function fireDesktopNotification(title, body) {
  playChime();
  showToast(title, body);
  if ("Notification" in window && Notification.permission === "granted") {
    new Notification(title, { body });
  }
}

function checkJobTransitions(newJobs) {
  const schemesMap = (newJobs && newJobs.schemes) || {};
  if (!pollInitialized) {
    Object.keys(schemesMap).forEach((sid) => {
      knownJobStatuses[sid] = schemesMap[sid].status;
    });
    pollInitialized = true;
    return;
  }
  Object.keys(schemesMap).forEach((sid) => {
    const prev = knownJobStatuses[sid];
    const cur = schemesMap[sid].status;
    if (cur && prev !== cur) {
      knownJobStatuses[sid] = cur;
      if (cur === "completed") {
        fireDesktopNotification(
          `✓ 方案 ${sid} 云端修改已完成！`,
          schemesMap[sid].stage || "v2 高清成片已拉回工作台，请点击复核。"
        );
      }
    }
  });
}

async function fetchState() {
  let next;
  try {
    const res = await fetch(apiUrl("/api/state"));
    const ct = res.headers.get("content-type") || "";
    if (res.ok && ct.includes("application/json")) {
      next = await res.json();
      localServerAlive = true;
    }
  } catch (_) {
    if (!IS_LOCAL_HOST) localServerAlive = false;
  }
  if (!next) {
    const res = await fetch("/state.json?t=" + Date.now());
    next = await res.json();
  }
  checkJobTransitions(next.jobs);
  state = next;
  renderAll();
}

function getCurrentScheme() {
  return state.schemes.find((s) => s.id === currentId) || state.schemes[0];
}

function renderRevisionBanner() {
  const banner = document.getElementById("revisionBanner");
  const jobs = state.jobs || {};
  const map = jobs.schemes || {};
  const keys = Object.keys(map);
  if (!keys.length || jobs.batch_status === "idle") {
    banner.classList.add("hidden");
    return;
  }
  banner.classList.remove("hidden");
  const doneCount = keys.filter((k) => map[k].status === "completed").length;
  const dot = document.getElementById("revPulseDot");
  dot.className = doneCount === keys.length ? "rev-pulse done" : "rev-pulse";
  document.getElementById("revBatchTitle").textContent =
    doneCount === keys.length
      ? `✓ 全部 ${keys.length} 方案云端修改已完成（点击各方案直接复核）`
      : `云端改片实时进度（已完成 ${doneCount} / ${keys.length}）`;
  document.getElementById("revBatchSummary").textContent = jobs.summary || "";
  document.getElementById("revUpdatedAt").textContent = jobs.updated_at ? `最近心跳：${jobs.updated_at}` : "";

  const pills = document.getElementById("revPills");
  pills.innerHTML = keys.map((k) => {
    const j = map[k];
    return `
      <div class="rev-pill ${j.status || ""}" onclick="window._selectSchemeFromBanner('${k}')">
        <div class="rev-pill-top">
          <span>方案 ${k} (${j.version || "v2"})</span>
          <span>${jobStatusText(j.status)}</span>
        </div>
        <div class="rev-pill-stage">${j.stage || ""}</div>
      </div>
    `;
  }).join("");
}

window._selectSchemeFromBanner = (sid) => selectScheme(sid);

function renderSidebar() {
  const list = document.getElementById("schemeList");
  list.innerHTML = "";
  let approved = 0;
  let readyCount = 0;
  state.schemes.forEach((s) => {
    if (s.douyin_meta.status === "approved") approved++;
    if (s.video_url) readyCount++;
    const btn = document.createElement("button");
    btn.className = `scheme-item ${s.id === currentId ? "active" : ""}`;
    const items = state.feedback[s.id] || [];
    const pendingCnt = items.filter((x) => x.status !== "resolved").length;
    const fbSummary = items.length
      ? (pendingCnt ? ` · ${pendingCnt}条待改` : ` · ${items.length}条已修`)
      : "";
    btn.innerHTML = `
      <div class="scheme-item-top">
        <span>${s.short_name}</span>
        <span class="status-badge ${s.douyin_meta.status}">${statusLabel(s.douyin_meta.status)}</span>
      </div>
      <div class="scheme-item-sub">${s.tagline}${fbSummary}</div>
    `;
    btn.onclick = () => selectScheme(s.id);
    list.appendChild(btn);
  });
  document.getElementById("summaryBar").textContent =
    `成片就绪 ${readyCount} / ${state.schemes.length} · 已确认发布 ${approved}`;
}

function renderPlayer() {
  const s = getCurrentScheme();
  if (!s) return;
  document.getElementById("durationLabel").textContent = s.duration_label || "1080×1920 60fps";
  if (s.video_url) {
    phCard.classList.add("hidden");
    videoEl.classList.remove("hidden");
    const desiredKey = (localServerAlive ? "local:" : "cf:") + s.video_url;
    if (videoEl.getAttribute("data-src") !== desiredKey) {
      videoEl.setAttribute("data-src", desiredKey);
      if (localServerAlive) {
        videoEl.src = apiUrl(s.video_url);
        videoEl.load();
      } else if (blobUrlCache[s.video_url]) {
        videoEl.src = blobUrlCache[s.video_url];
        videoEl.load();
      } else {
        // Cloudflare Pages serves HTTP 200 without Range; load as Blob URL so seeking works 100%
        videoEl.src = s.video_url;
        videoEl.load();
        fetch(s.video_url).then((r) => r.blob()).then((blob) => {
          const burl = URL.createObjectURL(blob);
          blobUrlCache[s.video_url] = burl;
          if (videoEl.getAttribute("data-src") === desiredKey) {
            const t = videoEl.currentTime || 0;
            const wasPlaying = !videoEl.paused;
            videoEl.src = burl;
            videoEl.load();
            videoEl.onloadedmetadata = () => {
              const dur = Number.isFinite(videoEl.duration) ? videoEl.duration : 0;
              if (scrubBar && dur > 0) { scrubBar.max = String(dur); scrubBar.value = String(t); }
              if (scrubDurationTag) scrubDurationTag.textContent = fmtTime(dur);
              if (t > 0 && t < dur) videoEl.currentTime = t;
              if (wasPlaying) videoEl.play().catch(() => {});
            };
          }
        }).catch(() => {});
      }
    }
  } else {
    videoEl.pause();
    videoEl.classList.add("hidden");
    phCard.classList.remove("hidden");
    document.getElementById("phTitle").textContent = `${s.short_name} · 待从 GitHub 仓库拉取 (${s.repo_path || ""})`;
    const btn = document.getElementById("phGeminiBtn");
    if (btn) btn.href = s.gemini_url || "#";
  }

  const rerenderBar = document.getElementById("rerenderBar");
  if (s.has_render_py) rerenderBar.classList.remove("hidden");
  else rerenderBar.classList.add("hidden");
}

function renderGitHubHub() {
  const g = state.git || {};
  document.getElementById("gitBranchPill").textContent = g.initialized
    ? `Git: ${g.branch}${g.remote_url ? " · 已连远端" : " · 仅本地"}`
    : "Git 未初始化";
  const remoteInput = document.getElementById("gitRemoteInput");
  if (document.activeElement !== remoteInput) {
    remoteInput.value = g.remote_url || "";
  }
  document.getElementById("gitDirtyText").textContent = g.dirty_count ? `${g.dirty_count} 项未提交` : "工作区已同步";

  const cList = document.getElementById("gitCommitsList");
  const commits = g.commits || [];
  if (!commits.length) {
    cList.innerHTML = `<li class="fb-empty">暂无提交历史</li>`;
  } else {
    cList.innerHTML = commits.map((c) => `
      <li>
        <div class="commit-info" title="${c.subject}">
          <span class="commit-hash">${c.short_hash}</span>
          <span class="commit-date">${c.date}</span>
          <span>${c.subject}</span>
        </div>
        <button class="btn-mini" onclick="rollbackTo('${c.hash}', '${c.short_hash}')">↺ 回滚</button>
      </li>
    `).join("");
  }
}

window.rollbackTo = async (hash, shortHash) => {
  if (!confirm(`确定将 episodes/ 与方案配置回滚到版本 ${shortHash} 吗？（会生成一条可撤销的回滚提交）`)) return;
  const res = await fetch(apiUrl("/api/git/rollback"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ commit_hash: hash }),
  });
  const data = await res.json();
  document.getElementById("gitSyncTip").textContent = data.ok ? `✓ 已回滚至 ${shortHash}` : `✗ ${data.error}`;
  await fetchState();
};

function renderInspector() {
  const s = getCurrentScheme();
  if (!s) return;
  const badge = document.getElementById("currentStatusBadge");
  badge.className = `status-badge ${s.douyin_meta.status}`;
  badge.textContent = statusLabel(s.douyin_meta.status);

  const srcList = document.getElementById("sourcesList");
  srcList.innerHTML = s.sources.map((x) => `<li>${x}</li>`).join("");
  const gWrap = document.getElementById("geminiLinkWrap");
  const repoTxt = s.repo_path ? `仓库目录：<code>${s.repo_path}/</code><br/>` : "";
  gWrap.innerHTML = repoTxt + (s.gemini_url
    ? `<a href="${s.gemini_url}" target="_blank">↗ 打开对应 Gemini Carbon 任务对话</a>`
    : `<span style="color:var(--muted)">等待 Carbon 经 GitHub MCP 推入</span>`);

  const titleEl = document.getElementById("metaTitle");
  const tagsEl = document.getElementById("metaTags");
  const commentEl = document.getElementById("metaComment");
  if (document.activeElement !== titleEl) titleEl.value = s.douyin_meta.title || "";
  if (document.activeElement !== tagsEl) tagsEl.value = s.douyin_meta.hashtags || "";
  if (document.activeElement !== commentEl) commentEl.value = s.douyin_meta.pinned_comment || "";
  document.getElementById("metaAiDecl").checked = !!s.douyin_meta.ai_declaration;

  const rulesEl = document.getElementById("rulesEditor");
  if (rulesEl && document.activeElement !== rulesEl) {
    rulesEl.value = state.rules_markdown || "";
  }

  const artCard = document.getElementById("articleCard");
  const artBody = document.getElementById("articleBody");
  const copyArtBtn = document.getElementById("copyArticleBtn");
  if (artCard && artBody) {
    if (s.article_markdown || s.article_url) {
      artCard.classList.remove("hidden");
      if (s.article_markdown) {
        artBody.textContent = s.article_markdown;
      } else if (artBody.dataset.url !== s.article_url) {
        artBody.dataset.url = s.article_url;
        artBody.textContent = "正在加载长文...";
        fetch(s.article_url).then((r) => r.text()).then((t) => {
          s.article_markdown = t;
          if (getCurrentScheme()?.id === s.id) artBody.textContent = t;
        }).catch(() => { artBody.textContent = "长文加载失败，请刷新重试。"; });
      }
      if (copyArtBtn) {
        copyArtBtn.onclick = async () => {
          await navigator.clipboard.writeText(artBody.textContent || "");
          copyArtBtn.textContent = "✓ 已复制";
          setTimeout(() => { copyArtBtn.textContent = "复制全文"; }, 2000);
        };
      }
    } else {
      artCard.classList.add("hidden");
    }
  }

  const fbList = document.getElementById("feedbackList");
  const items = state.feedback[s.id] || [];
  if (!items.length) {
    fbList.innerHTML = `<li class="fb-empty">暂无修改意见。观看真成片后可直接在这里提交，自动记入 Git 供云端 Carbon 读取。</li>`;
  } else {
    fbList.innerHTML = items.map((it) => {
      const resolved = it.status === "resolved";
      const badgeHtml = resolved
        ? `<span class="fb-status resolved">✓ 已修复 (${it.resolved_at || ""})</span>`
        : `<span class="fb-status pending">⏳ 云端处理中</span>`;
      const resHtml = resolved && it.resolution
        ? `<div class="fb-res">↳ ${it.resolution}</div>`
        : "";
      return `<li class="${resolved ? "resolved" : ""}"><span class="fb-time">[${it.timecode}]</span>${it.text}${badgeHtml}${resHtml}</li>`;
    }).join("");
  }

  const vp = state.voice_profile || {};
  const vBadge = document.getElementById("voiceStatusBadge");
  const vWrap = document.getElementById("voicePreviewWrap");
  if (vp.recorded && vp.url) {
    vBadge.className = "status-badge approved";
    vBadge.textContent = `已录入 ${vp.duration_sec}s`;
    vWrap.classList.remove("hidden");
    const vAudio = document.getElementById("voicePreviewAudio");
    if (vAudio.getAttribute("data-src") !== vp.url) {
      vAudio.setAttribute("data-src", vp.url);
      vAudio.src = vp.url;
    }
    document.getElementById("voiceDurText").textContent = `已标准化 (${vp.duration_sec}s)`;
  } else {
    vBadge.className = "status-badge";
    vBadge.textContent = "未录制";
    vWrap.classList.add("hidden");
  }

  const gBadge = document.getElementById("googleCloneBadge");
  const cMsg = document.getElementById("cloneStatusMsg");
  const cWrap = document.getElementById("cloneSampleWrap");
  if (vp.consent_phrase) {
    document.getElementById("consentPhraseText").textContent = vp.consent_phrase;
  }
  if (vp.clone_ready) {
    gBadge.className = "status-badge approved";
    gBadge.textContent = `✓ 已激活 (${vp.clone_mode || "gemini-3.8-flash-tts"})`;
    if (cMsg && !cMsg.dataset.busy) {
      cMsg.style.color = "#34d399";
      cMsg.textContent = "Google 专属声音复刻已就绪，可试听下方合成样片或随时换词测试。";
    }
  } else if (vp.api_key_configured) {
    gBadge.className = "status-badge pending_review";
    gBadge.textContent = "API Key 已绑定 · 待录 5 秒授权";
    if (cMsg && !cMsg.dataset.busy && vp.clone_error) {
      cMsg.style.color = "#fbbf24";
      cMsg.textContent = `上次调用提示：${vp.clone_error}`;
    }
  } else {
    gBadge.className = "status-badge";
    gBadge.textContent = "未配置 Key";
  }
  if (vp.sample_tts_url && cWrap) {
    cWrap.classList.remove("hidden");
    const cAudio = document.getElementById("cloneSampleAudio");
    if (cAudio && cAudio.getAttribute("data-src") !== vp.sample_tts_url) {
      cAudio.setAttribute("data-src", vp.sample_tts_url);
      cAudio.src = vp.sample_tts_url;
    }
    const sInp = document.getElementById("cloneStyleInput");
    if (sInp && !sInp.value && vp.default_style && document.activeElement !== sInp) {
      sInp.value = vp.default_style;
    }
  } else if (cWrap) {
    cWrap.classList.add("hidden");
  }
}

function selectScheme(id) {
  currentId = id;
  renderAll();
}

function renderAll() {
  renderRevisionBanner();
  renderSidebar();
  renderPlayer();
  renderGitHubHub();
  renderInspector();
}

function updateNotifyButtonLabel() {
  const btn = document.getElementById("enableNotifyBtn");
  if (!btn || !("Notification" in window)) return;
  if (Notification.permission === "granted") {
    btn.textContent = "🔔 桌面完成提醒已开启";
    btn.className = "btn success";
  } else if (Notification.permission === "denied") {
    btn.textContent = "🔕 浏览器通知被拦截（仍支持 Mac 系统弹窗）";
  } else {
    btn.textContent = "🔔 开启桌面完成提醒";
  }
}

document.getElementById("enableNotifyBtn").onclick = async () => {
  if ("Notification" in window) {
    await Notification.requestPermission();
  }
  updateNotifyButtonLabel();
  fireDesktopNotification("桌面完成提醒已激活", "每当 Gemini 云端完成一部修改并同步回工作台，这里与 Mac 右上角都会立即弹出通知。");
};

const scrubBar = document.getElementById("videoScrubBar");
const playPauseBtn = document.getElementById("playPauseBtn");
const scrubDurationTag = document.getElementById("scrubDurationTag");
let isScrubbing = false;

if (scrubBar) {
  scrubBar.oninput = () => {
    isScrubbing = true;
    const t = Number(scrubBar.value || 0);
    document.getElementById("currentTimeTag").textContent = `当前播放：${fmtTime(t)}`;
    if (Number.isFinite(videoEl.duration) && videoEl.duration > 0) {
      videoEl.currentTime = t;
    }
  };
  scrubBar.onchange = () => {
    const t = Number(scrubBar.value || 0);
    if (Number.isFinite(videoEl.duration) && videoEl.duration > 0) {
      videoEl.currentTime = t;
    }
    isScrubbing = false;
  };
}
if (playPauseBtn) {
  playPauseBtn.onclick = () => {
    if (videoEl.paused) videoEl.play().catch(() => {});
    else videoEl.pause();
  };
}
videoEl.onloadedmetadata = () => {
  const dur = Number.isFinite(videoEl.duration) ? videoEl.duration : 0;
  if (scrubBar && dur > 0) {
    scrubBar.max = String(dur);
    scrubBar.value = String(videoEl.currentTime || 0);
  }
  if (scrubDurationTag) scrubDurationTag.textContent = fmtTime(dur);
};
videoEl.onplay = () => { if (playPauseBtn) playPauseBtn.textContent = "⏸ 暂停"; };
videoEl.onpause = () => { if (playPauseBtn) playPauseBtn.textContent = "▶ 播放"; };
videoEl.ontimeupdate = () => {
  document.getElementById("currentTimeTag").textContent = `当前播放：${fmtTime(videoEl.currentTime)}`;
  if (scrubBar && !isScrubbing && Number.isFinite(videoEl.duration) && videoEl.duration > 0) {
    scrubBar.max = String(videoEl.duration);
    scrubBar.value = String(videoEl.currentTime);
  }
};

async function runGitSync() {
  const tip = document.getElementById("gitSyncTip");
  tip.textContent = "同步中...";
  const res = await fetch(apiUrl("/api/git/sync"), { method: "POST" });
  const data = await res.json();
  tip.textContent = data.ok ? "✓ Git 同步完成" : "⚠ 本地已提交（远端同步请检查仓库配置/权限）";
  await fetchState();
}

document.getElementById("gitSyncTopBtn").onclick = runGitSync;
document.getElementById("syncPullBtn").onclick = runGitSync;

document.getElementById("refreshStateBtn").onclick = async () => {
  await fetch(apiUrl("/api/import_downloads"), { method: "POST" });
  await fetchState();
};

document.getElementById("rerenderBtn").onclick = async () => {
  const btn = document.getElementById("rerenderBtn");
  btn.textContent = "⏳ 正在本地重跑 render.py（套用你的克隆声线）...";
  const res = await fetch(apiUrl("/api/episode/rerender"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scheme_id: currentId }),
  });
  const data = await res.json();
  btn.textContent = data.ok ? "✓ 重跑完成！已刷新视频" : `✗ 失败: ${data.error}`;
  await fetchState();
};

document.getElementById("saveRemoteBtn").onclick = async () => {
  const remote_url = document.getElementById("gitRemoteInput").value.trim();
  const res = await fetch(apiUrl("/api/git/remote"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ remote_url }),
  });
  const data = await res.json();
  document.getElementById("gitSyncTip").textContent = data.ok ? "✓ 已绑定仓库" : `✗ ${data.error}`;
  await fetchState();
};

document.getElementById("copyMcpUrlBtn").onclick = async () => {
  await navigator.clipboard.writeText("https://api.githubcopilot.com/mcp/");
  document.getElementById("gitSyncTip").textContent = "✓ 已复制 MCP 地址（无 /readonly）";
};

document.getElementById("copyDispatchBtn").onclick = async () => {
  const g = state.git || {};
  const repo = g.remote_url || "<你的 GitHub 仓库 owner/repo>";
  const s = getCurrentScheme();
  const rulesText = (state.rules_markdown || "").trim();
  const prompt = `请通过已授权的 GitHub MCP 连接我的仓库 ${repo}（main 分支）：
1. 读取 VIDEO_PRODUCTION_RULES.md、review_studio/schemes_data.json 与 review_studio/feedback.json，查看【${s.name}】的最新要求与修改意见；
2. 在云端联网核查最新实证与真实新闻/纪实图片证据，制作或精修 1080×1920 60fps 竖屏成片（严格遵循以下全局规范库）：
${rulesText}
3. 将成品 MP4 上传至 Google Drive（若超 7MB 自动分片上传），并汇报对应 Google Drive file_id。`;
  await navigator.clipboard.writeText(prompt);
  document.getElementById("gitSyncTip").textContent = `✓ 已复制方案 ${s.id} 云端派单指令（含全局规范库）`;
};

document.getElementById("insertTimeBtn").onclick = () => {
  const box = document.getElementById("feedbackInput");
  box.value = `[${fmtTime(videoEl.currentTime)}] ` + box.value;
  box.focus();
};

document.getElementById("submitFeedbackBtn").onclick = async () => {
  const box = document.getElementById("feedbackInput");
  const text = box.value.trim();
  if (!text) return;
  const add_to_global_rules = !!document.getElementById("addToGlobalRulesChk")?.checked;
  const btn = document.getElementById("submitFeedbackBtn");
  btn.disabled = true;
  try {
    const res = await fetch(apiUrl("/api/feedback"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scheme_id: currentId,
        timecode: fmtTime(videoEl.currentTime),
        text,
        add_to_global_rules,
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    box.value = "";
    showToast("✓ 已提交并派发 Carbon 修改", data.dispatched ? `方案 ${currentId} 已自动推送 GitHub 并派发 Gemini Carbon 修改，完成后将提醒您复核。` : `方案 ${currentId} 修改意见已记录并提交 Git。`);
    await fetchState();
  } catch (err) {
    showToast("⚠ 当前为静态预览页", "在线静态审核台无法直接触发本地 Carbon 派单，请在本地审阅台提交修改意见，或在对话中直接发给我。");
  } finally {
    btn.disabled = false;
  }
};

document.getElementById("appendRuleBtn").onclick = async () => {
  const inp = document.getElementById("quickRuleInput");
  const rule = inp.value.trim();
  if (!rule) return;
  await fetch(apiUrl("/api/rules"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ append_rule: rule }),
  });
  inp.value = "";
  document.getElementById("rulesSaveTip").textContent = "✓ 已追加永久新规并提交 Git";
  setTimeout(() => { document.getElementById("rulesSaveTip").textContent = ""; }, 2500);
  await fetchState();
};

document.getElementById("saveRulesBtn").onclick = async () => {
  const rules_markdown = document.getElementById("rulesEditor").value;
  await fetch(apiUrl("/api/rules"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ rules_markdown }),
  });
  document.getElementById("rulesSaveTip").textContent = "✓ 全局规范库已保存并提交 Git";
  setTimeout(() => { document.getElementById("rulesSaveTip").textContent = ""; }, 2500);
  await fetchState();
};

document.getElementById("clearFeedbackBtn").onclick = async () => {
  await fetch(apiUrl("/api/feedback/clear"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scheme_id: currentId }),
  });
  await fetchState();
};

async function saveMeta(extraStatus) {
  const payload = {
    scheme_id: currentId,
    title: document.getElementById("metaTitle").value.trim(),
    hashtags: document.getElementById("metaTags").value.trim(),
    pinned_comment: document.getElementById("metaComment").value.trim(),
    ai_declaration: document.getElementById("metaAiDecl").checked,
  };
  if (extraStatus) payload.status = extraStatus;
  await fetch(apiUrl("/api/meta"), {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  const tip = document.getElementById("metaSaveTip");
  tip.textContent = "✓ 已保存并入库";
  setTimeout(() => { tip.textContent = ""; }, 2000);
  await fetchState();
}

document.getElementById("saveMetaBtn").onclick = () => saveMeta();
document.getElementById("approveBtn").onclick = async () => {
  const btn = document.getElementById("approveBtn");
  btn.disabled = true;
  try {
    await saveMeta("approved");
    const res = await fetch(apiUrl("/api/publish"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        scheme_id: currentId,
        platforms: ["douyin", "xiaohongshu", "bilibili"],
      }),
    });
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    showToast("🚀 已确认并启动三平台发布", data.message || `方案 ${currentId} 正在自动发布至抖音（9:16）、小红书（9:16）、B站（16:9），已跳过快手。`);
    await fetchState();
  } catch (err) {
    showToast("⚠ 当前为静态预览页", "已记录确认意向，请在本机审阅台点击「确认没问题，直接发布」或直接在对话中告诉我「发吧」。");
  } finally {
    btn.disabled = false;
  }
};
document.getElementById("reviseBtn").onclick = () => saveMeta("needs_revision");

async function uploadAudioBlob(blob, ext) {
  const reader = new FileReader();
  reader.onloadend = async () => {
    await fetch(apiUrl("/api/voice/upload"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ audio_base64: reader.result, ext }),
    });
    await fetchState();
  };
  reader.readAsDataURL(blob);
}

const recordBtn = document.getElementById("recordBtn");
recordBtn.onclick = async () => {
  if (mediaRecorder && mediaRecorder.state === "recording") {
    mediaRecorder.stop();
    recordBtn.className = "btn primary";
    recordBtn.textContent = "● 开始麦克风录音";
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    recordedChunks = [];
    mediaRecorder = new MediaRecorder(stream);
    mediaRecorder.ondataavailable = (e) => { if (e.data.size > 0) recordedChunks.push(e.data); };
    mediaRecorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(recordedChunks, { type: "audio/webm" });
      await uploadAudioBlob(blob, "webm");
    };
    mediaRecorder.start();
    recordBtn.className = "btn danger";
    recordBtn.textContent = "■ 停止并保存声线";
  } catch (err) {
    alert("无法访问麦克风，请检查浏览器权限或直接点右侧上传本地录音文件。\n" + err.message);
  }
};

document.getElementById("voiceFileInput").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const ext = (file.name.split(".").pop() || "mp3").toLowerCase();
  await uploadAudioBlob(file, ext);
};

async function uploadConsentBlob(blob, ext) {
  const cMsg = document.getElementById("cloneStatusMsg");
  cMsg.dataset.busy = "1";
  cMsg.style.color = "#38bdf8";
  cMsg.textContent = "⏳ 正在上传授权声明并调用 Google Gemini 生成你的克隆音色 + 合成试听样片...";
  const reader = new FileReader();
  reader.onloadend = async () => {
    try {
      const res = await fetch(apiUrl("/api/voice/consent"), {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ audio_base64: reader.result, ext }),
      });
      const data = await res.json();
      delete cMsg.dataset.busy;
      if (data.ok) {
        cMsg.style.color = "#34d399";
        cMsg.textContent = "✓ 克隆音色生成成功！点击下方播放试听效果。";
      } else {
        cMsg.style.color = "#f43f5e";
        cMsg.textContent = `✗ ${data.error || "生成失败"}`;
      }
    } catch (err) {
      delete cMsg.dataset.busy;
      cMsg.style.color = "#f43f5e";
      cMsg.textContent = `✗ 请求失败：${err.message}`;
    }
    await fetchState();
  };
  reader.readAsDataURL(blob);
}

const recordConsentBtn = document.getElementById("recordConsentBtn");
recordConsentBtn.onclick = async () => {
  if (consentRecorder && consentRecorder.state === "recording") {
    consentRecorder.stop();
    recordConsentBtn.className = "btn primary";
    recordConsentBtn.textContent = "● 录制 5 秒授权声明并生成克隆";
    return;
  }
  try {
    const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
    consentChunks = [];
    consentRecorder = new MediaRecorder(stream);
    consentRecorder.ondataavailable = (e) => { if (e.data.size > 0) consentChunks.push(e.data); };
    consentRecorder.onstop = async () => {
      stream.getTracks().forEach((t) => t.stop());
      const blob = new Blob(consentChunks, { type: "audio/webm" });
      await uploadConsentBlob(blob, "webm");
    };
    consentRecorder.start();
    recordConsentBtn.className = "btn danger";
    recordConsentBtn.textContent = "■ 读完了，点此停止并生成克隆";
  } catch (err) {
    alert("无法访问麦克风，请检查浏览器权限或上传本地授权录音。\n" + err.message);
  }
};

document.getElementById("consentFileInput").onchange = async (e) => {
  const file = e.target.files[0];
  if (!file) return;
  const ext = (file.name.split(".").pop() || "mp3").toLowerCase();
  await uploadConsentBlob(file, ext);
};

document.getElementById("runCloneTestBtn").onclick = async () => {
  const inp = document.getElementById("cloneTestInput");
  const styleInp = document.getElementById("cloneStyleInput");
  const cMsg = document.getElementById("cloneStatusMsg");
  const btn = document.getElementById("runCloneTestBtn");
  btn.disabled = true;
  cMsg.dataset.busy = "1";
  cMsg.style.color = "#38bdf8";
  cMsg.textContent = "⏳ 正在用你的克隆真声（去口音润色）重新合成这句试听...";
  try {
    const res = await fetch(apiUrl("/api/voice/test_tts"), {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ text: inp.value.trim(), style: styleInp ? styleInp.value.trim() : undefined }),
    });
    const data = await res.json();
    delete cMsg.dataset.busy;
    if (data.ok) {
      cMsg.style.color = "#34d399";
      cMsg.textContent = "✓ 试听合成完毕！请点击上方播放器收听。";
    } else {
      cMsg.style.color = "#f43f5e";
      cMsg.textContent = `✗ ${data.error || "合成失败"}`;
    }
  } catch (err) {
    delete cMsg.dataset.busy;
    cMsg.style.color = "#f43f5e";
    cMsg.textContent = `✗ 请求失败：${err.message}`;
  } finally {
    btn.disabled = false;
  }
  await fetchState();
};

updateNotifyButtonLabel();
fetchState().then(() => selectScheme("A"));
setInterval(fetchState, 5000);
