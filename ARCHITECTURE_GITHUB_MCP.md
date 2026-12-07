# GitHub MCP + Google Drive 双通道云端架构指南（本机 0% 渲染负担）

这套已实测跑通的架构由 **Gemini「任务（Carbon）」云端主机** 全权负责联网调研、代码渲染、质检和出片，**你的 Mac 本机只做拉取审阅、个人声线录入与一键传抖音草稿**：

```text
  [Gemini 任务 (Carbon) · Google 云端主机]
   ├── 开启「网络访问」开关 (联网查最新事实/证据图)
   ├── @GitHub MCP Server ──► 读写 schemes_data.json / feedback.json / 文档状态
   └── Google Workspace Drive 工具 ──► 直接上传云端渲染好的 1080×1920 60fps MP4
                                              │
          ┌───────────────────────────────────┴───────────────────────────────────┐
          ▼                                                                       ▼
  [GitHub 仓库 main]  ◄── 版本历史 & 任意节点一键回滚 ──►  [Google Drive (gdrive CLI 秒级拉取)]
          └───────────────────────────────────┬───────────────────────────────────┘
                                              ▼
                       [本机 Mac 审阅工作台 http://127.0.0.1:8765]
                        ├── 自动发现并播放 5/5 方案真成片 (episodes/scheme_A..E/output.mp4)
                        ├── 🎙 录入你的普通话校准声线 (voice_profile/my_voice_clean.wav)
                        ├── ✎ 带时间点提交修改意见 → 自动 commit & push
                        └── ✓ 确认后传抖音草稿箱 (标题/话题/置顶评论/AI声明全预填)
```

---

## 为什么「GitHub MCP + Google Drive」双通道最稳？

1. **`@GitHub MCP Server` 负责配置、修改意见与代码回滚**：读写 `review_studio/schemes_data.json`、`review_studio/feedback.json` 和小文本文件秒级稳定，随时可回滚任意历史版本。
2. **Google Drive (`gdrive`) 负责二进制 MP4 云端传输**：Gemini 云端容器既不开放对外 SSH `git push`，也不适合在 MCP 对话里塞几十 MB 的二进制 Token；但 Gemini 内置的 **Google Workspace Drive 上传工具**（单次上限 10 MB Base64 / ~7.4 MB 原始 MP4，两遍高压缩 H.264 1080×1920 60fps 完全够用且画质极清晰）可直接把云端成片送进你的 Google Drive，本机通过官方 `gdrive` 插件秒级拉取入库并归档到 GitHub。
