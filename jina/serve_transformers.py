#!/usr/bin/env python3
"""Serve jina-embeddings-v5.1-omni-* or jina-reranker-v3.5 from a HF checkpoint.

One process serves one model over the Jina HTTP contract:

    GET  /health
    POST /v1/embeddings   (embedding mode)
    POST /v1/rerank       (reranker mode)

Request handling mirrors jina-on-prem: task-to-prefix routing, base64 little-
endian float32 serialization, media rows isolated from text rows, matryoshka
truncation with renormalisation, 8-decimal rerank scores, and an optional
single-worker length-sorted token-budget batcher for embeddings.
"""
from __future__ import annotations

import argparse
import base64
import io
import itertools
import json
import logging
import os
import queue
import shutil
import threading
import time
from contextlib import asynccontextmanager
from typing import Any, Optional, Union

import numpy as np
import torch
import torch.nn.functional as F
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict

logger = logging.getLogger("serve_transformers")

# jina-embeddings-v5.1-omni task vocabulary and prompt prefixes
V5_TASK_ENUM = (
    "retrieval.query",
    "retrieval.passage",
    "text-matching",
    "clustering",
    "classification",
)
DEFAULT_TASK = "text-matching"
PROMPTS = {"query": "Query: ", "document": "Document: "}

# Batch packing guards, matching jina-on-prem/server/batching.py
MAX_ROWS = 512
COLLECT_ROWS = MAX_ROWS * 4
VRAM_TARGET = 0.90
MIN_TOKENS = 2048

DTYPES = {"bfloat16": torch.bfloat16, "float16": torch.float16}


def resolve_task(task: Optional[str]) -> tuple[str, str]:
    """Map a request task to (base adapter task, prompt_name)."""
    task = task or DEFAULT_TASK
    if task not in V5_TASK_ENUM:
        raise ValueError(
            f"Unknown task '{task}'. This model accepts: {', '.join(V5_TASK_ENUM)}."
        )
    base = task.partition(".")[0]
    prompt_name = "query" if task.endswith(".query") else "document"
    return base, prompt_name


def _peak_vram_gib() -> float:
    try:
        if torch.cuda.is_available():
            return round(torch.cuda.max_memory_allocated() / 2**30, 3)
    except Exception:
        pass
    return 0.0


def _decode_image(item: dict) -> Any:
    from PIL import Image

    kind = item.get("type")
    if kind == "image_base64":
        payload = item.get("image_base64") or {}
        data = payload.get("base64") or payload.get("data")
    elif kind == "image_url":
        url = (item.get("image_url") or {}).get("url", "")
        if not url.startswith("data:"):
            raise ValueError("image_url must be a data: URI")
        data = url.split(",", 1)[1]
    elif kind == "image":
        data = item.get("base64") or item.get("data")
    else:
        raise ValueError(f"Unsupported input type {kind!r}")
    if not data:
        raise ValueError("Image input is missing base64 data")
    raw = base64.b64decode(data)
    return Image.open(io.BytesIO(raw)).convert("RGB")


def _document_text(document: Any) -> str:
    return document if isinstance(document, str) else document.get("text", "")


