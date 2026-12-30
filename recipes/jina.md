# Jina AI model recipes

32 verified GCP GPU configurations across four Jina AI model families: multimodal embeddings, listwise reranking, document OCR, and the decision model. Measured 2026-12-29. Unit cost is `usd_hr / (throughput * 3600 / cost_divisor)` at us-central1 rates.

Embeddings and reranking run `jina/serve_transformers.py` on PyTorch 2.8.0 with Transformers, or `llama.cpp` GGUF via `jina/build_gguf_bins.sh` with `llama-server` and `jina/serve_reranker_gguf.py`. OCR and decision run `jina/serve_ocr_fastmtp.py` and `jina/serve_decision.py` on `vllm/vllm-openai:v0.35.0`, installed by `jina/setup_docker.sh`.

## Multimodal embeddings

| Recipe ID | Model | GPU (GCP SKU) | Dtype | Optimization | Conc | tok/s | Peak VRAM | Lowest $/1M tok | 5-Bench | Context |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `g4-quarter-jina-embed-v51-nano-merged` | jina-embeddings-v5.1-omni-nano | RTX PRO 6000 ×¼ (GCE g4-12) | bfloat16 | cu128 + merged retrieval adapter + dynamic batch + base64 | 8 | 92440.7 | 7.80 GB | $0.0016 | 53.3 | 8,192 |
| `g4-quarter-jina-embed-v51-nano-gguf-q8-0-np4` | jina-embeddings-v5.1-omni-nano | RTX PRO 6000 ×¼ (GCE g4-12) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 8 | 86871.0 | 0.82 GB | $0.0017 | 53.3 | 8,192 |
| `g4-half-jina-embed-v51-nano-gguf-q8-0` | jina-embeddings-v5.1-omni-nano | RTX PRO 6000 ×½ (GCE g4-24) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 8 | 135810.6 | 0.97 GB | $0.0022 | 53.3 | 8,192 |
| `l4-jina-embed-v51-nano-gguf-q8-0` | jina-embeddings-v5.1-omni-nano | L4 (GCE g2) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 8 | 63742.5 | 0.85 GB | $0.0022 | 53.3 | 8,192 |
| `t4-jina-embed-v51-nano` | jina-embeddings-v5.1-omni-nano | T4 (GCE n1) | float16 | FP16 sdpa + dynamic batch + base64 | 8 | 31065.6 | 8.06 GB | $0.0028 | 53.3 | 8,192 |
| `t4-jina-embed-v51-nano-gguf-q8-0` | jina-embeddings-v5.1-omni-nano | T4 (GCE n1) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 8 | 29879.1 | 0.75 GB | $0.0029 | 53.3 | 8,192 |
| `g4-quarter-jina-embed-v51-nano` | jina-embeddings-v5.1-omni-nano | RTX PRO 6000 ×¼ (GCE g4-12) | bfloat16 | cu128 + dynamic batch + base64 | 8 | 37288.0 | 10.13 GB | $0.0040 | 53.3 | 8,192 |
| `l4-jina-embed-v51-nano` | jina-embeddings-v5.1-omni-nano | L4 (GCE g2) | bfloat16 | BF16 sdpa + dynamic batch + base64 | 8 | 32140.5 | 9.49 GB | $0.0044 | 53.3 | 8,192 |
| `g4-quarter-jina-embed-v51-small-merged` | jina-embeddings-v5.1-omni-small | RTX PRO 6000 ×¼ (GCE g4-12) | bfloat16 | cu128 + merged retrieval adapter + dynamic batch + base64 | 8 | 21727.6 | 15.27 GB | $0.0068 | 56.2 | 32,768 |
| `g4-quarter-jina-embed-v51-small-gguf-q8-0-np4` | jina-embeddings-v5.1-omni-small | RTX PRO 6000 ×¼ (GCE g4-12) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 8 | 15318.2 | 7.47 GB | $0.0096 | 56.2 | 32,768 |
| `t4-jina-embed-v51-small` | jina-embeddings-v5.1-omni-small | T4 (GCE n1) | float16 | FP16 sdpa + dynamic batch + base64 | 8 | 8775.8 | 13.84 GB | $0.0100 | 56.2 | 32,768 |
| `g4-half-jina-embed-v51-small` | jina-embeddings-v5.1-omni-small | RTX PRO 6000 ×½ (GCE g4-24) | bfloat16 | BF16 sdpa + dynamic batch + base64 | 8 | 22614.7 | 17.96 GB | $0.0131 | 56.2 | 32,768 |
| `g4-quarter-jina-embed-v51-small` | jina-embeddings-v5.1-omni-small | RTX PRO 6000 ×¼ (GCE g4-12) | bfloat16 | cu128 + dynamic batch + base64 | 8 | 11307.1 | 16.74 GB | $0.0131 | 56.2 | 32,768 |
| `g4-half-jina-embed-v51-small-gguf-q8-0` | jina-embeddings-v5.1-omni-small | RTX PRO 6000 ×½ (GCE g4-24) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 8 | 20718.5 | 7.62 GB | $0.0142 | 56.2 | 32,768 |
| `l4-jina-embed-v51-small-gguf-q8-0` | jina-embeddings-v5.1-omni-small | L4 (GCE g2) | Q8_0 | GGUF Q8_0 · -np 4 · base64 | 8 | 8846.3 | 7.51 GB | $0.0160 | 56.2 | 32,768 |
| `l4-jina-embed-v51-small` | jina-embeddings-v5.1-omni-small | L4 (GCE g2) | bfloat16 | BF16 sdpa + dynamic batch + base64 | 8 | 8607.4 | 16.47 GB | $0.0165 | 56.2 | 32,768 |

