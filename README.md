# Low-budget, high-performance serving on GCP

What the cheapest GPUs on Google Cloud actually serve in December 2026, measured
on the machines themselves, at the smallest quantization that still holds
quality, with multi-token prediction on.

| | |
| --- | --- |
| Measured | 2026-12-01 and 2026-12-02, project us-central1 |
| Engine | Unsloth `llama.cpp` build `b12858-mix-86f7dbf`, CUDA 12 portable |
| Models | Qwen3.8-27B, Inkling-2-Mini, Qwen3.8-Flash-Next, DeepSeek-V4.1-Flash-1017 |
| Harness | `bench/bench.py` for the sweeps, `bench/longctx.py` for decode at depth |
| Raw | one JSON and one server log per configuration in `results/` |

## The answer

Eleven configurations, each the best decode rate found on that machine for that
model with the smallest quant that fits, MTP or DSpark enabled, and the largest
context the card will load.

| Machine | $/h | Model | Quant | Context | Prefill tok/s (short / long) | Decode thinking on | Decode thinking off | $/M output tokens |
| --- | ---: | --- | --- | ---: | --- | ---: | ---: | ---: |
| L4 24 GB (`g2-standard-8`) | 0.85 | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | 191,744 | 764 / 622 | 41.0 | 43.5 | 5.45 |
| L4 24 GB | 0.85 | Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | 399,360 | 970 / 861 | 58.8 | 58.7 | 4.03 |
| A100 40 GB (`a2-highgpu-1g`) | 3.67 | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | 262,144 | 1,153 / 1,074 | 106.8 | 118.8 | 8.58 |
| A100 40 GB | 3.67 | Qwen3.8-27B | `UD-Q6_K_XL` 23.6 GB | 262,144 | 1,259 / 1,159 | 89.1 | 97.2 | 10.49 |
| A100 40 GB | 3.67 | Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | 1,048,576 | 1,540 / 1,404 | 89.6 | 89.6 | 11.38 |
| Cloud Run RTX PRO 6000 ×0.5 | 1.59 | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | 262,144 | 1,926 / 1,789 | 101.5 | 106.9 | 4.14 |
| Cloud Run RTX PRO 6000 ×0.5 | 1.59 | Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | 1,048,576 | 2,632 / 2,536 | 135.1 | 135.0 | 3.28 |
| Cloud Run RTX PRO 6000 ×1 | 3.19 | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | 262,144 | 3,005 / 3,043 | 172.2 | 180.9 | 4.90 |
| Cloud Run RTX PRO 6000 ×1 | 3.19 | Qwen3.8-27B | `UD-Q8_K_XL` 29.3 GB | 262,144 | 3,554 / 3,171 | 124.2 | 127.7 | 6.93 |
| Cloud Run RTX PRO 6000 ×1 | 3.19 | Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | 1,048,576 | 3,500 / 3,513 | 165.1 | 165.5 | 5.35 |
| Cloud Run RTX PRO 6000 ×1 | 3.19 | Qwen3.8-Flash-Next | `UD-IQ1_S` 61.8 GB | 65,536 | 2,651 / — | 193.1 | see below | 4.59 |

Cost per million output tokens is the hourly price divided by the decode rate,
which is the number that decides between these machines.

Three results are the point of the exercise. Inkling-2-Mini serves a million
tokens of context at 135 tok/s on half a card for $1.59/h. Qwen3.8-Flash-Next,
125B parameters with 6B active plus a 51B n-gram table, serves 193 tok/s on one
card at 1 bit. And a 24 GB L4 still runs both 2026 mid-size models at 41 and 59
tok/s with 190k and 400k of context, for 85 cents an hour.

## The same quant on four machines

Qwen3.8-27B at `UD-Q4_K_XL`, the same 16.4 GB of weights everywhere, MTP at
depth 4, q4_0 KV cache, so the only variable is the card.

| Machine | Bandwidth | $/h | Decode off | Prefill (short) | $/M tokens | tok/s per dollar-hour |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| L4 24 GB | 300 GB/s | 0.85 | 43.5 | 764 | 5.45 | 51 |
| A100 40 GB | 2,039 GB/s | 3.67 | 118.8 | 1,153 | 8.58 | 32 |
| RTX PRO 6000 ×0.5 | 765 GB/s | 1.59 | 106.9 | 1,926 | 4.14 | 67 |
| RTX PRO 6000 ×1 | 1,524 GB/s | 3.19 | 180.9 | 3,005 | 4.90 | 57 |

