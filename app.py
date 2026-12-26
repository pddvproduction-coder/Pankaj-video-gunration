"""Pankaj Video Studio — Higgsfield-style free video generation studio.

Bilkul free, open-source, koi API key nahi.
Sachai: video generation ke liye GPU chahiye — ya apna GPU (local Wan2.1)
ya free Google Colab T4 GPU (notebook export). Bina GPU ke app prompts,
characters, scenes, clip-joining aur dialogue ka kaam karta hai.

Chalao:  uvicorn app:app --host 0.0.0.0 --port 8000
Phir browser me kholo: http://localhost:8000
Original code, MIT licensed.
"""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, JSONResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from studio.core import CAMERA_MOTIONS, MODES, Project, estimate_runtime, slugify
from studio.generate_local import generate_clip, gpu_status
from studio.notebook import notebook_json
from studio.tts import dialogue_track, tts_available
from studio.lipsync import lip_sync, lipsync_status
from studio.video import (check_clip, clip_duration, ffmpeg_available,
                          join_clips, last_frame, mux_audio, upscale_video)

ROOT = Path(__file__).parent
DATA = ROOT / "data"
CLIPS = DATA / "clips"
PHOTOS = DATA / "photos"
OUTPUT = DATA / "output"
for folder in (CLIPS, PHOTOS, OUTPUT):
    folder.mkdir(parents=True, exist_ok=True)

app = FastAPI(title="Pankaj Video Studio", version="1.0.0")


class ProjectIn(BaseModel):
    project: dict


class JoinIn(BaseModel):
    project: dict
    clip_files: list
    add_dialogue: bool = True
    voice: str = "hi-IN-SwaraNeural"
    upscale: int = 1  # Higgsfield-style upscale: 1x / 2x / 3x / 4x


class GenerateIn(BaseModel):
    project: dict
    scene_index: int = 0


@app.get("/api/health")
def health():
    return {
        "app": "Pankaj Video Studio",
        "free": True,
        "api_key_needed": False,
        "ffmpeg": ffmpeg_available(),
        "tts": tts_available(),
        "gpu": gpu_status(),
        "lip_sync": lipsync_status(),
        "modes": MODES,
        "camera_motions": list(CAMERA_MOTIONS),
    }


@app.get("/api/preset/titu")
def preset_titu():
    path = ROOT / "examples" / "titu-bolne-wala-ped.json"
    return JSONResponse(json.loads(path.read_text(encoding="utf-8")))


@app.post("/api/prompt-preview")
def prompt_preview(body: ProjectIn):
    project = Project.from_dict(body.project)
    return {
        "consistent_block": project.consistent_block(),
        "prompts": project.all_prompts(),
        "estimate": estimate_runtime(project),
    }


