<p align="center">
  <a href="https://hanxiao.io/low-budget-high-performance-model/">
    <img src="assets/social-banner.png" alt="min_cost(max_perf(model))" width="100%" />
  </a>
</p>

# Low-budget, high-performance LLM serving on GCP

Interactive Pareto explorer and one-click provisioning workbench: **[hanxiao.io/low-budget-high-performance-model](https://hanxiao.io/low-budget-high-performance-model/)**

We evaluate 40 serving configurations across seven Google Cloud GPU tiers and 14 open-weight models released in 2026, spanning 12B to 763B parameters. Every configuration runs under one inference engine, Unsloth `llama.cpp` build `b12858-mix-86f7dbf`, with speculative decoding enabled wherever a compatible draft head exists. Raw measurements live in `results/` and the machine-readable deployment index lives in [`catalog.json`](catalog.json).

## Hardware tiers

Table 1 summarizes the peak capability, lowest output cost, and direct deployment recipe for each GPU tier under `us-central1` pricing. For GCE G4 instances we report DWS Flex-Start rates, which are non-preemptible for durations up to seven days and priced at half the on-demand rate.

| GPU tier | VRAM | RAM | $/h | Largest model | Fastest $/M model | Decode tok/s | Max context | $/M out | Recipe |
| --- | ---: | ---: | ---: | --- | --- | ---: | ---: | ---: | --- |
| T4 (`n1-standard-4`) | 16 GB | 15 GB | $0.54 | Qwen3.8-27B Q2 | Gemma-4-26B-A4B QAT | 83.8 | 94,976 | $1.79 | [t4.md](recipes/t4.md) |
| L4 (`g2-standard-8`) | 24 GB | 32 GB | $0.85 | Nemotron-3.5-Bolt-74B | Gemma-4-26B-A4B QAT | 143.4 | 262,144 | $1.65 | [l4.md](recipes/l4.md) |
| G4 1/4 RTX PRO 6000 (`g4-standard-12`) | 24 GB | 45 GB | $0.65 | Gemma-4-31B QAT | Gemma-4-26B-A4B QAT | 191.5 | 262,144 | **$0.94** | [g4-quarter.md](recipes/g4-quarter.md) |
| Cloud Run RTX PRO 6000 x0.5 | 48 GB | 40 GB | $1.59 | Gemma-4-31B QAT | Gemma-4-26B-A4B QAT | 300.5 | 262,144 | $1.47 | [cloudrun-half.md](recipes/cloudrun-half.md) |
| G4 1x RTX PRO 6000 (`g4-standard-48`) | 96 GB | 180 GB | $2.25 | **DeepSeek-V4.1-Flash 763B** | Gemma-4-26B-A4B QAT | **476.5** | **1,048,576** | $1.31 | [g4-full.md](recipes/g4-full.md) |
| Cloud Run RTX PRO 6000 x1 | 96 GB | 80 GB | $3.19 | Qwen3.8-Flash-Next 125B | Qwen3.8-Flash-Next 125B | 193.1 | 1,048,576 | $4.58 | [cloudrun-full.md](recipes/cloudrun-full.md) |
| A100 40 GB (`a2-highgpu-1g`) | 40 GB | 85 GB | $3.67 | Qwen3.8-27B Q8 | Qwen3.8-27B Q4 | 118.8 | 262,144 | $8.58 | [notes.md](notes.md) |

## Pareto frontier

Figure 1 plots decode throughput against output token cost across all 40 measured configurations. Marker shape denotes the GPU tier, marker area denotes total parameter count, the solid red line traces the throughput frontier, and the dashed red line traces the largest model served at each cost rung.

<p align="center">
  <img src="assets/pareto-frontier.svg" alt="Pareto frontier of decode throughput against cost per million output tokens" width="100%" />
</p>

Two architectural factors govern the frontier. First, memory bandwidth per dollar determines decode cost across every model family. Under Flex-Start pricing, a quarter RTX PRO 6000 (`g4-standard-12` at $0.65/h) achieves $0.94 per million output tokens on Gemma-4-26B-A4B QAT and $2.04 on Qwen3.8-27B with DFlash2, while Cloud Run half-card ($1.59/h with scale to zero) delivers $1.47 and $2.75 serverless. Second, host memory and local NVMe capacity determine the largest model a single GPU can serve. With 96 GB of GDDR7, 180 GiB of host RAM, and 1.5 TB of local Titanium NVMe RAID0 at $2.25/h Flex-Start, `g4-standard-48` serves 125B Qwen3.8-Flash-Next at 237.9 tok/s ($2.63/M), 120B Nemotron-3.5-Super-VL at 167.7 tok/s with 1M context ($3.73/M), 320B GLM-5.3-Flash at 129.1 tok/s ($4.84/M), and 763B DeepSeek-V4.1-Flash-1017 at 76.0 tok/s with 131k context ($8.22/M).

## Benchmarks

We measure prefill throughput on 6.3k and 50k token prompts over three runs and decode throughput on prose, code, and math prompts over two runs with greedy decoding, prompt caching disabled, and `max_tokens` set to 512. Served context is the window allocated by the `llama.cpp` memory planner with quantized KV cache. Cost per million output tokens equals hourly price divided by peak decode rate times 3,600 seconds.

### T4 16 GB ($0.54/h on-demand, $0.31/h Spot)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M OD | $/M Spot | Recipe |
| --- | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 94,976 | 865 / 615 | **83.8** / 78.1 | **$1.79** | **$1.03** | [deploy](recipes/t4.md#t4-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| LFM2.5-24B-A2B | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | **1,120** / **914** | 83.4 / **83.2** | $1.80 | $1.04 | [deploy](recipes/t4.md#t4-lfm25-24b-a2b-lfm25-24b-a2b) |
| Gemma-4-12B-it | `UD-Q4_K_XL` 7.4 GB | `draft-mtp` n=4 | 262,144 | 572 / 404 | 33.7 / 31.8 | $4.45 | $2.57 | [deploy](recipes/t4.md#t4-gemma4-12b-gemma-4-12b-it) |
| Inkling-2-Mini | `UD-Q2_K_XL` 9.1 GB | `draft-dspark` n=3 | **450,560** | 375 / 294 | 31.5 / 31.5 | $4.76 | $2.75 | [deploy](recipes/t4.md#t4-inkling-q2-inkling-2-mini) |
| Inkling-2-Mini | `UD-IQ3_XXS` 11.7 GB | `draft-dspark` n=3 | 264,192 | 324 / 286 | 29.5 / 29.3 | $5.08 | $2.94 | [deploy](recipes/t4.md#t4-inkling-iq3-inkling-2-mini) |
| Qwen3.8-27B | `UD-Q2_K_XL` 10.0 GB | `draft-mtp` n=4 | 196,864 | 250 / 197 | 14.2 / 17.0 | $8.82 | $5.10 | [deploy](recipes/t4.md#t4-qwen38-27b-q2-qwen38-27b) |

### L4 24 GB ($0.85/h on-demand, $0.51/h Spot)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M OD | $/M Spot | Recipe |
| --- | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 2,394 / 1,621 | **138.5** / **143.4** | **$1.65** | **$0.99** | [deploy](recipes/l4.md#l4-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| LFM2.5-24B-A2B | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | **2,986** / **2,464** | 120.7 / 121.0 | $1.96 | $1.18 | [deploy](recipes/l4.md#l4-lfm25-24b-a2b-lfm25-24b-a2b) |
| Nemotron-3.5-Bolt-74B-A9B | `UD-IQ2_XXS` 22.0 GB | `draft-dflash` n=5 | 146,432 | 833 / 808 | 84.3 / 86.4 | $2.74 | $1.65 | [deploy](recipes/l4.md#l4-bolt74b-iq2-nemotron-35-bolt-74b-a9b) |
| Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | **399,360** | 970 / 860 | 58.8 / 58.7 | $4.03 | $2.42 | [deploy](recipes/l4.md#l4-inkling-q4-inkling-2-mini) |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 218,112 | 770 / 632 | 46.9 / 50.6 | $4.68 | $2.81 | [deploy](recipes/l4.md#l4-qwen38-27b-dflash2-qwen38-27b) |
| Muse-Glimmer-30B | `UD-Q4_K_XL` 15.9 GB | `draft-dflash` n=7 | 131,072 | 796 / 726 | 47.7 / 47.7 | $4.97 | $2.98 | [deploy](recipes/l4.md#l4-muse30b-q4-muse-glimmer-30b) |
| Gemma-4-31B-it-QAT | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 125,696 | 682 / 435 | 37.5 / 40.7 | $5.82 | $3.49 | [deploy](recipes/l4.md#l4-gemma4-31b-gemma-4-31b-it-qat) |
| Nanbeige4.3-33B | `IQ4_XS` 18.6 GB | none | 95,744 | 724 / 396 | 14.8 / 14.8 | $16.01 | $9.61 | [deploy](recipes/l4.md#l4-nanbeige43-33b-nanbeige43-33b) |

### GCE G4 1/4 RTX PRO 6000 (`g4-standard-12`, 24 GB MIG `1g.24gb`, $0.65/h Flex, $1.29/h OD)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M Flex | $/M OD | Recipe |
| --- | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 3,112 / 2,195 | **189.9** / **191.5** | **$0.94** | **$1.88** | [deploy](recipes/g4-quarter.md#g4-quarter-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| LFM2.5-24B-A2B | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | **4,264** / **3,719** | 164.1 / 164.3 | $1.09 | $2.19 | [deploy](recipes/g4-quarter.md#g4-quarter-lfm25-24b-a2b-lfm25-24b-a2b) |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 175,360 | 1,114 / 954 | 84.7 / 88.3 | $2.04 | $4.07 | [deploy](recipes/g4-quarter.md#g4-quarter-qwen38-27b-dflash2-qwen38-27b) |
| Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | **326,144** | 1,555 / 1,398 | 75.5 / 75.5 | $2.38 | $4.76 | [deploy](recipes/g4-quarter.md#g4-quarter-inkling-q4-inkling-2-mini) |
| Gemma-4-31B-it-QAT | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 101,376 | 936 / 600 | 59.8 / 62.3 | $2.88 | $5.77 | [deploy](recipes/g4-quarter.md#g4-quarter-gemma4-31b-gemma-4-31b-it-qat) |

### Cloud Run RTX PRO 6000 x0.5 (48 GB MIG `2g.48gb`, $1.59/h serverless)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M out | Recipe |
| --- | --- | --- | ---: | --- | --- | ---: | --- |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | **5,544** / **4,169** | **294.4** / **300.5** | **$1.47** | [YAML](cloudrun/services/half-gemma4-26b.yaml) |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 262,144 | 2,091 / 1,841 | 141.3 / 161.2 | $2.75 | [YAML](cloudrun/services/half-qwen38-27b-dflash2.yaml) |
| Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | **1,048,576** | 2,632 / 2,536 | 135.1 / 135.0 | $3.28 | [YAML](cloudrun/services/half-inkling-q4.yaml) |
| Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | **1,048,576** | 2,341 / 2,253 | 124.5 / 124.4 | $3.55 | [YAML](cloudrun/services/half-inkling-q8.yaml) |
| Gemma-4-31B-it-QAT | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 262,144 | 1,856 / 1,241 | 106.7 / 115.2 | $3.84 | [YAML](cloudrun/services/half-gemma4-31b.yaml) |
| Qwen3.8-27B | `UD-Q8_K_XL` 29.3 GB | `draft-mtp` n=4 | 262,144 | 2,123 / 1,841 | 70.7 / 75.2 | $5.88 | [YAML](cloudrun/services/half-qwen38-27b-q8.yaml) |

### GCE G4 1x RTX PRO 6000 (`g4-standard-48`, 96 GB VRAM, 180 GiB RAM, 1.5 TB NVMe, $2.25/h Flex, $4.50/h OD)

| Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M Flex | $/M OD | Recipe |
| --- | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| Gemma-4-26B-A4B-it-QAT | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | **12,671** / **10,387** | **433.1** / **476.5** | **$1.31** | **$2.62** | [deploy](recipes/g4-full.md#g4-full-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 262,144 | 3,938 / 3,602 | 212.0 / 244.8 | $2.55 | $5.11 | [deploy](recipes/g4-full.md#g4-full-qwen38-27b-dflash2-qwen38-27b) |
| Qwen3.8-Flash-Next 125B | `UD-IQ1_S` 66.4 GB | `draft-mtp` n=5 | 262,144 | 4,171 / 3,946 | 226.5 / 237.9 | $2.63 | $5.25 | [deploy](recipes/g4-full.md#g4-full-flashnext-iq1s-qwen38-flash-next) |
| Gemma-4-31B-it-QAT | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 262,144 | 3,750 / 2,580 | 181.4 / 190.2 | $3.29 | $6.57 | [deploy](recipes/g4-full.md#g4-full-gemma4-31b-qat-gemma-4-31b-it-qat) |
| Nemotron-3.5-Super-VL-120B | `NVFP4` 77.7 GB | `draft-lilicorr` n=3 | **1,048,576** | 3,966 / 4,231 | 146.1 / 167.7 | $3.73 | $7.45 | [deploy](recipes/g4-full.md#g4-full-nemotron35-super-120b-nemotron-35-super-vl-120b) |
| GLM-5.3-Flash 320B | `UD-IQ1_S` 93.1 GB | `draft-mtp` n=2 | 382,720 | 1,925 / 1,568 | 129.1 / 124.0 | $4.84 | $9.68 | [deploy](recipes/g4-full.md#g4-full-glm53-flash-glm-53-flash) |
| Ornith-1.5-122B | `UD-Q4_K_XL` 79.7 GB | none | 262,144 | 4,830 / 4,504 | 111.6 / 111.6 | $5.60 | $11.20 | [deploy](recipes/g4-full.md#g4-full-ornith15-122b-ornith-15-122b) |
| DeepSeek-V4.1-Flash-1017 763B | `UD-IQ1_S` 233 GB | `draft-dspark` n=2 | 131,072 | 679 / 691 | 67.7 / 76.0 | $8.22 | $16.45 | [deploy](recipes/g4-full.md#g4-full-ds41-flash-deepseek-v41-flash-1017) |
| Nanbeige4.3-33B | `Q4_K_M` 20.8 GB | none | 524,288 | 3,665 / 2,416 | 60.4 / 60.4 | $10.35 | $20.70 | [deploy](recipes/g4-full.md#g4-full-nanbeige43-33b-nanbeige43-33b) |

### Cloud Run RTX PRO 6000 x1 ($3.19/h) and A100 40 GB ($3.67/h)

| Machine | Model | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M out | Recipe |
| --- | --- | --- | --- | ---: | --- | --- | ---: | --- |
| Cloud Run RTX6K x1 | Qwen3.8-Flash-Next 125B | `UD-IQ1_S` 66.4 GB | `draft-mtp` n=5 | 65,536 | 2,651 / - | **193.1** / - | **$4.58** | [YAML](cloudrun/services/full-flashnext-iq1s.yaml) |
| Cloud Run RTX6K x1 | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 262,144 | 3,005 / 3,043 | 172.2 / 180.9 | $4.89 | [YAML](cloudrun/services/full-qwen38-27b-dflash2.yaml) |
| Cloud Run RTX6K x1 | Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | **1,048,576** | 3,500 / **3,513** | 165.1 / 165.5 | $5.35 | [YAML](cloudrun/services/full-inkling-q8.yaml) |
| Cloud Run RTX6K x1 | Qwen3.8-27B | `UD-Q8_K_XL` 29.3 GB | `draft-mtp` n=4 | 262,144 | **3,554** / 3,171 | 124.2 / 127.7 | $6.93 | [YAML](cloudrun/services/full-qwen38-27b-q8.yaml) |
| A100 40 GB | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 262,144 | 1,153 / 1,074 | 106.8 / 118.8 | $8.58 | [notes.md](notes.md) |
| A100 40 GB | Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | **1,048,576** | 1,540 / 1,404 | 89.6 / 89.6 | $11.38 | [notes.md](notes.md) |

## Ablations

Table 2 isolates hardware and drafter choice on a single checkpoint, Qwen3.8-27B `UD-Q4_K_XL` with `q4_0` KV cache. Across every GPU tier, replacing the 1.37 GB MTP head with the 1.14 GB DFlash2 drafter (`draft-dflash2`, `n=7`) increases decode throughput by 16% to 51%.

| GPU tier | Bandwidth | $/h | MTP n=4 (tok/s) | DFlash2 n=7 (tok/s) | Speedup | Best $/M out |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L4 24 GB | 300 GB/s | $0.85 | 43.5 | **50.6** | +16.3% | $4.68 |
| G4 1/4 RTX PRO 6000 | ~381 GB/s | $0.65 (Flex) | 59.4 | **88.3** | +48.7% | **$2.04** |
| Cloud Run RTX PRO 6000 x0.5 | 765 GB/s | $1.59 | 106.9 | **161.2** | **+50.8%** | $2.75 |
| A100 40 GB | 2,039 GB/s | $3.67 | 118.8 | **152.6** | +28.5% | $6.68 |
| G4 1x RTX PRO 6000 | 1,524 GB/s | $2.25 (Flex) | 181.5 | **244.8** | +34.9% | $2.55 |

Table 3 quantifies speculative decoding on the remaining model classes. On 320B GLM-5.3-Flash and 763B DeepSeek-V4.1-Flash-1017, built-in MTP and DSpark add 47% to 50% decode throughput on a single RTX PRO 6000.

| Model | GPU tier | No speculation (tok/s) | With speculation (tok/s) | Speedup |
| --- | --- | ---: | ---: | ---: |
| Qwen3.8-27B `UD-Q4_K_XL` | L4 24 GB | 15.7 | **50.6** (`draft-dflash2` n=7) | **+222.3%** |
| GLM-5.3-Flash 320B `UD-IQ1_S` | G4 1x RTX6K | 86.1 | **129.1** (`draft-mtp` n=2) | +50.0% |
| DeepSeek-V4.1-Flash 763B `UD-IQ1_S` | G4 1x RTX6K | 51.6 | **76.0** (`draft-dspark` n=2) | +47.3% |
| Inkling-2-Mini `UD-Q4_K_XL` | L4 24 GB | 44.9 | **58.8** (`draft-dspark` n=3) | +31.0% |

At 148,801 tokens filled in KV cache (`bench/longctx.py`, Qwen3.8-27B `UD-Q4_K_XL` with MTP), decode throughput drops from 106.9 to 69.8 tok/s on Cloud Run half-card and from 180.9 to 119.7 tok/s on Cloud Run full-card, a 34% reduction on both tiers.

## Deployment

Every VM tier deploys through `scripts/deploy-vm.sh` and starts serving through `scripts/serve.sh`. The deployer handles zone stock retries, ECC disabling on discrete GPUs, the NVIDIA GRID vGPU driver (`580.159.03`) plus CUDA 12 runtime registration on fractional G4 instances, and four-way NVMe RAID0 mounting on `g4-standard-48`.

```bash
# Inspect all 40 verified recipes and costs
python3 bench/summarize.py --catalog

# Deploy G4 1/4 RTX PRO 6000 ($0.65/h Flex-Start) serving Gemma-4-26B-A4B QAT+MTP ($0.94/M)
NAME=gemma4-q TIER=g4-quarter PROV=FLEX_START \
MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' \
bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-quarter-gemma4-26b-a4b bash scripts/serve.sh

# Deploy G4 1x RTX PRO 6000 ($2.25/h Flex-Start) serving 763B DeepSeek-V4.1-Flash-1017
NAME=ds41-1gpu TIER=g4-full PROV=FLEX_START \
MODELS='unsloth/DeepSeek-V4.1-Flash-1017-GGUF|UD-IQ1_S/* *dspark-DeepSeek-V4.1-Flash-1017-Q8_0.gguf|ds41-flash' \
bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-full-ds41-flash bash scripts/serve.sh

# Deploy serverless Cloud Run RTX PRO 6000 x0.5 ($1.59/h active, scales to zero)
scripts/g beta run services replace cloudrun/services/half-gemma4-26b.yaml --region=us-central1
scripts/g beta run services replace cloudrun/services/half-qwen38-27b-dflash2.yaml --region=us-central1
```

## Repository layout

| Path | Contents |
| --- | --- |
| `catalog.json` | Structured index of all 40 verified recipes, validated by `python3 bench/summarize.py --validate` |
| `recipes/` | Per-tier playbooks: `t4.md`, `l4.md`, `g4-quarter.md`, `cloudrun-half.md`, `g4-full.md`, `cloudrun-full.md` |
| `scripts/deploy-vm.sh` | Unified GCE VM deployer for T4, L4, G4 fractional, G4 full, and A100 |
| `scripts/serve.sh` | Launches `llama-server` on a provisioned VM from any `catalog.json` recipe ID |
| `scripts/stage-cpu.sh` | Stages GGUF weights into `gs://jinaai-dev-lbhp-weights` from a CPU VM |
| `cloudrun/services/` | Eleven ready-to-apply Cloud Run YAML manifests |
| `bench/` | `bench.py`, `longctx.py`, `run.py`, `summarize.py`, and sweep configs |
| `results/` | Raw JSON outputs and server logs for all 79 benchmark runs |
| `assets/` | Minimalist social banner (`social-banner.png`, `social-banner.svg`) and `pareto-frontier.svg` |
| `notes.md` | Billing SKUs, G4 driver configuration, model inventory, and measurement protocol |