Decode tracks bandwidth but sub-linearly: the whole card has five times the
bandwidth of the L4 and decodes 4.2 times as fast, the half card has 2.5 times
the bandwidth and decodes 2.5 times as fast. The A100 has the most bandwidth of
any of them and lands in the middle, because Ampere's dequantization kernels do
more work per byte at 4 bits than the Blackwell ones.

Price does not track bandwidth at all. The A100 costs 2.3 times the half card
for 11% more decode, so it is the worst value on the board for both models, and
the half card is the best. That is the whole finding: on these models the
cheapest tokens come from the card with the most bandwidth per dollar, not the
most bandwidth.

## Spot changes the answer at the bottom

Every price above is on demand. A spot L4 (`g2-standard-8`, $0.3352 for the GPU
and $0.177 for the machine) is $0.51/h, which puts Qwen3.8-27B at $3.27 per
million output tokens and Inkling at $2.42, both below every on-demand
configuration here. A spot A100 is $2.20/h and still loses at $5.15.

Spot capacity was not available for the L4 in the US on the day of measurement
and was preempted within a minute for the RTX PRO 6000, so no spot numbers are
in the table. The arithmetic is above; the risk is a preemption mid-request.

Cloud Run bills per second and scales to zero, which is the other side of the
same coin: the $1.59 half card is $0.80/h of wall clock at 50% duty cycle, so a
service that is busy half the day beats an always-on L4 even under a dollar an
hour.

## Decode at depth

The table's decode figures are on a short prompt. A request that arrives with
context already in the cache decodes slower, because every token re-reads the
KV cache.

| Machine | Context filled | Prefill | Decode | Decode at short context |
| --- | ---: | ---: | ---: | ---: |
| RTX PRO 6000 ×0.5 | 148,801 | 1,298 | 69.8 | 106.9 |
| RTX PRO 6000 ×1 | 148,801 | 2,265 | 119.7 | 180.9 |

Both cards lose 34% of their decode rate at 150k of context, and the ratio
between them is unchanged, so the cost per token at depth is the short-context
cost divided by 0.66 on either card.

## What each machine will and will not run

| Model | L4 24 GB | A100 40 GB | RTX 6000 half | RTX 6000 full |
| --- | --- | --- | --- | --- |
| Qwen3.8-27B | yes, Q4, 192k | yes, Q6, 262k | yes, Q4, 262k | yes, Q8, 262k |
| Inkling-2-Mini | yes, Q4, 399k | yes, Q8, 1M | yes, Q4, 1M | yes, Q8, 1M |
| Qwen3.8-Flash-Next | no | no | no | yes, IQ1_S, 65k |
| DeepSeek-V4.1-Flash-1017 | no | no | no | no |

Qwen3.8-Flash-Next cannot go below `UD-IQ1_S` at 61.8 GB, because its 51B n-gram
embedding table is 26.8 GB of that file and Unsloth does not quantize it below
4-bit, so the smallest form of the model is larger than half a card and larger
than an A100.

DeepSeek-V4.1-Flash-1017 is 763B parameters and its smallest GGUF is 217 GB, of
which a 110.6 GB Engram table can be memory-mapped from disk. Unsloth's own
hardware table puts the minimum at 128 to 145 GB of RAM plus VRAM. No machine
here has that: the L4 has 24 GB, the A100 40 GB, half a card 47.6 GB, a whole
card 96 GB of VRAM and 80 GiB of system memory. The smallest thing in this
catalogue that could hold it is two whole cards, which was not available to
provision on 2026-12-01. It was not run, and that number is arithmetic from the
file sizes, not a measurement.

## What each setting was worth

### MTP depth, on the L4, Qwen3.8-27B `UD-Q4_K_XL`

