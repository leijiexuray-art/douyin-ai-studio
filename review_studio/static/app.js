/* Minimal Review Studio: Newest First + Outline & Highlights + Scrubbable Dual-Aspect Player */
let state = { schemes: [] };
let currentId = null;
let currentAspect = "9x16";
let isScrubbing = false;
const blobUrlCache = {};

const videoEl = document.getElementById("stageVideo");
const phCard = document.getElementById("placeholderCard");
const playerFrame = document.getElementById("playerFrame");
const scrubBar = document.getElementById("videoScrubBar");
const playPauseBtn = document.getElementById("playPauseBtn");
const scrubDurationTag = document.getElementById("scrubDurationTag");
const tab9x16 = document.getElementById("tab9x16");
const tab16x9 = document.getElementById("tab16x9");

function fmtTime(sec) {
  const s = Math.max(0, Math.floor(sec || 0));
  return `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
}

function statusLabel(st) {
  if (st === "published") return "✓ 已发布";
  if (st === "approved") return "✓ 已确认";
  if (st === "outline_pending") return "📝 大纲待选";
  return "🎬 待审片";
}

function showToast(msg) {
  const stack = document.getElementById("toastStack");
  const el = document.createElement("div");
  el.className = "toast";
  el.textContent = msg;
  stack.appendChild(el);
  setTimeout(() => el.remove(), 2600);
}

function getCurrentScheme() {
  return state.schemes.find((s) => s.id === currentId) || state.schemes[0];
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
    btn.onclick = () => { currentId = s.id; renderAll(); };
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

  const outline = s.outline || {};
  const highlights = outline.highlights || [];
  document.getElementById("outlineBox").innerHTML = `
    <div class="outline-section">
      <h3>核心大纲</h3>
      <p>${outline.summary || s.topic_title || ""}</p>
    </div>
    ${highlights.length ? `
    <div class="outline-section">
      <h3>最吸引人的反常识亮点</h3>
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
  document.getElementById("currentTimeTag").textContent = fmtTime(videoEl.currentTime);
  if (!isScrubbing && Number.isFinite(videoEl.duration) && videoEl.duration > 0) {
    scrubBar.max = String(videoEl.duration);
    scrubBar.value = String(videoEl.currentTime);
  }
};

document.getElementById("copyAllMetaBtn").onclick = async () => {
  const s = getCurrentScheme();
  if (!s) return;
  const m = s.douyin_meta || {};
  const txt = [m.title || s.topic_title, (s.chapters || []).join("\n"), m.hashtags || "", "\n置顶评论：\n" + (m.pinned_comment || "")].filter(Boolean).join("\n");
  await navigator.clipboard.writeText(txt);
  showToast("✓ 已复制标题、章节与置顶评论");
};

fetch("/state.json?t=" + Date.now()).then((r) => r.json()).then((next) => {
  state = next;
  if (state.schemes && state.schemes.length) currentId = state.schemes[0].id;
  renderAll();
});