class _Batcher:
    """Single-worker, length-sorted, token-budgeted cross-request batcher."""

    def __init__(self, encode, wait_ms: float, startup):
        self._encode = encode
        self._wait_s = max(0.0, wait_ms) / 1000.0
        self._startup = startup
        self._budget = 1
        self._ready = threading.Event()
        self._startup_error: Optional[BaseException] = None
        self._queue: "queue.Queue[Optional[tuple]]" = queue.Queue()
        self._thread = threading.Thread(target=self._run, name="model-worker", daemon=True)
        self._thread.start()
        self._ready.wait()
        if self._startup_error is not None:
            raise self._startup_error
        logger.info("batcher started: budget=%d max_rows=%d wait_ms=%.1f", self._budget, MAX_ROWS, wait_ms)

    @property
    def alive(self) -> bool:
        return self._thread.is_alive()

    @property
    def budget(self) -> int:
        return self._budget

    def submit(self, inputs: list, key: tuple, lengths: list[int]) -> list:
        job = {"inputs": inputs, "key": key, "lengths": lengths, "results": [None] * len(inputs), "error": None, "event": threading.Event()}
        self._queue.put(job)
        while not job["event"].wait(2.0):
            if not self._thread.is_alive():
                raise RuntimeError("model worker died")
        if job["error"] is not None:
            raise job["error"]
        return job["results"]

    def close(self) -> None:
        if self._thread.is_alive():
            self._queue.put(None)

    def _run(self) -> None:
        try:
            self._budget = max(int(self._startup()), 1)
        except BaseException as exc:  # noqa: BLE001
            self._startup_error = exc
        finally:
            self._ready.set()
        if self._startup_error is not None:
            return
        while True:
            first = self._queue.get()
            if first is None:
                return
            jobs = self._collect(first)
            groups: dict = {}
            for job in jobs:
                groups.setdefault(job["key"], []).append(job)
            for key, group in groups.items():
                try:
                    self._process(key, group)
                except BaseException as exc:  # noqa: BLE001
                    for job in group:
                        job["error"] = exc
                        job["event"].set()

    def _collect(self, first: dict) -> list[dict]:
        jobs = [first]
        rows = len(first["inputs"])
        while rows < COLLECT_ROWS:
            try:
                job = self._queue.get_nowait()
            except queue.Empty:
                break
            if job is None:
                self._queue.put(None)
                break
            jobs.append(job)
            rows += len(job["inputs"])
        if len(jobs) > 1 and self._wait_s > 0:
            deadline = time.monotonic() + self._wait_s
            while rows < COLLECT_ROWS:
                remaining = deadline - time.monotonic()
                if remaining <= 0:
                    break
                try:
                    job = self._queue.get(timeout=remaining)
                except queue.Empty:
                    break
                if job is None:
                    self._queue.put(None)
                    break
                jobs.append(job)
                rows += len(job["inputs"])
        return jobs

    def _process(self, key: tuple, jobs: list[dict]) -> None:
        slots, inputs, lengths = [], [], []
        for job in jobs:
            for index, item in enumerate(job["inputs"]):
                slots.append((job, index))
                inputs.append(item)
                lengths.append(job["lengths"][index])
        order = sorted(range(len(inputs)), key=lambda i: lengths[i])
        chunks = self._pack(order, lengths)
        for chunk in chunks:
            rows = [slots[i] for i in chunk]
            try:
                encoded = self._encode_with_backoff(key, [inputs[i] for i in chunk])
            except BaseException as exc:  # noqa: BLE001
                for job, _ in rows:
                    job["error"] = exc
                    job["event"].set()
                continue
            for position, (job, index) in enumerate(rows):
                job["results"][index] = encoded[position]
        for job in jobs:
            if job["error"] is None:
                job["event"].set()

    def _pack(self, order: list[int], lengths: list[int]) -> list[list[int]]:
        chunks: list[list[int]] = []
        current: list[int] = []
        longest = 0
        for index in order:
            candidate = max(longest, lengths[index])
            over = (len(current) + 1) * candidate > self._budget
            if current and (over or len(current) + 1 > MAX_ROWS):
                chunks.append(current)
                current, longest = [index], lengths[index]
            else:
                current.append(index)
                longest = candidate
        if current:
            chunks.append(current)
        return chunks

    def _encode_with_backoff(self, key: tuple, inputs: list):
        try:
            encoded = self._encode(key, inputs)
        except torch.cuda.OutOfMemoryError:
            torch.cuda.empty_cache()
            if len(inputs) == 1:
                raise
            self._budget = max(min(MIN_TOKENS, self._budget), int(self._budget * 0.7))
            logger.warning("CUDA OOM at %d rows -- budget now %d, splitting", len(inputs), self._budget)
            middle = len(inputs) // 2
            return list(self._encode_with_backoff(key, inputs[:middle])) + list(
                self._encode_with_backoff(key, inputs[middle:])
            )
        if len(encoded) != len(inputs):
            raise RuntimeError(f"model returned {len(encoded)} rows for {len(inputs)} inputs")
        return list(encoded)


