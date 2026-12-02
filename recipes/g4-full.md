# GCE G4 1x RTX PRO 6000 (`g4-standard-48`, 96 GB VRAM + 180 GiB RAM + 1.5 TB NVMe)

96 GB GDDR7 Blackwell, 1,524 GB/s bandwidth, 48 vCPU, 180 GiB host RAM, 4 x 375 GiB Local Titanium NVMe SSDs ($0/h extra). $2.25/h DWS Flex-Start, $4.50/h on-demand, $1.74/h Spot.

Requires `hyperdisk-balanced` boot disk and either 0 or 4 local NVMe SSDs. Uses standard `common-cu129-ubuntu-2404-nvidia-580` DLVM image (no GRID driver needed for full 1x card).

276 GB combined RAM+VRAM plus 1.5 TB local NVMe eliminates Cloud Run's GCS page-cache cliff and fits 763B DeepSeek-V4.1-Flash-1017 (76.0 tok/s, 131k ctx) and 320B GLM-5.3-Flash (129.1 tok/s, 383k ctx) on one GPU.

## Verified models

| Recipe ID | Model | Quant | Speculation | Context | Prefill (short / long) | Decode on / off | $/M out (best) |
| --- | --- | --- | --- | ---: | --- | --- | ---: |
| `g4-full-gemma4-26b-a4b` | Gemma-4-26B-A4B-it-QAT | UD-Q4_K_XL (14.3 GB) | draft-mtp n=4 | 262,144 | 12671 / 10386 | 433.1 / 476.5 | $1.31 |
| `g4-full-qwen38-27b-dflash2` | Qwen3.8-27B | UD-Q4_K_XL (16.4 GB) | draft-dflash2 n=7 | 262,144 | 3938 / 3602 | 212.0 / 244.8 | $2.55 |
| `g4-full-flashnext-iq1s` | Qwen3.8-Flash-Next | UD-IQ1_S (66.4 GB) | draft-mtp n=5 | 262,144 | 4171 / 3946 | 226.5 / 237.9 | $2.63 |
| `g4-full-gemma4-31b-qat` | Gemma-4-31B-it-QAT | UD-Q4_K_XL (17.3 GB) | draft-mtp n=4 | 262,144 | 3750 / 2580 | 181.4 / 190.2 | $3.29 |
| `g4-full-nemotron35-super-120b` | Nemotron-3.5-Super-VL-120B | NVFP4 (77.7 GB) | draft-lilicorr n=3 | 1,048,576 | 3966 / 4231 | 146.1 / 167.7 | $3.73 |
| `g4-full-glm53-flash` | GLM-5.3-Flash | UD-IQ1_S (93.1 GB) | draft-mtp n=2 (built-in) | 382,720 | 1925 / 1568 | 129.1 / 124.0 | $4.84 |
| `g4-full-ornith15-122b` | Ornith-1.5-122B | UD-Q4_K_XL (79.7 GB) | none | 262,144 | 4830 / 4504 | 111.6 / 111.6 | $5.60 |
| `g4-full-ds41-flash` | DeepSeek-V4.1-Flash-1017 | UD-IQ1_S (233 GB, 122 GB active + NVMe Engram) | draft-dspark n=2 (Q8_0) | 131,072 | 679 / 691 | 67.7 / 76.0 | $8.22 |
| `g4-full-nanbeige43-33b` | Nanbeige4.3-33B | Q4_K_M (20.8 GB) | none | 524,288 | 3665 / 2416 | 60.4 / 60.4 | $10.35 |

## Deploy commands

### `g4-full-gemma4-26b-a4b` (Gemma-4-26B-A4B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-gemma4-26b-a4b bash scripts/serve.sh
```

### `g4-full-qwen38-27b-dflash2` (Qwen3.8-27B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS=$'unsloth/Qwen3.8-27B-GGUF|*UD-Q4_K_XL.gguf mmproj-F16.gguf|qwen38-27b
z-lab/Qwen3.8-27B-DFlash2-GGUF|*Q4_K_M.gguf|dflash2' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-qwen38-27b-dflash2 bash scripts/serve.sh
```

### `g4-full-flashnext-iq1s` (Qwen3.8-Flash-Next)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/Qwen3.8-Flash-Next-GGUF|UD-IQ1_S/* *mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf|flashnext' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-flashnext-iq1s bash scripts/serve.sh
```

### `g4-full-gemma4-31b-qat` (Gemma-4-31B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/gemma-4-31B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-31B-it.gguf mmproj-F16.gguf|gemma4-31b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-gemma4-31b-qat bash scripts/serve.sh
```

### `g4-full-nemotron35-super-120b` (Nemotron-3.5-Super-VL-120B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF|NVFP4/* LiLiCorr/*|nemotron-super' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-nemotron35-super-120b bash scripts/serve.sh
```

### `g4-full-glm53-flash` (GLM-5.3-Flash)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/GLM-5.3-Flash-GGUF|UD-IQ1_S/*|glm53-flash' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-glm53-flash bash scripts/serve.sh
```

### `g4-full-ornith15-122b` (Ornith-1.5-122B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/Ornith-1.5-122B-GGUF|UD-Q4_K_XL/*|ornith122b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-ornith15-122b bash scripts/serve.sh
```

### `g4-full-ds41-flash` (DeepSeek-V4.1-Flash-1017)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/DeepSeek-V4.1-Flash-1017-GGUF|UD-IQ1_S/* *dspark-DeepSeek-V4.1-Flash-1017-Q8_0.gguf|ds41-flash' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-ds41-flash bash scripts/serve.sh
```

### `g4-full-nanbeige43-33b` (Nanbeige4.3-33B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='bartowski/Nanbeige_Nanbeige4.3-33B-GGUF|*Q4_K_M.gguf|nanbeige43' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-nanbeige43-33b bash scripts/serve.sh
```