### `g4-quarter-jina-embed-v51-nano-merged` (jina-embeddings-v5.1-omni-nano on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu128 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-nano --mode embedding --dtype bfloat16 --attn sdpa --batch --merge-adapter retrieval --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-nano","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

### `g4-quarter-jina-embed-v51-nano-gguf-q8-0-np4` (jina-embeddings-v5.1-omni-nano on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-embeddings-v5.1-omni-nano-retrieval-GGUF'; [d(r, f, local_dir='/opt/models/jina-embed-nano-gguf') for f in ('jina-embeddings-v5.1-omni-nano-retrieval-Q8_0.gguf','jina-embeddings-v5.1-omni-nano-retrieval-vision-mmproj-F16.gguf')]"

# 3. Start server on port 8080
/opt/jina-gguf/omni/llama-server -m /opt/models/jina-embed-nano-gguf/jina-embeddings-v5.1-omni-nano-retrieval-Q8_0.gguf --mmproj /opt/models/jina-embed-nano-gguf/jina-embeddings-v5.1-omni-nano-retrieval-vision-mmproj-F16.gguf --embedding --pooling last --image-min-tokens 256 --image-max-tokens 256 -ngl 99 -fa on -c 8192 -b 4096 -ub 4096 -np 4 --threads-http 8 --host 0.0.0.0 --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-nano","input":["Document: Paris is the capital of France."],"encoding_format":"base64"}'
```

### `g4-half-jina-embed-v51-nano-gguf-q8-0` (jina-embeddings-v5.1-omni-nano on RTX PRO 6000 ×½)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-embeddings-v5.1-omni-nano-retrieval-GGUF'; [d(r, f, local_dir='/opt/models/jina-embed-nano-gguf') for f in ('jina-embeddings-v5.1-omni-nano-retrieval-Q8_0.gguf','jina-embeddings-v5.1-omni-nano-retrieval-vision-mmproj-F16.gguf')]"

# 3. Start server on port 8080
/opt/jina-gguf/omni/llama-server -m /opt/models/jina-embed-nano-gguf/jina-embeddings-v5.1-omni-nano-retrieval-Q8_0.gguf --mmproj /opt/models/jina-embed-nano-gguf/jina-embeddings-v5.1-omni-nano-retrieval-vision-mmproj-F16.gguf --embedding --pooling last --image-min-tokens 256 --image-max-tokens 256 -ngl 99 -fa on -c 8192 -b 4096 -ub 4096 -np 4 --threads-http 8 --host 0.0.0.0 --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-nano","input":["Document: Paris is the capital of France."],"encoding_format":"base64"}'
```

### `l4-jina-embed-v51-nano-gguf-q8-0` (jina-embeddings-v5.1-omni-nano on L4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=l4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-embeddings-v5.1-omni-nano-retrieval-GGUF'; [d(r, f, local_dir='/opt/models/jina-embed-nano-gguf') for f in ('jina-embeddings-v5.1-omni-nano-retrieval-Q8_0.gguf','jina-embeddings-v5.1-omni-nano-retrieval-vision-mmproj-F16.gguf')]"

