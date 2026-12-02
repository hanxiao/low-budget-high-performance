# GCE G4 1/4 RTX PRO 6000 (`g4-standard-12`, 24 GB MIG `1g.24gb`)

24 GB GDDR7 Blackwell (MIG 1g.24gb), 12 vCPU, 45 GiB RAM. $0.65/h DWS Flex-Start (non-preemptible up to 7 days), $1.29/h on-demand, $0.50/h Spot.

Best value 24 GB card on GCP: Flex-Start is 24% cheaper than L4 on-demand while delivering 1.5x to 2.0x the speed (Gemma-4-26B-A4B hits 191.5 tok/s at $0.94/M output tokens).

Driver requirement: fractional G4 exposes an SR-IOV vGPU (`10de:2bb5`). Standard CUDA DLVM images fail. Boot clean `ubuntu-2404-lts-amd64` with `hyperdisk-balanced` and `--scopes=cloud-platform`, install `gs://gce-nvidia-vgpu-drivers/G4_VGPU/NVIDIA-Linux-x86_64-580.159.03-grid-gcp.run`, then install `nvidia-cuda-runtime-cu12 nvidia-cublas-cu12` and register them with `ldconfig`. `scripts/deploy-vm.sh` automates all of this.

## Verified models

| Recipe ID | Model | Quant | Speculation | Context | Prefill (short / long) | Decode on / off | $/M out (best) |
| --- | --- | --- | --- | ---: | --- | --- | ---: |
| `g4-quarter-gemma4-26b-a4b` | Gemma-4-26B-A4B-it-QAT | UD-Q4_K_XL (14.3 GB) | draft-mtp n=4 | 262,144 | 3112 / 2195 | 189.9 / 191.5 | $0.94 |
| `g4-quarter-lfm25-24b-a2b` | LFM2.5-24B-A2B | UD-Q4_K_XL (14.9 GB) | none | 131,072 | 4264 / 3719 | 164.1 / 164.3 | $1.09 |
| `g4-quarter-qwen38-27b-dflash2` | Qwen3.8-27B | UD-Q4_K_XL (16.4 GB) | draft-dflash2 n=7 | 175,360 | 1114 / 954 | 84.7 / 88.3 | $2.04 |
| `g4-quarter-inkling-q4` | Inkling-2-Mini | UD-Q4_K_XL (16.4 GB) | draft-dspark n=3 | 326,144 | 1555 / 1398 | 75.5 / 75.5 | $2.38 |
| `g4-quarter-gemma4-31b` | Gemma-4-31B-it-QAT | UD-Q4_K_XL (17.3 GB) | draft-mtp n=4 | 101,376 | 936 / 600 | 59.8 / 62.3 | $2.88 |

## Deploy commands

### `g4-quarter-gemma4-26b-a4b` (Gemma-4-26B-A4B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-gemma4-26b-a4b bash scripts/serve.sh
```

### `g4-quarter-lfm25-24b-a2b` (LFM2.5-24B-A2B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/LFM2.5-24B-A2B-GGUF|*UD-Q4_K_XL.gguf|lfm25' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-lfm25-24b-a2b bash scripts/serve.sh
```

### `g4-quarter-qwen38-27b-dflash2` (Qwen3.8-27B)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS=$'unsloth/Qwen3.8-27B-GGUF|*UD-Q4_K_XL.gguf mmproj-F16.gguf|qwen38-27b
z-lab/Qwen3.8-27B-DFlash2-GGUF|*Q4_K_M.gguf|dflash2' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-qwen38-27b-dflash2 bash scripts/serve.sh
```

### `g4-quarter-inkling-q4` (Inkling-2-Mini)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/Inkling-2-Mini-GGUF|*UD-Q4_K_XL.gguf *dspark-Inkling-2-Mini-Q8_0.gguf mmproj-F16.gguf|inkling' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-inkling-q4 bash scripts/serve.sh
```

### `g4-quarter-gemma4-31b` (Gemma-4-31B-it-QAT)

```bash
# 1. Provision VM and download weights
NAME=lbhp-g4q TIER=g4-quarter PROV=FLEX_START MODELS='unsloth/gemma-4-31B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-31B-it.gguf mmproj-F16.gguf|gemma4-31b' bash scripts/deploy-vm.sh

# 2. Start OpenAI-compatible server on port 8080
HOST=<vm-ip> RECIPE=g4-quarter-gemma4-31b bash scripts/serve.sh
```
