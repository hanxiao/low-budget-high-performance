# Notes: pricing, stock, drivers, models, and measurement

## Machine catalogue, December 2026, us-central1

Prices are verified against the Google Cloud Billing SKU API (`services/6F81-5844-456A` Compute Engine and `152E-C115-5142` Cloud Run) for Iowa (`us-central1`). All SKUs below carry `effectiveTime: 2026-12-28T08:00:00Z`; the 2026-12-28 refresh raised the N1 Spot core and RAM rates, the G4 Spot core and RAM rates, and the G4 1/8 vGPU Spot rate, moving T4 Spot from $0.312/h to $0.317/h, G4 x1/4 from $0.513/h to $0.531/h, G4 x1/2 from $1.026/h to $1.063/h, and G4 x1 from $1.785/h to $1.848/h while leaving every other tier unchanged. The 2026-12-21 refresh had moved the T4 Spot total from $0.307/h to $0.312/h. The 2026-12-19 refresh updated the A100 40 GB Spot total to $2.204/h (A2 Spot core and RAM rates). The 2026-12-18 refresh had replaced earlier December 1 figures (notably G4 DWS Flex-Start and G4 Spot GPU rates rose 10%). Machine vCPU and RAM are included in every total column. The catalog's `best_usd_hr` and every headline $/h and $/M figure use the lowest listed hourly rate for each configuration: Spot when available on GCE, DWS Flex-Start or on-demand when it is not, and the active rate on Cloud Run (no Spot SKU). DWS Flex-Start is non-preemptible for up to seven days at the rates above; Spot is preemptible and is the basis of the lowest-price figures.

| Machine | GPU memory | Bandwidth | Host RAM | Local SSD | On-demand $/h | DWS Flex-Start $/h | Spot $/h | Availability observed (2026-12-01/02, re-checked 2026-12-18) |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| T4 (`n1-standard-4` + 1x T4) | 16 GB | 320 GB/s | 15 GB | 0 | 0.540 | — | 0.317 | us-central1-a: immediate |
| L4 (`g2-standard-8`) | 24 GB | 300 GB/s | 32 GB | 0 | 0.854 | — | 0.511 | us-central1-a: immediate (2026-12-18) |
| G4 1/8 RTX PRO 6000 (`g4-standard-6`, vGPU) | 12 GB | ~190 GB/s | 22 GB | 0 | 0.647 | 0.356 | 0.266 | not benchmarked |
| G4 1/4 RTX PRO 6000 (`g4-standard-12`, MIG `1g.24gb`) | 24 GB | ~381 GB/s | 45 GB | 375 GiB | 1.294 | 0.712 | 0.531 | us-central1-b Flex-Start: immediate |
| G4 1/2 RTX PRO 6000 (`g4-standard-24`, vGPU) | 48 GB | ~765 GB/s | 90 GB | 750 GiB | 2.588 | 1.423 | 1.063 | us-central1-b Flex-Start: immediate |
| G4 1x RTX PRO 6000 (`g4-standard-48`, full card) | 96 GB | 1,524 GB/s | 180 GB | 1,500 GiB | 4.500 | 2.475 | 1.848 | us-central1-b Flex-Start: immediate |
| Cloud Run RTX PRO 6000 x0.5 (MIG `2g.48gb`, 10 vCPU, 40 GiB) | 47.6 GB | 765 GB/s | 40 GiB | — | 1.593 | — | — | us-central1: immediate, scales to zero |
| Cloud Run RTX PRO 6000 x1 (20 vCPU, 80 GiB) | 96 GB | 1,524 GB/s | 80 GiB | — | 3.187 | — | — | us-central1: immediate, scales to zero |
| Cloud Run L4 (4 vCPU, 16 GiB) | 24 GB | 300 GB/s | 16 GiB | — | 1.047 | — | — | us-central1: immediate |
| A100 40 GB (`a2-highgpu-1g`) | 40 GB | 2,039 GB/s | 85 GB | 0 | 3.673 | — | 2.204 | us-central1-f: immediate |
| A100 80 GB (`a2-ultragpu-1g`) | 80 GB | 2,039 GB/s | 170 GB | 0 | 5.028 | — | 2.918 | quota is 0 in this project |

