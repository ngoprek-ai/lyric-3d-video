# lyric-3d-video — a Claude Code skill

Give Claude a song and its lyrics; get back a vertical (9:16) 3D kinetic-typography lyric video where every
sung word lands as a real extruded 3D object, on the beat.

![frames from a video made with this skill](docs/demo.jpg)

What it builds:
- **Word-level sync** — every lyric word is aligned to the moment it is sung (whisper + onset snapping).
- **Beat-locked** — tempo, downbeat and the chorus drop are detected; cuts, camera hits and effects land on the grid.
- **Real 3D type** — letters extruded from fonts with bevels, clearcoat and shadows; they sway so you see their depth.
- **Camera & lens** — 10-subframe motion blur, thin-lens depth of field, whip cuts, shake and zoom-blur on hits.
- **A world** — glossy 3D elements around the words, a drop shockwave, lyric-tied objects, a physics pile finale.
- **Audio-reactive** — the kick and hi-hat drive lens punches, aberration and element pulses.
- **Delivery** — a master render plus a <30 MB upload copy and a no-music copy.

## Install
- **Claude Code:**
  ```bash
  git clone https://github.com/ngoprek-ai/lyric-3d-video ~/.claude/skills/lyric-3d-video
  ```
- **Antigravity (Windows):**
  ```powershell
  git clone https://github.com/ngoprek-ai/lyric-3d-video "$env:USERPROFILE\.gemini\config\skills\lyric-3d-video"
  ```
Then just ask your agent: *"make a 3D lyric video for the chorus of this song"* and give it the audio file and the lyrics.

## Requirements
- **Windows or macOS**
  - **macOS:** uses built-in system fonts (Futura, Avenir Next Condensed, Bodoni 72, SignPainter, Arial Rounded).
  - **Windows:** automatically maps the 5 font slots (`FC`, `AVC`, `BODB`, `SCR`, `RND`) to installed Windows fonts (with built-in fallbacks such as Impact, Arial Bold Italic, Georgia Bold, Segoe Script, Arial Black) and bundles `fc.ttf` into the project so headless Chromium renders cleanly.
- [Claude Code](https://claude.com/claude-code) or Antigravity
- `ffmpeg` & `ffprobe`
- Word-level transcription (either one):
  - `whisper-cli` ([whisper.cpp](https://github.com/ggml-org/whisper.cpp)) with `ggml-large-v3.bin` in `~/.cache/hyperframes/whisper/models/`, **or**
  - Python `faster-whisper` (auto CPU `int8` fallback on Windows) or `openai-whisper`
- Python 3 with `librosa soundfile numpy fonttools`
- Node.js (rendering runs through [HyperFrames](https://hyperframes.heygen.com) via `npx`)

Rendering is local and heavy: about 6–7 minutes for 40 seconds of video (tested on Apple Silicon Mac and Windows + NVIDIA GTX 1660 SUPER).

## Cross-platform scripts (Windows + macOS + Linux)
- `scripts/new_project.py` — cross-platform replacement for `new_project.sh`
- `scripts/render_and_encode.py` — cross-platform replacement for `render_and_encode.sh` (uses `os.devnull` for 2-pass `ffmpeg`)
- `scripts/fontjson.py` — auto-detects Windows vs macOS fonts + UTF-8 output
- `scripts/analyze_song.py` — auto-falls back from `whisper-cli` to `faster-whisper` (with CPU `int8` fallback) or `openai-whisper`
- `scripts/prep.py` — UTF-8 safe on Windows

## Notes
- **Lyrics are yours to supply.** The skill never writes song lyrics on its own — it uses the lyrics you give it.
- **Music rights:** platforms may mute uploads that contain copyrighted songs. The skill also outputs a no-music
  copy so you can add the track from the platform's own music library.
- The shipped engine is tuned for a 12-line pre-chorus + chorus; `references/engine.md` explains how to fit any song.

## License
MIT for this skill's code (see `LICENSE`). Bundled third-party libraries keep their own licenses — see `THIRD_PARTY.md`.