# 3. Start server on port 8080
/opt/jina-gguf/omni/llama-server -m /opt/models/jina-embed-nano-gguf/jina-embeddings-v5.1-omni-nano-retrieval-Q8_0.gguf --mmproj /opt/models/jina-embed-nano-gguf/jina-embeddings-v5.1-omni-nano-retrieval-vision-mmproj-F16.gguf --embedding --pooling last --image-min-tokens 256 --image-max-tokens 256 -ngl 99 -fa on -c 8192 -b 4096 -ub 4096 -np 4 --threads-http 8 --host 0.0.0.0 --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-nano","input":["Document: Paris is the capital of France."],"encoding_format":"base64"}'
```

### `t4-jina-embed-v51-nano` (jina-embeddings-v5.1-omni-nano on T4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=t4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu126 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-nano --mode embedding --dtype float16 --attn sdpa --batch --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-nano","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

### `t4-jina-embed-v51-nano-gguf-q8-0` (jina-embeddings-v5.1-omni-nano on T4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=t4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-embeddings-v5.1-omni-nano-retrieval-GGUF'; [d(r, f, local_dir='/opt/models/jina-embed-nano-gguf') for f in ('jina-embeddings-v5.1-omni-nano-retrieval-Q8_0.gguf','jina-embeddings-v5.1-omni-nano-retrieval-vision-mmproj-F16.gguf')]"

# 3. Start server on port 8080
/opt/jina-gguf/omni/llama-server -m /opt/models/jina-embed-nano-gguf/jina-embeddings-v5.1-omni-nano-retrieval-Q8_0.gguf --mmproj /opt/models/jina-embed-nano-gguf/jina-embeddings-v5.1-omni-nano-retrieval-vision-mmproj-F16.gguf --embedding --pooling last --image-min-tokens 256 --image-max-tokens 256 -ngl 99 -fa on -c 8192 -b 4096 -ub 4096 -np 4 --threads-http 8 --host 0.0.0.0 --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-nano","input":["Document: Paris is the capital of France."],"encoding_format":"base64"}'
```

### `g4-quarter-jina-embed-v51-nano` (jina-embeddings-v5.1-omni-nano on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu128 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-nano --mode embedding --dtype bfloat16 --attn sdpa --batch --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-nano","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

### `l4-jina-embed-v51-nano` (jina-embeddings-v5.1-omni-nano on L4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=l4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu126 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-nano --mode embedding --dtype bfloat16 --attn sdpa --batch --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-nano","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

### `g4-quarter-jina-embed-v51-small-merged` (jina-embeddings-v5.1-omni-small on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu128 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-small --mode embedding --dtype bfloat16 --attn sdpa --batch --merge-adapter retrieval --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-small","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

### `g4-quarter-jina-embed-v51-small-gguf-q8-0-np4` (jina-embeddings-v5.1-omni-small on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-embeddings-v5.1-omni-small-retrieval-GGUF'; [d(r, f, local_dir='/opt/models/jina-embed-small-gguf') for f in ('jina-embeddings-v5.1-omni-small-retrieval-Q8_0.gguf','jina-embeddings-v5.1-omni-small-retrieval-vision-mmproj-F16.gguf')]"

# 3. Start server on port 8080
/opt/jina-gguf/omni/llama-server -m /opt/models/jina-embed-small-gguf/jina-embeddings-v5.1-omni-small-retrieval-Q8_0.gguf --mmproj /opt/models/jina-embed-small-gguf/jina-embeddings-v5.1-omni-small-retrieval-vision-mmproj-F16.gguf --embedding --pooling last --image-min-tokens 256 -ngl 99 -fa on -c 32768 -b 4096 -ub 4096 -np 4 --threads-http 8 --no-cache-prompt --host 0.0.0.0 --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-small","input":["Document: Paris is the capital of France."],"encoding_format":"base64"}'
```

### `t4-jina-embed-v51-small` (jina-embeddings-v5.1-omni-small on T4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=t4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu126 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-small --mode embedding --dtype float16 --attn sdpa --batch --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-small","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

### `g4-half-jina-embed-v51-small` (jina-embeddings-v5.1-omni-small on RTX PRO 6000 ×½)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu128 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-small --mode embedding --dtype bfloat16 --attn sdpa --batch --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-small","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

### `g4-quarter-jina-embed-v51-small` (jina-embeddings-v5.1-omni-small on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu128 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-small --mode embedding --dtype bfloat16 --attn sdpa --batch --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-small","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

### `g4-half-jina-embed-v51-small-gguf-q8-0` (jina-embeddings-v5.1-omni-small on RTX PRO 6000 ×½)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-embeddings-v5.1-omni-small-retrieval-GGUF'; [d(r, f, local_dir='/opt/models/jina-embed-small-gguf') for f in ('jina-embeddings-v5.1-omni-small-retrieval-Q8_0.gguf','jina-embeddings-v5.1-omni-small-retrieval-vision-mmproj-F16.gguf')]"

# 3. Start server on port 8080
/opt/jina-gguf/omni/llama-server -m /opt/models/jina-embed-small-gguf/jina-embeddings-v5.1-omni-small-retrieval-Q8_0.gguf --mmproj /opt/models/jina-embed-small-gguf/jina-embeddings-v5.1-omni-small-retrieval-vision-mmproj-F16.gguf --embedding --pooling last --image-min-tokens 256 -ngl 99 -fa on -c 32768 -b 4096 -ub 4096 -np 4 --threads-http 8 --no-cache-prompt --host 0.0.0.0 --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-small","input":["Document: Paris is the capital of France."],"encoding_format":"base64"}'
```