class _EmbeddingService:
    def __init__(self, args):
        self.args = args
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.dtype = DTYPES[args.dtype]
        self.model = None
        self.base = None
        self.tokenizer = None
        self.processor = None
        self.context = 32768
        self.dim = 1024
        self.merged_task: Optional[str] = None
        self._active_task: Optional[str] = None
        self._solo = itertools.count(1)
        self.lock = threading.Lock()
        self._tok_lock = threading.Lock()
        self.batcher: Optional[_Batcher] = None
        self.served_name = os.path.basename(args.model.rstrip("/")) or args.model

    def load(self) -> None:
        from transformers import AutoConfig, AutoModel, AutoProcessor, AutoTokenizer

        logger.info("loading embedding model %s dtype=%s attn=%s device=%s", self.args.model, self.args.dtype, self.args.attn, self.device)
        self.processor = AutoProcessor.from_pretrained(self.args.model, trust_remote_code=True)
        self.tokenizer = getattr(self.processor, "tokenizer", None) or AutoTokenizer.from_pretrained(
            self.args.model, trust_remote_code=True
        )
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token or self.tokenizer.unk_token

        config = AutoConfig.from_pretrained(self.args.model, trust_remote_code=True)
        try:
            config._attn_implementation = self.args.attn
        except Exception:
            pass
        self.model = AutoModel.from_pretrained(
            self.args.model, trust_remote_code=True, config=config, torch_dtype=self.dtype
        )
        self.model = self.model.to(device=self.device, dtype=self.dtype).eval()
        logger.info("embedding model cast to %s; param dtype=%s", self.dtype, next(self.model.parameters()).dtype)
        self.base = (
            self.model.base_model.model
            if hasattr(self.model, "base_model") and hasattr(self.model.base_model, "model")
            else self.model
        )
        text_cfg = getattr(config, "text_config", config)
        self.context = int(getattr(text_cfg, "max_position_embeddings", 32768))
        self.dim = int(getattr(getattr(config, "text_config", config), "hidden_size", 1024))

        if self.args.merge_adapter:
            self._merge_adapter(self.args.merge_adapter)

        if self.args.compile:
            if self.args.batch:
                logger.info("torch.compile skipped: token-budget batcher changes shapes per forward")
            else:
                self._apply_compile(self.base)

        if self.args.batch:
            self.batcher = _Batcher(
                encode=self._batched_encode,
                wait_ms=self.args.batch_wait_ms,
                startup=self._initial_budget,
            )
        logger.info("embedding model ready: context=%d dim=%d batch=%s", self.context, self.dim, bool(self.batcher))

    def _apply_compile(self, module: torch.nn.Module) -> None:
        cc = os.environ.get("CC")
        compiler = shutil.which(cc) if cc is not None else (shutil.which("gcc") or shutil.which("clang"))
        if not compiler:
            logger.warning("torch.compile skipped: no C compiler for Triton")
            return
        try:
            module.forward = torch.compile(module.forward, mode="reduce-overhead", fullgraph=False)
            logger.info("torch.compile(reduce-overhead) applied to %s", type(module).__name__)
        except Exception as exc:  # noqa: BLE001
            logger.warning("torch.compile skipped: %s", exc)

    def _merge_adapter(self, task: str) -> None:
        """Merge one v5.1-omni LoRA task adapter into the base weights and drop the PEFT wrappers' adapters."""
        from safetensors.torch import load_file

        tasks = list(getattr(self.model.config, "task_names", []) or [])
        if task not in tasks:
            raise ValueError(f"Unknown adapter task '{task}'. Available: {tasks}")
        self.model.set_adapter([task])
        root = getattr(self.model, "_pretrained_path", None) or self.args.model
        if not os.path.isdir(root):
            from huggingface_hub import snapshot_download

            root = snapshot_download(root, allow_patterns=["adapters/*"])
        adapter_dir = os.path.join(root, "adapters", task)
        cfg = json.loads(open(os.path.join(adapter_dir, "adapter_config.json")).read())
        scale = float(cfg["lora_alpha"]) / float(cfg["r"])
        weights = load_file(os.path.join(adapter_dir, "adapter_model.safetensors"))

        merged = 0
        with torch.no_grad():
            for key in list(weights.keys()):
                if ".lora_A.weight" not in key:
                    continue
                bkey = key.replace(".lora_A.weight", ".lora_B.weight")
                if bkey not in weights:
                    continue
                target = key.replace("base_model.model.", "").replace(".lora_A.weight", ".weight")
                delta = (weights[bkey].float() @ weights[key].float()) * scale
                module = self.base
                try:
                    for part in target.split(".")[:-1]:
                        module = module[int(part)] if part.isdigit() else getattr(module, part)
                    weight = module.base_layer.weight if hasattr(module, "base_layer") else module.weight
                except AttributeError:
                    continue
                weight.data.add_(delta.to(device=weight.device, dtype=weight.dtype))
                merged += 1

        self.model.delete_adapter(tasks)
        self.base.set_task(task)
        self.merged_task = task
        self._active_task = task
        logger.info("merged adapter '%s' into base weights (%d projections)", task, merged)

    def _activate_task(self, task: str) -> None:
        if self.merged_task is not None:
            if task != self.merged_task:
                raise ValueError(
                    f"Model loaded with merged adapter '{self.merged_task}'; task '{task}' is not available."
                )
            return
        if self._active_task != task:
            self.model.set_adapter([task])
            self._active_task = task

    def _last_token_pool(self, hidden: torch.Tensor, attention_mask: Optional[torch.Tensor], normalized: bool) -> torch.Tensor:
        if attention_mask is not None and attention_mask.dim() == 2:
            idx = attention_mask.sum(dim=1) - 1
        else:
            idx = torch.full((hidden.shape[0],), hidden.shape[1] - 1, device=hidden.device, dtype=torch.long)
        pooled = hidden[torch.arange(hidden.shape[0], device=hidden.device), idx].float()
        if normalized:
            pooled = F.normalize(pooled, p=2, dim=-1)
        return pooled

    def _embed_text_rows(self, task: str, prompt_name: str, normalized: bool, texts: list[str]) -> list[np.ndarray]:
        self._activate_task(task)
        prefix = PROMPTS[prompt_name]
        with self._tok_lock:
            batch = self.tokenizer(
                [prefix + t for t in texts],
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=self.context,
            )
        batch = {k: v.to(self.device) for k, v in batch.items() if torch.is_tensor(v)}
        with torch.inference_mode():
            out = self.base(**batch)
        pooled = self._last_token_pool(out.last_hidden_state, batch.get("attention_mask"), normalized)
        return [row.detach().cpu().numpy().astype(np.float32, copy=False) for row in pooled]

    def _embed_image_row(self, task: str, prompt_name: str, normalized: bool, image: Any) -> np.ndarray:
        self._activate_task(task)
        prefix = PROMPTS[prompt_name]
        image_token = getattr(self.processor, "image_token", "<|image_pad|>")
        text = f"{prefix}<|vision_start|>{image_token}<|vision_end|>"
        try:
            prompt = self.processor.apply_chat_template(
                [{"role": "user", "content": text}], tokenize=False, add_generation_prompt=False
            )
        except (ValueError, AttributeError):
            prompt = text
        with self._tok_lock:
            inputs = self.processor(images=image, text=prompt, return_tensors="pt", truncation=False)
        inputs = {k: v.to(self.device) if torch.is_tensor(v) else v for k, v in inputs.items()}
        with torch.inference_mode():
            out = self.base(**inputs)
        pooled = self._last_token_pool(out.last_hidden_state, inputs.get("attention_mask"), normalized)
        return pooled[0].detach().cpu().numpy().astype(np.float32, copy=False)

    def _encode_rows(self, task: str, prompt_name: str, normalized: bool, rows: list) -> list[np.ndarray]:
        if rows and isinstance(rows[0], str):
            return self._embed_text_rows(task, prompt_name, normalized, rows)
        return [self._embed_image_row(task, prompt_name, normalized, row) for row in rows]

    def _batched_encode(self, key: tuple, rows: list) -> list[np.ndarray]:
        task, prompt_name, normalized = key[:3]
        return self._encode_rows(task, prompt_name, normalized, rows)

    def _initial_budget(self) -> int:
        if self.args.batch_tokens > 0:
            logger.info("token budget fixed by --batch-tokens: %d", self.args.batch_tokens)
            return self.args.batch_tokens
        if not torch.cuda.is_available():
            return 8192
        try:
            torch.cuda.empty_cache()
            total = torch.cuda.get_device_properties(0).total_memory
            target = int(total * VRAM_TARGET)
            sample = "semantic search over a document collection " * 64
            length = min(self.context or 512, 512)
            rows, best = 16, length * 8
            while rows <= MAX_ROWS:
                try:
                    torch.cuda.reset_peak_memory_stats()
                    self._embed_text_rows("retrieval", "document", True, [sample] * rows)
                    torch.cuda.synchronize()
                    reserved = torch.cuda.max_memory_reserved()
                    best = rows * length
                    logger.info("autotune rows=%d len=%d reserved=%.2fGB", rows, length, reserved / 1e9)
                    if reserved >= target:
                        break
                    rows *= 2
                except torch.cuda.OutOfMemoryError:
                    torch.cuda.empty_cache()
                    best = max(length, (rows // 2) * length)
                    logger.info("autotune OOM at rows=%d, backing off", rows)
                    break
            torch.cuda.empty_cache()
            budget = max(4096, int(best * 0.85))
            logger.info("autotuned token budget: %d", budget)
            return budget
        except Exception as exc:  # noqa: BLE001
            logger.warning("token-budget autotune failed (%s); using 8192", exc)
            return 8192

    @property
    def alive(self) -> bool:
        return self.model is not None and (self.batcher is None or self.batcher.alive)

    def close(self) -> None:
        if self.batcher is not None:
            self.batcher.close()

    def _token_lengths(self, texts: list[str], cap: Optional[int]) -> list[int]:
        if not texts:
            return []
        with self._tok_lock:
            encoded = self.tokenizer(texts, add_special_tokens=True)["input_ids"]
        lengths = [len(ids) if isinstance(ids, list) else int(len(ids)) for ids in encoded]
        if cap:
            lengths = [min(n, cap) for n in lengths]
        return lengths

    def handle_embeddings(self, req: "EmbeddingRequest") -> dict:
        base_task, prompt_name = resolve_task(req.task)
        if self.merged_task is not None and base_task != self.merged_task:
            raise ValueError(
                f"Model loaded with merged adapter '{self.merged_task}'; task '{req.task}' is not available."
            )
        encoding = req.encoding_format or req.embedding_type or "float"
        if encoding not in ("float", "base64"):
            raise ValueError(f"Unsupported encoding_format '{encoding}'; use 'float' or 'base64'.")
        if req.dimensions is not None and not (1 <= req.dimensions <= self.dim):
            raise ValueError(f"dimensions must be between 1 and {self.dim}, got {req.dimensions}.")

        items = req.input if isinstance(req.input, list) else [req.input]
        if not items:
            raise ValueError("input must contain at least one item")

        rows: list[Any] = []
        raw_lengths: list[Optional[int]] = []
        for item in items:
            if isinstance(item, str):
                rows.append(item)
                raw_lengths.append(None)
            elif isinstance(item, dict):
                if item.get("type") in ("image_base64", "image_url", "image"):
                    rows.append(_decode_image(item))
                    raw_lengths.append(1)
                elif item.get("type") == "text" or ("text" in item and "type" not in item):
                    rows.append(str(item.get("text", "")))
                    raw_lengths.append(None)
                else:
                    raise ValueError(f"Unsupported input item: {item!r}")
            else:
                raise ValueError(f"Unsupported input item type: {type(item).__name__}")

        text_indices = [i for i, row in enumerate(rows) if isinstance(row, str)]
        if text_indices:
            raw = self._token_lengths([rows[i] for i in text_indices], cap=None)
            if not req.truncate and any(n > self.context for n in raw):
                raise HTTPException(
                    status_code=400,
                    detail=f"Input text exceeds the model's maximum of {self.context} tokens. "
                    "Use 'truncate: true' to automatically truncate, or split into smaller chunks.",
                )
            capped = [min(n, self.context) for n in raw]
            for i, n in zip(text_indices, capped):
                raw_lengths[i] = n
        n_tokens = sum(int(n or 0) for n in raw_lengths)

        results: list[Optional[np.ndarray]] = [None] * len(rows)
        if self.batcher is not None:
            if text_indices:
                texts = [rows[i] for i in text_indices]
                lengths = [min(int(raw_lengths[i] or 0) + 8, self.context) for i in text_indices]
                out = self.batcher.submit(texts, (base_task, prompt_name, req.normalized), lengths)
                for i, vec in zip(text_indices, out):
                    results[i] = vec
            for i, row in enumerate(rows):
                if isinstance(row, str):
                    continue
                out = self.batcher.submit(
                    [row], (base_task, prompt_name, req.normalized, next(self._solo)), [self.context]
                )
                results[i] = out[0]
        else:
            with self.lock:
                if text_indices:
                    out = self._encode_rows(base_task, prompt_name, req.normalized, [rows[i] for i in text_indices])
                    for i, vec in zip(text_indices, out):
                        results[i] = vec
                for i, row in enumerate(rows):
                    if isinstance(row, str):
                        continue
                    results[i] = self._encode_rows(base_task, prompt_name, req.normalized, [row])[0]

        embeddings = np.stack([np.asarray(vec, dtype=np.float32) for vec in results])
        if req.dimensions is not None:
            embeddings = embeddings[:, : req.dimensions]
            if req.normalized:
                norms = np.linalg.norm(embeddings, axis=-1, keepdims=True)
                embeddings = embeddings / np.where(norms > 0, norms, 1.0)

        data = []
        for index, vector in enumerate(embeddings):
            if encoding == "base64":
                value: Any = base64.b64encode(np.asarray(vector, dtype="<f4").tobytes()).decode("ascii")
            else:
                value = [float(x) for x in vector]
            data.append({"object": "embedding", "index": index, "embedding": value})
        return {
            "model": req.model or self.served_name,
            "object": "list",
            "usage": {"total_tokens": n_tokens, "prompt_tokens": n_tokens},
            "data": data,
        }


class _RerankerService:
    def __init__(self, args):
        self.args = args
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        self.dtype = DTYPES[args.dtype]
        self.model = None
        self.tokenizer = None
        self.context = 131072
        self.lock = threading.Lock()
        self._tok_lock = threading.Lock()
        self.served_name = os.path.basename(args.model.rstrip("/")) or args.model

    def load(self) -> None:
        from transformers import AutoModel, AutoTokenizer

        logger.info("loading reranker %s dtype=%s attn=%s device=%s", self.args.model, self.args.dtype, self.args.attn, self.device)
        kwargs: dict = dict(
            trust_remote_code=True,
            torch_dtype=self.dtype,
            low_cpu_mem_usage=True,
            attn_implementation=self.args.attn,
        )
        self.model = AutoModel.from_pretrained(self.args.model, **kwargs).to(device=self.device, dtype=self.dtype).eval()
        logger.info("reranker cast to %s; param dtype=%s", self.dtype, next(self.model.parameters()).dtype)
        self.tokenizer = AutoTokenizer.from_pretrained(self.args.model, trust_remote_code=True)
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token or self.tokenizer.unk_token
        self.context = int(getattr(self.model.config, "max_position_embeddings", 131072))
        if self.args.compile:
            cc = os.environ.get("CC")
            compiler = shutil.which(cc) if cc is not None else (shutil.which("gcc") or shutil.which("clang"))
            if not compiler:
                logger.warning("torch.compile skipped: no C compiler for Triton")
            else:
                try:
                    self.model.forward = torch.compile(self.model.forward, mode="reduce-overhead", fullgraph=False)
                    logger.info("torch.compile(reduce-overhead) applied to reranker")
                except Exception as exc:  # noqa: BLE001
                    logger.warning("torch.compile skipped: %s", exc)
        attn = getattr(self.model.config, "_attn_implementation", self.args.attn)
        logger.info("reranker ready: attn=%s context=%d", attn, self.context)

    @property
    def alive(self) -> bool:
        return self.model is not None

    def close(self) -> None:
        pass

    def _token_lengths(self, texts: list[str], cap: Optional[int]) -> list[int]:
        if not texts:
            return []
        with self._tok_lock:
            encoded = self.tokenizer(texts, add_special_tokens=True)["input_ids"]
        lengths = [len(ids) for ids in encoded]
        if cap:
            lengths = [min(n, cap) for n in lengths]
        return lengths

    def _clip(self, text: str, max_tokens: int) -> str:
        with self._tok_lock:
            ids = self.tokenizer(text, add_special_tokens=False)["input_ids"]
            if len(ids) <= max_tokens:
                return text
            return self.tokenizer.decode(ids[:max_tokens], skip_special_tokens=True)

    def handle_rerank(self, req: "RerankRequest") -> dict:
        if not req.query:
            raise ValueError("query must be non-empty")
        if not req.documents:
            raise ValueError("documents must contain at least one document")
        texts = [_document_text(doc) for doc in req.documents]
        if req.max_doc_length:
            texts = [self._clip(text, req.max_doc_length) for text in texts]
        raw_lengths = self._token_lengths([req.query] + texts, cap=None)
        if not req.truncate and any(n > self.context for n in raw_lengths):
            raise HTTPException(
                status_code=400,
                detail=f"Input exceeds the model's maximum of {self.context} tokens. "
                "Use 'truncate: true' to automatically truncate, or split into smaller chunks.",
            )
        n_tokens = sum(min(n, self.context) for n in raw_lengths)
        top_n = req.top_n if req.top_n is not None else req.top_k
        if top_n is not None and top_n < 0:
            raise ValueError("top_n must be non-negative")

        with self.lock, torch.inference_mode():
            ranked = self.model.rerank(
                req.query, texts, top_n=top_n, return_embeddings=req.return_embeddings
            )

        results = []
        for item in ranked:
            index = int(item["index"])
            result: dict = {
                "index": index,
                "relevance_score": round(float(item["relevance_score"]), 8),
            }
            if req.return_documents:
                result["document"] = {"text": _document_text(req.documents[index])}
            if req.return_embeddings and item.get("embedding") is not None:
                vector = F.normalize(torch.as_tensor(item["embedding"], dtype=torch.float32), dim=-1)
                result["embedding"] = vector.tolist()
            results.append(result)
        return {
            "model": req.model or self.served_name,
            "object": "list",
            "usage": {"total_tokens": n_tokens},
            "results": results,
        }


class EmbeddingRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    model: Optional[str] = None
    input: Union[str, list[Any]]
    task: Optional[str] = None
    encoding_format: Optional[str] = None
    embedding_type: Optional[str] = None
    normalized: bool = True
    dimensions: Optional[int] = None
    truncate: bool = True


class RerankRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    model: Optional[str] = None
    query: str
    documents: list[Any]
    top_n: Optional[int] = None
    top_k: Optional[int] = None
    return_documents: bool = True
    return_embeddings: bool = False
    max_doc_length: Optional[int] = None
    truncate: bool = True


def create_app(args) -> FastAPI:
    state: dict = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        service = _EmbeddingService(args) if args.mode == "embedding" else _RerankerService(args)
        try:
            service.load()
            state["service"] = service
            yield
        finally:
            service.close()

    app = FastAPI(title="Jina Transformers server", lifespan=lifespan)

    @app.get("/health")
    def health(response: Response):
        service = state.get("service")
        ready = service is not None and service.alive
        if not ready:
            response.status_code = 503
        payload = {
            "status": "ok" if ready else "unavailable",
            "ready": ready,
            "model": getattr(service, "served_name", os.path.basename(args.model.rstrip("/"))),
            "mode": args.mode,
            "dtype": args.dtype,
            "attn": args.attn,
            "device": getattr(service, "device", None),
            "peak_vram_gib": _peak_vram_gib(),
        }
        if isinstance(service, _EmbeddingService):
            payload.update(
                {
                    "batching": service.batcher is not None,
                    "batch_tokens": service.batcher.budget if service.batcher is not None else 0,
                    "merged_adapter": service.merged_task,
                    "compile": bool(args.compile and not args.batch),
                }
            )
        elif isinstance(service, _RerankerService):
            payload["compile"] = bool(args.compile)
        return payload

    @app.post("/v1/embeddings")
    def embeddings(req: EmbeddingRequest):
        service = state.get("service")
        if not isinstance(service, _EmbeddingService):
            raise HTTPException(status_code=400, detail="This server is running in reranker mode; use /v1/rerank.")
        try:
            return service.handle_embeddings(req)
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except torch.cuda.OutOfMemoryError as exc:
            raise HTTPException(status_code=413, detail="Input exhausted GPU memory.") from exc

    @app.post("/v1/rerank")
    def rerank(req: RerankRequest):
        service = state.get("service")
        if not isinstance(service, _RerankerService):
            raise HTTPException(status_code=400, detail="This server is running in embedding mode; use /v1/embeddings.")
        try:
            return service.handle_rerank(req)
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except torch.cuda.OutOfMemoryError as exc:
            raise HTTPException(status_code=413, detail="Input exhausted GPU memory.") from exc

    return app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve Jina v5.1-omni embeddings or jina-reranker-v3.5.")
    parser.add_argument("--model", required=True, help="HF repo id or local checkpoint path")
    parser.add_argument("--mode", choices=("embedding", "reranker"), default="embedding")
    parser.add_argument("--dtype", choices=("bfloat16", "float16"), default="bfloat16")
    parser.add_argument("--attn", choices=("sdpa", "flash_attention_2"), default="sdpa")
    parser.add_argument("--batch", action="store_true", help="Cross-request token-budget batching (embeddings)")
    parser.add_argument("--batch-tokens", type=int, default=0, help="Token budget; 0 auto-tunes at startup")
    parser.add_argument("--batch-wait-ms", type=float, default=5.0, help="Coalescing window when requests overlap")
    parser.add_argument("--compile", action="store_true", help="torch.compile(reduce-overhead) when not batching")
    parser.add_argument("--merge-adapter", default=None, help="Merge one v5.1-omni LoRA task adapter at load")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="0.0.0.0")
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = parse_args()
    if args.mode == "reranker" and args.merge_adapter:
        raise SystemExit("--merge-adapter is only valid in embedding mode")
    if args.mode == "reranker" and args.batch:
        logger.warning("--batch is only used in embedding mode; ignored for reranker")
    import uvicorn

    app = create_app(args)
    uvicorn.run(app, host=args.host, port=args.port, workers=1)


if __name__ == "__main__":
    main()
