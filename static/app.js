// Pankaj Video Studio frontend — original code, MIT licensed.
const $ = (id) => document.getElementById(id);

let characters = [
  { name: "TITU", description: "cute 8 year old Indian boy, round face, big eyes, black hair, red t-shirt, blue shorts, barefoot", photo: "" },
  { name: "GOLU", description: "fat cheerful 9 year old Indian boy, round belly, yellow t-shirt, green shorts", photo: "" },
  { name: "MEENA", description: "smart 8 year old Indian girl, two braids with red ribbons, pink frock", photo: "" },
];
let scenes = [
  { name: "Titu ped ke neeche khelta hai", prompt: "TITU playing happily under the huge banyan tree, swinging on hanging roots, birds flying, morning sunlight", dialogue: "बरगद दादा, आज मैं स्कूल में पहला आया!", speaker: "Titu", duration_seconds: 3, clip: "", mode: "text-to-video", start_frame: "", end_frame: "", camera_motion: "none", extend_previous: false },
];

$("style").value = "3D Pixar style cartoon for kids, bright colors, smooth camera movement, no text, no watermark";
$("setting").value = "green Indian village, mud houses, golden sunlight";
$("negative").value = "blurry, deformed, ugly, dark, text, watermark, grey, blank, extra fingers, changing face, different clothes, inconsistent character";

function project() {
  return {
    title: $("title").value, style: $("style").value, setting: $("setting").value,
    negative_prompt: $("negative").value, characters, scenes,
    width: 480, height: 832, seed: 42,
  };
}