| Speculation | KV | Context | Decode on | Decode off | Acceptance |
| --- | --- | ---: | ---: | ---: | ---: |
| none | f16 | 98,560 | 15.7 | 15.7 | — |
| `draft-mtp` n-max 2 | f16 | 74,496 | 33.0 | 34.7 | 0.75 |
| `draft-mtp` n-max 3 | f16 | 74,496 | 35.5 | 40.9 | 0.61 |
| `draft-mtp` n-max 3 | q8_0 | 120,064 | 37.7 | 38.8 | 0.67 |
| `draft-mtp` n-max 4 | q8_0 | 120,064 | 40.4 | 42.5 | 0.61 |
| `draft-mtp` n-max 4 | q4_0 | 191,744 | 41.0 | 43.5 | 0.62 |

MTP is worth 2.1x over no speculation at depth 2, and depth 4 adds another 24%
over depth 2. Quantizing the KV cache from f16 to q4_0 costs about 1 tok/s and
buys 2.6x the context, which is the best trade on a 24 GB card: 74k at f16
becomes 192k at q4_0 for 4% of the decode rate.

### Drafter depth, on the L4, Inkling-2-Mini `UD-Q4_K_XL`

| Speculation | KV | Context | Decode | Acceptance |
| --- | --- | ---: | ---: | ---: |
| none | f16 | 187,904 | 44.8 | — |
| DSpark n-max 2 | f16 | 141,312 | 58.0 | 0.57 |
| DSpark n-max 3 | f16 | 141,312 | 60.2 | 0.46 |
| DSpark n-max 3 | q4_0 | 399,360 | 58.8 | 0.44 |
| DSpark n-max 4 | q4_0 | 399,104 | 56.9 | 0.35 |

DSpark peaks at depth 3 and loses at 4, which is what Unsloth's guide says for
this model. The q4_0 KV cache again doubles context for about 1.4 tok/s.

### Quantization, on the A100, Qwen3.8-27B

| Quant | Context | Decode on | Decode off |
| --- | ---: | ---: | ---: |
| `UD-Q8_K_XL` 29.3 GB | 199,168 | 83.1 | 89.8 |
| `UD-Q6_K_XL` 23.6 GB | 262,144 | 89.1 | 97.2 |
| `UD-Q4_K_XL` 16.4 GB | 262,144 | 106.8 | 118.8 |

Every step down in precision is faster, because decode reads the weights every
token. Q8 costs 24% of the decode rate against Q4 and 63k of context, so on a
40 GB card Q4 is the right default and Q8 is only for a use that can measure the
quality difference. The same ordering holds on the whole card: 127.7 tok/s at Q8
against 180.9 at Q4.

### Context ceilings

The Context column is what llama.cpp's `--fit` planner picks with a 768 MiB
margin, which is the number to ship. The hard ceiling was probed separately on
the L4 by loading explicit sizes: Qwen3.8-27B at `UD-Q4_K_XL` with a q4_0 cache
loads 215,040 tokens and fails at 235,520; Inkling-2-Mini loads 460,800 and
fails at 512,000. So the planner leaves 12% and 15% of the card unused, and the
shipping number is the safe one. On Cloud Run the planner stops at the model's
own limit (262,144 and 1,048,576) long before the card runs out, and
Flash-Next loaded at 131,072 with 61.8 GB of weights resident.

### Prefill

Prefill is compute-bound and scales with the card, not with quantization.
`-ub 256` is the right batch on the L4; on the A100 the same config moves from
1,124 to 1,259 tok/s at `-ub 1024`, and on Inkling from 1,152 to 1,540 at
`-ub 512`, so a 40 GB card should raise the micro-batch and a 24 GB card should
not.

## The machines that were not there

Stock, not price, decided the catalogue. On 2026-12-01 `g2-standard-8` was out
of stock in every US zone probed (us-central1-a/b/c/f, us-east1-b/c/d,
us-east4-a/b, us-west1-a, us-west4-b) and in europe-west1-b/d and
europe-west4-a; the L4 run here is in asia-southeast1-a at $0.69/h for the GPU.
`a2-highgpu-1g` was out in us-central1-a/b/c and came up in us-central1-f.
`g4-standard-*` was out of stock on demand in ten zones, a spot instance was
preempted within a minute, and DWS Flex Start got one in us-central1-b at once.

