<p align="center">
  <img src="assets/social-banner.png" alt="min_cost(max_perf(model)) — GCP Low-Budget High-Performance Serving Benchmark" width="100%" />
</p>

# Low-budget, high-performance LLM serving on GCP

Measured throughput, context ceilings, and exact deployment recipes for the cheapest NVIDIA GPUs on Google Cloud in December 2026: **T4 16 GB**, **L4 24 GB**, **GCE G4 1/4 RTX PRO 6000 24 GB**, **Cloud Run RTX PRO 6000 ×0.5**, **GCE G4 1× RTX PRO 6000 96 GB**, **Cloud Run RTX PRO 6000 ×1**, and **A100 40 GB**, across **14 latest 2026 open models (12B to 763B)**.

Every number in this repository comes from live runs recorded in `results/` (79 raw JSONs and server logs) and indexed for automated agents in [`catalog.json`](catalog.json).

| | |
| --- | --- |
| Objective | `min_cost(max_perf(model))` — lowest $/M output tokens for each capability tier |
| Measured | 2026-12-01 and 2026-12-02, `us-central1` pricing basis |
| Engine | Unsloth `llama.cpp` build `b12858-mix-86f7dbf` (CUDA 12 portable) |
| Speculation | `draft-dflash2`, `draft-dflash`, `draft-mtp`, `draft-dspark`, `draft-lilicorr` |
| Agent index | [`catalog.json`](catalog.json) (40 verified recipes, validated by `python3 bench/summarize.py --validate`) |

## Agent quick-pick matrix

Pick the row that matches your budget or model requirement, then run its exact command. Full per-machine playbooks live in [`recipes/`](recipes/).

| Need | Winner (machine + model) | $/h | Context | Decode on / off | $/M out | Exact launch |
| --- | --- | ---: | ---: | --- | ---: | --- |
| Cheapest $/M tokens overall | **G4 1/4 RTX6K** (`g4-standard-12` Flex) + **Gemma-4-26B-A4B QAT** + MTP | $0.65 | 262,144 | 189.9 / 191.5 | **$0.94** | [`recipes/g4-quarter.md`](recipes/g4-quarter.md) |
| Fastest sub-$1.50/M model | **G4 1× RTX6K** (`g4-standard-48` Flex) + **Gemma-4-26B-A4B QAT** + MTP | $2.25 | 262,144 | 433.1 / 476.5 | **$1.31** | [`recipes/g4-full.md`](recipes/g4-full.md) |
| Best serverless (scale to zero) | **Cloud Run RTX6K ×0.5** + **Gemma-4-26B-A4B QAT** + MTP | $1.59 | 262,144 | 294.4 / 300.5 | **$1.47** | `scripts/g beta run services replace cloudrun/services/half-gemma4-26b.yaml --region=us-central1` |
| Cheapest always-on VM ($0.54/h) | **T4 16 GB** (`n1-standard-4`) + **Gemma-4-26B-A4B QAT** / **LFM2.5-24B** | $0.54 | 95k / 131k | 83.8 / 83.4 | **$1.79** | [`recipes/t4.md`](recipes/t4.md) |
| Best 27B dense coding (VM) | **G4 1/4 RTX6K** Flex + **Qwen3.8-27B Q4** + **DFlash2** | $0.65 | 175,360 | 84.7 / 88.3 | **$2.04** | [`recipes/g4-quarter.md`](recipes/g4-quarter.md) |
| Best 27B dense coding (serverless) | **Cloud Run RTX6K ×0.5** + **Qwen3.8-27B Q4** + **DFlash2** | $1.59 | 262,144 | 141.3 / 161.2 | **$2.75** | `scripts/g beta run services replace cloudrun/services/half-qwen38-27b-dflash2.yaml --region=us-central1` |
| Best 1M context coding (lossless Q8) | **Cloud Run RTX6K ×0.5** + **Inkling-2-Mini Q8** + DSpark | $1.59 | 1,048,576 | 124.5 / 124.4 | **$3.55** | `scripts/g beta run services replace cloudrun/services/half-inkling-q8.yaml --region=us-central1` |
| Largest model on a 24 GB card | **L4 24 GB** + **Nemotron-3.5-Bolt-74B-A9B IQ2** + DFlash | $0.85 | 146,432 | 84.3 / 86.4 | **$2.74** | [`recipes/l4.md`](recipes/l4.md) |
| Best 125B frontier on 1 GPU | **G4 1× RTX6K** Flex + **Qwen3.8-Flash-Next IQ1_S** + MTP | $2.25 | 262,144 | 226.5 / 237.9 | **$2.63** | [`recipes/g4-full.md`](recipes/g4-full.md) |
| Best 1M-ctx 120B multimodal | **G4 1× RTX6K** Flex + **Nemotron-3.5-Super-VL-120B NVFP4** + LiLiCorr | $2.25 | 1,048,576 | 146.1 / 167.7 | **$3.73** | [`recipes/g4-full.md`](recipes/g4-full.md) |
| Best 320B Opus-4.8-class on 1 GPU | **G4 1× RTX6K** Flex + **GLM-5.3-Flash IQ1_S** + built-in MTP | $2.25 | 382,720 | 129.1 / 124.0 | **$4.84** | [`recipes/g4-full.md`](recipes/g4-full.md) |
| Strongest open model on 1 GPU (763B) | **G4 1× RTX6K** Flex + **DeepSeek-V4.1-Flash-1017 IQ1_S** + DSpark | $2.25 | 131,072 | 67.7 / 76.0 | **$8.22** | [`recipes/g4-full.md`](recipes/g4-full.md) |

