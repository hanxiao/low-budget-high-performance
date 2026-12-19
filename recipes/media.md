# Image, video, speech, and music deployment recipes

All media workloads run on PyTorch 2.11 (`cu128`) with `diffusers`, `kokoro`, `chatterbox-tts`, `qwen-tts`, and `ACE-Step`. Provision any VM tier with `scripts/deploy-vm.sh` and install the Python environment once.

```bash
python3 -m venv /opt/venv
/opt/venv/bin/pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128
/opt/venv/bin/pip install "git+https://github.com/huggingface/diffusers.git" transformers accelerate safetensors soundfile scipy imageio imageio-ffmpeg
/opt/venv/bin/pip install kokoro misaki chatterbox-tts
```

## Image generation (1024x1024)

| Recipe ID | Model | AA Elo | Edit | NVIDIA GPU (GCP SKU) | sec/img | imgs/hr | Peak VRAM | Lowest $/1k imgs |
| --- | --- | ---: | :---: | --- | ---: | ---: | ---: | ---: |
| `g4-full-img-flux2-klein-4b` | FLUX.2-klein-4B | 931 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 0.664 | 5422 | 17.33 GB | $0.33 |
| `g4-full-img-qwen-image-2.1-turbo` | Qwen-Image-2.1-Turbo | 1064 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 2.033 | 1771 | 36.82 GB | $1.01 |
| `g4-full-img-qwen-image-2.1` | Qwen-Image-2.1 | 1047 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 9.394 | 383 | 36.82 GB | $4.66 |
| `g4-full-img-z-image-turbo` | Z-Image-Turbo | 936 | No | RTX PRO 6000 ×1 (GCE g4-48) | 1.898 | 1897 | 21.67 GB | $0.94 |
| `g4-quarter-img-flux2-klein-4b` | FLUX.2-klein-4B | 931 | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 2.514 | 1432 | 17.33 GB | $0.36 |
| `g4-quarter-img-qwen-image-2.1-turbo` | Qwen-Image-2.1-Turbo | 1064 | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 18.871 | 191 | 16.39 GB | $2.69 |
| `g4-quarter-img-z-image-turbo` | Z-Image-Turbo | 936 | No | RTX PRO 6000 ×¼ (GCE g4-12) | 8.334 | 432 | 21.67 GB | $1.19 |
| `l4-img-flux2-klein-4b` | FLUX.2-klein-4B | 931 | Yes | L4 (GCE g2) | 3.842 | 937 | 17.32 GB | $0.55 |
| `l4-img-z-image-turbo` | Z-Image-Turbo | 936 | No | L4 (GCE g2) | 12.244 | 294 | 21.67 GB | $1.74 |
| `t4-img-z-image-turbo` | Z-Image-Turbo | 936 | No | T4 (GCE n1) | 394.775 | 9 | 12.04 GB | $33.74 |
| `g4-full-img-flux3-klein-q4km-sdcpp` | FLUX.3 Image Klein | 1039 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 1.04 | 3462 | 6.5 GB | $0.52 |
| `g4-full-img-flux3-klein-q80-sdcpp` | FLUX.3 Image Klein (Q8) | 1039 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 1.21 | 2975 | 9.0 GB | $0.60 |
| `g4-quarter-img-flux3-klein-q4km-sdcpp` | FLUX.3 Image Klein | 1039 | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 4.08 | 882 | 6.5 GB | $0.58 |
| `g4-quarter-img-qwen-image-2.1-turbo-q4km-sdcpp` | Qwen-Image-2.1-Turbo (GGUF Q4) | 1064 | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 10.595 | 340 | 9.9 GB | $1.51 |
| `g4-full-img-qwen-image-2.1-turbo-q4km-sdcpp` | Qwen-Image-2.1-Turbo (GGUF Q4) | 1064 | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 2.83 | 1272 | 9.9 GB | $1.40 |
| `t4-img-flux2-klein-4b-q4km-sdcpp` | FLUX.2-klein-4B (GGUF Q4) | 931 | Yes | T4 (GCE n1) | 19.94 | 180 | 5.5 GB | $1.70 |
| `t4-img-flux3-klein-q4km-sdcpp` | FLUX.3 Image Klein | 1039 | Yes | T4 (GCE n1) | 23.42 | 154 | 6.5 GB | $2.00 |
| `t4-img-z-image-turbo-q4km-sdcpp` | Z-Image-Turbo (GGUF Q4) | 936 | No | T4 (GCE n1) | 45.58 | 79 | 6.0 GB | $3.89 |
| `l4-img-flux3-klein-q4km-sdcpp` | FLUX.3 Image Klein | 1039 | Yes | L4 (GCE g2) | 7.97 | 452 | 6.5 GB | $1.13 |
| `l4-img-qwen-image-2.1-turbo-q4km-sdcpp` | Qwen-Image-2.1-Turbo (GGUF Q4) | 1064 | Yes | L4 (GCE g2) | 24.05 | 150 | 9.9 GB | $3.41 |
| `l4-img-minimax-h3-image-q2kxl-sdcpp` | MiniMax-H3-Image (Q2) | 1065 | Yes | L4 (GCE g2) | 106.77 | 34 | 18.0 GB | $15.16 |
| `g4-quarter-img-minimax-h3-image-q4kxl-sdcpp` | MiniMax-H3-Image (Q4) | 1065 | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 56.41 | 64 | 19.0 GB | $8.04 |
| `g4-half-img-minimax-h3-image-q4kxl-sdcpp` | MiniMax-H3-Image (Q4) | 1065 | Yes | RTX PRO 6000 ×½ (GCE g4-24) | 5.31 | 678 | 33.5 GB | $1.51 |
| `g4-half-img-flux3-klein-q4km-sdcpp` | FLUX.3 Image Klein | 1039 | Yes | RTX PRO 6000 ×½ (GCE g4-24) | 3.42 | 1053 | 6.5 GB | $0.97 |
| `g4-half-img-qwen-image-2.1-turbo-q4km-sdcpp` | Qwen-Image-2.1-Turbo (GGUF Q4) | 1064 | Yes | RTX PRO 6000 ×½ (GCE g4-24) | 7.38 | 488 | 9.9 GB | $2.10 |