@app.post("/api/export-notebook")
def export_notebook(body: ProjectIn):
    project = Project.from_dict(body.project)
    if not project.scenes:
        raise HTTPException(400, "Pehle kam se kam ek scene jodo.")
    filename = slugify(project.title, "kahani") + "-colab.ipynb"
    return Response(
        content=notebook_json(project),
        media_type="application/x-ipynb+json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@app.post("/api/export-project")
def export_project(body: ProjectIn):
    project = Project.from_dict(body.project)
    filename = slugify(project.title, "kahani") + ".json"
    return Response(
        content=project.to_json(),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


def _save_upload(upload: UploadFile, folder: Path) -> str:
    suffix = Path(upload.filename or "file").suffix.lower() or ".bin"
    name = f"{uuid.uuid4().hex[:10]}{suffix}"
    target = folder / name
    with target.open("wb") as fh:
        shutil.copyfileobj(upload.file, fh)
    return name


@app.post("/api/upload-photo")
def upload_photo(file: UploadFile = File(...)):
    if not (file.content_type or "").startswith("image/"):
        raise HTTPException(400, "Photo file bhejo (jpg/png).")
    name = _save_upload(file, PHOTOS)
    return {"photo": name, "url": f"/data/photos/{name}"}


@app.post("/api/upload-clip")
def upload_clip(file: UploadFile = File(...)):
    name = _save_upload(file, CLIPS)
    path = CLIPS / name
    result = {"clip": name, "url": f"/data/clips/{name}",
              "duration": round(clip_duration(str(path)), 2)}
    try:
        result["check"] = check_clip(str(path))
    except Exception as exc:  # blank-check is advisory, never block upload
        result["check"] = {"blank": None, "message": str(exc)}
    return result


@app.post("/api/check-clip")
def check_uploaded_clip(file: UploadFile = File(...)):
    name = _save_upload(file, CLIPS)
    return check_clip(str(CLIPS / name))


@app.post("/api/generate-local")
def generate_local(body: GenerateIn):
    """Local GPU generation. Bina GPU ke saaf mana karta hai aur Colab
    notebook ka rasta batata hai — jhootha generation nahi dikhata."""
    status = gpu_status()
    if not status["can_generate_locally"]:
        raise HTTPException(400, status["message"])
    project = Project.from_dict(body.project)
    if not (0 <= body.scene_index < len(project.scenes)):
        raise HTTPException(400, "Scene number galat hai.")
    scene = project.scenes[body.scene_index]
    name = f"scene_{body.scene_index + 1:02d}_{uuid.uuid4().hex[:6]}.mp4"
    out = CLIPS / name
    generate_clip(project.scene_prompt(scene), project.negative_prompt,
                  str(out), width=project.width, height=project.height,
                  seed=project.seed)
    return {"clip": name, "url": f"/data/clips/{name}",
            "check": check_clip(str(out))}


@app.post("/api/join")
def join(body: JoinIn):
    project = Project.from_dict(body.project)
    clip_paths = []
    for name in body.clip_files:
        path = CLIPS / Path(name).name
        if not path.exists():
            raise HTTPException(400, f"Clip nahi mila: {name}")
        clip_paths.append(str(path))
    if not clip_paths:
        raise HTTPException(400, "Pehle clips upload karo, phir jodo.")

    stamp = uuid.uuid4().hex[:8]
    joined = OUTPUT / f"{slugify(project.title, 'video')}-{stamp}.mp4"
    join_clips(clip_paths, str(joined))

    warnings = []
    for path in clip_paths:
        try:
            result = check_clip(path)
            if result["blank"]:
                warnings.append(f"{Path(path).name}: {result['message']}")
        except Exception:
            pass

    final = joined
    if body.add_dialogue and any(s.dialogue.strip() for s in project.scenes):
        try:
            durations = [clip_duration(p) for p in clip_paths]
            scenes = [s.__dict__ for s in project.scenes[:len(clip_paths)]]
            track = dialogue_track(scenes, durations,
                                   str(OUTPUT / f"_dlg_{stamp}"),
                                   voice=body.voice)
            with_voice = OUTPUT / f"{slugify(project.title, 'video')}-awaaz-{stamp}.mp4"
            mux_audio(str(joined), track, str(with_voice))
            final = with_voice
        except Exception as exc:
            # Awaaz fail ho jaye to bhi video milna chahiye, warning ke saath.
            warnings.append(f"Dialogue ki awaaz nahi judi: {exc}")

    if body.upscale and body.upscale > 1:
        bigger = OUTPUT / f"{final.stem}-{body.upscale}x.mp4"
        upscale_video(str(final), str(bigger), factor=body.upscale)
        final = bigger

    return {"video": final.name, "url": f"/data/output/{final.name}",
            "duration": round(clip_duration(str(final)), 2),
            "warnings": warnings}


@app.post("/api/lip-sync")
def lip_sync_endpoint(video: UploadFile = File(...),
                      audio: UploadFile = File(...)):
    """Higgsfield-style lip sync. Wav2Lip + GPU chahiye; na ho to saaf
    message milega, jhootha result nahi."""
    status = lipsync_status()
    if not status["ready"]:
        raise HTTPException(400, status["message"])
    vname = _save_upload(video, CLIPS)
    aname = _save_upload(audio, CLIPS)
    out = OUTPUT / f"lipsync-{uuid.uuid4().hex[:8]}.mp4"
    lip_sync(str(CLIPS / vname), str(CLIPS / aname), str(out))
    return {"video": out.name, "url": f"/data/output/{out.name}"}


@app.post("/api/extend-frame")
def extend_frame(file: UploadFile = File(...)):
    """Video extend: clip ka aakhri frame, agle scene ka start frame."""
    name = _save_upload(file, CLIPS)
    frame = PHOTOS / f"extend-{uuid.uuid4().hex[:8]}.jpg"
    last_frame(str(CLIPS / name), str(frame))
    return {"start_frame": frame.name, "url": f"/data/photos/{frame.name}"}


app.mount("/data", StaticFiles(directory=str(DATA)), name="data")
app.mount("/", StaticFiles(directory=str(ROOT / "static"), html=True),
          name="static")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
