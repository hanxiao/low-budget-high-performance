# RTX PRO 6000 x1/2 48 GB (GCE `g4-standard-24`, MIG `2g.48gb`)

48 GB GDDR7 Blackwell, 765 GB/s bandwidth, 24 vCPU, 90 GiB host RAM, 750 GiB Local Titanium SSD. $1.29/h DWS Flex-Start (non-preemptible up to 7 days), $2.59/h on-demand, $1.00/h Spot.

Boots clean `ubuntu-2404-lts-amd64` with `hyperdisk-balanced`, `--scopes=cloud-platform`, the official GCP GRID vGPU driver (`580.159.03`), and pip CUDA 12 runtime libraries. `scripts/deploy-vm.sh` automates this.

With 48 GB VRAM plus 90 GiB host RAM, `g4-standard-24` runs 125B Qwen3.8-Flash-Next (`UD-IQ1_S`, AA Index 28.0) with vision and MTP at 170.1 tok/s ($2.11/M Flex) by placing the 26.8 GB per-layer n-gram table in host RAM via `--override-tensor per_layer_token_embd.weight=CPU`.

## Verified models

| Recipe ID | Model | AA v5 | Vision | Quant | Speculation | Context | Prefill | Decode on / off | $/M Flex |
| --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: |
| `g4-half-flashnext-iq1s` | Qwen3.8-Flash-Next | 28.0 | Yes | UD-IQ1_S (66.4 GB) | draft-mtp n=5 | 262,144 | 2473 / 2278 | 140.1 / 170.1 | $2.11 |
| `g4-half-qwen38-27b-dflash2` | Qwen3.8-27B | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dflash2 n=7 | 262,144 | 2210 / 1967 | 141.5 / 161.5 | $2.23 |
| `g4-half-inkling-q8` | Inkling-2-Mini | 20.1 | Yes | UD-Q8_K_XL (21.3 GB, lossless) | draft-dspark n=3 | 1,048,576 | 3367 / 3017 | 124.6 / 124.6 | $2.88 |
| `g4-half-gemma4-26b-a4b` | Gemma-4-26B-A4B-it-QAT | 4.0 | Yes | UD-Q4_K_XL (14.3 GB) | draft-mtp n=4 | 262,144 | 7739 / 5356 | 301.1 / 304.3 | $1.18 |

## Deploy commands

### `g4-half-flashnext-iq1s` (Qwen3.8-Flash-Next)

```bash
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS='unsloth/Qwen3.8-Flash-Next-GGUF|UD-IQ1_S/* *mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf mmproj-F16.gguf|flashnext' bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-half-flashnext-iq1s bash scripts/serve.sh
```

### `g4-half-qwen38-27b-dflash2` (Qwen3.8-27B)

```bash
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS=$'unsloth/Qwen3.8-27B-GGUF|*UD-Q4_K_XL.gguf mmproj-F16.gguf|qwen38-27b\nz-lab/Qwen3.8-27B-DFlash2-GGUF|*Q4_K_M.gguf|dflash2' bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-half-qwen38-27b-dflash2 bash scripts/serve.sh
```

### `g4-half-inkling-q8` (Inkling-2-Mini)

```bash
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS='unsloth/Inkling-2-Mini-GGUF|*UD-Q8_K_XL.gguf *dspark-Inkling-2-Mini-Q8_0.gguf mmproj-F16.gguf|inkling' bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-half-inkling-q8 bash scripts/serve.sh
```

### `g4-half-gemma4-26b-a4b` (Gemma-4-26B-A4B-it-QAT)

```bash
NAME=lbhp-g4h TIER=g4-half PROV=FLEX_START MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-half-gemma4-26b-a4b bash scripts/serve.sh
```
