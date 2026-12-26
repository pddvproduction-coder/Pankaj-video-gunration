# 🎬 Pankaj Video Studio

**Higgsfield jaisa video generation studio — bilkul free, open-source, koi API key nahi.**
Storyteller Titu channel ke liye banaya gaya hai, taaki consistent character
wali cartoon kahani video ban sake.

*A free, open-source, Higgsfield-style studio for consistent-character cartoon
story videos. No paid API, no API key, ever.*

![License: MIT](https://img.shields.io/badge/license-MIT-green)

---

## ⚠️ Sachai pehle (the honest part)

Video generation ke liye **GPU chahiye**. Duniya me koi bhi app bina GPU ya
bina paid API ke AI video nahi bana sakta — "unlimited free" wale daave jhoothe
hote hain. Is app ka sach ye hai:

| Kaam | Kahan hota hai | Paisa |
|---|---|---|
| Character fix karna, scene list, consistent prompt | Isi app me | Free |
| **Video clip generate karna** | **Apna GPU** ya **free Google Colab T4 GPU** | Free |
| Clips jodna, dialogue ki Hindi awaaz | Isi app me (ffmpeg + free TTS) | Free |
| Final video download | Isi app me | Free |

- Ek clip (lagbhag 3-5 second) free Colab T4 par **5-8 minute** leta hai.
- 15-20 minute ki kahani ek saath nahi banti; clips hisso me banakar jodne hote hain.
- Colab session kuch ghanto me band ho jata hai, isliye clips download karte raho.
- Character consistency ke liye har prompt me wahi character description,
  wahi kapde aur wahi seed jata hai. Phir bhi AI me 100% match ki guarantee
  koi nahi de sakta.

## ✨ Features (Higgsfield jaise hi, usse zyada kuch nahi)

- **Text-to-video** — prompt se clip.
- **Image-to-video** — start frame photo se clip, chaaho to end frame bhi.
- **Reference-to-video** — character reference photo se consistent clip.
- **Video extend** — pichhle clip ke aakhri frame se agla clip, video kata
  hua nahi lagta, scene ek dusre se match karte hain.
- **Camera motion control** — zoom in/out, pan, tilt, orbit, dolly, crane,
  handheld, static.
- **Upscale** — final video 2x/3x/4x bada (ffmpeg lanczos; sachai: ye AI
  upscale nahi hai, achhi quality ka bada size hai).
- **Lip sync** — dialogue awaaz ke saath munh hilana, free open-source
  Wav2Lip se, GPU/Colab par.
- **Dialogue ki awaaz** — free Hindi TTS (Higgsfield ke audio studio jaisa).

- **Character reference** — naam, chehra/kapde ki description, photo upload.
  Consistent prompt auto banta hai aur har scene me judta hai.
- **Scene list** — har scene ka naam, prompt, Hindi dialogue, bolne wala.
  Scene jodo, hatao, order badlo.
- **Taiyaar kahani** — "Titu aur Bolne Wala Ped" ke 21 scene ek click me load.
- **Free generation, do raste:**
  1. **Colab notebook export** — saare prompts bhari hui `.ipynb` file download
     karo, free T4 GPU par chalao, clips zip me wapas milega.
  2. **Local GPU** — agar computer me NVIDIA GPU hai to Wan2.1 yahin chalega.
- **Blank-clip check** — khaali/grey clip bane to turant warning. (Ye galti
  tab hoti hai jab text encoder 4-bit me chalaya jaye; notebook sahi tareeka
  istemal karta hai: float16 CPU encode, phir memory khaali, phir transformer.)
- **Clips jodna** — ffmpeg se saare clips ek vertical video me, bina blur fill.
- **Dialogue ki awaaz** — free Hindi TTS (edge-tts), har scene ki awaaz uske
  clip ki lambai ke hisaab se sync.
- **Negative prompt default** — blurry, deformed, grey, blank, text, watermark,
  changing face sab roka gaya hai.

## ⏱ Kam se kam 1 minute ka video

- Ek generated clip lagbhag **3 second** ka hota hai.
- **1 minute ke liye kam se kam 20 clip** chahiye. App kul lambai dikhata hai
  aur batata hai ki 1 minute ka target poora hai ya kitne second kam hain.
- Taiyaar kahani "Titu aur Bolne Wala Ped" me 21 scene hain = lagbhag
  **63 second**, matlab 1 minute se zyada.
- Scene ki lambai zyada rakho to wo **video-extend** se hisso me banta hai:
  har hissa pichhle hisse ke aakhri frame se shuru hota hai, isliye video
  kata hua nahi lagta aur scene ek dusre se match karte hain.
- **Sachai:** har clip free Colab T4 par 5-8 minute leta hai, isliye 1 minute
  ka video ek click me turant nahi banta. Clips scene-by-scene banakar jodne
  hote hain, kul milakar kuch ghante lag sakte hain. Colab session band ho
  jaye to bane hue clips se aage badho, notebook bane clip dobara nahi banata.

## 📱 Mobile par chalana

- App ka interface **mobile-friendly** hai: bade button, simple layout,
  chhoti screen par sahi dikhta hai.
- Phone browser me kholo: **https://pddvproduction-coder.github.io/pankaj-video-studio/static/**
  (GitHub Pages par frontend host hai; repo me Pages on karna hoga:
  Settings > Pages > Source: GitHub Actions.)
- Mobile par tum character, scene, prompt bana sakte ho aur Colab notebook
  download kar sakte ho.
- **Sachai:** video phone ke andar nahi banega. Phone me GPU model nahi
  chal sakta. Generation free Colab T4 GPU ya computer ke GPU par hoga —
  mobile se prompt/scene bhejkar, notebook Colab me chalakar.
- Clips jodna aur dialogue ki awaaz ke liye backend chahiye (computer par
  `python app.py`), ya clips phone ke kisi editor me jod lo.

## 🚀 Kaise chalaye

```bash
git clone https://github.com/pddvproduction-coder/pankaj-video-studio.git
cd pankaj-video-studio
pip install -r requirements.txt
python app.py
```

Phir browser me kholo: **http://localhost:8000**

Dialogue ki awaaz ke liye (optional, free hai):

```bash
pip install edge-tts
```

Clips jodne ke liye computer me **ffmpeg** hona chahiye.

## 🎞 Video banane ka tareeka (bina GPU wale computer par)

1. App me kahani load karo ya apni banao — character aur scene fix karo.
2. **"Free Colab notebook download karo"** dabao.
3. [Google Colab](https://colab.research.google.com) me notebook kholo.
4. **Runtime > Change runtime type > T4 GPU** chuno (free hai).
5. **Runtime > Run all** dabao. Clips bante jayenge.
6. Aakhir me `clips.zip` download hoga.
7. App me har scene ke saamne uska clip upload karo.
8. **"Saare clips jodkar final video banao"** dabao — dialogue ki awaaz
   jud jayegi, final video download kar lo.

## 🖥 Apna GPU hai to

```bash
pip install -r requirements-gpu.txt
python app.py
```

App GPU khud pehchan lega aur "Isi computer par generate karo" chal jayega.
Model: [Wan2.1 T2V 1.3B](https://huggingface.co/Wan-AI/Wan2.1-T2V-1.3B-Diffusers)
(open-source, pehli baar lagbhag 7-8 GB download hoga).

## 📁 Project structure

```
pankaj-video-studio/
├── app.py                  # FastAPI backend
├── studio/
│   ├── core.py             # character, scene, consistent prompt
│   ├── notebook.py         # free Colab notebook export
│   ├── generate_local.py   # local GPU (Wan2.1) generation
│   ├── video.py            # blank-check + ffmpeg clip joining
│   └── tts.py              # free Hindi dialogue voice
├── static/                 # studio UI (HTML/CSS/JS)
├── examples/               # taiyaar kahani (21 scene)
└── tests/
```

## 🧪 Test

```bash
python -m pytest tests/ -q
```

## 📜 License

MIT — free hai, jo marzi karo. Banaya gaya Pankaj ke Storyteller Titu
channel ke liye. ❤️
