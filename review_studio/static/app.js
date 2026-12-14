/* Minimal Review Studio: Newest First + Review/Revise/Publish + Cover Preview + Scrubbable Dual-Aspect Player */
let state = { schemes: [], feedback: {}, jobs: { schemes: {} } };
let currentId = null;
let currentAspect = "9x16";
let isScrubbing = false;
let localBridgeBase = null;
const blobUrlCache = {};

const videoEl = document.getElementById("stageVideo");
const phCard = document.getElementById("placeholderCard");
const playerFrame = document.getElementById("playerFrame");
const scrubBar = document.getElementById("videoScrubBar");
const playPauseBtn = document.getElementById("playPauseBtn");
const scrubDurationTag = document.getElementById("scrubDurationTag");
const tab9x16 = document.getElementById("tab9x16");
const tab16x9 = document.getElementById("tab16x9");
const revisePanel = document.getElementById("revisePanel");
const reviseInput = document.getElementById("reviseInput");
const reviseTimecode = document.getElementById("reviseTimecode");
const addGlobalRuleChk = document.getElementById("addGlobalRuleChk");
const bridgeStatusHint = document.getElementById("bridgeStatusHint");
const jobStatusLine = document.getElementById("jobStatusLine");

function fmtTime(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

function statusLabel(st) {
  if (st === "published") return "✓ 已发布";
  if (st === "approved") return "✓ 已确认";
  if (st === "needs_revision") return "✎ 修改中";
  if (st === "outline_pending") return "📝 大纲待选";
  return "🎬 待审片";
}

function showToast(msg) {
  const stack = document.getElementById("toastStack");
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 3200);
}

function getCurrentScheme() {
  return state.schemes.find((s) => s.id === currentId) || state.schemes[0];
}

async function detectLocalBridge() {
  if (location.hostname === "127.0.0.1" || location.hostname === "localhost") {
    localBridgeBase = "";
    bridgeStatusHint.textContent = "已直连本机 Gemini 派单与发布通道";
    return true;
  }
  try {
    const r = await fetch("http://127.0.0.1:8765/api/state", { cache: "no-store" });
    if (r.ok) {
      localBridgeBase = "http://127.0.0.1:8765";
      bridgeStatusHint.textContent = "已连接后台派单与发布通道";
      return true;
    }
  } catch (_) {}
  localBridgeBase = null;
  bridgeStatusHint.textContent = "当前为纯静态浏览（点击将自动复制指令）";
  return false;
}

function loadVideoWithBlob(url) {
  if (!url) return;
  if (videoEl.getAttribute("data-src") === url) return;
  videoEl.setAttribute("data-src", url);
  if (blobUrlCache[url]) {
    videoEl.src = blobUrlCache[url];
    videoEl.load();
    return;
  }
  videoEl.src = url;
  videoEl.load();
  fetch(url).then((r) => r.blob()).then((blob) => {
    const burl = URL.createObjectURL(blob);
    blobUrlCache[url] = burl;
    if (videoEl.getAttribute("data-src") === url) {
      const t = videoEl.currentTime || 0;
      const wasPlaying = !videoEl.paused;
      videoEl.src = burl;
      videoEl.load();
      videoEl.onloadedmetadata = () => {
        const dur = Number.isFinite(videoEl.duration) ? videoEl.duration : 0;
        if (dur > 0) { scrubBar.max = String(dur); scrubBar.value = String(t); }
        scrubDurationTag.textContent = fmtTime(dur);
        if (t > 0 && t < dur) videoEl.currentTime = t;
        if (wasPlaying) videoEl.play().catch(() => {});
      };
    }
  }).catch(() => {});
}

function renderSidebar() {
  const list = document.getElementById("schemeList");
  list.innerHTML = "";
  state.schemes.forEach((s) => {
    const btn = document.createElement("button");
    btn.className = `scheme-item ${s.id === currentId ? "active" : ""}`;
    const st = (s.douyin_meta && s.douyin_meta.status) || "pending_review";
    btn.innerHTML = `
      <div class="scheme-item-top">
        <span>${s.short_name}</span>
        <span class="status-badge ${st}">${statusLabel(st)}</span>
      </div>
      <div class="scheme-item-sub">${s.topic_title || s.tagline || ""}</div>
    `;
    btn.onclick = () => { currentId = s.id; revisePanel.classList.add("hidden"); renderAll(); };
    list.appendChild(btn);
  });
  document.getElementById("summaryBar").textContent = `共 ${state.schemes.length} 期（最新优先）`;
}

