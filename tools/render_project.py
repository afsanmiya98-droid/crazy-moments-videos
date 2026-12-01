#!/usr/bin/env python3
"""Render a project's scenes to frames with Playwright (GitHub Actions + local).
Usage: render_project.py <project-dir> [scene-id ...]
- For each scenes/<id>.html (or the given ids): read the scene length from
  the '// --- N-second timeline' marker in the HTML (default 10s, or an
  <!-- DURATION: N --> comment), strip the timeline to <id>-render.html,
  then render 30fps JPEG frames to scenes/<id>-frames/f%04d.jpg.
- Frames are 1080x1920 (Playwright viewport) — no crop needed at build time.
Requires: pip install playwright && python -m playwright install chromium
"""
import os
import re
import subprocess
import sys

FPS = 30


def scene_duration(html_path, default=10):
    """Scene length in seconds, from the timeline marker (or DURATION comment)."""
    text = open(html_path, encoding="utf-8").read()
    m = re.search(r"// --- (\d+)-second timeline", text)
    if m:
        return int(m.group(1))
    m = re.search(r"<!--\s*DURATION:\s*(\d+)\s*-->", text)
    if m:
        return int(m.group(1))
    return default


def scene_ids(project_dir, wanted):
    scenes_dir = os.path.join(project_dir, "scenes")
    if wanted:
        return wanted
    ids = []
    for f in sorted(os.listdir(scenes_dir)):
        if f.endswith(".html") and not f.endswith("-render.html"):
            ids.append(f[:-5])
    if not ids:
        sys.exit(f"no scene HTML files in {scenes_dir}")
    return ids


def main():
    if len(sys.argv) < 2:
        sys.exit("usage: render_project.py <project-dir> [scene-id ...]")
    project_dir = os.path.abspath(sys.argv[1])
    ids = scene_ids(project_dir, sys.argv[2:])
    scenes_dir = os.path.join(project_dir, "scenes")
    here = os.path.dirname(os.path.abspath(__file__))

    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        browser = p.chromium.launch(args=["--no-sandbox"])
        page = browser.new_page(viewport={"width": 1080, "height": 1920})
        for sid in ids:
            src = os.path.join(scenes_dir, sid + ".html")
            render = os.path.join(scenes_dir, sid + "-render.html")
            frames_dir = os.path.join(scenes_dir, sid + "-frames")
            dur = scene_duration(src)
            n = dur * FPS
            subprocess.run([sys.executable,
                            os.path.join(here, "make_render_copy.py"),
                            src, render], check=True)
            os.makedirs(frames_dir, exist_ok=True)
            page.goto("file://" + render)
            page.wait_for_timeout(1500)
            assert page.evaluate("typeof F") == "function", f"F missing in {src}"
            for i in range(n):
                page.evaluate(f"F({i / FPS})")
                page.screenshot(path=os.path.join(frames_dir, f"f{i:04d}.jpg"),
                                type="jpeg", quality=88)
                if i % 60 == 0:
                    print(f"{sid}: frame {i}/{n}", flush=True)
            print(f"{sid}: DONE {n} frames ({dur}s)", flush=True)
        browser.close()


if __name__ == "__main__":
    main()
