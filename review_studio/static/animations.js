/* 60fps 9:16 Canvas Animation Engine for Douyin Schemes A-E */

function clamp01(v) { return Math.max(0, Math.min(1, v)); }
function easeOutCubic(x) { return 1 - Math.pow(1 - clamp01(x), 3); }

function drawBadgeAndHeader(ctx, scheme, actLabel, accentColor) {
  // Top-left act pill
  ctx.fillStyle = "rgba(15, 23, 42, 0.82)";
  roundRect(ctx, 56, 68, 420, 56, 28, true, true, accentColor);
  ctx.fillStyle = accentColor;
  ctx.font = "bold 26px sans-serif";
  ctx.textAlign = "left";
  ctx.fillText(actLabel || scheme.short_name, 86, 105);

  // Top-right AI compliance badge
  ctx.fillStyle = "rgba(10, 14, 24, 0.85)";
  roundRect(ctx, 796, 68, 228, 52, 12, true, false);
  ctx.fillStyle = "#cbd5e1";
  ctx.font = "bold 24px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("AI辅助制作", 910, 103);

  // Topic headline
  ctx.textAlign = "left";
  ctx.fillStyle = "#f8fafc";
  ctx.font = "bold 52px sans-serif";
  wrapText(ctx, scheme.topic_title, 56, 200, 968, 68);
}

function drawSubtitles(ctx, activeLine) {
  if (!activeLine) return;
  ctx.save();
  ctx.font = "bold 40px sans-serif";
  const lines = getWrappedLines(ctx, activeLine.text, 900);
  const lh = 56;
  const boxH = lines.length * lh + 38;
  const yTop = 1600 - boxH;
  ctx.fillStyle = "rgba(6, 9, 16, 0.86)";
  roundRect(ctx, 56, yTop, 968, boxH, 20, true, true, "rgba(255,255,255,0.12)");
  ctx.fillStyle = "#ffffff";
  ctx.textAlign = "center";
  lines.forEach((ln, idx) => {
    ctx.fillText(ln, 540, yTop + 56 + idx * lh);
  });
  ctx.restore();
}

function roundRect(ctx, x, y, w, h, r, fill, stroke, strokeColor) {
  ctx.beginPath();
  ctx.moveTo(x + r, y);
  ctx.arcTo(x + w, y, x + w, y + h, r);
  ctx.arcTo(x + w, y + h, x, y + h, r);
  ctx.arcTo(x, y + h, x, y, r);
  ctx.arcTo(x, y, x + w, y, r);
  ctx.closePath();
  if (fill) ctx.fill();
  if (stroke) {
    ctx.strokeStyle = strokeColor || "#334155";
    ctx.lineWidth = 2;
    ctx.stroke();
  }
}

function getWrappedLines(ctx, text, maxWidth) {
  const lines = [];
  let cur = "";
  for (const ch of text) {
    if (ctx.measureText(cur + ch).width <= maxWidth || !cur) cur += ch;
    else { lines.push(cur); cur = ch; }
  }
  if (cur) lines.push(cur);
  return lines;
}

function wrapText(ctx, text, x, y, maxWidth, lineHeight) {
  const lines = getWrappedLines(ctx, text, maxWidth);
  lines.forEach((ln, i) => ctx.fillText(ln, x, y + i * lineHeight));
  return y + lines.length * lineHeight;
}

