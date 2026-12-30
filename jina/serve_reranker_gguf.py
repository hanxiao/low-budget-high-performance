#!/usr/bin/env python3
"""Serve jina-reranker-v3.5 from GGUF through a persistent llama.cpp context.

One process loads the GGUF backbone, projector and tokenizer once and scores
requests in-process through libjina_rerank.so with no subprocess spawn or model
reload per query. Prompt formatting, block splitting, dual-matching token
positions, weighted query fusion and cosine scoring mirror the official
jinaai/jina-reranker-v3.5-GGUF/rerank.py reference.

Endpoints exposed: GET /health, POST /v1/rerank.
"""
from __future__ import annotations

import argparse
import ctypes
import json
import logging
import os
import re
import struct
import threading
from contextlib import asynccontextmanager
from typing import Any, Optional, Union

import numpy as np
from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict

logger = logging.getLogger("serve_reranker_gguf")

SERVED_MODEL = "jina-reranker-v3.5"

DOC_EMBED_TOKEN_ID = 151670  # <|embed_token|>  - marks each document position
QUERY_EMBED_TOKEN_ID = 151671  # <|rerank_token|> - marks query (early + late)

_SYSTEM_PROMPT = (
    "<|im_start|>system\n"
    "You are a search relevance expert who can determine a ranking of the passages based on "
    "how relevant they are to the query. If the query is a question, how relevant a passage is "
    "depends on how well it answers the question. If not, try to analyze the intent of the query "
    "and assess how well each passage satisfies the intent. If an instruction is provided, you "
    "should follow the instruction when determining the ranking."
    "<|im_end|>\n<|im_start|>user\n"
)
_SUFFIX_NO_THINK = "<|im_end|>\n<|im_start|>assistant\n thinking\n\n</think>\n\n"

DOC_EMBED_TOKEN = "<|embed_token|>"
QUERY_EMBED_TOKEN = "<|rerank_token|>"
_SPECIAL_TOKEN_STRINGS = {DOC_EMBED_TOKEN, QUERY_EMBED_TOKEN, "<|score_token|>"}


def _quant_from_path(path: str) -> str:
    name = os.path.basename(path)
    match = re.search(r"((?:IQ\d+|Q\d+)_[A-Z0-9_]+|BF16|F16|F32)\.gguf$", name, re.IGNORECASE)
    return match.group(1).upper() if match else "unknown"


# ---------------------------------------------------------------------------
# MLP projector (pure NumPy, no PyTorch)
# ---------------------------------------------------------------------------


class MLPProjector:
    """Two-layer MLP: Linear(hidden->512) -> ReLU -> Linear(512->512), bias=False."""

    def __init__(self, w0: np.ndarray, w2: np.ndarray):
        self.w0 = np.ascontiguousarray(w0, dtype=np.float32)  # [512, hidden]
        self.w2 = np.ascontiguousarray(w2, dtype=np.float32)  # [512, 512]

    def __call__(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, dtype=np.float32) @ self.w0.T
        x = np.maximum(0.0, x)
        return x @ self.w2.T


def _decode_tensor(raw: bytes, dtype: str) -> np.ndarray:
    if dtype == "F32":
        return np.frombuffer(raw, dtype="<f4").astype(np.float32, copy=True)
    if dtype == "F16":
        return np.frombuffer(raw, dtype="<f2").astype(np.float32)
    if dtype == "BF16":
        u16 = np.frombuffer(raw, dtype="<u2")
        return (u16.astype(np.uint32) << 16).view(np.float32)
    if dtype == "F64":
        return np.frombuffer(raw, dtype="<f8").astype(np.float32)
    raise ValueError(f"Unsupported safetensors dtype {dtype!r}")


def read_safetensors(path: str) -> dict[str, np.ndarray]:
    """Read every tensor from a .safetensors file into float32 NumPy arrays."""
    with open(path, "rb") as f:
        header_len = struct.unpack("<Q", f.read(8))[0]
        header = json.loads(f.read(header_len))
        data_start = 8 + header_len
        tensors: dict[str, np.ndarray] = {}
        for key, info in header.items():
            if key == "__metadata__" or not isinstance(info, dict):
                continue
            start, end = info["data_offsets"]
            f.seek(data_start + start)
            raw = f.read(end - start)
            arr = _decode_tensor(raw, info["dtype"])
            tensors[key] = arr.reshape(tuple(info["shape"]))
    return tensors


