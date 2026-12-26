"""Video helpers: blank-clip check and clip joining with ffmpeg.

Original code, MIT licensed.
"""
from __future__ import annotations

import math
import shutil
import subprocess
from pathlib import Path


def ffmpeg_available() -> bool:
    return shutil.which("ffmpeg") is not None


def _run(cmd: list) -> subprocess.CompletedProcess:
    return subprocess.run(cmd, capture_output=True, text=True, timeout=1800)


def frame_std(clip_path: str, at_seconds: float = 1.0) -> float:
    """Standard deviation of one frame's pixels.

    A blank/grey clip (the classic failure when a text encoder is loaded in
    4-bit) has std near 0. A real cartoon frame has std well above 10.
    Pure-stdlib PPM parsing, no numpy needed.
    """
    proc = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", str(at_seconds), "-i", clip_path,
         "-frames:v", "1", "-f", "image2pipe", "-vcodec", "ppm", "-"],
        capture_output=True, timeout=120,
    )
    data = proc.stdout
    if not data.startswith(b"P6"):
        # clip shorter than at_seconds: try first frame
        proc = subprocess.run(
            ["ffmpeg", "-v", "error", "-i", clip_path, "-frames:v", "1",
             "-f", "image2pipe", "-vcodec", "ppm", "-"],
            capture_output=True, timeout=120,
        )
        data = proc.stdout
    if not data.startswith(b"P6"):
        raise RuntimeError("Clip se frame nahi nikal paya. File sahi MP4 hai?")
    # Parse PPM header: P6 <width> <height> <maxval> then binary RGB.
    parts, idx = [], 0
    while len(parts) < 4:
        while idx < len(data) and data[idx:idx + 1].isspace():
            idx += 1
        if data[idx:idx + 1] == b"#":
            while idx < len(data) and data[idx:idx + 1] not in b"\n\r":
                idx += 1
            continue
        start = idx
        while idx < len(data) and not data[idx:idx + 1].isspace():
            idx += 1
        parts.append(data[start:idx])
    idx += 1  # single whitespace after maxval
    pixels = data[idx:]
    if not pixels:
        raise RuntimeError("Frame khaali hai.")
    # Sample every 7th byte for speed; plenty for a blank check.
    sample = pixels[::7]
    mean = sum(sample) / len(sample)
    var = sum((b - mean) ** 2 for b in sample) / len(sample)
    return math.sqrt(var)


def check_clip(clip_path: str) -> dict:
    std = frame_std(clip_path)
    blank = std < 5.0
    return {
        "file": Path(clip_path).name,
        "frame_std": round(std, 2),
        "blank": blank,
        "message": (
            "WARNING: clip khaali (blank/grey) lag raha hai. Dobara generate karo, "
            "text encoder ko 4-bit me mat chalao."
            if blank else
            "Clip sahi hai, andar content dikh raha hai."
        ),
    }


def clip_duration(clip_path: str) -> float:
    proc = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                 "-of", "default=noprint_wrappers=1:nokey=1", clip_path])
    try:
        return float(proc.stdout.strip())
    except ValueError:
        return 0.0


def join_clips(clip_paths: list, out_path: str,
               width: int = 720, height: int = 1280) -> str:
    """Join clips into one vertical video. No blur fill, plain pad.

    Every clip is normalised to the same size/fps/codec first, so clips from
    different Colab sessions join cleanly and the video does not look cut.
    """
    if not clip_paths:
        raise ValueError("Jodne ke liye kam se kam ek clip chahiye.")
    if not ffmpeg_available():
        raise RuntimeError("ffmpeg install nahi hai.")
    out = Path(out_path)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmpdir = out.parent / "_join_tmp"
    tmpdir.mkdir(exist_ok=True)
    normalised = []
    for i, clip in enumerate(clip_paths):
        target = tmpdir / f"part_{i:03d}.mp4"
        vf = (f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
              f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,fps=24,format=yuv420p")
        proc = _run(["ffmpeg", "-y", "-v", "error", "-i", clip,
                     "-f", "lavfi", "-i", "anullsrc=channel_layout=stereo:sample_rate=44100",
                     "-filter_complex", f"[0:v]{vf}[v]",
                     "-map", "[v]", "-map", "1:a", "-shortest",
                     "-c:v", "libx264", "-preset", "medium", "-crf", "20",
                     "-c:a", "aac", "-ar", "44100", str(target)])
        if proc.returncode != 0:
            raise RuntimeError(f"Clip {i + 1} taiyaar nahi hua: {proc.stderr[-400:]}")
        normalised.append(target)
    list_file = tmpdir / "list.txt"
    list_file.write_text(
        "".join(f"file '{p.resolve()}'\n" for p in normalised), encoding="utf-8")
    proc = _run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
                 "-i", str(list_file), "-c", "copy",
                 "-movflags", "+faststart", str(out)])
    if proc.returncode != 0:
        raise RuntimeError(f"Clips nahi jude: {proc.stderr[-400:]}")
    return str(out)


def mux_audio(video_path: str, audio_path: str, out_path: str) -> str:
    proc = _run(["ffmpeg", "-y", "-v", "error", "-i", video_path,
                 "-i", audio_path, "-map", "0:v", "-map", "1:a",
                 "-c:v", "copy", "-c:a", "aac", "-shortest",
                 "-movflags", "+faststart", out_path])
    if proc.returncode != 0:
        raise RuntimeError(f"Awaaz nahi judi: {proc.stderr[-400:]}")
    return out_path


def upscale_video(video_path: str, out_path: str, factor: int = 2) -> str:
    """Higgsfield-style upscale (ffmpeg lanczos + sharpen).

    Sachai: ye AI upscale nahi hai, ye achhi quality ka bada size hai.
    Asli AI upscale ke liye GPU model chahiye hota hai.
    """
    if factor not in (2, 3, 4):
        raise ValueError("Upscale 2x, 3x ya 4x hi ho sakta hai.")
    vf = (f"scale=iw*{factor}:ih*{factor}:flags=lanczos,"
          "unsharp=5:5:0.6:5:5:0.0,format=yuv420p")
    proc = _run(["ffmpeg", "-y", "-v", "error", "-i", video_path,
                 "-vf", vf, "-c:v", "libx264", "-preset", "medium",
                 "-crf", "18", "-c:a", "copy",
                 "-movflags", "+faststart", out_path])
    if proc.returncode != 0:
        raise RuntimeError(f"Upscale nahi hua: {proc.stderr[-400:]}")
    return out_path


def last_frame(video_path: str, out_path: str) -> str:
    """Video extend ke liye pichhle clip ka aakhri frame nikalo.

    Agla clip isi frame se shuru hoga, isliye video kata hua nahi lagega
    aur scene ek dusre se match karega.
    """
    proc = _run(["ffmpeg", "-y", "-v", "error", "-sseof", "-0.1",
                 "-i", video_path, "-frames:v", "1", "-q:v", "2", out_path])
    if proc.returncode != 0:
        raise RuntimeError(f"Aakhri frame nahi nikla: {proc.stderr[-400:]}")
    return out_path
