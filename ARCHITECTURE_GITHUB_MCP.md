# GitHub MCP + Cloudflare Pages 零拉回云端审片架构指南（本机 0% 渲染 & 0% 审片负担）

这套已跑通的云端架构由 **Gemini「任务（Carbon）」云端主机** 全权负责联网调研、代码渲染、质检和出片，通过 **`@GitHub MCP Server`** 写入 GitHub `main` 后，由 **Cloudflare Pages** 自动构建并发布至 **`https://silklab-studio.pages.dev/`**，**你的 Mac 本机无需拉回 MP4 审核，直接在线审阅并一键分发到各社交平台**：

```text
  [Gemini 任务 (Carbon) · Google 云端主机]
   ├── 开启「网络访问」开关 (联网查最新事实/证据图)
   ├── @GitHub MCP Server ──► 读写 schemes_data.json / feedback.json / VIDEO_PRODUCTION_RULES.md
   └── @GitHub MCP Server 或 Google Drive ──► 交付 <= 23 MiB 的 1080×1920 60fps MP4 + qa_5x5.png
                                              │
                                              ▼
                                 [GitHub 仓库 main · MCP 直连]
                                              │
                 ┌────────────────────────────┴────────────────────────────┐
                 ▼                                                         ▼
  [Cloudflare Pages 自动构建]                                   [可选：本机仅在录声线时同步]
   ├── python3 review_studio/build_cloudflare_dist.py            └── review_studio/voice_profile/
   ├── 输出目录：cloud_dist/（单文件均 < 25 MiB）
   └── 在线审片台：https://silklab-studio.pages.dev/
                 │
                 ▼
  [ego lite 浏览器 · 人机协同分发]
   ├── 抖音主号（老雷拆暗账 · 每晚 19:30 日更 1 条）
   └── 小红书 / 快手 / 微信视频号 / B站 同步矩阵
```

---

## 为什么「GitHub MCP + Cloudflare Pages (`silklab-studio.pages.dev`)」最省心？

1. **`@GitHub MCP Server` 全程版本化同步**：配置、规则、修改意见、脚本与成片（`<= 23 MiB`）直接由 Gemini 云端通过 `@GitHub MCP Server` 写入 `main`，任意节点可一键回滚。
2. **Cloudflare Pages 云端直审，免拉回本机**：`build_cloudflare_dist.py` 把静态审阅台、`state.json` 与 `episodes/scheme_*/output.mp4` 打包为 `cloud_dist/`，每次更新直接自动上线 `https://silklab-studio.pages.dev/`（若云端容器不便直接 Push 二进制 MP4，也可继续先传 Google Drive 再由本机/Action 入库，但单文件务必 `<= 23 MiB` 适配 Cloudflare Pages `25 MiB` 单文件上限）。