### Deploy commands

#### `g4-full-img-flux2-klein-4b` (FLUX.2-klein-4B on RTX PRO 6000 ×1)

```bash
NAME=lbhp-img TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.bfloat16); pipe.to("cuda"); pipe("...", width=1024, height=1024, num_inference_steps=4).images[0].save("out.png")'
```

#### `g4-full-img-qwen-image-2.1-turbo` (Qwen-Image-2.1-Turbo on RTX PRO 6000 ×1)

```bash
NAME=lbhp-img TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Qwen/Qwen-Image-2.1-Turbo", torch_dtype=torch.bfloat16); pipe.to("cuda"); pipe("...", width=1024, height=1024, num_inference_steps=8).images[0].save("out.png")'
```

#### `g4-full-img-qwen-image-2.1` (Qwen-Image-2.1 on RTX PRO 6000 ×1)

```bash
NAME=lbhp-img TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Qwen/Qwen-Image-2.1", torch_dtype=torch.bfloat16); pipe.to("cuda"); pipe("...", width=1024, height=1024, num_inference_steps=40).images[0].save("out.png")'
```

#### `g4-full-img-z-image-turbo` (Z-Image-Turbo on RTX PRO 6000 ×1)

```bash
NAME=lbhp-img TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Tongyi-MAI/Z-Image-Turbo", torch_dtype=torch.bfloat16); pipe.to("cuda"); pipe("...", width=1024, height=1024, num_inference_steps=8).images[0].save("out.png")'
```

#### `g4-quarter-img-flux2-klein-4b` (FLUX.2-klein-4B on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-img TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.bfloat16); pipe.to("cuda"); pipe("...", width=1024, height=1024, num_inference_steps=4).images[0].save("out.png")'
```

#### `g4-quarter-img-qwen-image-2.1-turbo` (Qwen-Image-2.1-Turbo on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-img TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Qwen/Qwen-Image-2.1-Turbo", torch_dtype=torch.bfloat16); pipe.enable_model_cpu_offload(); pipe("...", width=1024, height=1024, num_inference_steps=8).images[0].save("out.png")'
```

#### `g4-quarter-img-z-image-turbo` (Z-Image-Turbo on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-img TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Tongyi-MAI/Z-Image-Turbo", torch_dtype=torch.bfloat16); pipe.to("cuda"); pipe("...", width=1024, height=1024, num_inference_steps=8).images[0].save("out.png")'
```

#### `l4-img-flux2-klein-4b` (FLUX.2-klein-4B on L4)

```bash
NAME=lbhp-img TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("black-forest-labs/FLUX.2-klein-4B", torch_dtype=torch.bfloat16); pipe.to("cuda"); pipe("...", width=1024, height=1024, num_inference_steps=4).images[0].save("out.png")'
```

#### `l4-img-z-image-turbo` (Z-Image-Turbo on L4)

```bash
NAME=lbhp-img TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Tongyi-MAI/Z-Image-Turbo", torch_dtype=torch.bfloat16); pipe.to("cuda"); pipe("...", width=1024, height=1024, num_inference_steps=8).images[0].save("out.png")'
```

#### `t4-img-z-image-turbo` (Z-Image-Turbo on T4)

```bash
NAME=lbhp-img TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Tongyi-MAI/Z-Image-Turbo", torch_dtype=torch.bfloat16); pipe.enable_model_cpu_offload(); pipe("...", width=1024, height=1024, num_inference_steps=8).images[0].save("out.png")'
```

#### `g4-full-img-flux3-klein-q4km-sdcpp` (FLUX.3 Image Klein on RTX PRO 6000 ×1)

```bash
NAME=lbhp-img TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model flux-3-image-klein-Q4_K_M.gguf --vae flux2-vae.safetensors --llm Qwen3-VL-4B-Instruct-Q4_K_M.gguf --cfg-scale 1.0 --steps 4 -W 1024 -H 1024 -p '...' -o out.png
```

#### `g4-full-img-flux3-klein-q80-sdcpp` (FLUX.3 Image Klein (Q8) on RTX PRO 6000 ×1)

```bash
NAME=lbhp-img TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model flux-3-image-klein-Q8_0.gguf --vae flux2-vae.safetensors --llm Qwen3-VL-4B-Instruct-Q4_K_M.gguf --cfg-scale 1.0 --steps 4 -W 1024 -H 1024 -p '...' -o out.png
```

#### `g4-quarter-img-flux3-klein-q4km-sdcpp` (FLUX.3 Image Klein on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-img TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model flux-3-image-klein-Q4_K_M.gguf --vae flux2-vae.safetensors --llm Qwen3-VL-4B-Instruct-Q4_K_M.gguf --vae-tiling --cfg-scale 1.0 --steps 4 -W 1024 -H 1024 -p '...' -o out.png
```

