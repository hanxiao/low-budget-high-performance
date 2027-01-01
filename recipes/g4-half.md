# RTX PRO 6000 x1/2 48 GB (GCE `g4-standard-24`, MIG `2g.48gb`)

48 GB GDDR7 Blackwell, 765 GB/s bandwidth, 24 vCPU, 90 GiB host RAM, 750 GiB Local SSD. $1.42/h DWS Flex-Start, $2.59/h on-demand, $1.06/h Spot (lowest).

Uses the same GRID vGPU driver and CUDA 12 runtime bootstrap automated by `scripts/deploy-vm.sh`. With 48 GB VRAM plus 90 GiB RAM, `g4-standard-24` runs 125B Qwen3.8-Flash-Next (`UD-IQ1_S`, AA 28.0) with vision and MTP at 170.1 tok/s ($1.74/M Spot) by placing the 26.8 GB per-layer n-gram table in host RAM.

## Verified models

| Recipe ID | Model | Engine | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | Lowest $/M out |
| --- | --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: |
| `g4-half-muse15-q4kxl-dflash2` | Muse-Glimmer-1.5-30B | llama.cpp | 34 | No | UD-Q4_K_XL (15.7 GB) | draft-dflash2 n=15 | 1,048,576 | 2443 / 2280 | 139.5 / 139.9 | $2.11 |
| `g4-half-muse15-q8-dflash2` | Muse-Glimmer-1.5-30B | llama.cpp | 34 | No | Q8_0 (29.6 GB) | draft-dflash2 n=15 | 1,048,576 | 2591 / 2426 | 89.8 / 89.8 | $3.29 |
| `g4-half-flashnext-iq1s` | Qwen3.8-Flash-Next | llama.cpp | 28 | Yes | UD-IQ1_S (66.4 GB) | draft-mtp n=5 | 262,144 | 2473 / 2278 | 140.1 / 170.1 | $1.74 |
| `g4-half-qwen4-35b-a3b-q4kxl` | Qwen4-35B-A3B | llama.cpp | 25 | Yes | UD-Q4_K_XL (24.7 GB + 11.5 GB Engram CPU) | draft-mtp n=2 | 1,011,968 | 5318 / 4999 | 175.5 / 182.6 | $1.62 |
| `g4-half-qwen4-35b-a3b-q8kxl` | Qwen4-35B-A3B | llama.cpp | 25 | Yes | UD-Q8_K_XL (40.5 GB + 21.8 GB Engram CPU) | draft-mtp n=2 | 429,824 | 5117 / 4747 | 138.0 / 146.2 | $2.02 |
| `g4-half-ling32-air-iq1s` | Ling-3.2-Air | llama.cpp | 23 | Yes | IQ1_S (29.8 GB) | none | 65,536 | 2115 / 3113 | 110.8 / 110.1 | $2.66 |
| `g4-half-qwen38-27b-dflash2` | Qwen3.8-27B | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dflash2 n=7 | 262,144 | 2210 / 1967 | 141.5 / 161.5 | $1.83 |
| `g4-half-inkling-q8` | Inkling-2-Mini | llama.cpp | 20.1 | Yes | UD-Q8_K_XL (21.3 GB, lossless) | draft-dspark n=3 | 1,048,576 | 3367 / 3017 | 124.6 / 124.6 | $2.37 |
| `g4-half-qwen36-35b-a3b-q4kxl` | Qwen3.6-35B-A3B | llama.cpp | 19 | Yes | UD-Q4_K_XL (22.4 GB) | none | 131,072 | 5367 / 7451 | 159.4 / 159.6 | $1.85 |
| `g4-half-nanbeige43-3b-q4km-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q4_K_M (2.6 GB) | draft-dflash2 n=7 | 524,288 | 5976 / 2595 | 321.4 / 333.0 | $0.89 |
| `g4-half-nanbeige43-3b-q6k-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q6_K (3.5 GB) | draft-dflash2 n=7 | 524,288 | 5469 / 2464 | 235.2 / 275.5 | $1.07 |
| `g4-half-nanbeige43-3b-q80-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q8_0 (4.1 GB, lossless) | draft-dflash2 n=7 | 524,288 | 6386 / 2633 | 257.0 / 239.2 | $1.15 |
| `g4-half-nemotron35-lightning-30b` | Nemotron-3.5-Lightning-30B-A3B | llama.cpp | 6 | No | UD-Q4_K_XL (25.5 GB) | none | 1,048,576 | 7551 / 7413 | 182.5 / 182.5 | $1.62 |
| `g4-half-gemma4-26b-a4b` | Gemma-4-26B-A4B-it-QAT | llama.cpp | 4 | Yes | UD-Q4_K_XL (14.3 GB) | draft-mtp n=4 | 262,144 | 7739 / 5356 | 301.1 / 304.3 | $0.97 |
| `g4-half-minicpmo55-q4km-dspark` | MiniCPM-o 5.5 | llama.cpp | - | Yes | Q4_K_M (21.2 GB) | draft-dspark n=3 (Q8_0) | 262,144 | 5688 / 5073 | 262.2 / 271.8 | $1.09 |
| `g4-half-minicpmo55-q4km` | MiniCPM-o 5.5 | llama.cpp | - | Yes | Q4_K_M (21.2 GB) | none | 262,144 | 5787 / 5244 | 221.6 / 221.6 | $1.33 |
| `g4-half-minicpmo55-q8` | MiniCPM-o 5.5 | llama.cpp | - | Yes | Q8_0 (36.9 GB) | none | 262,144 | 4727 / 4329 | 168.5 / 168.5 | $1.75 |
| `g4-half-nemotron35-bolt-74b-q3` | Nemotron-3.5-Bolt-74B-A9B | llama.cpp | - | Yes | UD-Q3_K_XL (39.0 GB) | draft-dflash n=5 | 262,144 | 2555 / 2534 | 161.6 / 167.8 | $1.76 |
| `g4-half-ternary-bonsai-25-27b-mtp` | Ternary-Bonsai-2.5-27B | llama.cpp | - | Yes | Q2_0-mtp (7.9 GB) | draft-mtp n=3 | 262,144 | 2028 / 2309 | 154.7 / 120.5 | $1.91 |

## Deploy commands

### `g4-half-muse15-q4kxl-dflash2` (Muse-Glimmer-1.5-30B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-half TIER=g4-half PROV=FLEX_START MODELS='unsloth/Muse-Glimmer-1.5-30B-GGUF|Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf|muse15-q4' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-muse15-q4kxl-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/muse15-q4/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf -md /opt/models_active/muse15-q4/dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 15 -ngl 99 --fit-target 768 -ub 512 -b 2048 --parallel 1 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-muse15-q8-dflash2` (Muse-Glimmer-1.5-30B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-half TIER=g4-half PROV=FLEX_START MODELS='unsloth/Muse-Glimmer-1.5-30B-GGUF|Muse-Glimmer-1.5-30B-Q8_0.gguf dflash/dflash-Muse-Glimmer-1.5-30B-Q8_0.gguf|muse15-q8' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-muse15-q8-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/muse15-q8/Muse-Glimmer-1.5-30B-Q8_0.gguf -md /opt/models_active/muse15-q8/dflash/dflash-Muse-Glimmer-1.5-30B-Q8_0.gguf --spec-type draft-dflash2 --spec-draft-n-max 15 -ngl 99 --fit-target 768 -ub 512 -b 2048 --parallel 1 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-flashnext-iq1s` (Qwen3.8-Flash-Next)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS='unsloth/Qwen3.8-Flash-Next-GGUF|UD-IQ1_S/* *mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf mmproj-F16.gguf|flashnext' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-flashnext-iq1s bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/flashnext/UD-IQ1_S/Qwen3.8-Flash-Next-UD-IQ1_S-00001-of-00003.gguf --mmproj /opt/models_active/flashnext/mmproj-F16.gguf -md /opt/models_active/flashnext/MTP/mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf --spec-type draft-mtp --spec-draft-n-max 5 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 1024 -ub 512 -b 2048 --load-mode mmap --lazy-mode on --override-tensor per_layer_token_embd.weight=CPU --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-qwen4-35b-a3b-q4kxl` (Qwen4-35B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-half TIER=g4-half PROV=FLEX_START MODELS='unsloth/Qwen4-35B-A3B-GGUF|UD-Q4_K_XL/* mmproj-F16.gguf|qwen4-35b-a3b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-qwen4-35b-a3b-q4kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen4-35b-a3b/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf --mmproj /opt/models_active/qwen4-35b-a3b/mmproj-F16.gguf --spec-type draft-mtp --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --fit-target 768 -ub 512 -b 2048 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-qwen4-35b-a3b-q8kxl` (Qwen4-35B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-half TIER=g4-half PROV=FLEX_START MODELS='unsloth/Qwen4-35B-A3B-GGUF|UD-Q8_K_XL/* mmproj-F16.gguf|qwen4-35b-a3b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-qwen4-35b-a3b-q8kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen4-35b-a3b/UD-Q8_K_XL/Qwen4-35B-A3B-UD-Q8_K_XL-00001-of-00002.gguf --mmproj /opt/models_active/qwen4-35b-a3b/mmproj-F16.gguf --spec-type draft-mtp --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-ling32-air-iq1s` (Ling-3.2-Air)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-half TIER=g4-half PROV=FLEX_START MODELS='bartowski/Ling-3.2-air-GGUF|Ling-3.2-air-IQ1_S.gguf mmproj-Ling-3.2-air-bf16.gguf|ling32-air-iq1s' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-ling32-air-iq1s bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/ling32-air-iq1s/Ling-3.2-air-IQ1_S.gguf --mmproj /opt/models_active/ling32-air-iq1s/mmproj-Ling-3.2-air-bf16.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 65536 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-qwen38-27b-dflash2` (Qwen3.8-27B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS=$'unsloth/Qwen3.8-27B-GGUF|*UD-Q4_K_XL.gguf mmproj-F16.gguf|qwen38-27b\nz-lab/Qwen3.8-27B-DFlash2-GGUF|*Q4_K_M.gguf|dflash2' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-qwen38-27b-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen38-27b/Qwen3.8-27B-UD-Q4_K_XL.gguf --mmproj /opt/models_active/qwen38-27b/mmproj-F16.gguf -md /opt/models_active/dflash2/Qwen3.8-27B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-inkling-q8` (Inkling-2-Mini)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS='unsloth/Inkling-2-Mini-GGUF|*UD-Q8_K_XL.gguf *dspark-Inkling-2-Mini-Q8_0.gguf mmproj-F16.gguf|inkling' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-inkling-q8 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/inkling/Inkling-2-Mini-UD-Q8_K_XL.gguf --mmproj /opt/models_active/inkling/mmproj-F16.gguf -md /opt/models_active/inkling/dspark-Inkling-2-Mini-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 3 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-qwen36-35b-a3b-q4kxl` (Qwen3.6-35B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-half TIER=g4-half PROV=FLEX_START MODELS='unsloth/Qwen3.6-35B-A3B-GGUF|Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf mmproj-BF16.gguf|qwen36-35b-a3b-q4kxl' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-qwen36-35b-a3b-q4kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen36-35b-a3b-q4kxl/Qwen3.6-35B-A3B-UD-Q4_K_XL.gguf --mmproj /opt/models_active/qwen36-35b-a3b-q4kxl/mmproj-BF16.gguf -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -c 131072 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-nanbeige43-3b-q4km-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q4_K_M.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-nanbeige43-3b-q4km-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q4_K_M.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-nanbeige43-3b-q6k-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q6_K.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-nanbeige43-3b-q6k-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q6_K.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-nanbeige43-3b-q80-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q8_0.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-nanbeige43-3b-q80-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q8_0.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-nemotron35-lightning-30b` (Nemotron-3.5-Lightning-30B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS='unsloth/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-GGUF|*UD-Q4_K_XL.gguf|nem-lightning' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-nemotron35-lightning-30b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nem-lightning/NVIDIA-Nemotron-3.5-Lightning-30B-A3B-UD-Q4_K_XL.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-gemma4-26b-a4b` (Gemma-4-26B-A4B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-gemma4-26b-a4b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/gemma4-26b/gemma-4-26B-A4B-it-qat-UD-Q4_K_XL.gguf --mmproj /opt/models_active/gemma4-26b/mmproj-F16.gguf -md /opt/models_active/gemma4-26b/mtp-gemma-4-26B-A4B-it.gguf --spec-type draft-mtp --spec-draft-n-max 4 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-minicpmo55-q4km-dspark` (MiniCPM-o 5.5)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START ENGINE_URL=https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz MODELS=$'openbmb/MiniCPM-o-5_5-gguf|MiniCPM-o-5_5-Q4_K_M.gguf|minicpmo55\nbartowski/MiniCPM-o-5_5-GGUF|mmproj-MiniCPM-o-5_5-f16.gguf|minicpmo55\nopenbmb/MiniCPM-o-5_5-VL-only-DSpark-gguf|dspark-MiniCPM-o-5_5-VL-only-Q8_0.gguf|minicpmo55/dspark' bash scripts/deploy-vm.sh

# 1b. Build the model-specific engine on the VM
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz -o /tmp/llama-b13877.tgz && sudo tar -xzf /tmp/llama-b13877.tgz -C /opt/llama --strip-components=1 && sudo chmod +x /opt/llama/llama-server

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-minicpmo55-q4km-dspark bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/minicpmo55/MiniCPM-o-5_5-Q4_K_M.gguf -ngl 99 -ub 256 -b 2048 --parallel 1 --jinja --fit-target 768 --mmproj /opt/models_active/minicpmo55/mmproj-MiniCPM-o-5_5-f16.gguf -md /opt/models_active/minicpmo55/dspark/dspark-MiniCPM-o-5_5-VL-only-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 3 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --host 0.0.0.0 --port 8080
```

### `g4-half-minicpmo55-q4km` (MiniCPM-o 5.5)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START ENGINE_URL=https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz MODELS=$'openbmb/MiniCPM-o-5_5-gguf|MiniCPM-o-5_5-Q4_K_M.gguf|minicpmo55\nbartowski/MiniCPM-o-5_5-GGUF|mmproj-MiniCPM-o-5_5-f16.gguf|minicpmo55' bash scripts/deploy-vm.sh

# 1b. Build the model-specific engine on the VM
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz -o /tmp/llama-b13877.tgz && sudo tar -xzf /tmp/llama-b13877.tgz -C /opt/llama --strip-components=1 && sudo chmod +x /opt/llama/llama-server

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-minicpmo55-q4km bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/minicpmo55/MiniCPM-o-5_5-Q4_K_M.gguf -ngl 99 -ub 256 -b 2048 --parallel 1 --jinja --fit-target 768 --mmproj /opt/models_active/minicpmo55/mmproj-MiniCPM-o-5_5-f16.gguf -fa on --cache-type-k q8_0 --cache-type-v q8_0 --host 0.0.0.0 --port 8080
```

### `g4-half-minicpmo55-q8` (MiniCPM-o 5.5)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START ENGINE_URL=https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz MODELS=$'openbmb/MiniCPM-o-5_5-gguf|MiniCPM-o-5_5-Q8_0.gguf|minicpmo55\nbartowski/MiniCPM-o-5_5-GGUF|mmproj-MiniCPM-o-5_5-f16.gguf|minicpmo55' bash scripts/deploy-vm.sh

# 1b. Build the model-specific engine on the VM
curl -fsSL https://github.com/ggml-org/llama.cpp/releases/download/b13877/llama-b13877-bin-ubuntu-cuda-12.8-x64.tar.gz -o /tmp/llama-b13877.tgz && sudo tar -xzf /tmp/llama-b13877.tgz -C /opt/llama --strip-components=1 && sudo chmod +x /opt/llama/llama-server

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-minicpmo55-q8 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/minicpmo55/MiniCPM-o-5_5-Q8_0.gguf -ngl 99 -ub 256 -b 2048 --parallel 1 --jinja --fit-target 768 --mmproj /opt/models_active/minicpmo55/mmproj-MiniCPM-o-5_5-f16.gguf -fa on --cache-type-k q8_0 --cache-type-v q8_0 --host 0.0.0.0 --port 8080
```

### `g4-half-nemotron35-bolt-74b-q3` (Nemotron-3.5-Bolt-74B-A9B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS='unsloth/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-GGUF|*UD-Q3_K_XL.gguf *dflash-NVIDIA-Nemotron-3.5-Bolt-74B-A9B-NVFP4.gguf mmproj-BF16.gguf|nem-bolt74' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-nemotron35-bolt-74b-q3 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nem-bolt74/NVIDIA-Nemotron-3.5-Bolt-74B-A9B-UD-Q3_K_XL.gguf --mmproj /opt/models_active/nem-bolt74/mmproj-BF16.gguf -md /opt/models_active/nem-bolt74/dflash-NVIDIA-Nemotron-3.5-Bolt-74B-A9B-NVFP4.gguf --spec-type draft-dflash --spec-draft-n-max 5 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-half-ternary-bonsai-25-27b-mtp` (Ternary-Bonsai-2.5-27B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-half TIER=g4-half PROV=FLEX_START MODELS='prism-ml/Ternary-Bonsai-2.5-27B-GGUF|Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf Ternary-Bonsai-2.5-27B-mmproj-BF16.gguf|ternary-bonsai-25-27b-mtp' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-half-ternary-bonsai-25-27b-mtp bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/ternary-bonsai-25-27b-mtp/Ternary-Bonsai-2.5-27B-Q2_0-mtp.gguf --mmproj /opt/models_active/ternary-bonsai-25-27b-mtp/Ternary-Bonsai-2.5-27B-mmproj-BF16.gguf --spec-type draft-mtp --spec-draft-n-max 3 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 -c 262144 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```