That G4 instance could not use its GPU. The RTX PRO 6000 is presented as an
SR-IOV vGPU (`10de:2bb5`); the open kernel module refuses it ("not supported by
open nvidia.ko") and the proprietary module refuses Blackwell entirely, with
both driver 580.178 and 595.99, on both the Deep Learning CUDA image and GCP's
`ubuntu-accelerator-2204-amd64-with-nvidia-595`. Cloud Run's RTX PRO 6000 does
not have this problem, so every whole-card and half-card number here was taken
on Cloud Run. A GCE G4 needs a driver this project could not find, and the
Cloud Run route has the nicer property that the half card is a first-class
product.

## Flash-Next on a whole card, and what the page cache costs

Flash-Next is 61.8 GB of weights against 80 GiB of Cloud Run system memory and
96 GB of VRAM. It loads in about 12 minutes from a Cloud Storage volume and then
decodes at 193 tok/s while the weight pages are in the page cache. The same
server, once the page cache has been evicted by the KV cache and compute
buffers, drops to 11 tok/s on prose and recovers to 133 tok/s on the next
prompt. The first request after an idle period took 542 s, because the model is
memory-mapped from a network filesystem and every evicted page is a round trip.

Two things follow. A 62 GB model on 80 GiB of RAM is at the edge of stable, and
`--load-mode none` makes it worse, not better: it forces the 51B n-gram table to
be read per token from the network and decode falls to 0.6 tok/s. The config
that works is the default mmap with the page cache left alone, which is also
what Unsloth recommends for the PLE and n-gram tables. Numbers for Flash-Next in
this repository are the warm ones, and the cold ones are recorded beside them.

## Reproducing

```bash
# a VM box: L4 or A100
NAME=lbhp-l4 MACHINE=g2-standard-8 ZONE=asia-southeast1-a \
MODELS=$'unsloth/Inkling-2-Mini-GGUF|*UD-Q4_K_XL.gguf *dspark-Inkling-2-Mini-Q8_0.gguf|inkling' \
bash scripts/provision.sh
python3 bench/run.py --host <ip> --configs bench/configs/l4.json

# Cloud Run: whole card or half
GPU=1 MODEL=/weights/models/inkling/Inkling-2-Mini-UD-Q8_K_XL.gguf \
DRAFT=/weights/models/inkling/dspark-Inkling-2-Mini-Q8_0.gguf \
SPEC_TYPE=draft-dspark SPEC_N=3 KV=q4_0 FIT_TARGET=1024 bash cloudrun/deploy.sh
python3 bench/bench.py --tag <name> --out results/<name>.json \
  --model <model> --base-url <service url> --kv q4_0 --spec-type draft-dspark --spec-n-max 3

python3 bench/summarize.py   # the tables above, from results/*.json
```

The weights are staged in `gs://jinaai-dev-lbhp-weights` (186 GB) and mounted
into Cloud Run as a read-only volume; `scripts/stage-cpu.sh` rebuilds that
bucket from Hugging Face on a CPU box, so no GPU hour is spent on downloads.

`notes.md` holds the price and stock evidence, the model facts, and the
measurement method. `cloudrun/half-qwen.yaml` and `cloudrun/half-inkling.yaml`
are the fractional-GPU services; `gcloud run deploy` cannot set the BETA launch
stage that a fractional RTX PRO 6000 needs, so those two are applied with
`gcloud run services replace`.

## Files

| Path | What |
| --- | --- |
| `bench/bench.py` | one configuration: start, load, prefill, decode in both thinking modes, context |
| `bench/longctx.py` | fill the context, then measure prefill and decode at that depth |
| `bench/run.py` | drive `bench.py` over SSH, pull the JSONs |
| `bench/summarize.py` | the tables above from `results/` |
| `bench/configs/` | every sweep that was run |
| `scripts/provision.sh` | one VM box: CUDA image, ECC off, engine, weights |
| `scripts/up.sh` | same, retrying zones until a GPU is in stock |
| `scripts/stage-cpu.sh` | download the GGUFs on a CPU box and push them to the bucket |
| `cloudrun/` | image, entrypoint, deploy script, the fractional-GPU services |
| `results/` | raw measurements, one JSON and one server log per configuration |
