#!/usr/bin/env python3
"""Build a project's video from rendered frames + audio, per build.json.
Usage: build_project.py <project-dir> [--build-json PATH] [--segments s1,s2]
         [--dry-run] [--out-dir DIR]
- For each segment in build.json: ONE ffmpeg call (frames + dialogue + music
  slice + SFX) with explicit amix labels, fade in 0.4s / fade out last 0.6s,
  crop/scale to 1080x1920. Frame size is probed: 1080x1783 frames (local CDP
  renderer) get crop=1004:1783:38:0; 1080x1920 Playwright frames scale directly.
- Segments are joined with the concat FILTER + setsar=1 and re-encoded.
  (The concat DEMUXER corrupts AAC audio — never use it.)
- Output: <project>/<output> from build.json (default <project-name>.mp4).
  Duration is verified with ffprobe. The output path is printed; in GitHub
  Actions (GITHUB_OUTPUT set) it is also appended as video=<path> so the
  workflow can upload it as an artifact and commit it back.
- --dry-run prints the ffmpeg commands without running them.
- --segments builds only those segments (and skips the join).
"""
import argparse
import glob
import json
import os
import subprocess
import sys


def run(cmd, dry_run):
    print(" ".join(cmd), flush=True)
    if dry_run:
        return
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        sys.exit(f"ffmpeg failed:\n{' '.join(cmd)}\n{r.stderr[-2000:]}")


def ffprobe_duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "csv=p=0", path], capture_output=True, text=True)
    return float(r.stdout.strip())


def frame_size(frames_dir):
    first = sorted(glob.glob(os.path.join(frames_dir, "f*.jpg")))[0]
    r = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0",
                        "-show_entries", "stream=width,height", "-of", "csv=p=0",
                        first], capture_output=True, text=True)
    w, h = r.stdout.strip().split(",")
    return int(w), int(h)


def build_segment(project_dir, seg, build, out_dir, dry_run):
    sid = seg["id"]
    dur = seg["duration"]
    frames_dir = os.path.join(project_dir, "scenes", sid + "-frames")
    frames = sorted(glob.glob(os.path.join(frames_dir, "f*.jpg")))
    if not frames:
        sys.exit(f"{sid}: no frames in {frames_dir} — render first")
    if len(frames) < dur * build.get("fps", 30):
        print(f"  WARNING {sid}: only {len(frames)} frames for a {dur}s scene "
              f"(expected {dur * build.get('fps', 30)})", file=sys.stderr)
    w, h = frame_size(frames_dir)
    if (w, h) == (1080, 1783):
        vfilter = "crop=1004:1783:38:0,scale=1080:1920"
    else:
        vfilter = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920"
    fade_out_start = dur - 0.6
    vfilter += f",fade=t=in:st=0:d=0.4,fade=t=out:st={fade_out_start}:d=0.6,format=yuv420p"

    inputs = ["-framerate", str(build.get("fps", 30)), "-i",
              os.path.join(frames_dir, "f%04d.jpg")]
    filt = f"[0:v]{vfilter}[vout]"
    amix_labels = []
    idx = 1
    for d in seg.get("dialogue", []):
        path = os.path.join(project_dir, d["file"])
        if not os.path.exists(path):
            sys.exit(f"{sid}: dialogue file missing: {path}")
        inputs += ["-i", path]
        filt += f";[{idx}:a]adelay={d['start_ms']}|{d['start_ms']}[a{idx}]"
        amix_labels.append(f"[a{idx}]")
        idx += 1
    music = build.get("music")
    if music:
        mpath = os.path.join(project_dir, music)
        if not os.path.exists(mpath):
            sys.exit(f"{sid}: music file missing: {mpath}")
        mo = seg.get("music_offset", 0)
        inputs += ["-i", mpath]
        filt += (f";[{idx}:a]volume={build.get('music_volume', 0.45)},"
                 f"atrim={mo}:{mo + dur},asetpts=PTS-STARTPTS[m]")
        amix_labels.append("[m]")
        idx += 1
    for s in seg.get("sfx", []):
        path = os.path.join(project_dir, s["file"])
        if not os.path.exists(path):
            sys.exit(f"{sid}: sfx file missing: {path}")
        inputs += ["-i", path]
        filt += f";[{idx}:a]adelay={s['start_ms']}|{s['start_ms']},volume=0.9[s{idx}]"
        amix_labels.append(f"[s{idx}]")
        idx += 1
    if not amix_labels:
        inputs += ["-f", "lavfi", "-i", "anullsrc=r=44100:cl=stereo"]
        amix_labels = ["[1:a]"]
        count = 1
        filt += ";[1:a]anull[aout]"
    else:
        count = len(amix_labels)
        filt += (f";{''.join(amix_labels)}amix=inputs={count}:normalize=0,"
                 f"apad=whole_dur={dur},atrim=0:{dur}[aout]")
    out = os.path.join(out_dir, sid + ".mp4")
    cmd = (["ffmpeg", "-y", "-v", "error"] + inputs +
           ["-filter_complex", filt, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-r", str(build.get("fps", 30)), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart",
            "-t", str(dur), out])
    run(cmd, dry_run)
    if not dry_run:
        got = ffprobe_duration(out)
        assert abs(got - dur) < 0.1, f"{sid}: got {got}s, expected {dur}s"
        print(f"{sid}: OK {got:.3f}s -> {out}")
    return out