## The Pareto frontier

<p align="center">
  <img src="assets/pareto-frontier.svg" alt="Pareto frontier of GCP low-budget GPU serving" width="100%" />
</p>

Four structural findings change how low-budget serving should be planned on GCP in late 2026:

1. **GCE G4 DWS Flex-Start beats every on-demand card on the board.** Flex-Start is non-preemptible for a defined duration up to 7 days and costs exactly half of G4 on-demand: `g4-standard-12` (1/4 RTX PRO 6000, 24 GB MIG `1g.24gb`) is **$0.65/h** versus L4's $0.85/h while decoding 1.4× to 1.8× faster, and `g4-standard-48` (1× RTX PRO 6000, 96 GB VRAM + 180 GiB RAM + 1.5 TB NVMe) is **$2.25/h** versus Cloud Run's $3.19/h while eliminating Cloud Run's GCS FUSE page-cache cliff.
2. **DFlash2 beats MTP by 16% to 51% on Qwen3.8-27B on every single card.** Swapping the 1.37 GB MTP head for the 1.14 GB `z-lab/Qwen3.8-27B-DFlash2-GGUF` (`--spec-type draft-dflash2 --spec-draft-n-max 7`) raises Qwen3.8-27B Q4 decode from 106.9 to **161.2 tok/s** on Cloud Run half-card (+51%, cutting cost from $4.14 to **$2.75/M**), from 59.4 to **88.3 tok/s** on G4 1/4 (+49%), and from 181.5 to **244.8 tok/s** on full RTX PRO 6000 (+35%).
3. **763B DeepSeek-V4.1-Flash-1017 and 320B GLM-5.3-Flash both run fast on one single RTX PRO 6000 VM.** With 96 GB VRAM, 180 GiB host RAM, and 1.5 TB local Titanium NVMe on `g4-standard-48`, DeepSeek-V4.1-Flash-1017 (`UD-IQ1_S`, 122.4 GB active weights + 110.6 GB Engram mmap'd on NVMe, `--n-cpu-moe 12`, DSpark Q8_0) serves **131k context at 67.7 / 76.0 tok/s ($8.22/M Flex)**. GLM-5.3-Flash (`UD-IQ1_S`, 93.1 GB, built-in MTP n=2) serves **383k context at 129.1 / 124.0 tok/s ($4.84/M Flex)**.
4. **Gemma-4-26B-A4B QAT + MTP breaks the $1/M output token barrier.** At 14.3 GB it fits cleanly on a 16 GB T4 (83.8 tok/s, $1.79/M OD / $1.03/M Spot), hits 191.5 tok/s on G4 1/4 (**$0.94/M Flex**), 300.5 tok/s serverless on Cloud Run ×0.5 (**$1.47/M**), and **476.5 tok/s** with 12,671 tok/s prefill on G4 1× (**$1.31/M Flex**).

## Complete verified benchmark table

All 40 verified production configurations across 7 GCP machine tiers, sorted by hardware tier. `$/M out (best)` uses Flex-Start on G4 VMs and on-demand/serverless elsewhere; `$/M OD` shows pure on-demand.

### T4 16 GB (`n1-standard-4`, $0.54/h OD · $0.31/h Spot)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M OD | $/M Spot |
| --- | --- | --- | ---: | --- | --- | ---: | ---: |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 94,976 | 865 / 615 | **83.8** / 78.1 | **$1.79** | $1.03 |
| LFM2.5-24B-A2B | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | 1,120 / 914 | **83.4** / 83.2 | **$1.80** | $1.04 |
| Gemma-4-12B-it | `UD-Q4_K_XL` 7.4 GB | `draft-mtp` n=4 | 262,144 | 572 / 404 | **33.7** / 31.8 | $4.45 | $2.57 |
| Inkling-2-Mini | `UD-Q2_K_XL` 9.1 GB | `draft-dspark` n=3 | 450,560 | 375 / 294 | **31.5** / 31.5 | $4.76 | $2.75 |
| Inkling-2-Mini | `UD-IQ3_XXS` 11.7 GB | `draft-dspark` n=3 | 264,192 | 324 / 286 | **29.5** / 29.3 | $5.08 | $2.94 |
| Qwen3.8-27B | `UD-Q2_K_XL` 10.0 GB | `draft-mtp` n=4 | 196,864 | 250 / 197 | 14.2 / **17.0** | $8.82 | $5.10 |

### L4 24 GB (`g2-standard-8`, $0.85/h OD · $0.51/h Spot)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M OD | $/M Spot |
| --- | --- | --- | ---: | --- | --- | ---: | ---: |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 2,394 / 1,621 | 138.5 / **143.4** | **$1.65** | $0.99 |
| LFM2.5-24B-A2B | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | 2,986 / 2,464 | 120.7 / **121.0** | **$1.96** | $1.18 |
| Nemotron-3.5-Bolt-74B-A9B | `UD-IQ2_XXS` 22.0 GB | `draft-dflash` n=5 | 146,432 | 833 / 808 | 84.3 / **86.4** | **$2.74** | $1.65 |
| Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | 399,360 | 970 / 860 | **58.8** / 58.7 | $4.03 | $2.42 |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 218,112 | 770 / 632 | 46.9 / **50.6** | **$4.68** | $2.81 |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 191,744 | 764 / 622 | 41.0 / **43.5** | $5.45 | $3.27 |
| Muse-Glimmer-30B | `UD-Q4_K_XL` 15.9 GB | `draft-dflash` n=7 | 131,072 | 796 / 726 | **47.7** / 47.7 | $4.97 | $2.98 |
| Gemma-4-31B-it-QAT | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 125,696 | 682 / 435 | 37.5 / **40.7** | $5.82 | $3.49 |
| Nanbeige4.3-33B | `IQ4_XS` 18.6 GB | none | 95,744 | 724 / 396 | **14.8** / 14.8 | $16.01 | $9.61 |

### GCE G4 1/4 RTX PRO 6000 (`g4-standard-12`, 24 GB MIG `1g.24gb`, $0.65/h Flex · $1.29/h OD)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M Flex | $/M OD |
| --- | --- | --- | ---: | --- | --- | ---: | ---: |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 3,112 / 2,195 | 189.9 / **191.5** | **$0.94** | $1.88 |
| LFM2.5-24B-A2B | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | 4,264 / 3,719 | 164.1 / **164.3** | **$1.09** | $2.19 |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 175,360 | 1,114 / 954 | 84.7 / **88.3** | **$2.04** | $4.07 |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 155,904 | 1,066 / 930 | 56.8 / **59.4** | $3.03 | $6.05 |
| Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | 326,144 | 1,555 / 1,398 | **75.5** / 75.5 | **$2.38** | $4.76 |
| Gemma-4-31B-it-QAT | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 101,376 | 936 / 600 | 59.8 / **62.3** | **$2.88** | $5.77 |

### Cloud Run RTX PRO 6000 ×0.5 (48 GB MIG `2g.48gb`, $1.59/h serverless, scales to zero)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M out |
| --- | --- | --- | ---: | --- | --- | ---: |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 5,544 / 4,169 | 294.4 / **300.5** | **$1.47** |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 262,144 | 2,091 / 1,841 | 141.3 / **161.2** | **$2.75** |
| Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | 1,048,576 | 2,632 / 2,536 | **135.1** / 135.0 | **$3.28** |
| Inkling-2-Mini (lossless) | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | 1,048,576 | 2,341 / 2,253 | **124.5** / 124.4 | **$3.55** |
| Gemma-4-31B-it-QAT | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 262,144 | 1,856 / 1,241 | 106.7 / **115.2** | **$3.84** |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 262,144 | 1,926 / 1,789 | 101.5 / **106.9** | $4.14 |
| Qwen3.8-27B | `UD-Q8_K_XL` 29.3 GB | `draft-mtp` n=4 | 262,144 | 2,123 / 1,841 | 70.7 / **75.2** | $5.88 |

### GCE G4 1× RTX PRO 6000 (`g4-standard-48`, 96 GB VRAM + 180 GiB RAM + 1.5 TB NVMe, $2.25/h Flex · $4.50/h OD)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M Flex | $/M OD |
| --- | --- | --- | ---: | --- | --- | ---: | ---: |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 12,671 / 10,387 | 433.1 / **476.5** | **$1.31** | $2.62 |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 262,144 | 3,938 / 3,602 | 212.0 / **244.8** | **$2.55** | $5.11 |
| Qwen3.8-Flash-Next (125B+51B) | `UD-IQ1_S` 66.4 GB | `draft-mtp` n=5 | 262,144 | 4,171 / 3,946 | 226.5 / **237.9** | **$2.63** | $5.25 |
| Gemma-4-31B-it-QAT | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 262,144 | 3,750 / 2,580 | 181.4 / **190.2** | **$3.29** | $6.57 |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 262,144 | 3,938 / 3,519 | 171.8 / **181.5** | $3.44 | $6.89 |
| Nemotron-3.5-Super-VL-120B | `NVFP4` 77.7 GB | `draft-lilicorr` n=3 | 1,048,576 | 3,966 / 4,231 | 146.1 / **167.7** | **$3.73** | $7.45 |
| GLM-5.3-Flash (320B MoE) | `UD-IQ1_S` 93.1 GB | `draft-mtp` n=2 | 382,720 | 1,925 / 1,568 | **129.1** / 124.0 | **$4.84** | $9.68 |
| Gemma-4-31B-it (Q8) | `UD-Q8_K_XL` 35.0 GB | `draft-mtp` n=4 | 262,144 | 3,445 / 2,452 | 119.9 / **124.1** | $5.04 | $10.07 |
| Ornith-1.5-122B (MIT) | `UD-Q4_K_XL` 79.7 GB | none | 262,144 | 4,830 / 4,504 | **111.6** / 111.6 | **$5.60** | $11.20 |
| DeepSeek-V4.1-Flash-1017 (763B) | `UD-IQ1_S` 233 GB (`ncmoe 12`) | `draft-dspark` n=2 | 131,072 | 679 / 691 | 67.7 / **76.0** | **$8.22** | $16.45 |
| Nanbeige4.3-33B | `Q4_K_M` 20.8 GB | none | 524,288 | 3,665 / 2,416 | **60.4** / 60.4 | $10.35 | $20.70 |
| Nanbeige4.3-33B | `Q8_0` 35.2 GB | none | 524,288 | 4,001 / 2,526 | **39.8** / 39.8 | $15.70 | $31.41 |

### Cloud Run RTX PRO 6000 ×1 ($3.19/h serverless) and A100 40 GB ($3.67/h OD)

| Machine | Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M out |
| --- | --- | --- | --- | ---: | --- | --- | ---: |
| Cloud Run RTX6K ×1 | Qwen3.8-Flash-Next | `UD-IQ1_S` 66.4 GB | `draft-mtp` n=5 | 65,536 | 2,651 / — | **193.1** (warm) | $4.58 |
| Cloud Run RTX6K ×1 | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 262,144 | 3,005 / 3,043 | 172.2 / **180.9** | $4.89 |
| Cloud Run RTX6K ×1 | Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | 1,048,576 | 3,500 / 3,513 | 165.1 / **165.5** | $5.35 |
| Cloud Run RTX6K ×1 | Qwen3.8-27B | `UD-Q8_K_XL` 29.3 GB | `draft-mtp` n=4 | 262,144 | 3,554 / 3,171 | 124.2 / **127.7** | $6.93 |
| A100 40 GB (`a2-highgpu-1g`) | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 262,144 | 1,153 / 1,074 | 106.8 / **118.8** | $8.58 |
| A100 40 GB (`a2-highgpu-1g`) | Qwen3.8-27B | `UD-Q6_K_XL` 23.6 GB | `draft-mtp` n=4 | 262,144 | 1,259 / 1,159 | 89.1 / **97.2** | $10.49 |
| A100 40 GB (`a2-highgpu-1g`) | Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | 1,048,576 | 1,540 / 1,404 | **89.6** / 89.6 | $11.38 |

## Controlled ablations

### 1. Same model, same quant across five cards: Qwen3.8-27B `UD-Q4_K_XL` (16.4 GB)

| Card | Bandwidth | $/h (best) | MTP n=4 decode (off) | DFlash2 n=7 decode (off) | DFlash2 speedup | Best $/M out |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L4 24 GB | 300 GB/s | $0.85 | 43.5 | **50.6** | +16.3% | $4.68 |
| G4 1/4 RTX6K (`1g.24gb`) | ~381 GB/s | $0.65 (Flex) | 59.4 | **88.3** | +48.7% | **$2.04** |
| Cloud Run RTX6K ×0.5 (`2g.48gb`) | 765 GB/s | $1.59 | 106.9 | **161.2** | +50.8% | **$2.75** |
| A100 40 GB | 2,039 GB/s | $3.67 | 118.8 | 152.6* | +28.5% | $6.68 |
| G4 1× RTX6K (`g4-standard-48`) | 1,524 GB/s | $2.25 (Flex) | 181.5 | **244.8** | +34.9% | **$2.55** |

*Measured in live session on `a2-highgpu-1g` (`ctx=262,144`, `prefill=1,248/1,187`, `decode=135.8/152.6`); A100 still loses on cost to every Blackwell tier because it costs 2.3× Cloud Run half-card and 5.6× G4 1/4 Flex-Start.

### 2. Speculative decoding lift on giant 2026 MoE models (`g4-standard-48`)

| Model | Baseline (no spec) | With speculation | Lift | Context (with spec) |
| --- | ---: | ---: | ---: | ---: |
| GLM-5.3-Flash 320B (`UD-IQ1_S`) | 86.1 / 86.1 tok/s | **129.1 / 124.0 tok/s** (built-in MTP n=2) | **+50.0%** | 382,720 |
| DeepSeek-V4.1-Flash-1017 763B (`UD-IQ1_S`, `ncmoe 12`) | 48.5 / 51.6 tok/s | **67.7 / 76.0 tok/s** (DSpark Q8_0 n=2) | **+47.3%** | 131,072 |
| Qwen3.8-27B (`UD-Q4_K_XL`, L4) | 15.7 / 15.7 tok/s | **46.9 / 50.6 tok/s** (DFlash2 n=7) | **+222%** | 218,112 |
| Inkling-2-Mini (`UD-Q4_K_XL`, L4) | 44.8 / 44.9 tok/s | **58.8 / 58.7 tok/s** (DSpark n=3) | **+31.3%** | 399,360 |

### 3. Decode at 150k context depth

Every rate above is measured on a short prompt. With 148,801 tokens already resident in KV cache (`bench/longctx.py`, Qwen3.8-27B `UD-Q4_K_XL` MTP), Cloud Run half-card drops from 106.9 to **69.8 tok/s** (-35%) and full card drops from 180.9 to **119.7 tok/s** (-34%). Multiply short-context $/M output cost by 1.52× for 150k-depth workloads.

## Operational traps solved in this repo

1. **GCE G4 fractional GPU driver (`g4-standard-12` / `24`).** Fractional G4 exposes an SR-IOV vGPU (`10de:2bb5`) that fails on standard CUDA Deep Learning VM images. `scripts/deploy-vm.sh` automatically boots clean `ubuntu-2404-lts-amd64` on `hyperdisk-balanced` with `--scopes=cloud-platform`, installs Google's official GRID driver (`gs://gce-nvidia-vgpu-drivers/G4_VGPU/NVIDIA-Linux-x86_64-580.159.03-grid-gcp.run`), and installs `nvidia-cuda-runtime-cu12 nvidia-cublas-cu12` with `ldconfig` so `llama.cpp` uses the GPU instead of silently falling back to CPU.
2. **GCE `g4-standard-48` local NVMe rule.** `g4-standard-48` requires either 0 or 4 `--local-ssd=interface=NVME` flags (passing 1, 2, or 3 is rejected by GCE). Attaching 4 gives 1.5 TB NVMe RAID0 at $0/h, fast enough to mmap DeepSeek-V4.1-Flash's 110.6 GB Engram table without stalls.
3. **Cloud Run 60 GB+ page-cache cliff.** Cloud Run full card has 96 GB VRAM and 80 GiB host RAM mounted over GCS FUSE. Loading 66 GB Qwen3.8-Flash-Next leaves little page cache; once evicted, decode drops from 193 to 11 tok/s, and `--load-mode none` drops it to 0.6 tok/s. Move any model over 50 GB to `g4-standard-48` Flex-Start ($2.25/h, 180 GiB RAM, local NVMe), where Flash-Next holds 237.9 tok/s and full 262k context with zero eviction.
4. **Cloud Run fractional GPU deploy command.** `gcloud run deploy` cannot set the `BETA` launch stage required for `nvidia.com/gpu: '0.5'`. Use `scripts/g beta run services replace cloudrun/services/<recipe>.yaml --region=us-central1`.
5. **Zone stock-outs.** `g2-standard-8` (L4) is frequently stocked out across US zones while `asia-southeast1-a` has immediate stock; `g4-standard-12` and `g4-standard-48` provision immediately via `--provisioning-model=FLEX_START` in `us-central1-b`. `scripts/deploy-vm.sh` handles zone fallback automatically.

## Reproducing in two commands

### Option A: Deploy any VM recipe (T4, L4, G4 1/4, G4 1×, A100)

```bash
# Inspect all 40 verified recipes and exact flags
python3 bench/summarize.py --catalog

# Example 1: Cheapest $/M on GCP ($0.65/h Flex-Start, 191.5 tok/s, $0.94/M)
NAME=gemma4-q TIER=g4-quarter PROV=FLEX_START \
MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' \
bash scripts/deploy-vm.sh
HOST=<printed-ip> RECIPE=g4-quarter-gemma4-26b-a4b bash scripts/serve.sh

# Example 2: 763B DeepSeek-V4.1-Flash-1017 on 1 GPU ($2.25/h Flex-Start, 76.0 tok/s, 131k ctx)
NAME=ds41-1gpu TIER=g4-full PROV=FLEX_START \
MODELS='unsloth/DeepSeek-V4.1-Flash-1017-GGUF|UD-IQ1_S/* *dspark-DeepSeek-V4.1-Flash-1017-Q8_0.gguf|ds41-flash' \
bash scripts/deploy-vm.sh
HOST=<printed-ip> RECIPE=g4-full-ds41-flash bash scripts/serve.sh
```

### Option B: Deploy any serverless Cloud Run recipe (scales to zero)

```bash
# Half-card RTX PRO 6000 ($1.59/h active, $0/h idle)
scripts/g beta run services replace cloudrun/services/half-gemma4-26b.yaml --region=us-central1
scripts/g beta run services replace cloudrun/services/half-qwen38-27b-dflash2.yaml --region=us-central1
scripts/g beta run services replace cloudrun/services/half-inkling-q8.yaml --region=us-central1
```

### Verify all numbers against raw JSONs

```bash
python3 bench/summarize.py --validate
python3 bench/summarize.py
```

## Repository structure

| Path | Purpose |
| --- | --- |
| `catalog.json` | Machine-readable index of all 40 verified configs (hardware, pricing, metrics, exact deploy & serve commands) |
| `recipes/` | Copy-pasteable per-machine playbooks (`t4.md`, `l4.md`, `g4-quarter.md`, `cloudrun-half.md`, `g4-full.md`, `cloudrun-full.md`) |
| `scripts/deploy-vm.sh` | Unified VM deployer for T4, L4, A100, G4 fractional (GRID vGPU + CUDA runtime), and G4 full (4× NVMe RAID0) |
| `scripts/serve.sh` | Starts `llama-server` on any provisioned VM directly from a `catalog.json` recipe ID |
| `scripts/g` | Auto-refreshing `gcloud` ADC access-token wrapper |
| `scripts/stage-cpu.sh` | Downloads GGUFs on a CPU box into `gs://jinaai-dev-lbhp-weights` for Cloud Run |
| `cloudrun/services/` | 11 ready-to-apply Cloud Run YAML manifests (half-card and full-card) |
| `cloudrun/Dockerfile` | Unsloth `llama.cpp` `b12858-mix-86f7dbf` runtime image |
| `bench/` | `bench.py`, `longctx.py`, `run.py`, `summarize.py`, and sweep configs |
| `results/` | Raw ground-truth JSON and server log for all 79 runs |
| `assets/` | `social-banner.png` (1280×640), `social-banner.svg`, and `pareto-frontier.svg` |
| `notes.md` | Billing SKUs, G4 driver analysis, model inventory, and measurement method |