/* ---------- Scheme A: Dark Bloomberg Terminal + Sankey + Scissors Curve ---------- */
function drawSchemeA(ctx, scheme, t, dur, activeEvent) {
  const p = clamp01(t / Math.max(1, dur));
  ctx.fillStyle = "#060b14";
  ctx.fillRect(0, 0, 1080, 1920);

  // Grid
  ctx.strokeStyle = "rgba(56, 189, 248, 0.08)";
  ctx.lineWidth = 1;
  for (let x = 0; x <= 1080; x += 90) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 1920); ctx.stroke(); }
  for (let y = 0; y <= 1920; y += 90) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(1080, y); ctx.stroke(); }

  drawBadgeAndHeader(ctx, scheme, activeEvent ? activeEvent.label : "TERMINAL // SANKEY", "#38bdf8");

  // 3 KPI Cards
  const kpis = scheme.visual_data.kpis;
  const kpiProg = easeOutCubic(p * 3.5);
  kpis.forEach((k, i) => {
    const x = 56 + i * 328;
    ctx.fillStyle = "#0e1726";
    roundRect(ctx, x, 340, 310, 175, 16, true, true, "rgba(56,189,248,0.25)");
    ctx.fillStyle = "#94a3b8";
    ctx.font = "24px sans-serif";
    ctx.fillText(k.k, x + 22, 390);
    ctx.fillStyle = k.c;
    ctx.font = "bold 54px sans-serif";
    ctx.globalAlpha = clamp01(kpiProg * 1.4 - i * 0.2);
    ctx.fillText(k.v, x + 22, 470);
    ctx.globalAlpha = 1;
  });

  // Glowing Sankey Flow Diagram (y: 550..960)
  ctx.fillStyle = "#0c1320";
  roundRect(ctx, 56, 550, 968, 410, 20, true, true, "#1e293b");
  ctx.fillStyle = "#38bdf8";
  ctx.font = "bold 26px sans-serif";
  ctx.fillText("CAPITAL LOOP // 资金循环路径推演", 86, 600);

  const nodes = [
    { x: 110, y: 700, w: 190, h: 170, label: "外部债权融资\n$374B (62%)", c: "#f43f5e" },
    { x: 445, y: 650, w: 190, h: 120, label: "科技巨头资本池", c: "#38bdf8" },
    { x: 445, y: 810, w: 190, h: 110, label: "新云服务商注资", c: "#fbbf24" },
    { x: 780, y: 700, w: 205, h: 170, label: "回流算力营收\n账面倍增", c: "#10b981" }
  ];

  // Curved Sankey ribbons + animated packets
  const paths = [
    [300, 760, 445, 710, "#f43f5e"],
    [300, 810, 445, 865, "#fbbf24"],
    [635, 710, 780, 760, "#38bdf8"],
    [635, 865, 780, 815, "#10b981"]
  ];
  paths.forEach(([x1, y1, x2, y2, col], idx) => {
    ctx.strokeStyle = col;
    ctx.globalAlpha = 0.25;
    ctx.lineWidth = 22;
    ctx.beginPath();
    ctx.moveTo(x1, y1);
    ctx.bezierCurveTo((x1 + x2) / 2, y1, (x1 + x2) / 2, y2, x2, y2);
    ctx.stroke();
    ctx.globalAlpha = 1;
    // Moving dot
    const u = ((t * 0.7 + idx * 0.25) % 1);
    const mt = 1 - u;
    const cx = mt * mt * mt * x1 + 3 * mt * mt * u * ((x1 + x2) / 2) + 3 * mt * u * u * ((x1 + x2) / 2) + u * u * u * x2;
    const cy = mt * mt * mt * y1 + 3 * mt * mt * u * y1 + 3 * mt * u * u * y2 + u * u * u * y2;
    ctx.fillStyle = "#ffffff";
    ctx.beginPath(); ctx.arc(cx, cy, 8, 0, Math.PI * 2); ctx.fill();
  });

  nodes.forEach((n) => {
    ctx.fillStyle = "#141f33";
    roundRect(ctx, n.x, n.y, n.w, n.h, 12, true, true, n.c);
    ctx.fillStyle = "#f1f5f9";
    ctx.font = "bold 22px sans-serif";
    n.label.split("\n").forEach((ln, li) => ctx.fillText(ln, n.x + 14, n.y + 46 + li * 34));
  });

  // Scissors Chart: CapEx vs Free Cash Flow (y: 990..1410)
  ctx.fillStyle = "#0c1320";
  roundRect(ctx, 56, 990, 968, 410, 20, true, true, "#1e293b");
  ctx.fillStyle = "#fbbf24";
  ctx.font = "bold 26px sans-serif";
  ctx.fillText("CapEx ($B) vs 自由现金流剪刀差", 86, 1040);

  const vd = scheme.visual_data;
  const chartProg = easeOutCubic((p - 0.15) / 0.7);
  const gx = 120, gy = 1080, gw = 840, gh = 260;
  ctx.strokeStyle = "#1e293b";
  ctx.beginPath(); ctx.moveTo(gx, gy + gh * 0.75); ctx.lineTo(gx + gw, gy + gh * 0.75); ctx.stroke();

  const mapY = (v) => gy + gh - ((v + 150) / 1700) * gh;
  const drawSeries = (arr, col) => {
    ctx.strokeStyle = col;
    ctx.lineWidth = 6;
    ctx.beginPath();
    const maxIdx = (arr.length - 1) * chartProg;
    arr.forEach((val, idx) => {
      if (idx > Math.ceil(maxIdx)) return;
      const px = gx + (idx / (arr.length - 1)) * gw;
      const py = mapY(val);
      if (idx === 0) ctx.moveTo(px, py);
      else ctx.lineTo(px, py);
    });
    ctx.stroke();
  };
  drawSeries(vd.capex, "#f43f5e");
  drawSeries(vd.fcf, "#38bdf8");

  ctx.font = "22px sans-serif";
  vd.years.forEach((yr, idx) => {
    const px = gx + (idx / (vd.years.length - 1)) * gw;
    ctx.fillStyle = "#94a3b8";
    ctx.fillText(yr, px - 22, gy + gh + 32);
  });

  drawSubtitles(ctx, activeEvent);
}