#### `g4-quarter-img-qwen-image-2.1-turbo-q4km-sdcpp` (Qwen-Image-2.1-Turbo (GGUF Q4) on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-img TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model qwen-image-2.1-turbo-Q4_K_M.gguf --vae qwen_image_2.1_vae_bf16.safetensors --llm Qwen3-VL-8B-Instruct-Q4_K_M.gguf --vae-tiling --cfg-scale 1.0 --sampling-method euler --steps 8 --sigmas '1.0,0.978453,0.95418,0.926626,0.89508,0.845148,0.704534,0.414568,0.0' -W 1024 -H 1024 -p '...' -o out.png
```

#### `g4-full-img-qwen-image-2.1-turbo-q4km-sdcpp` (Qwen-Image-2.1-Turbo (GGUF Q4) on RTX PRO 6000 ×1)

```bash
NAME=lbhp-img TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model qwen-image-2.1-turbo-Q4_K_M.gguf --vae qwen_image_2.1_vae_bf16.safetensors --llm Qwen3-VL-8B-Instruct-Q4_K_M.gguf --vae-tiling --cfg-scale 1.0 --sampling-method euler --steps 8 --sigmas '1.0,0.978453,0.95418,0.926626,0.89508,0.845148,0.704534,0.414568,0.0' -W 1024 -H 1024 -p '...' -o out.png
```

#### `t4-img-flux2-klein-4b-q4km-sdcpp` (FLUX.2-klein-4B (GGUF Q4) on T4)

```bash
NAME=lbhp-img TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
sd-cli --diffusion-model flux-2-klein-4b-Q4_K_M.gguf --vae flux2-vae.safetensors --llm Qwen3-VL-4B-Instruct-Q4_K_M.gguf --vae-tiling --offload-to-cpu --cfg-scale 1.0 --steps 4 -W 1024 -H 1024 -p '...' -o out.png
```

#### `t4-img-flux3-klein-q4km-sdcpp` (FLUX.3 Image Klein on T4)

```bash
NAME=lbhp-img TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
sd-cli --diffusion-model flux-3-image-klein-Q4_K_M.gguf --vae flux2-vae.safetensors --llm Qwen3-VL-4B-Instruct-Q4_K_M.gguf --vae-tiling --offload-to-cpu --cfg-scale 1.0 --steps 4 -W 1024 -H 1024 -p '...' -o out.png
```

#### `t4-img-z-image-turbo-q4km-sdcpp` (Z-Image-Turbo (GGUF Q4) on T4)

```bash
NAME=lbhp-img TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
sd-cli --diffusion-model z-image-turbo-Q4_K_M.gguf --vae ae.safetensors --llm Qwen3-4B-Instruct-2507-Q4_K_M.gguf --vae-tiling --offload-to-cpu --cfg-scale 1.0 --steps 8 -W 1024 -H 1024 -p '...' -o out.png
```

#### `l4-img-flux3-klein-q4km-sdcpp` (FLUX.3 Image Klein on L4)

```bash
NAME=lbhp-img TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
sd-cli --diffusion-model flux-3-image-klein-Q4_K_M.gguf --vae flux2-vae.safetensors --llm Qwen3-VL-4B-Instruct-Q4_K_M.gguf --vae-tiling --cfg-scale 1.0 --steps 4 -W 1024 -H 1024 -p '...' -o out.png
```

#### `l4-img-qwen-image-2.1-turbo-q4km-sdcpp` (Qwen-Image-2.1-Turbo (GGUF Q4) on L4)

```bash
NAME=lbhp-img TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
sd-cli --diffusion-model qwen-image-2.1-turbo-Q4_K_M.gguf --vae diffusion_pytorch_model.safetensors --llm Qwen3-VL-8B-Instruct-Q4_K_M.gguf --vae-tiling --offload-to-cpu --cfg-scale 1.0 --sampling-method euler --steps 8 --sigmas '1.0,0.978453,0.95418,0.926626,0.89508,0.845148,0.704534,0.414568,0.0' -W 1024 -H 1024 -p '...' -o out.png
```

#### `l4-img-minimax-h3-image-q2kxl-sdcpp` (MiniMax-H3-Image (Q2) on L4)

```bash
NAME=lbhp-img TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
sd-cli --diffusion-model minimax_h3_image_pruned-UD-Q2_K_XL.gguf --llm qwen3vl_32b_minimax_h3-Q4_K_M.gguf --vae diffusion_pytorch_model.safetensors --vae-tiling --offload-to-cpu --steps 6 --cfg-scale 1.0 --sampling-method euler --sigmas minimax-h3-image --rng cpu -W 1024 -H 1024 -p '...' -o out.png
```

#### `g4-quarter-img-minimax-h3-image-q4kxl-sdcpp` (MiniMax-H3-Image (Q4) on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-img TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model minimax_h3_image_pruned-UD-Q4_K_XL.gguf --llm qwen3vl_32b_minimax_h3-Q4_K_M.gguf --vae diffusion_pytorch_model.safetensors --vae-tiling --offload-to-cpu --steps 6 --cfg-scale 1.0 --sampling-method euler --sigmas minimax-h3-image --rng cpu -W 1024 -H 1024 -p '...' -o out.png
```

#### `g4-half-img-minimax-h3-image-q4kxl-sdcpp` (MiniMax-H3-Image (Q4) on RTX PRO 6000 ×½)

```bash
NAME=lbhp-img TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model minimax_h3_image_pruned-UD-Q4_K_XL.gguf --llm qwen3vl_32b_minimax_h3-Q4_K_M.gguf --vae diffusion_pytorch_model.safetensors --vae-tiling --steps 6 --cfg-scale 1.0 --sampling-method euler --sigmas minimax-h3-image --rng cpu -W 1024 -H 1024 -p '...' -o out.png
```

#### `g4-half-img-flux3-klein-q4km-sdcpp` (FLUX.3 Image Klein on RTX PRO 6000 ×½)

```bash
NAME=lbhp-img TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model flux-3-image-klein-Q4_K_M.gguf --vae flux2-vae.safetensors --llm Qwen3-VL-4B-Instruct-Q4_K_M.gguf --vae-tiling --cfg-scale 1.0 --steps 4 -W 1024 -H 1024 -p '...' -o out.png
```

#### `g4-half-img-qwen-image-2.1-turbo-q4km-sdcpp` (Qwen-Image-2.1-Turbo (GGUF Q4) on RTX PRO 6000 ×½)

