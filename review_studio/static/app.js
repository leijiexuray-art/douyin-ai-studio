/* Controller for GitHub-MCP-Synced 5-Scheme Review & Voice Studio */
let state = { schemes: [], feedback: {}, voice_profile: { recorded: false }, git: {} };
let currentId = "A";
let mediaRecorder = null;
let recordedChunks = [];

const videoEl = document.getElementById("stageVideo");
const phCard = document.getElementById("placeholderCard");

function fmtTime(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  const m = String(Math.floor(s / 60)).padStart(2, "0");
  const r = String(s % 60).padStart(2, "0");
  return `${m}:${r}`;
}

function statusLabel(st) {
  if (st === "approved") return "已确认可传草稿";
  if (st === "needs_revision") return "需修改";
  return "待审核";
}

async function fetchState() {
  const res = await fetch("/api/state");
  state = await res.json();
  renderAll();
}

function getCurrentScheme() {
  return state.schemes.find((s) => s.id === currentId) || state.schemes[0];
}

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
    const fbCount = (state.feedback[s.id] || []).length;
    btn.innerHTML = `
      <div class="scheme-item-top">
        <span>${s.short_name}</span>
        <span class="status-badge ${s.douyin_meta.status}">${statusLabel(s.douyin_meta.status)}</span>
      </div>
      <div class="scheme-item-sub">${s.tagline}${fbCount ? ` · ${fbCount}条意见` : ""}</div>
    `;
    btn.onclick = () => selectScheme(s.id);
    list.appendChild(btn);
  });
  document.getElementById("summaryBar").textContent =
    `成片就绪 ${readyCount} / ${state.schemes.length} · 已确认传草稿 ${approved}`;
}

function renderPlayer() {
  const s = getCurrentScheme();
  if (!s) return;
  document.getElementById("durationLabel").textContent = s.duration_label || "1080×1920 60fps";
  if (s.video_url) {
    phCard.classList.add("hidden");
    videoEl.classList.remove("hidden");
    if (videoEl.getAttribute("data-src") !== s.video_url) {
      videoEl.setAttribute("data-src", s.video_url);
      videoEl.src = s.video_url;
      videoEl.load();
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
  const res = await fetch("/api/git/rollback", {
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

  document.getElementById("metaTitle").value = s.douyin_meta.title || "";
  document.getElementById("metaTags").value = s.douyin_meta.hashtags || "";
  document.getElementById("metaComment").value = s.douyin_meta.pinned_comment || "";
  document.getElementById("metaAiDecl").checked = !!s.douyin_meta.ai_declaration;

  const fbList = document.getElementById("feedbackList");
  const items = state.feedback[s.id] || [];
  if (!items.length) {
    fbList.innerHTML = `<li class="fb-empty">暂无修改意见。观看真成片后可直接在这里提交，自动记入 Git 供云端 Carbon 读取。</li>`;
  } else {
    fbList.innerHTML = items.map((it) => `<li><span class="fb-time">[${it.timecode}]</span>${it.text}</li>`).join("");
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
}

function selectScheme(id) {
  currentId = id;
  renderAll();
}

function renderAll() {
  renderSidebar();
  renderPlayer();
  renderGitHubHub();
  renderInspector();
}

videoEl.ontimeupdate = () => {
  document.getElementById("currentTimeTag").textContent = `当前播放：${fmtTime(videoEl.currentTime)}`;
};

async function runGitSync() {
  const tip = document.getElementById("gitSyncTip");
  tip.textContent = "同步中...";
  const res = await fetch("/api/git/sync", { method: "POST" });
  const data = await res.json();
  tip.textContent = data.ok ? "✓ Git 同步完成" : "⚠ 本地已提交（远端同步请检查仓库配置/权限）";
  await fetchState();
}

document.getElementById("gitSyncTopBtn").onclick = runGitSync;
document.getElementById("syncPullBtn").onclick = runGitSync;

document.getElementById("refreshStateBtn").onclick = async () => {
  await fetch("/api/import_downloads", { method: "POST" });
  await fetchState();
};

document.getElementById("rerenderBtn").onclick = async () => {
  const btn = document.getElementById("rerenderBtn");
  btn.textContent = "⏳ 正在本地重跑 render.py（套用你的克隆声线）...";
  const res = await fetch("/api/episode/rerender", {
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
  const res = await fetch("/api/git/remote", {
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
  const prompt = `请通过已授权的 GitHub MCP 连接我的仓库 ${repo}（main 分支）：
1. 读取 review_studio/schemes_data.json 与 review_studio/feedback.json，查看【${s.name}】的最新要求与修改意见；
2. 在云端联网核查 2026 年最新实证与原始证据图，制作或精修 1080×1920 60fps 竖屏成片（必须包含硬证据嵌入 + 发光关系拓扑闭环图 + AI辅助制作标识），保留可复现 render.py（支持 --voice 参数）与 5×5 质检图 qa_5x5.png；
3. 将成片压缩至 <=35MB 后，直接通过 GitHub MCP 把 episodes/scheme_${s.id}/render.py、spec.json、qa_5x5.png 与 output.mp4 提交并 Push 到 main 分支。`;
  await navigator.clipboard.writeText(prompt);
  document.getElementById("gitSyncTip").textContent = `✓ 已复制方案 ${s.id} 云端派单指令`;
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
  await fetch("/api/feedback", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ scheme_id: currentId, timecode: fmtTime(videoEl.currentTime), text }),
  });
  box.value = "";
  await fetchState();
};

document.getElementById("clearFeedbackBtn").onclick = async () => {
  await fetch("/api/feedback/clear", {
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
  await fetch("/api/meta", {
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
document.getElementById("approveBtn").onclick = () => saveMeta("approved");
document.getElementById("reviseBtn").onclick = () => saveMeta("needs_revision");

async function uploadAudioBlob(blob, ext) {
  const reader = new FileReader();
  reader.onloadend = async () => {
    await fetch("/api/voice/upload", {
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

fetchState().then(() => selectScheme("A"));
