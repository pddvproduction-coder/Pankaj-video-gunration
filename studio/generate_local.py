"""Local GPU generation with Wan2.1 (only when the user has a GPU).

Sachai: bina GPU ke ye nahi chalega. App pehle GPU check karta hai; GPU na
ho to Colab notebook export karne ko kehta hai. Koi paid API nahi hai.
Original code, MIT licensed.
"""
from __future__ import annotations

import shutil
import subprocess

REPO = "Wan-AI/Wan2.1-T2V-1.3B-Diffusers"


def gpu_status() -> dict:
    """Report GPU honestly. Never claim generation works without one."""
    info = {"has_gpu": False, "name": None, "torch_cuda": False,
            "message": ""}
    if shutil.which("nvidia-smi"):
        proc = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,memory.total",
             "--format=csv,noheader"],
            capture_output=True, text=True, timeout=30,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            info["has_gpu"] = True
            info["name"] = proc.stdout.strip().splitlines()[0]
    try:
        import torch  # type: ignore
        info["torch_cuda"] = bool(torch.cuda.is_available())
        if info["torch_cuda"] and not info["name"]:
            info["has_gpu"] = True
            info["name"] = torch.cuda.get_device_name(0)
    except Exception:
        pass
    info["can_generate_locally"] = bool(info["has_gpu"] and info["torch_cuda"])
    info["message"] = (
        f"GPU mila: {info['name']}. Local generation chal sakta hai."
        if info["can_generate_locally"] else
        "Is computer me GPU nahi hai, isliye yahan video generate nahi hoga. "
        "Free Colab T4 GPU ke liye notebook export karo, wahan chalega. "
        "Koi paisa nahi lagega."
    )
    return info


def generate_clip(prompt: str, negative_prompt: str, out_path: str,
                  width: int = 480, height: int = 832, seed: int = 42) -> str:
    """Generate one clip on the local GPU.

    Uses the safe loading order: UMT5 text encoder in float16 on CPU first
    (NEVER 4-bit - that makes blank grey clips), encode, free it, then load
    transformer + VAE with CPU offload.
    """
    status = gpu_status()
    if not status["can_generate_locally"]:
        raise RuntimeError(status["message"])

    import gc

    import torch
    from diffusers import (AutoencoderKLWan, UniPCMultistepScheduler,
                           WanPipeline, WanTransformer3DModel)
    from diffusers.utils import export_to_video
    from transformers import AutoTokenizer, UMT5EncoderModel

    tokenizer = AutoTokenizer.from_pretrained(REPO, subfolder="tokenizer")
    text_encoder = UMT5EncoderModel.from_pretrained(
        REPO, subfolder="text_encoder", torch_dtype=torch.float16)

    def encode(text: str):
        ids = tokenizer(text, padding="max_length", max_length=512,
                        truncation=True, return_tensors="pt")
        with torch.no_grad():
            out = text_encoder(ids.input_ids,
                               attention_mask=ids.attention_mask)[0]
        seq_len = ids.attention_mask.gt(0).sum()
        return out[:, :seq_len].clone()

    prompt_embeds = encode(prompt)
    negative_embeds = encode(negative_prompt)
    del text_encoder, tokenizer
    gc.collect()

    transformer = WanTransformer3DModel.from_pretrained(
        REPO, subfolder="transformer", torch_dtype=torch.float16)
    vae = AutoencoderKLWan.from_pretrained(
        REPO, subfolder="vae", torch_dtype=torch.float32)
    scheduler = UniPCMultistepScheduler.from_pretrained(
        REPO, subfolder="scheduler")
    pipe = WanPipeline(transformer=transformer, vae=vae, tokenizer=None,
                       text_encoder=None, scheduler=scheduler)
    pipe.enable_model_cpu_offload()

    frames = pipe(
        prompt_embeds=prompt_embeds.to("cuda"),
        negative_prompt_embeds=negative_embeds.to("cuda"),
        height=height, width=width, num_frames=49,
        guidance_scale=5.0, num_inference_steps=30,
        generator=torch.Generator("cuda").manual_seed(seed),
    ).frames[0]
    export_to_video(frames, out_path, fps=16)
    return out_path
