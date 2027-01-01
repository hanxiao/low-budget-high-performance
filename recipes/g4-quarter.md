# RTX PRO 6000 x1/4 24 GB (GCE `g4-standard-12`, MIG `1g.24gb`)

24 GB GDDR7 Blackwell, ~381 GB/s bandwidth, 12 vCPU, 45 GiB host RAM. $0.71/h DWS Flex-Start, $1.29/h on-demand, $0.53/h Spot (lowest).

Fractional G4 exposes an SR-IOV vGPU (`10de:2bb5`). `scripts/deploy-vm.sh` boots clean `ubuntu-2404-lts-amd64` on `hyperdisk-balanced` with `--scopes=cloud-platform`, installs `gs://gce-nvidia-vgpu-drivers/G4_VGPU/NVIDIA-Linux-x86_64-580.159.03-grid-gcp.run`, and registers `nvidia-cuda-runtime-cu12` and `nvidia-cublas-cu12` via `ldconfig`.

## Verified models

| Recipe ID | Model | Engine | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | Lowest $/M out |
| --- | --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: |
| `g4-quarter-muse15-q4kxl-dflash2-fp16kv` | Muse-Glimmer-1.5-30B | llama.cpp | 34 | No | UD-Q4_K_XL (15.7 GB) | draft-dflash2 n=15 | 401,664 | 1235 / 1149 | 77.2 / 77.2 | $1.91 |
| `g4-quarter-muse15-q4kxl-dflash2-kvq4` | Muse-Glimmer-1.5-30B | llama.cpp | 34 | No | UD-Q4_K_XL (15.7 GB) | draft-dflash2 n=15 | 1,022,976 | 1222 / 1135 | 69.4 / 69.4 | $2.13 |
| `g4-quarter-qwen4-35b-a3b-iq4xs` | Qwen4-35B-A3B | llama.cpp | 25 | Yes | UD-IQ4_XS (20.5 GB + 11.5 GB Engram CPU) | draft-mtp n=2 | 121,344 | 2896 / 2668 | 122.8 / 127.8 | $1.16 |
| `g4-quarter-qwen38-27b-dflash2` | Qwen3.8-27B | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dflash2 n=7 | 175,360 | 1114 / 954 | 84.7 / 88.3 | $1.67 |
| `g4-quarter-inkling-q4` | Inkling-2-Mini | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dspark n=3 | 326,144 | 1555 / 1398 | 75.5 / 75.5 | $1.96 |
| `g4-quarter-qwen36-35b-a3b-iq4xs` | Qwen3.6-35B-A3B | llama.cpp | 19 | Yes | UD-IQ4_XS (17.7 GB) | none | 65,536 | 2908 / 3599 | 104.0 / 104.1 | $1.42 |
| `g4-quarter-nanbeige43-3b-q4km-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q4_K_M (2.6 GB) | draft-dflash2 n=7 | 259,328 | 3255 / 1320 | 174.0 / 199.5 | $0.74 |
| `g4-quarter-nanbeige43-3b-q6k-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q6_K (3.5 GB) | draft-dflash2 n=7 | 248,832 | 2878 / 1254 | 152.7 / 171.6 | $0.86 |
| `g4-quarter-nanbeige43-3b-q80-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q8_0 (4.1 GB, lossless) | draft-dflash2 n=7 | 239,616 | 3450 / 1352 | 126.1 / 138.8 | $1.06 |
| `g4-quarter-muse-glimmer-30b-q4kxl` | Muse-Glimmer-30B | llama.cpp | 6.3 | No | UD-Q4_K_XL (15.9 GB) | none | 65,536 | 1172 / 1239 | 23.0 / 23.0 | $6.42 |
| `g4-quarter-nemotron35-lightning-30b-q3kxl` | Nemotron-3.5-Lightning-30B-A3B | llama.cpp | 6 | No | UD-Q3_K_XL (21.2 GB) | none | 32,768 | 2630 / 4538 | 109.1 / 109.1 | $1.35 |
| `g4-quarter-gemma4-e4b-mtp` | Gemma-4-E4B-it | llama.cpp | 5 | Yes | UD-Q4_K_XL (5.1 GB) | draft-mtp n=4 | 131,072 | 3460 / 8924 | 203.6 / 151.4 | $0.73 |
| `g4-quarter-gemma4-e4b-q4kxl` | Gemma-4-E4B-it | llama.cpp | 5 | Yes | UD-Q4_K_XL (5.1 GB) | none | 131,072 | 4205 / 9006 | 87.1 / 87.2 | $1.69 |
| `g4-quarter-gemma4-31b` | Gemma-4-31B-it-QAT | llama.cpp | 4.4 | Yes | UD-Q4_K_XL (17.3 GB) | draft-mtp n=4 | 101,376 | 936 / 600 | 59.8 / 62.3 | $2.37 |
| `g4-quarter-gemma4-26b-a4b` | Gemma-4-26B-A4B-it-QAT | llama.cpp | 4 | Yes | UD-Q4_K_XL (14.3 GB) | draft-mtp n=4 | 262,144 | 3112 / 2195 | 189.9 / 191.5 | $0.77 |
| `g4-quarter-gpt-oss-20b-q4kxl` | gpt-oss-20b | llama.cpp | 4 | No | UD-Q4_K_XL (11.9 GB) | none | 65,536 | 4703 / 6169 | 125.3 / 125.3 | $1.18 |
| `g4-quarter-lfm25-24b-a2b` | LFM2.5-24B-A2B | llama.cpp | - | No | UD-Q4_K_XL (14.9 GB) | none | 131,072 | 4264 / 3719 | 164.1 / 164.3 | $0.90 |
| `g4-quarter-minicpmo55-mixq3` | MiniCPM-o 5.5 | llama.cpp | - | Yes | mix_q3gud_im (15.5 GB) | none | 262,144 | 2447 / 2293 | 130.5 / 130.5 | $1.13 |
| `g4-quarter-minicpmo55-q4km` | MiniCPM-o 5.5 | llama.cpp | - | Yes | Q4_K_M (21.2 GB) | none | 173,312 | 3323 / 2998 | 126.0 / 126.0 | $1.17 |
| `g4-quarter-flint-v11-q3kxl` | Flint-v1.1 | llama.cpp | - | No | UD-Q3_K_XL (18.5 GB) | none | 32,768 | 2528 / 3686 | 103.4 / 103.3 | $1.43 |
| `g4-quarter-ternary-bonsai-25-27b-mtp` | Ternary-Bonsai-2.5-27B | llama.cpp | - | Yes | Q2_0-mtp (7.9 GB) | draft-mtp n=3 | 262,144 | 1055 / 1120 | 95.5 / 66.2 | $1.55 |
| `g4-quarter-glm47-flash-q4kxl` | GLM-4.7-Flash | llama.cpp | - | No | UD-Q4_K_XL (17.5 GB) | none | 65,536 | 2425 / 2822 | 92.7 / 92.5 | $1.59 |
| `g4-quarter-nemotron35-bolt-74b-iq2xxs` | Nemotron-3.5-Bolt-74B-A9B | llama.cpp | - | No | UD-IQ2_XXS (22.0 GB) | none | 32,768 | 1315 / 1686 | 58.1 / 58.1 | $2.54 |

## Deploy commands

### `g4-quarter-muse15-q4kxl-dflash2-fp16kv` (Muse-Glimmer-1.5-30B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/Muse-Glimmer-1.5-30B-GGUF|Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf|muse15-q4' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-muse15-q4kxl-dflash2-fp16kv bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/muse15-q4/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf -md /opt/models_active/muse15-q4/dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 15 -ngl 99 --fit-target 768 -ub 512 -b 2048 --parallel 1 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-muse15-q4kxl-dflash2-kvq4` (Muse-Glimmer-1.5-30B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/Muse-Glimmer-1.5-30B-GGUF|Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf|muse15-q4' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-muse15-q4kxl-dflash2-kvq4 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/muse15-q4/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf -md /opt/models_active/muse15-q4/dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 15 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --parallel 1 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-qwen4-35b-a3b-iq4xs` (Qwen4-35B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/Qwen4-35B-A3B-GGUF|UD-IQ4_XS/* mmproj-F16.gguf|qwen4-35b-a3b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-qwen4-35b-a3b-iq4xs bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen4-35b-a3b/UD-IQ4_XS/Qwen4-35B-A3B-UD-IQ4_XS-00001-of-00002.gguf --mmproj /opt/models_active/qwen4-35b-a3b/mmproj-F16.gguf --spec-type draft-mtp --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-qwen38-27b-dflash2` (Qwen3.8-27B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS=$'unsloth/Qwen3.8-27B-GGUF|*UD-Q4_K_XL.gguf mmproj-F16.gguf|qwen38-27b
z-lab/Qwen3.8-27B-DFlash2-GGUF|*Q4_K_M.gguf|dflash2' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-qwen38-27b-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen38-27b/Qwen3.8-27B-UD-Q4_K_XL.gguf --mmproj /opt/models_active/qwen38-27b/mmproj-F16.gguf -md /opt/models_active/dflash2/Qwen3.8-27B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 256 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-inkling-q4` (Inkling-2-Mini)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/Inkling-2-Mini-GGUF|*UD-Q4_K_XL.gguf *dspark-Inkling-2-Mini-Q8_0.gguf mmproj-F16.gguf|inkling' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-inkling-q4 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/inkling/Inkling-2-Mini-UD-Q4_K_XL.gguf --mmproj /opt/models_active/inkling/mmproj-F16.gguf -md /opt/models_active/inkling/dspark-Inkling-2-Mini-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 3 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 256 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-qwen36-35b-a3b-iq4xs` (Qwen3.6-35B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/Qwen3.6-35B-A3B-GGUF|Qwen3.6-35B-A3B-UD-IQ4_XS.gguf mmproj-BF16.gguf|qwen36-35b-a3b-iq4xs' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-qwen36-35b-a3b-iq4xs bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen36-35b-a3b-iq4xs/Qwen3.6-35B-A3B-UD-IQ4_XS.gguf --mmproj /opt/models_active/qwen36-35b-a3b-iq4xs/mmproj-BF16.gguf -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -c 65536 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-nanbeige43-3b-q4km-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q4_K_M.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-nanbeige43-3b-q4km-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q4_K_M.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-nanbeige43-3b-q6k-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q6_K.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-nanbeige43-3b-q6k-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q6_K.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-nanbeige43-3b-q80-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q8_0.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-nanbeige43-3b-q80-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q8_0.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-muse-glimmer-30b-q4kxl` (Muse-Glimmer-30B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/Muse-Glimmer-30B-GGUF|Muse-Glimmer-30B-UD-Q4_K_XL.gguf|muse-glimmer-30b-q4kxl' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-muse-glimmer-30b-q4kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/muse-glimmer-30b-q4kxl/Muse-Glimmer-30B-UD-Q4_K_XL.gguf -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -c 65536 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-nemotron35-lightning-30b-q3kxl` (Nemotron-3.5-Lightning-30B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF|NVIDIA-Nemotron-3.5-Lightning-30B-A3B-UD-Q3_K_XL.gguf|nemotron35-lightning-30b-q3kxl' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-nemotron35-lightning-30b-q3kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nemotron35-lightning-30b-q3kxl/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-UD-Q3_K_XL.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 32768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-gemma4-e4b-mtp` (Gemma-4-E4B-it)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/gemma-4-E4B-it-GGUF|gemma-4-E4B-it-UD-Q4_K_XL.gguf mmproj-BF16.gguf mtp-gemma-4-E4B-it.gguf|gemma4-e4b-mtp' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-gemma4-e4b-mtp bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/gemma4-e4b-mtp/gemma-4-E4B-it-UD-Q4_K_XL.gguf --mmproj /opt/models_active/gemma4-e4b-mtp/mmproj-BF16.gguf -md /opt/models_active/gemma4-e4b-mtp/mtp-gemma-4-E4B-it.gguf --spec-type draft-mtp --spec-draft-n-max 4 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -c 131072 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-gemma4-e4b-q4kxl` (Gemma-4-E4B-it)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/gemma-4-E4B-it-GGUF|gemma-4-E4B-it-UD-Q4_K_XL.gguf mmproj-BF16.gguf|gemma4-e4b-q4kxl' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-gemma4-e4b-q4kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/gemma4-e4b-q4kxl/gemma-4-E4B-it-UD-Q4_K_XL.gguf --mmproj /opt/models_active/gemma4-e4b-q4kxl/mmproj-BF16.gguf -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -c 131072 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-gemma4-31b` (Gemma-4-31B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/gemma-4-31B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-31B-it.gguf mmproj-F16.gguf|gemma4-31b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-gemma4-31b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/gemma4-31b/gemma-4-31B-it-qat-UD-Q4_K_XL.gguf --mmproj /opt/models_active/gemma4-31b/mmproj-F16.gguf -md /opt/models_active/gemma4-31b/mtp-gemma-4-31B-it.gguf --spec-type draft-mtp --spec-draft-n-max 4 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 256 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-gemma4-26b-a4b` (Gemma-4-26B-A4B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-gemma4-26b-a4b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/gemma4-26b/gemma-4-26B-A4B-it-qat-UD-Q4_K_XL.gguf --mmproj /opt/models_active/gemma4-26b/mmproj-F16.gguf -md /opt/models_active/gemma4-26b/mtp-gemma-4-26B-A4B-it.gguf --spec-type draft-mtp --spec-draft-n-max 4 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 256 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-gpt-oss-20b-q4kxl` (gpt-oss-20b)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/gpt-oss-20b-GGUF|gpt-oss-20b-UD-Q4_K_XL.gguf|gpt-oss-20b-q4kxl' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-gpt-oss-20b-q4kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/gpt-oss-20b-q4kxl/gpt-oss-20b-UD-Q4_K_XL.gguf -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -c 65536 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-lfm25-24b-a2b` (LFM2.5-24B-A2B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/LFM2.5-24B-A2B-GGUF|*UD-Q4_K_XL.gguf|lfm25' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-lfm25-24b-a2b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/lfm25/LFM2.5-24B-A2B-UD-Q4_K_XL.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 256 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-minicpmo55-mixq3` (MiniCPM-o 5.5)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START ENGINE_URL=https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz MODELS=$'openbmb/MiniCPM-o-5_5-gguf|MiniCPM-o-5_5-mix_q3gud_im.gguf|minicpmo55\nbartowski/MiniCPM-o-5_5-GGUF|mmproj-MiniCPM-o-5_5-f16.gguf|minicpmo55' bash scripts/deploy-vm.sh

# 1b. Build the model-specific engine on the VM
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz -o /tmp/llama-b13877.tgz && sudo tar -xzf /tmp/llama-b13877.tgz -C /opt/llama --strip-components=1 && sudo chmod +x /opt/llama/llama-server

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-minicpmo55-mixq3 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/minicpmo55/MiniCPM-o-5_5-mix_q3gud_im.gguf -ngl 99 -ub 256 -b 2048 --parallel 1 --jinja --fit-target 768 --mmproj /opt/models_active/minicpmo55/mmproj-MiniCPM-o-5_5-f16.gguf -fa on --cache-type-k q8_0 --cache-type-v q8_0 --host 0.0.0.0 --port 8080
```

### `g4-quarter-minicpmo55-q4km` (MiniCPM-o 5.5)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START ENGINE_URL=https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz MODELS=$'openbmb/MiniCPM-o-5_5-gguf|MiniCPM-o-5_5-Q4_K_M.gguf|minicpmo55\nbartowski/MiniCPM-o-5_5-GGUF|mmproj-MiniCPM-o-5_5-f16.gguf|minicpmo55' bash scripts/deploy-vm.sh

# 1b. Build the model-specific engine on the VM
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz -o /tmp/llama-b13877.tgz && sudo tar -xzf /tmp/llama-b13877.tgz -C /opt/llama --strip-components=1 && sudo chmod +x /opt/llama/llama-server

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-minicpmo55-q4km bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/minicpmo55/MiniCPM-o-5_5-Q4_K_M.gguf -ngl 99 -ub 256 -b 2048 --parallel 1 --jinja --fit-target 512 --mmproj /opt/models_active/minicpmo55/mmproj-MiniCPM-o-5_5-f16.gguf -fa on --cache-type-k q4_0 --cache-type-v q4_0 --host 0.0.0.0 --port 8080
```

### `g4-quarter-flint-v11-q3kxl` (Flint-v1.1)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/flint-v1.1-GGUF|flint-v1.1-UD-Q3_K_XL.gguf|flint-v11-q3kxl' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-flint-v11-q3kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/flint-v11-q3kxl/flint-v1.1-UD-Q3_K_XL.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 32768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-ternary-bonsai-25-27b-mtp` (Ternary-Bonsai-2.5-27B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='prism-ml/Ternary-Bonsai-2.5-27B-GGUF|Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf Ternary-Bonsai-2.5-27B-mmproj-BF16.gguf|ternary-bonsai-25-27b-mtp' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-ternary-bonsai-25-27b-mtp bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/ternary-bonsai-25-27b-mtp/Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf --mmproj /opt/models_active/ternary-bonsai-25-27b-mtp/Ternary-Bonsai-2.5-27B-mmproj-BF16.gguf --spec-type draft-mtp --spec-draft-n-max 3 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 262144 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-glm47-flash-q4kxl` (GLM-4.7-Flash)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/GLM-4.7-Flash-GGUF|GLM-4.7-Flash-UD-Q4_K_XL.gguf|glm47-flash-q4kxl' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-glm47-flash-q4kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/glm47-flash-q4kxl/GLM-4.7-Flash-UD-Q4_K_XL.gguf -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -c 65536 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-quarter-nemotron35-bolt-74b-iq2xxs` (Nemotron-3.5-Bolt-74B-A9B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-quarter TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-GGUF|NVIDIA-Nemotron-3.5-Bolt-74B-A9B-UD-IQ2_XXS.gguf|nemotron35-bolt-74b-iq2xxs' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-nemotron35-bolt-74b-iq2xxs bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nemotron35-bolt-74b-iq2xxs/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-UD-IQ2_XXS.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 32768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```