```bash
NAME=lbhp-img TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh
sd-cli --diffusion-model qwen-image-2.1-turbo-Q4_K_M.gguf --vae diffusion_pytorch_model.safetensors --llm Qwen3-VL-8B-Instruct-Q4_K_M.gguf --vae-tiling --cfg-scale 1.0 --sampling-method euler --steps 8 --sigmas '1.0,0.978453,0.95418,0.926626,0.89508,0.845148,0.704534,0.414568,0.0' -W 1024 -H 1024 -p '...' -o out.png
```

## Video generation (5s clips)

| Recipe ID | Model | Output | I2V | NVIDIA GPU (GCP SKU) | sec/clip | clips/hr | Peak VRAM | Lowest $/min video |
| --- | --- | --- | :---: | --- | ---: | ---: | ---: | ---: |
| `g4-full-vid-hunyuanvideo-1.5-480p` | HunyuanVideo 1.5 | 832x480 16fps | No | RTX PRO 6000 ×1 (GCE g4-48) | 448.2 | 8.03 | 40.74 GB | $2.62 |
| `g4-full-vid-wan22-t2v-a14b-480p` | Wan 2.2 A14B | 832x480 16fps | No | RTX PRO 6000 ×1 (GCE g4-48) | 351.1 | 10.25 | 67.86 GB | $2.08 |
| `g4-full-vid-wan22-ti2v-5b-720p` | Wan 2.2 TI2V 5B | 1280x704 24fps | Yes | RTX PRO 6000 ×1 (GCE g4-48) | 143.6 | 25.07 | 26.47 GB | $0.85 |
| `g4-quarter-vid-wan22-ti2v-5b-720p` | Wan 2.2 TI2V 5B | 1280x704 24fps | Yes | RTX PRO 6000 ×¼ (GCE g4-12) | 577.5 | 6.23 | 14.56 GB | $0.99 |
| `l4-vid-wan22-ti2v-5b-720p` | Wan 2.2 TI2V 5B | 1280x704 24fps | Yes | L4 (GCE g2) | 885.7 | 4.06 | 14.56 GB | $1.50 |
| `g4-full-vid-wan22-a14b-lightx2v-4step-480p` | Wan 2.2 A14B LightX2V (480p) | 832x480 16fps | No | RTX PRO 6000 ×1 (GCE g4-48) | 27.4 | 131.48 | 67.85 GB | $0.16 |
| `g4-full-vid-wan22-a14b-lightx2v-4step-720p` | Wan 2.2 A14B LightX2V (720p) | 1280x720 16fps | No | RTX PRO 6000 ×1 (GCE g4-48) | 93.8 | 38.4 | 72.44 GB | $0.55 |
| `l4-vid-wan21-1.3b-causvid-4step` | Wan 2.1 1.3B CausVid (4-step) | 832x480 16fps | No | L4 (GCE g2) | 49.0 | 73.39 | 15.04 GB | $0.08 |
| `g4-quarter-vid-wan21-1.3b-causvid-4step` | Wan 2.1 1.3B CausVid (4-step) | 832x480 16fps | No | RTX PRO 6000 ×¼ (GCE g4-12) | 36.4 | 98.98 | 15.04 GB | $0.06 |
| `g4-half-vid-wan21-1.3b-causvid-4step` | Wan 2.1 1.3B CausVid (4-step) | 832x480 16fps | No | RTX PRO 6000 ×½ (GCE g4-24) | 17.6 | 204.08 | 15.04 GB | $0.06 |

### Deploy commands

#### `g4-full-vid-hunyuanvideo-1.5-480p` (HunyuanVideo 1.5 on RTX PRO 6000 ×1)

```bash
NAME=lbhp-vid TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("hunyuanvideo-community/HunyuanVideo-1.5-Diffusers-480p_t2v", torch_dtype=torch.bfloat16); pipe.vae.enable_tiling(); pipe.to("cuda"); pipe("...", width=832, height=480, num_frames=81, num_inference_steps=30)'
```

#### `g4-full-vid-wan22-t2v-a14b-480p` (Wan 2.2 A14B on RTX PRO 6000 ×1)

```bash
NAME=lbhp-vid TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Wan-AI/Wan2.2-T2V-A14B-Diffusers", torch_dtype=torch.bfloat16); pipe.vae.enable_tiling(); pipe.to("cuda"); pipe("...", width=832, height=480, num_frames=81, num_inference_steps=30)'
```

#### `g4-full-vid-wan22-ti2v-5b-720p` (Wan 2.2 TI2V 5B on RTX PRO 6000 ×1)

```bash
NAME=lbhp-vid TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Wan-AI/Wan2.2-TI2V-5B-Diffusers", torch_dtype=torch.bfloat16); pipe.vae.enable_tiling(); pipe.to("cuda"); pipe("...", width=1280, height=704, num_frames=121, num_inference_steps=30)'
```