### `l4-jina-embed-v51-small-gguf-q8-0` (jina-embeddings-v5.1-omni-small on L4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=l4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-embeddings-v5.1-omni-small-retrieval-GGUF'; [d(r, f, local_dir='/opt/models/jina-embed-small-gguf') for f in ('jina-embeddings-v5.1-omni-small-retrieval-Q8_0.gguf','jina-embeddings-v5.1-omni-small-retrieval-vision-mmproj-F16.gguf')]"

# 3. Start server on port 8080
/opt/jina-gguf/omni/llama-server -m /opt/models/jina-embed-small-gguf/jina-embeddings-v5.1-omni-small-retrieval-Q8_0.gguf --mmproj /opt/models/jina-embed-small-gguf/jina-embeddings-v5.1-omni-small-retrieval-vision-mmproj-F16.gguf --embedding --pooling last --image-min-tokens 256 -ngl 99 -fa on -c 32768 -b 4096 -ub 4096 -np 4 --threads-http 8 --no-cache-prompt --host 0.0.0.0 --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-small","input":["Document: Paris is the capital of France."],"encoding_format":"base64"}'
```

### `l4-jina-embed-v51-small` (jina-embeddings-v5.1-omni-small on L4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=l4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-omni && /opt/venv-omni/bin/pip install -q torch==2.8.0 torchvision --index-url https://download.pytorch.org/whl/cu126 && /opt/venv-omni/bin/pip install -q transformers==5.7.0 sentence-transformers==5.6.0 peft==0.21.2 accelerate==1.2.1 einops==0.8.0 timm==1.0.12 huggingface_hub==1.33.0 numpy==1.26.4 Pillow==13.0.0 librosa==0.10.2 av==12.3.0 pypdfium2==5.15.2 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-omni/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-embeddings-v5.1-omni-small --mode embedding --dtype bfloat16 --attn sdpa --batch --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/embeddings -H 'Content-Type: application/json' -d '{"model":"jina-embeddings-v5.1-omni-small","input":["Paris is the capital of France."],"task":"retrieval.query","encoding_format":"base64","normalized":true}'
```

## Listwise reranking

| Recipe ID | Model | GPU (GCP SKU) | Dtype | Optimization | pairs/s 50t | pairs/s 256t | pairs/s 500t | Peak VRAM | Lowest $/1M pairs | BEIR |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| `g4-quarter-jina-reranker-v35` | jina-reranker-v3.5 | RTX PRO 6000 ×¼ (GCE g4-12) | bfloat16 | BF16 sdpa | 298.86 | 41.71 | 13.79 | 9.83 GB | $0.4939 | 63.2 |
| `g4-half-jina-reranker-v35` | jina-reranker-v3.5 | RTX PRO 6000 ×½ (GCE g4-24) | bfloat16 | BF16 sdpa | 556.16 | 90.32 | 28.16 | 9.99 GB | $0.5308 | 63.2 |
| `g4-quarter-jina-reranker-v35-gguf-bf16` | jina-reranker-v3.5 | RTX PRO 6000 ×¼ (GCE g4-12) | BF16 | GGUF BF16 · libllama · FlashAttn | 276.07 | 44.41 | 13.50 | 11.10 GB | $0.5347 | 63.2 |
| `l4-jina-reranker-v35` | jina-reranker-v3.5 | L4 (GCE g2) | bfloat16 | BF16 sdpa | 234.29 | 35.40 | 11.83 | 9.88 GB | $0.6058 | 63.2 |
| `g4-half-jina-reranker-v35-gguf-bf16` | jina-reranker-v3.5 | RTX PRO 6000 ×½ (GCE g4-24) | BF16 | GGUF BF16 · libllama · FlashAttn | 458.60 | 67.76 | 20.57 | 11.24 GB | $0.6437 | 63.2 |
| `t4-jina-reranker-v35-gguf-q8-0` | jina-reranker-v3.5 | T4 (GCE n1) | Q8_0 | GGUF Q8_0 · libllama · FlashAttn | 87.74 | 12.51 | 1.78 | 7.10 GB | $1.0033 | 63.2 |
| `t4-jina-reranker-v35-fp16` | jina-reranker-v3.5 | T4 (GCE n1) | float16 | FP16 sdpa | 50.75 | 5.09 | 0.00 | 13.24 GB | $1.7345 | 63.2 |