function esc(s) { return (s || "").replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;"); }

function renderCharacters() {
  $("characters").innerHTML = characters.map((c, i) => `
    <div class="item">
      <div class="head"><strong>Character ${i + 1}</strong>
        <button onclick="removeCharacter(${i})">Hatao</button></div>
      <label>Naam <input value="${esc(c.name)}" oninput="characters[${i}].name=this.value"></label>
      <label>Chehra / kapde (har scene me yehi rahega)
        <textarea oninput="characters[${i}].description=this.value">${esc(c.description)}</textarea></label>
      <label>Reference photo <input type="file" accept="image/*" onchange="uploadPhoto(${i}, this)"></label>
      ${c.photo ? `<img src="/data/photos/${c.photo}" alt="reference">` : ""}
    </div>`).join("");
}

function updateDuration() {
  const total = scenes.reduce((a, s) => a + (s.duration_seconds || 3), 0);
  const clips = scenes.reduce((a, s) => a + Math.max(1, Math.ceil((s.duration_seconds || 3) / 3)), 0);
  const pct = Math.min(100, Math.round(total / 60 * 100));
  $("durationBar").innerHTML =
    `Kul lambai: <strong>${total} second</strong> (${clips} clip) — ` +
    (total >= 60 ? "✅ 1 minute ka target poora hai"
                 : `⚠️ 1 minute ke liye ${60 - total} second aur chahiye, scene jodo`) +
    `<div class="bar"><div class="fill" style="width:${pct}%"></div></div>` +
    `<div class="hint">Har clip GPU par 5-8 minute leta hai. 1 minute ka video ` +
    `ek click me turant nahi banta, clip scene-by-scene banakar judte hain.</div>`;
}

function renderScenes() {
  updateDuration();
  $("scenes").innerHTML = scenes.map((s, i) => `
    <div class="item">
      <div class="head"><strong>Scene ${i + 1}</strong>
        <button onclick="moveScene(${i},-1)">⬆</button>
        <button onclick="moveScene(${i},1)">⬇</button>
        <button onclick="removeScene(${i})">Hatao</button></div>
      <label>Scene ka naam <input value="${esc(s.name)}" oninput="scenes[${i}].name=this.value"></label>
      <label>Is scene me kya hoga (prompt)
        <textarea oninput="scenes[${i}].prompt=this.value">${esc(s.prompt)}</textarea></label>
      <label>Dialogue (Hindi) <input value="${esc(s.dialogue)}" oninput="scenes[${i}].dialogue=this.value"></label>
      <label>Bolne wala <input value="${esc(s.speaker)}" oninput="scenes[${i}].speaker=this.value"></label>
      <label>Lambai (second, ek clip ~3 second; zyada rakha to video-extend se judenge)
        <input type="number" min="3" step="1" value="${s.duration_seconds}"
          oninput="scenes[${i}].duration_seconds=parseInt(this.value||'3',10); updateDuration()"></label>
      <label>Mode
        <select onchange="scenes[${i}].mode=this.value">
          ${["text-to-video","image-to-video","reference-to-video"].map(m =>
            `<option value="${m}" ${s.mode===m?"selected":""}>${m}</option>`).join("")}
        </select></label>
      <label>Camera motion
        <select onchange="scenes[${i}].camera_motion=this.value">
          ${["none","zoom-in","zoom-out","pan-left","pan-right","tilt-up","tilt-down","orbit","dolly-in","dolly-out","crane-up","handheld","static"].map(m =>
            `<option value="${m}" ${s.camera_motion===m?"selected":""}>${m}</option>`).join("")}
        </select></label>
      <label>Start frame photo (image/reference mode ke liye)
        <input type="file" accept="image/*" onchange="uploadFrame(${i},'start_frame',this)"></label>
      <label>End frame photo (chaaho to)
        <input type="file" accept="image/*" onchange="uploadFrame(${i},'end_frame',this)"></label>
      <label class="check"><input type="checkbox" ${s.extend_previous?"checked":""}
        onchange="scenes[${i}].extend_previous=this.checked">
        Video extend — pichhle clip ke aakhri frame se shuru karo</label>
      <label>Clip upload karo (Colab se bana hua)
        <input type="file" accept="video/*" onchange="uploadClip(${i}, this)"></label>
      ${s.clip ? `<video src="/data/clips/${s.clip}" controls></video>` : ""}
      <p class="msg" id="clipMsg${i}"></p>
    </div>`).join("");
}

window.removeCharacter = (i) => { characters.splice(i, 1); renderCharacters(); };
window.removeScene = (i) => { scenes.splice(i, 1); renderScenes(); };
window.moveScene = (i, d) => {
  const j = i + d;
  if (j < 0 || j >= scenes.length) return;
  [scenes[i], scenes[j]] = [scenes[j], scenes[i]];
  renderScenes();
};

window.uploadPhoto = async (i, input) => {
  const fd = new FormData(); fd.append("file", input.files[0]);
  const r = await fetch("/api/upload-photo", { method: "POST", body: fd });
  const data = await r.json();
  characters[i].photo = data.photo; renderCharacters();
};

window.uploadFrame = async (i, field, input) => {
  const fd = new FormData(); fd.append("file", input.files[0]);
  const r = await fetch("/api/upload-photo", { method: "POST", body: fd });
  const data = await r.json();
  scenes[i][field] = data.photo;
};

window.uploadClip = async (i, input) => {
  const fd = new FormData(); fd.append("file", input.files[0]);
  const r = await fetch("/api/upload-clip", { method: "POST", body: fd });
  const data = await r.json();
  scenes[i].clip = data.clip; renderScenes();
  const msg = $("clipMsg" + i);
  if (msg && data.check) msg.textContent = data.check.message;
};

$("addCharacter").onclick = () => {
  characters.push({ name: "", description: "", photo: "" }); renderCharacters();
};
$("addScene").onclick = () => {
  scenes.push({ name: "", prompt: "", dialogue: "", speaker: "", duration_seconds: 3, clip: "", mode: "text-to-video", start_frame: "", end_frame: "", camera_motion: "none", extend_previous: false });
  renderScenes();
};

$("loadPreset").onclick = async () => {
  let p;
  try {
    const r = await fetch("/api/preset/titu");
    if (!r.ok) throw new Error("no backend");
    p = await r.json();
  } catch (e) {
    // Mobile / GitHub Pages: backend nahi hai, preset file seedha load karo
    const r = await fetch("../examples/titu-bolne-wala-ped.json");
    p = await r.json();
  }
  $("title").value = p.title; $("style").value = p.style;
  $("setting").value = p.setting; $("negative").value = p.negative_prompt;
  characters = p.characters; scenes = p.scenes;
  renderCharacters(); renderScenes();
  $("genMsg").textContent = `Kahani load ho gayi: ${scenes.length} scene taiyaar hain.`;
};

async function downloadPost(url, fallbackName) {
  const r = await fetch(url, {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project: project() }),
  });
  if (!r.ok) { const e = await r.json(); throw new Error(e.detail || "Fail hua"); }
  const blob = await r.blob();
  const a = document.createElement("a");
  a.href = URL.createObjectURL(blob);
  a.download = (r.headers.get("Content-Disposition") || "").split("filename=")[1]?.replace(/"/g, "") || fallbackName;
  a.click();
}

