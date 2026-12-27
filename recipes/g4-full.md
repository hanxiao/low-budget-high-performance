# RTX PRO 6000 x1 96 GB (GCE `g4-standard-48`)

96 GB GDDR7 Blackwell, 1,524 GB/s bandwidth, 48 vCPU, 180 GiB host RAM, 4 x 375 GiB Local Titanium NVMe RAID0 ($0/h extra). $2.47/h DWS Flex-Start, $4.50/h on-demand, $1.78/h Spot (lowest).

Boots `common-cu129-ubuntu-2404-nvidia-580` on `hyperdisk-balanced` with 0 or 4 local NVMe SSDs. Serves 560B Ling-3.3-flash (AA 41.0, 55.5 tok/s), 763B DeepSeek-V4.1-Flash-1214 (AA 38.0, 82.2 tok/s), 594B Inkling-2-Small (AA 31.0), MiniMax-M3.1-Flash (AA 29.0), and 320B GLM-5.3-Flash (AA 28.0, 129.1 tok/s) on one GPU.

## Verified models

| Recipe ID | Model | Engine | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | Lowest $/M out |
| --- | --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: |
| `g4-full-ling33-flash-iq1m` | Ling-3.3-flash | llama.cpp | 41 | Yes | IQ1_M (139.1 GB) | draft-dspark n=5 (Q4_K_M) | 131,072 | 220 / 239 | 38.6 / 55.5 | $8.93 |
| `g4-full-ling33-flash-iq2s` | Ling-3.3-flash | llama.cpp | 41 | Yes | IQ2_S (171.0 GB) | draft-dspark n=5 (Q4_K_M) | 131,072 | 275 / 298 | 35.9 / 41.4 | $11.98 |
| `g4-full-ds41-1214` | DeepSeek-V4.1-Flash-1214 | llama.cpp | 38 | Yes | UD-IQ1_S (233 GB, 122 GB active + NVMe Engram) | draft-dspark n=2 (Q8_0) | 131,072 | 833 / 890 | 73.4 / 82.2 | $6.03 |
| `g4-full-muse15-q4kxl-dflash2` | Muse-Glimmer-1.5-30B | llama.cpp | 34 | No | UD-Q4_K_XL (15.7 GB) | draft-dflash2 n=15 | 1,048,576 | 4367 / 4113 | 248.2 / 248.7 | $1.99 |
| `g4-full-muse15-q8-dflash2` | Muse-Glimmer-1.5-30B | llama.cpp | 34 | No | Q8_0 (29.6 GB) | draft-dflash2 n=15 | 1,048,576 | 4553 / 4286 | 163.9 / 164.1 | $3.02 |
| `g4-full-ds41-flash` | DeepSeek-V4.1-Flash-1017 | llama.cpp | 32 | Yes | UD-IQ1_S (233 GB, 122 GB active + NVMe Engram) | draft-dspark n=2 (Q8_0) | 131,072 | 679 / 691 | 67.7 / 76.0 | $6.52 |
| `g4-full-inkling2-small` | Inkling-2-Small | llama.cpp | 31 | Yes | UD-IQ1_S (171.7 GB) | none | 131,072 | 315 / 328 | 35.5 / 35.3 | $13.97 |
| `g4-full-ling31-flash-1019` | Ling-3.1-Flash-1019 | llama.cpp | 30 | No | IQ1_S (131.0 GB) | none | 131,072 | 623 / 621 | 52.9 / 52.9 | $9.37 |
| `g4-full-minimax-m31-flash` | MiniMax-M3.1-Flash | llama.cpp | 29 | Yes | UD-IQ1_M (129.4 GB) | draft-dspark n=2 (Q8_0) | 131,072 | 336 / 308 | 35.5 / 35.5 | $13.97 |
| `g4-full-flashnext-iq1s` | Qwen3.8-Flash-Next | llama.cpp | 28 | Yes | UD-IQ1_S (66.4 GB) | draft-mtp n=5 | 262,144 | 4171 / 3946 | 226.5 / 237.9 | $2.08 |
| `g4-full-glm53-flash` | GLM-5.3-Flash | llama.cpp | 28 | Yes | UD-IQ1_S (93.1 GB) | draft-mtp n=2 (built-in) | 382,720 | 1925 / 1568 | 129.1 / 124.0 | $3.84 |
| `g4-full-mimo-v26-flash-nvfp4` | MiMo-V2.6-Flash-MOPD | llama.cpp | 27 | Yes | NVFP4 exact + GPU expert cache | draft-dflash (Q8_0) | 524,288 | 5300 / 4500 | 77.0 / 77.0 | $6.44 |
| `g4-full-qwen4-35b-a3b-q4kxl` | Qwen4-35B-A3B | llama.cpp | 25 | Yes | UD-Q4_K_XL (24.7 GB + 11.5 GB Engram CPU) | draft-mtp n=2 | 1,048,576 | 8056 / 7905 | 236.9 / 257.8 | $1.92 |
| `g4-full-qwen4-35b-a3b-q8kxl` | Qwen4-35B-A3B | llama.cpp | 25 | Yes | UD-Q8_K_XL (40.5 GB + 21.8 GB Engram CPU) | draft-mtp n=2 | 1,048,576 | 8100 / 7682 | 214.0 / 211.7 | $2.32 |
| `g4-full-qwen38-27b-dflash2` | Qwen3.8-27B | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dflash2 n=7 | 262,144 | 3938 / 3602 | 212.0 / 244.8 | $2.03 |
| `g4-full-nanbeige43-33b` | Nanbeige4.3-33B | llama.cpp | 20 | No | Q4_K_M (20.8 GB) | none | 524,288 | 3665 / 2416 | 60.4 / 60.4 | $8.21 |
| `g4-full-nanbeige43-3b-q4km-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q4_K_M (2.6 GB) | draft-dflash2 n=7 | 524,288 | 10214 / 4632 | 399.1 / 497.8 | $1.00 |
| `g4-full-nanbeige43-3b-q6k-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q6_K (3.5 GB) | draft-dflash2 n=7 | 524,288 | 9223 / 4412 | 383.7 / 410.2 | $1.21 |
| `g4-full-nanbeige43-3b-q80-dflash2` | Nanbeige4.3-3B | llama.cpp | 15 | No | Q8_0 (4.1 GB, lossless) | draft-dflash2 n=7 | 524,288 | 10589 / 4702 | 336.2 / 391.6 | $1.27 |
| `g4-full-nemotron35-super-120b` | Nemotron-3.5-Super-VL-120B | llama.cpp | 13.6 | Yes | NVFP4 (77.7 GB) | draft-lilicorr n=3 | 1,048,576 | 3966 / 4231 | 146.1 / 167.7 | $2.96 |
| `g4-full-gemma4-31b-qat` | Gemma-4-31B-it-QAT | llama.cpp | 4.4 | Yes | UD-Q4_K_XL (17.3 GB) | draft-mtp n=4 | 262,144 | 3750 / 2580 | 181.4 / 190.2 | $2.61 |
| `g4-full-gemma4-26b-a4b` | Gemma-4-26B-A4B-it-QAT | llama.cpp | 4 | Yes | UD-Q4_K_XL (14.3 GB) | draft-mtp n=4 | 262,144 | 12671 / 10386 | 433.1 / 476.5 | $1.04 |
| `g4-full-ornith15-122b` | Ornith-1.5-122B | llama.cpp | - | Yes | UD-Q4_K_XL (79.7 GB) | none | 262,144 | 4830 / 4504 | 111.6 / 111.6 | $4.44 |