def load_projector(path: str) -> MLPProjector:
    """Load projector weights, accepting torch ('projector.0.weight') and MLX ('linear1.weight') keys."""
    tensors = read_safetensors(path)
    if "projector.0.weight" in tensors and "projector.2.weight" in tensors:
        return MLPProjector(tensors["projector.0.weight"], tensors["projector.2.weight"])
    if "linear1.weight" in tensors and "linear2.weight" in tensors:
        return MLPProjector(tensors["linear1.weight"], tensors["linear2.weight"])
    raise ValueError(f"Unknown projector key format in {path}. Found keys: {sorted(tensors)}")


# ---------------------------------------------------------------------------
# Prompt formatting
# ---------------------------------------------------------------------------


def _sanitize(text: str) -> str:
    for tok in _SPECIAL_TOKEN_STRINGS:
        text = text.replace(tok, "")
    return text


def format_prompt(query: str, docs: list[str], instruction: Optional[str] = None) -> str:
    """Format query + documents into the jina-reranker-v3.5 dual-matching prompt.

    The prompt emits N_docs+2 special tokens in encounter order:
      [QUERY_EARLY, DOC_0, ..., DOC_{N-1}, QUERY_LATE]
    """
    query = _sanitize(query)
    docs = [_sanitize(d) for d in docs]
    n = len(docs)

    body = (
        f"I will provide you with {n} passages, each indicated by a numerical identifier. "
        f"Rank the passages based on their relevance to query: {query}{QUERY_EMBED_TOKEN}\n"
    )
    if instruction:
        body += f"<instruct>\n{instruction}\n</instruct>\n"

    passages = "\n".join(
        f'<passage id="{i}">\n{doc}{DOC_EMBED_TOKEN}\n</passage>'
        for i, doc in enumerate(docs)
    )
    body += passages + "\n"
    body += f"<query>\n{query}{QUERY_EMBED_TOKEN}\n</query>"
    body += (
        "\nPlease provide the ranking of all passages based on their relevance "
        "to the search query, in descending order of relevance, with each label "
        "enclosed in square brackets (e.g., [2] > [1] > [3] > [0])."
    )
    return _SYSTEM_PROMPT + body + _SUFFIX_NO_THINK


# ---------------------------------------------------------------------------
# Persistent llama.cpp bridge
# ---------------------------------------------------------------------------


class RerankBridge:
    def __init__(
        self,
        lib_path: str,
        model_path: str,
        n_ctx: int,
        n_batch: int,
        n_gpu_layers: int,
        n_threads: int,
        flash_attn: bool,
    ):
        lib = ctypes.CDLL(lib_path)
        lib.jina_rerank_init.argtypes = [
            ctypes.c_char_p, ctypes.c_int32, ctypes.c_int32,
            ctypes.c_int32, ctypes.c_int32, ctypes.c_int32,
        ]
        lib.jina_rerank_init.restype = ctypes.c_void_p
        lib.jina_rerank_n_embd.argtypes = [ctypes.c_void_p]
        lib.jina_rerank_n_embd.restype = ctypes.c_int32
        lib.jina_rerank_eval.argtypes = [
            ctypes.c_void_p,
            ctypes.POINTER(ctypes.c_int32), ctypes.c_int32,
            ctypes.POINTER(ctypes.c_int32), ctypes.c_int32,
            ctypes.POINTER(ctypes.c_float),
        ]
        lib.jina_rerank_eval.restype = ctypes.c_int32
        lib.jina_rerank_free.argtypes = [ctypes.c_void_p]
        lib.jina_rerank_free.restype = None

        handle = lib.jina_rerank_init(
            os.fsencode(model_path), int(n_ctx), int(n_batch),
            int(n_gpu_layers), int(n_threads), 1 if flash_attn else 0,
        )
        if not handle:
            raise RuntimeError(f"jina_rerank_init failed for {model_path} using {lib_path}")
        n_embd = int(lib.jina_rerank_n_embd(handle))
        if n_embd <= 0:
            lib.jina_rerank_free(handle)
            raise RuntimeError(f"jina_rerank_n_embd returned {n_embd}")
        self.lib = lib
        self.handle = handle
        self.n_embd = n_embd
        self._lock = threading.Lock()

    def eval(self, tokens: list[int], output_positions: list[int]) -> np.ndarray:
        n_tokens = len(tokens)
        n_outputs = len(output_positions)
        tok_arr = np.ascontiguousarray(tokens, dtype=np.int32)
        pos_arr = np.ascontiguousarray(output_positions, dtype=np.int32)
        out = np.empty((n_outputs, self.n_embd), dtype=np.float32)
        with self._lock:
            ret = self.lib.jina_rerank_eval(
                self.handle,
                tok_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), n_tokens,
                pos_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_int32)), n_outputs,
                out.ctypes.data_as(ctypes.POINTER(ctypes.c_float)),
            )
        if ret != 0:
            raise RuntimeError(
                f"jina_rerank_eval failed (code {ret}, n_tokens={n_tokens}, outputs={n_outputs})"
            )
        return out

    def close(self) -> None:
        with self._lock:
            if self.handle:
                self.lib.jina_rerank_free(self.handle)
                self.handle = None