/* ---------- Scheme B: Dark Gold Cinema + Dual Timeline Folding ---------- */
function drawSchemeB(ctx, scheme, t, dur, activeEvent) {
  const p = clamp01(t / Math.max(1, dur));
  const grad = ctx.createLinearGradient(0, 0, 0, 1920);
  grad.addColorStop(0, "#120d07");
  grad.addColorStop(1, "#070605");
  ctx.fillStyle = grad;
  ctx.fillRect(0, 0, 1080, 1920);

  // Subtle golden scanlines
  ctx.fillStyle = "rgba(251, 191, 36, 0.03)";
  for (let y = 0; y < 1920; y += 16) ctx.fillRect(0, y, 1080, 2);

  drawBadgeAndHeader(ctx, scheme, activeEvent ? activeEvent.label : "HISTORY // CYCLE", "#fbbf24");

  const fold = easeOutCubic((p - 0.32) / 0.38); // 0 = separate top/bottom, 1 = folded together!
  const topBaseY = 470 + fold * 190;
  const botBaseY = 850 - fold * 190;

  ctx.fillStyle = "#16110a";
  roundRect(ctx, 56, 340, 968, 720, 22, true, true, "rgba(251,191,36,0.3)");

  ctx.font = "bold 28px sans-serif";
  ctx.fillStyle = "#f59e0b";
  ctx.fillText(scheme.visual_data.era_left, 90, 400);
  ctx.fillStyle = "#38bdf8";
  ctx.fillText(scheme.visual_data.era_right, 570, 400);

  const drawCurve = (vals, baseY, color, reveal) => {
    ctx.strokeStyle = color;
    ctx.lineWidth = 6;
    ctx.beginPath();
    const count = vals.length;
    vals.forEach((v, i) => {
      if (i / (count - 1) > reveal + 0.05) return;
      const x = 110 + (i / (count - 1)) * 860;
      const y = baseY + 140 - v * 1.45;
      if (i === 0) ctx.moveTo(x, y);
      else ctx.lineTo(x, y);
    });
    ctx.stroke();

    vals.forEach((v, i) => {
      if (i / (count - 1) > reveal) return;
      const x = 110 + (i / (count - 1)) * 860;
      const y = baseY + 140 - v * 1.45;
      ctx.fillStyle = color;
      ctx.beginPath(); ctx.arc(x, y, 8, 0, Math.PI * 2); ctx.fill();
    });
  };

  const reveal = easeOutCubic(p * 1.6);
  drawCurve(scheme.visual_data.curve_old, topBaseY, "#f59e0b", reveal);
  drawCurve(scheme.visual_data.curve_new, botBaseY, "#38bdf8", reveal);

  if (fold > 0.7) {
    ctx.fillStyle = "rgba(251, 191, 36, " + ((fold - 0.7) / 0.3).toFixed(2) + ")";
    ctx.font = "bold 34px sans-serif";
    ctx.textAlign = "center";
    ctx.fillText("✦ 两条跨度 150 年的时间线完全重合 ✦", 540, 1005);
    ctx.textAlign = "left";
  }

  // 4 Cycle Milestones
  const ms = scheme.visual_data.milestones;
  ms.forEach((m, i) => {
    const mx = 56 + (i % 2) * 494;
    const my = 1100 + Math.floor(i / 2) * 145;
    const active = p >= i * 0.2;
    ctx.fillStyle = active ? "#1f180e" : "#100d09";
    roundRect(ctx, mx, my, 474, 120, 16, true, true, active ? "#fbbf24" : "#292014");
    ctx.fillStyle = active ? "#fbbf24" : "#64748b";
    ctx.font = "bold 24px sans-serif";
    ctx.fillText(`阶段 0${i + 1}`, mx + 26, my + 46);
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 32px sans-serif";
    ctx.fillText(m, mx + 26, my + 92);
  });

  drawSubtitles(ctx, activeEvent);
}

