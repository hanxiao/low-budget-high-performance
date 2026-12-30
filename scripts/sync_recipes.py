#!/usr/bin/env python3
"""Deterministically regenerate all recipes/*.md from catalog.json so every recipe stays in sync."""
import json, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
cat = json.load(open(os.path.join(ROOT, "catalog.json")))
machines = cat["machines"]
llm_recipes = cat["recipes"]

def usd(mkey, field):
    return f"${machines[mkey][field]:.2f}/h"

flashnext = next((r for r in llm_recipes if r["id"] == "g4-half-flashnext-iq1s"), None)
MODE_LABEL = {"spot": "Spot", "flex-start": "Flex", "on-demand": "OD", "serverless": "active"}
flashnext_mode = MODE_LABEL[flashnext["price_mode_best"]] if flashnext else "lowest"
flashnext_cost = f"${flashnext['usd_per_m_out_best']:.2f}/M {flashnext_mode}" if flashnext else ""

TIER_META = {
    "t4": ("recipes/t4.md", "T4 16 GB (GCE `n1-standard-4`)", [
        f"16 GB GDDR6, 320 GB/s bandwidth, 15 GB host RAM. {usd('t4', 'usd_hr_ondemand')} on-demand, {usd('t4', 'usd_hr_spot')} Spot (lowest).",
        "ECC is disabled automatically on boot by `scripts/deploy-vm.sh`.",
    ]),
    "l4": ("recipes/l4.md", "L4 24 GB (GCE `g2-standard-8`)", [
        f"24 GB GDDR6, 300 GB/s bandwidth, 32 GB host RAM. {usd('l4', 'usd_hr_ondemand')} on-demand, {usd('l4', 'usd_hr_spot')} Spot (lowest).",
        "ECC is disabled automatically on boot by `scripts/deploy-vm.sh`. When US zones are stocked out, `asia-southeast1-a` has steady capacity.",
    ]),
    "g4-quarter": ("recipes/g4-quarter.md", "RTX PRO 6000 x1/4 24 GB (GCE `g4-standard-12`, MIG `1g.24gb`)", [
        f"24 GB GDDR7 Blackwell, ~381 GB/s bandwidth, 12 vCPU, 45 GiB host RAM. {usd('g4-quarter', 'usd_hr_flex')} DWS Flex-Start, {usd('g4-quarter', 'usd_hr_ondemand')} on-demand, {usd('g4-quarter', 'usd_hr_spot')} Spot (lowest).",
        "Fractional G4 exposes an SR-IOV vGPU (`10de:2bb5`). `scripts/deploy-vm.sh` boots clean `ubuntu-2404-lts-amd64` on `hyperdisk-balanced` with `--scopes=cloud-platform`, installs `gs://gce-nvidia-vgpu-drivers/G4_VGPU/NVIDIA-Linux-x86_64-580.159.03-grid-gcp.run`, and registers `nvidia-cuda-runtime-cu12` and `nvidia-cublas-cu12` via `ldconfig`.",
    ]),
    "g4-half": ("recipes/g4-half.md", "RTX PRO 6000 x1/2 48 GB (GCE `g4-standard-24`, MIG `2g.48gb`)", [
        f"48 GB GDDR7 Blackwell, 765 GB/s bandwidth, 24 vCPU, 90 GiB host RAM, 750 GiB Local SSD. {usd('g4-half', 'usd_hr_flex')} DWS Flex-Start, {usd('g4-half', 'usd_hr_ondemand')} on-demand, {usd('g4-half', 'usd_hr_spot')} Spot (lowest).",
        f"Uses the same GRID vGPU driver and CUDA 12 runtime bootstrap automated by `scripts/deploy-vm.sh`. With 48 GB VRAM plus 90 GiB RAM, `g4-standard-24` runs 125B Qwen3.8-Flash-Next (`UD-IQ1_S`, AA 28.0) with vision and MTP at 170.1 tok/s ({flashnext_cost}) by placing the 26.8 GB per-layer n-gram table in host RAM.",
    ]),
    "cr-half": ("recipes/cloudrun-half.md", "RTX PRO 6000 x1/2 48 GB (Cloud Run 0.5 GPU, serverless)", [
        f"48 GB GDDR7 Blackwell, 765 GB/s bandwidth, 10 vCPU, 40 GiB RAM. {usd('cr-half', 'best_usd_hr')} active (lowest), billed per second, scales to zero.",
        "Deploy with `scripts/g beta run services replace` because fractional Cloud Run GPUs require the BETA launch stage. Weights mount read-only from `gs://jinaai-dev-lbhp-weights`.",
    ]),
    "g4-full": ("recipes/g4-full.md", "RTX PRO 6000 x1 96 GB (GCE `g4-standard-48`)", [
        f"96 GB GDDR7 Blackwell, 1,524 GB/s bandwidth, 48 vCPU, 180 GiB host RAM, 4 x 375 GiB Local Titanium NVMe RAID0 ($0/h extra). {usd('g4-full', 'usd_hr_flex')} DWS Flex-Start, {usd('g4-full', 'usd_hr_ondemand')} on-demand, {usd('g4-full', 'usd_hr_spot')} Spot (lowest).",
        "Boots `common-cu129-ubuntu-2404-nvidia-580` on `hyperdisk-balanced` with 0 or 4 local NVMe SSDs. Serves 560B Ling-3.3-flash (AA 41.0, 55.5 tok/s), 763B DeepSeek-V4.1-Flash-1214 (AA 38.0, 82.2 tok/s), 594B Inkling-2-Small (AA 31.0), MiniMax-M3.1-Flash (AA 29.0), and 320B GLM-5.3-Flash (AA 28.0, 129.1 tok/s) on one GPU.",
    ]),
    "cr-full": ("recipes/cloudrun-full.md", "RTX PRO 6000 x1 96 GB (Cloud Run 1 GPU, serverless)", [
        f"96 GB GDDR7 Blackwell, 1,524 GB/s bandwidth, 20 vCPU, 80 GiB RAM. {usd('cr-full', 'best_usd_hr')} active (lowest), scales to zero.",
        "Includes both `llama.cpp` single-slot GGUF YAMLs and 8-slot SGLang v0.5.22 ModelOpt NVFP4/FP8 production deployments.",
    ]),
}