function renderPlayer() {
  const s = getCurrentScheme();
  if (!s) return;
  const has16x9 = !!s.video_16x9_url;
  tab16x9.disabled = !has16x9;
  if (currentAspect === "16x9" && !has16x9) currentAspect = "9x16";

  tab9x16.classList.toggle("active", currentAspect === "9x16");
  tab16x9.classList.toggle("active", currentAspect === "16x9");
  playerFrame.classList.toggle("landscape", currentAspect === "16x9");

  const activeUrl = currentAspect === "16x9" ? s.video_16x9_url : s.video_url;
  document.getElementById("durationLabel").textContent = s.duration_label || "大纲待确认";
  if (activeUrl) {
    phCard.classList.add("hidden");
    videoEl.classList.remove("hidden");
    loadVideoWithBlob(activeUrl);
  } else {
    videoEl.pause();
    videoEl.removeAttribute("data-src");
    videoEl.src = "";
    videoEl.classList.add("hidden");
    phCard.classList.remove("hidden");
    document.getElementById("phTitle").textContent = `${s.short_name} · 大纲待确认`;
  }
}

function renderInspector() {
  const s = getCurrentScheme();
  if (!s) return;
  const meta = s.douyin_meta || {};
  const st = meta.status || "pending_review";
  const badge = document.getElementById("currentStatusBadge");
  badge.className = `status-badge ${st}`;
  badge.textContent = statusLabel(st);

  // Job status & feedback history
  const sjob = state.jobs && state.jobs.schemes && state.jobs.schemes[s.id];
  if (sjob && sjob.stage) {
    jobStatusLine.textContent = `⚡ ${sjob.stage} (${sjob.updated_at || ""})`;
    jobStatusLine.classList.remove("hidden");
  } else {
    jobStatusLine.classList.add("hidden");
  }

  const fbList = (state.feedback && state.feedback[s.id]) || [];
  const fbEl = document.getElementById("feedbackList");
  fbEl.innerHTML = fbList.map((f) =>
    `<li class="${f.status === "resolved" ? "resolved" : ""}"><strong>[${f.timecode || "00:00"}]</strong> ${f.text} <span style="opacity:.65">(${f.status === "resolved" ? "已改完" : "待处理"})</span></li>`
  ).join("");

  // Covers
  const coverCard = document.getElementById("coverCard");
  const c9Wrap = document.getElementById("cover9x16Wrap");
  const c16Wrap = document.getElementById("cover16x9Wrap");
  if (s.cover_url || s.cover_16x9_url) {
    coverCard.classList.remove("hidden");
    if (s.cover_url) {
      c9Wrap.classList.remove("hidden");
      document.getElementById("cover9x16Img").src = s.cover_url;
    } else c9Wrap.classList.add("hidden");
    if (s.cover_16x9_url) {
      c16Wrap.classList.remove("hidden");
      document.getElementById("cover16x9Img").src = s.cover_16x9_url;
    } else c16Wrap.classList.add("hidden");
  } else {
    coverCard.classList.add("hidden");
  }

  // Outline
  const outline = s.outline || {};
  const highlights = outline.highlights || [];
  document.getElementById("outlineBox").innerHTML = `
    <div class="outline-section">
      <h3>核心大纲</h3>
      <p>${outline.summary || s.topic_title || ""}</p>
    </div>
    ${highlights.length ? `
    <div class="outline-section">
      <h3>反常识亮点 &amp; 企业/个人机会</h3>
      <ul>${highlights.map((h) => `<li>${h}</li>`).join("")}</ul>
    </div>` : ""}
    ${outline.takeaway ? `
    <div class="outline-section">
      <h3>给观众的巨大启发</h3>
      <p>${outline.takeaway}</p>
    </div>` : ""}
  `;

  document.getElementById("metaTitleText").textContent = meta.title || s.topic_title || "";
  document.getElementById("metaTagsText").textContent = meta.hashtags || "";
  document.getElementById("metaChaptersText").textContent = (s.chapters || []).join("\n") || "暂无";
  document.getElementById("metaCommentText").textContent = meta.pinned_comment || "暂无";
  document.getElementById("sourcesList").innerHTML = (s.sources || []).map((x) => `<li>${x}</li>`).join("") || "<li>待补充</li>";
}

function renderAll() {
  renderSidebar();
  renderPlayer();
  renderInspector();
}

tab9x16.onclick = () => { currentAspect = "9x16"; renderPlayer(); };
tab16x9.onclick = () => { currentAspect = "16x9"; renderPlayer(); };

