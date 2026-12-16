/* Minimal Review Studio: Newest First + Review/Revise/Publish + Cover Preview + Scrubbable Dual-Aspect Player */
let state = { schemes: [], feedback: {}, jobs: { schemes: {} } };
let currentId = null;
let currentAspect = "9x16";
let isScrubbing = false;
let localBridgeBase = null;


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
  if (st === "draft") return "抖音草稿";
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

let previewBlob;
function loadVideoWithBlob(url) {
  if (!url) return;
  if (videoEl.getAttribute("data-src") === url) return;
  videoEl.setAttribute("data-src", url);
  if (previewBlob) URL.revokeObjectURL(previewBlob);
  videoEl.src = url;
  videoEl.load();
  // Some static hosts serve the whole MP4 without byte ranges.
  videoEl.addEventListener("loadedmetadata", async () => {
    if (videoEl.dataset.src !== url) return;
    if (videoEl.seekable.length && videoEl.seekable.end(0) > 0) return;
    try {
      const response = await fetch(url);
      if (!response.ok) return;
      const blob = await response.blob();
      if (videoEl.dataset.src !== url) return;
      const time = videoEl.currentTime, resume = !videoEl.paused;
      previewBlob = URL.createObjectURL(blob);
      videoEl.src = previewBlob;
      videoEl.currentTime = time;
      if (resume) videoEl.play().catch(() => {});
    } catch { showToast("视频暂时无法跳转，请刷新重试"); }
  }, {once:true});
}

