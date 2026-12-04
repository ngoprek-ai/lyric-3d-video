#!/usr/bin/env python3
"""Scaffold a 3D lyric-video project from the engine template (Windows/macOS/Linux).
usage: python new_project.py /path/to/project
"""
import json, pathlib, shutil, subprocess, sys


def main():
    if len(sys.argv) < 2 or not sys.argv[1].strip():
        raise SystemExit("usage: python new_project.py PROJECT_DIR")
    skill = pathlib.Path(__file__).resolve().parent.parent
    dst = pathlib.Path(sys.argv[1]).resolve()
    dst.mkdir(parents=True, exist_ok=True)

    template = skill / "assets" / "template"
    shutil.copytree(template, dst, dirs_exist_ok=True)
    for sub in ("work", "renders", "assets/audio"):
        (dst / sub).mkdir(parents=True, exist_ok=True)

    meta = {"id": dst.name, "name": dst.name}
    (dst / "meta.json").write_text(json.dumps(meta, indent=2) + "\n", encoding="utf-8")

    subprocess.run([sys.executable, str(skill / "scripts" / "fontjson.py"), str(dst)], check=True)
    print(f"project ready: {dst}  (next: analyze_song.py, song.json, lyrics.txt, prep.py)")


if __name__ == "__main__":
    main()