Billing SKU breakdown in `us-central1` (effective 2026-12-28T08:00:00Z):
N1 predefined core $0.03161/h, RAM $0.00424/GB-h, T4 GPU $0.3500/h ($0.2100/h spot, N1 spot core $0.01779/h, RAM $0.002382/GB-h).
G2 core $0.02499/h, RAM $0.00293/GB-h, L4 GPU $0.56004/h ($0.3352/h spot, G2 spot core $0.01495/h, RAM $0.00175/GB-h).
A100 40 GB GPU $2.933908/h ($1.7603/h spot), A2 spot core $0.01897/h, RAM $0.002542/GB-h (12 cores + 85 GB + GPU = $2.204/h spot); A100 80 GB GPU $3.92808/h ($2.3568/h spot).
G4 fractional GPUs use all-inclusive bundled SKUs (`1/8 vGPU` = $0.64688/h OD, $0.355784/h DWS Flex-Start, $0.26570/h Spot; `g4-standard-12` is 2x, `g4-standard-24` is 4x).
G4 full (`g4-standard-48`) bills 48 cores ($0.04891 OD / $0.0269005 Flex / $0.01917 Spot), 180 GB RAM ($0.00587 OD / $0.0032285 Flex / $0.0023 Spot), 1x RTX 6000 96GB ($1.09565 OD / $0.602613 Flex / $0.51390 Spot), and Local Titanium SSD at $0.00/h.
Cloud Run bills non-zonal `nvidia-rtx-pro-6000` at $0.00036522/s, CPU at $0.000018/vCPU-s, memory at $0.000002/GiB-s.

V100 is supported in us-central1 (4 zones, project quota 8) but is not included as a tier: the Tesla V100 16 GB GPU alone costs $2.48/h on-demand and $1.4843/h spot, and with a 4-vCPU `n1-standard-4` basis totals $2.67/h on-demand and $1.58/h spot, which is 3.1x the L4 ($0.854 on-demand / $0.511 Spot) and 3.0x the G4 x1/4 lowest rate ($0.531/h Spot) while offering 16 GB instead of 24 GB.

## Solving the GCE G4 driver and local SSD requirements

Early testing treated `g4-standard-24` as a full card and failed to load any NVIDIA driver because the GPU appeared as an SR-IOV vGPU (`10de:2bb5`). Two separate rules govern GCE G4 VMs:

1. Fractional G4 machines (`g4-standard-6`, `g4-standard-12`, `g4-standard-24`) expose an NVIDIA vGPU slice (e.g. `NVIDIA RTX Pro 6000 Blackwell DC-1-24Q MIG 1g.24gb` on `g4-standard-12`). They reject both the open and proprietary Data Center drivers shipped on GCP Deep Learning VM images. The working recipe is: boot a clean `ubuntu-2404-lts-amd64` image on `hyperdisk-balanced` with `--scopes=cloud-platform` (required for vGPU license auth), install `gs://gce-nvidia-vgpu-drivers/G4_VGPU/NVIDIA-Linux-x86_64-580.159.03-grid-gcp.run`, and then install `nvidia-cuda-runtime-cu12 nvidia-cublas-cu12` via pip and register their `lib/` directories with `ldconfig` so `libggml-cuda.so` resolves `libcudart.so.12` and `libcublas.so.12`. Without those two CUDA runtime libraries, `llama-server` silently falls back to CPU at 34 tok/s prefill.
2. Full-card G4 machines (`g4-standard-48` and larger) expose the full physical RTX PRO 6000 Blackwell Server Edition (`97,887 MiB`) and work out of the box with `common-cu129-ubuntu-2404-nvidia-580` (`deeplearning-platform-release`) on `hyperdisk-balanced`. `g4-standard-48` requires either 0 or 4 `--local-ssd=interface=NVME` attachments (4 x 375 GiB = 1.5 TB RAID0 at $0/h).

Both paths are automated in `scripts/deploy-vm.sh`.

## Models benchmarked, December 2026