/* ---------- Scheme C: Editorial Bill Dissection (¥28 Cost Slicer) ---------- */
function drawSchemeC(ctx, scheme, t, dur, activeEvent) {
  const p = clamp01(t / Math.max(1, dur));
  ctx.fillStyle = "#0a0e17";
  ctx.fillRect(0, 0, 1080, 1920);

  drawBadgeAndHeader(ctx, scheme, activeEvent ? activeEvent.label : "BILL // DISSECTION", "#10b981");

  // Giant Price Tag Card
  ctx.fillStyle = "#111827";
  roundRect(ctx, 56, 330, 968, 130, 18, true, true, "#1f2937");
  ctx.fillStyle = "#94a3b8";
  ctx.font = "28px sans-serif";
  ctx.fillText("单杯终端零售价", 90, 385);
  ctx.fillStyle = "#f8fafc";
  ctx.font = "bold 62px sans-serif";
  ctx.fillText("¥28.00", 90, 442);
  ctx.fillStyle = "#f43f5e";
  ctx.font = "bold 32px sans-serif";
  ctx.fillText("门店真实净利：仅 ¥2.00 (7%)", 470, 412);

  // Animated Stacked Cost Bar being sliced horizontally
  const slices = scheme.visual_data.slices;
  const barX = 96, barY = 500, barW = 240, barH = 850;
  let curY = barY;
  slices.forEach((sl, idx) => {
    const h = (sl.pct / 100) * barH;
    const appear = easeOutCubic((p * 1.4) - idx * 0.14);
    const explodeOffset = Math.max(0, appear) * (idx * 12);
    const drawY = curY + explodeOffset * 0.35;

    ctx.globalAlpha = clamp01(appear * 1.6);
    ctx.fillStyle = sl.color;
    roundRect(ctx, barX, drawY, barW, h - 8, 12, true, false);

    // Leader line + detail box on right
    const rx = 410;
    const ry = drawY + h / 2;
    ctx.strokeStyle = sl.color;
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(barX + barW + 10, ry); ctx.lineTo(rx - 14, ry); ctx.stroke();

    ctx.fillStyle = "#131c2e";
    roundRect(ctx, rx, drawY, 574, Math.max(76, h - 8), 14, true, true, sl.color);
    ctx.fillStyle = "#f8fafc";
    ctx.font = "bold 30px sans-serif";
    ctx.fillText(`${sl.name}`, rx + 24, drawY + 42);
    ctx.fillStyle = sl.color;
    ctx.font = "bold 36px sans-serif";
    ctx.textAlign = "right";
    ctx.fillText(`¥${sl.yuan.toFixed(1)} (${sl.pct}%)`, rx + 546, drawY + 46);
    ctx.textAlign = "left";
    ctx.globalAlpha = 1;
    curY += h;
  });

  drawSubtitles(ctx, activeEvent);
}

