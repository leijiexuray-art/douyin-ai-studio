# GitHub MCP 云端-本地解耦架构指南

告别“Mac 独占共享目录”和“手动下载压缩包/blob 弹窗卡死当苦力”，这套架构以 **GitHub 私有仓库** 为唯一真源（Single Source of Truth）：
- **云端生产者**：Gemini「任务（Carbon）」打开联网开关 + 挂载 **GitHub 官方可写 MCP**，即使 Mac 关机也能在云端独立调研、跑 Python+FFmpeg、质检并直接提交代码与成片到仓库。
- **本地审阅与发布端**：Mac 上的审阅工作台（`http://127.0.0.1:8765`）一键 `git pull` 挂载成片、录入你的专属普通话声线、提交带时间戳修改意见并 `git push`，支持任意版本一键 Git 回滚，确认无误后传抖音草稿箱。

```text
  [Gemini 任务 (Carbon) · 云端主机]
   ├── 开启「网络访问」开关 (联网查最新事实/证据图)
   └── 挂载 GitHub 官方 MCP (无 /readonly)
             │  读取 feedback.json / 提交 episodes/scheme_X/*
             ▼
     [GitHub 私有仓库 (main)]  ◄──── 随时回滚任意版本
             ▲
             │  一键同步 (git pull / git push)
  [本机 Mac 审阅工作台 :8765]
   ├── 自动发现并播放 episodes/scheme_X/output.mp4
   ├── 🎙 录入你的普通话校准声线 (voice_profile/my_voice_clean.wav)
   ├── ✎ 带时间点提交修改意见 → 自动 commit & push
   └── ✓ 确认后传抖音草稿箱 (标题/话题/置顶评论/AI声明全预填)
```

---

## 三步搞定 Gemini 连接 GitHub 官方 MCP

1. **开云端主机（开启网络开关）**
   - 在 Gemini 切换到 **「任务（Task）」** 模式（推荐选 `Carbon`），并在设置/工具栏手动开启 **网络访问（Network Access）** 开关。
2. **填回调地址（加自定义连接器，切勿加 `/readonly`）**
   - 在 Gemini 的 **自定义连接器（Custom Connector）** 中新增 MCP：
     - **MCP Server URL**：`https://api.githubcopilot.com/mcp/`
     - ⚠️ **注意**：千万不要在末尾加 `/readonly`，否则 Gemini 只能看代码、无法向仓库提交成片和改动！
   - 保存或点击配置后，复制 Gemini 生成的 **OAuth 回调地址（Callback / Redirect URI）**（常见为 `https://vertexaisearch.cloud.google.com/oauth-redirect` 或页面上提示的具体回调链接）。
3. **两头对暗号（GitHub 建 OAuth App 并回填密钥）**
   - 打开 `https://github.com/settings/applications/new` 创建一个新的 **OAuth App**：
     - **Application name**：`Gemini Task Carbon Studio`
     - **Homepage URL**：`https://gemini.google.com`
     - **Authorization callback URL**：粘贴第 2 步从 Gemini 复制的回调地址
   - 创建后复制 **Client ID** 并点击生成 **Client Secret**，把这两个密钥填回 Gemini 自定义连接器完成 OAuth 授权即可。

---

## 派单给 Gemini「任务（Carbon）」的标准云端指令

配对完成后，你在工作台一键点击 **「📋 复制 Gemini 云端派单指令」**，粘到 Gemini「任务（Carbon）」里即可（哪怕电脑关机它也会自己在云端跑完并 Push 到你的仓库）：

> 请通过已授权的 GitHub MCP 连接我的仓库 `leijiexuray-art/douyin-ai-studio`（`main` 分支）：
> 1. 先读取 `review_studio/schemes_data.json` 与 `review_studio/feedback.json`，查看对应方案的最新修改意见和抖音竖屏规格要求；
> 2. 在云端沙盒联网核查 2026 年最新实证数据与原始新闻/财报/档案证据图，制作或按修改意见精修 `1080×1920 60fps` 成片（必含硬证据嵌入 + 发光关系拓扑闭环图 + `AI辅助制作` 角标），并保留可复现的 `render.py`（支持 `--voice` 参数覆盖配音）及 `5×5` 质检图 `qa_5x5.png`；
> 3. 将成片压缩至 `<= 35 MB` 后，通过 GitHub MCP 直接把 `episodes/scheme_<ID>/render.py`、`episodes/scheme_<ID>/spec.json`、`episodes/scheme_<ID>/qa_5x5.png` 与 `episodes/scheme_<ID>/output.mp4` 提交（Commit & Push）到仓库 `main` 分支。