function clientNotebook() {
  // Backend na ho (mobile/GitHub Pages) to notebook phone par hi banta hai.
  // Generation phir bhi Colab GPU par hoga, phone ke andar nahi.
  const proj = project();
  const block = proj.style + ",\nsame characters in every scene:\n" +
    proj.characters.map(c => c.name.toUpperCase() + " - " + c.description + ".").join("\n") +
    "\nSetting: " + proj.setting + ".";
  const scenesData = proj.scenes.map((sc, i) => ({
    index: i + 1, name: sc.name, prompt: block + "\n" + sc.prompt,
    negative_prompt: proj.negative_prompt, dialogue: sc.dialogue,
    duration_seconds: sc.duration_seconds || 3, mode: sc.mode || "text-to-video",
    start_frame: sc.start_frame || "", extend_previous: !!sc.extend_previous,
  }));
  const code = (src) => ({ cell_type: "code", execution_count: null, metadata: {}, outputs: [], source: src.split("\n").map(l => l + "\n") });
  const md = (src) => ({ cell_type: "markdown", metadata: {}, source: src.split("\n").map(l => l + "\n") });
  const nb = { cells: [
    md("# " + proj.title + " — Pankaj Video Studio (Free Colab GPU)\nRuntime > Change runtime type > T4 GPU chuno, phir Run all dabao.\nSachai: video GPU par banta hai, phone ke andar nahi. Ek clip ~3 second, 5-8 minute lagte hain. 1 minute ke liye kam se kam 20 clip chahiye."),
    code("!nvidia-smi"),
    code('!pip install -q "diffusers>=0.32" transformers accelerate sentencepiece ftfy'),
    code("import json\nSCENES = json.loads(" + JSON.stringify(JSON.stringify(scenesData)) + ")\nWIDTH, HEIGHT, SEED = 480, 832, 42\nprint(len(SCENES), 'scenes')"),
    md("## Prompt encode (text encoder 4-bit me kabhi mat chalao, clip khaali grey banega)"),
    code("import gc, torch\nfrom transformers import AutoTokenizer, UMT5EncoderModel\nREPO='Wan-AI/Wan2.1-T2V-1.3B-Diffusers'\ntok=AutoTokenizer.from_pretrained(REPO, subfolder='tokenizer')\nenc=UMT5EncoderModel.from_pretrained(REPO, subfolder='text_encoder', torch_dtype=torch.float16)\ndef encode(t):\n    ids=tok(t, padding='max_length', max_length=512, truncation=True, return_tensors='pt')\n    with torch.no_grad(): out=enc(ids.input_ids, attention_mask=ids.attention_mask)[0]\n    return out[:, :ids.attention_mask.gt(0).sum()].clone()\nfor sc in SCENES:\n    sc['_p']=encode(sc['prompt']); sc['_n']=encode(sc['negative_prompt'])\ndel enc, tok; gc.collect(); print('encode ho gaya')"),
    code("from diffusers import AutoencoderKLWan, UniPCMultistepScheduler, WanPipeline, WanTransformer3DModel\nfrom diffusers.utils import export_to_video\nimport os, math, subprocess\ntransformer=WanTransformer3DModel.from_pretrained(REPO, subfolder='transformer', torch_dtype=torch.float16)\nvae=AutoencoderKLWan.from_pretrained(REPO, subfolder='vae', torch_dtype=torch.float32)\nscheduler=UniPCMultistepScheduler.from_pretrained(REPO, subfolder='scheduler')\npipe=WanPipeline(transformer=transformer, vae=vae, tokenizer=None, text_encoder=None, scheduler=scheduler)\npipe.enable_model_cpu_offload()\nos.makedirs('clips', exist_ok=True)\ntotal=0\nfor sc in SCENES:\n    parts=max(1, math.ceil(sc['duration_seconds']/3)); total+=parts*3\n    part_files=[]\n    for part in range(parts):\n        frames=pipe(prompt_embeds=sc['_p'].to('cuda'), negative_prompt_embeds=sc['_n'].to('cuda'), height=HEIGHT, width=WIDTH, num_frames=49, guidance_scale=5.0, num_inference_steps=30, generator=torch.Generator('cuda').manual_seed(SEED)).frames[0]\n        import numpy as np; std=float(np.asarray(frames[24],dtype='float32').std()); print(sc['index'], part+1, 'std', round(std,2))\n        if std<5: print('WARNING khaali clip')\n        fn=f\"clips/_s{sc['index']:02d}_p{part+1}.mp4\"; export_to_video(frames, fn, fps=16); part_files.append(fn)\n    out=f\"clips/scene_{sc['index']:02d}.mp4\"\n    if len(part_files)==1: os.rename(part_files[0], out)\n    else:\n        open('clips/_l.txt','w').write(''.join(f\"file '{os.path.abspath(x)}'\\n\" for x in part_files))\n        subprocess.run(['ffmpeg','-y','-v','error','-f','concat','-safe','0','-i','clips/_l.txt','-c','copy',out],check=True)\n    print('ho gaya', out)\nprint('Kul lambai lagbhag', total, 'second')"),
    code("!zip -r clips.zip clips\nfrom google.colab import files\nfiles.download('clips.zip')"),
  ], metadata: { accelerator: "GPU", colab: { provenance: [], gpuType: "T4" },
    kernelspec: { display_name: "Python 3", name: "python3" },
    language_info: { name: "python" } }, nbformat: 4, nbformat_minor: 0 };
  const a = document.createElement("a");
  a.href = URL.createObjectURL(new Blob([JSON.stringify(nb)], { type: "application/json" }));
  a.download = "kahani-colab.ipynb"; a.click();
}