/* ---------- Scheme D: Precision Deep-Blue Blueprint (Dense vs MoE Sparse) ---------- */
function drawSchemeD(ctx, scheme, t, dur, activeEvent) {
  const p = clamp01(t / Math.max(1, dur));
  ctx.fillStyle = "#040b1a";
  ctx.fillRect(0, 0, 1080, 1920);

  // Blueprint grid
  ctx.strokeStyle = "rgba(59, 130, 246, 0.14)";
  ctx.lineWidth = 1;
  for (let x = 0; x <= 1080; x += 60) { ctx.beginPath(); ctx.moveTo(x, 0); ctx.lineTo(x, 1920); ctx.stroke(); }
  for (let y = 0; y <= 1920; y += 60) { ctx.beginPath(); ctx.moveTo(0, y); ctx.lineTo(1080, y); ctx.stroke(); }

  drawBadgeAndHeader(ctx, scheme, activeEvent ? activeEvent.label : "BLUEPRINT // MoE", "#60a5fa");

  // Top box: Dense Model (All 32 firing hot)
  ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
  roundRect(ctx, 56, 330, 968, 390, 20, true, true, "#f97316");
  ctx.fillStyle = "#fb923c";
  ctx.font = "bold 28px sans-serif";
  ctx.fillText("传统稠密模型 (DENSE) · 100% 神经元全量唤醒", 88, 384);

  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 8; c++) {
      const nx = 120 + c * 118;
      const ny = 445 + r * 68;
      const pulse = 0.65 + 0.35 * Math.sin(t * 7 + r + c);
      ctx.fillStyle = `rgba(249, 115, 22, ${pulse})`;
      ctx.beginPath(); ctx.arc(nx, ny, 16, 0, Math.PI * 2); ctx.fill();
    }
  }

  // Bottom box: MoE Sparse Model (Router + 4 active experts)
  ctx.fillStyle = "rgba(15, 23, 42, 0.9)";
  roundRect(ctx, 56, 755, 968, 420, 20, true, true, "#38bdf8");
  ctx.fillStyle = "#38bdf8";
  ctx.font = "bold 28px sans-serif";
  ctx.fillText("稀疏专家路由 (MoE) · 仅唤醒 12% 核心专家", 88, 808);

  // Router diamond
  const rx = 160, ry = 975;
  ctx.fillStyle = "#0ea5e9";
  roundRect(ctx, rx - 50, ry - 50, 100, 100, 16, true, true, "#bae6fd");
  ctx.fillStyle = "#ffffff";
  ctx.font = "bold 24px sans-serif";
  ctx.textAlign = "center";
  ctx.fillText("Router", rx, ry + 8);
  ctx.textAlign = "left";

  const activeSet = new Set([1, 5, 10, 14]);
  let idx = 0;
  for (let r = 0; r < 4; r++) {
    for (let c = 0; c < 4; c++) {
      const nx = 440 + c * 165;
      const ny = 865 + r * 74;
      const isActive = activeSet.has(idx);
      if (isActive) {
        ctx.strokeStyle = "#38bdf8";
        ctx.lineWidth = 3;
        ctx.beginPath(); ctx.moveTo(rx + 50, ry); ctx.lineTo(nx, ny); ctx.stroke();
        const u = (t * 1.4 + idx * 0.2) % 1;
        ctx.fillStyle = "#ffffff";
        ctx.beginPath(); ctx.arc(rx + 50 + (nx - rx - 50) * u, ry + (ny - ry) * u, 7, 0, Math.PI * 2); ctx.fill();
        ctx.fillStyle = "#38bdf8";
        ctx.beginPath(); ctx.arc(nx, ny, 20, 0, Math.PI * 2); ctx.fill();
      } else {
        ctx.fillStyle = "#1e293b";
        ctx.beginPath(); ctx.arc(nx, ny, 14, 0, Math.PI * 2); ctx.fill();
      }
      idx++;
    }
  }

  // Cost drop bar comparison
  ctx.fillStyle = "#0e1726";
  roundRect(ctx, 56, 1205, 968, 175, 18, true, true, "#1e3a8a");
  const drop = easeOutCubic((p - 0.35) / 0.5);
  ctx.fillStyle = "#fb923c";
  ctx.font = "bold 26px sans-serif";
  ctx.fillText("传统算力成本 $15.0 / 百万Tokens", 90, 1265);
  ctx.fillRect(90, 1280, 860, 20);
  ctx.fillStyle = "#38bdf8";
  ctx.fillText("MoE 稀疏成本 $1.4 / 百万Tokens (-90.6%)", 90, 1340);
  ctx.fillRect(90, 1352, 860 * (1 - 0.906 * drop), 20);

  drawSubtitles(ctx, activeEvent);
}