| Model | Release (2026) | Architecture | Native ctx | Speculation / Drafter | Smallest tested GGUF |
| --- | --- | --- | ---: | --- | --- |
| Qwen4-35B-A3B | Dec | 35B MoE (3B active) + 20B Engram n-gram + 2B MTP, 3:1 Gated DeltaNet / Qwen Sparse Attn, Apache-2.0, vision | 1,048,576 | built-in `draft-mtp` n=2 | `UD-IQ2_XXS` 23.9 GB (12.4 GB + 11.5 GB Engram), `UD-IQ4_XS` 32.0 GB (20.5 + 11.5 GB), `UD-Q4_K_XL` 36.2 GB (24.7 + 11.5 GB), `UD-Q8_K_XL` 62.3 GB (40.5 + 21.8 GB) |
| DeepSeek-V4.1-Flash-1017 | Oct/Nov | 763B MoE (6/384 active) + 110.6 GB Engram, vision | 1,048,576 | `draft-dspark` Q8_0 (8.0 GB) | `UD-IQ1_S` 233.0 GB (122.4 GB weights + 110.6 GB NVMe Engram) |
| DeepSeek-V4.1-Flash-1214 | Dec | 763B MoE (6/384 active) + 110.6 GB Engram, MIT, vision | 1,048,576 | `draft-dspark` Q8_0 (8.0 GB) | `UD-IQ1_S` 233.0 GB (122.4 GB weights + 110.6 GB NVMe Engram) |
| Ling-3.3-flash | Dec | 560B MoE (25B active), 72 layers of 63 KDA + 9 CSA sparse attention (512 routed experts, 8 active + 1 shared), MIT, vision/video | 1,048,576 | `draft-dspark` Q4_K_M (4.0 GB) | `IQ1_M` 139.1 GB, `IQ2_S` 171.0 GB |
| GLM-5.3-Flash | Aug/Oct | 320B MoE (18B active), hybrid sparse/linear attn, vision | 1,048,576 | built-in `draft-mtp` n=2 | `UD-IQ1_S` 93.1 GB |
| Qwen3.8-Flash-Next | Aug/Nov | 125B MoE (6B active) + 51B n-gram table, vision | 262,144 | `draft-mtp` shared Q8_0 (2.8 GB) | `UD-IQ1_S` 66.4 GB |
| Ornith-1.5-122B | Oct | 122B MoE (MIT), vision | 262,144 | none | `UD-Q4_K_XL` 79.7 GB |
| Nemotron-3.5-Super-VL-120B-A12B | Oct | 120B MoE (12B active), text/image/video | 1,048,576 | `draft-lilicorr` NVFP4 (1.3 GB) | `NVFP4` 77.7 GB |
| Nemotron-3.5-Bolt-74B-A9B | Oct | 74B MoE (9B active), text/image/video | 131,072 | `draft-dflash` NVFP4 (1.0 GB) | `UD-IQ2_XXS` 22.0 GB |
| Nanbeige4.3-33B | Oct | 33.1B dense Llama (Apache-2.0) | 524,288 | none (n-gram in SGLang) | `IQ4_XS` 18.6 GB, `Q4_K_M` 20.8 GB, `Q8_0` 35.2 GB |
| Gemma-4-31B-it-QAT | Jun/Jul/Oct MTP | 31B dense (Apache-2.0), vision | 262,144 | `draft-mtp` Q4/Q8 (0.28 GB) | `qat-UD-Q4_K_XL` 17.3 GB, `UD-Q8_K_XL` 35.0 GB |
| Muse-Glimmer-30B | Aug/Oct | 30B dense (Apache-2.0), vision | 131,072 | `draft-dflash` kquant (1.6 GB) | `UD-Q4_K_XL` 15.9 GB |
| Muse-Glimmer-1.5-30B | Dec | 29.6B dense, 52L [Local×3, Global] with SWA 2,048, 13 global / 39 local layers, 1.8B ViT-G/14 vision encoder (Apache-2.0), vision/video | 1,048,576 | `draft-dflash2` Q4_K_M (1.9 GB) or Q8_0 (3.0 GB) | `UD-Q4_K_XL` 15.7 GB, `Q8_0` 29.6 GB |
| Qwen3.8-27B | Aug/Nov | 27B dense, 3:1 linear/full attn, vision | 262,144 | `draft-dflash2` Q4_K_M (1.14 GB) or `draft-mtp` Q4_0 (1.37 GB) | `UD-Q2_K_XL` 10.0 GB, `UD-Q4_K_XL` 16.4 GB, `UD-Q8_K_XL` 29.3 GB |
| Inkling-2-Mini | Nov | 26.4B Looped MoE (5.4B active, layers 6-17 x3), vision | 1,048,576 | `draft-dspark` Q8_0 (0.50 GB) | `UD-Q2_K_XL` 9.1 GB, `UD-IQ3_XXS` 11.7 GB, `UD-Q4_K_XL` 16.4 GB, `UD-Q8_K_XL` 21.3 GB |
| Gemma-4-26B-A4B-it-QAT | Jun/Jul/Oct MTP | 26B MoE (4B active, Apache-2.0), vision | 262,144 | `draft-mtp` Q4 (0.25 GB) | `qat-UD-Q4_K_XL` 14.3 GB |
| LFM2.5-24B-A2B | Oct | 24B MoE (2B active), hybrid | 131,072 | none | `UD-Q4_K_XL` 14.9 GB |
| Gemma-4-12B-it | May/Jul/Oct MTP | 12B dense (Apache-2.0), vision | 262,144 | `draft-mtp` Q8 (0.47 GB) | `UD-Q4_K_XL` 7.4 GB |
| Nanbeige4.3-3B | Dec | 4.17B Looped Transformer (3B non-embedding, 22 physical layers x 2 loops = 44 logical layers, Apache-2.0), text-only | 524,288 | `draft-dflash2` Q4_K_M (0.49 GB, converted from `Nanbeige/Nanbeige4.3-3B-Dflash2`) | `Q4_K_M` 2.6 GB, `Q6_K` 3.5 GB (QAD + RL-QAT), `Q8_0` 4.1 GB |