### `g4-quarter-jina-reranker-v35` (jina-reranker-v3.5 on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-rerank && /opt/venv-rerank/bin/pip install -q torch==2.8.0 --index-url https://download.pytorch.org/whl/cu128 && /opt/venv-rerank/bin/pip install -q transformers==4.57.1 accelerate==1.2.1 'huggingface_hub>=0.34.0' numpy==1.26.4 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-rerank/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-reranker-v3.5 --mode reranker --dtype bfloat16 --attn sdpa --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/rerank -H 'Content-Type: application/json' -d '{"model":"jina-reranker-v3.5","query":"What is the capital of France?","documents":["Paris is the capital of France.","Berlin is the capital of Germany."],"top_n":2}'
```

### `g4-half-jina-reranker-v35` (jina-reranker-v3.5 on RTX PRO 6000 ×½)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-rerank && /opt/venv-rerank/bin/pip install -q torch==2.8.0 --index-url https://download.pytorch.org/whl/cu128 && /opt/venv-rerank/bin/pip install -q transformers==4.57.1 accelerate==1.2.1 'huggingface_hub>=0.34.0' numpy==1.26.4 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-rerank/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-reranker-v3.5 --mode reranker --dtype bfloat16 --attn sdpa --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/rerank -H 'Content-Type: application/json' -d '{"model":"jina-reranker-v3.5","query":"What is the capital of France?","documents":["Paris is the capital of France.","Berlin is the capital of Germany."],"top_n":2}'
```

### `g4-quarter-jina-reranker-v35-gguf-bf16` (jina-reranker-v3.5 on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q fastapi uvicorn numpy tokenizers==1.0.1 safetensors huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-reranker-v3.5-GGUF'; [d(r, f, local_dir='/opt/models/jina-reranker-v35-gguf') for f in ('jina-reranker-v3.5-BF16.gguf','projector.safetensors','tokenizer.json')]"

# 3. Start server on port 8080
/opt/venv-gguf/bin/python /opt/lbhp/jina/serve_reranker_gguf.py --model /opt/models/jina-reranker-v35-gguf/jina-reranker-v3.5-BF16.gguf --projector /opt/models/jina-reranker-v35-gguf/projector.safetensors --tokenizer /opt/models/jina-reranker-v35-gguf/tokenizer.json --lib /opt/jina-gguf/rerank/libjina_rerank.so --n-ctx 32768 --n-batch 32768 --n-gpu-layers 99 --flash-attn --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/rerank -H 'Content-Type: application/json' -d '{"model":"jina-reranker-v3.5","query":"What is the capital of France?","documents":["Paris is the capital of France.","Berlin is the capital of Germany."],"top_n":2}'
```

### `l4-jina-reranker-v35` (jina-reranker-v3.5 on L4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=l4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-rerank && /opt/venv-rerank/bin/pip install -q torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126 && /opt/venv-rerank/bin/pip install -q transformers==4.57.1 accelerate==1.2.1 'huggingface_hub>=0.34.0' numpy==1.26.4 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-rerank/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-reranker-v3.5 --mode reranker --dtype bfloat16 --attn sdpa --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/rerank -H 'Content-Type: application/json' -d '{"model":"jina-reranker-v3.5","query":"What is the capital of France?","documents":["Paris is the capital of France.","Berlin is the capital of Germany."],"top_n":2}'
```

### `g4-half-jina-reranker-v35-gguf-bf16` (jina-reranker-v3.5 on RTX PRO 6000 ×½)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q fastapi uvicorn numpy tokenizers==1.0.1 safetensors huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-reranker-v3.5-GGUF'; [d(r, f, local_dir='/opt/models/jina-reranker-v35-gguf') for f in ('jina-reranker-v3.5-BF16.gguf','projector.safetensors','tokenizer.json')]"

