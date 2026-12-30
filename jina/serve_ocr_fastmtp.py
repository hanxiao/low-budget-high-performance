#!/usr/bin/env python3
"""Launch jina-ocr-v1 on vLLM with optional FastMTP recursive speculative decoding.

The real engine is vLLM's own OpenAI server, started as a child process with
`--served-model-name jina-ocr-v1` and an internal port. This process adds the
two things the checkpoint needs:

  * `deepseek_ocr_mtp.register()` in every vLLM process (API server, engine
    core, workers) through a small `vllm.general_plugins` distribution placed
    on PYTHONPATH, plus the snapshot directory so workers can import it.
  * Server-side OCR defaults (temperature 0, repetition_penalty 1.05,
    repetition_detection 35/35/10 as a request field, 8192 output ceiling)
    and a `/health` that reports readiness, peak VRAM and the FastMTP setting.

Endpoints exposed: GET /health, POST /v1/chat/completions.
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

import httpx
from fastapi import FastAPI, Request, Response
from fastapi.responses import JSONResponse, StreamingResponse

logger = logging.getLogger("serve_ocr_fastmtp")

IMAGE_TOKEN_INDEX = 128815
MAX_OUTPUT_TOKENS = 8192
REPETITION_DETECTION = {"max_pattern_size": 35, "min_pattern_size": 35, "min_count": 10}


def _snapshot_dir(model: str) -> str:
    if os.path.isdir(model):
        return os.path.abspath(model)
    from huggingface_hub import snapshot_download

    try:
        return snapshot_download(
            model,
            allow_patterns=["*.py", "*.json", "*.jinja", "*.txt", "*.model"],
        )
    except Exception:
        return snapshot_download(model, local_files_only=True)


def _install_plugin(plugin_id: str, target_module: str, snapshot: str) -> str:
    """Write a minimal vllm.general_plugins distribution into a temp dir and
    put it (plus the snapshot) on PYTHONPATH for spawned vLLM processes."""
    root = os.path.join(tempfile.gettempdir(), "jina_vllm_plugins", plugin_id)
    module_name = f"{plugin_id}_plugin"
    dist_info = os.path.join(root, f"{plugin_id}-plugin-0.1.0.dist-info")
    os.makedirs(dist_info, exist_ok=True)
    module_src = (
        "import sys\n\n"
        "_orig_hf_config_override = None\n\n"
        "def _compat_hf_config_override(hf_config, transformers_mtp_overrides=None):\n"
        "    if transformers_mtp_overrides is not None:\n"
        "        hf_config.update(transformers_mtp_overrides)\n"
        "        return hf_config\n"
        "    return _orig_hf_config_override(hf_config)\n\n"
        "def register():\n"
        f"    if {snapshot!r} not in sys.path:\n"
        f"        sys.path.insert(0, {snapshot!r})\n"
        f"    import {target_module}\n"
        f"    {target_module}.register()\n"
        "    global _orig_hf_config_override\n"
        "    from vllm.config.speculative import SpeculativeConfig\n"
        "    if SpeculativeConfig.hf_config_override is not _compat_hf_config_override:\n"
        "        _orig_hf_config_override = SpeculativeConfig.hf_config_override\n"
        "        SpeculativeConfig.hf_config_override = _compat_hf_config_override\n"
    )
    files = {
        os.path.join(root, f"{module_name}.py"): module_src,
        os.path.join(dist_info, "METADATA"): (
            f"Metadata-Version: 2.1\nName: {plugin_id}-plugin\nVersion: 0.1.0\n"
        ),
        os.path.join(dist_info, "entry_points.txt"): (
            f"[vllm.general_plugins]\n{plugin_id} = {module_name}:register\n"
        ),
        os.path.join(dist_info, "RECORD"): "",
    }
    for path, content in files.items():
        if not os.path.exists(path) or Path(path).read_text() != content:
            Path(path).write_text(content)

    for path in (snapshot, root):
        if path not in sys.path:
            sys.path.insert(0, path)
    parts = [p for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    for path in (root, snapshot):
        if path not in parts:
            parts.insert(0, path)
    os.environ["PYTHONPATH"] = os.pathsep.join(parts)
    return root


def _free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def _vram_info(tracker: list[float]) -> tuple[float, float | None, float | None]:
    used = total = None
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            timeout=5,
        )
        if out.returncode == 0 and out.stdout.strip():
            u, t = [float(x) for x in out.stdout.strip().splitlines()[0].split(",")]
            used, total = round(u / 1024, 3), round(t / 1024, 3)
            tracker[0] = max(tracker[0], used)
    except Exception:
        pass
    return round(tracker[0], 3), used, total


def _vllm_command(args, served_name: str, internal_port: int) -> list[str]:
    use_fastmtp = bool(args.fastmtp and args.num_speculative_tokens > 0)
    hf_overrides: dict[str, Any] = {"architectures": ["DeepseekOCRForCausalLMOCR"]}
    if use_fastmtp:
        hf_overrides.update(
            {
                "num_nextn_predict_layers": 1,
                "mtp_recursive": True,
                "image_token_index": IMAGE_TOKEN_INDEX,
            }
        )
    vllm_bin = shutil.which("vllm") or "vllm"
    cmd = [
        vllm_bin,
        "serve",
        args.model,
        "--served-model-name",
        served_name,
        "--host",
        "127.0.0.1",
        "--port",
        str(internal_port),
        "--trust-remote-code",
        "--dtype",
        args.dtype,
        "--max-model-len",
        str(args.max_model_len),
        "--gpu-memory-utilization",
        str(args.gpu_memory_utilization),
        "--max-num-seqs",
        str(args.max_num_seqs),
        "--attention-backend",
        args.attention_backend,
        "--limit-mm-per-prompt",
        json.dumps({"image": 1}),
        "--mm-processor-cache-gb",
        "0",
        "--no-enable-prefix-caching",
        "--compilation-config",
        json.dumps({"cudagraph_mode": "FULL_AND_PIECEWISE"}),
        "--override-generation-config",
        json.dumps(
            {
                "temperature": 0.0,
                "repetition_penalty": 1.05,
                "max_new_tokens": MAX_OUTPUT_TOKENS,
            }
        ),
        "--hf-overrides",
        json.dumps(hf_overrides),
    ]
    if args.enforce_eager:
        cmd.append("--enforce-eager")
    if use_fastmtp:
        cmd += [
            "--speculative-config",
            json.dumps(
                {
                    "model": args.model,
                    "num_speculative_tokens": args.num_speculative_tokens,
                    "method": "eagle",
                }
            ),
        ]
    return cmd


def _prepare_body(payload: Any, served_name: str) -> dict | JSONResponse:
    if not isinstance(payload, dict):
        return JSONResponse(
            status_code=400,
            content={"error": {"message": "request body must be a JSON object", "type": "invalid_request_error"}},
        )
    body = dict(payload)
    body["model"] = served_name
    body.setdefault("temperature", 0.0)
    body.setdefault("repetition_penalty", 1.05)
    if body.get("repetition_detection") is None:
        body["repetition_detection"] = dict(REPETITION_DETECTION)
    for field in ("max_tokens", "max_completion_tokens"):
        value = body.get(field)
        if isinstance(value, int) and value > MAX_OUTPUT_TOKENS:
            return JSONResponse(
                status_code=400,
                content={
                    "error": {
                        "message": f"{field}={value} cannot be greater than {MAX_OUTPUT_TOKENS}, "
                        "the most this model will generate.",
                        "type": "invalid_request_error",
                        "param": field,
                        "code": 400,
                    }
                },
            )
    return body


def create_app(args, internal_port: int, served_name: str) -> FastAPI:
    state: dict[str, Any] = {"proc": None, "vram_peak": [0.0]}
    use_fastmtp = bool(args.fastmtp and args.num_speculative_tokens > 0)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        cmd = _vllm_command(args, served_name, internal_port)
        logger.info("starting: %s", " ".join(cmd))
        proc = subprocess.Popen(cmd, env=os.environ.copy())
        state["proc"] = proc
        try:
            yield
        finally:
            if proc.poll() is None:
                proc.terminate()
                try:
                    proc.wait(timeout=30)
                except subprocess.TimeoutExpired:
                    proc.kill()
                    proc.wait()

    app = FastAPI(title="Jina OCR v1 FastMTP server", lifespan=lifespan)

    async def vllm_ready() -> bool:
        proc = state.get("proc")
        if proc is None or proc.poll() is not None:
            return False
        try:
            async with httpx.AsyncClient(timeout=2.0) as client:
                resp = await client.get(f"http://127.0.0.1:{internal_port}/health")
                return resp.status_code == 200
        except Exception:
            return False

    @app.get("/health")
    async def health(response: Response):
        ready = await vllm_ready()
        if not ready:
            response.status_code = 503
        peak, used, total = _vram_info(state["vram_peak"])
        return {
            "status": "ok" if ready else "unavailable",
            "ready": ready,
            "model": served_name,
            "engine": "vllm",
            "fastmtp": use_fastmtp,
            "num_speculative_tokens": args.num_speculative_tokens if use_fastmtp else 0,
            "dtype": args.dtype,
            "attention_backend": args.attention_backend,
            "max_model_len": args.max_model_len,
            "repetition_detection": REPETITION_DETECTION,
            "peak_vram_gib": peak,
            "vram_used_gib": used,
            "vram_total_gib": total,
        }

    @app.post("/v1/chat/completions")
    async def chat_completions(request: Request):
        try:
            payload = await request.json()
        except Exception:
            return JSONResponse(
                status_code=400,
                content={"error": {"message": "invalid JSON body", "type": "invalid_request_error"}},
            )
        body = _prepare_body(payload, served_name)
        if isinstance(body, JSONResponse):
            return body

        url = f"http://127.0.0.1:{internal_port}/v1/chat/completions"
        client = httpx.AsyncClient(timeout=None)
        try:
            upstream = client.build_request("POST", url, json=body)
            resp = await client.send(upstream, stream=True)
        except Exception as exc:
            await client.aclose()
            return JSONResponse(
                status_code=503,
                content={"error": {"message": f"vLLM engine unavailable: {exc}", "type": "server_error"}},
            )

        content_type = resp.headers.get("content-type", "application/json")
        if body.get("stream"):
            async def relay():
                try:
                    async for chunk in resp.aiter_raw():
                        yield chunk
                finally:
                    await resp.aclose()
                    await client.aclose()

            return StreamingResponse(relay(), status_code=resp.status_code, media_type=content_type)

        try:
            content = await resp.aread()
        finally:
            await resp.aclose()
            await client.aclose()
        return Response(content=content, status_code=resp.status_code, media_type=content_type)

    return app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve jina-ocr-v1 on vLLM with FastMTP.")
    parser.add_argument("--model", default="jinaai/jina-ocr-v1", help="HF repo id or local snapshot path")
    parser.add_argument("--served-model-name", default="jina-ocr-v1")
    parser.add_argument("--fastmtp", action=argparse.BooleanOptionalAction, default=True)
    parser.add_argument("--num-speculative-tokens", type=int, default=3, help="FastMTP K; 0 disables")
    parser.add_argument("--dtype", default="bfloat16")
    parser.add_argument("--max-model-len", type=int, default=32768)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.85)
    parser.add_argument("--max-num-seqs", type=int, default=32)
    parser.add_argument(
        "--attention-backend",
        default="FLASHINFER",
        choices=("FLASHINFER", "TRITON_ATTN", "FLASH_ATTN"),
    )
    parser.add_argument("--enforce-eager", action="store_true")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="0.0.0.0")
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = parse_args()
    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")

    snapshot = _snapshot_dir(args.model)
    _install_plugin("jina_ocr_v1", "deepseek_ocr_mtp", snapshot)
    if not args.fastmtp:
        logger.info("FastMTP disabled: standard decoding path")
    elif args.num_speculative_tokens <= 0:
        logger.warning("--num-speculative-tokens <= 0: FastMTP disabled")

    internal_port = _free_port()
    import uvicorn

    app = create_app(args, internal_port, args.served_model_name)
    uvicorn.run(app, host=args.host, port=args.port, workers=1)


if __name__ == "__main__":
    main()
