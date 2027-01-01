<p align="center">
  <a href="https://hanxiao.io/low-budget-high-performance-model/">
    <img src="assets/social-banner.png" alt="min_cost(max_perf(model))" width="100%" />
  </a>
</p>

<p align="center">Teach your RSI agent to run the strongest baseline on the cheapest GPU</p>

<p align="center">
  <a href="https://hanxiao.io/low-budget-high-performance-model/"><b>Interactive explorer</b></a>
  &nbsp;&middot;&nbsp;
  <a href="https://mcp.hanxiao.io/low-budget"><b>MCP</b></a>
</p>

<p align="center">
  <a href="#t4-16-gb-gce-n1-standard-4-032h-spot-054h-od">T4 16GB</a>
  &nbsp;&middot;&nbsp;
  <a href="#l4-24-gb-gce-g2-standard-8-051h-spot-085h-od">L4 24GB</a>
  &nbsp;&middot;&nbsp;
  <a href="#rtx-pro-6000-x14-24-gb-gce-g4-standard-12-mig-1g24gb-053h-spot-071h-flex-129h-od">RTX PRO 6000 &times;1/4 (24GB)</a>
  &nbsp;&middot;&nbsp;
  <a href="#rtx-pro-6000-x12-48-gb-gce-g4-standard-24-106h-spot-142h-flex-and-cloud-run-159h">RTX PRO 6000 &times;1/2 (48GB)</a>
  &nbsp;&middot;&nbsp;
  <a href="#rtx-pro-6000-x1-96-gb-gce-g4-standard-48-185h-spot-247h-flex-and-cloud-run-319h">RTX PRO 6000 &times;1 (96GB)</a>
  &nbsp;&middot;&nbsp;
  <a href="#a100-40-gb-gce-a2-highgpu-1g-220h-spot-367h-od">A100 40GB</a>
  &nbsp;&middot;&nbsp;
  <a href="#jina-ai-models">Jina AI</a>
</p>

## Why

One of the core success metrics of recursive self-improvement (RSI) is a cheaper and faster experiment cycle, where agents explore ideas and architectures at scale. In practice, however, an AI research agent spins up an A100 or RTX PRO 6000 and then runs an old 3B model on it. This creates two problems: first, those old models have no value in current AI research, not even as a baseline; second, it is a complete waste of hardware, with VRAM utilization sitting below 20% because the agent plays too conservatively when provisioning. Frontier models rarely have up-to-date knowledge of these deployment recipes, which are scattered across X, Reddit, and release threads.

The natural question is: _how do we make an agent run the strongest open-weight model under the cheapest GPU, and retain that as reusable knowledge?_

That is what this repository solves: given a low-budget GPU, it returns the **deploy recipe** for the strongest open-weight model that card can run by December 2026 standards, covering LLM, image, video, audio, and Jina AI inference, so your RSI agent knows how to run the strongest baseline on the cheapest hardware.

> [!CAUTION]
> The goal of this repo is not to hill-climb on models, but to provide meaningful baselines for RSI agents to test their ideas on. For example, suppose an RSI agent invents TurboQuant. Validating it on outdated 2024 or 2025 small models proves nothing, so the agent uses these recipes to test whether it holds up on current models in late 2026. If TurboQuant generalizes to the latest models, the agent keeps it; if not, it drops the idea and moves on to the next candidate, like SmartQuant, GeniusQuant, etc.


## How

We benchmark 215 verified serving configurations (recipes) across eight hardware tiers, measured on Google Cloud VMs and Cloud Run GPUs as our reference testbed, across five modalities: language models (125 configurations across 34 models from 3B to 763B), image generation (25 configurations), video generation (10 configurations), speech and music generation (23 configurations), and Jina AI models (32 configurations across 5 models for multimodal embeddings, listwise reranking, document OCR, and structured decisions). We rank language models first by intelligence on the Artificial Analysis Intelligence Index v5.0, then by output token cost, decode throughput, context length, and native image input support. Models without an AA v5 score show the model card's self-reported average in parentheses. Every verified recipe lives in [`catalog.json`](catalog.json) and `results/`, and is served live over MCP so your agent can query the December 2026 frontier on demand.

We did that once, so RSI agents do not need to figure out those recipes again and again.

## Get started

Connect your RSI agent to the Streamable HTTP MCP server at **`https://mcp.hanxiao.io/low-budget`** (source in [`mcp/`](mcp/)) to query the live catalog and retrieve self-contained, secret-free deploy recipes without cloning this repository. Account-specific values in MCP outputs use `$ENV_VAR` placeholders (`$GCP_PROJECT`, `$GCP_ZONE`, `$VM_NAME`, `$GCP_REGION`, `$GCP_WEIGHTS_BUCKET`, `$GCP_LLAMA_IMAGE`) paired with a `required_env_vars` checklist.

```bash
# Claude Code
claude mcp add --transport http low-budget https://mcp.hanxiao.io/low-budget
```

```json
{
  "mcpServers": {
    "low-budget": {
      "type": "http",
      "url": "https://mcp.hanxiao.io/low-budget"
    }
  }
}
```

| Tool | Purpose |
| --- | --- |
| `list_gpus` | List all eight GPU tiers with NVIDIA GPU name, cloud SKU, VRAM, RAM, pricing, and capability ceiling |
| `recommend_model` | Filter by modality, `task` (`coding`, `vision`, `long_context`, `image_edit`, `voice_clone`, `music`, `video_i2v`), `optimize_for` (`pareto`, `speed`, `cost`, `context`, `quality`, `balanced`), GPU/VRAM/budget/quality constraints, and return `cost_estimation` (per-unit, 1h run, and custom `est_hours` / `est_output_tokens_m` / `est_images` / `est_video_minutes` / `est_audio_hours`) |
| `get_recipe` | Return self-contained launch and serving commands or Cloud Run YAML with `required_env_vars` |

## Hardware tiers

The table below pairs every NVIDIA GPU model with its machine type or serverless SKU, its lowest `us-central1` hourly price, highest runnable intelligence score, peak decode throughput, and deployment recipe. The $/h and $/M figures use the lowest listed GCP rate for each configuration: Spot where available, the active rate for Cloud Run, or on-demand/Flex-Start otherwise. On GCE G4, DWS Flex-Start is non-preemptible for durations up to seven days and priced below on-demand, while Spot is lower still and preemptible.

| NVIDIA GPU | GCP SKU | VRAM | RAM | Lowest $/h | Peak AA v5 | Strongest model | Peak tok/s | Lowest $/M | Recipe |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | --- |
| T4 | GCE `n1-standard-4` | 16 GB | 15 GB | $0.32 | 25.0 | Qwen4-35B-A3B IQ2 | 83.8 | $1.05 | [t4.md](recipes/t4.md) |
| L4 | GCE `g2-standard-8` | 24 GB | 32 GB | $0.51 | 34.0 | Muse-Glimmer-1.5-30B Q4 | 158.6 | $0.89 | [l4.md](recipes/l4.md) |
| RTX PRO 6000 x1/4 | GCE `g4-standard-12` | 24 GB | 45 GB | $0.53 | 34.0 | Muse-Glimmer-1.5-30B Q4 | 203.6 | **$0.73** | [g4-quarter.md](recipes/g4-quarter.md) |
| RTX PRO 6000 x1/2 | GCE `g4-standard-24` | 48 GB | 90 GB | $1.06 | 34.0 | Muse-Glimmer-1.5-30B Q4 | 333.0 | $0.89 | [g4-half.md](recipes/g4-half.md) |
| RTX PRO 6000 x1/2 | Cloud Run 0.5 GPU | 48 GB | 40 GB | $1.59 | 25.0 | Qwen4-35B-A3B Q4 (1M ctx) | 300.5 | $1.47 | [cloudrun-half.md](recipes/cloudrun-half.md) |
| RTX PRO 6000 x1 | GCE `g4-standard-48` | 96 GB | 180 GB | $1.85 | **41.0** | **Ling-3.3-flash** | **497.8** | $1.03 | [g4-full.md](recipes/g4-full.md) |
| RTX PRO 6000 x1 | Cloud Run 1 GPU | 96 GB | 80 GB | $3.19 | 28.0 | Qwen3.8-Flash-Next 125B / Qwen4-35B-A3B | 257.1 | $3.44 | [cloudrun-full.md](recipes/cloudrun-full.md) |
| A100 | GCE `a2-highgpu-1g` | 40 GB | 85 GB | $2.20 | 34.0 | Muse-Glimmer-1.5-30B Q4 | 162.8 | $3.76 | [notes.md](notes.md) |

### Cloud Run GPU vs GCE G4

Cloud Run GPU and GCE G4 attach the same NVIDIA RTX PRO 6000 silicon (48 GB half-card or 96 GB full-card), but they differ in host memory, local storage, ECC configuration, and billing. Our 125B to 763B MoE recipes rely on hybrid VRAM, host RAM, and NVMe offloading. Cloud Run provides 40 GB RAM on the half-card compared with 90 GB on GCE `g4-standard-24`, and 80 GB RAM on the full-card compared with 180 GB plus 1.5 TB NVMe RAID0 on GCE `g4-standard-48`, mounting weights over GCS FUSE with no local NVMe. As a result, Qwen3.8-Flash-Next 125B (AA 28.0) runs out of memory on Cloud Run 0.5 GPU, capping that tier at Qwen4-35B-A3B (AA 25.0, 1M context, 189.3 tok/s when the 11.5 GB Engram table is eagerly loaded into RAM with `--load-mode none --lazy-mode off` instead of lazy GCS FUSE paging), and 320B to 763B models (Ling-3.3-flash AA 41.0, DeepSeek-V4.1-Flash-1214 AA 38.0, Inkling-2-Small AA 31.0) only run on GCE `g4-standard-48`.

ECC also remains enabled on Cloud Run. On the full 96 GB card, Qwen3.8-27B in `llama.cpp` decodes at 180.9 tok/s on Cloud Run compared with 244.8 tok/s on GCE `g4-48` after disabling ECC with `nvidia-smi -e 0`, though 8-slot SGLang NVFP4 on Cloud Run recovers 235.4 tok/s decode and 12,003 tok/s prefill, and Qwen4-35B-A3B matches GCE at 257.1 tok/s on Cloud Run 1 GPU and 189.3 tok/s on Cloud Run 0.5 GPU. Cloud Run costs 50% to 72% more per active GPU-hour than the lowest GCE G4 rate ($1.59/h vs $1.06/h half Spot; $3.19/h vs $1.85/h full Spot), while scaling to $0/h when idle behind managed HTTPS. GCE G4 fits sustained RSI sweeps and 125B to 763B frontier baselines; Cloud Run fits bursty or low-duty-cycle services up to 35B MoE.

## Pareto frontier