scrubBar.oninput = () => {
  isScrubbing = true;
  const t = Number(scrubBar.value || 0);
  document.getElementById("currentTimeTag").textContent = fmtTime(t);
  reviseTimecode.textContent = fmtTime(t);
  if (Number.isFinite(videoEl.duration) && videoEl.duration > 0) videoEl.currentTime = t;
};
scrubBar.onchange = () => {
  const t = Number(scrubBar.value || 0);
  if (Number.isFinite(videoEl.duration) && videoEl.duration > 0) videoEl.currentTime = t;
  isScrubbing = false;
};
playPauseBtn.onclick = () => {
  if (videoEl.paused) videoEl.play().catch(() => {});
  else videoEl.pause();
};
videoEl.onloadedmetadata = () => {
  const dur = Number.isFinite(videoEl.duration) ? videoEl.duration : 0;
  if (dur > 0) { scrubBar.max = String(dur); scrubBar.value = String(videoEl.currentTime || 0); }
  scrubDurationTag.textContent = fmtTime(dur);
};
videoEl.onplay = () => { playPauseBtn.textContent = "⏸ 暂停"; };
videoEl.onpause = () => { playPauseBtn.textContent = "▶ 播放"; };
videoEl.ontimeupdate = () => {
  const ts = fmtTime(videoEl.currentTime);
  document.getElementById("currentTimeTag").textContent = ts;
  reviseTimecode.textContent = ts;
  if (!isScrubbing && Number.isFinite(videoEl.duration) && videoEl.duration > 0) {
    scrubBar.max = String(videoEl.duration);
    scrubBar.value = String(videoEl.currentTime);
  }
};

document.getElementById("toggleReviseBtn").onclick = () => {
  revisePanel.classList.toggle("hidden");
  if (!revisePanel.classList.contains("hidden")) {
    reviseTimecode.textContent = fmtTime(videoEl.currentTime);
    reviseInput.focus();
  }
};

document.getElementById("submitReviseBtn").onclick = async () => {
  const s = getCurrentScheme();
  const text = (reviseInput.value || "").trim();
  if (!s || !text) { showToast("请先输入修改意见"); return; }
  const tc = fmtTime(videoEl.currentTime);
  if (localBridgeBase === null) await detectLocalBridge();
  if (localBridgeBase !== null) {
    try {
      const r = await fetch(`${localBridgeBase}/api/feedback`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          scheme_id: s.id,
          timecode: tc,
          text,
          add_to_global_rules: !!addGlobalRuleChk.checked,
        }),
      });
      const res = await r.json();
      if (r.ok && res.ok) {
        state.feedback = res.feedback || state.feedback;
        state.jobs = res.jobs || state.jobs;
        if (s.douyin_meta) s.douyin_meta.status = "needs_revision";
        reviseInput.value = "";
        addGlobalRuleChk.checked = false;
        revisePanel.classList.add("hidden");
        renderAll();
        showToast("✓ 已提交给 Gemini Carbon 修改，改完会提醒你复核");
        return;
      }
    } catch (_) {}
  }
  const clip = `请修改方案 ${s.id}（${s.short_name}）[时间点 ${tc}]：${text}`;
  await navigator.clipboard.writeText(clip).catch(() => {});
  showToast("已复制修改指令（可直接发到聊天触发 Gemini 修改）");
};

document.getElementById("publishBtn").onclick = async () => {
  const s = getCurrentScheme();
  if (!s) return;
  if (!confirm(`确认「${s.short_name}」审片无误，立即发布到抖音（9:16）、小红书（9:16）、B站（16:9）？`)) return;
  if (localBridgeBase === null) await detectLocalBridge();
  if (localBridgeBase !== null) {
    try {
      const r = await fetch(`${localBridgeBase}/api/publish`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ scheme_id: s.id }),
      });
      const res = await r.json();
      if (r.ok && res.ok) {
        state.jobs = res.jobs || state.jobs;
        if (s.douyin_meta) s.douyin_meta.status = "approved";
        renderAll();
        showToast("✓ 已确认并启动全平台发布（抖音/小红书/B站，跳过快手）");
        return;
      }
    } catch (_) {}
  }
  const clip = `确认方案 ${s.id}（${s.short_name}）没问题，立即发布到抖音、小红书、B站`;
  await navigator.clipboard.writeText(clip).catch(() => {});
  showToast("已复制发布指令（发到聊天即刻发布）");
};

document.getElementById("copyAllMetaBtn").onclick = async () => {
  const s = getCurrentScheme();
  if (!s) return;
  const m = s.douyin_meta || {};
  const txt = [m.title || s.topic_title, (s.chapters || []).join("\n"), m.hashtags || "", "\n置顶评论：\n" + (m.pinned_comment || "")].filter(Boolean).join("\n");
  await navigator.clipboard.writeText(txt);
  showToast("✓ 已复制标题、章节与置顶评论");
};

(async () => {
  const r = await fetch("/state.json?t=" + Date.now());
  state = await r.json();
  if (state.schemes && state.schemes.length) currentId = state.schemes[0].id;
  await detectLocalBridge();
  renderAll();
})();
