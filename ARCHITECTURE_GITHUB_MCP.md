# GitHub MCP + 云端直推 MP4 架构指南（本机 0% 渲染负担）

这套架构完全由 **Gemini「任务（Carbon）」云端主机** 负责调研、渲染、质检和出片，**你的 Mac 本机只做 `git pull` 审阅、录音与一键传抖音草稿**：

```text
  [Gemini 任务 (Carbon) · Google 云端 Linux 主机]
   ├── 开启「网络访问」开关 (联网查最新事实/证据图)
   ├── 挂载 @GitHub MCP Server (读 feedback.json / schemes_data.json)
   └── 云端原生 git push (通过单仓库 Deploy Key)
             │  直接把云端渲染好的 1080×1920 60fps output.mp4 推上仓库
             ▼
     [GitHub 仓库 leijiexuray-art/douyin-ai-studio (main)]  ◄── 随时回滚任意版本
             ▲
             │  本机一键 git pull（不跑任何视频渲染）
  [本机 Mac 审阅工作台 http://127.0.0.1:8765]
   ├── 自动发现并播放 episodes/scheme_X/output.mp4
   ├── 🎙 录入你的普通话校准声线 (voice_profile/my_voice_clean.wav)
   ├── ✎ 带时间点提交修改意见 → 自动 commit & push
   └── ✓ 确认后传抖音草稿箱 (标题/话题/置顶评论/AI声明全预填)
```

---

## 为什么结合「@GitHub MCP Server + 云端 Deploy Key `git push`」？

* **`@GitHub MCP Server` 负责结构化读写**：非常适合读取 `review_studio/schemes_data.json`、`review_studio/feedback.json` 和提交小文本文件；但 MCP 的工具调用是走大模型文本 Token 传输，面对 **15~35 MB 的二进制 `.mp4` 视频** 或上百 KB 的嵌入式素材很容易卡死。
* **云端容器原生 `git push` 负责传成片**：因为任务模式已开启「远程计算机的网络访问权限」，Gemini 云端容器用单仓库只限本库写入的 **Deploy Key** 执行 `git push`，几秒钟就能把云端刚渲染好的 `output.mp4` 和 `qa_5x5.png` 推回 GitHub，彻底绕开浏览器 `blob:` 下载弹窗，也绝不在你的 Mac 上重跑任何视频！

---

## 一、Gemini 连接 GitHub 官方 MCP 三步配对

1. **开云端主机**：Gemini 切到 **「任务（Carbon）」** 模式，`设置 → 任务设置` 开启 **「远程计算机的网络访问权限」**。
2. **填回调地址**：`自定义 → 关联应用 → + 自定义` 填入 `https://api.githubcopilot.com/mcp/`（⚠️ **切勿加 `/readonly`**），复制回调地址。
3. **两头对暗号**：在 GitHub 新建 OAuth App 填入回调地址，将 `Client ID` 与 `Client Secret` 填回 Gemini 授权。

## 二、安全提示

* **单仓库 Deploy Key 仅限 `leijiexuray-art/douyin-ai-studio` 写入**（位于本机 `~/.ssh/douyin_cloud_deploy_ed25519`，严禁将任何私钥提交进仓库），随时可在 GitHub 仓库 `Settings → Deploy keys` 一键删除收回权限。