## Deploy commands

### `g4-full-ling33-flash-iq1m` (Ling-3.3-flash)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='Xylolabs/Ling-3.3-flash-GGUF|Ling-3.3-flash-IQ1_M-*.gguf mmproj-Ling-3.3-flash-F16.gguf dspark-Ling-3.3-flash-Q4_K_M.gguf|ling33' bash scripts/deploy-vm.sh

# 1b. Build the model-specific engine on the VM
export PATH=/usr/local/cuda/bin:$PATH && sudo apt-get install -y -qq build-essential cmake ninja-build && git clone --branch ling-3.3 --depth 1 https://github.com/XylolabsInc/llama.cpp /opt/llama-ling33-src && cmake -S /opt/llama-ling33-src -B /opt/llama-ling33-src/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON && cmake --build /opt/llama-ling33-src/build --target llama-server --parallel $(nproc)

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-ling33-flash-iq1m bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama-ling33-src/build/bin/llama-server -m /opt/models_active/ling33/Ling-3.3-flash-IQ1_M-00001-of-00004.gguf --mmproj /opt/models_active/ling33/mmproj-Ling-3.3-flash-F16.gguf -md /opt/models_active/ling33/dspark-Ling-3.3-flash-Q4_K_M.gguf --spec-type draft-dspark --spec-draft-n-max 5 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 131072 -ub 512 -b 2048 --n-cpu-moe 34 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-ling33-flash-iq2s` (Ling-3.3-flash)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='Xylolabs/Ling-3.3-flash-GGUF|Ling-3.3-flash-IQ2_S-*.gguf mmproj-Ling-3.3-flash-F16.gguf dspark-Ling-3.3-flash-Q4_K_M.gguf|ling33-iq2s' bash scripts/deploy-vm.sh

# 1b. Build the model-specific engine on the VM
export PATH=/usr/local/cuda/bin:$PATH && sudo apt-get install -y -qq build-essential cmake ninja-build && git clone --branch ling-3.3 --depth 1 https://github.com/XylolabsInc/llama.cpp /opt/llama-ling33-src && cmake -S /opt/llama-ling33-src -B /opt/llama-ling33-src/build -G Ninja -DCMAKE_BUILD_TYPE=Release -DGGML_CUDA=ON && cmake --build /opt/llama-ling33-src/build --target llama-server --parallel $(nproc)

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-ling33-flash-iq2s bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama-ling33-src/build/bin/llama-server -m /opt/models_active/ling33-iq2s/Ling-3.3-flash-IQ2_S-00001-of-00004.gguf --mmproj /opt/models_active/ling33/mmproj-Ling-3.3-flash-F16.gguf -md /opt/models_active/ling33/dspark-Ling-3.3-flash-Q4_K_M.gguf --spec-type draft-dspark --spec-draft-n-max 5 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 131072 -ub 512 -b 2048 --n-cpu-moe 44 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-ds41-1214` (DeepSeek-V4.1-Flash-1214)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/DeepSeek-V4.1-Flash-1214-GGUF|UD-IQ1_S/* *dspark-DeepSeek-V4.1-Flash-1214-Q8_0.gguf|ds41-1214' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-ds41-1214 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/ds41-1214/UD-IQ1_S/DeepSeek-V4.1-Flash-1214-UD-IQ1_S-00001-of-00005.gguf -md /opt/models_active/ds41-1214/dspark-DeepSeek-V4.1-Flash-1214-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 131072 -ub 512 -b 2048 --load-mode mmap --lazy-mode on --override-tensor per_layer_token_embd.weight=CPU --n-cpu-moe 12 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-muse15-q4kxl-dflash2` (Muse-Glimmer-1.5-30B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-full TIER=g4-full PROV=FLEX_START MODELS='unsloth/Muse-Glimmer-1.5-30B-GGUF|Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf|muse15-q4' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-muse15-q4kxl-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/muse15-q4/Muse-Glimmer-1.5-30B-UD-Q4_K_XL.gguf -md /opt/models_active/muse15-q4/dflash-Muse-Glimmer-1.5-30B-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 15 -ngl 99 --fit-target 768 -ub 512 -b 2048 --parallel 1 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-muse15-q8-dflash2` (Muse-Glimmer-1.5-30B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4-full TIER=g4-full PROV=FLEX_START MODELS='unsloth/Muse-Glimmer-1.5-30B-GGUF|Muse-Glimmer-1.5-30B-Q8_0.gguf dflash/dflash-Muse-Glimmer-1.5-30B-Q8_0.gguf|muse15-q8' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-muse15-q8-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/muse15-q8/Muse-Glimmer-1.5-30B-Q8_0.gguf -md /opt/models_active/muse15-q8/dflash/dflash-Muse-Glimmer-1.5-30B-Q8_0.gguf --spec-type draft-dflash2 --spec-draft-n-max 15 -ngl 99 --fit-target 768 -ub 512 -b 2048 --parallel 1 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-ds41-flash` (DeepSeek-V4.1-Flash-1017)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/DeepSeek-V4.1-Flash-1017-GGUF|UD-IQ1_S/* *dspark-DeepSeek-V4.1-Flash-1017-Q8_0.gguf|ds41-flash' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-ds41-flash bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/ds41-flash/UD-IQ1_S/DeepSeek-V4.1-Flash-1017-UD-IQ1_S-00001-of-00005.gguf -md /opt/models_active/ds41-flash/dspark-DeepSeek-V4.1-Flash-1017-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 131072 -ub 512 -b 2048 --load-mode mmap --lazy-mode on --override-tensor per_layer_token_embd.weight=CPU --n-cpu-moe 12 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-inkling2-small` (Inkling-2-Small)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/Inkling-2-Small-GGUF|UD-IQ1_S/* mmproj-F16.gguf|inkling2-small' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-inkling2-small bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/inkling2-small/UD-IQ1_S/Inkling-2-Small-UD-IQ1_S-00001-of-00005.gguf --mmproj /opt/models_active/inkling2-small/mmproj-F16.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 131072 -ub 512 -b 2048 --n-cpu-moe 24 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-ling31-flash-1019` (Ling-3.1-Flash-1019)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='bartowski/Ling-3.1-flash-1019-GGUF|Ling-3.1-flash-1019-IQ1_S/*|ling31' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-ling31-flash-1019 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/ling31/Ling-3.1-flash-1019-IQ1_S/Ling-3.1-flash-1019-IQ1_S-00001-of-00004.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 131072 -ub 512 -b 2048 --n-cpu-moe 20 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-minimax-m31-flash` (MiniMax-M3.1-Flash)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/MiniMax-M3.1-Flash-GGUF|UD-IQ1_M/* *dspark-MiniMax-M3.1-Flash-Q8_0.gguf mmproj-BF16.gguf|minimax-m31-flash' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-minimax-m31-flash bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/minimax-m31-flash/UD-IQ1_M/MiniMax-M3.1-Flash-UD-IQ1_M-00001-of-00004.gguf --mmproj /opt/models_active/minimax-m31-flash/mmproj-BF16.gguf -md /opt/models_active/minimax-m31-flash/dspark-MiniMax-M3.1-Flash-Q8_0.gguf --spec-type draft-dspark --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 -c 131072 -ub 512 -b 2048 --n-cpu-moe 28 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-flashnext-iq1s` (Qwen3.8-Flash-Next)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/Qwen3.8-Flash-Next-GGUF|UD-IQ1_S/* *mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf|flashnext' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-flashnext-iq1s bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/flashnext/UD-IQ1_S/Qwen3.8-Flash-Next-UD-IQ1_S-00001-of-00003.gguf -md /opt/models_active/flashnext/MTP/mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf --spec-type draft-mtp --spec-draft-n-max 5 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-glm53-flash` (GLM-5.3-Flash)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/GLM-5.3-Flash-GGUF|UD-IQ1_S/*|glm53-flash' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-glm53-flash bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/glm53-flash/UD-IQ1_S/GLM-5.3-Flash-UD-IQ1_S-00001-of-00003.gguf --spec-type draft-mtp --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-mimo-v26-flash-nvfp4` (MiMo-V2.6-Flash-MOPD)

```bash
# 1. Provision VM and download weights
git clone https://github.com/SSHdotCodes/mimo-v2.6-flash-pro6000 && cd mimo-v2.6-flash-pro6000 && scripts/build.sh && python3 scripts/download.py && python3 scripts/run.py start

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-mimo-v26-flash-nvfp4 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
https://github.com/SSHdotCodes/mimo-v2.6-flash-pro6000
```

### `g4-full-qwen4-35b-a3b-q4kxl` (Qwen4-35B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/Qwen4-35B-A3B-GGUF|UD-Q4_K_XL/* mmproj-F16.gguf|qwen4-35b-a3b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-qwen4-35b-a3b-q4kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen4-35b-a3b/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf --mmproj /opt/models_active/qwen4-35b-a3b/mmproj-F16.gguf --spec-type draft-mtp --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --fit-target 1024 -ub 512 -b 2048 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-qwen4-35b-a3b-q8kxl` (Qwen4-35B-A3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/Qwen4-35B-A3B-GGUF|UD-Q8_K_XL/* mmproj-F16.gguf|qwen4-35b-a3b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-qwen4-35b-a3b-q8kxl bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen4-35b-a3b/UD-Q8_K_XL/Qwen4-35B-A3B-UD-Q8_K_XL-00001-of-00002.gguf --mmproj /opt/models_active/qwen4-35b-a3b/mmproj-F16.gguf --spec-type draft-mtp --spec-draft-n-max 2 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --fit-target 1024 -ub 512 -b 2048 --load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-qwen38-27b-dflash2` (Qwen3.8-27B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS=$'unsloth/Qwen3.8-27B-GGUF|*UD-Q4_K_XL.gguf mmproj-F16.gguf|qwen38-27b
z-lab/Qwen3.8-27B-DFlash2-GGUF|*Q4_K_M.gguf|dflash2' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-qwen38-27b-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/qwen38-27b/Qwen3.8-27B-UD-Q4_K_XL.gguf --mmproj /opt/models_active/qwen38-27b/mmproj-F16.gguf -md /opt/models_active/dflash2/Qwen3.8-27B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-nanbeige43-33b` (Nanbeige4.3-33B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='bartowski/Nanbeige_Nanbeige4.3-33B-GGUF|*Q4_K_M.gguf|nanbeige43' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-nanbeige43-33b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43/Nanbeige_Nanbeige4.3-33B-Q4_K_M.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-nanbeige43-3b-q4km-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4f TIER=g4-full PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q4_K_M.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-nanbeige43-3b-q4km-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q4_K_M.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-nanbeige43-3b-q6k-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4f TIER=g4-full PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q6_K.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-nanbeige43-3b-q6k-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q6_K.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-nanbeige43-3b-q80-dflash2` (Nanbeige4.3-3B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4f TIER=g4-full PROV=FLEX_START MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q8_0.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-nanbeige43-3b-q80-dflash2 bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nanbeige43-3b/Nanbeige4.3-3B-Q8_0.gguf -md /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf --spec-type draft-dflash2 --spec-draft-n-max 7 -ngl 99 -fa on --cache-type-k q8_0 --cache-type-v q8_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-nemotron35-super-120b` (Nemotron-3.5-Super-VL-120B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-GGUF|NVFP4/* LiLiCorr/*|nemotron-super' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-nemotron35-super-120b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/nemotron-super/NVFP4/NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4-00001-of-00003.gguf -md /opt/models_active/nemotron-super/LiLiCorr/lilicorr-NVIDIA-Nemotron-3.5-Super-VL-120B-A12B-NVFP4.gguf --spec-type draft-lilicorr --spec-draft-n-max 3 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-gemma4-31b-qat` (Gemma-4-31B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/gemma-4-31B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-31B-it.gguf mmproj-F16.gguf|gemma4-31b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-gemma4-31b-qat bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/gemma4-31b/gemma-4-31B-it-qat-UD-Q4_K_XL.gguf --mmproj /opt/models_active/gemma4-31b/mmproj-F16.gguf -md /opt/models_active/gemma4-31b/mtp-gemma-4-31B-it.gguf --spec-type draft-mtp --spec-draft-n-max 4 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-gemma4-26b-a4b` (Gemma-4-26B-A4B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-gemma4-26b-a4b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/gemma4-26b/gemma-4-26B-A4B-it-qat-UD-Q4_K_XL.gguf --mmproj /opt/models_active/gemma4-26b/mmproj-F16.gguf -md /opt/models_active/gemma4-26b/mtp-gemma-4-26B-A4B-it.gguf --spec-type draft-mtp --spec-draft-n-max 4 -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```

### `g4-full-ornith15-122b` (Ornith-1.5-122B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4 TIER=g4-full PROV=FLEX_START MODELS='unsloth/Ornith-1.5-122B-GGUF|UD-Q4_K_XL/*|ornith122b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-full-ornith15-122b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/ornith122b/UD-Q4_K_XL/Ornith-1.5-122B-UD-Q4_K_XL-00001-of-00002.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 1024 -ub 512 -b 2048 --jinja --host 0.0.0.0 --port 8080
```