for mkey, (rel_path, title, intros) in TIER_META.items():
    recs = [r for r in llm_recipes if r["machine_key"] == mkey]
    recs.sort(key=lambda x: (-(x.get("aa_v5") or -1), x["usd_per_m_out_best"]))
    lines = [f"# {title}\n"]
    for p in intros:
        lines.append(f"{p}\n")
    lines.append("## Verified models\n")
    lines.append("| Recipe ID | Model | Engine | AA v5 | Image | Quant | Speculation | Context | Prefill (6k / 50k) | Decode on / off | Lowest $/M out |")
    lines.append("| --- | --- | --- | ---: | :---: | --- | --- | ---: | --- | --- | ---: |")
    for r in recs:
        pf = f"{r['prefill_short_tps']:.0f} / {r['prefill_long_tps']:.0f}" if r.get("prefill_long_tps") else (f"{r['prefill_short_tps']:.0f}" if r.get("prefill_short_tps") else "-")
        aa = f"{r['aa_v5']:.1f}".rstrip("0").rstrip(".") if r.get("aa_v5") is not None else "-"
        lines.append(f"| `{r['id']}` | {r['model']} | {r['engine']} | {aa} | {'Yes' if r.get('vision') else 'No'} | {r['quant']} | {r['speculation']} | {r['ctx']:,} | {pf} | {r['decode_thinking_on_tps']} / {r['decode_thinking_off_tps']} | ${r['usd_per_m_out_best']:.2f} |")
    lines.append("\n## Deploy commands\n")
    for r in recs:
        lines.append(f"### `{r['id']}` ({r['model']})\n")
        lines.append("```bash")
        if r["engine"] == "SGLang":
            lines.append(r["launch_cmd"])
        elif r["deploy_type"] == "cloudrun":
            lines.append(r["launch_cmd"])
        else:
            lines.append("# 1. Provision VM and download weights")
            lines.append(r["launch_cmd"])
            if r.get("setup_cmd"):
                lines.append("")
                lines.append("# 1b. Build the model-specific engine on the VM")
                lines.append(r["setup_cmd"])
            lines.append("")
            lines.append("# 2. Start OpenAI-compatible server on port 8080")
            lines.append(f"HOST=<vm-ip> RECIPE={r['id']} bash scripts/serve.sh")
            lines.append("")
            lines.append("# Direct llama-server command (runs on VM):")
            lines.append(r["serve_cmd"])
        lines.append("```\n")
    with open(os.path.join(ROOT, rel_path), "w") as f:
        f.write("\n".join(lines))
    print(f"synced {rel_path} ({len(recs)} recipes)")