def join_segments(segment_mp4s, output, fps, dry_run):
    inputs = []
    filt = ""
    for i, mp4 in enumerate(segment_mp4s):
        inputs += ["-i", mp4]
        filt += f"[{i}:v]setsar=1[v{i}];"
    filt += "".join(f"[v{i}][{i}:a]" for i in range(len(segment_mp4s)))
    filt += f"concat=n={len(segment_mp4s)}:v=1:a=1[v][a]"
    cmd = (["ffmpeg", "-y", "-v", "error"] + inputs +
           ["-filter_complex", filt, "-map", "[v]", "-map", "[a]",
            "-c:v", "libx264", "-preset", "medium", "-crf", "19",
            "-r", str(fps), "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", output])
    run(cmd, dry_run)
    return output


def main():
    ap = argparse.ArgumentParser(description="Build a project video per build.json.")
    ap.add_argument("project", help="project folder, e.g. projects/school-bhuter-bhoy")
    ap.add_argument("--build-json", help="build.json path (default: <project>/build.json)")
    ap.add_argument("--segments", help="comma-separated segment ids to build (default: all)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--out-dir", help="where segment mp4s go (default: <project>/scenes)")
    args = ap.parse_args()

    project_dir = os.path.abspath(args.project)
    build_path = args.build_json or os.path.join(project_dir, "build.json")
    if not os.path.exists(build_path):
        sys.exit(f"build.json not found: {build_path}")
    build = json.load(open(build_path))
    fps = build.get("fps", 30)
    segments = build["segments"]
    if args.segments:
        wanted = set(args.segments.split(","))
        segments = [s for s in segments if s["id"] in wanted]
        if len(segments) != len(wanted):
            sys.exit(f"unknown segment ids: {wanted - {s['id'] for s in segments}}")
    out_dir = args.out_dir or os.path.join(project_dir, "scenes")
    os.makedirs(out_dir, exist_ok=True)

    seg_mp4s = []
    for seg in segments:
        seg_mp4s.append(build_segment(project_dir, seg, build, out_dir, args.dry_run))

    if args.segments:
        print("partial build — join skipped (only selected segments built)")
        return
    output = os.path.join(project_dir, build.get("output", os.path.basename(project_dir) + ".mp4"))
    join_segments(seg_mp4s, output, fps, args.dry_run)
    if not args.dry_run:
        total = sum(s["duration"] for s in segments)
        got = ffprobe_duration(output)
        assert abs(got - total) < 0.5, f"final: got {got}s, expected ~{total}s"
        print(f"FINAL: {output} ({got:.3f}s, expected ~{total}s)")
        rel = os.path.relpath(output, os.getcwd())
        print(f"video={rel}")
        gh_out = os.environ.get("GITHUB_OUTPUT")
        if gh_out:
            with open(gh_out, "a") as f:
                f.write(f"video={rel}\n")


if __name__ == "__main__":
    main()
