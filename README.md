# Low-budget, high-performance serving on GCP

What the cheapest GPUs on Google Cloud actually serve in December 2026, measured
on the machines themselves, at the smallest quantization that still holds
quality, with multi-token prediction on.

| | |
| --- | --- |
| Measured | 2026-12-01, project us-central1, GCP on-demand and Cloud Run |
| Engine | Unsloth `llama.cpp` build `b12858-mix-86f7dbf`, CUDA 12 portable |
| Models | Qwen3.8-27B, Inkling-2-Mini, Qwen3.8-Flash-Next, DeepSeek-V4.1-Flash-1017 |
| Harness | `bench/bench.py`, one config per row, raw JSON in `results/` |

## The answer

Nine configurations, each the best decode rate found on that machine for that
model, with the smallest quant that fits, MTP or DSpark enabled, thinking on and
off, and the largest context the card will load.

| Machine | $/h | Model | Quant | Context | Prefill tok/s (short / long) | Decode thinking on | Decode thinking off | $/M output tokens |
| --- | ---: | --- | --- | ---: | --- | ---: | ---: | ---: |
| L4 24 GB (`g2-standard-8`) | 0.85 | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | 191,744 | 764 / 622 | 41.0 | 43.5 | 5.45 |
| L4 24 GB | 0.85 | Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | 399,360 | 970 / 861 | 58.8 | 58.7 | 4.03 |
| A100 40 GB (`a2-highgpu-1g`) | 3.67 | Qwen3.8-27B | `UD-Q6_K_XL` 23.6 GB | 262,144 | 1,259 / 1,159 | 89.1 | 97.2 | 10.49 |
| A100 40 GB | 3.67 | Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | 1,048,576 | 1,540 / 1,404 | 89.6 | 89.6 | 11.38 |
| Cloud Run RTX PRO 6000 ×0.5 | 1.59 | Qwen3.8-27B | `UD-Q4_K_XL` 16.4 GB | 262,144 | 1,926 / 1,789 | 101.5 | 106.9 | 4.14 |
| Cloud Run RTX PRO 6000 ×0.5 | 1.59 | Inkling-2-Mini | `UD-Q4_K_XL` 16.4 GB | 1,048,576 | 2,632 / 2,536 | 135.1 | 135.0 | 3.28 |
| Cloud Run RTX PRO 6000 ×1 | 3.19 | Qwen3.8-27B | `UD-Q8_K_XL` 29.3 GB | 262,144 | 3,554 / 3,171 | 124.2 | 127.7 | 6.93 |
| Cloud Run RTX PRO 6000 ×1 | 3.19 | Inkling-2-Mini | `UD-Q8_K_XL` 21.3 GB | 1,048,576 | 3,500 / 3,513 | 165.1 | 165.5 | 5.35 |
| Cloud Run RTX PRO 6000 ×1 | 3.19 | Qwen3.8-Flash-Next | `UD-IQ1_S` 61.8 GB | 65,536 | 2,651 / — | 193.1 | see below | 4.59 |

Cost per million output tokens is the hourly price divided by the decode rate,
which is the number that decides between these machines. The half card wins for
everything that fits in 47.6 GB, the L4 wins on nothing except that it is the
only sub-dollar machine, and the A100 costs two to three times as much per token
as the card that replaced it.

Three results are the point of the exercise. Inkling-2-Mini serves a million
tokens of context at 135 tok/s on half a card for $1.59/h. Qwen3.8-Flash-Next,
125B parameters with 6B active plus a 51B n-gram table, serves 193 tok/s on one
card at 1 bit. And a 24 GB L4 still runs both 2026 mid-size models at 41 and 59
tok/s with 190k and 400k of context, for 85 cents an hour.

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
provision on 2026-12-01. It was not run, and the number is arithmetic from the
file sizes, not a measurement.

## The cheapest GPU is not the cheapest tokens

At $0.85/h the L4 looks like the budget answer, and it is the only machine that
serves both mid-size models for under a dollar. Per token it loses to half a
card: 58.8 tok/s at $0.85 is $4.03 per million output tokens, while 135.1 tok/s
at $1.59 is $3.28. The half card also carries 1M context against the L4's 400k,
and 2.6k prefill against 970.

The A100 is the trap. At $3.67/h it decodes Qwen3.8-27B at 97 tok/s, slower than
a $1.59 half card at 107, and Inkling at 90 tok/s against 135. Its 2 TB/s of HBM
buys nothing on a 5.4B-active MoE at batch 1, where the bottleneck is the
per-token kernel chain rather than bandwidth.

The whole card only pays when the model does not fit anywhere else, which for
this set means Flash-Next.

### Context ceilings

The Context column is what llama.cpp's `--fit` planner picks with a 768 MiB
margin, which is the number to ship. The hard ceiling was probed separately on
the L4 by loading explicit sizes: Qwen3.8-27B at `UD-Q4_K_XL` with a q4_0 cache
loads 215,040 tokens and fails at 235,520; Inkling-2-Mini loads 460,800 and
fails at 512,000. So the planner leaves 12% and 15% of the card unused, and the
shipping number is the safe one. On Cloud Run the planner stops at the model's
own limit (262,144 and 1,048,576) long before the card runs out, and
Flash-Next loaded at 131,072 with 61.8 GB of weights resident.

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

Q6 is both faster and longer-context than Q8 on a 40 GB card, because the extra
6 GB of Q8 leaves too little for the KV cache and for the 40 GB card's own
overhead. This is the general shape of the trade: the quant that fits with a
real context beats the biggest quant that fits.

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
Cloud Run route also has the nicer property that the half card is a first-class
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
# a VM box: L4, A100, or a G4 that has a working driver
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

`notes.md` holds the price and stock evidence, the model facts, and the
measurement method. `cloudrun/half-qwen.yaml` and `cloudrun/half-inkling.yaml`
are the fractional-GPU services; `gcloud run deploy` cannot set the BETA launch
stage that a fractional RTX PRO 6000 needs, so those two are applied with
`gcloud run services replace`.

## Files

| Path | What |
| --- | --- |
| `bench/bench.py` | one configuration: start, load, prefill, decode both thinking modes, context |
| `bench/run.py` | drive `bench.py` over SSH, pull the JSONs |
| `bench/summarize.py` | the tables above from `results/` |
| `bench/configs/` | every sweep that was run |
| `scripts/provision.sh` | one VM box, CUDA image, ECC off, engine, weights |
| `scripts/up.sh` | same, retrying zones until a GPU is in stock |
| `cloudrun/` | image, entrypoint, deploy script, the two fractional-GPU services |
| `results/` | raw measurements, one JSON and one server log per configuration |
