# RTX PRO 6000 x1/4 24 GB (GCE `g4-standard-12`, MIG `1g.24gb`)

24 GB GDDR7 Blackwell, ~381 GB/s bandwidth, 12 vCPU, 45 GiB host RAM. $0.65/h DWS Flex-Start, $1.29/h on-demand, $0.50/h Spot.

Fractional G4 exposes an SR-IOV vGPU (`10de:2bb5`). `scripts/deploy-vm.sh` boots clean `ubuntu-2404-lts-amd64` on `hyperdisk-balanced` with `--scopes=cloud-platform`, installs `gs://gce-nvidia-vgpu-drivers/G4_VGPU/NVIDIA-Linux-x86_64-580.159.03-grid-gcp.run`, and registers `nvidia-cuda-runtime-cu12` and `nvidia-cublas-cu12` via `ldconfig`.

## Verified models

| Recipe ID | Model | Engine | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M out |
| --- | --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: |
| `g4-quarter-qwen38-27b-dflash2` | Qwen3.8-27B | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dflash2 n=7 | 175,360 | 1114 / 954 | 84.7 / 88.3 | $2.04 |
| `g4-quarter-inkling-q4` | Inkling-2-Mini | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dspark n=3 | 326,144 | 1555 / 1398 | 75.5 / 75.5 | $2.38 |
| `g4-quarter-gemma4-31b` | Gemma-4-31B-it-QAT | llama.cpp | 4.4 | Yes | UD-Q4_K_XL (17.3 GB) | draft-mtp n=4 | 101,376 | 936 / 600 | 59.8 / 62.3 | $2.88 |
| `g4-quarter-gemma4-26b-a4b` | Gemma-4-26B-A4B-it-QAT | llama.cpp | 4 | Yes | UD-Q4_K_XL (14.3 GB) | draft-mtp n=4 | 262,144 | 3112 / 2195 | 189.9 / 191.5 | $0.94 |
| `g4-quarter-lfm25-24b-a2b` | LFM2.5-24B-A2B | llama.cpp | - | No | UD-Q4_K_XL (14.9 GB) | none | 131,072 | 4264 / 3719 | 164.1 / 164.3 | $1.09 |

## Deploy commands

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

### `g4-quarter-lfm25-24b-a2b` (LFM2.5-24B-A2B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/LFM2.5-24B-A2B-GGUF|*UD-Q4_K_XL.gguf|lfm25' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-lfm25-24b-a2b bash scripts/serve.sh

# Direct llama-server command (runs on VM):
/opt/llama/llama-server -m /opt/models_active/lfm25/LFM2.5-24B-A2B-UD-Q4_K_XL.gguf -ngl 99 -fa on --cache-type-k q4_0 --cache-type-v q4_0 --fit-target 768 -ub 256 -b 2048 --jinja --host 0.0.0.0 --port 8080
```