# 3. Start server on port 8080
/opt/venv-gguf/bin/python /opt/lbhp/jina/serve_reranker_gguf.py --model /opt/models/jina-reranker-v35-gguf/jina-reranker-v3.5-BF16.gguf --projector /opt/models/jina-reranker-v35-gguf/projector.safetensors --tokenizer /opt/models/jina-reranker-v35-gguf/tokenizer.json --lib /opt/jina-gguf/rerank/libjina_rerank.so --n-ctx 32768 --n-batch 32768 --n-gpu-layers 99 --flash-attn --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/rerank -H 'Content-Type: application/json' -d '{"model":"jina-reranker-v3.5","query":"What is the capital of France?","documents":["Paris is the capital of France.","Berlin is the capital of Germany."],"top_n":2}'
```

### `t4-jina-reranker-v35-gguf-q8-0` (jina-reranker-v3.5 on T4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=t4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/build_gguf_bins.sh && python3 -m venv /opt/venv-gguf && /opt/venv-gguf/bin/pip install -q fastapi uvicorn numpy tokenizers==1.0.1 safetensors huggingface_hub==1.33.0 && /opt/venv-gguf/bin/python -c "from huggingface_hub import hf_hub_download as d; r='jinaai/jina-reranker-v3.5-GGUF'; [d(r, f, local_dir='/opt/models/jina-reranker-v35-gguf') for f in ('jina-reranker-v3.5-Q8_0.gguf','projector.safetensors','tokenizer.json')]"

# 3. Start server on port 8080
/opt/venv-gguf/bin/python /opt/lbhp/jina/serve_reranker_gguf.py --model /opt/models/jina-reranker-v35-gguf/jina-reranker-v3.5-Q8_0.gguf --projector /opt/models/jina-reranker-v35-gguf/projector.safetensors --tokenizer /opt/models/jina-reranker-v35-gguf/tokenizer.json --lib /opt/jina-gguf/rerank/libjina_rerank.so --n-ctx 32768 --n-batch 16384 --n-gpu-layers 99 --flash-attn --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/rerank -H 'Content-Type: application/json' -d '{"model":"jina-reranker-v3.5","query":"What is the capital of France?","documents":["Paris is the capital of France.","Berlin is the capital of Germany."],"top_n":2}'
```

### `t4-jina-reranker-v35-fp16` (jina-reranker-v3.5 on T4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=t4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && python3 -m venv /opt/venv-rerank && /opt/venv-rerank/bin/pip install -q torch==2.8.0 --index-url https://download.pytorch.org/whl/cu126 && /opt/venv-rerank/bin/pip install -q transformers==4.57.1 accelerate==1.2.1 'huggingface_hub>=0.34.0' numpy==1.26.4 safetensors fastapi uvicorn

# 3. Start server on port 8080
/opt/venv-rerank/bin/python /opt/lbhp/jina/serve_transformers.py --model jinaai/jina-reranker-v3.5 --mode reranker --dtype float16 --attn sdpa --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/rerank -H 'Content-Type: application/json' -d '{"model":"jina-reranker-v3.5","query":"What is the capital of France?","documents":["Paris is the capital of France.","Berlin is the capital of Germany."],"top_n":2}'
```

## Document OCR

| Recipe ID | Model | GPU (GCP SKU) | Dtype | Optimization | Conc | pages/s | Out tok/s | p50 s/page | Peak VRAM | Lowest $/1k pages | olmOCR-Bench |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `g4-full-jina-ocr-v1-fastmtp` | jina-ocr-v1 | RTX PRO 6000 ×1 (GCE g4-48) | bfloat16 | FastMTP K=3 + 64 seqs | 64 | 4.619 | 4373.0 | 6.84 | 85.93 GB | $0.1111 | 83.4 |
| `g4-quarter-jina-ocr-v1-fastmtp-c32` | jina-ocr-v1 | RTX PRO 6000 ×¼ (GCE g4-12) | bfloat16 | FastMTP K=3 + 32 seqs | 32 | 1.122 | 1063.5 | 18.95 | 21.99 GB | $0.1316 | 83.4 |
| `g4-half-jina-ocr-v1-fastmtp` | jina-ocr-v1 | RTX PRO 6000 ×½ (GCE g4-24) | bfloat16 | FastMTP K=3 + 64 seqs | 32 | 2.186 | 2072.9 | 9.62 | 44.17 GB | $0.1351 | 83.4 |
| `l4-jina-ocr-v1-fastmtp` | jina-ocr-v1 | L4 (GCE g2) | bfloat16 | FastMTP K=3 + 32 seqs | 16 | 0.617 | 584.6 | 18.84 | 21.07 GB | $0.2301 | 83.4 |

### `g4-full-jina-ocr-v1-fastmtp` (jina-ocr-v1 on RTX PRO 6000 ×1)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /mnt/nvme/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_ocr_fastmtp.py --model jinaai/jina-ocr-v1 --fastmtp --num-speculative-tokens 3 --dtype bfloat16 --max-model-len 32768 --gpu-memory-utilization 0.90 --max-num-seqs 64 --attention-backend FLASHINFER --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/chat/completions -H 'Content-Type: application/json' -d "{\"model\":\"jina-ocr-v1\",\"messages\":[{\"role\":\"user\",\"content\":[{\"type\":\"image_url\",\"image_url\":{\"url\":\"data:image/png;base64,$(base64 -w0 page.png)\"}},{\"type\":\"text\",\"text\":\"Transcribe this page to Markdown with tables as HTML and equations as LaTeX.\"}]}],\"max_tokens\":8192}"
```

