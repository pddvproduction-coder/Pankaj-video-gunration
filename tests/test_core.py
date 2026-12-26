import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from studio.core import CAMERA_MOTIONS, MODES, Character, Project, Scene
from studio.notebook import build_notebook
from studio.video import check_clip, join_clips


def sample_project():
    p = Project(title="Test Kahani")
    p.characters = [Character("TITU", "red t-shirt boy"),
                    Character("GOLU", "yellow t-shirt fat boy")]
    p.scenes = [Scene("Scene 1", "TITU playing under tree", dialogue="नमस्ते"),
                Scene("Scene 2", "GOLU eating samosa", mode="image-to-video",
                      camera_motion="zoom-in")]
    return p


def test_consistent_prompt_in_every_scene():
    p = sample_project()
    for item in p.all_prompts():
        assert "TITU - red t-shirt boy" in item["prompt"]
        assert "GOLU - yellow t-shirt fat boy" in item["prompt"]
        assert "changing face" in item["negative_prompt"]


def test_camera_motion_and_modes():
    p = sample_project()
    assert "zoom" in p.all_prompts()[1]["prompt"].lower()
    assert set(MODES) == {"text-to-video", "image-to-video",
                          "reference-to-video"}
    assert "orbit" in CAMERA_MOTIONS


def test_project_roundtrip():
    p = sample_project()
    q = Project.from_dict(json.loads(p.to_json()))
    assert q.title == p.title
    assert q.scenes[1].mode == "image-to-video"
    assert len(q.characters) == 2


def test_notebook_is_valid_and_honest():
    nb = build_notebook(sample_project())
    assert nb["nbformat"] == 4
    text = json.dumps(nb, ensure_ascii=False)
    assert "4-bit" in text          # blank-clip warning baked in
    assert "T4 GPU" in text
    assert "api key" in text.lower()
    assert "image-to-video" in text.lower() or "I2V" in text


def test_preset_has_21_scenes():
    path = Path(__file__).parent.parent / "examples" / "titu-bolne-wala-ped.json"
    p = Project.from_dict(json.loads(path.read_text(encoding="utf-8")))
    assert len(p.scenes) == 21
    assert len(p.characters) == 5


def test_blank_check_and_join(tmp_path):
    import subprocess
    blank = tmp_path / "blank.mp4"
    real = tmp_path / "real.mp4"
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "color=c=gray:s=240x416:d=1:r=16",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(blank)],
                   check=True)
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "lavfi",
                    "-i", "testsrc2=s=240x416:d=1:r=16",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", str(real)],
                   check=True)
    assert check_clip(str(blank))["blank"] is True
    assert check_clip(str(real))["blank"] is False
    out = join_clips([str(real), str(real)], str(tmp_path / "joined.mp4"))
    assert Path(out).exists() and Path(out).stat().st_size > 0