#### `g4-quarter-vid-wan22-ti2v-5b-720p` (Wan 2.2 TI2V 5B on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-vid TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Wan-AI/Wan2.2-TI2V-5B-Diffusers", torch_dtype=torch.bfloat16); pipe.vae.enable_tiling(); pipe.enable_model_cpu_offload(); pipe("...", width=1280, height=704, num_frames=121, num_inference_steps=30)'
```

#### `l4-vid-wan22-ti2v-5b-720p` (Wan 2.2 TI2V 5B on L4)

```bash
NAME=lbhp-vid TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import DiffusionPipeline; pipe = DiffusionPipeline.from_pretrained("Wan-AI/Wan2.2-TI2V-5B-Diffusers", torch_dtype=torch.bfloat16); pipe.vae.enable_tiling(); pipe.enable_model_cpu_offload(); pipe("...", width=1280, height=704, num_frames=121, num_inference_steps=30)'
```

#### `g4-full-vid-wan22-a14b-lightx2v-4step-480p` (Wan 2.2 A14B LightX2V (480p) on RTX PRO 6000 ×1)

```bash
NAME=lbhp-vid TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import WanPipeline; from huggingface_hub import hf_hub_download; p=WanPipeline.from_pretrained("Wan-AI/Wan2.2-T2V-A14B-Diffusers",torch_dtype=torch.bfloat16); p.load_lora_weights(hf_hub_download("lightx2v/Wan2.2-Distill-Loras","wan2.2_t2v_A14b_high_noise_lora_rank64_lightx2v_4step_1217.safetensors"),adapter_name="hi"); p.load_lora_weights(hf_hub_download("lightx2v/Wan2.2-Distill-Loras","wan2.2_t2v_A14b_low_noise_lora_rank64_lightx2v_4step_1217.safetensors"),adapter_name="lo",load_into_transformer_2=True); p.fuse_lora(adapter_names=["hi"],components=["transformer"]); p.fuse_lora(adapter_names=["lo"],components=["transformer_2"]); p.unload_lora_weights(); p.vae.enable_tiling(); p.to("cuda"); p("...",width=832,height=480,num_frames=81,num_inference_steps=4,guidance_scale=1.0,guidance_scale_2=1.0)'
```

#### `g4-full-vid-wan22-a14b-lightx2v-4step-720p` (Wan 2.2 A14B LightX2V (720p) on RTX PRO 6000 ×1)

```bash
NAME=lbhp-vid TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import WanPipeline; from huggingface_hub import hf_hub_download; p=WanPipeline.from_pretrained("Wan-AI/Wan2.2-T2V-A14B-Diffusers",torch_dtype=torch.bfloat16); p.load_lora_weights(hf_hub_download("lightx2v/Wan2.2-Distill-Loras","wan2.2_t2v_A14b_high_noise_lora_rank64_lightx2v_4step_1217.safetensors"),adapter_name="hi"); p.load_lora_weights(hf_hub_download("lightx2v/Wan2.2-Distill-Loras","wan2.2_t2v_A14b_low_noise_lora_rank64_lightx2v_4step_1217.safetensors"),adapter_name="lo",load_into_transformer_2=True); p.fuse_lora(adapter_names=["hi"],components=["transformer"]); p.fuse_lora(adapter_names=["lo"],components=["transformer_2"]); p.unload_lora_weights(); p.vae.enable_tiling(); p.to("cuda"); p("...",width=1280,height=720,num_frames=81,num_inference_steps=4,guidance_scale=1.0,guidance_scale_2=1.0)'
```

#### `l4-vid-wan21-1.3b-causvid-4step` (Wan 2.1 1.3B CausVid (4-step) on L4)

```bash
NAME=lbhp-vid TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import WanPipeline; from huggingface_hub import hf_hub_download; p=WanPipeline.from_pretrained("Wan-AI/Wan2.1-T2V-1.3B-Diffusers",torch_dtype=torch.bfloat16); p.load_lora_weights(hf_hub_download("Kijai/WanVideo_comfy","Wan21_CausVid_bidirect2_T2V_1_3B_lora_rank32.safetensors"),adapter_name="c"); p.fuse_lora(adapter_names=["c"]); p.unload_lora_weights(); p.vae.enable_tiling(); p.to("cuda"); p("...",width=832,height=480,num_frames=81,num_inference_steps=4,guidance_scale=1.0)'
```

#### `g4-quarter-vid-wan21-1.3b-causvid-4step` (Wan 2.1 1.3B CausVid (4-step) on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-vid TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import WanPipeline; from huggingface_hub import hf_hub_download; p=WanPipeline.from_pretrained("Wan-AI/Wan2.1-T2V-1.3B-Diffusers",torch_dtype=torch.bfloat16); p.load_lora_weights(hf_hub_download("Kijai/WanVideo_comfy","Wan21_CausVid_bidirect2_T2V_1_3B_lora_rank32.safetensors"),adapter_name="c"); p.fuse_lora(adapter_names=["c"]); p.unload_lora_weights(); p.vae.enable_tiling(); p.to("cuda"); p("...",width=832,height=480,num_frames=81,num_inference_steps=4,guidance_scale=1.0)'
```

#### `g4-half-vid-wan21-1.3b-causvid-4step` (Wan 2.1 1.3B CausVid (4-step) on RTX PRO 6000 ×½)

```bash
NAME=lbhp-vid TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'import torch; from diffusers import WanPipeline; from huggingface_hub import hf_hub_download; p=WanPipeline.from_pretrained("Wan-AI/Wan2.1-T2V-1.3B-Diffusers",torch_dtype=torch.bfloat16); p.load_lora_weights(hf_hub_download("Kijai/WanVideo_comfy","Wan21_CausVid_bidirect2_T2V_1_3B_lora_rank32.safetensors"),adapter_name="c"); p.fuse_lora(adapter_names=["c"]); p.unload_lora_weights(); p.vae.enable_tiling(); p.to("cuda"); p("...",width=832,height=480,num_frames=81,num_inference_steps=4,guidance_scale=1.0)'
```

## Speech (TTS) and music generation