## Engine and measurement

The `results/` directory uses Unsloth `llama.cpp` `b13171-mix-8dc11a8` for Muse-Glimmer-1.5-30B, `b12966-mix-e49c75f` (`app-b12966-mix-e49c75f-linux-x64-cuda12-portable`, adding `qwen4_moe` architecture, built-in Qwen4 MTP, and Engram offloading) for Qwen4-35B-A3B, and `b12858-mix-86f7dbf` for earlier checkpoints, supporting `draft-mtp`, `draft-dspark`, `draft-dflash`, `draft-dflash2`, and `draft-lilicorr` natively.

Note on Ling-3.3-flash: its score is 41 on the Artificial Analysis Intelligence Index v5.1.1, up from 30 for the earlier Ling-3.2 generation. Upstream `ggml-org/llama.cpp` and the pinned Unsloth prebuilt do not open the Ling-3.3 CSA indexer files, so both recipes build the `XylolabsInc/llama.cpp` `ling-3.3` branch (commit `978f60c9db35850f54c3089c5e3b4d1f9d3ec644`) with `cmake -DGGML_CUDA=ON` on the VM (recorded as `setup_cmd` in `catalog.json`). `Xylolabs/Ling-3.3-flash-GGUF` quants were measured on `g4-standard-48` with `q4_0` KV cache at 131,072 context and the F16 mmproj: `IQ1_M` (139.1 GB, `--n-cpu-moe 34`) measures 220.3 / 238.8 tok/s prefill and 38.6 / 55.5 tok/s decode across thinking on / off (36.3 tok/s without the drafter, +52.9%), and `IQ2_S` (171.0 GB, `--n-cpu-moe 44`) measures 274.7 / 298.1 tok/s prefill and 35.9 / 41.4 tok/s decode. Xylolabs reports KL divergence from the FP8 weights of 0.4246 (Top-1 78.8%) for `IQ1_M` and 0.2637 (Top-1 84.1%) for `IQ2_S`, so `IQ2_S` is the higher-fidelity option; text answers were sanity-checked (`17*23` -> 391, capital of France -> Paris).

