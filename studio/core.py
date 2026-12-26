"""Core logic for Pankaj Video Studio.

Original code, MIT licensed. No paid API, no API key anywhere.

Sachai (the honest part): video generation needs a GPU. This module only
builds consistent prompts and project data. Actual generation happens either
on the user's own GPU (Wan2.1, see generate_local.py) or on a free Google
Colab T4 GPU (see notebook.py, which exports a ready-to-run notebook).
"""
from __future__ import annotations

import json
import re
from dataclasses import asdict, dataclass, field

DEFAULT_NEGATIVE_PROMPT = (
    "blurry, deformed, ugly, dark, text, watermark, grey, blank, "
    "extra fingers, changing face, different clothes, inconsistent character"
)

DEFAULT_STYLE = (
    "3D Pixar style cartoon for kids, bright colors, smooth camera movement, "
    "no text, no watermark"
)

DEFAULT_SETTING = "green Indian village, mud houses, golden sunlight"

# Higgsfield-style generation modes. Sirf yehi features hain, isse zyada nahi.
MODES = {
    "text-to-video": "Prompt se video",
    "image-to-video": "Photo se video (start frame, chaaho to end frame bhi)",
    "reference-to-video": "Character reference photo se consistent video",
}

# Higgsfield-style camera motion controls: naam -> prompt me judne wala hissa.
CAMERA_MOTIONS = {
    "none": "",
    "zoom-in": "slow camera zoom in",
    "zoom-out": "slow camera zoom out",
    "pan-left": "camera pans left",
    "pan-right": "camera pans right",
    "tilt-up": "camera tilts up",
    "tilt-down": "camera tilts down",
    "orbit": "camera orbits around the subject",
    "dolly-in": "dolly in shot, camera moves closer",
    "dolly-out": "dolly out shot, camera moves back",
    "crane-up": "crane shot rising up",
    "handheld": "handheld camera movement",
    "static": "static camera, fixed shot",
}


@dataclass
class Character:
    name: str
    description: str
    photo: str = ""  # optional uploaded reference photo filename

    def prompt_line(self) -> str:
        return f"{self.name.upper()} - {self.description.strip()}"


@dataclass
class Scene:
    name: str
    prompt: str
    dialogue: str = ""
    speaker: str = ""
    duration_seconds: int = 5
    clip: str = ""  # uploaded/generated clip filename, if any
    # Higgsfield-style controls:
    mode: str = "text-to-video"        # text / image / reference to video
    start_frame: str = ""              # image-to-video: pehli photo
    end_frame: str = ""                # image-to-video: aakhri photo (optional)
    camera_motion: str = "none"        # camera motion control
    extend_previous: bool = False      # video extend: pichhle clip ke aakhri
                                       # frame se ye clip shuru hoga


@dataclass
class Project:
    title: str = "Meri Kahani"
    style: str = DEFAULT_STYLE
    setting: str = DEFAULT_SETTING
    negative_prompt: str = DEFAULT_NEGATIVE_PROMPT
    characters: list = field(default_factory=list)
    scenes: list = field(default_factory=list)
    width: int = 480
    height: int = 832
    seed: int = 42
    upscale: int = 1        # Higgsfield-style upscale: 1x / 2x
    lip_sync: bool = False  # dialogue awaaz ke saath munh hilana

    # -- consistent prompt -------------------------------------------------
    def consistent_block(self) -> str:
        """The block that goes into EVERY scene prompt, unchanged.

        This is what keeps characters consistent: same names, same clothes,
        same style, same setting, same seed for every clip.
        """
        lines = [self.style.strip() + ",", "same characters in every scene:"]
        for ch in self.characters:
            lines.append(ch.prompt_line() + ".")
        lines.append(f"Setting: {self.setting.strip()}.")
        return "\n".join(lines)

    def scene_prompt(self, scene: Scene) -> str:
        prompt = self.consistent_block() + "\n" + scene.prompt.strip()
        motion = CAMERA_MOTIONS.get(scene.camera_motion, "")
        if motion:
            prompt += f"\nCamera: {motion}."
        return prompt

    def all_prompts(self) -> list:
        return [
            {
                "index": i + 1,
                "name": s.name,
                "prompt": self.scene_prompt(s),
                "negative_prompt": self.negative_prompt,
                "dialogue": s.dialogue,
                "speaker": s.speaker,
                "duration_seconds": s.duration_seconds,
                "mode": s.mode if s.mode in MODES else "text-to-video",
                "start_frame": s.start_frame,
                "end_frame": s.end_frame,
                "camera_motion": s.camera_motion,
                "extend_previous": s.extend_previous,
            }
            for i, s in enumerate(self.scenes)
        ]

    # -- serialisation ------------------------------------------------------
    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict) -> "Project":
        data = dict(data or {})
        chars = [Character(**c) for c in data.pop("characters", [])]
        scenes = [Scene(**s) for s in data.pop("scenes", [])]
        known = {f for f in cls.__dataclass_fields__} - {"characters", "scenes"}
        project = cls(**{k: v for k, v in data.items() if k in known})
        project.characters = chars
        project.scenes = scenes
        return project

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)


def slugify(text: str, fallback: str = "scene") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")
    return slug or fallback


CLIP_SECONDS = 3  # ek generated clip lagbhag 3 second ka hota hai (49 frame / 16 fps)
TARGET_SECONDS = 60  # kam se kam 1 minute ka video


def estimate_runtime(project: Project) -> dict:
    """Kul lambai aur 1-minute target ka hisaab, imaandari ke saath.

    Ek clip lagbhag 3 second ka banta hai. 1 minute ke liye kam se kam
    20 clip chahiye. Lambe scene video-extend se hisso me bante hain:
    har hissa pichhle hisse ke aakhri frame se shuru hota hai, isliye
    video kata hua nahi lagta.
    """
    import math
    total = sum(s.duration_seconds for s in project.scenes)
    subclips = sum(max(1, math.ceil(s.duration_seconds / CLIP_SECONDS))
                   for s in project.scenes)
    return {
        "scenes": len(project.scenes),
        "clips_to_generate": subclips,
        "total_video_seconds": total,
        "target_seconds": TARGET_SECONDS,
        "meets_one_minute": total >= TARGET_SECONDS,
        "seconds_short": max(0, TARGET_SECONDS - total),
        "approx_gpu_minutes": subclips * 6,
        "note": (
            f"Kul lambai lagbhag {total} second hogi "
            f"({subclips} clip, har clip ~{CLIP_SECONDS} second). "
            "Har clip free Colab T4 par lagbhag 5-8 minute leta hai, isliye "
            "1 minute ka video ek click me turant nahi banta; clips "
            "scene-by-scene banakar jodne hote hain. Lambe scene video-extend "
            "se judte hain taaki kata hua na lage."
        ),
    }
