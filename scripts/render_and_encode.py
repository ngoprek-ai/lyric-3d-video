#!/usr/bin/env python3
"""Render the project at delivery quality, then make the upload copies (Windows/macOS/Linux).
usage: python render_and_encode.py PROJECT_DIR NAME   (e.g. ... selfaware_v1)
-> renders/NAME_master.mp4 (huge: grain), NAME_upload.mp4 (<30 MB, 2-pass), NAME_upload_nomusic.mp4
"""
import os, pathlib, re, shutil, subprocess, sys


def main():
    if len(sys.argv) < 3:
        raise SystemExit("usage: python render_and_encode.py PROJECT_DIR NAME")
    proj = pathlib.Path(sys.argv[1]).resolve()
    name = sys.argv[2]
    npx = shutil.which("npx") or shutil.which("npx.cmd") or "npx"

    # 1. Check project
    chk = subprocess.run([npx, "hyperframes@0.8.161", "check", "."], cwd=proj, capture_output=True, text=True)
    for line in (chk.stdout + "\n" + chk.stderr).splitlines():
        if re.search(r"error\(s\)", line):
            print(line)

    # 2. Render master
    env = os.environ.copy()
    env["HF_CAPTURE_PARALLEL_STREAM"] = "true"
    master = proj / "renders" / f"{name}_master.mp4"
    log_path = proj / "work" / f"render_{name}.log"
    (proj / "renders").mkdir(parents=True, exist_ok=True)
    (proj / "work").mkdir(parents=True, exist_ok=True)

    with open(log_path, "w", encoding="utf-8") as logf:
        subprocess.run(
            [npx, "hyperframes@0.8.161", "render", ".", "-o", str(master), "--quality", "delivery", "--fps", "30"],
            cwd=proj, env=env, stdout=logf, stderr=subprocess.STDOUT, check=True
        )

    lines = log_path.read_text(encoding="utf-8", errors="replace").splitlines()
    ansi_re = re.compile(r"\x1b\[[0-9;]*m")
    for l in lines[-4:-2]:
        print(ansi_re.sub("", l))

    # 3. Probe duration & calculate 2-pass target bitrate (~27 MB total)
    dur_str = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(master)],
        text=True
    ).strip()
    dur = float(dur_str)
    vb = int(27 * 8 * 1000 / dur - 192)
    maxrate = int(vb * 17 / 10)
    bufsize = int(vb * 2)

    renders = proj / "renders"
    passlog = proj / "work" / "p2"
    upload = renders / f"{name}_upload.mp4"
    nomusic = renders / f"{name}_upload_nomusic.mp4"

    # Pass 1
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(master),
        "-c:v", "libx264", "-preset", "slow", "-b:v", f"{vb}k",
        "-pass", "1", "-passlogfile", str(passlog), "-an", "-f", "null", os.devnull
    ], check=True)

    # Pass 2
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(master),
        "-c:v", "libx264", "-preset", "slow", "-b:v", f"{vb}k",
        "-maxrate", f"{maxrate}k", "-bufsize", f"{bufsize}k",
        "-pass", "2", "-passlogfile", str(passlog),
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(upload)
    ], check=True)

    # No-music copy
    subprocess.run([
        "ffmpeg", "-v", "error", "-y", "-i", str(upload),
        "-c:v", "copy", "-an", "-movflags", "+faststart", str(nomusic)
    ], check=True)

    # Cleanup 2-pass log files
    for p in (proj / "work").glob("p2*"):
        p.unlink(missing_ok=True)

    for f in (master, upload, nomusic):
        mb = f.stat().st_size / (1024 * 1024)
        print(f"{f.name}: {mb:.2f} MB")


if __name__ == "__main__":
    main()