Note on Muse-Glimmer-1.5-30B: the pinned `b13171-mix-8dc11a8` prebuilt runs the text model with `--spec-type draft-dflash2 --spec-draft-n-max 15`, but predates ggml-org/llama.cpp PR #35153 (merged 2026-12-18) and fails to load the `muse-glimmer-1.5` projector (`unknown projector type: muse-glimmer-1.5`). Building upstream master and serving `--mmproj mmproj-Muse-Glimmer-1.5-30B-Q4_K_M.gguf` loads the projector and answers image prompts (verified on `g4-standard-48` with a red-square test prompt). Its chat template takes `reasoning_effort` (`low`/`medium`/`high`/`xhigh`, default `xhigh`) rather than `enable_thinking`, so both decode columns in its results reflect `xhigh`. Prefill, decode, and context for Q4_K_XL + DFlash2 n=15: L4 1,048,576 ctx (q4_0 KV) at 49.3 tok/s and 470,528 ctx (FP16 KV) at 57.1 tok/s; `g4-standard-12` 1,022,976 ctx (q4_0) at 69.4 tok/s and 401,664 ctx (FP16) at 77.2 tok/s; `g4-standard-24` 1,048,576 ctx (FP16) at 139.5 tok/s; `g4-standard-48` 1,048,576 ctx (FP16) at 248.2 tok/s; `a2-highgpu-1g` 1,048,576 ctx (FP16) at 162.4 tok/s. Q8_0 + DFlash2 Q8_0 reaches 1,048,576 ctx on 48 GB and 96 GB at 89.8 and 163.9 tok/s.

Note on DeepSeek-V4.1-Flash-1214: it keeps the `UD-IQ1_S` + DSpark n=2 configuration of 1017 and measures 833.1 / 890.4 tok/s prefill and 73.4 / 82.2 tok/s decode on `g4-standard-48` at 131,072 context (AA v5 38.0, up from 32.0).

Note on Qwen4-35B-A3B Unsloth Dynamic v3.5 (2026-12-29): HF `unsloth/Qwen4-35B-A3B-GGUF` re-quantized all weights on 2026-12-28, but both `UD-IQ4_XS` shards are byte-identical to the 2026-12-09 revision (`3260a77`), so the L4 and RTX PRO 6000 x1/4 IQ4_XS recipes and results stand unchanged. `UD-IQ2_XXS` weights grew from 11.877 GB to 12.397 GB; retested on T4 with `b12966-mix-e49c75f`, the recipe serves 206,592 ctx (down from 244,224), 652.1 / 484.7 tok/s prefill, and 63.0 / 62.8 tok/s decode thinking on / off (55.0 / 56.8 before; 61.4 / 65.0 on the same VM with the old file). Both revisions answer 40/40 arithmetic questions in thinking-off and thinking-on mode; a thinking-length comparison was inconclusive because the benchmark prompts run to `max_tokens` at default reasoning effort, while on the 40 short arithmetic prompts the new quant emitted 35 median reasoning tokens versus 13 for the old one. Result: `results/t4-qwen4-35b-a3b-iq2xxs-ud35-mtp2-kvq4.json`.

Note on Qwen4-35B-A3B Engram offloading on Cloud Run GCS FUSE: on local SSDs (`deploy-vm.sh`), `--load-mode mmap --lazy-mode on -ot per_layer_token_embd=CPU` keeps the 11.5 to 21.8 GB Engram table out of VRAM with zero measurable decode penalty (257.8 tok/s on `g4-full` both with and without `-ot`). On Cloud Run with GCS FUSE, however, lazy mmap triggers synchronous remote HTTP range reads on unseen n-grams, collapsing decode to ~0.7 to 1.2 tok/s. Setting `NOMAP=1` (`--load-mode none`) and `LAZY=off` (`--lazy-mode off`) alongside `-ot per_layer_token_embd=CPU` loads the 11.5 GB Engram table eagerly into host RAM at startup and restores full throughput (189.3 tok/s on Cloud Run 0.5 GPU, 257.1 tok/s on Cloud Run 1 GPU).

