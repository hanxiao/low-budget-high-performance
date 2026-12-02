# Notes: what was checked, and where the numbers come from

## Machine catalogue, 2026-12-01, project us-central1

Prices are the Cloud Billing SKU list for the region, per GPU-hour, on demand
unless stated. The machine around the GPU is billed separately and is included
in the "total" column where measured.

| Machine | GPU memory | Bandwidth | GPU $/h | Machine $/h | Total $/h | Available on 2026-12-01 |
| --- | --- | --- | ---: | ---: | ---: | --- |
| T4 (`n1` + `nvidia-tesla-t4`) | 16 GB | 320 GB/s | 0.35 | ~0.35 | ~0.70 | yes |
| L4 (`g2-standard-8`) | 24 GB | 300 GB/s | 0.56 | ~0.30 | ~0.86 | US: no. asia-southeast1-a: yes |
| RTX PRO 6000 (`g4-standard-24`) | 96 GB | 1,524 GB/s | 1.10 | ~0.55 | ~1.65 | on demand: no. spot: preempted in <1 min. DWS Flex: yes |
| A100 40 GB (`a2-highgpu-1g`) | 40 GB | 2,039 GB/s | 2.93 | ~0.60 | ~3.53 | us-central1-f: yes |
| A100 80 GB (`a2-highgpu-1g`) | 80 GB | 2,039 GB/s | 3.93 | ~0.60 | ~4.53 | quota is 0 in this project |
| V100 | 16 GB | 900 GB/s | 2.48 | — | — | present, older than the models here |
| Cloud Run, RTX PRO 6000 ×1 | 96 GB | 1,524 GB/s | 1.31 | ~1.87 | ~3.19 | yes, own quota |
| Cloud Run, RTX PRO 6000 ×0.5 (MIG `2g.48gb`) | 47.6 GB | 765 GB/s | 0.66 | ~0.94 | ~1.60 | yes |

Cloud Run prices: GPU `nvidia-rtx-pro-6000` non-zonal $0.00036522/s, `nvidia-l4`
$0.0001867/s, CPU $0.000018/vCPU-s, memory $0.000002/GiB-s
(https://cloud.google.com/run/pricing). A Cloud Run L4 (4 vCPU, 16 GiB) works
out to ~$1.05/h, more than the L4 VM with 8 vCPU and 32 GiB, so the VM is the
cheaper L4.

Stock-outs are the real constraint, not price. On 2026-12-01 `g2-standard-8` was
out of stock in us-central1-a/b/c/f, us-east1-b/c/d, us-east4-a/b, us-west1-a,
us-west4-b, europe-west1-b/d, europe-west4-a. `a2-highgpu-1g` was out in
us-central1-a/b/c and us-east1, available in us-central1-f. `g4-standard-*` was
out of stock on demand everywhere probed, and a spot `g4-standard-24` was
preempted within 60 s; DWS Flex Start (`--provisioning-model=FLEX_START`) got
one in us-central1-b immediately.

### The G4 driver problem

A G4 instance created from `common-cu129-ubuntu-2204-nvidia-580` has no kernel
module, and the GCP `ubuntu-accelerator-2204-amd64-with-nvidia-595` image has
the same failure: the RTX PRO 6000 is presented as an SR-IOV vGPU
(`10de:2bb5`), the open kernel module refuses it ("not supported by open
nvidia.ko"), and the proprietary module refuses Blackwell entirely ("not
supported by the NVIDIA 580.178.04 driver release"). Drivers 580 and 595 both
fail the same way. Cloud Run's RTX PRO 6000 does not have this problem, so all
RTX PRO 6000 numbers here were taken on Cloud Run.

## Models, as of 2026-12-01

| Model | Shape | Native context | Smallest GGUF | Quant used here |
| --- | --- | --- | --- | --- |
| Qwen3.8-27B | dense 27B, 3:1 linear/full attention, vision, 1-layer MTP | 262,144 | `UD-IQ1_S` 5.77 GiB | `UD-Q4_K_XL` 16.45 GiB, `UD-Q6_K_XL` 23.56, `UD-Q8_K_XL` 29.30 |
| Inkling-2-Mini | 26.4B MoE, 5.4B active, layers 6-17 looped 3×, vision, DSpark drafter | 1,048,576 | `UD-IQ1_S` 7.23 GiB | `UD-Q4_K_XL` 16.42, `UD-Q8_K_XL` 21.30 |
| Qwen3.8-Flash-Next | 125B MoE (6B active) + 51B n-gram embedding + 4B MTP, vision | 262,144 | `UD-IQ1_S` 61.8 GiB | `UD-IQ1_S` |
| DeepSeek-V4.1-Flash-1017 | 763B MoE, 6 of 384 experts, Engram n-gram table, vision | 1,048,576 | `UD-IQ1_S` 217 GiB (engram 110.6 GiB of it) | not servable on one budget card |

Sources: `unsloth/<model>-GGUF` file sizes from the Hugging Face API, model cards
for the architecture, and the Unsloth run guides
(`unsloth.ai/docs/models/{qwen3.8-27b,inkling-2-mini,qwen3.8-flash-next,deepseek-v4.1-flash}`)
for the drafter flags and the hardware tables.

The Unsloth guides give the same ordering the measurements found: Qwen3.8-27B
4-bit on 16-19 GB, Inkling-2-Mini 4-bit on 17-18 GB, Flash-Next's smallest quant
on 32 GB but 76-128 GB with MTP, DeepSeek-V4.1-Flash 1-bit on 128-145 GB with the
Engram table on SSD.

## Engine

One engine for everything: Unsloth's `llama.cpp` build `b12858-mix-86f7dbf`
(`app-...-linux-x64-cuda12-portable`), because it is the build that carries
`--spec-type draft-mtp` for Qwen3.8 and `draft-dspark` for Inkling-2-Mini, and it
loads every GGUF above without conversion. `--spec-type` in this build lists
`none,draft-simple,draft-eagle3,draft-mtp,draft-dflash,draft-dspark,draft-dflash2,draft-lilicorr,ngram-*`.

## Measurement

`bench/bench.py`. Prefill is llama.cpp's `prompt_per_second` on a 6.5k and a
52k prompt, three runs, median. Decode is `predicted_per_second` from
`/v1/chat/completions` with `max_tokens 512`, `temperature 0`, `top_k 1`,
`cache_prompt false`, on three fixed prompts (prose, code, math), two runs,
median; "decode on" and "decode off" are the same three prompts with
`enable_thinking` true and false. Acceptance is `draft_n_accepted / draft_n`.
The context figure is what llama.cpp's `--fit` planner picks for a 768 MiB
(resp. 1024 MiB on the 40/96 GB cards) margin, and the ceiling was then probed
by loading explicit larger contexts until the load fails.
