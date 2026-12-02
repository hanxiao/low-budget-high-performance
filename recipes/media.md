# Image, video, speech, and music deployment recipes

All media workloads run on PyTorch 2.11 (CUDA 12.8) with `diffusers`, `kokoro`, `chatterbox-tts`, `qwen-tts`, and `ACE-Step`. Provision any VM tier with `scripts/deploy-vm.sh` and install the Python environment shown below.

```bash
python3 -m venv /opt/venv
/opt/venv/bin/pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
/opt/venv/bin/pip install "git+https://github.com/huggingface/diffusers.git" transformers accelerate safetensors soundfile scipy imageio imageio-ffmpeg
/opt/venv/bin/pip install kokoro misaki chatterbox-tts
```

## Image generation (1024x1024)

| Recipe ID | Model | AA Elo | Edit | NVIDIA GPU (GCP SKU) | sec/img | imgs/hr | Peak VRAM | $/1k imgs |
| --- | --- | ---: | :---: | --- | ---: | ---: | ---: | ---: |
| `g4-full-img-qwen-image-2.1-turbo` | Qwen-Image-2.1-Turbo | 1064 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 2.033 | 1771 | 36.82 GB | $1.27 |
| `g4-quarter-img-qwen-image-2.1-turbo` | Qwen-Image-2.1-Turbo | 1064 | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 18.871 | 191 | 16.39 GB | $3.39 |
| `g4-full-img-qwen-image-2.1` | Qwen-Image-2.1 | 1047 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 9.394 | 383 | 36.82 GB | $5.87 |
| `g4-full-img-z-image-turbo` | Z-Image-Turbo | 936 | No | RTX PRO 6000 ×1 (GCE g4-48) | 1.898 | 1897 | 21.67 GB | $1.19 |
| `g4-quarter-img-z-image-turbo` | Z-Image-Turbo | 936 | No | RTX PRO 6000 ×¼ (GCE g4-12) | 8.334 | 432 | 21.67 GB | $1.50 |
| `l4-img-z-image-turbo` | Z-Image-Turbo | 936 | No | L4 (GCE g2) | 12.244 | 294 | 21.67 GB | $2.90 |
| `t4-img-z-image-turbo` | Z-Image-Turbo | 936 | No | T4 (GCE n1) | 394.775 | 9 | 12.04 GB | $59.34 |
| `g4-full-img-flux2-klein-4b` | FLUX.2-klein-4B | 931 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 0.664 | 5422 | 17.33 GB | $0.41 |
| `g4-quarter-img-flux2-klein-4b` | FLUX.2-klein-4B | 931 | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 2.514 | 1432 | 17.33 GB | $0.45 |
| `l4-img-flux2-klein-4b` | FLUX.2-klein-4B | 931 | Yes | L4 (GCE g2) | 3.842 | 937 | 17.32 GB | $0.91 |

## Video generation (5s clips)

| Recipe ID | Model | Output | I2V | NVIDIA GPU (GCP SKU) | sec/clip | clips/hr | Peak VRAM | $/min video |
| --- | --- | --- | :---: | --- | ---: | ---: | ---: | ---: |
| `g4-full-vid-wan22-ti2v-5b-720p` | Wan 2.2 TI2V 5B | 1280x704 24fps | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 143.6 | 25.07 | 26.47 GB | $1.07 |
| `g4-quarter-vid-wan22-ti2v-5b-720p` | Wan 2.2 TI2V 5B | 1280x704 24fps | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 577.5 | 6.23 | 14.56 GB | $1.24 |
| `l4-vid-wan22-ti2v-5b-720p` | Wan 2.2 TI2V 5B | 1280x704 24fps | Yes | L4 (GCE g2) | 885.7 | 4.06 | 14.56 GB | $2.51 |
| `g4-full-vid-wan22-t2v-a14b-480p` | Wan 2.2 A14B | 832x480 16fps | No | RTX PRO 6000 ×1 (GCE g4-48) | 351.1 | 10.25 | 67.86 GB | $2.62 |
| `g4-full-vid-hunyuanvideo-1.5-480p` | HunyuanVideo 1.5 | 832x480 16fps | No | RTX PRO 6000 ×1 (GCE g4-48) | 448.2 | 8.03 | 40.74 GB | $3.31 |

## Speech (TTS) and music generation

| Recipe ID | Model | Type | Speech Elo | NVIDIA GPU (GCP SKU) | Speed | Peak VRAM | $/hr audio |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: |
| `g4-quarter-music-acestep` | ACE-Step 3.5B | MUSIC | - | RTX PRO 6000 ×¼ (GCE g4-12) | 10.45x RT | 8.48 GB | $0.0619 |
| `g4-full-music-acestep` | ACE-Step 3.5B | MUSIC | - | RTX PRO 6000 ×1 (GCE g4-48) | 30.03x RT | 8.48 GB | $0.0749 |
| `l4-music-acestep` | ACE-Step 3.5B | MUSIC | - | L4 (GCE g2) | 8.54x RT | 8.48 GB | $0.0999 |
| `g4-quarter-tts-kokoro-82m` | Kokoro 82M | TTS | 1060 | RTX PRO 6000 ×¼ (GCE g4-12) | 112.6x RT | 0.82 GB | $0.0057 |
| `g4-full-tts-kokoro-82m` | Kokoro 82M | TTS | 1060 | RTX PRO 6000 ×1 (GCE g4-48) | 289.6x RT | 0.82 GB | $0.0078 |
| `l4-tts-kokoro-82m` | Kokoro 82M | TTS | 1060 | L4 (GCE g2) | 85.6x RT | 0.79 GB | $0.0100 |
| `t4-tts-kokoro-82m` | Kokoro 82M | TTS | 1060 | T4 (GCE n1) | 44.4x RT | 0.79 GB | $0.0122 |
| `g4-quarter-tts-chatterbox` | Chatterbox | TTS | 1023 | RTX PRO 6000 ×¼ (GCE g4-12) | 2.89x RT | 3.24 GB | $0.2239 |
| `g4-quarter-tts-qwen3-1.7b` | Qwen3-TTS 1.7B | TTS | 932 | RTX PRO 6000 ×¼ (GCE g4-12) | 1.48x RT | 4.25 GB | $0.4372 |
| `t4-tts-chatterbox` | Chatterbox | TTS | 1023 | T4 (GCE n1) | 1.1x RT | 3.23 GB | $0.4909 |
| `g4-full-tts-chatterbox` | Chatterbox | TTS | 1023 | RTX PRO 6000 ×1 (GCE g4-48) | 4.58x RT | 3.24 GB | $0.4913 |
| `l4-tts-chatterbox` | Chatterbox | TTS | 1023 | L4 (GCE g2) | 1.12x RT | 3.27 GB | $0.7616 |
| `g4-full-tts-qwen3-1.7b` | Qwen3-TTS 1.7B | TTS | 932 | RTX PRO 6000 ×1 (GCE g4-48) | 1.62x RT | 4.28 GB | $1.3889 |
| `t4-tts-qwen3-1.7b` | Qwen3-TTS 1.7B | TTS | 932 | T4 (GCE n1) | 0.38x RT | 4.31 GB | $1.4211 |