# ---------------------------------------------------------------------------
# Reranker service
# ---------------------------------------------------------------------------


class RerankerService:
    """GGUF jina-reranker-v3.5 with block splitting and weighted query fusion."""

    def __init__(self, args):
        self.args = args
        self.quant = args.quant or _quant_from_path(args.model)
        self.block_size = 125
        self.max_length = 131072
        self.max_query_length = 2048
        self.max_doc_length = 8192
        self.tokens_per_batch = self.max_length
        self.n_ctx = int(args.n_ctx)
        self.tokenizer = None
        self.projector: Optional[MLPProjector] = None
        self.bridge: Optional[RerankBridge] = None
        self._tok_lock = threading.Lock()

    @property
    def alive(self) -> bool:
        return self.bridge is not None and self.projector is not None

    def load(self) -> None:
        from tokenizers import Tokenizer

        tok_path = self.args.tokenizer
        if not tok_path:
            sibling = os.path.join(os.path.dirname(os.path.abspath(self.args.model)), "tokenizer.json")
            if os.path.exists(sibling):
                tok_path = sibling
            else:
                raise FileNotFoundError(
                    "tokenizer.json not found next to the GGUF file and --tokenizer was not given. "
                    f"Looked at: {sibling}"
                )
        tok = Tokenizer.from_file(tok_path)
        if hasattr(tok, "no_padding"):
            tok.no_padding()
        if hasattr(tok, "no_truncation"):
            tok.no_truncation()
        if hasattr(tok, "compile"):
            tok = tok.compile()
        self.tokenizer = tok

        self.projector = load_projector(self.args.projector)
        self.bridge = RerankBridge(
            lib_path=self.args.lib,
            model_path=self.args.model,
            n_ctx=self.args.n_ctx,
            n_batch=self.args.n_batch,
            n_gpu_layers=self.args.n_gpu_layers,
            n_threads=self.args.threads,
            flash_attn=self.args.flash_attn,
        )
        if self.projector.w0.shape[1] != self.bridge.n_embd:
            raise ValueError(
                f"Projector expects hidden size {self.projector.w0.shape[1]}, "
                f"model emits {self.bridge.n_embd}"
            )
        logger.info(
            "reranker ready: model=%s quant=%s n_embd=%d n_ctx=%d n_batch=%d flash_attn=%s",
            self.args.model, self.quant, self.bridge.n_embd,
            self.args.n_ctx, self.args.n_batch, bool(self.args.flash_attn),
        )

    def close(self) -> None:
        if self.bridge is not None:
            self.bridge.close()
            self.bridge = None

    # -- token helpers ------------------------------------------------------

    def _encode_len(self, text: str, max_len: Optional[int] = None) -> tuple[str, int]:
        with self._tok_lock:
            ids = self.tokenizer.encode(text, add_special_tokens=False).ids
            if max_len is not None and len(ids) >= max_len:
                text = self.tokenizer.decode(ids[:max_len])
                ids = ids[:max_len]
        return text, len(ids)

    def _tokenize_prompt(self, prompt: str) -> list[int]:
        with self._tok_lock:
            return self.tokenizer.encode(prompt).ids

    def _token_lengths(self, texts: list[str]) -> list[int]:
        if not texts:
            return []
        with self._tok_lock:
            encoded = self.tokenizer.encode_batch(texts)
        return [len(enc.ids) for enc in encoded]

    def _clip(self, text: str, max_tokens: int) -> str:
        with self._tok_lock:
            ids = self.tokenizer.encode(text, add_special_tokens=False).ids
            if len(ids) <= max_tokens:
                return text
            return self.tokenizer.decode(ids[:max_tokens], skip_special_tokens=True)

    # -- block splitting ----------------------------------------------------

    def _make_blocks(
        self,
        query: str,
        documents: list[str],
        instruction: Optional[str],
    ) -> tuple[str, list[str], list[list[str]]]:
        docs: list[str] = []
        doc_lengths: list[int] = []
        for raw_doc in documents:
            doc, length = self._encode_len(raw_doc, max_len=self.max_doc_length - 1)
            docs.append(doc)
            doc_lengths.append(length)

        query, query_length = self._encode_len(query, max_len=self.max_query_length - 64)

        length_capacity = self.max_length - query_length
        current_tokens = query_length
        blocks: list[list[str]] = []
        block_docs: list[str] = []

        for length, doc in zip(doc_lengths, docs):
            block_docs.append(doc)
            length_capacity -= length
            current_tokens += length

            if (
                len(block_docs) >= self.block_size
                or length_capacity < self.max_doc_length
                or current_tokens >= self.tokens_per_batch - self.max_doc_length
            ):
                blocks.append(block_docs)
                block_docs = []
                length_capacity = self.max_length - query_length
                current_tokens = query_length

        if block_docs:
            blocks.append(block_docs)
        return query, docs, blocks

    # -- per-block forward pass ---------------------------------------------

    def _score_block(
        self,
        query: str,
        block_docs: list[str],
        instruction: Optional[str] = None,
    ) -> tuple[np.ndarray, np.ndarray, float]:
        n_docs = len(block_docs)
        prompt = format_prompt(query, block_docs, instruction=instruction)
        prompt_ids = self._tokenize_prompt(prompt)
        prompt_len = len(prompt_ids)
        if prompt_len > self.n_ctx:
            raise ValueError(
                f"Block prompt ({prompt_len} tokens) exceeds server context ({self.n_ctx}). "
                "Increase --n-ctx/--n-batch or reduce the request size."
            )

        output_positions = [
            i for i, token_id in enumerate(prompt_ids)
            if token_id in (DOC_EMBED_TOKEN_ID, QUERY_EMBED_TOKEN_ID)
        ]
        expected = n_docs + 2
        if len(output_positions) != expected:
            raise ValueError(
                f"Expected {expected} special-token positions, got {len(output_positions)}. "
                "Check the prompt emits exactly 2 rerank_tokens and 1 embed_token per doc."
            )

        compact = self.bridge.eval(prompt_ids, output_positions)  # [n_docs+2, hidden]
        # compact[0] is the EARLY rerank token (dead for embed_match)
        doc_hidden = compact[1:-1]
        query_hidden = compact[-1]

        d_emb = self.projector(doc_hidden)
        q_emb_late = self.projector(query_hidden[None])[0]

        q_norm = np.linalg.norm(q_emb_late)
        d_norm = np.linalg.norm(d_emb, axis=1)
        cos_scores = (d_emb @ q_emb_late) / (d_norm * q_norm + 1e-8)
        block_weight = float(((1.0 + cos_scores) / 2.0).max())
        return d_emb, q_emb_late, block_weight

    # -- public API ---------------------------------------------------------

    def rerank(
        self,
        query: str,
        documents: list[str],
        top_n: Optional[int] = None,
        instruction: Optional[str] = None,
        return_embeddings: bool = False,
    ) -> list[dict[str, Any]]:
        if not documents:
            return []

        query_trunc, _docs, blocks = self._make_blocks(query, documents, instruction)

        d_emb_all, q_emb_all, block_weights = [], [], []
        for block_docs in blocks:
            d_emb, q_emb_late, block_weight = self._score_block(
                query_trunc, block_docs, instruction
            )
            d_emb_all.append(d_emb)
            q_emb_all.append(q_emb_late)
            block_weights.append(block_weight)

        q_stack = np.stack(q_emb_all, axis=0)
        q_fused = np.average(q_stack, axis=0, weights=block_weights)
        d_all = np.concatenate(d_emb_all, axis=0)

        q_norm = np.linalg.norm(q_fused)
        d_norms = np.linalg.norm(d_all, axis=1)
        scores = (d_all @ q_fused) / (d_norms * q_norm + 1e-8)

        order = np.argsort(scores)[::-1]
        if top_n is not None:
            order = order[:min(top_n, len(documents))]

        results = []
        for i in order:
            idx = int(i)
            item: dict[str, Any] = {
                "index": idx,
                "relevance_score": round(float(scores[idx]), 8),
            }
            if return_embeddings:
                vec = d_all[idx]
                norm = float(np.linalg.norm(vec))
                item["embedding"] = (vec / norm if norm > 0 else vec).tolist()
            results.append(item)
        return results

    def handle_rerank(self, req: "RerankRequest") -> dict:
        if not req.query:
            raise ValueError("query must be non-empty")
        if not req.documents:
            raise ValueError("documents must contain at least one document")
        texts = [_document_text(doc) for doc in req.documents]
        if req.max_doc_length:
            texts = [self._clip(text, req.max_doc_length) for text in texts]
        raw_lengths = self._token_lengths([req.query] + texts)
        if not req.truncate and any(n > self.n_ctx for n in raw_lengths):
            raise HTTPException(
                status_code=400,
                detail=f"Input exceeds the model's maximum of {self.n_ctx} tokens. "
                "Use 'truncate: true' to automatically truncate, or split into smaller chunks.",
            )
        n_tokens = sum(min(n, self.n_ctx) for n in raw_lengths)
        top_n = req.top_n if req.top_n is not None else req.top_k
        if top_n is not None and top_n < 0:
            raise ValueError("top_n must be non-negative")

        ranked = self.rerank(
            req.query, texts, top_n=top_n, return_embeddings=req.return_embeddings
        )

        results = []
        for item in ranked:
            index = int(item["index"])
            result: dict[str, Any] = {
                "index": index,
                "relevance_score": round(float(item["relevance_score"]), 8),
            }
            if req.return_documents:
                result["document"] = {"text": _document_text(req.documents[index])}
            if req.return_embeddings and item.get("embedding") is not None:
                result["embedding"] = item["embedding"]
            results.append(result)
        return {
            "model": req.model or SERVED_MODEL,
            "object": "list",
            "usage": {"total_tokens": n_tokens},
            "results": results,
        }