### `g4-quarter-jina-ocr-v1-fastmtp-c32` (jina-ocr-v1 on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /opt/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_ocr_fastmtp.py --model jinaai/jina-ocr-v1 --fastmtp --num-speculative-tokens 3 --dtype bfloat16 --max-model-len 32768 --gpu-memory-utilization 0.88 --max-num-seqs 32 --attention-backend FLASHINFER --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/chat/completions -H 'Content-Type: application/json' -d "{\"model\":\"jina-ocr-v1\",\"messages\":[{\"role\":\"user\",\"content\":[{\"type\":\"image_url\",\"image_url\":{\"url\":\"data:image/png;base64,$(base64 -w0 page.png)\"}},{\"type\":\"text\",\"text\":\"Transcribe this page to Markdown with tables as HTML and equations as LaTeX.\"}]}],\"max_tokens\":8192}"
```

### `g4-half-jina-ocr-v1-fastmtp` (jina-ocr-v1 on RTX PRO 6000 ×½)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /opt/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_ocr_fastmtp.py --model jinaai/jina-ocr-v1 --fastmtp --num-speculative-tokens 3 --dtype bfloat16 --max-model-len 32768 --gpu-memory-utilization 0.90 --max-num-seqs 64 --attention-backend FLASHINFER --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/chat/completions -H 'Content-Type: application/json' -d "{\"model\":\"jina-ocr-v1\",\"messages\":[{\"role\":\"user\",\"content\":[{\"type\":\"image_url\",\"image_url\":{\"url\":\"data:image/png;base64,$(base64 -w0 page.png)\"}},{\"type\":\"text\",\"text\":\"Transcribe this page to Markdown with tables as HTML and equations as LaTeX.\"}]}],\"max_tokens\":8192}"
```

### `l4-jina-ocr-v1-fastmtp` (jina-ocr-v1 on L4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=l4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /opt/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_ocr_fastmtp.py --model jinaai/jina-ocr-v1 --fastmtp --num-speculative-tokens 3 --dtype bfloat16 --max-model-len 32768 --gpu-memory-utilization 0.88 --max-num-seqs 32 --attention-backend FLASHINFER --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/chat/completions -H 'Content-Type: application/json' -d "{\"model\":\"jina-ocr-v1\",\"messages\":[{\"role\":\"user\",\"content\":[{\"type\":\"image_url\",\"image_url\":{\"url\":\"data:image/png;base64,$(base64 -w0 page.png)\"}},{\"type\":\"text\",\"text\":\"Transcribe this page to Markdown with tables as HTML and equations as LaTeX.\"}]}],\"max_tokens\":8192}"
```

## Decision model

| Recipe ID | Model | GPU (GCP SKU) | Dtype | Optimization | Context | q/s | 1q q/s | p50 ms | Peak VRAM | Lowest $/1M q | Decision Idx |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `g4-quarter-jina-decision-v1-nvfp4` | jina-decision-v1 (NVFP4) | RTX PRO 6000 ×¼ (GCE g4-12) | nvfp4 | NVFP4 + CUDA graphs + 32x2048 | 32,768 | 110.61 | 46.28 | 573.1 | 22.13 GB | $1.3345 | 69.6 |
| `g4-half-jina-decision-v1-nvfp4` | jina-decision-v1 (NVFP4) | RTX PRO 6000 ×½ (GCE g4-24) | nvfp4 | NVFP4 + CUDA graphs + 64x4096 + 64K ctx | 65,536 | 216.67 | 76.49 | 294.9 | 45.46 GB | $1.3625 | 69.6 |
| `g4-full-jina-decision-v1-nvfp4` | jina-decision-v1 (NVFP4) | RTX PRO 6000 ×1 (GCE g4-48) | nvfp4 | NVFP4 + CUDA graphs + 64x4096 + 256K ctx | 262,144 | 303.29 | 113.20 | 211.7 | 90.33 GB | $1.6926 | 69.6 |
| `g4-full-jina-decision-v1-bf16` | jina-decision-v1 (BF16) | RTX PRO 6000 ×1 (GCE g4-48) | bfloat16 | BF16 + CUDA graphs + 32x2048 | 32,768 | 220.44 | 80.64 | 293.9 | 89.48 GB | $2.3288 | 69.8 |
| `l4-jina-decision-v1-nvfp4-16x2048` | jina-decision-v1 (NVFP4) | L4 (GCE g2) | nvfp4 | NVFP4 eager + 16x2048 | 32,768 | 51.36 | 32.54 | 1238.3 | 22.36 GB | $2.7637 | 69.6 |

### `g4-quarter-jina-decision-v1-nvfp4` (jina-decision-v1 on RTX PRO 6000 ×¼)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-quarter PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /opt/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_decision.py --model jinaai/jina-decision-v1-nvfp4 --dtype bfloat16 --max-model-len 32768 --max-num-seqs 32 --max-num-batched-tokens 2048 --gpu-memory-utilization 0.93 --no-enforce-eager --enable-prefix-caching --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/decisions -H 'Content-Type: application/json' -d '{"state":"API latency spiked after a credential rotation.","questions":{"owner_team":{"type":"choice","instructions":"Which team owns this incident?","criteria":{"security":"Credential leakage or auth abuse","platform":"Infrastructure and deployment"}},"is_security_incident":{"type":"noul","instructions":"Is this a security incident?"}}}'
```

