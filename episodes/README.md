# Episodes Contract (GitHub MCP Cloud Producer ↔ Local Review Studio)

Each scheme lives under `episodes/scheme_<ID>/` (`scheme_A` .. `scheme_E`).

## Files Produced by Gemini Task (Carbon) via GitHub MCP
- `episodes/scheme_<ID>/render.py`: Self-contained Python + FFmpeg renderer (supports optional `--voice <wav>` override when the user records their personal Mandarin voice locally).
- `episodes/scheme_<ID>/spec.json`: Verified sources, timestamps, spoken lines, and scene metadata.
- `episodes/scheme_<ID>/qa_5x5.png`: 5×5 contact sheet generated & visually inspected by Carbon before commit.
- `episodes/scheme_<ID>/output.mp4`: Final 1080×1920 60fps MP4 (`<= 35 MB` for smooth Git push).

## Feedback Loop
1. Local Review Studio (`http://127.0.0.1:8765`) writes user revision notes to `review_studio/feedback.json` and metadata to `review_studio/schemes_data.json`, then pushes to GitHub.
2. Gemini Task (Carbon) reads `review_studio/feedback.json` via GitHub MCP, updates `episodes/scheme_<ID>/render.py` + `output.mp4` + `qa_5x5.png`, and commits directly to `main`.
3. Clicking **「⇄ 同步 GitHub」** locally pulls the updated episode and mounts it automatically into the 9:16 player.