| Recipe ID | Model | Type | Speech Elo | NVIDIA GPU (GCP SKU) | Speed | Peak VRAM | Lowest $/hr audio |
| --- | --- | --- | ---: | --- | ---: | ---: | ---: |
| `g4-full-music-acestep` | ACE-Step 3.5B | MUSIC | - | RTX PRO 6000 ×1 (GCE g4-48) | 30.03x RT | 8.48 GB | $0.0594 |
| `g4-full-tts-chatterbox` | Chatterbox | TTS | 1023 | RTX PRO 6000 ×1 (GCE g4-48) | 4.58x RT | 3.24 GB | $0.3897 |
| `g4-full-tts-kokoro-82m` | Kokoro 82M | TTS | 1060 | RTX PRO 6000 ×1 (GCE g4-48) | 289.6x RT | 0.82 GB | $0.0062 |
| `g4-full-tts-qwen3-1.7b` | Qwen3-TTS 1.7B | TTS | 932 | RTX PRO 6000 ×1 (GCE g4-48) | 1.62x RT | 4.28 GB | $1.1019 |
| `g4-quarter-music-acestep` | ACE-Step 3.5B | MUSIC | - | RTX PRO 6000 ×¼ (GCE g4-12) | 10.45x RT | 8.48 GB | $0.0491 |
| `g4-quarter-tts-chatterbox` | Chatterbox | TTS | 1023 | RTX PRO 6000 ×¼ (GCE g4-12) | 2.89x RT | 3.24 GB | $0.1775 |
| `g4-quarter-tts-kokoro-82m` | Kokoro 82M | TTS | 1060 | RTX PRO 6000 ×¼ (GCE g4-12) | 112.6x RT | 0.82 GB | $0.0046 |
| `g4-quarter-tts-qwen3-1.7b` | Qwen3-TTS 1.7B | TTS | 932 | RTX PRO 6000 ×¼ (GCE g4-12) | 1.48x RT | 4.25 GB | $0.3466 |
| `l4-music-acestep` | ACE-Step 3.5B | MUSIC | - | L4 (GCE g2) | 8.54x RT | 8.48 GB | $0.0598 |
| `l4-tts-chatterbox` | Chatterbox | TTS | 1023 | L4 (GCE g2) | 1.12x RT | 3.27 GB | $0.4562 |
| `l4-tts-kokoro-82m` | Kokoro 82M | TTS | 1060 | L4 (GCE g2) | 85.6x RT | 0.79 GB | $0.0060 |
| `t4-tts-chatterbox` | Chatterbox | TTS | 1023 | T4 (GCE n1) | 1.1x RT | 3.23 GB | $0.2791 |
| `t4-tts-kokoro-82m` | Kokoro 82M | TTS | 1060 | T4 (GCE n1) | 44.4x RT | 0.79 GB | $0.0069 |
| `t4-tts-qwen3-1.7b` | Qwen3-TTS 1.7B | TTS | 932 | T4 (GCE n1) | 0.38x RT | 4.31 GB | $0.8079 |
| `g4-quarter-tts-phonon-31m` | Phonon 31M | TTS | 1108 | RTX PRO 6000 ×¼ (GCE g4-12) | 6.9x RT | 0.07 GB | $0.0743 |
| `g4-full-tts-phonon-31m` | Phonon 31M | TTS | 1108 | RTX PRO 6000 ×1 (GCE g4-48) | 5.3x RT | 0.07 GB | $0.3368 |
| `l4-tts-phonon-31m` | Phonon 31M | TTS | 1108 | L4 (GCE g2) | 3.19x RT | 0.07 GB | $0.1602 |
| `l4-tts-omnivoice` | OmniVoice (600+ lang) | TTS | - | L4 (GCE g2) | 7.72x RT | 2.11 GB | $0.0662 |
| `g4-quarter-tts-omnivoice` | OmniVoice (600+ lang) | TTS | - | RTX PRO 6000 ×¼ (GCE g4-12) | 18.12x RT | 2.15 GB | $0.0283 |
| `t4-tts-phonon-31m` | Phonon 31M | TTS | 1108 | T4 (GCE n1) | 2.9x RT | 0.08 GB | $0.1059 |
| `t4-tts-omnivoice` | OmniVoice (600+ lang) | TTS | - | T4 (GCE n1) | 6.54x RT | 2.11 GB | $0.0469 |
| `g4-half-tts-phonon-31m` | Phonon 31M | TTS | 1108 | RTX PRO 6000 ×½ (GCE g4-24) | 15.38x RT | 2.72 GB | $0.0667 |
| `g4-half-tts-omnivoice` | OmniVoice (600+ lang) | TTS | - | RTX PRO 6000 ×½ (GCE g4-24) | 32.98x RT | 2.16 GB | $0.0311 |

### Deploy commands

#### `g4-full-music-acestep` (ACE-Step 3.5B on RTX PRO 6000 ×1)

```bash
NAME=lbhp-aud TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
git clone https://github.com/ace-step/ACE-Step.git && python3 -c 'from acestep.pipeline_ace_step import ACEStepPipeline; p=ACEStepPipeline(dtype="bfloat16"); p.load_checkpoint(); p(audio_duration=60.0, prompt="indie electronic, 120 bpm", lyrics="[verse]...", infer_step=27, save_path="song.wav")'
```

#### `g4-full-tts-chatterbox` (Chatterbox on RTX PRO 6000 ×1)

```bash
NAME=lbhp-aud TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
pip install chatterbox-tts && python3 -c 'from chatterbox.tts import ChatterboxTTS; import soundfile as sf; m=ChatterboxTTS.from_pretrained(device="cuda"); sf.write("out.wav", m.generate("Hello world").cpu().numpy().T, m.sr)'
```

#### `g4-full-tts-kokoro-82m` (Kokoro 82M on RTX PRO 6000 ×1)

```bash
NAME=lbhp-aud TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
pip install kokoro soundfile && python3 -c 'from kokoro import KPipeline; import soundfile as sf; p=KPipeline(lang_code="a",device="cuda"); sf.write("out.wav", list(p("Hello world", voice="af_heart"))[0][2], 24000)'
```

#### `g4-full-tts-qwen3-1.7b` (Qwen3-TTS 1.7B on RTX PRO 6000 ×1)

```bash
NAME=lbhp-aud TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
pip install qwen-tts soundfile && python3 -c 'import torch, soundfile as sf; from qwen_tts import Qwen3TTSModel; m=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",device_map="cuda:0",dtype=torch.bfloat16); w,sr=m.generate_custom_voice(text="Hello",language="English",speaker="Ryan"); sf.write("out.wav",w[0],sr)'
```

