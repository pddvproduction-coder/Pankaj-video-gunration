"""Export a ready-to-run Google Colab notebook for free GPU generation.

Sachai: ye app khud video nahi banata jab GPU na ho. Notebook free Colab
T4 GPU par Wan2.1 chalata hai. Koi paisa nahi, koi API key nahi.

Important technical lesson baked into the notebook: the UMT5 text encoder
must NOT be loaded in 4-bit quantization - that corrupts prompt embeddings
and produces blank grey clips. It is loaded in float16 on CPU, used to
encode prompts, then freed before the transformer loads.
Original code, MIT licensed.
"""
from __future__ import annotations

import json

from .core import Project


def _md(text: str) -> dict:
    return {"cell_type": "markdown", "metadata": {},
            "source": text.splitlines(keepends=True)}


def _code(text: str) -> dict:
    return {"cell_type": "code", "execution_count": None, "metadata": {},
            "outputs": [], "source": text.strip("\n").splitlines(keepends=True)}


def build_notebook(project: Project) -> dict:
    prompts = project.all_prompts()
    prompts_json = json.dumps(prompts, ensure_ascii=False, indent=2)

    cells = [
        _md(
            f"# {project.title} — Pankaj Video Studio (Free Colab GPU)\n\n"
            "## Kaise chalaye\n"
            "1. Upar **Runtime > Change runtime type > T4 GPU** chuno (free hai).\n"
            "2. **Runtime > Run all** dabao.\n"
            "3. Clips bante jayenge, aakhir me `clips.zip` download hoga.\n"
            "4. Clips ko Pankaj Video Studio me upload karke jodo, dialogue lagao.\n\n"
            "## Sachai\n"
            "- Ye bilkul free hai. Koi API key nahi, koi paisa nahi.\n"
            "- Ek clip me lagbhag 5-8 minute lagte hain. Lambi kahani hisso me banti hai.\n"
            "- Colab session kuch ghanto me band ho jata hai, isliye clips download karte raho.\n"
            "- Character consistent rakhne ke liye har prompt me wahi character block "
            "aur wahi seed gaya hai.\n"
        ),
        _code("!nvidia-smi"),
        _code('!pip install -q "diffusers>=0.32" transformers accelerate sentencepiece ftfy'),
        _code(
            "import json\n"
            f"PROJECT_TITLE = {project.title!r}\n"
            f"WIDTH, HEIGHT, SEED = {project.width}, {project.height}, {project.seed}\n"
            f"SCENES = json.loads({prompts_json!r})\n"
            "print(len(SCENES), 'scenes taiyaar hain')"
        ),
        _md(
            "## Step 1: Prompt encode karo (sahi tareeka)\n"
            "Text encoder ko **4-bit me kabhi mat chalao** — usse prompt kharab hota hai "
            "aur clip khaali grey banta hai. Yahan wo float16 me CPU par chalta hai, "
            "phir memory khaali karke transformer load hota hai."
        ),
        _code(
            "import gc, torch\n"
            "from transformers import AutoTokenizer, UMT5EncoderModel\n\n"
            "REPO = 'Wan-AI/Wan2.1-T2V-1.3B-Diffusers'\n"
            "tokenizer = AutoTokenizer.from_pretrained(REPO, subfolder='tokenizer')\n"
            "text_encoder = UMT5EncoderModel.from_pretrained(\n"
            "    REPO, subfolder='text_encoder', torch_dtype=torch.float16)\n\n"
            "def encode(text):\n"
            "    ids = tokenizer(text, padding='max_length', max_length=512,\n"
            "                    truncation=True, return_tensors='pt')\n"
            "    with torch.no_grad():\n"
            "        out = text_encoder(ids.input_ids, attention_mask=ids.attention_mask)[0]\n"
            "    seq_len = ids.attention_mask.gt(0).sum()\n"
            "    return out[:, :seq_len].clone()\n\n"
            "for scene in SCENES:\n"
            "    scene['_prompt_embeds'] = encode(scene['prompt'])\n"
            "    scene['_negative_embeds'] = encode(scene['negative_prompt'])\n"
            "print('Saare prompts encode ho gaye')\n\n"
            "del text_encoder, tokenizer\n"
            "gc.collect()\n"
            "print('Text encoder ki memory khaali kar di')"
        ),
        _md("## Step 2: Video model load karo"),
        _code(
            "from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline, WanTransformer3DModel\n\n"
            "transformer = WanTransformer3DModel.from_pretrained(\n"
            "    REPO, subfolder='transformer', torch_dtype=torch.float16)\n"
            "vae = AutoencoderKLWan.from_pretrained(\n"
            "    REPO, subfolder='vae', torch_dtype=torch.float32)\n"
            "scheduler = UniPCMultistepScheduler.from_pretrained(\n"
            "    REPO, subfolder='scheduler')\n"
            "pipe = WanPipeline(transformer=transformer, vae=vae,\n"
            "                   tokenizer=None, text_encoder=None,\n"
            "                   scheduler=scheduler)\n"
            "pipe.enable_model_cpu_offload()\n"
            "print('Model taiyaar hai')"
        ),
        _md(
            "## Step 3: Har scene ka clip banao (kam se kam 1 minute kul)\n"
            "Modes (Higgsfield jaise): **text-to-video** prompt se, "
            "**image-to-video** start frame photo se (end frame bhi de sakte ho), "
            "**reference-to-video** character reference photo se, aur "
            "**video extend** pichhle clip ke aakhri frame se agla clip.\n\n"
            "Image/reference wale scene ke liye apni photo Colab ke Files me "
            "`frames/` folder me usi naam se upload karo jo app me diya tha.\n\n"
            "Har clip ke baad blank-check hota hai. Khaali clip ki warning mile "
            "to wo clip istemal mat karna."
        ),
        _code(
            "import math, os, subprocess\n"
            "from diffusers.utils import export_to_video\n\n"
            "os.makedirs('clips', exist_ok=True)\n"
            "os.makedirs('frames', exist_ok=True)\n\n"
            "def last_frame_image(clip_path):\n"
            "    out = 'frames/_extend_last.jpg'\n"
            "    subprocess.run(['ffmpeg','-y','-v','error','-sseof','-0.1',\n"
            "                    '-i',clip_path,'-frames:v','1','-q:v','2',out], check=True)\n"
            "    from PIL import Image\n"
            "    return Image.open(out).convert('RGB')\n\n"
            "i2v_pipe = None\n"
            "def get_i2v_pipe():\n"
            "    global i2v_pipe\n"
            "    if i2v_pipe is None:\n"
            "        from diffusers import WanImageToVideoPipeline\n"
            "        i2v_pipe = WanImageToVideoPipeline.from_pretrained(\n"
            "            'Wan-AI/Wan2.2-TI2V-5B-Diffusers', torch_dtype=torch.float16)\n"
            "        i2v_pipe.enable_model_cpu_offload()\n"
            "    return i2v_pipe\n\n"
            "def gen_frames(scene, image):\n"
            "    if image is not None:\n"
            "        return get_i2v_pipe()(\n"
            "            image=image.resize((WIDTH, HEIGHT)), prompt=scene['prompt'],\n"
            "            negative_prompt=scene['negative_prompt'],\n"
            "            height=HEIGHT, width=WIDTH, num_frames=49,\n"
            "            guidance_scale=5.0, num_inference_steps=30,\n"
            "            generator=torch.Generator('cuda').manual_seed(SEED),\n"
            "        ).frames[0]\n"
            "    return pipe(\n"
            "        prompt_embeds=scene['_prompt_embeds'].to('cuda'),\n"
            "        negative_prompt_embeds=scene['_negative_embeds'].to('cuda'),\n"
            "        height=HEIGHT, width=WIDTH, num_frames=49,\n"
            "        guidance_scale=5.0, num_inference_steps=30,\n"
            "        generator=torch.Generator('cuda').manual_seed(SEED),\n"
            "    ).frames[0]\n\n"
            "# Kam se kam 1 minute: har scene utne hisso me banta hai jitne chahiye\n"
            "# (ek hissa ~3 second). Har agla hissa pichhle ke aakhri frame se\n"
            "# shuru hota hai (video extend), isliye kata hua nahi lagta.\n"
            "total_seconds = 0\n"
            "for scene in SCENES:\n"
            "    name = f\"clips/scene_{scene['index']:02d}.mp4\"\n"
            "    parts = max(1, math.ceil(scene['duration_seconds'] / 3))\n"
            "    total_seconds += parts * 3\n"
            "    if os.path.exists(name):\n"
            "        print(name, 'pehle se hai, chhod diya'); continue\n"
            "    print('Ban raha hai:', scene['index'], scene['name'],\n"
            "          '| mode:', scene['mode'], '| hisse:', parts)\n"
            "    image = None\n"
            "    if scene.get('extend_previous') and scene['index'] > 1:\n"
            "        image = last_frame_image(f\"clips/scene_{scene['index']-1:02d}.mp4\")\n"
            "    elif scene['mode'] in ('image-to-video','reference-to-video') and scene.get('start_frame'):\n"
            "        from PIL import Image\n"
            "        image = Image.open('frames/' + scene['start_frame']).convert('RGB')\n"
            "    part_files = []\n"
            "    for part in range(parts):\n"
            "        frames = gen_frames(scene, image)\n"
            "        import numpy as np\n"
            "        std = float(np.asarray(frames[24], dtype='float32').std())\n"
            "        print(f'  hissa {part+1}/{parts} frame std =', round(std, 2))\n"
            "        if std < 5:\n"
            "            print('  WARNING: clip khaali lag raha hai! Ise istemal mat karo.')\n"
            "        part_name = f\"clips/_scene_{scene['index']:02d}_part{part+1}.mp4\"\n"
            "        export_to_video(frames, part_name, fps=16)\n"
            "        part_files.append(part_name)\n"
            "        image = last_frame_image(part_name)  # extend: agla hissa yahin se\n"
            "    if len(part_files) == 1:\n"
            "        os.rename(part_files[0], name)\n"
            "    else:\n"
            "        with open('clips/_list.txt','w') as fh:\n"
            "            fh.write(''.join(f\"file '{os.path.abspath(x)}'\\n\" for x in part_files))\n"
            "        subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0',\n"
            "                        '-i','clips/_list.txt','-c','copy',name], check=True)\n"
            "    print('  ho gaya:', name)\n"
            "print('Saare clips ban gaye. Kul lambai lagbhag', total_seconds, 'second.')\n"
            "print('1 minute ka target:', 'poora' if total_seconds >= 60 else 'abhi kam hai, scene aur jodo')"
        ),
        _md(
            "## Step 4 (optional): Lip sync\n"
            "Dialogue ki awaaz ke saath character ka munh hilane ke liye free "
            "open-source **Wav2Lip** chalta hai. Ye bhaari kaam hai aur samay "
            "leta hai; sirf tab chalao jab zaroorat ho."
        ),
        _code(
            "# Lip sync chahiye to is cell ko chalao, warna chhod do.\n"
            "# !git clone -q https://github.com/Rudrabha/Wav2Lip.git\n"
            "# Checkpoint Wav2Lip ke README se free download karke\n"
            "# Wav2Lip/checkpoints/wav2lip_gan.pth me rakho, phir:\n"
            "# !cd Wav2Lip && python inference.py --checkpoint_path checkpoints/wav2lip_gan.pth \\\n"
            "#   --face ../clips/scene_01.mp4 --audio ../dialogue.wav --outfile ../clips/scene_01_lipsync.mp4\n"
            "print('Lip sync optional hai, upar ke nirdesh padhkar chalao.')"
        ),
        _md("## Step 5: Clips download karo"),
        _code(
            "!zip -r clips.zip clips\n"
            "from google.colab import files\n"
            "files.download('clips.zip')"
        ),
        _md(
            "## Aage kya\n"
            "Download hue clips ko **Pankaj Video Studio** me scene-wise upload karo, "
            "phir **Clips jodo** dabao. Dialogue ki awaaz aur upscale wahi ho jayega "
            "aur final video download ho jayega."
        ),
    ]

    return {
        "cells": cells,
        "metadata": {
            "accelerator": "GPU",
            "colab": {"provenance": [], "gpuType": "T4"},
            "kernelspec": {"display_name": "Python 3", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }


def notebook_json(project: Project) -> str:
    return json.dumps(build_notebook(project), ensure_ascii=False, indent=1)
