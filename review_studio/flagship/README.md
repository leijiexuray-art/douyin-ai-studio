# 《光的引力》制作记录

42 秒，30 fps。横版 1920 × 1080，竖版 1080 × 1920。成片在 `../static/film`。两版以同一摄影机帧号重排版面。声音实测 −15.1 LUFS，真峰值 −0.6 dBTP。

在独立临时目录准备 Three.js 0.180.0 的 npm 包解压目录 `package/build` 与 OrenCut 仓库 `orencut/`，版本 `1d0a2912da295430bc11c15149a12fd4b5c5f742`。用其 `scripts/build-component-packs.py` 生成 33 份公开包。线上使用的浏览器渲染器增加了品牌、金额、副标题图层。原场景和引擎许可见 `../static/motion/NOTICE` 与 `../static/motion/LICENSE`。网页重绘用 #27 的滚数曲线，#19 的标记升起轨迹，#23 的矩阵运动路径及 #07 的双行标题节奏。

本地底片分别为 `Microchip_with_glowing_neon_circ…_a3be87f5.mp4`、`Glowing_AI_neural_network_sphere_7af4f180.mp4`、`Playing_cards_exploding_on_stage_4bd2bc1b.mp4`、`AI_neural_network_sphere_pulsing_e28cd616.mp4`。按顺序以 M、G、P、A 为前缀，用 FFmpeg 的 `-vf fps=30 -q:v 1` 解码至 `plates/M%03d.jpg` 等。运行 `render.py preview` 检查镜头，`render.py cover` 生成无字封面，`render.py` 生成两版 JPEG 序列。使用本机 Chrome Headless、Metal、Playwright、Pillow。

旁白逐条使用 `../static/film/gravity.vtt` 的六段台词。Gemini 3.8 Flash TTS 的风格输入为 “A deep, restrained cinematic trailer narrator. Standard Mandarin Chinese, intimate close microphone, low pitch, deliberate slow pace. Quiet power. Short dramatic pause at each comma. No extra words.” 将授权合成后的单声道 48 kHz PCM16 写至 `voice/0.wav` 到 `voice/5.wav`，运行 `score.py` 生成原创配乐、音效和旁白混音。原始音色与服务凭据不随仓库分发。

用 FFmpeg 对 `mix.wav` 两遍 loudnorm，目标 I=−15、TP=−1.8、LRA=8。视频使用 h264_videotoolbox 4030k、GOP 60、yuv420p、BT.709，音频 AAC 192k，开启 faststart。交付前用 ebur128 和 blackdetect 复测。