# Also regenerate recipes/media.md with FULL copy-pasteable deploy + run commands for ALL 29 media configs!
m_lines = [
    "# Image, video, speech, and music deployment recipes\n",
    "All media workloads run on PyTorch 2.11 (`cu128`) with `diffusers`, `kokoro`, `chatterbox-tts`, `qwen-tts`, and `ACE-Step`. Provision any VM tier with `scripts/deploy-vm.sh` and install the Python environment once.\n",
    "```bash",
    "python3 -m venv /opt/venv",
    "/opt/venv/bin/pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128",
    "/opt/venv/bin/pip install \"git+https://github.com/huggingface/diffusers.git\" transformers accelerate safetensors soundfile scipy imageio imageio-ffmpeg",
    "/opt/venv/bin/pip install kokoro misaki chatterbox-tts",
    "```\n",
]

for sec_key, sec_title, hdr, row_fn in [
    ("image", "Image generation (1024x1024)",
     "| Recipe ID | Model | AA Elo | Edit | NVIDIA GPU (GCP SKU) | sec/img | imgs/hr | Peak VRAM | Lowest $/1k imgs |\n| --- | --- | ---: | :---: | --- | ---: | ---: | ---: | ---: |",
     lambda r: f"| `{r['id']}` | {r['model']} | {r['elo']} | {'Yes' if r['edit'] else 'No'} | {r['gpu_name']} ({r['gcp_short']}) | {r['sec_per_img']} | {r['imgs_per_hr']:.0f} | {r['peak_vram_gib']} GB | ${r['usd_per_1k_best']:.2f} |"),
    ("video", "Video generation (5s clips)",
     "| Recipe ID | Model | Output | I2V | NVIDIA GPU (GCP SKU) | sec/clip | clips/hr | Peak VRAM | Lowest $/min video |\n| --- | --- | --- | :---: | --- | ---: | ---: | ---: | ---: |",
     lambda r: f"| `{r['id']}` | {r['model']} | {r['resolution']} {r['fps']}fps | {'Yes' if r['i2v'] else 'No'} | {r['gpu_name']} ({r['gcp_short']}) | {r['sec_per_clip']:.1f} | {r['clips_per_hr']} | {r['peak_vram_gib']} GB | ${r['usd_per_min_best']:.2f} |"),
    ("audio", "Speech (TTS) and music generation",
     "| Recipe ID | Model | Type | Speech Elo | NVIDIA GPU (GCP SKU) | Speed | Peak VRAM | Lowest $/hr audio |\n| --- | --- | --- | ---: | --- | ---: | ---: | ---: |",
     lambda r: f"| `{r['id']}` | {r['model']} | {r['sub'].upper()} | {r['elo'] or '-'} | {r['gpu_name']} ({r['gcp_short']}) | {r['rtf']}x RT | {r['peak_vram_gib']} GB | ${r['usd_per_hr_audio_best']:.4f} |"),
]:
    recs = cat["media"][sec_key]
    m_lines.append(f"## {sec_title}\n")
    m_lines.append(hdr)
    for r in recs:
        m_lines.append(row_fn(r))
    m_lines.append("\n### Deploy commands\n")
    for r in recs:
        m_lines.append(f"#### `{r['id']}` ({r['model']} on {r['gpu_name']})\n")
        m_lines.append("```bash")
        m_lines.append(r["launch_cmd"])
        m_lines.append(r["serve_cmd"])
        m_lines.append("```\n")

with open(os.path.join(ROOT, "recipes/media.md"), "w") as f:
    f.write("\n".join(m_lines))
print(f"synced recipes/media.md ({sum(len(v) for v in cat['media'].values())} recipes)")

# Regenerate recipes/jina.md from catalog.json["jina"]
jina_recipes = cat.get("jina") or []
j_lines = [
    "# Jina AI model recipes\n",
    "32 verified GCP GPU configurations across four Jina AI model families: multimodal embeddings, listwise reranking, document OCR, and the decision model. Measured 2026-12-29. Unit cost is `usd_hr / (throughput * 3600 / cost_divisor)` at us-central1 rates.\n",
    "Embeddings and reranking run `jina/serve_transformers.py` on PyTorch 2.8.0 with Transformers, or `llama.cpp` GGUF via `jina/build_gguf_bins.sh` with `llama-server` and `jina/serve_reranker_gguf.py`. OCR and decision run `jina/serve_ocr_fastmtp.py` and `jina/serve_decision.py` on `vllm/vllm-openai:v0.35.0`, installed by `jina/setup_docker.sh`.\n",
]