### `g4-half-jina-decision-v1-nvfp4` (jina-decision-v1 on RTX PRO 6000 ×½)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-half PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /opt/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_decision.py --model jinaai/jina-decision-v1-nvfp4 --dtype bfloat16 --max-model-len 65536 --max-num-seqs 64 --max-num-batched-tokens 4096 --gpu-memory-utilization 0.94 --no-enforce-eager --enable-prefix-caching --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/decisions -H 'Content-Type: application/json' -d '{"state":"API latency spiked after a credential rotation.","questions":{"owner_team":{"type":"choice","instructions":"Which team owns this incident?","criteria":{"security":"Credential leakage or auth abuse","platform":"Infrastructure and deployment"}},"is_security_incident":{"type":"noul","instructions":"Is this a security incident?"}}}'
```

### `g4-full-jina-decision-v1-nvfp4` (jina-decision-v1 on RTX PRO 6000 ×1)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /mnt/nvme/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_decision.py --model jinaai/jina-decision-v1-nvfp4 --dtype bfloat16 --max-model-len 262144 --max-num-seqs 64 --max-num-batched-tokens 4096 --gpu-memory-utilization 0.94 --no-enforce-eager --enable-prefix-caching --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/decisions -H 'Content-Type: application/json' -d '{"state":"API latency spiked after a credential rotation.","questions":{"owner_team":{"type":"choice","instructions":"Which team owns this incident?","criteria":{"security":"Credential leakage or auth abuse","platform":"Infrastructure and deployment"}},"is_security_incident":{"type":"noul","instructions":"Is this a security incident?"}}}'
```

### `g4-full-jina-decision-v1-bf16` (jina-decision-v1 on RTX PRO 6000 ×1)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=g4-full PROV=FLEX_START bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /mnt/nvme/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_decision.py --model jinaai/jina-decision-v1 --dtype bfloat16 --max-model-len 32768 --max-num-seqs 32 --max-num-batched-tokens 2048 --gpu-memory-utilization 0.94 --no-enforce-eager --enable-prefix-caching --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/decisions -H 'Content-Type: application/json' -d '{"state":"API latency spiked after a credential rotation.","questions":{"owner_team":{"type":"choice","instructions":"Which team owns this incident?","criteria":{"security":"Credential leakage or auth abuse","platform":"Infrastructure and deployment"}},"is_security_incident":{"type":"noul","instructions":"Is this a security incident?"}}}'
```

### `l4-jina-decision-v1-nvfp4-16x2048` (jina-decision-v1 on L4)

```bash
# 1. Provision VM
NAME=lbhp-jina TIER=l4 PROV=SPOT bash scripts/deploy-vm.sh

# 2. Install runtime and fetch weights
[ -d /opt/lbhp ] || git clone https://github.com/hanxiao/low-budget-high-performance /opt/lbhp && bash /opt/lbhp/jina/setup_docker.sh && docker pull vllm/vllm-openai:v0.35.0

# 3. Start server on port 8080
docker run --rm --gpus all --network host --shm-size=4g -e HF_HOME=/root/.cache/huggingface -v /opt/hf_cache:/root/.cache/huggingface -v /opt/lbhp/jina:/opt/jina --entrypoint python3 vllm/vllm-openai:v0.35.0 /opt/jina/serve_decision.py --model jinaai/jina-decision-v1-nvfp4 --dtype bfloat16 --max-model-len 32768 --max-num-seqs 16 --max-num-batched-tokens 2048 --gpu-memory-utilization 0.94 --enforce-eager --enable-prefix-caching --port 8080

# 4. Smoke test
curl -s http://<vm-ip>:8080/v1/decisions -H 'Content-Type: application/json' -d '{"state":"API latency spiked after a credential rotation.","questions":{"owner_team":{"type":"choice","instructions":"Which team owns this incident?","criteria":{"security":"Credential leakage or auth abuse","platform":"Infrastructure and deployment"}},"is_security_incident":{"type":"noul","instructions":"Is this a security incident?"}}}'
```
