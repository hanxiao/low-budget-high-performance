# RTX PRO 6000 x1 96 GB (Cloud Run 1 GPU, serverless)

96 GB GDDR7 Blackwell, 1,524 GB/s bandwidth, 20 vCPU, 80 GiB RAM. $3.19/h active (lowest), scales to zero.

Includes both `llama.cpp` single-slot GGUF YAMLs and 8-slot SGLang v0.5.22 ModelOpt NVFP4/FP8 production deployments.

## Verified models

| Recipe ID | Model | Engine | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | Lowest $/M out |
| --- | --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: |
| `cr-full-flashnext-iq1s` | Qwen3.8-Flash-Next | llama.cpp | 28 | Yes | UD-IQ1_S (66.4 GB) | draft-mtp n=5 | 65,536 | 2651 | 193.1 / 12.3 | $4.58 |
| `cr-full-qwen4-35b-a3b-q4kxl` | Qwen4-35B-A3B | llama.cpp | 25 | Yes | UD-Q4_K_XL (24.7 GB + 11.5 GB Engram RAM) | draft-mtp n=2 | 1,048,576 | 8353 / 7951 | 236.2 / 257.1 | $3.44 |
| `cr-full-qwen38-27b-sglang-nvfp4` | Qwen3.8-27B | SGLang | 20.1 | Yes | NVFP4/FP8 (20.2 GB, ModelOpt) | DFlash2 n=8 (FP8) | 262,144 | 12003 / 11223 | 220.0 / 235.4 | $3.76 |
| `cr-full-qwen38-27b-q4` | Qwen3.8-27B | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-mtp n=4 | 262,144 | 3005 / 3043 | 172.2 / 180.9 | $4.89 |
| `cr-full-inkling-q8` | Inkling-2-Mini | llama.cpp | 20.1 | Yes | UD-Q8_K_XL (21.3 GB, lossless) | draft-dspark n=3 | 1,048,576 | 3500 / 3513 | 165.1 / 165.5 | $5.35 |
| `cr-full-qwen38-27b-q8` | Qwen3.8-27B | llama.cpp | 20.1 | Yes | UD-Q8_K_XL (29.3 GB) | draft-mtp n=4 | 262,144 | 3554 / 3171 | 124.2 / 127.7 | $6.93 |
| `cr-full-nanbeige43-33b-sglang-nvfp4` | Nanbeige4.3-33B | SGLang | 20 | No | NVFP4/FP8 (22.2 GB, ModelOpt) | n-gram n=8 | 262,144 | 4779 / 3884 | 70.7 / 78.9 | $11.22 |

## Deploy commands

### `cr-full-flashnext-iq1s` (Qwen3.8-Flash-Next)

```bash
scripts/g beta run services replace cloudrun/services/full-flashnext-iq1s.yaml --region=us-central1
```

### `cr-full-qwen4-35b-a3b-q4kxl` (Qwen4-35B-A3B)

```bash
scripts/g beta run services replace cloudrun/services/full-qwen4-35b-a3b.yaml --region=us-central1
```

### `cr-full-qwen38-27b-sglang-nvfp4` (Qwen3.8-27B)

```bash
git clone https://github.com/hanxiao/Qwen3.8-27B-abliterated-AWQ-SGLang-DFlash2-RTX-PRO-6000 && cd Qwen3.8-27B-abliterated-AWQ-SGLang-DFlash2-RTX-PRO-6000 && bash docker/build.sh && gcloud run services replace cloudrun/service.yaml
```

### `cr-full-qwen38-27b-q4` (Qwen3.8-27B)

```bash
scripts/g beta run services replace cloudrun/services/full-qwen38-27b-dflash2.yaml --region=us-central1
```

### `cr-full-inkling-q8` (Inkling-2-Mini)

```bash
scripts/g beta run services replace cloudrun/services/full-inkling-q8.yaml --region=us-central1
```

### `cr-full-qwen38-27b-q8` (Qwen3.8-27B)

```bash
scripts/g beta run services replace cloudrun/services/full-qwen38-27b-q8.yaml --region=us-central1
```

### `cr-full-nanbeige43-33b-sglang-nvfp4` (Nanbeige4.3-33B)

```bash
git clone https://github.com/hanxiao/Nanbeige4.3-33B-NVFP4-SGLang-RTX-PRO-6000 && cd Nanbeige4.3-33B-NVFP4-SGLang-RTX-PRO-6000 && bash docker/build.sh && gcloud run services replace cloudrun/service.yaml
```
