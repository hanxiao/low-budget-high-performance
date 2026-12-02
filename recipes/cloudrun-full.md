# Cloud Run RTX PRO 6000 x1 (96 GB VRAM + 80 GiB RAM, serverless)

96 GB GDDR7 Blackwell, 1,524 GB/s bandwidth, 20 vCPU, 80 GiB RAM. $3.19/h active, scales to zero.

Best for 27B–31B models at Q8 or bursty workloads under 50% duty cycle. For models over 60 GB (Flash-Next, GLM-5.3, DeepSeek-V4.1), prefer `g4-standard-48` Flex-Start ($2.25/h) to avoid GCS FUSE page-cache eviction.

## Verified models

| Recipe ID | Model | Quant | Speculation | Context | Prefill (short / long) | Decode on / off | $/M out (best) |
| --- | --- | --- | --- | ---: | --- | --- | ---: |
| `cr-full-flashnext-iq1s` | Qwen3.8-Flash-Next | UD-IQ1_S (66.4 GB) | draft-mtp n=5 | 65,536 | 2651 | 193.1 / 12.3 | $4.58 |
| `cr-full-qwen38-27b-q4` | Qwen3.8-27B | UD-Q4_K_XL (16.4 GB) | draft-mtp n=4 | 262,144 | 3005 / 3043 | 172.2 / 180.9 | $4.89 |
| `cr-full-inkling-q8` | Inkling-2-Mini | UD-Q8_K_XL (21.3 GB, lossless) | draft-dspark n=3 | 1,048,576 | 3500 / 3513 | 165.1 / 165.5 | $5.35 |
| `cr-full-qwen38-27b-q8` | Qwen3.8-27B | UD-Q8_K_XL (29.3 GB) | draft-mtp n=4 | 262,144 | 3554 / 3171 | 124.2 / 127.7 | $6.93 |

## Deploy commands

### `cr-full-flashnext-iq1s` (Qwen3.8-Flash-Next)

```bash
scripts/g beta run services replace cloudrun/services/full-flashnext-iq1s.yaml --region=us-central1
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