Note on Nanbeige4.3-3B DFlash2 conversion: `Nanbeige/Nanbeige4.3-3B` ships official GGUF targets (`Q4_K_M`, `Q6_K`, `Q8_0`, `BF16` at `Nanbeige/Nanbeige4.3-3B-GGUF`) and an official BF16 DFlash2 drafter (`Nanbeige/Nanbeige4.3-3B-Dflash2`, 872M params, block size 8, target layers `[1, 10, 22, 32, 40]` across the 44 unrolled layers). Converting the drafter with upstream `ggml-org/llama.cpp`'s `convert_hf_to_gguf.py --target-model-dir` and quantizing to `Q4_K_M` (491 MB) via `scripts/convert-dflash2.sh` (automated in `scripts/deploy-vm.sh`) runs directly in `b12966-mix-e49c75f` with `--spec-type draft-dflash2 --spec-draft-n-max 7`, delivering +153% speedup on L4, +205% to +223% on RTX PRO 6000 x1/4, and 497.8 tok/s at full 512K context on RTX PRO 6000 x1. On T4 (Turing), 8-token verification over 44 logical layers is compute-bound (+26% speedup on Q4_K_M), where `Q6_K` + DFlash2 slightly edges out `Q4_K_M` (44.9 vs 44.3 tok/s) due to higher draft acceptance.

`bench/bench.py` measures prefill (`prompt_per_second` on ~6.3k and ~50k prompts, 3 runs, median), decode (`predicted_per_second` on prose, code, and math prompts, `max_tokens 512`, `temperature 0`, `top_k 1`, `cache_prompt false`, 2 runs, median) in both thinking-on and thinking-off modes, and served context from `/props`. Cost per million output tokens is `(hourly price) / (peak decode tok/s * 3600 / 1e6)`.

Note on alternative engines: SGLang with custom ModelOpt NVFP4/FP8 quantization plus DFlash2 pushes Qwen3.8-27B further on a full RTX PRO 6000 (235 tok/s greedy, 12k tok/s prefill, 8 concurrent slots; see `hanxiao/Qwen3.8-27B-abliterated-AWQ-SGLang-DFlash2-RTX-PRO-6000`), and NVFP4+n-gram pushes Nanbeige4.3-33B to 78.9 tok/s (`hanxiao/Nanbeige4.3-33B-NVFP4-SGLang-RTX-PRO-6000`). This repository standardizes on `llama.cpp` so every hardware tier from T4 to full Blackwell and every GGUF model from 12B to 763B can be compared apples to apples with one binary and zero conversion.

## Jina AI benchmark notes (2026-12-29)

The Jina AI catalog covers five models across four task families on `t4`, `l4`, `g4-quarter`, `g4-half`, and `g4-full`. Embeddings and reranking run `jina/serve_transformers.py` on PyTorch 2.8.0 (`cu128` on Blackwell, `cu126` on T4 and L4) with Transformers 5.7.0 for the omni embeddings and Transformers 4.57.1 for the reranker. OCR and decision run `jina/serve_ocr_fastmtp.py` and `jina/serve_decision.py` on `vllm/vllm-openai:v0.35.0`, installed by `jina/setup_docker.sh`.

### Protocol

- Embeddings: 256 long and 256 short passages, bulk phase at 8 concurrent requests of 32 documents with `encoding_format=base64` and `task=retrieval.passage`, `tok/s` computed from `usage.prompt_tokens`; 10 s float-encoding comparison; interactive query phase at concurrency 32; 50-token short batch phase; image smoke test; bit-exact parity against a reference vector.
- Reranker: 32-document listwise requests at 50, 256, and 500 tokens per document, concurrency 1, 30/20/15 s phases; fixed 32-document score parity; 16-document ~29K-token stress request.
- OCR: fixed 64-page stratified `allenai/olmOCR-bench` slice at 1288px longest edge, the model-card eval prompt, `temperature=0.0`, `repetition_penalty=1.05`, `repetition_detection` 35/35/10, `max_tokens=8192`, tier-optimal concurrency 16 to 64; 5-page exact text parity against standard greedy decoding.
- Decision: deterministic 8-question pack of 4 choice, 3 noul, and 1 score question over a 3,359-character state, concurrency 8; single-question-per-request phase isolates prefix-cache gain; 3-question latency and 255-option p50 latency; argmax and probability parity against a reference JSON.