The figure below plots Artificial Analysis Intelligence Index v5.0 against output token cost across all rated configurations, with marker area encoding decode throughput. Seven configurations define the intelligence-to-cost frontier: Gemma-4-E4B-it MTP on RTX PRO 6000 x1/4 at $0.73/M (AA 5.0, 203.6 tok/s, vision), Nanbeige4.3-3B (`Q4_K_M` with DFlash2) on RTX PRO 6000 x1/4 at $0.74/M (AA 15.0, 199.5 tok/s, text-only), Qwen4-35B-A3B on RTX PRO 6000 x1/4 at $1.16/M (AA 25.0, 127.8 tok/s, vision), Qwen3.8-Flash-Next 125B on RTX PRO 6000 x1/2 (`g4-standard-24`) at $1.74/M (AA 28.0, 170.1 tok/s, vision), Muse-Glimmer-1.5-30B on RTX PRO 6000 x1/4 at $1.91/M (AA 34.0, 77.2 tok/s, 401,664 ctx; vision requires llama.cpp PR #35153), DeepSeek-V4.1-Flash-1214 on RTX PRO 6000 x1 at $6.25/M (AA 38.0, 82.2 tok/s, vision), and Ling-3.3-flash (`IQ1_M` with DSpark n=5) on RTX PRO 6000 x1 at $9.25/M (AA 41.0, 55.5 tok/s, vision).

<p align="center">
  <img src="assets/pareto-frontier.svg" alt="Pareto frontier of Artificial Analysis Intelligence Index v5.0 against cost per million output tokens" width="100%" />
</p>

## Inference engines

We use Unsloth `llama.cpp` (`b13171-mix-8dc11a8` for Muse-Glimmer-1.5-30B, `b12966-mix-e49c75f` for Qwen4-35B-A3B, and `b12858-mix-86f7dbf` for earlier checkpoints) as the primary engine across all eight tiers. It combines sub-4-bit Unsloth Dynamic GGUF quantization (`UD-IQ1_S`, `UD-IQ2_XXS`, `UD-Q2_K_XL`, `UD-IQ4_XS`), `q4_0` KV caches that expand context capacity on 16 to 24 GB cards, unified speculative draft heads (`draft-dflash2`, `draft-dflash`, `draft-mtp`, `draft-dspark`, `draft-lilicorr`), and hybrid VRAM, host RAM, and NVMe offloading (`--override-tensor per_layer_token_embd=CPU` and `--n-cpu-moe`). This hybrid path keeps the 11.5 to 21.8 GB Engram n-gram table of Qwen4-35B-A3B out of VRAM on every card from T4 16 GB to RTX PRO 6000 96 GB (using `--load-mode mmap --lazy-mode on` on local SSDs and `--load-mode none --lazy-mode off` on GCS FUSE Cloud Run to prevent remote page faults), keeps the 26.8 GB per-layer n-gram table of Qwen3.8-Flash-Next in host RAM on a 48 GB half-card (`g4-standard-24`), and maps the 110.6 GB Engram table of 763B DeepSeek-V4.1-Flash-1214 from local NVMe on a single 96 GB card (`g4-standard-48`).

Muse-Glimmer-1.5-30B uses 13 global attention layers and 39 sliding-window layers of 2,048 tokens, so its FP16 KV cache costs 13 KiB per token on the global layers and a fixed window on the local layers. With `q4_0` KV cache it reaches 1,048,576 tokens on L4 and 1,022,976 on `g4-standard-12`; with FP16 KV it reaches 470,528 and 401,664 there and the full 1,048,576 on 40 GB and larger cards. The pinned `b13171` prebuilt serves the text model and its `draft-dflash2` drafter but predates ggml-org/llama.cpp PR #35153, so multimodal serving (`--mmproj mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf`) requires a build that includes that PR; it was verified on upstream master on `g4-standard-48`. Ling-3.3-flash (560B MoE, 63 KDA plus 9 CSA sparse-attention layers) is not served by the pinned prebuilt or upstream `llama.cpp`; it needs the `XylolabsInc/llama.cpp` `ling-3.3` branch (commit `978f60c9`) built with `cmake -DGGML_CUDA=ON`, which adds the CSA indexer memory and Ling-3.3 DSpark drafter. The recipes carry that build as `setup_cmd`. MiniCPM-o 5.5 (35B-A3B omni) needs upstream `ggml-org/llama.cpp` release `b13877` (`2dfe4b4aa`), the first with its text and vision support (PR #35686); the recipes fetch that CUDA 12.8 prebuilt tarball as `ENGINE_URL` and `setup_cmd`, serve vision through bartowski's `mmproj-MiniCPM-o-5_5-f16.gguf` because the official vision GGUF declares the older `minicpmo5` projector type that mainline rejects, and note that its embedded chat template defaults thinking on while decode throughput matches across thinking modes because both generate 512 tokens at the same steady-state rate.

For 27B to 33B dense models at higher concurrency on a full 96 GB RTX PRO 6000, SGLang v0.5.22 with ModelOpt NVFP4/FP8 quantization delivers higher prefill throughput and multi-slot batching. We include verified 8-slot SGLang NVFP4 Cloud Run deployments for Qwen3.8-27B (12,003 tok/s prefill, 235.4 tok/s decode) and Nanbeige4.3-33B (4,779 tok/s prefill, 78.9 tok/s decode).

## Benchmarks

We measure prefill throughput on 6.3k and 50k token prompts over three runs and decode throughput on prose, code, and math prompts over two runs with greedy decoding, prompt caching disabled, and `max_tokens` set to 512. Served context is the window allocated by the runtime planner with quantized KV cache. Cost per million output tokens equals the lowest hourly GCP price for that machine configuration (Spot where available, DWS Flex-Start or on-demand otherwise, or the Cloud Run active rate) divided by peak decode rate times 3,600 seconds. `- (self-reported AVG 79.1)` marks MiniCPM-o 5.5, which has no AA v5 score; 79.1 is the Language Capabilities table average printed on its Hugging Face model card (21 benchmarks, instruct mode; card disclaimer: results from public reports and local evaluation using official APIs).

### T4 16 GB (GCE `n1-standard-4`, $0.32/h Spot, $0.54/h OD)

| Model | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M OD | $/M Spot | Recipe |
| --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| Qwen4-35B-A3B | **25.0** | Yes | `UD-IQ2_XXS` 12.4 GB + Engram CPU | `draft-mtp` n=2 | 206,592 | 652 / 485 | 63.0 / 62.8 | $2.38 | $1.40 | [deploy](recipes/t4.md#t4-qwen4-35b-a3b-iq2xxs-qwen4-35b-a3b) |
| Inkling-2-Mini | 20.1 | Yes | `UD-Q2_K_XL` 9.1 GB | `draft-dspark` n=3 | **450,560** | 375 / 294 | 31.5 / 31.5 | $4.76 | $2.79 | [deploy](recipes/t4.md#t4-inkling-q2-inkling-2-mini) |
| Inkling-2-Mini | 20.1 | Yes | `UD-IQ3_XXS` 11.7 GB | `draft-dspark` n=3 | 264,192 | 324 / 286 | 29.5 / 29.3 | $5.08 | $2.98 | [deploy](recipes/t4.md#t4-inkling-iq3-inkling-2-mini) |
| Qwen3.8-27B | 20.1 | Yes | `UD-Q2_K_XL` 10.0 GB | `draft-mtp` n=4 | 196,864 | 250 / 197 | 14.2 / 17.0 | $8.82 | $5.18 | [deploy](recipes/t4.md#t4-qwen38-27b-q2-qwen38-27b) |
| Qwen3.6-35B-A3B | 19.0 | Yes | `UD-Q2_K_XL` 12.3 GB | none | 32,768 | 1,029 / 1,148 | 62.9 / **63.4** | **$2.37** | **$1.39** | [deploy](recipes/t4.md) |
| Nanbeige4.3-3B | 15.0 | No | `Q6_K` 3.5 GB | `draft-dflash2` n=7 | 159,744 | 767 / 263 | 33.2 / 44.9 | $3.34 | $1.96 | [deploy](recipes/t4.md#t4-nanbeige43-3b-q6k-dflash2-nanbeige43-3b) |
| Nanbeige4.3-3B | 15.0 | No | `Q4_K_M` 2.6 GB | `draft-dflash2` n=7 | 170,240 | 789 / 266 | 34.8 / 44.3 | $3.39 | $1.99 | [deploy](recipes/t4.md#t4-nanbeige43-3b-q4km-dflash2-nanbeige43-3b) |
| Gemma-4-E4B-it (MTP) | 5.0 | Yes | `UD-Q4_K_XL` 5.1 GB | `draft-mtp` n=4 | 65,536 | 2,286 / 2,528 | 66.5 / 51.4 | $2.26 | $1.32 | [deploy](recipes/t4.md) |
| Ternary-Bonsai-2.5-27B | - (SWE 75.6) | Yes | `Q2_0-mtp` 7.9 GB | `draft-mtp` n=3 | 131,072 | 292 / 294 | 25.4 / 15.9 | $5.91 | $3.47 | [deploy](recipes/t4.md) |
| Flint-v1.1 | - | No | `UD-Q2_K_XL` 13.6 GB | none | 32,768 | 776 / 1,202 | 63.2 / 63.5 | $2.36 | $1.39 | [deploy](recipes/t4.md) |
| Gemma-4-26B-A4B-it-QAT | 4.0 | Yes | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 94,976 | 865 / 615 | **83.8** / 78.1 | **$1.79** | **$1.05** | [deploy](recipes/t4.md#t4-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| gpt-oss-20b | 4.0 | No | `UD-Q4_K_XL` 11.9 GB | none | 32,768 | 1,224 / 1,495 | 58.0 / 59.2 | $2.53 | $1.49 | [deploy](recipes/t4.md) |
| LFM2.5-24B-A2B | - | No | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | 1,120 / 914 | 83.4 / **83.2** | $1.80 | $1.06 | [deploy](recipes/t4.md#t4-lfm25-24b-a2b-lfm25-24b-a2b) |
| Gemma-4-12B-it | - | Yes | `UD-Q4_K_XL` 7.4 GB | `draft-mtp` n=4 | 262,144 | 572 / 404 | 33.7 / 31.8 | $4.45 | $2.61 | [deploy](recipes/t4.md#t4-gemma4-12b-gemma-4-12b-it) |
| Nemotron-3.5-Bolt-E4B | - | Yes | `UD-Q4_K_XL` 5.1 GB | `draft-dflash` n=5 | 131,072 | 1,563 / 1,017 | 66.7 / 64.6 | $2.25 | $1.32 | [deploy](recipes/t4.md) |
| GLM-4.7-Flash (30B-A3B) | - | No | `UD-Q2_K_XL` 11.9 GB | none | 32,768 | 840 / 723 | 52.2 / 52.7 | $2.85 | $1.67 | [deploy](recipes/t4.md) |
| Qwen3.5-9B | - | Yes | `UD-Q4_K_XL` 6.0 GB | none | 65,536 | 945 / 1,040 | 28.3 / 30.1 | $4.98 | $2.92 | [deploy](recipes/t4.md) |

### L4 24 GB (GCE `g2-standard-8`, $0.51/h Spot, $0.85/h OD)

| Model | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M OD | $/M Spot | Recipe |
| --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| Muse-Glimmer-1.5-30B | **34.0** | No | `UD-Q4_K_XL` 15.7 GB | `draft-dflash2` n=15 | 470,528 | 825 / 772 | 57.1 / 57.3 | $4.14 | $2.48 | [deploy](recipes/l4.md#l4-muse15-q4kxl-dflash2-fp16kv-muse-glimmer-15-30b) |
| Muse-Glimmer-1.5-30B | 34.0 | No | `UD-Q4_K_XL` 15.7 GB | `draft-dflash2` n=15 | 1,048,576 | 864 / 766 | 49.3 / 49.6 | $4.78 | $2.86 | [deploy](recipes/l4.md#l4-muse15-q4kxl-dflash2-kvq4-muse-glimmer-15-30b) |
| Qwen4-35B-A3B | 25.0 | Yes | `UD-IQ4_XS` 20.5 GB + Engram CPU | `draft-mtp` n=2 | 184,576 | 2,425 / 2,148 | 90.5 / 93.4 | $2.54 | $1.52 | [deploy](recipes/l4.md#l4-qwen4-35b-a3b-iq4xs-qwen4-35b-a3b) |
| Inkling-2-Mini | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | **399,360** | 970 / 860 | 58.8 / 58.7 | $4.03 | $2.41 | [deploy](recipes/l4.md#l4-inkling-q4-inkling-2-mini) |
| Qwen3.8-27B | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 218,112 | 770 / 632 | 46.9 / 50.6 | $4.69 | $2.81 | [deploy](recipes/l4.md#l4-qwen38-27b-dflash2-qwen38-27b) |
| Nanbeige4.3-33B | 20.0 | No | `IQ4_XS` 18.6 GB | none | 95,744 | 724 / 396 | 14.8 / 14.8 | $16.03 | $9.59 | [deploy](recipes/l4.md#l4-nanbeige43-33b-nanbeige43-33b) |
| Qwen3.6-35B-A3B | 19.0 | Yes | `UD-IQ4_XS` 17.7 GB | none | 65,536 | 2,063 / 2,824 | 76.8 / **77.0** | **$3.08** | **$1.84** | [deploy](recipes/l4.md) |
| Nanbeige4.3-3B | 15.0 | No | `Q4_K_M` 2.6 GB | `draft-dflash2` n=7 | 272,128 | 2,302 / 803 | 134.7 / 139.0 | $1.71 | $1.02 | [deploy](recipes/l4.md#l4-nanbeige43-3b-q4km-dflash2-nanbeige43-3b) |
| Nanbeige4.3-3B | 15.0 | No | `Q6_K` 3.5 GB | `draft-dflash2` n=7 | 261,888 | 2,134 / 780 | 105.6 / 125.8 | $1.89 | $1.13 | [deploy](recipes/l4.md#l4-nanbeige43-3b-q6k-dflash2-nanbeige43-3b) |
| Muse-Glimmer-30B | 6.3 | Yes | `UD-Q4_K_XL` 15.9 GB | `draft-dflash` n=7 | 131,072 | 796 / 726 | 47.7 / 47.7 | $4.97 | $2.98 | [deploy](recipes/l4.md#l4-muse30b-q4-muse-glimmer-30b) |
| Nemotron-3.5-Lightning-30B-A3B | 6.0 | No | `UD-Q3_K_XL` 21.2 GB | none | 32,768 | 1,630 / 3,134 | 79.5 / 79.8 | $2.97 | $1.78 | [deploy](recipes/l4.md) |
| Gemma-4-E4B-it (MTP) | 5.0 | Yes | `UD-Q4_K_XL` 5.1 GB | `draft-mtp` n=4 | 131,072 | 2,743 / **7,025** | **158.6** / 119.4 | **$1.50** | **$0.89** | [deploy](recipes/l4.md) |
| Ternary-Bonsai-2.5-27B | - (SWE 75.6) | Yes | `Q2_0-mtp` 7.9 GB | `draft-mtp` n=3 | 262,144 | 782 / 866 | 63.1 / 42.5 | $3.76 | $2.25 | [deploy](recipes/l4.md) |
| Flint-v1.1 | - | No | `UD-Q3_K_XL` 18.5 GB | none | 32,768 | 1,459 / 3,143 | 86.9 / 86.6 | $2.73 | $1.63 | [deploy](recipes/l4.md) |
| Gemma-4-31B-it-QAT | 4.4 | Yes | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 125,696 | 682 / 435 | 37.5 / 40.7 | $5.83 | $3.49 | [deploy](recipes/l4.md#l4-gemma4-31b-gemma-4-31b-it-qat) |
| Gemma-4-26B-A4B-it-QAT | 4.0 | Yes | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 2,394 / 1,621 | **138.5** / **143.4** | **$1.65** | **$0.99** | [deploy](recipes/l4.md#l4-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| gpt-oss-20b | 4.0 | No | `UD-Q4_K_XL` 11.9 GB | none | 65,536 | 2,700 / 3,479 | 88.9 / 88.9 | $2.67 | $1.60 | [deploy](recipes/l4.md) |
| Nemotron-3.5-Bolt-74B | - | Yes | `UD-IQ2_XXS` 22.0 GB | `draft-dflash` n=5 | 146,432 | 833 / 808 | 84.3 / 86.4 | $2.75 | $1.64 | [deploy](recipes/l4.md#l4-bolt74b-iq2-nemotron-35-bolt-74b-a9b) |
| LFM2.5-24B-A2B | - | No | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | **2,986** / 2,464 | 120.7 / 121.0 | $1.96 | $1.17 | [deploy](recipes/l4.md#l4-lfm25-24b-a2b-lfm25-24b-a2b) |
| GLM-4.7-Flash (30B-A3B) | - | No | `UD-Q4_K_XL` 17.5 GB | none | 65,536 | 1,655 / 2,111 | 62.5 / 62.3 | $3.80 | $2.27 | [deploy](recipes/l4.md) |
| Qwen3.5-9B | - | Yes | `UD-Q4_K_XL` 6.0 GB | none | 131,072 | 1,771 / 2,642 | 45.5 / 45.6 | $5.20 | $3.11 | [deploy](recipes/l4.md) |
| MiniCPM-o 5.5 | - (self-reported AVG 79.1) | Yes | `mix_q3gud_im` 15.5 GB | none | 262,144 | 1,940 / 1,708 | 102.5 / 102.1 | $2.31 | $1.38 | [deploy](recipes/l4.md#l4-minicpmo55-mixq3-minicpm-o-55) |
| MiniCPM-o 5.5 | - (self-reported AVG 79.1) | Yes | `Q4_K_M` 21.2 GB | none | 262,144 | 2,341 / 2,006 | 101.7 / 101.3 | $2.33 | $1.40 | [deploy](recipes/l4.md#l4-minicpmo55-q4km-minicpm-o-55) |

### RTX PRO 6000 x1/4 24 GB (GCE `g4-standard-12`, MIG `1g.24gb`, $0.53/h Spot, $0.71/h Flex, $1.29/h OD)

| Model | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M Spot | $/M OD | Recipe |
| --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: | ---: | --- |
| Muse-Glimmer-1.5-30B | **34.0** | No | `UD-Q4_K_XL` 15.7 GB | `draft-dflash2` n=15 | 401,664 | 1,235 / 1,149 | 77.2 / 77.2 | $1.91 | $4.66 | [deploy](recipes/g4-quarter.md#g4-quarter-muse15-q4kxl-dflash2-fp16kv-muse-glimmer-15-30b) |
| Muse-Glimmer-1.5-30B | 34.0 | No | `UD-Q4_K_XL` 15.7 GB | `draft-dflash2` n=15 | 1,022,976 | 1,223 / 1,135 | 69.4 / 69.4 | $2.13 | $5.18 | [deploy](recipes/g4-quarter.md#g4-quarter-muse15-q4kxl-dflash2-kvq4-muse-glimmer-15-30b) |
| Qwen4-35B-A3B | 25.0 | Yes | `UD-IQ4_XS` 20.5 GB + Engram CPU | `draft-mtp` n=2 | 121,344 | 2,896 / 2,668 | 122.8 / 127.8 | **$1.16** | $2.81 | [deploy](recipes/g4-quarter.md#g4-quarter-qwen4-35b-a3b-iq4xs-qwen4-35b-a3b) |
| Qwen3.8-27B | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 175,360 | 1,114 / 954 | 84.7 / 88.3 | $1.67 | $4.07 | [deploy](recipes/g4-quarter.md#g4-quarter-qwen38-27b-dflash2-qwen38-27b) |
| Inkling-2-Mini | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | **326,144** | 1,555 / 1,398 | 75.5 / 75.5 | $1.96 | $4.76 | [deploy](recipes/g4-quarter.md#g4-quarter-inkling-q4-inkling-2-mini) |
| Qwen3.6-35B-A3B | 19.0 | Yes | `UD-IQ4_XS` 17.7 GB | none | 65,536 | 2,908 / 3,599 | 104.0 / **104.1** | **$1.42** | $3.45 | [deploy](recipes/g4-quarter.md) |
| Nanbeige4.3-3B | 15.0 | No | `Q4_K_M` 2.6 GB | `draft-dflash2` n=7 | 259,328 | 3,255 / 1,320 | 174.0 / 199.5 | **$0.74** | $1.80 | [deploy](recipes/g4-quarter.md#g4-quarter-nanbeige43-3b-q4km-dflash2-nanbeige43-3b) |
| Nanbeige4.3-3B | 15.0 | No | `Q6_K` 3.5 GB | `draft-dflash2` n=7 | 248,832 | 2,879 / 1,254 | 152.7 / 171.6 | $0.86 | $2.09 | [deploy](recipes/g4-quarter.md#g4-quarter-nanbeige43-3b-q6k-dflash2-nanbeige43-3b) |
| Nanbeige4.3-3B | 15.0 | No | `Q8_0` 4.1 GB | `draft-dflash2` n=7 | 239,616 | 3,451 / 1,352 | 126.1 / 138.8 | $1.06 | $2.59 | [deploy](recipes/g4-quarter.md#g4-quarter-nanbeige43-3b-q80-dflash2-nanbeige43-3b) |
| Muse-Glimmer-30B | 6.3 | No | `UD-Q4_K_XL` 15.9 GB | none | 65,536 | 1,172 / 1,239 | 23.0 / 23.0 | $6.42 | $15.63 | [deploy](recipes/g4-quarter.md) |
| Nemotron-3.5-Lightning-30B-A3B | 6.0 | No | `UD-Q3_K_XL` 21.2 GB | none | 32,768 | 2,631 / 4,538 | 109.1 / **109.1** | **$1.35** | $3.29 | [deploy](recipes/g4-quarter.md) |
| Gemma-4-E4B-it (MTP) | 5.0 | Yes | `UD-Q4_K_XL` 5.1 GB | `draft-mtp` n=4 | 131,072 | 3,460 / **8,925** | **203.6** / 151.4 | **$0.73** | **$1.77** | [deploy](recipes/g4-quarter.md) |
| Ternary-Bonsai-2.5-27B | - (SWE 75.6) | Yes | `Q2_0-mtp` 7.9 GB | `draft-mtp` n=3 | 262,144 | 1,055 / 1,121 | 95.5 / 66.2 | $1.55 | $3.76 | [deploy](recipes/g4-quarter.md) |
| Flint-v1.1 | - | No | `UD-Q3_K_XL` 18.5 GB | none | 32,768 | 2,528 / 3,686 | 103.4 / 103.3 | $1.43 | $3.48 | [deploy](recipes/g4-quarter.md) |
| Gemma-4-31B-it-QAT | 4.4 | Yes | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 101,376 | 936 / 600 | 59.8 / 62.3 | $2.37 | $5.77 | [deploy](recipes/g4-quarter.md#g4-quarter-gemma4-31b-gemma-4-31b-it-qat) |
| Gemma-4-26B-A4B-it-QAT | 4.0 | Yes | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 3,112 / 2,195 | **189.9** / **191.5** | **$0.77** | **$1.88** | [deploy](recipes/g4-quarter.md#g4-quarter-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| gpt-oss-20b | 4.0 | No | `UD-Q4_K_XL` 11.9 GB | none | 65,536 | **4,703** / 6,169 | 125.3 / 125.3 | $1.18 | $2.87 | [deploy](recipes/g4-quarter.md) |
| LFM2.5-24B-A2B | - | No | `UD-Q4_K_XL` 14.9 GB | none | 131,072 | 4,264 / 3,719 | 164.1 / 164.3 | $0.90 | $2.19 | [deploy](recipes/g4-quarter.md#g4-quarter-lfm25-24b-a2b-lfm25-24b-a2b) |
| GLM-4.7-Flash (30B-A3B) | - | No | `UD-Q4_K_XL` 17.5 GB | none | 65,536 | 2,425 / 2,822 | 92.7 / 92.5 | $1.59 | $3.88 | [deploy](recipes/g4-quarter.md) |
| Nemotron-3.5-Bolt-74B-A9B | - | No | `UD-IQ2_XXS` 22.0 GB | none | 32,768 | 1,315 / 1,686 | 58.1 / 58.1 | $2.54 | $6.19 | [deploy](recipes/g4-quarter.md) |
| MiniCPM-o 5.5 | - (self-reported AVG 79.1) | Yes | `mix_q3gud_im` 15.5 GB | none | 262,144 | 2,447 / 2,293 | 130.5 / 130.5 | $1.13 | $2.75 | [deploy](recipes/g4-quarter.md#g4-quarter-minicpmo55-mixq3-minicpm-o-55) |
| MiniCPM-o 5.5 | - (self-reported AVG 79.1) | Yes | `Q4_K_M` 21.2 GB | none | 173,312 | 3,323 / 2,998 | 126.0 / 126.0 | $1.17 | $2.85 | [deploy](recipes/g4-quarter.md#g4-quarter-minicpmo55-q4km-minicpm-o-55) |

### RTX PRO 6000 x1/2 48 GB (GCE `g4-standard-24` $1.06/h Spot, $1.42/h Flex and Cloud Run $1.59/h)

| GCP SKU | Model | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | Lowest $/M out | Recipe |
| --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: | --- |
| GCE `g4-24` | Muse-Glimmer-1.5-30B | **34.0** | No | `UD-Q4_K_XL` 15.7 GB | `draft-dflash2` n=15 | 1,048,576 | 2,443 / 2,280 | 139.5 / 139.9 | $2.11 | [deploy](recipes/g4-half.md#g4-half-muse15-q4kxl-dflash2-muse-glimmer-15-30b) |
| GCE `g4-24` | Muse-Glimmer-1.5-30B | 34.0 | No | `Q8_0` 29.6 GB | `draft-dflash2` n=15 | 1,048,576 | 2,591 / 2,426 | 89.8 / 89.8 | $3.29 | [deploy](recipes/g4-half.md#g4-half-muse15-q8-dflash2-muse-glimmer-15-30b) |
| GCE `g4-24` | Qwen3.8-Flash-Next 125B | 28.0 | Yes | `UD-IQ1_S` (PLE CPU) | `draft-mtp` n=5 | 262,144 | 2,473 / 2,278 | 140.1 / 170.1 | $1.74 | [deploy](recipes/g4-half.md#g4-half-flashnext-iq1s-qwen38-flash-next) |
| GCE `g4-24` | Qwen4-35B-A3B | 25.0 | Yes | `UD-Q4_K_XL` 24.7 GB + Engram CPU | `draft-mtp` n=2 | 1,011,968 | 5,318 / 4,999 | 175.5 / 182.6 | $1.62 | [deploy](recipes/g4-half.md#g4-half-qwen4-35b-a3b-q4kxl-qwen4-35b-a3b) |
| GCE `g4-24` | Qwen4-35B-A3B | 25.0 | Yes | `UD-Q8_K_XL` 40.5 GB + Engram CPU | `draft-mtp` n=2 | 429,824 | 5,117 / 4,747 | 138.0 / 146.2 | $2.02 | [deploy](recipes/g4-half.md#g4-half-qwen4-35b-a3b-q8kxl-qwen4-35b-a3b) |
| GCE `g4-24` | Ling-3.2-Air | 23.0 | Yes | `IQ1_S` 29.8 GB | none | 65,536 | 2,115 / 3,113 | 110.8 / 110.1 | $2.66 | [deploy](recipes/g4-half.md) |
| GCE `g4-24` | Qwen3.8-27B | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 262,144 | 2,210 / 1,967 | 141.5 / 161.5 | $1.83 | [deploy](recipes/g4-half.md#g4-half-qwen38-27b-dflash2-qwen38-27b) |
| GCE `g4-24` | Inkling-2-Mini | 20.1 | Yes | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | **1,048,576** | 3,367 / 3,017 | 124.6 / 124.6 | $2.37 | [deploy](recipes/g4-half.md#g4-half-inkling-q8-inkling-2-mini) |
| GCE `g4-24` | Qwen3.6-35B-A3B | 19.0 | Yes | `UD-Q4_K_XL` 22.4 GB | none | 131,072 | 5,367 / **7,451** | 159.4 / 159.6 | $1.85 | [deploy](recipes/g4-half.md) |
| GCE `g4-24` | Nanbeige4.3-3B | 15.0 | No | `Q4_K_M` 2.6 GB | `draft-dflash2` n=7 | 524,288 | 5,976 / 2,595 | **321.4** / **333.0** | **$0.89** | [deploy](recipes/g4-half.md#g4-half-nanbeige43-3b-q4km-dflash2-nanbeige43-3b) |
| GCE `g4-24` | Nanbeige4.3-3B | 15.0 | No | `Q6_K` 3.5 GB | `draft-dflash2` n=7 | 524,288 | 5,469 / 2,465 | 235.2 / 275.5 | $1.07 | [deploy](recipes/g4-half.md#g4-half-nanbeige43-3b-q6k-dflash2-nanbeige43-3b) |
| GCE `g4-24` | Nanbeige4.3-3B | 15.0 | No | `Q8_0` 4.1 GB | `draft-dflash2` n=7 | 524,288 | 6,387 / 2,633 | 257.0 / 239.2 | $1.15 | [deploy](recipes/g4-half.md#g4-half-nanbeige43-3b-q80-dflash2-nanbeige43-3b) |
| GCE `g4-24` | Ternary-Bonsai-2.5-27B | - (SWE 75.6) | Yes | `Q2_0-mtp` 7.9 GB | `draft-mtp` n=3 | 262,144 | 2,029 / 2,309 | 154.7 / 120.5 | $1.91 | [deploy](recipes/g4-half.md) |
| GCE `g4-24` | Nemotron-3.5-Lightning-30B | 6.0 | No | `UD-Q4_K_XL` 25.5 GB | none | **1,048,576** | 7,551 / **7,413** | 182.5 / 182.5 | $1.62 | [deploy](recipes/g4-half.md) |
| GCE `g4-24` | Nemotron-3.5-Bolt-74B | - | Yes | `UD-Q3_K_XL` 39.0 GB | `draft-dflash` n=5 | 262,144 | 2,555 / 2,534 | 161.6 / 167.8 | $1.76 | [deploy](recipes/g4-half.md) |
| GCE `g4-24` | MiniCPM-o 5.5 | - (self-reported AVG 79.1) | Yes | `Q4_K_M` 21.2 GB | `draft-dspark` n=3 | 262,144 | 5,688 / 5,073 | 262.2 / 271.8 | $1.09 | [deploy](recipes/g4-half.md#g4-half-minicpmo55-q4km-dspark-minicpm-o-55) |
| GCE `g4-24` | MiniCPM-o 5.5 | - (self-reported AVG 79.1) | Yes | `Q4_K_M` 21.2 GB | none | 262,144 | 5,787 / 5,244 | 221.6 / 221.6 | $1.33 | [deploy](recipes/g4-half.md#g4-half-minicpmo55-q4km-minicpm-o-55) |
| GCE `g4-24` | MiniCPM-o 5.5 | - (self-reported AVG 79.1) | Yes | `Q8_0` 36.9 GB | none | 262,144 | 4,727 / 4,329 | 168.5 / 168.5 | $1.75 | [deploy](recipes/g4-half.md#g4-half-minicpmo55-q8-minicpm-o-55) |
| GCE `g4-24` | Gemma-4-26B-A4B-it-QAT | 4.0 | Yes | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | **7,739** / 5,356 | 301.1 / 304.3 | $0.97 | [deploy](recipes/g4-half.md#g4-half-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| Cloud Run | Qwen4-35B-A3B | **25.0** | Yes | `UD-Q4_K_XL` 24.7 GB + Engram RAM | `draft-mtp` n=2 | 1,000,192 | 5,354 / 4,998 | 182.4 / 189.3 | $2.34 | [YAML](cloudrun/services/half-qwen4-35b-a3b.yaml) |
| Cloud Run | Qwen3.8-27B | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 262,144 | 2,091 / 1,841 | 141.3 / 161.2 | $2.75 | [YAML](cloudrun/services/half-qwen38-27b-dflash2.yaml) |
| Cloud Run | Inkling-2-Mini | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-dspark` n=3 | **1,048,576** | 2,632 / 2,536 | 135.1 / 135.0 | $3.28 | [YAML](cloudrun/services/half-inkling-q4.yaml) |
| Cloud Run | Inkling-2-Mini | 20.1 | Yes | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | **1,048,576** | 2,341 / 2,253 | 124.5 / 124.4 | $3.55 | [YAML](cloudrun/services/half-inkling-q8.yaml) |
| Cloud Run | Gemma-4-31B-it-QAT | 4.4 | Yes | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 262,144 | 1,856 / 1,241 | 106.7 / 115.2 | $3.84 | [YAML](cloudrun/services/half-gemma4-31b.yaml) |
| Cloud Run | Gemma-4-26B-A4B-it-QAT | 4.0 | Yes | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | 5,544 / 4,169 | 294.4 / 300.5 | $1.47 | [YAML](cloudrun/services/half-gemma4-26b.yaml) |

### RTX PRO 6000 x1 96 GB (GCE `g4-standard-48` $1.85/h Spot, $2.47/h Flex and Cloud Run $3.19/h)

| GCP SKU | Engine | Model | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | Lowest $/M out | Recipe |
| --- | --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: | --- |
| GCE `g4-48` | llama.cpp | Ling-3.3-flash 560B | **41.0** | Yes | `IQ1_M` 139 GB | `draft-dspark` n=5 | 131,072 | 220 / 239 | 38.6 / 55.5 | $9.25 | [deploy](recipes/g4-full.md#g4-full-ling33-flash-iq1m-ling-33-flash) |
| GCE `g4-48` | llama.cpp | Ling-3.3-flash 560B | 41.0 | Yes | `IQ2_S` 171 GB | `draft-dspark` n=5 | 131,072 | 275 / 298 | 35.9 / 41.4 | $12.40 | [deploy](recipes/g4-full.md#g4-full-ling33-flash-iq2s-ling-33-flash) |
| GCE `g4-48` | llama.cpp | DeepSeek-V4.1-Flash-1214 763B | 38.0 | Yes | `UD-IQ1_S` 233 GB | `draft-dspark` n=2 | 131,072 | 833 / 890 | 73.4 / 82.2 | $6.25 | [deploy](recipes/g4-full.md#g4-full-ds41-1214-deepseek-v41-flash-1214) |
| GCE `g4-48` | llama.cpp | Muse-Glimmer-1.5-30B | 34.0 | No | `UD-Q4_K_XL` 15.7 GB | `draft-dflash2` n=15 | 1,048,576 | 4,367 / 4,113 | 248.2 / 248.7 | $2.06 | [deploy](recipes/g4-full.md#g4-full-muse15-q4kxl-dflash2-muse-glimmer-15-30b) |
| GCE `g4-48` | llama.cpp | Muse-Glimmer-1.5-30B | 34.0 | No | `Q8_0` 29.6 GB | `draft-dflash2` n=15 | 1,048,576 | 4,553 / 4,286 | 163.9 / 164.1 | $3.13 | [deploy](recipes/g4-full.md#g4-full-muse15-q8-dflash2-muse-glimmer-15-30b) |
| GCE `g4-48` | llama.cpp | DeepSeek-V4.1-Flash-1017 763B | 32.0 | Yes | `UD-IQ1_S` 233 GB | `draft-dspark` n=2 | 131,072 | 679 / 691 | 67.7 / 76.0 | $6.75 | [deploy](recipes/g4-full.md#g4-full-ds41-flash-deepseek-v41-flash-1017) |
| GCE `g4-48` | llama.cpp | Inkling-2-Small 594B | 31.0 | Yes | `UD-IQ1_S` 172 GB | none | 131,072 | 315 / 328 | 35.5 / 35.3 | $14.46 | [deploy](recipes/g4-full.md) |
| GCE `g4-48` | llama.cpp | Ling-3.1-Flash-1019 | 30.0 | No | `IQ1_S` 131 GB | none | 131,072 | 461 / 469 | 52.9 / 52.9 | $9.70 | [deploy](recipes/g4-full.md) |
| GCE `g4-48` | llama.cpp | MiniMax-M3.1-Flash | 29.0 | Yes | `UD-IQ1_M` 129 GB | `draft-dspark` n=2 | 131,072 | 336 / 308 | 35.5 / 35.5 | $14.46 | [deploy](recipes/g4-full.md) |
| GCE `g4-48` | llama.cpp | Qwen3.8-Flash-Next 125B | 28.0 | Yes | `UD-IQ1_S` 66.4 GB | `draft-mtp` n=5 | 262,144 | 4,171 / 3,946 | 226.5 / 237.9 | $2.16 | [deploy](recipes/g4-full.md#g4-full-flashnext-iq1s-qwen38-flash-next) |
| GCE `g4-48` | llama.cpp | MiMo-V2.6-Flash-MOPD 310B | 27.0 | Yes | `NVFP4` + expert cache | `draft-dflash` | 524,288 | 5,300 / 4,500 | 77.0 / 77.0 | $6.67 | [repo](https://github.com/SSHdotCodes/mimo-v2.6-flash-pro6000) |
| GCE `g4-48` | llama.cpp | GLM-5.3-Flash 320B | 28.0 | Yes | `UD-IQ1_S` 93.1 GB | `draft-mtp` n=2 | 382,720 | 1,925 / 1,568 | 129.1 / 124.0 | $3.98 | [deploy](recipes/g4-full.md#g4-full-glm53-flash-glm-53-flash) |
| GCE `g4-48` | llama.cpp | Qwen4-35B-A3B | 25.0 | Yes | `UD-Q4_K_XL` 24.7 GB + Engram CPU | `draft-mtp` n=2 | **1,048,576** | 8,056 / 7,905 | 236.9 / 257.8 | $1.99 | [deploy](recipes/g4-full.md#g4-full-qwen4-35b-a3b-q4kxl-qwen4-35b-a3b) |
| GCE `g4-48` | llama.cpp | Qwen4-35B-A3B | 25.0 | Yes | `UD-Q8_K_XL` 40.5 GB + Engram CPU | `draft-mtp` n=2 | **1,048,576** | 8,100 / 7,682 | 214.0 / 211.7 | $2.40 | [deploy](recipes/g4-full.md#g4-full-qwen4-35b-a3b-q8kxl-qwen4-35b-a3b) |
| Cloud Run | llama.cpp | Qwen4-35B-A3B | 25.0 | Yes | `UD-Q4_K_XL` 24.7 GB + Engram RAM | `draft-mtp` n=2 | **1,048,576** | 8,353 / 7,951 | 236.2 / 257.1 | $3.44 | [YAML](cloudrun/services/full-qwen4-35b-a3b.yaml) |
| GCE `g4-48` | llama.cpp | Qwen3.8-27B | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-dflash2` n=7 | 262,144 | 3,938 / 3,602 | 212.0 / 244.8 | $2.10 | [deploy](recipes/g4-full.md#g4-full-qwen38-27b-dflash2-qwen38-27b) |
| Cloud Run | SGLang | Qwen3.8-27B (8 slots) | 20.1 | Yes | `NVFP4/FP8` 20.2 GB | DFlash2 n=8 | 262,144 | 12,003 / **11,223** | 220.0 / 235.4 | $3.76 | [repo](https://github.com/hanxiao/Qwen3.8-27B-abliterated-AWQ-SGLang-DFlash2-RTX-PRO-6000) |
| Cloud Run | SGLang | Nanbeige4.3-33B (8 slots) | 20.0 | No | `NVFP4/FP8` 22.2 GB | n-gram n=8 | 262,144 | 4,779 / 3,884 | 70.7 / 78.9 | $11.22 | [repo](https://github.com/hanxiao/Nanbeige4.3-33B-NVFP4-SGLang-RTX-PRO-6000) |
| GCE `g4-48` | llama.cpp | Nanbeige4.3-3B | 15.0 | No | `Q4_K_M` 2.6 GB | `draft-dflash2` n=7 | 524,288 | 10,214 / 4,632 | 399.1 / **497.8** | **$1.03** | [deploy](recipes/g4-full.md#g4-full-nanbeige43-3b-q4km-dflash2-nanbeige43-3b) |
| GCE `g4-48` | llama.cpp | Nanbeige4.3-3B | 15.0 | No | `Q6_K` 3.5 GB | `draft-dflash2` n=7 | 524,288 | 9,223 / 4,412 | 383.7 / 410.2 | $1.25 | [deploy](recipes/g4-full.md#g4-full-nanbeige43-3b-q6k-dflash2-nanbeige43-3b) |
| GCE `g4-48` | llama.cpp | Nanbeige4.3-3B | 15.0 | No | `Q8_0` 4.1 GB | `draft-dflash2` n=7 | 524,288 | 10,589 / 4,702 | 336.2 / 391.6 | $1.31 | [deploy](recipes/g4-full.md#g4-full-nanbeige43-3b-q80-dflash2-nanbeige43-3b) |
| GCE `g4-48` | llama.cpp | Nemotron-3.5-Super-VL 120B | 13.6 | Yes | `NVFP4` 77.7 GB | `draft-lilicorr` n=3 | **1,048,576** | 3,966 / 4,231 | 146.1 / 167.7 | $3.06 | [deploy](recipes/g4-full.md#g4-full-nemotron35-super-120b-nemotron-35-super-vl-120b) |
| GCE `g4-48` | llama.cpp | Gemma-4-31B-it-QAT | 4.4 | Yes | `UD-Q4_K_XL` 17.3 GB | `draft-mtp` n=4 | 262,144 | 3,750 / 2,580 | 181.4 / 190.2 | $2.70 | [deploy](recipes/g4-full.md#g4-full-gemma4-31b-qat-gemma-4-31b-it-qat) |
| GCE `g4-48` | llama.cpp | Gemma-4-26B-A4B-it-QAT | 4.0 | Yes | `UD-Q4_K_XL` 14.3 GB | `draft-mtp` n=4 | 262,144 | **12,671** / 10,387 | **433.1** / 476.5 | $1.08 | [deploy](recipes/g4-full.md#g4-full-gemma4-26b-a4b-gemma-4-26b-a4b-it-qat) |
| GCE `g4-48` | llama.cpp | Ornith-1.5-122B | - | Yes | `UD-Q4_K_XL` 79.7 GB | none | 262,144 | 4,830 / 4,504 | 111.6 / 111.6 | $4.60 | [deploy](recipes/g4-full.md#g4-full-ornith15-122b-ornith-15-122b) |

### A100 40 GB (GCE `a2-highgpu-1g`, $2.20/h Spot, $3.67/h OD)

| Model | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | $/M Spot | Recipe |
| --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: | --- |
| Muse-Glimmer-1.5-30B | **34.0** | No | `UD-Q4_K_XL` 15.7 GB | `draft-dflash2` n=15 | **1,048,576** | 1,431 / 1,361 | **162.4** / **162.8** | **$3.76** | [notes.md](notes.md) |
| Qwen4-35B-A3B | 25.0 | Yes | `UD-Q4_K_XL` 24.7 GB + Engram CPU | `draft-mtp` n=2 | 705,280 | **3,372** / **3,290** | 134.6 / 141.1 | $4.34 | [notes.md](notes.md) |
| Qwen3.8-27B | 20.1 | Yes | `UD-Q4_K_XL` 16.4 GB | `draft-mtp` n=4 | 262,144 | 1,153 / 1,074 | 106.8 / 118.8 | $5.15 | [notes.md](notes.md) |
| Inkling-2-Mini | 20.1 | Yes | `UD-Q8_K_XL` 21.3 GB | `draft-dspark` n=3 | **1,048,576** | 1,540 / 1,404 | 89.6 / 89.6 | $6.83 | [notes.md](notes.md) |

## Image, video, speech, and music benchmarks

We benchmark image, video, speech, and music generation with PyTorch 2.11 (`cu128`) and `diffusers` using one warmup pass followed by two to five timed passes. Full commands live in [recipes/media.md](recipes/media.md) and raw JSON outputs live in `results/media/`.

### Image generation (1024x1024)

| Model | Engine | AA-Image Elo | Edit | NVIDIA GPU (GCP SKU) | Steps | sec/img | imgs/hr | Peak VRAM | Lowest $/1k imgs |
| --- | --- | ---: | :---: | --- | ---: | ---: | ---: | ---: | ---: |
| MiniMax-H3-Image (GGUF Q4) | sd.cpp | **1065** | Yes | RTX PRO 6000 x1/2 (`g4-24` Spot) | 6 | 5.31 | 678 | 33.5 GB | **$1.57** |
| MiniMax-H3-Image (GGUF Q4) | sd.cpp | **1065** | Yes | RTX PRO 6000 x1/4 (`g4-12` Spot) | 6 | 56.41 | 64 | 19.0 GB | $8.33 |
| MiniMax-H3-Image (GGUF Q2) | sd.cpp | **1065** | Yes | L4 (`g2-8` Spot) | 6 | 106.77 | 34 | 18.0 GB | $15.16 |
| Qwen-Image-2.1-Turbo | diffusers | 1064 | Yes | RTX PRO 6000 x1 (`g4-48` Spot) | 8 | 2.03 | 1,771 | 36.8 GB | **$1.04** |
| Qwen-Image-2.1-Turbo (GGUF Q4) | sd.cpp | 1064 | Yes | RTX PRO 6000 x1 (`g4-48` Spot) | 8 | 2.83 | 1,272 | 9.9 GB | $1.45 |
| Qwen-Image-2.1-Turbo (GGUF Q4) | sd.cpp | 1064 | Yes | RTX PRO 6000 x1/4 (`g4-12` Spot) | 8 | 10.60 | 340 | 9.9 GB | $1.56 |
| Qwen-Image-2.1-Turbo (GGUF Q4) | sd.cpp | 1064 | Yes | RTX PRO 6000 x1/2 (`g4-24` Spot) | 8 | 7.38 | 488 | 9.9 GB | $2.18 |
| Qwen-Image-2.1-Turbo (GGUF Q4) | sd.cpp | 1064 | Yes | L4 (`g2-8` Spot) | 8 | 24.05 | 150 | 9.9 GB | $3.41 |
| FLUX.3 Image Klein (GGUF Q4) | sd.cpp | 1039 | Yes | RTX PRO 6000 x1 (`g4-48` Spot) | 4 | 1.04 | 3,462 | 6.5 GB | **$0.53** |
| FLUX.3 Image Klein (GGUF Q4) | sd.cpp | 1039 | Yes | RTX PRO 6000 x1/4 (`g4-12` Spot) | 4 | 4.08 | 882 | 6.5 GB | $0.60 |
| FLUX.3 Image Klein (GGUF Q4) | sd.cpp | 1039 | Yes | RTX PRO 6000 x1/2 (`g4-24` Spot) | 4 | 3.42 | 1,053 | 6.5 GB | $1.01 |
| FLUX.3 Image Klein (GGUF Q4) | sd.cpp | 1039 | Yes | L4 (`g2-8` Spot) | 4 | 7.97 | 452 | 6.5 GB | $1.13 |
| FLUX.3 Image Klein (GGUF Q4) | sd.cpp | 1039 | Yes | T4 (`n1-4` Spot) | 4 | 23.42 | 154 | 6.5 GB | $2.06 |
| Z-Image-Turbo (GGUF Q4) | sd.cpp | 936 | No | T4 (`n1-4` Spot) | 8 | 45.58 | 79 | 6.0 GB | $4.01 |
| FLUX.2-klein-4B | diffusers | 931 | Yes | RTX PRO 6000 x1 (`g4-48` Spot) | 4 | **0.66** | **5,422** | 17.3 GB | **$0.34** |
| FLUX.2-klein-4B | diffusers | 931 | Yes | RTX PRO 6000 x1/4 (`g4-12` Spot) | 4 | 2.51 | 1,432 | 17.3 GB | $0.37 |
| FLUX.2-klein-4B (GGUF Q4) | sd.cpp | 931 | Yes | T4 (`n1-4` Spot) | 4 | 19.94 | 181 | 5.5 GB | $1.76 |

### Video generation (5s clips)

Applying 4-step distribution distillation (`lightx2v/Wan2.2-Distill-Loras`, `guidance_scale=1.0`, matching `arXiv:2609.32518`) reduces 27B MoE Wan 2.2 A14B generation time from 351.1 s (30 steps) to 27.4 s (4 steps), a 12.8x speedup on the same GPU.

| Model | Engine | Output | Steps | I2V | NVIDIA GPU (GCP SKU) | sec/clip | clips/hr | Peak VRAM | Lowest $/clip | Lowest $/min video |
| --- | --- | --- | ---: | :---: | --- | ---: | ---: | ---: | ---: | ---: |
| Wan 2.1 1.3B CausVid | diffusers+causvid | 832x480 16fps | 4 | No | RTX PRO 6000 x1/2 (`g4-24` Spot) | **17.6** | **204.1** | 15.0 GB | **$0.005** | **$0.06** |
| Wan 2.1 1.3B CausVid | diffusers+causvid | 832x480 16fps | 4 | No | RTX PRO 6000 x1/4 (`g4-12` Spot) | 36.4 | 99.0 | 15.0 GB | $0.005 | $0.06 |
| Wan 2.1 1.3B CausVid | diffusers+causvid | 832x480 16fps | 4 | No | L4 (`g2-8` Spot) | 49.1 | 73.4 | 15.0 GB | $0.007 | $0.08 |
| Wan 2.2 A14B LightX2V | diffusers+lightx2v | 832x480 16fps | 4 | No | RTX PRO 6000 x1 (`g4-48` Spot) | **27.4** | **131.5** | 67.9 GB | $0.014 | $0.17 |
| Wan 2.2 A14B LightX2V | diffusers+lightx2v | 1280x720 16fps | 4 | No | RTX PRO 6000 x1 (`g4-48` Spot) | 93.8 | 38.4 | 72.4 GB | $0.048 | $0.57 |
| Wan 2.2 TI2V 5B | diffusers | 1280x704 24fps | 30 | Yes | RTX PRO 6000 x1 (`g4-48` Spot) | 143.6 | 25.1 | 26.5 GB | $0.074 | $0.88 |
| Wan 2.2 TI2V 5B | diffusers | 1280x704 24fps | 30 | Yes | RTX PRO 6000 x1/4 (`g4-12` Spot) | 577.5 | 6.2 | 14.6 GB | $0.085 | $1.02 |
| Wan 2.2 TI2V 5B | diffusers | 1280x704 24fps | 30 | Yes | L4 (`g2-8` Spot) | 885.7 | 4.1 | 14.6 GB | $0.126 | $1.50 |
| Wan 2.2 A14B (baseline) | diffusers | 832x480 16fps | 30 | No | RTX PRO 6000 x1 (`g4-48` Spot) | 351.1 | 10.3 | 67.9 GB | $0.180 | $2.15 |
| HunyuanVideo 1.5 (8.3B) | diffusers | 832x480 16fps | 30 | No | RTX PRO 6000 x1 (`g4-48` Spot) | 448.2 | 8.0 | 40.7 GB | $0.230 | $2.72 |

### Speech (TTS) and music generation

| Model | Type | Speech Elo | NVIDIA GPU (GCP SKU) | Speed (RTF) | Peak VRAM | Lowest $/1M chars | Lowest $/hr audio |
| --- | --- | ---: | --- | ---: | ---: | ---: | ---: |
| Phonon 31M | TTS | **1108** | RTX PRO 6000 x1/2 (`g4-24` Spot) | **15.38x** | **0.07 GB** | **$1.05** | **$0.069** |
| Phonon 31M | TTS | **1108** | RTX PRO 6000 x1/4 (`g4-12` Spot) | 6.9x | **0.07 GB** | $1.12 | $0.077 |
| Phonon 31M | TTS | **1108** | T4 (`n1-4` Spot) | 2.90x | **0.08 GB** | $1.68 | $0.109 |
| Phonon 31M | TTS | **1108** | L4 (`g2-8` Spot) | 3.19x | **0.07 GB** | $2.40 | $0.160 |
| Phonon 31M | TTS | **1108** | RTX PRO 6000 x1 (`g4-48` Spot) | 5.3x | **0.07 GB** | $5.07 | $0.349 |
| OmniVoice (600+ lang) | TTS (Clone) | - | RTX PRO 6000 x1/4 (`g4-12` Spot) | 18.12x | 2.15 GB | **$0.52** | **$0.029** |
| OmniVoice (600+ lang) | TTS (Clone) | - | RTX PRO 6000 x1/2 (`g4-24` Spot) | **32.98x** | 2.16 GB | $0.57 | $0.032 |
| OmniVoice (600+ lang) | TTS (Clone) | - | T4 (`n1-4` Spot) | 6.54x | 2.11 GB | $0.85 | $0.049 |
| OmniVoice (600+ lang) | TTS (Clone) | - | L4 (`g2-8` Spot) | 7.72x | 2.11 GB | $1.16 | $0.066 |
| Kokoro 82M | TTS | 1060 | RTX PRO 6000 x1/4 (`g4-12` Spot) | 112.6x | 0.8 GB | **$0.09** | **$0.005** |
| Kokoro 82M | TTS | 1060 | RTX PRO 6000 x1 (`g4-48` Spot) | **289.6x** | 0.8 GB | $0.12 | $0.006 |
| Kokoro 82M | TTS | 1060 | L4 (`g2-8` Spot) | 85.6x | 0.8 GB | $0.11 | $0.006 |
| Kokoro 82M | TTS | 1060 | T4 (`n1-4` Spot) | 44.4x | 0.8 GB | $0.14 | $0.007 |
| Chatterbox | TTS (Clone) | 1023 | RTX PRO 6000 x1/4 (`g4-12` Spot) | 2.89x | 3.2 GB | $2.41 | $0.184 |
| Chatterbox | TTS (Clone) | 1023 | RTX PRO 6000 x1 (`g4-48` Spot) | 4.58x | 3.2 GB | $5.42 | $0.404 |
| Qwen3-TTS 1.7B | TTS (Clone) | 932 | RTX PRO 6000 x1/4 (`g4-12` Spot) | 1.48x | 4.3 GB | $6.02 | $0.359 |
| ACE-Step 3.5B | Music (60s) | - | RTX PRO 6000 x1/4 (`g4-12` Spot) | 10.45x | 8.5 GB | - | **$0.051** |
| ACE-Step 3.5B | Music (60s) | - | RTX PRO 6000 x1 (`g4-48` Spot) | **30.03x** | 8.5 GB | - | $0.061 |
| ACE-Step 3.5B | Music (60s) | - | L4 (`g2-8` Spot) | 8.54x | 8.5 GB | - | $0.060 |

## Jina AI models

We benchmark 32 Jina AI configurations across five GPU tiers over the Jina HTTP contract at `http://127.0.0.1:8080`. Embeddings run at 8 concurrent 32-document batches and `tok/s` counts `usage.prompt_tokens`. Reranking runs 32-document lists of 50-token documents at concurrency 1. OCR runs a fixed 64-page `olmOCR-bench` slice at 1288px longest edge with the model-card eval prompt, `temperature=0.0`, `repetition_penalty=1.05`, and FastMTP K=3. Decision runs an 8-question pack over a 1,000-token state at concurrency 8. Raw JSON outputs live in `results/jina/` and full deploy commands live in [recipes/jina.md](recipes/jina.md).

GGUF recipes run `llama.cpp` built by `jina/build_gguf_bins.sh`: `jina-ai/llama.cpp` `feat-v5-omni` `llama-server` for embeddings, and `littlewine/llama.cpp` `qwen3-swa` with a persistent `libjina_rerank.so` bridge for `jina/serve_reranker_gguf.py`.

### Multimodal embeddings

| Model | 5-Bench | MTEB | GPU (GCP SKU) | Dtype | Optimization | tok/s | Peak VRAM | Lowest $/1M tok | Recipe |
| --- | ---: | ---: | --- | --- | --- | ---: | ---: | ---: | --- |
| jina-embeddings-v5.1-omni-small | 56.2 | 67.1 | RTX PRO 6000 ×¼ (`GCE g4-12`) | bfloat16 | cu128 + merged retrieval adapter + dynamic batch + base64 | 21,727.6 | 15.27 GB | $0.0068 | `g4-quarter-jina-embed-v51-small-merged` |
| jina-embeddings-v5.1-omni-small | 56.2 | 67.1 | T4 (`GCE n1`) | float16 | FP16 sdpa + dynamic batch + base64 | 8,775.8 | 13.84 GB | $0.0100 | `t4-jina-embed-v51-small` |
| jina-embeddings-v5.1-omni-small | 56.2 | 67.1 | RTX PRO 6000 ×¼ (`GCE g4-12`) | bfloat16 | cu128 + dynamic batch + base64 | 11,307.1 | 16.74 GB | $0.0131 | `g4-quarter-jina-embed-v51-small` |
| jina-embeddings-v5.1-omni-small | 56.2 | 67.1 | RTX PRO 6000 ×½ (`GCE g4-24`) | bfloat16 | BF16 sdpa + dynamic batch + base64 | 22,614.7 | 17.96 GB | $0.0131 | `g4-half-jina-embed-v51-small` |
| jina-embeddings-v5.1-omni-small | 56.2 | 67.1 | L4 (`GCE g2`) | bfloat16 | BF16 sdpa + dynamic batch + base64 | 8,607.4 | 16.47 GB | $0.0165 | `l4-jina-embed-v51-small` |
| jina-embeddings-v5.1-omni-small | 56.2 | 67.1 | RTX PRO 6000 ×½ (`GCE g4-24`) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 20,718.5 | 7.62 GB | $0.0142 | `g4-half-jina-embed-v51-small-gguf-q8-0` |
| jina-embeddings-v5.1-omni-small | 56.2 | 67.1 | RTX PRO 6000 ×¼ (`GCE g4-12`) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 15,318.2 | 7.47 GB | $0.0096 | `g4-quarter-jina-embed-v51-small-gguf-q8-0-np4` |
| jina-embeddings-v5.1-omni-small | 56.2 | 67.1 | L4 (`GCE g2`) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 8,846.3 | 7.51 GB | $0.0160 | `l4-jina-embed-v51-small-gguf-q8-0` |
| jina-embeddings-v5.1-omni-nano | 53.3 | 65.5 | RTX PRO 6000 ×¼ (`GCE g4-12`) | bfloat16 | cu128 + merged retrieval adapter + dynamic batch + base64 | 92,440.7 | 7.80 GB | **$0.0016** | `g4-quarter-jina-embed-v51-nano-merged` |
| jina-embeddings-v5.1-omni-nano | 53.3 | 65.5 | T4 (`GCE n1`) | float16 | FP16 sdpa + dynamic batch + base64 | 31,065.6 | 8.06 GB | $0.0028 | `t4-jina-embed-v51-nano` |
| jina-embeddings-v5.1-omni-nano | 53.3 | 65.5 | RTX PRO 6000 ×¼ (`GCE g4-12`) | bfloat16 | cu128 + dynamic batch + base64 | 37,288.0 | 10.13 GB | $0.0040 | `g4-quarter-jina-embed-v51-nano` |
| jina-embeddings-v5.1-omni-nano | 53.3 | 65.5 | L4 (`GCE g2`) | bfloat16 | BF16 sdpa + dynamic batch + base64 | 32,140.5 | 9.49 GB | $0.0044 | `l4-jina-embed-v51-nano` |
| jina-embeddings-v5.1-omni-nano | 53.3 | 65.5 | RTX PRO 6000 ×½ (`GCE g4-24`) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | **135,810.6** | 0.97 GB | $0.0022 | `g4-half-jina-embed-v51-nano-gguf-q8-0` |
| jina-embeddings-v5.1-omni-nano | 53.3 | 65.5 | RTX PRO 6000 ×¼ (`GCE g4-12`) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 86,871.0 | 0.82 GB | $0.0017 | `g4-quarter-jina-embed-v51-nano-gguf-q8-0-np4` |
| jina-embeddings-v5.1-omni-nano | 53.3 | 65.5 | L4 (`GCE g2`) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 63,742.5 | 0.85 GB | $0.0022 | `l4-jina-embed-v51-nano-gguf-q8-0` |
| jina-embeddings-v5.1-omni-nano | 53.3 | 65.5 | T4 (`GCE n1`) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 29,879.1 | 0.75 GB | $0.0029 | `t4-jina-embed-v51-nano-gguf-q8-0` |

The `g4-half` nano GGUF Q8_0 recipe is the fastest embedding configuration at 135,810.6 tok/s, 0.97 GiB VRAM, minimum cosine 0.999582, 47% above the 92,440.7 tok/s PyTorch merged recipe. On L4 the same Q8_0 GGUF reaches 63,742.5 tok/s, 2.0x PyTorch L4 with 11x less VRAM at 0.85 GiB against 9.49 GiB.

### Listwise reranking

| Model | BEIR | MIRACL | GPU (GCP SKU) | Dtype | pairs/s 50t | pairs/s 256t | pairs/s 500t | Peak VRAM | Lowest $/1M pairs | Recipe |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | --- |
| jina-reranker-v3.5 | 63.2 | 74.1 | RTX PRO 6000 ×¼ (`GCE g4-12`) | bfloat16 | 298.86 | 41.71 | 13.79 | 9.83 GB | **$0.4939** | `g4-quarter-jina-reranker-v35` |
| jina-reranker-v3.5 | 63.2 | 74.1 | RTX PRO 6000 ×½ (`GCE g4-24`) | bfloat16 | **556.16** | 90.32 | 28.16 | 9.99 GB | $0.5308 | `g4-half-jina-reranker-v35` |
| jina-reranker-v3.5 | 63.2 | 74.1 | L4 (`GCE g2`) | bfloat16 | 234.29 | 35.40 | 11.83 | 9.88 GB | $0.6058 | `l4-jina-reranker-v35` |
| jina-reranker-v3.5 | 63.2 | 74.1 | T4 (`GCE n1`) | float16 | 50.75 | 5.09 | 0.00 | 13.24 GB | $1.7345 | `t4-jina-reranker-v35-fp16` |
| jina-reranker-v3.5 | 63.2 | 74.1 | RTX PRO 6000 ×½ (`GCE g4-24`) | BF16 | 458.60 | 67.76 | 20.57 | 11.24 GB | $0.6437 | `g4-half-jina-reranker-v35-gguf-bf16` |
| jina-reranker-v3.5 | 63.2 | 74.1 | RTX PRO 6000 ×¼ (`GCE g4-12`) | BF16 | 276.07 | 44.41 | 13.50 | 11.10 GB | $0.5347 | `g4-quarter-jina-reranker-v35-gguf-bf16` |
| jina-reranker-v3.5 | 63.2 | 74.1 | T4 (`GCE n1`) | Q8_0 | 87.74 | 12.51 | 1.78 | 7.10 GB | $1.0033 | `t4-jina-reranker-v35-gguf-q8-0` |

On T4, GGUF Q8_0 raises 50-token throughput to 87.74 pairs/s from 50.75 in PyTorch FP16, +73%, and 19.61 in stock PyTorch BF16, 4.47x, while unlocking 500-token and 29K-token requests in 7.10 GiB VRAM. On `g4-quarter`, BF16 GGUF reaches 44.41 pairs/s at 256 tokens against 41.71 in PyTorch.

### Document OCR

| Model | olmOCR-Bench | OmniDocBench | GPU (GCP SKU) | Optimization | Conc | pages/s | Out tok/s | p50 s/page | Peak VRAM | Lowest $/1k pages | Recipe |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| jina-ocr-v1 | 83.4 | 91.1 | RTX PRO 6000 ×1 (`GCE g4-48`) | FastMTP K=3 + 64 seqs | 64 | **4.619** | 4373.0 | 6.84 | 85.93 GB | **$0.1111** | `g4-full-jina-ocr-v1-fastmtp` |
| jina-ocr-v1 | 83.4 | 91.1 | RTX PRO 6000 ×¼ (`GCE g4-12`) | FastMTP K=3 + 32 seqs | 32 | 1.122 | 1063.5 | 18.95 | 21.99 GB | $0.1316 | `g4-quarter-jina-ocr-v1-fastmtp-c32` |
| jina-ocr-v1 | 83.4 | 91.1 | RTX PRO 6000 ×½ (`GCE g4-24`) | FastMTP K=3 + 64 seqs | 32 | 2.186 | 2072.9 | 9.62 | 44.17 GB | $0.1351 | `g4-half-jina-ocr-v1-fastmtp` |
| jina-ocr-v1 | 83.4 | 91.1 | L4 (`GCE g2`) | FastMTP K=3 + 32 seqs | 16 | 0.617 | 584.6 | 18.84 | 21.07 GB | $0.2301 | `l4-jina-ocr-v1-fastmtp` |

### Decision model

| Model | Decision Idx | Security | Quant | GPU (GCP SKU) | Context | q/s | 1q q/s | p50 ms | Peak VRAM | Lowest $/1M q | Recipe |
| --- | ---: | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| jina-decision-v1 | 69.6 | 82.2 | NVFP4 | RTX PRO 6000 ×¼ (`GCE g4-12`) | 32,768 | 110.61 | 46.28 | 573.1 | 22.13 GB | **$1.3345** | `g4-quarter-jina-decision-v1-nvfp4` |
| jina-decision-v1 | 69.6 | 82.2 | NVFP4 | RTX PRO 6000 ×½ (`GCE g4-24`) | 65,536 | 216.67 | 76.49 | 294.9 | 45.46 GB | $1.3625 | `g4-half-jina-decision-v1-nvfp4` |
| jina-decision-v1 | 69.6 | 82.2 | NVFP4 | RTX PRO 6000 ×1 (`GCE g4-48`) | 262,144 | **303.29** | 113.20 | 211.7 | 90.33 GB | $1.6926 | `g4-full-jina-decision-v1-nvfp4` |
| jina-decision-v1 | 69.8 | 82.3 | BF16 | RTX PRO 6000 ×1 (`GCE g4-48`) | 32,768 | 220.44 | 80.64 | 293.9 | 89.48 GB | $2.3288 | `g4-full-jina-decision-v1-bf16` |
| jina-decision-v1 | 69.6 | 82.2 | NVFP4 | L4 (`GCE g2`) | 32,768 | 51.36 | 32.54 | 1238.3 | 22.36 GB | $2.7637 | `l4-jina-decision-v1-nvfp4-16x2048` |

### GGUF quantization parity and slot scaling

F16, BF16, and Q8_0 pass the parity bar (`min cosine >= 0.9994`, `top10 = True`, Pearson `r >= 0.9994`) while `Q4_K_M` regresses and is excluded.

| Model | Quant | Parity | Verdict |
| --- | --- | --- | --- |
| jina-embeddings-v5.1-omni-nano | F16 | min cosine 0.999907 | Pass |
| jina-embeddings-v5.1-omni-nano | Q8_0 | min cosine 0.999586 | Pass |
| jina-embeddings-v5.1-omni-nano | Q4_K_M | min cosine 0.988657 | Excluded |
| jina-embeddings-v5.1-omni-small | F16 | min cosine 0.999931 | Pass |
| jina-embeddings-v5.1-omni-small | Q8_0 | min cosine 0.999484 | Pass |
| jina-embeddings-v5.1-omni-small | Q4_K_M | min cosine 0.989240 | Excluded |
| jina-reranker-v3.5 | BF16 | top-10 order match True, Pearson r 0.999434 | Pass |
| jina-reranker-v3.5 | Q8_0 | top-10 order match True, Pearson r 0.999428 | Pass |
| jina-reranker-v3.5 | Q6_K | top-10 order match True, Pearson r 0.999418 | Pass |
| jina-reranker-v3.5 | Q4_K_M | top-10 order match False, Pearson r 0.997334 | Excluded |

Embedding throughput on `g4-quarter` with nano Q8_0 peaks at `-np 4`: slot sharing divides quadratic embedding attention across server slots.

| Server slots (`-np`) | tok/s | Peak VRAM |
| ---: | ---: | ---: |
| 1 | 57,489.6 | 0.70 GiB |
| 2 | 78,833.2 | 0.70 GiB |
| 4 | **86,871.0** | 0.82 GiB |
| 32 | 26,652.1 | 1.33 GiB |
| 64 | 15,348.1 | 2.84 GiB |

### Optimizations and verified fixes

| Change | Before | After | Evidence |
| --- | --- | --- | --- |
| FastMTP K=3 recursive eagle decoding on OCR | 3.233 pages/s on `g4-full` at concurrency 32; 0.770 pages/s on `g4-quarter` at concurrency 16 | 4.619 pages/s on `g4-full` at concurrency 64 (+42.9%); 1.122 pages/s on `g4-quarter` at concurrency 32 (+45.7%) | `serve_ocr_fastmtp.py`; 4.8% gain on L4 at fixed concurrency 16 |
| vLLM v0.35.0 `hf_config_override` shim | `TypeError: _mtp_hf_config_override() got an unexpected keyword argument 'transformers_mtp_overrides'` | FastMTP boots on `vllm/vllm-openai:v0.35.0` without editing cached Hugging Face files | `serve_ocr_fastmtp.py` wraps `SpeculativeConfig.hf_config_override` in the generated plugin |
| Blackwell `cu128` plus merged `retrieval` LoRA on embeddings | 37,288.0 tok/s on nano; 11,307.1 tok/s on `v5.1-omni-small` | 92,440.7 tok/s on nano (2.48x); 21,727.6 tok/s on small (1.92x) | `--merge-adapter retrieval`; minimum cosine 0.999875 / 0.999917, peak VRAM 10.13 to 7.80 GiB and 16.74 to 15.27 GiB |
| T4 FP16 dtype enforcement on embeddings | 1,618.7 tok/s on small; 21,786.6 tok/s on nano | 8,775.8 tok/s on small (5.42x); 31,065.6 tok/s on nano (1.43x) | Transformers 5.7 nested `text_config.dtype=bfloat16` overrode `--dtype float16`; fixed with `.to(device=..., dtype=...)` |
| T4 FP16 reranker on Turing | 19.61 pairs/s at 50 tokens per document in BF16 | 50.75 pairs/s at 50 tokens per document in FP16 (2.59x) | Pearson 0.999982, Spearman 0.998534, top-10 order match; 500-token and 29K-token requests exceed 16 GB |
| Blackwell NVFP4 with CUDA graphs on decision | 40.91 q/s on L4 NVFP4 eager at $0.51/h | 110.61 q/s on `g4-quarter` (2.70x) at $0.53/h; 216.67 q/s on `g4-half`; 303.29 q/s on `g4-full` at 262,144 context | Decision Index 69.6, Security Index 82.2; `gpu-memory-utilization` 0.93 on 24 GB and 0.94 on 48 GB and 96 GB |
| Lossless BF16 decision checkpoint | Decision Index 69.6, Security Index 82.2 in NVFP4 | Decision Index 69.8, Security Index 82.3 in BF16 at 220.44 q/s on `g4-full` | 48.1 GB checkpoint, 89.48 GiB peak VRAM, 7/8 argmax match vs NVFP4, median probability delta 0.000261 |

## References

- DFlash block-diffusion speculative decoding: [arXiv:2602.06036](https://arxiv.org/abs/2602.06036)
- DSpark confidence-scheduled speculative decoding: [arXiv:2607.05147](https://arxiv.org/abs/2607.05147)
- FP8 and NVFP4 Blackwell diffusion quantization: [arXiv:2609.21849](https://arxiv.org/abs/2609.21849), [arXiv:2604.17789](https://arxiv.org/abs/2604.17789)
- Four-step video distillation: [arXiv:2609.32518](https://arxiv.org/abs/2609.32518), [`lightx2v/Wan2.2-Distill-Loras`](https://huggingface.co/lightx2v/Wan2.2-Distill-Loras)
- GGUF image inference (`FLUX.3 Image Klein` and `Qwen-Image-2.1-Turbo`): [`leejet/stable-diffusion.cpp`](https://github.com/leejet/stable-diffusion.cpp)
- Exact NVFP4 MoE serving with per-expert GPU cache on one RTX PRO 6000: [`SSHdotCodes/mimo-v2.6-flash-pro6000`](https://github.com/SSHdotCodes/mimo-v2.6-flash-pro6000)

## Ablations

The first ablation isolates GPU architecture and speculative drafter choice on a single checkpoint, Qwen3.8-27B `UD-Q4_K_XL` with `q4_0` KV cache. Replacing the 1.37 GB MTP head with the 1.14 GB DFlash2 drafter (`draft-dflash2`, `n=7`) raises decode throughput by 16% to 51% across every tested card.

| NVIDIA GPU (GCP SKU) | Bandwidth | Lowest $/h | MTP n=4 (tok/s) | DFlash2 n=7 (tok/s) | Speedup | Lowest $/M out |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L4 (GCE `g2-standard-8`) | 300 GB/s | $0.51 | 43.5 | **50.6** | +16.3% | $2.81 |
| RTX PRO 6000 x1/4 (GCE `g4-standard-12`) | ~381 GB/s | $0.53 | 59.4 | **88.3** | +48.7% | **$1.67** |
| RTX PRO 6000 x1/2 (GCE `g4-standard-24`) | 765 GB/s | $1.06 | - | **161.5** | - | $1.83 |
| RTX PRO 6000 x1/2 (Cloud Run) | 765 GB/s | $1.59 | 106.9 | **161.2** | **+50.8%** | $2.75 |
| A100 40 GB (GCE `a2-highgpu-1g`) | 2,039 GB/s | $2.20 | 118.8 | **152.6** | +28.5% | $4.01 |
| RTX PRO 6000 x1 (GCE `g4-standard-48`) | 1,524 GB/s | $1.85 | 181.5 | **244.8** | +34.9% | $2.10 |

The second ablation isolates speculative decoding gain on the remaining model families. On 320B GLM-5.3-Flash and 763B DeepSeek-V4.1-Flash-1017, built-in MTP and DSpark add 47% to 50% decode throughput on a single RTX PRO 6000.

| Model | NVIDIA GPU | No speculation (tok/s) | With speculation (tok/s) | Speedup |
| --- | --- | ---: | ---: | ---: |
| Nanbeige4.3-3B `Q6_K` | RTX PRO 6000 x1/4 | 53.1 | **171.6** (`draft-dflash2` n=7) | **+223.2%** |
| Qwen3.8-27B `UD-Q4_K_XL` | L4 24 GB | 15.7 | **50.6** (`draft-dflash2` n=7) | +222.3% |
| Muse-Glimmer-1.5-30B `UD-Q4_K_XL` | RTX PRO 6000 x1/4 | 24.2 | **77.2** (`draft-dflash2` n=15) | +219.0% |
| Nanbeige4.3-3B `Q4_K_M` | RTX PRO 6000 x1/4 | 65.5 | **199.5** (`draft-dflash2` n=7) | +204.6% |
| Nanbeige4.3-3B `Q4_K_M` | L4 24 GB | 55.0 | **139.0** (`draft-dflash2` n=7) | +152.7% |
| Nanbeige4.3-3B `Q4_K_M` | RTX PRO 6000 x1 | 216.7 | **497.8** (`draft-dflash2` n=7) | +129.7% |
| Qwen4-35B-A3B `UD-IQ4_XS` | RTX PRO 6000 x1/4 | 78.6 | **127.8** (`draft-mtp` n=2) | +62.6% |
| Ling-3.3-flash `IQ1_M` | RTX PRO 6000 x1 | 36.3 | **55.5** (`draft-dspark` n=5) | +52.9% |
| GLM-5.3-Flash 320B `UD-IQ1_S` | RTX PRO 6000 x1 | 86.1 | **129.1** (`draft-mtp` n=2) | +50.0% |
| DeepSeek-V4.1-Flash 763B `UD-IQ1_S` | RTX PRO 6000 x1 | 51.6 | **76.0** (`draft-dspark` n=2) | +47.3% |
| Inkling-2-Mini `UD-Q4_K_XL` | L4 24 GB | 44.9 | **58.8** (`draft-dspark` n=3) | +31.0% |

At 148,801 tokens filled in KV cache (`bench/longctx.py`, Qwen3.8-27B `UD-Q4_K_XL` with MTP), decode throughput drops from 106.9 to 69.8 tok/s on Cloud Run RTX PRO 6000 x1/2 and from 180.9 to 119.7 tok/s on Cloud Run RTX PRO 6000 x1, a 34% reduction on both tiers.

## Deployment

Every VM tier deploys through `scripts/deploy-vm.sh` and serves through `scripts/serve.sh`. The script automates zone fallback, ECC disabling on discrete GPUs, NVIDIA GRID vGPU driver (`580.159.03`) plus CUDA 12 runtime registration on fractional G4 instances (`g4-standard-12` and `g4-standard-24`), and four-way NVMe RAID0 mounting on `g4-standard-48`.

```bash
# Inspect all 215 verified recipes
python3 bench/summarize.py --catalog

# Highest AA v5: Ling-3.3-flash (AA 41, Vision, 56 tok/s, $9.25/M) on RTX PRO 6000 x1
NAME=lbhp-g4 TIER=g4-full PROV=SPOT \
MODELS='Xylolabs/Ling-3.3-flash-GGUF|Ling-3.3-flash-IQ1_M-*.gguf mmproj-Ling-3.3-flash-F16.gguf dspark-Ling-3.3-flash-Q4_K_M.gguf|ling33' \
bash scripts/deploy-vm.sh
# Run the recipe's setup_cmd on the VM first to build the XylolabsInc/llama.cpp ling-3.3 branch
HOST=<vm-ip> RECIPE=g4-full-ling33-flash-iq1m bash scripts/serve.sh

# Previous highest AA v5: DeepSeek-V4.1-Flash-1214 (AA 38, Vision, 82 tok/s, $6.25/M) on RTX PRO 6000 x1
NAME=ds41-1214 TIER=g4-full PROV=SPOT \
MODELS='unsloth/DeepSeek-V4.1-Flash-1214-GGUF|UD-IQ1_S/* *dspark-DeepSeek-V4.1-Flash-1214-Q8_0.gguf|ds41-1214' \
bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-full-ds41-1214 bash scripts/serve.sh

# Cheapest AA 15 frontier: Nanbeige4.3-3B (AA 15, 200 tok/s, $0.74/M, DFlash2) on RTX PRO 6000 x1/4
NAME=nb3b-q TIER=g4-quarter PROV=SPOT \
MODELS=$'Nanbeige/Nanbeige4.3-3B-GGUF|Nanbeige4.3-3B-Q4_K_M.gguf|nanbeige43-3b\nNanbeige/Nanbeige4.3-3B-Dflash2|*.json *.safetensors|nanbeige43-3b-dflash2\nNanbeige/Nanbeige4.3-3B|*.json tokenizer*|nanbeige43-3b-meta' \
bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-quarter-nanbeige43-3b-q4km-dflash2 bash scripts/serve.sh

# Best value under $1/h: Qwen4-35B-A3B (AA 25, Vision, 128 tok/s, $1.16/M) on RTX PRO 6000 x1/4
NAME=qwen4-q TIER=g4-quarter PROV=SPOT \
MODELS='unsloth/Qwen4-35B-A3B-GGUF|UD-IQ4_XS/* mmproj-F16.gguf|qwen4-35b-a3b' \
bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-quarter-qwen4-35b-a3b-iq4xs bash scripts/serve.sh

# Best intelligence per dollar: Qwen3.8-Flash-Next 125B (AA 28, Vision, 170 tok/s, $1.74/M) on RTX PRO 6000 x1/2
NAME=flashnext-h TIER=g4-half PROV=SPOT \
MODELS='unsloth/Qwen3.8-Flash-Next-GGUF|UD-IQ1_S/* *mtp-Qwen3.8-Flash-Next-shared-Q8_0.gguf mmproj-F16.gguf|flashnext' \
bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-half-flashnext-iq1s bash scripts/serve.sh

# Previous 763B baseline: DeepSeek-V4.1-Flash-1017 (AA 32, Vision, 76 tok/s, $6.75/M) on RTX PRO 6000 x1
NAME=ds41-1gpu TIER=g4-full PROV=SPOT \
MODELS='unsloth/DeepSeek-V4.1-Flash-1017-GGUF|UD-IQ1_S/* *dspark-DeepSeek-V4.1-Flash-1017-Q8_0.gguf|ds41-flash' \
bash scripts/deploy-vm.sh
HOST=<vm-ip> RECIPE=g4-full-ds41-flash bash scripts/serve.sh

# Serverless Cloud Run RTX PRO 6000 x1/2 ($1.59/h active, scales to zero)
scripts/g beta run services replace cloudrun/services/half-qwen4-35b-a3b.yaml --region=us-central1
scripts/g beta run services replace cloudrun/services/half-gemma4-26b.yaml --region=us-central1
```

### Tear down

Delete the VM or Cloud Run service as soon as the probe, benchmark, or serving task ends, including on failure. `get_recipe` returns the matching `teardown_cmd` and sets `teardown_required: true`, and the MCP server instructions tell the agent to run it. One VM per task; delete before provisioning another.

```bash
# GCE VM
gcloud compute instances delete "$NAME" --project="$GCP_PROJECT" --zone="$GCP_ZONE" --quiet
# Cloud Run service
gcloud run services delete "$SERVICE_NAME" --project="$GCP_PROJECT" --region="$GCP_REGION" --quiet
```

Flex-Start VMs self-delete after `MAX_RUN` (default 4h), Spot VMs only stop when preempted and keep billing for the boot disk, and standard/on-demand VMs run until deleted. The Cloud Run manifests in `cloudrun/services/` pin `minScale: '1'` for benchmarking and bill continuously until deleted; MCP-rendered YAML uses `minScale: '0'` so it scales to zero when idle.

## Model supply-chain scan

`scripts/scan-gguf.sh` scans every Hugging Face repository referenced by `recipes/*.md`, `README.md`, and the GGUF entries in `catalog.json` media recipes for bytes appended after the last GGUF tensor and for poisoned chat templates with [`gguf-radar`](https://github.com/Root0ne/gguf-radar) `0.2.8` (`pip install gguf-radar==0.2.8`). It reads only GGUF headers, file tails, and template metadata through HTTP Range requests, so model weights are not downloaded; small metadata-only first shards that `gguf-radar` 0.2.8 rejects with HTTP 416 are downloaded to a temporary directory and scanned locally instead. A Hugging Face scan returns `INCOMPLETE` when nothing is found because the weights are not checked, `SUSPICIOUS` or `MALICIOUS` with exit code 2 on a finding, and `ERROR` with exit code 1 when a target cannot be read. Set `HF_TOKEN` for gated repositories and higher rate limits.

```bash
scripts/scan-gguf.sh
scripts/scan-gguf.sh --workers 16 --json gguf-radar-report.json
```

The 2026-12-27 run covered 40 referenced repositories (38 GGUF repositories, including the five image GGUF repositories referenced by `recipes/media.md`, plus two safetensors-only Nanbeige repositories) and 1,290 GGUF and template files. Four GGUF shards each carried 6,144,182,800 bytes past the end of their last tensor, 24,576,731,200 bytes in total, all in unused quants of the two DeepSeek-V4.1-Flash repositories:

```text
unsloth/DeepSeek-V4.1-Flash-1017-GGUF/UD-Q3_K_XL/DeepSeek-V4.1-Flash-1017-UD-Q3_K_XL-00008-of-00008.gguf
unsloth/DeepSeek-V4.1-Flash-1017-GGUF/UD-Q4_K_XL/DeepSeek-V4.1-Flash-1017-UD-Q4_K_XL-00008-of-00009.gguf
unsloth/DeepSeek-V4.1-Flash-1017-GGUF/UD-Q8_K_XL/DeepSeek-V4.1-Flash-1017-UD-Q8_K_XL-00008-of-00009.gguf
unsloth/DeepSeek-V4.1-Flash-1214-GGUF/UD-Q8_K_XL/DeepSeek-V4.1-Flash-1214-UD-Q8_K_XL-00008-of-00009.gguf
```

The `UD-Q4_K_XL` and `UD-Q8_K_XL` shard 8 files in `DeepSeek-V4.1-Flash-1017-GGUF` are byte-identical (`xetHash 1f0f6d47749111e9f596684c83ba014ccacc792b40320e720dcce9cd685eae5e`) despite different quantization directories. The deployed recipes use only `UD-IQ1_S`, which is unaffected. No file produced a critical chat-template finding; the 102 `SUSPICIOUS` file results come from `HIGH`-severity `conditional_logic_bomb` and `fabricated_turn` template heuristics on the vendors' own templates. The 53 metadata-only first shards that `gguf-radar` 0.2.8 rejects with HTTP 416 were scanned locally by the script and had no trailing overlay or critical template finding.

## Repository layout

| Path | Contents |
| --- | --- |
| `catalog.json` | Index of all 215 verified recipes across LLM, image, video, audio, and Jina AI, validated by `python3 bench/summarize.py --validate` |
| `recipes/` | Per-tier playbooks (`t4.md`, `l4.md`, `g4-quarter.md`, `g4-half.md`, `cloudrun-half.md`, `g4-full.md`, `cloudrun-full.md`), `media.md`, and `jina.md` |
| `scripts/deploy-vm.sh` | Unified GCE VM deployer for T4, L4, G4 fractional, G4 full, and A100 (auto-converts DFlash2 safetensors drafters to GGUF) |
| `scripts/convert-dflash2.sh` | Converts Hugging Face DFlash2 safetensors drafters (e.g. `Nanbeige/Nanbeige4.3-3B-Dflash2`) to quantized GGUF |
| `scripts/serve.sh` | Starts `llama-server` on a provisioned VM from a `catalog.json` recipe ID |
| `scripts/stage-cpu.sh` | Stages GGUF weights into `gs://jinaai-dev-lbhp-weights` from a CPU VM |
| `scripts/scan-gguf.sh` | Scans every Hugging Face repository referenced by `recipes/*.md`, `README.md`, and `catalog.json` media entries for trailing GGUF payloads and poisoned chat templates with `gguf-radar` |
| `cloudrun/services/` | Thirteen ready-to-apply Cloud Run YAML manifests |
| `jina/` | Self-contained servers for Jina AI models: `serve_transformers.py`, `serve_ocr_fastmtp.py`, `serve_decision.py`, `setup_docker.sh`, `jina_rerank_bridge.cpp`, `serve_reranker_gguf.py`, and `build_gguf_bins.sh` |
| `bench/` | `bench.py`, `bench_jina.py`, `longctx.py`, `run.py`, `summarize.py`, and sweep configs |
| `results/` | Raw JSON outputs and server logs for all 125 LLM, 58 media, and 32 Jina AI benchmark runs; Jina JSONs live in `results/jina/` |
| `mcp/` | Cloudflare Worker Streamable HTTP MCP server deployed at `https://mcp.hanxiao.io/low-budget` |
| `assets/` | Minimalist `social-banner.png`, `social-banner.svg`, and `pareto-frontier.svg` |
| `notes.md` | Billing SKUs, G4 driver configuration, model inventory, and measurement protocol |