/* ---------- Scheme E: Nicky Case Particle Crowd Psychology Simulation ---------- */
const PARTICLES = Array.from({ length: 180 }, (_, i) => {
  const s1 = Math.sin(i * 12.9898) * 43758.5453;
  const s2 = Math.sin(i * 78.233) * 43758.5453;
  const rx = s1 - Math.floor(s1);
  const ry = s2 - Math.floor(s2);
  return {
    bx: 96 + rx * 888,
    by: 420 + ry * 780,
    vx: Math.cos(i * 1.7) * 42,
    vy: Math.sin(i * 2.3) * 42,
    thresh: 0.14 + (i / 180) * 0.72,
    side: i % 2 === 0 ? -1 : 1
  };
});

function drawSchemeE(ctx, scheme, t, dur, activeEvent) {
  const p = clamp01(t / Math.max(1, dur));
  ctx.fillStyle = "#090b10";
  ctx.fillRect(0, 0, 1080, 1920);

  drawBadgeAndHeader(ctx, scheme, activeEvent ? activeEvent.label : "CROWD // DYNAMICS", "#f43f5e");

  // Simulation Arena
  ctx.fillStyle = "#0f131d";
  roundRect(ctx, 56, 360, 968, 890, 24, true, true, "#1f2937");

  const splitStrength = easeOutCubic((p - 0.45) / 0.35);
  const contagionWave = easeOutCubic((p - 0.12) / 0.45);
  const debunkWave = easeOutCubic((p - 0.65) / 0.3);

  let redCount = 0, blueCount = 0;
  PARTICLES.forEach((pt, idx) => {
    let px = pt.bx + Math.sin(t * 1.3 + idx) * 28;
    let py = pt.by + Math.cos(t * 1.1 + idx * 0.7) * 28;

    // Echo chamber split after p > 0.45
    const targetX = pt.side < 0 ? 290 : 790;
    px = px * (1 - splitStrength * 0.58) + targetX * (splitStrength * 0.58);

    let col = "#94a3b8";
    if (idx < 3 || contagionWave > pt.thresh) {
      col = "#f43f5e";
      redCount++;
    }
    if (debunkWave > 0.2 && pt.side > 0 && idx % 6 === 0) {
      col = "#38bdf8";
      blueCount++;
    }

    ctx.fillStyle = col;
    ctx.beginPath();
    ctx.arc(px, py, col === "#f43f5e" ? 10 : 8, 0, Math.PI * 2);
    ctx.fill();
  });

  if (splitStrength > 0.3) {
    ctx.strokeStyle = "rgba(244, 63, 94, 0.45)";
    ctx.setLineDash([10, 10]);
    ctx.lineWidth = 3;
    ctx.beginPath(); ctx.moveTo(540, 390); ctx.lineTo(540, 1220); ctx.stroke();
    ctx.setLineDash([]);
    ctx.fillStyle = "#f43f5e";
    ctx.font = "bold 26px sans-serif";
    ctx.fillText("回音室 A（高情绪站队）", 120, 410);
    ctx.fillStyle = "#38bdf8";
    ctx.fillText("回音室 B（辟谣滞后区）", 630, 410);
  }

  // Live Stats Bar
  const redPct = Math.round((redCount / 180) * 100);
  const bluePct = Math.round((blueCount / 180) * 100);
  ctx.fillStyle = "#111827";
  roundRect(ctx, 56, 1280, 968, 120, 16, true, true, "#1f2937");
  ctx.fillStyle = "#f43f5e";
  ctx.font = "bold 30px sans-serif";
  ctx.fillText(`情绪传染占领: ${redPct}%`, 96, 1352);
  ctx.fillStyle = "#38bdf8";
  ctx.fillText(`辟谣有效触达: ${bluePct}%`, 590, 1352);

  drawSubtitles(ctx, activeEvent);
}

window.SCHEME_RENDERERS = {
  A: drawSchemeA,
  B: drawSchemeB,
  C: drawSchemeC,
  D: drawSchemeD,
  E: drawSchemeE
};