### Fixes verified during benchmarking

1. `serve_transformers.py` tokenizer borrow error: FastAPI sync handlers called `self.tokenizer` in `_token_lengths` while the batcher thread called it in `_embed_text_rows`, causing `RuntimeError: Already borrowed` HTTP 500s under concurrency (76 of 166 bulk requests failed in the first unpatched nano run). A `_tok_lock` now wraps every tokenizer and processor call in both the embedding and reranker services.
2. `serve_transformers.py` dtype override: Transformers 5.7 nested `text_config.dtype=bfloat16` silently overrode `--dtype float16` on the omni embeddings. Casting with `.to(device=..., dtype=...)` after load enforces the requested dtype; on T4 small rose from 1,618.7 to 8,775.8 tok/s (5.42x) and nano from 21,786.6 to 31,065.6 tok/s (1.43x).
3. `serve_ocr_fastmtp.py` vLLM 0.35.0 shim: the checkpoint's `deepseek_ocr_mtp.register()` replaces `SpeculativeConfig.hf_config_override` with a one-argument function while vLLM 0.35.0 calls it with `transformers_mtp_overrides=None`, crashing startup with `TypeError`. The generated plugin wrapper now accepts the keyword and forwards it without touching cached Hugging Face files.
4. `setup_docker.sh` held packages: GCP DLVM images with held `nvidia-container-toolkit` 1.20.2-1 fail apt install with `E: Unable to correct problems, you have held broken packages`. The script now skips the apt install when `nvidia-ctk` is already present and proceeds to `nvidia-ctk runtime configure`.

### Optimizations

- Merging the `retrieval` LoRA adapter into the base weights raised `g4-quarter` bulk throughput from 37,288.0 to 92,440.7 tok/s on nano (2.48x) and from 11,307.1 to 21,727.6 tok/s on small (1.92x), while lowering peak VRAM from 10.13 to 7.80 GiB and 16.74 to 15.27 GiB. Minimum cosine similarity against unmerged output was 0.999875 and 0.999917. Merged recipes serve only the retrieval task.
- FastMTP K=3 raised `g4-full` OCR from 3.233 to 4.619 pages/s (+42.9%, concurrency 32 to 64) and `g4-quarter` from 0.770 to 1.122 pages/s (+45.7%, concurrency 16 to 32); L4 gained 4.8% at fixed concurrency 16. Five-page parity was 5/5 exact on `g4-full`, 3/5 on L4, and 2/5 on `g4-quarter` at concurrency 32 with mean character similarity 0.998191 at c16 and 0.995434 at c32. FastMTP is not bit-exact against standard decoding.
- Decision NVFP4 with CUDA graphs reached 110.61 q/s on `g4-quarter` against 40.91 q/s on L4 NVFP4 eager (2.70x) at the same $0.53/h Spot rate, 216.67 q/s on `g4-half` with 64K context, and 303.29 q/s on `g4-full` with 262,144 context. BF16 on `g4-full` served 220.44 q/s at 32K context with Decision Index 69.8 and Security Index 82.3 against 69.6 and 82.2 for NVFP4, 7/8 argmax match, and median probability delta 0.000261.

### Negative results and limits

