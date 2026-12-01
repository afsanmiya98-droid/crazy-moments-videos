#!/usr/bin/env python3
"""Make a render copy of a Claude scene: strip the timeline block.
Greedy regex from '// --- N-second timeline' through the LAST 'requestAnimationFrame(tick);'.
The render copy keeps F(t) + CH but never runs the timeline on its own —
the renderer drives F(t) frame by frame instead.
Usage: make_render_copy.py <scene-html> <render-html>
"""
import re, sys
src, dst = sys.argv[1], sys.argv[2]
html = open(src, encoding="utf-8").read()
out, n = re.subn(r"// --- \d+-second timeline.*requestAnimationFrame\(tick\);", "", html, flags=re.DOTALL)
assert n == 1, f"timeline strip matched {n} times in {src}"
assert "function F(" in out or "F = " in out or "F=" in out, f"F missing after strip in {src}"
open(dst, "w", encoding="utf-8").write(out)
print(f"{src} -> {dst} ({len(out)} bytes)")