#### `g4-quarter-music-acestep` (ACE-Step 3.5B on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-aud TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
git clone https://github.com/ace-step/ACE-Step.git && python3 -c 'from acestep.pipeline_ace_step import ACEStepPipeline; p=ACEStepPipeline(dtype="bfloat16"); p.load_checkpoint(); p(audio_duration=60.0, prompt="indie electronic, 120 bpm", lyrics="[verse]...", infer_step=27, save_path="song.wav")'
```

#### `g4-quarter-tts-chatterbox` (Chatterbox on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-aud TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
pip install chatterbox-tts && python3 -c 'from chatterbox.tts import ChatterboxTTS; import soundfile as sf; m=ChatterboxTTS.from_pretrained(device="cuda"); sf.write("out.wav", m.generate("Hello world").cpu().numpy().T, m.sr)'
```

#### `g4-quarter-tts-kokoro-82m` (Kokoro 82M on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-aud TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
pip install kokoro soundfile && python3 -c 'from kokoro import KPipeline; import soundfile as sf; p=KPipeline(lang_code="a",device="cuda"); sf.write("out.wav", list(p("Hello world", voice="af_heart"))[0][2], 24000)'
```

#### `g4-quarter-tts-qwen3-1.7b` (Qwen3-TTS 1.7B on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-aud TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
pip install qwen-tts soundfile && python3 -c 'import torch, soundfile as sf; from qwen_tts import Qwen3TTSModel; m=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",device_map="cuda:0",dtype=torch.bfloat16); w,sr=m.generate_custom_voice(text="Hello",language="English",speaker="Ryan"); sf.write("out.wav",w[0],sr)'
```

#### `l4-music-acestep` (ACE-Step 3.5B on L4)

```bash
NAME=lbhp-aud TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
git clone https://github.com/ace-step/ACE-Step.git && python3 -c 'from acestep.pipeline_ace_step import ACEStepPipeline; p=ACEStepPipeline(dtype="bfloat16"); p.load_checkpoint(); p(audio_duration=60.0, prompt="indie electronic, 120 bpm", lyrics="[verse]...", infer_step=27, save_path="song.wav")'
```

#### `l4-tts-chatterbox` (Chatterbox on L4)

```bash
NAME=lbhp-aud TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
pip install chatterbox-tts && python3 -c 'from chatterbox.tts import ChatterboxTTS; import soundfile as sf; m=ChatterboxTTS.from_pretrained(device="cuda"); sf.write("out.wav", m.generate("Hello world").cpu().numpy().T, m.sr)'
```

#### `l4-tts-kokoro-82m` (Kokoro 82M on L4)

```bash
NAME=lbhp-aud TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
pip install kokoro soundfile && python3 -c 'from kokoro import KPipeline; import soundfile as sf; p=KPipeline(lang_code="a",device="cuda"); sf.write("out.wav", list(p("Hello world", voice="af_heart"))[0][2], 24000)'
```

#### `t4-tts-chatterbox` (Chatterbox on T4)

```bash
NAME=lbhp-aud TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
pip install chatterbox-tts && python3 -c 'from chatterbox.tts import ChatterboxTTS; import soundfile as sf; m=ChatterboxTTS.from_pretrained(device="cuda"); sf.write("out.wav", m.generate("Hello world").cpu().numpy().T, m.sr)'
```

#### `t4-tts-kokoro-82m` (Kokoro 82M on T4)

```bash
NAME=lbhp-aud TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
pip install kokoro soundfile && python3 -c 'from kokoro import KPipeline; import soundfile as sf; p=KPipeline(lang_code="a",device="cuda"); sf.write("out.wav", list(p("Hello world", voice="af_heart"))[0][2], 24000)'
```

#### `t4-tts-qwen3-1.7b` (Qwen3-TTS 1.7B on T4)

```bash
NAME=lbhp-aud TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
pip install qwen-tts soundfile && python3 -c 'import torch, soundfile as sf; from qwen_tts import Qwen3TTSModel; m=Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-CustomVoice",device_map="cuda:0",dtype=torch.bfloat16); w,sr=m.generate_custom_voice(text="Hello",language="English",speaker="Ryan"); sf.write("out.wav",w[0],sr)'
```