- `torch.compile(mode="reduce-overhead")` on the reranker is a severe regression: 0.92 pairs/s at 50t against 298.86 pairs/s without compile due to a 34.6 s CUDA graph capture and recompile stall, and slower at 256t and 500t. Do not enable `--compile` on the reranker.
- T4 16 GB reranker cannot serve long lists: 500-token 32-document requests fail 5/5 with HTTP 413, BF16 256t falls to 2.35 pairs/s, and the 29K-token stress request fails HTTP 413 `Input exhausted GPU memory`. FP16 lifts 50t from 19.61 to 50.75 pairs/s and 256t from 2.35 to 5.09 pairs/s. Use L4 for 500-token or 29K-token reranking.
- T4 16 GB OCR in FP16 is not viable: 14 of 64 pages completed in 900.296 s at 0.016 pages/s, 11.5 output tok/s, p50 455.98 s per page, and 2 timeouts at concurrency 16 with `--max-model-len 8192 --gpu-memory-utilization 0.92 --max-num-seqs 4 --attention-backend TRITON_ATTN --enforce-eager`. The smallest curated OCR tier is L4.
- Decision NVFP4 on 24 GB is sensitive to `gpu-memory-utilization`. At 0.94, KV cache allocation failed with only 3.36 GiB free against 3.66 GiB requested; 0.92 allocated 3.19 GiB KV but OOM'd during warmup needing 48 MiB more; 0.90 ran eager but left 1.13 GiB KV, below the 1.61 GiB needed for 32,768 context with CUDA graphs; 0.93 fit both the 32K KV cache and CUDA graphs and is the curated value. `g4-half` and `g4-full` fit at 0.94, and L4 uses `--enforce-eager`.

### GGUF experiments & parity audit (2026-12-29)

Two `llama.cpp` forks serve the Jina GGUF checkpoints, both built by `jina/build_gguf_bins.sh` with `-DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON`, CUDA architectures `75;80;89;120`, and `RPATH=$ORIGIN` for a portable install:

- `jina-ai/llama.cpp` `feat-v5-omni` (commit `89a5c5fc801995a07abbc925a2cdf3041c6c6f1a`) builds `/opt/jina-gguf/omni/llama-server` for `jina-embeddings-v5.1-omni-{nano,small}-retrieval-GGUF` text and vision embeddings. The small server runs with `--no-cache-prompt`.
- `littlewine/llama.cpp` `qwen3-swa` (commit `491219a2bf`) provides the encoder-mode shared library for `jina-reranker-v3.5-GGUF`, and `jina/jina_rerank_bridge.cpp` links against it to produce `/opt/jina-gguf/rerank/libjina_rerank.so`. `jina/serve_reranker_gguf.py` loads the GGUF, projector and tokenizer once and scores requests in-process through that bridge, eliminating the per-query `llama-embedding` subprocess spawn and model reload of the reference `rerank.py` path. It runs on a PyTorch-free `/opt/venv-gguf` with `fastapi uvicorn numpy tokenizers==1.0.1 safetensors huggingface_hub`.
- `tokenizers` 1.0.1 `.compile()` fix: `serve_reranker_gguf.py` disables padding and truncation and adopts the object returned by `compile()` when present, guarding `no_padding`, `no_truncation` and `compile` by `hasattr` so both the compiled object and older releases work.

T4 host RAM limits the reranker batch. With `--n-batch 32768` model load exceeds the 15 GB host RAM; `--n-batch 16384` fits in 7.10 GiB VRAM and serves 500-token requests at 1.78 pairs/s and the 29K-token stress request in 18.273 s, both of which failed HTTP 413 on PyTorch FP16 T4. T4 Q8_0 measures 87.74 pairs/s at 50 tokens, 4.47x stock BF16 and +73% over PyTorch FP16, with top-10 order match, Pearson r 0.999526 and Spearman 0.997067.

Quantization parity audit on `g4-quarter`: `F16`, `BF16` and `Q8_0` hold the zero-regression bar (embedding min cosine >= 0.9994, reranker top-10 order match with Pearson r >= 0.9994, including Q6_K at r 0.999418). `Q4_K_M` is excluded: embedding min cosine falls to 0.988657 on nano and 0.989240 on small, and reranker top-10 order match fails with Pearson r 0.997334 and Spearman 0.974707. Embedding slot scaling on nano Q8_0 peaks at `-np 4` with 86,871.0 tok/s; quadratic attention across slots drops throughput to 26,652.1 tok/s at `-np 32` and 15,348.1 tok/s at `-np 64`. The `g4-half` nano Q8_0 recipe reaches 135,810.6 tok/s at 0.97 GiB VRAM and $0.0022/1M tokens, and L4 reaches 63,742.5 tok/s, 2.0x PyTorch L4 at 0.85 GiB against 9.49 GiB.
