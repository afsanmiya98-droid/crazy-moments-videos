# Crazy Moments Videos

Video projects for the **Crazy Moments BD** YouTube channel and Facebook Reels.
Bengali voiceovers, code-driven cartoon animation, ffmpeg builds.

## Tea stall animation — Rahat & Sumon (10s, 9:16)

Two village friends chatting at a tea stall at sunset. Rahat (blue shirt)
asks: "দোস্ত, একটা কথা জিজ্ঞেস করি?" — Sumon (yellow t-shirt) answers:
"জিজ্ঞেস কর, আমি সব প্রশ্নের উত্তর জানি!"

- `tea-stall/index.html` — the animation, written by Claude (single HTML file,
  SVG characters, steam, birds, talking mouths, blinking, leaves).
- `tea-stall/index-render.html` — same scene with the auto-loop removed,
  driven frame-by-frame by the renderer.
- `tea-stall/render_frames.py` — Playwright renderer (300 frames, 30fps).
- `tea-stall/build_video.sh` — ffmpeg: frames + dialogue + music + subtitles.
- `tea-stall/tea-stall-animation-10s.mp4` — the finished video.

### Render it on GitHub

Actions → **Render tea stall animation** → Run workflow. The finished MP4
is uploaded as an artifact and committed back to the repo.

### Render it locally

```bash
pip install playwright websocket-client
python -m playwright install chromium
python tea-stall/render_frames.py
bash tea-stall/build_video.sh
```
