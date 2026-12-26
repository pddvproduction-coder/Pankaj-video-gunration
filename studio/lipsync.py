"""Higgsfield-style lip sync.

Sachai: lip sync ke liye AI model (Wav2Lip, open-source) aur GPU chahiye.
Ye module tab chalega jab user ne Wav2Lip apne computer/Colab par rakha ho
(WAV2LIP_DIR environment variable me uska folder). Na ho to saaf bata deta
hai, jhootha lip sync nahi dikhata. Koi paid API nahi.
Original code, MIT licensed.
"""
from __future__ import annotations

import os
import subprocess
from pathlib import Path


def lipsync_status() -> dict:
    folder = os.environ.get("WAV2LIP_DIR", "")
    ready = bool(folder) and (Path(folder) / "inference.py").exists()
    return {
        "ready": ready,
        "message": (
            "Wav2Lip mila, lip sync chal sakta hai."
            if ready else
            "Lip sync ke liye free open-source Wav2Lip model aur GPU chahiye. "
            "Colab notebook me lip-sync wala hissa diya hai, wahan free T4 par "
            "chalega. Is computer par abhi Wav2Lip nahi hai."
        ),
    }


def lip_sync(video_path: str, audio_path: str, out_path: str) -> str:
    status = lipsync_status()
    if not status["ready"]:
        raise RuntimeError(status["message"])
    folder = Path(os.environ["WAV2LIP_DIR"])
    checkpoint = folder / "checkpoints" / "wav2lip_gan.pth"
    if not checkpoint.exists():
        raise RuntimeError(
            "Wav2Lip ka checkpoint nahi mila: "
            f"{checkpoint} (free download hota hai, README dekho).")
    proc = subprocess.run(
        ["python", "inference.py", "--checkpoint_path", str(checkpoint),
         "--face", video_path, "--audio", audio_path, "--outfile", out_path],
        cwd=str(folder), capture_output=True, text=True, timeout=3600,
    )
    if proc.returncode != 0:
        raise RuntimeError(f"Lip sync fail hua: {proc.stderr[-400:]}")
    return out_path