function renderSidebar() {
  const list = document.getElementById("schemeList");
  list.innerHTML = "";
  state.schemes.forEach((s) => {
    const group = isDraft(s) ? "草稿箱" : "往期作品";
    if (list.lastElementChild?.dataset.group !== group) {
      const title = document.createElement("h3");
      title.textContent = group;
      list.append(title);
    }
    const btn = document.createElement("button");
    btn.dataset.group = group;
    btn.className = `scheme-item ${s.id === currentId ? "active" : ""}`;
    const st = (s.douyin_meta && s.douyin_meta.status) || "pending_review";
    btn.innerHTML = `
      <div class="scheme-item-top">
        <span>${s.short_name}</span>
        <span class="status-badge ${st}">${statusLabel(st)}</span>
      </div>
      <div class="scheme-item-sub">${s.topic_title || s.tagline || ""}</div>
    `;
    btn.onclick = () => { currentId = s.id; history.replaceState(null, "", "#"+s.id); revisePanel.classList.add("hidden"); renderAll(); };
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
  $("videoDownload").hidden = !activeUrl;
  $("videoDownload").textContent = s.preview_label ? `下载${s.preview_label} ↓` : "下载原版视频 ↓";
  $("videoDownload").href = activeUrl || "";
  $("videoDownload").download = s.id + "-" + currentAspect + ".mp4";
  videoEl.poster = (currentAspect === "16x9" ? s.cover_16x9_url : s.cover_url) || "";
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

  renderEditor(s);
  const sources = $("sourcesList");
  sources.replaceChildren();
  for (const item of s.sources || []) {
    const row = document.createElement("li");
    row.textContent = item;
    sources.append(row);
  }
  for (const { text, url } of s.source_links || []) {
    if (!URL.canParse(url) || new URL(url).protocol !== "https:") continue;
    const link = document.createElement("a");
    link.href = url;
    link.textContent = text + " ↗";
    link.className = "download";
    link.target = "_blank";
    link.rel = "noopener";
    sources.appendChild(document.createElement("li")).append(link);
  }
  if (!sources.childElementCount) sources.textContent = "待补充";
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
  updateCaption();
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
  if (!s || isDraft(s) || hasEdits(s)) return;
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

const $ = id => document.getElementById(id);
const originals = new Map();
const postLabels = {title:"标题", description:"正文", hashtags:"话题", chapters:"章节（每行一个）", pinned_comment:"置顶评论"};
const draftKey = s => "silklab:edits:" + s.id + ":" + (s.revision || "1");
const isDraft = s => s.douyin_meta.status === "draft";

function editData(s) {
  const m = s.douyin_meta;
  return {title:m.title, description:m.description || "", hashtags:m.hashtags,
    chapters:(s.chapters || []).join("\n"), pinned_comment:m.pinned_comment,
    lines:(s.beats || []).map(b => b.narration)};
}

function applyEdit(s, key, value) {
  if (key === "chapters") s.chapters = value.split("\n");
  else if (typeof key === "number") s.beats[key].narration = value;
  else s.douyin_meta[key] = value;
}

function readEdit(s) {
  const original = editData(s);
  originals.set(s.id, original);
  try {
    const saved = JSON.parse(localStorage.getItem(draftKey(s)));
    if (!saved) return;
    if (saved.base !== JSON.stringify(original)) {
      localStorage.setItem(draftKey(s) + ":previous", JSON.stringify(saved));
      showToast("原稿有更新，旧版修改已在此浏览器备份");
      return;
    }
    for (const k of Object.keys(postLabels)) {
      if (typeof saved.data[k] === "string") applyEdit(s, k, saved.data[k]);
    }
    original.lines.forEach((_, i) => {
      if (typeof saved.data.lines[i] === "string") applyEdit(s, i, saved.data.lines[i]);
    });
  } catch { showToast("无法读取本机修改，请检查浏览器存储权限"); }
}

function hasEdits(s) {
  return JSON.stringify(editData(s)) !== JSON.stringify(originals.get(s.id));
}

function saveEdit(s) {
  try {
    const base = JSON.stringify(originals.get(s.id));
    if (hasEdits(s)) localStorage.setItem(draftKey(s), JSON.stringify({base, data:editData(s)}));
    else localStorage.removeItem(draftKey(s));
    $("saveState").textContent = "已保存到此浏览器";
    $("publishBtn").disabled = hasEdits(s);
    return true;
  } catch {
    $("saveState").textContent = "保存失败，请导出备份";
    return false;
  }
}

function selectPanel(id) {
  document.querySelectorAll("[data-panel]").forEach(btn => {
    const active = btn.dataset.panel === id;
    btn.setAttribute("aria-pressed", String(active));
    $(btn.dataset.panel).hidden = !active;
  });
}
document.querySelectorAll("[data-panel]").forEach(btn => btn.onclick = () => selectPanel(btn.dataset.panel));

function updateCaption() {
  const s = getCurrentScheme();
  const preview = $("captionPreview");
  preview.hidden = true;
  if (!s?.beats?.length) return;
  const t = videoEl.currentTime;
  const i = Math.max(0, s.beats.findLastIndex(b => b.start <= t));
  const row = $("segments").children[i];
  if (!row.classList.contains("current")) {
    $("segments").querySelector(".current")?.classList.remove("current");
    row.classList.add("current");
    if (!videoEl.paused && !$("scriptPanel").hidden) $("segments").scrollTop = row.offsetTop - 4;
  }
  const beat = s.beats[i];
  if (beat.narration === originals.get(s.id).lines[i]) return;
  const parts = beat.narration.match(/.{1,13}(?:[，。？！]|$)|.{1,13}/gu) || [""];
  const fraction = (t - beat.start) / (beat.end - beat.start);
  preview.textContent = parts[Math.max(0, Math.min(parts.length-1, Math.floor(fraction*parts.length)))];
  preview.hidden = false;
}

function renderEditor(s) {
  $("editingTitle").textContent = s.short_name;
  $("saveState").textContent = hasEdits(s) ? "已载入本机修改" : "修改自动保存到此浏览器";
  $("publishBtn").disabled = hasEdits(s);
  document.querySelector(".review-card").hidden = isDraft(s);
  $("publishBtn").title = "多平台发布使用原始文案。如已改稿，请先导出确认。";
  const script = !!s.beats?.length;
  document.querySelector('[data-panel="scriptPanel"]').hidden = !script;
  selectPanel(script ? "scriptPanel" : "postPanel");
  const data = editData(s);
  function field(key, title, value, rows) {
    const label = document.createElement("label");
    label.textContent = title;
    const input = document.createElement("textarea");
    input.rows = rows;
    input.value = value || "";
    input.oninput = () => {
      applyEdit(s, key, input.value);
      saveEdit(s);
      updateCaption();
    };
    label.append(input);
    return label;
  }
  $("postFields").replaceChildren(...Object.entries(postLabels).map(([key,title]) =>
    field(key, title, data[key], key === "description" || key === "chapters" ? 4 : 2)));
  $("segments").replaceChildren(...(s.beats || []).map((b,i) => {
    const row = document.createElement("div");
    row.className = "segment";
    const jump = document.createElement("button");
    jump.textContent = fmtTime(b.start);
    jump.title = "跳至本段";
    jump.onclick = () => { videoEl.currentTime = b.start + 0.05; updateCaption(); };
    const line = field(i, b.title + " · " + b.focus, b.narration, b.narration.length > 23 ? 3 : 2);
    line.querySelector("textarea").onfocus = () => { videoEl.pause(); jump.click(); };
    row.append(jump, line);
    return row;
  }));
  $("segments").scrollTop = 0;
  $("sourceLink").hidden = !s.source_url;
  if (s.source_url) $("sourceLink").href = s.source_url;
  updateCaption();
}

$("saveDraft").onclick = () => {
  if (saveEdit(getCurrentScheme())) showToast("草稿已保存到此浏览器，未发布");
};
$("resetDraft").onclick = () => {
  const s = getCurrentScheme();
  if (!confirm("恢复本期原稿？这会清除本浏览器对本期的修改。")) return;
  const original = originals.get(s.id);
  for (const key of Object.keys(postLabels)) applyEdit(s, key, original[key]);
  original.lines.forEach((v,i) => applyEdit(s, i, v));
  renderEditor(s);
  saveEdit(s);
};
$("exportDraft").onclick = () => {
  const s = getCurrentScheme();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(s, null, 2)], {type:"application/json"}));
  a.download = s.id + "-草稿.json";
  a.click();
  setTimeout(() => URL.revokeObjectURL(a.href), 1000);
};
$("copyAllMetaBtn").onclick = async () => {
  const m = editData(getCurrentScheme());
  try {
    await navigator.clipboard.writeText([m.title, m.description, m.chapters, m.hashtags].filter(Boolean).join("\n\n"));
    showToast("已复制发布文案，置顶评论单独保留");
  } catch { showToast("请允许剪贴板访问，或手动复制"); }
};

(async () => {
  const r = await fetch("/state.json", {cache:"no-store"});
  state = await (r.ok ? r : await fetch("/api/state")).json();
  state.schemes.forEach(readEdit);
  currentId = state.schemes.find(s => s.id === location.hash.slice(1))?.id || state.schemes[0].id;
  renderAll();
})().catch(() => showToast("草稿加载失败，请刷新重试"));
