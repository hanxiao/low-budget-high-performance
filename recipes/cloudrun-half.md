# RTX PRO 6000 x1/2 48 GB (Cloud Run 0.5 GPU, serverless)

48 GB GDDR7 Blackwell, 765 GB/s bandwidth, 10 vCPU, 40 GiB RAM. $1.59/h active (lowest), billed per second, scales to zero.

Deploy with `scripts/g beta run services replace` because fractional Cloud Run GPUs require the BETA launch stage. Weights mount read-only from `gs://jinaai-dev-lbhp-weights`.

## Verified models

| Recipe ID | Model | Engine | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | Lowest $/M out |
| --- | --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: |
| `cr-half-qwen4-35b-a3b-q4kxl` | Qwen4-35B-A3B | llama.cpp | 25 | Yes | UD-Q4_K_XL (24.7 GB + 11.5 GB Engram RAM) | draft-mtp n=2 | 1,000,192 | 5354 / 4998 | 182.4 / 189.3 | $2.34 |
| `cr-half-qwen38-27b-dflash2` | Qwen3.8-27B | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dflash2 n=7 | 262,144 | 2091 / 1841 | 141.3 / 161.2 | $2.75 |
| `cr-half-inkling-q4` | Inkling-2-Mini | llama.cpp | 20.1 | Yes | UD-Q4_K_XL (16.4 GB) | draft-dspark n=3 | 1,048,576 | 2632 / 2536 | 135.1 / 135.0 | $3.28 |
| `cr-half-inkling-q8` | Inkling-2-Mini | llama.cpp | 20.1 | Yes | UD-Q8_K_XL (21.3 GB, lossless) | draft-dspark n=3 | 1,048,576 | 2341 / 2253 | 124.5 / 124.4 | $3.55 |
| `cr-half-qwen38-27b-q8` | Qwen3.8-27B | llama.cpp | 20.1 | Yes | UD-Q8_K_XL (29.3 GB) | draft-mtp n=4 | 262,144 | 2123 / 1841 | 70.7 / 75.2 | $5.88 |
| `cr-half-gemma4-31b` | Gemma-4-31B-it-QAT | llama.cpp | 4.4 | Yes | UD-Q4_K_XL (17.3 GB) | draft-mtp n=4 | 262,144 | 1856 / 1241 | 106.7 / 115.2 | $3.84 |
| `cr-half-gemma4-26b-a4b` | Gemma-4-26B-A4B-it-QAT | llama.cpp | 4 | Yes | UD-Q4_K_XL (14.3 GB) | draft-mtp n=4 | 262,144 | 5544 / 4169 | 294.4 / 300.5 | $1.47 |

## Deploy commands

### `cr-half-qwen4-35b-a3b-q4kxl` (Qwen4-35B-A3B)

```bash
scripts/g beta run services replace cloudrun/services/half-qwen4-35b-a3b.yaml --region=us-central1
```

### `cr-half-qwen38-27b-dflash2` (Qwen3.8-27B)

```bash
scripts/g beta run services replace cloudrun/services/half-qwen38-27b-dflash2.yaml --region=us-central1
```

### `cr-half-inkling-q4` (Inkling-2-Mini)

```bash
scripts/g beta run services replace cloudrun/services/half-inkling-q4.yaml --region=us-central1
```

### `cr-half-inkling-q8` (Inkling-2-Mini)

```bash
scripts/g beta run services replace cloudrun/services/half-inkling-q8.yaml --region=us-central1
```

### `cr-half-qwen38-27b-q8` (Qwen3.8-27B)

```bash
scripts/g beta run services replace cloudrun/services/half-qwen38-27b-q8.yaml --region=us-central1
```

### `cr-half-gemma4-31b` (Gemma-4-31B-it-QAT)

```bash
scripts/g beta run services replace cloudrun/services/half-gemma4-31b.yaml --region=us-central1
```

### `cr-half-gemma4-26b-a4b` (Gemma-4-26B-A4B-it-QAT)

```bash
scripts/g beta run services replace cloudrun/services/half-gemma4-26b.yaml --region=us-central1
```