$("exportNotebook").onclick = async () => {
  try {
    await downloadPost("/api/export-notebook", "kahani-colab.ipynb");
    $("genMsg").textContent = "Notebook download ho gaya. Colab me kholo, T4 GPU chuno, Run all dabao.";
  } catch (e) {
    clientNotebook();
    $("genMsg").textContent = "Notebook phone par ban gaya. Colab me kholo, T4 GPU chuno, Run all dabao. Video GPU par banega, phone ke andar nahi.";
  }
};
$("exportProject").onclick = () => downloadPost("/api/export-project", "kahani.json");

$("generateLocal").onclick = async () => {
  $("genMsg").textContent = "GPU check ho raha hai…";
  const r = await fetch("/api/generate-local", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project: project(), scene_index: 0 }),
  });
  const data = await r.json();
  $("genMsg").textContent = r.ok
    ? "Pehla clip ban gaya! " + data.check.message
    : (data.detail || "Generate nahi hua.");
  if (r.ok && scenes[0]) { scenes[0].clip = data.clip; renderScenes(); }
};

$("previewBtn").onclick = async () => {
  const r = await fetch("/api/prompt-preview", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ project: project() }),
  });
  const data = await r.json();
  const pre = $("preview"); pre.hidden = false;
  pre.textContent = data.prompts.map(p =>
    `--- Scene ${p.index}: ${p.name} ---\n${p.prompt}\nDialogue: ${p.dialogue}\n`).join("\n")
    + "\n" + data.estimate.note;
};

$("joinBtn").onclick = async () => {
  const clipFiles = scenes.map(s => s.clip).filter(Boolean);
  if (!clipFiles.length) {
    $("joinMsg").textContent = "Pehle scene list me clips upload karo.";
    return;
  }
  $("joinMsg").textContent = "Clips jud rahe hain, awaaz lag rahi hai…";
  const r = await fetch("/api/join", {
    method: "POST", headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      project: project(), clip_files: clipFiles,
      add_dialogue: $("addDialogue").checked, voice: $("voice").value,
      upscale: parseInt($("upscale").value, 10),
    }),
  });
  const data = await r.json();
  if (!r.ok) { $("joinMsg").textContent = data.detail || "Join fail hua."; return; }
  $("joinMsg").textContent = `Final video taiyaar hai (${data.duration} second).`
    + (data.warnings.length ? " Warning: " + data.warnings.join(" ") : "");
  const v = $("finalVideo"); v.src = data.url; v.hidden = false;
  const a = $("downloadFinal"); a.href = data.url; a.hidden = false;
};

$("lipSyncBtn").onclick = async () => {
  const v = $("lsVideo").files[0], a = $("lsAudio").files[0];
  if (!v || !a) { $("lsMsg").textContent = "Video aur awaaz, dono file chuno."; return; }
  const fd = new FormData(); fd.append("video", v); fd.append("audio", a);
  const r = await fetch("/api/lip-sync", { method: "POST", body: fd });
  const data = await r.json();
  $("lsMsg").textContent = r.ok ? "Lip sync ho gaya: " + data.url : (data.detail || "Lip sync nahi hua.");
};

fetch("/api/health").then(r => r.json()).then(h => {
  $("gpuBadge").textContent = h.gpu.can_generate_locally
    ? "⚡ GPU hai: " + h.gpu.name
    : "GPU nahi hai — free Colab notebook se banao";
}).catch(() => { $("gpuBadge").textContent = "📱 Mobile mode — generation free Colab GPU par hoga"; });

renderCharacters();
renderScenes();
