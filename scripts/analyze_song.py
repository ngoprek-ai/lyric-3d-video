#!/usr/bin/env python3
"""Map a song before cutting a lyric video: tempo grid, downbeat phase, loudness
structure, drop candidates, and where given keywords are sung.

Prints TIMES AND NUMBERS ONLY — never the transcribed lyric text (song lyrics are
copyrighted; the display text must come from the user's own lyrics file).

usage: analyze_song.py PROJECT_DIR SONG.mp3 [--keywords first,last]
writes PROJECT_DIR/work/song.mp3 (copy), work/song16.wav, work/songw.json (whisper words)
"""
import argparse, json, pathlib, re, shutil, subprocess
import numpy as np, librosa

MODEL = pathlib.Path.home() / ".cache/hyperframes/whisper/models/ggml-large-v3.bin"


def transcribe_words(w16: pathlib.Path, wj: pathlib.Path, lang: str, whisper_model: str):
    if shutil.which("whisper-cli") and MODEL.exists():
        subprocess.run(
            ["whisper-cli", "-m", str(MODEL), "-l", lang, "-f", str(w16), "-ml", "1", "-sow", "-ojf", "-of", str(wj.with_suffix(""))],
            check=True, capture_output=True
        )
        return

    # Cross-platform Python fallback: faster-whisper -> openai-whisper
    transcription = []
    try:
        from faster_whisper import WhisperModel
        print(f"transcribing with faster-whisper ({whisper_model}, lang={lang})...")
        def _run_fw(dev, ctype):
            m = WhisperModel(whisper_model, device=dev, compute_type=ctype)
            segs, _ = m.transcribe(str(w16), language=lang if lang != "auto" else None, word_timestamps=True)
            out = []
            for seg in segs:
                for w in (seg.words or []):
                    txt = (w.word or "").strip()
                    if txt:
                        out.append({
                            "offsets": {"from": int(round(w.start * 1000)), "to": int(round(w.end * 1000))},
                            "text": txt,
                        })
            return out
        try:
            transcription = _run_fw("auto", "auto")
        except RuntimeError:
            print("faster-whisper GPU unavailable, falling back to CPU (int8)...")
            transcription = _run_fw("cpu", "int8")
    except ImportError:
        try:
            import whisper
            print(f"transcribing with openai-whisper ({whisper_model}, lang={lang})...")
            model = whisper.load_model(whisper_model)
            res = model.transcribe(str(w16), language=lang if lang != "auto" else None, word_timestamps=True)
            for seg in res.get("segments", []):
                for w in seg.get("words", []):
                    txt = (w.get("word") or "").strip()
                    if txt:
                        transcription.append({
                            "offsets": {"from": int(round(w["start"] * 1000)), "to": int(round(w["end"] * 1000))},
                            "text": txt,
                        })
        except ImportError:
            raise SystemExit("Neither whisper-cli (+ model) nor faster-whisper / openai-whisper is available.")

    wj.write_text(json.dumps({"transcription": transcription}, ensure_ascii=False), encoding="utf-8")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("project"); ap.add_argument("song"); ap.add_argument("--keywords", default="")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--whisper-model", default="small", help="Model for faster-whisper/openai-whisper fallback (e.g. small, medium, large-v3)")
    a = ap.parse_args()
    work = pathlib.Path(a.project) / "work"; work.mkdir(parents=True, exist_ok=True)
    song = work / "song.mp3"
    if not song.exists():
        shutil.copy(a.song, song)
    y, sr = librosa.load(song, sr=22050, mono=True)
    dur = len(y) / sr
    tempo, beats = librosa.beat.beat_track(y=y, sr=sr, units="time")
    ibi = float(np.median(np.diff(beats)))
    print(f"duration {dur:.2f}s  tracker tempo {float(np.atleast_1d(tempo)[0]):.2f} BPM  median beat {ibi:.4f}s ({60/ibi:.2f} BPM)")
    # 8-phase kick/snare pattern on the tracked grid: tells you which beat is the downbeat
    # and whether the 'beat' is really an eighth (snare every 4 tracked beats => half-time feel).
    S = np.abs(librosa.stft(y, n_fft=2048, hop_length=256)); f = librosa.fft_frequencies(sr=sr, n_fft=2048)
    fr = librosa.time_to_frames(beats, sr=sr, hop_length=256); fr = np.clip(fr, 0, S.shape[1] - 1)
    lo = S[(f > 30) & (f < 150)].sum(0)[fr]; mid = S[(f > 1500) & (f < 5000)].sum(0)[fr]
    print("phase  kick  snare   (first tracked beat at %.3fs)" % beats[0])
    for ph in range(8):
        print(f"  {ph}   {lo[ph::8].mean():7.0f} {mid[ph::8].mean():7.0f}")
    # loudness per 2 s and drop candidates (a dip followed by a jump)
    h = sr * 2; n = len(y) // h
    r = 20 * np.log10(np.sqrt((y[: n * h].reshape(n, h) ** 2).mean(1)) + 1e-9)
    print("loudness/2s:", " ".join(f"{i*2}:{v:.0f}" for i, v in enumerate(r)))
    q = sr // 4; m = len(y) // q
    rq = 20 * np.log10(np.sqrt((y[: m * q].reshape(m, q) ** 2).mean(1)) + 1e-9)
    drops = [i * 0.25 for i in range(2, m) if rq[i - 1] < rq[i] - 7 and rq[i - 2] < rq[i] - 7]
    print("drop candidates (s):", [round(x, 2) for x in drops[:40]])
    # whisper words (plain clock — DTW squeezes timing under music)
    w16 = work / "song16.wav"; wj = work / "songw.json"
    if not wj.exists():
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(song), "-ar", "16000", "-ac", "1", str(w16)], check=True)
        transcribe_words(w16, wj, a.lang, a.whisper_model)
    d = json.load(open(wj, encoding="utf-8"))
    ws = [(s["offsets"]["from"] / 1000, re.sub(r"[^a-z0-9]", "", s["text"].lower())) for s in d["transcription"] if s["text"].strip()]
    print(f"whisper: {len(ws)} words")
    for k in [k.strip().lower() for k in a.keywords.split(",") if k.strip()]:
        print(f"  '{k}' sung at:", [round(t, 2) for t, w in ws if w == re.sub(r'[^a-z0-9]', '', k)])


if __name__ == "__main__":
    main()