def _document_text(document: Any) -> str:
    return document if isinstance(document, str) else document.get("text", "")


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
    state: dict[str, Any] = {}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        service = RerankerService(args)
        try:
            service.load()
            state["service"] = service
            yield
        finally:
            service.close()

    app = FastAPI(title="Jina reranker v3.5 GGUF server", lifespan=lifespan)

    @app.get("/health")
    def health(response: Response):
        service = state.get("service")
        ready = service is not None and service.alive
        if not ready:
            response.status_code = 503
        return {
            "status": "ok" if ready else "unavailable",
            "ready": ready,
            "model": SERVED_MODEL,
            "engine": "llama.cpp",
            "quant": getattr(service, "quant", _quant_from_path(args.model)),
            "mode": "reranker",
            "n_ctx": args.n_ctx,
            "n_batch": args.n_batch,
            "n_gpu_layers": args.n_gpu_layers,
            "flash_attn": bool(args.flash_attn),
        }

    @app.post("/v1/rerank")
    def rerank(req: RerankRequest):
        service = state.get("service")
        if service is None:
            raise HTTPException(status_code=503, detail="reranker is not loaded")
        try:
            return service.handle_rerank(req)
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001
            logger.exception("rerank failed")
            raise HTTPException(status_code=500, detail=f"rerank failed: {exc}") from exc

    return app


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve jina-reranker-v3.5 from GGUF via a persistent llama.cpp bridge.")
    parser.add_argument("--model", required=True, help="path to jina-reranker-v3.5 GGUF")
    parser.add_argument("--projector", required=True, help="path to projector.safetensors")
    parser.add_argument("--tokenizer", default=None, help="path to tokenizer.json (default: sibling of --model)")
    parser.add_argument("--lib", default="/opt/jina-gguf/rerank/libjina_rerank.so", help="path to libjina_rerank.so")
    parser.add_argument("--n-ctx", type=int, default=32768, help="context window in tokens")
    parser.add_argument("--n-batch", type=int, default=32768, help="logical/physical batch size in tokens")
    parser.add_argument("--n-gpu-layers", type=int, default=99, help="layers offloaded to GPU (99 = all)")
    parser.add_argument("--flash-attn", action=argparse.BooleanOptionalAction, default=True, help="enable flash attention")
    parser.add_argument("--threads", type=int, default=0, help="CPU threads (0 = llama.cpp default)")
    parser.add_argument("--quant", default=None, help="quant label reported by /health (default: parsed from --model)")
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="0.0.0.0")
    return parser.parse_args(argv)


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = parse_args()
    import uvicorn

    app = create_app(args)
    uvicorn.run(app, host=args.host, port=args.port, workers=1)


if __name__ == "__main__":
    main()
