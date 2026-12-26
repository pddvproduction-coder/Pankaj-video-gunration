"""Free Hindi text-to-speech for dialogue.

Uses edge-tts (free, no API key) if installed, else Piper if installed.
Neither is bundled; both are optional. Original code, MIT licensed.
"""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

# A natural Hindi voice. edge-tts voices are free to use.
DEFAULT_VOICE = "hi-IN-SwaraNeural"
MALE_VOICE = "hi-IN-MadhurNeural"


def tts_available() -> dict:
    return {
        "edge_tts": shutil.which("edge-tts") is not None,
        "piper": shutil.which("piper") is not None,
    }


def speak(text: str, out_path: str, voice: str = DEFAULT_VOICE) -> str:
    """Convert one dialogue line to an MP3/WAV file. Raises with a clear
    Hindi message when no free TTS engine is installed."""
    Path(out_path).parent.mkdir(parents=True, exist_ok=True)
    if shutil.which("edge-tts"):
        proc = subprocess.run(
            ["edge-tts", "--voice", voice, "--text", text,
             "--write-media", out_path],
            capture_output=True, text=True, timeout=300,
        )
        if proc.returncode == 0 and Path(out_path).exists():
            return out_path
        raise RuntimeError(f"edge-tts fail hua: {proc.stderr[-300:]}")
    if shutil.which("piper"):
        proc = subprocess.run(
            ["piper", "--output_file", out_path],
            input=text, capture_output=True, text=True, timeout=300,
        )
        if proc.returncode == 0 and Path(out_path).exists():
            return out_path
        raise RuntimeError(f"Piper fail hua: {proc.stderr[-300:]}")
    raise RuntimeError(
        "Koi free TTS install nahi hai. Chalao: pip install edge-tts "
        "(free hai, API key nahi lagti)."
    )


def dialogue_track(scenes: list, clip_durations: list, workdir: str,
                   voice: str = DEFAULT_VOICE) -> str:
    """Build one audio track: each scene's dialogue padded to its clip length,
    so voice and picture stay in sync after joining."""
    work = Path(workdir)
    work.mkdir(parents=True, exist_ok=True)
    parts = []
    for i, (scene, dur) in enumerate(zip(scenes, clip_durations)):
        raw = work / f"dlg_{i:03d}.mp3"
        padded = work / f"dlg_{i:03d}_pad.wav"
        text = (scene.get("dialogue") or "").strip()
        if text:
            speak(text, str(raw), voice=voice)
            src = ["-i", str(raw)]
        else:
            src = ["-f", "lavfi", "-i",
                   "anullsrc=channel_layout=stereo:sample_rate=44100"]
        proc = subprocess.run(
            ["ffmpeg", "-y", "-v", "error", *src,
             "-af", f"apad,atrim=0:{max(dur, 0.1):.3f}",
             "-ar", "44100", "-ac", "2", str(padded)],
            capture_output=True, text=True, timeout=300,
        )
        if proc.returncode != 0:
            raise RuntimeError(f"Dialogue {i + 1} taiyaar nahi hua: {proc.stderr[-300:]}")
        parts.append(padded)
    list_file = work / "dlg_list.txt"
    list_file.write_text(
        "".join(f"file '{p.resolve()}'\n" for p in parts), encoding="utf-8")
    out = work / "dialogue_track.wav"
    proc = subprocess.run(
        ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
         "-i", str(list_file), "-c", "copy", str(out)],
        capture_output=True, text=True, timeout=300,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Dialogue track nahi bana: {proc.stderr[-300:]}")
    return str(out)