#### `g4-quarter-tts-phonon-31m` (Phonon 31M on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-aud TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'from transformers import AutoProcessor, GradiumPhononTTSForConditionalGeneration; from huggingface_hub import hf_hub_download; from safetensors.torch import load_file; p=AutoProcessor.from_pretrained("gradium/phonon-31m-en"); m=GradiumPhononTTSForConditionalGeneration.from_pretrained("gradium/phonon-31m-en").to("cuda"); v=load_file(hf_hub_download("gradium/phonon-voices","voices/LMDIYE0Oa377Qh6Z.safetensors"))["speaker_wavs"][0].T.float(); inp=p.apply_chat_template([{"role":"user","content":[{"type":"audio"},{"type":"text","text":"Hello from Phonon."}]}],tokenize=True,return_dict=True,add_generation_prompt=True,processor_kwargs={"audio_prompt_latents":[v]}).to("cuda"); o=m.generate(**inp); p.save_audio(p.decode(o.audio_latents,o.audio_latents_mask),"out.wav")'
```

#### `g4-full-tts-phonon-31m` (Phonon 31M on RTX PRO 6000 ×1)

```bash
NAME=lbhp-aud TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'from transformers import AutoProcessor, GradiumPhononTTSForConditionalGeneration; from huggingface_hub import hf_hub_download; from safetensors.torch import load_file; p=AutoProcessor.from_pretrained("gradium/phonon-31m-en"); m=GradiumPhononTTSForConditionalGeneration.from_pretrained("gradium/phonon-31m-en").to("cuda"); v=load_file(hf_hub_download("gradium/phonon-voices","voices/LMDIYE0Oa377Qh6Z.safetensors"))["speaker_wavs"][0].T.float(); inp=p.apply_chat_template([{"role":"user","content":[{"type":"audio"},{"type":"text","text":"Hello from Phonon."}]}],tokenize=True,return_dict=True,add_generation_prompt=True,processor_kwargs={"audio_prompt_latents":[v]}).to("cuda"); o=m.generate(**inp); p.save_audio(p.decode(o.audio_latents,o.audio_latents_mask),"out.wav")'
```

#### `l4-tts-phonon-31m` (Phonon 31M on L4)

```bash
NAME=lbhp-aud TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
python3 -c 'from transformers import AutoProcessor, GradiumPhononTTSForConditionalGeneration; from huggingface_hub import hf_hub_download; from safetensors.torch import load_file; p=AutoProcessor.from_pretrained("gradium/phonon-31m-en"); m=GradiumPhononTTSForConditionalGeneration.from_pretrained("gradium/phonon-31m-en").to("cuda"); v=load_file(hf_hub_download("gradium/phonon-voices","voices/LMDIYE0Oa377Qh6Z.safetensors"))["speaker_wavs"][0].T.float(); inp=p.apply_chat_template([{"role":"user","content":[{"type":"audio"},{"type":"text","text":"Hello."}]}],tokenize=True,return_dict=True,add_generation_prompt=True,processor_kwargs={"audio_prompt_latents":[v]}).to("cuda"); o=m.generate(**inp); p.save_audio(p.decode(o.audio_latents,o.audio_latents_mask),"out.wav")'
```

#### `l4-tts-omnivoice` (OmniVoice (600+ lang) on L4)

```bash
NAME=lbhp-aud TIER=l4 PROV=STANDARD bash scripts/deploy-vm.sh
pip install omnivoice && python3 -c 'import torch, soundfile as sf; from omnivoice import OmniVoice; m=OmniVoice.from_pretrained("k2-fsa/OmniVoice",device_map="cuda:0",dtype=torch.float16); sf.write("out.wav",m.generate(text="Hello from OmniVoice.")[0],24000)'
```

#### `g4-quarter-tts-omnivoice` (OmniVoice (600+ lang) on RTX PRO 6000 ×¼)

```bash
NAME=lbhp-aud TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh
pip install omnivoice && python3 -c 'import torch, soundfile as sf; from omnivoice import OmniVoice; m=OmniVoice.from_pretrained("k2-fsa/OmniVoice",device_map="cuda:0",dtype=torch.float16); sf.write("out.wav",m.generate(text="Hello from OmniVoice.")[0],24000)'
```

#### `t4-tts-phonon-31m` (Phonon 31M on T4)

```bash
NAME=lbhp-aud TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
python3 -c 'from transformers import AutoProcessor, GradiumPhononTTSForConditionalGeneration; from huggingface_hub import hf_hub_download; from safetensors.torch import load_file; p=AutoProcessor.from_pretrained("gradium/phonon-31m-en"); m=GradiumPhononTTSForConditionalGeneration.from_pretrained("gradium/phonon-31m-en").to("cuda"); v=load_file(hf_hub_download("gradium/phonon-voices","voices/LMDIYE0Oa377Qh6Z.safetensors"))["speaker_wavs"][0].T.float(); inp=p.apply_chat_template([{"role":"user","content":[{"type":"audio"},{"type":"text","text":"Hello."}]}],tokenize=True,return_dict=True,add_generation_prompt=True,processor_kwargs={"audio_prompt_latents":[v]}).to("cuda"); o=m.generate(**inp); p.save_audio(p.decode(o.audio_latents,o.audio_latents_mask),"out.wav")'
```

#### `t4-tts-omnivoice` (OmniVoice (600+ lang) on T4)

```bash
NAME=lbhp-aud TIER=t4 PROV=STANDARD bash scripts/deploy-vm.sh
pip install omnivoice && python3 -c 'import torch, soundfile as sf; from omnivoice import OmniVoice; m=OmniVoice.from_pretrained("k2-fsa/OmniVoice",device_map="cuda:0",dtype=torch.float16); sf.write("out.wav",m.generate(text="Hello from OmniVoice.")[0],24000)'
```

#### `g4-half-tts-phonon-31m` (Phonon 31M on RTX PRO 6000 ×½)

```bash
NAME=lbhp-aud TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh
python3 -c 'from transformers import AutoProcessor, GradiumPhononTTSForConditionalGeneration; from huggingface_hub import hf_hub_download; from safetensors.torch import load_file; p=AutoProcessor.from_pretrained("gradium/phonon-31m-en"); m=GradiumPhononTTSForConditionalGeneration.from_pretrained("gradium/phonon-31m-en").to("cuda"); v=load_file(hf_hub_download("gradium/phonon-voices","voices/LMDIYE0Oa377Qh6Z.safetensors"))["speaker_wavs"][0].T.float(); inp=p.apply_chat_template([{"role":"user","content":[{"type":"audio"},{"type":"text","text":"Hello."}]}],tokenize=True,return_dict=True,add_generation_prompt=True,processor_kwargs={"audio_prompt_latents":[v]}).to("cuda"); o=m.generate(**inp); p.save_audio(p.decode(o.audio_latents,o.audio_latents_mask),"out.wav")'
```

#### `g4-half-tts-omnivoice` (OmniVoice (600+ lang) on RTX PRO 6000 ×½)

```bash
NAME=lbhp-aud TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh
pip install omnivoice && python3 -c 'import torch, soundfile as sf; from omnivoice import OmniVoice; m=OmniVoice.from_pretrained("k2-fsa/OmniVoice",device_map="cuda:0",dtype=torch.float16); sf.write("out.wav",m.generate(text="Hello from OmniVoice.")[0],24000)'
```