JINA_SECTIONS = [
    (
        "embedding",
        "## Multimodal embeddings\n",
        "| Recipe ID | Model | GPU (GCP SKU) | Dtype | Optimization | Conc | tok/s | Peak VRAM | Lowest $/1M tok | 5-Bench | Context |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        lambda r: (
            f"| `{r['id']}` | {r['model']} | {r['gpu_name']} ({r['gcp_short']}) | {r['dtype']} | "
            f"{r['optimization']} | {r['concurrency']} | {r['throughput_val']:.1f} | {r['peak_vram_gib']:.2f} GB | "
            f"${r['unit_cost_best']:.4f} | {r['quality_score']} | {r['ctx']:,} |"
        ),
    ),
    (
        "reranker",
        "## Listwise reranking\n",
        "| Recipe ID | Model | GPU (GCP SKU) | Dtype | Optimization | pairs/s 50t | pairs/s 256t | pairs/s 500t | Peak VRAM | Lowest $/1M pairs | BEIR |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |",
        lambda r: (
            f"| `{r['id']}` | {r['model']} | {r['gpu_name']} ({r['gcp_short']}) | {r['dtype']} | "
            f"{r['optimization']} | {r['throughput_val']:.2f} | {r['metrics']['pairs_per_s_256t']:.2f} | "
            f"{r['metrics']['pairs_per_s_500t']:.2f} | {r['peak_vram_gib']:.2f} GB | "
            f"${r['unit_cost_best']:.4f} | {r['quality_score']} |"
        ),
    ),
    (
        "ocr",
        "## Document OCR\n",
        "| Recipe ID | Model | GPU (GCP SKU) | Dtype | Optimization | Conc | pages/s | Out tok/s | p50 s/page | Peak VRAM | Lowest $/1k pages | olmOCR-Bench |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        lambda r: (
            f"| `{r['id']}` | {r['model']} | {r['gpu_name']} ({r['gcp_short']}) | {r['dtype']} | "
            f"{r['optimization']} | {r['concurrency']} | {r['throughput_val']:.3f} | "
            f"{r['metrics']['out_tok_per_s']:.1f} | {r['latency_p50_ms'] / 1000:.2f} | {r['peak_vram_gib']:.2f} GB | "
            f"${r['unit_cost_best']:.4f} | {r['quality_score']} |"
        ),
    ),
    (
        "decision",
        "## Decision model\n",
        "| Recipe ID | Model | GPU (GCP SKU) | Dtype | Optimization | Context | q/s | 1q q/s | p50 ms | Peak VRAM | Lowest $/1M q | Decision Idx |",
        "| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
        lambda r: (
            f"| `{r['id']}` | {r['model']} ({r['metrics']['quant'].upper()}) | {r['gpu_name']} ({r['gcp_short']}) | "
            f"{r['dtype']} | {r['optimization']} | {r['ctx']:,} | {r['throughput_val']:.2f} | "
            f"{r['metrics']['questions_per_s_1q']:.2f} | {r['latency_p50_ms']:.1f} | {r['peak_vram_gib']:.2f} GB | "
            f"${r['unit_cost_best']:.4f} | {r['quality_score']} |"
        ),
    ),
]

for task_key, title, header, rule, row_fn in JINA_SECTIONS:
    recs = [r for r in jina_recipes if r["task"] == task_key]
    recs.sort(key=lambda r: (r["unit_cost_best"], r["id"]))
    j_lines.append(title)
    j_lines.append(header)
    j_lines.append(rule)
    for r in recs:
        j_lines.append(row_fn(r))
    j_lines.append("")
    for r in recs:
        j_lines.append(f"### `{r['id']}` ({r['model']} on {r['gpu_name']})\n")
        j_lines.append("```bash")
        j_lines.append("# 1. Provision VM")
        j_lines.append(r["launch_cmd"])
        j_lines.append("")
        j_lines.append("# 2. Install runtime and fetch weights")
        j_lines.append(r["setup_cmd"])
        j_lines.append("")
        j_lines.append("# 3. Start server on port 8080")
        j_lines.append(r["serve_cmd"])
        j_lines.append("")
        j_lines.append("# 4. Smoke test")
        j_lines.append(r["client_cmd"])
        j_lines.append("```\n")

with open(os.path.join(ROOT, "recipes/jina.md"), "w") as f:
    f.write("\n".join(j_lines))
print(f"synced recipes/jina.md ({len(jina_recipes)} recipes)")
