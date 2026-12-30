#!/usr/bin/env python3
"""Serve jina-decision-v1 (NVFP4 or BF16) on vLLM with the Jina decisions schema.

The checkpoint ships `decision_vllm.py` and `modeling.py`; its `decide()` drives
the synchronous `vllm.LLM.generate` interface, reading marker-token logprobs
back for one generated token per question. That makes `AsyncLLM` incompatible
without rewriting the checkpoint's scoring path, so this server keeps one
in-process `LLM` owned by a single worker thread. Concurrent HTTP requests are
coalesced into one `llm.generate` call over all their question prompts, while
FastAPI's sync handlers block on the threadpool and `/health` stays responsive.

Endpoints: GET /health, POST /v1/decisions (alias /v1/systemone).
"""
from __future__ import annotations

import argparse
import json
import logging
import os
import queue
import subprocess
import sys
import tempfile
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated, Literal, Optional, Union

from fastapi import FastAPI, HTTPException, Response
from pydantic import BaseModel, ConfigDict, Field

logger = logging.getLogger("serve_decision")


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
        "def register():\n"
        f"    if {snapshot!r} not in sys.path:\n"
        f"        sys.path.insert(0, {snapshot!r})\n"
        f"    import {target_module}\n"
        f"    {target_module}.register()\n"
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


def _vram_info(tracker: list[float]) -> tuple[float, float | None, float | None]:
    peak = 0.0
    try:
        import torch

        if torch.cuda.is_available():
            peak = torch.cuda.max_memory_allocated() / 2**30
    except Exception:
        pass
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
            peak = max(peak, used)
    except Exception:
        pass
    tracker[0] = max(tracker[0], peak)
    return round(tracker[0], 3), used, total


class _Job:
    __slots__ = ("payload", "answers", "input_tokens", "output_tokens", "error", "event")

    def __init__(self, payload: dict):
        self.payload = payload
        self.answers: Optional[dict] = None
        self.input_tokens = 0
        self.output_tokens = 0
        self.error: Optional[BaseException] = None
        self.event = threading.Event()


class DecisionService:
    def __init__(self, args, snapshot: str):
        self.args = args
        self.snapshot = snapshot
        self.engine = None
        self.decision = None
        self.modeling = None
        self.tokenizer = None
        self.vocab_size = None
        self.max_model_len = args.max_model_len
        self._temperatures: dict = {}
        self._marker_ids: list[int] = []
        self._wait_s = 0.002
        self._queue: "queue.Queue[Optional[_Job]]" = queue.Queue()
        self._thread: Optional[threading.Thread] = None

    def load(self) -> None:
        import decision_vllm
        import modeling

        decision_vllm.register()
        config = json.loads(Path(self.snapshot, "config.json").read_text())
        text = config.get("text_config") if isinstance(config.get("text_config"), dict) else config
        self.vocab_size = text.get("vocab_size")
        if not isinstance(self.vocab_size, int):
            raise ValueError(f"could not read text vocab_size from {self.snapshot}/config.json")

        from transformers import AutoTokenizer
        from vllm import LLM

        self.decision = decision_vllm
        self.modeling = modeling
        self._temperatures = dict(modeling._serving_temperatures(self.snapshot))
        self._marker_ids = list(
            range(self.vocab_size, self.vocab_size + decision_vllm._MARKER_COUNT)
        )
        kwargs = decision_vllm.vllm_llm_kwargs(
            self.args.model,
            max_model_len=self.args.max_model_len,
            dtype=self.args.dtype,
            max_num_seqs=self.args.max_num_seqs,
            max_num_batched_tokens=self.args.max_num_batched_tokens,
            gpu_memory_utilization=self.args.gpu_memory_utilization,
            enforce_eager=self.args.enforce_eager,
            enable_prefix_caching=self.args.enable_prefix_caching,
            max_logprobs=self.args.max_logprobs,
        )
        logger.info(
            "loading %s on vLLM: %s",
            self.args.model,
            {k: v for k, v in kwargs.items() if k != "hf_overrides"},
        )
        self.engine = LLM(**kwargs)
        decision_vllm._require_raw_logits(self.engine)
        self.tokenizer = AutoTokenizer.from_pretrained(self.snapshot)
        self._thread = threading.Thread(target=self._run, name="decision-worker", daemon=True)
        self._thread.start()
        logger.info("model loaded; running warm-up decision")
        self.decide(
            {
                "state": "Warm-up.",
                "questions": {"ok": {"type": "noul", "instructions": "Is this a warm-up?"}},
            }
        )
        logger.info("decision model ready")

    @property
    def alive(self) -> bool:
        return (
            self.engine is not None
            and not getattr(self.engine, "errored", False)
            and (self._thread is None or self._thread.is_alive())
        )

    def decide(self, payload: dict) -> tuple[dict, int, int]:
        job = _Job(payload)
        self._queue.put(job)
        while not job.event.wait(2.0):
            if self._thread is None or not self._thread.is_alive():
                raise RuntimeError("decision worker is no longer running")
        if job.error is not None:
            raise job.error
        return job.answers or {}, job.input_tokens, job.output_tokens

    def _collect(self, first: _Job) -> list[_Job]:
        jobs = [first]
        while True:
            try:
                job = self._queue.get_nowait()
            except queue.Empty:
                break
            if job is None:
                self._queue.put(None)
                break
            jobs.append(job)
        if len(jobs) == 1 and self._wait_s > 0:
            try:
                job = self._queue.get(timeout=self._wait_s)
            except queue.Empty:
                return jobs
            if job is None:
                self._queue.put(None)
                return jobs
            jobs.append(job)
            while True:
                try:
                    job = self._queue.get_nowait()
                except queue.Empty:
                    break
                if job is None:
                    self._queue.put(None)
                    break
                jobs.append(job)
        return jobs

    def _prepare(self, job: _Job):
        prompts = self.modeling.prepare_decision_inputs(job.payload, self.tokenizer, self.vocab_size)
        input_tokens = 0
        longest = 0
        for inputs, _questions in prompts:
            mask = inputs.get("attention_mask")
            length = int(mask.sum()) if mask is not None else int(inputs["input_ids"].numel())
            input_tokens += length
            longest = max(longest, length)
        if self.max_model_len and longest > self.max_model_len:
            raise ValueError(
                f"A question and its state reach {longest} tokens, above this "
                f"model's maximum of {self.max_model_len} tokens. Split the "
                f"state or shorten the question."
            )
        job.input_tokens = input_tokens
        job.output_tokens = len(prompts)
        return prompts

    def _run(self) -> None:
        while True:
            first = self._queue.get()
            if first is None:
                return
            jobs = self._collect(first)
            try:
                self._process(jobs)
            except BaseException as exc:  # noqa: BLE001
                for job in jobs:
                    if not job.event.is_set():
                        job.error = exc
                        job.event.set()

    def _process(self, jobs: list[_Job]) -> None:
        decision = self.decision
        batched = hasattr(decision, "_prompt_slices") and hasattr(decision, "_read_logits")
        prepared = []
        slices_all, params_all = [], []

        for job in jobs:
            try:
                prompts = self._prepare(job)
                if not batched:
                    job.answers = decision.decide(self.engine, job.payload, tokenizer=self.tokenizer)
                    job.event.set()
                    continue
                slices, params = decision._prompt_slices(prompts, self._marker_ids)
                offset = len(slices_all)
                job_slices = list(slices)
                slices_all.extend(slices)
                params_all.extend(params)
                prepared.append((job, prompts, job_slices, offset))
            except BaseException as exc:  # noqa: BLE001
                job.error = exc
                job.event.set()

        if not prepared:
            return
        try:
            outputs = decision._generate(self.engine, slices_all, params_all)
        except BaseException as exc:  # noqa: BLE001
            for job, _prompts, _slices, _offset in prepared:
                job.error = exc
                job.event.set()
            return

        import torch

        offsets = decision._MARKER_OFFSET
        for job, prompts, job_slices, offset in prepared:
            try:
                answers = {}
                cursor = 0
                for _inputs, questions in prompts:
                    question = questions[0]
                    start = offsets[question.type]
                    columns = tuple(range(start, start + len(question.options)))
                    width = decision._slice_count(columns)
                    logits = decision._read_logits(
                        outputs[offset + cursor : offset + cursor + width],
                        job_slices[cursor : cursor + width],
                        self._marker_ids,
                        columns,
                    )
                    cursor += width
                    temperature = float(self._temperatures.get(question.type, 1.0))
                    probabilities = torch.softmax(logits / temperature, dim=-1).tolist()
                    answers[question.name] = question.answer(probabilities)
                if cursor != len(job_slices):
                    raise ValueError(
                        f"gathered {cursor} slices from {len(job_slices)} vLLM outputs"
                    )
                job.answers = answers
            except BaseException as exc:  # noqa: BLE001
                job.error = exc
            finally:
                job.event.set()

    def close(self) -> None:
        if self._thread is not None and self._thread.is_alive():
            self._queue.put(None)
            self._thread.join(timeout=10)
        if self.engine is not None:
            try:
                self.engine.llm_engine.engine_core.shutdown()
            except Exception as exc:  # noqa: BLE001
                logger.warning("engine shutdown raised %s: %s", type(exc).__name__, exc)


Content = Union[str, dict, list]


class NoulCriteria(BaseModel):
    model_config = ConfigDict(extra="ignore")

    true: Optional[Content] = None
    false: Optional[Content] = None


class ChoiceQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["choice"]
    instructions: Optional[Content] = None
    criteria: dict[str, Optional[Content]] = Field(min_length=2, max_length=255)


class NoulQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["noul"]
    instructions: Optional[Content] = None
    criteria: Optional[NoulCriteria] = None


class ScoreQuestion(BaseModel):
    model_config = ConfigDict(extra="ignore")

    type: Literal["score"]
    instructions: Optional[Content] = None
    criteria: list[Content] = Field(min_length=2, max_length=10)


Question = Annotated[
    Union[ChoiceQuestion, NoulQuestion, ScoreQuestion], Field(discriminator="type")
]


class DecisionRequest(BaseModel):
    model_config = ConfigDict(extra="ignore")

    state: Union[str, dict, list]
    model: Optional[str] = None
    questions: dict[str, Question] = Field(min_length=1, max_length=128)


def create_app(args, service: DecisionService, served_name: str) -> FastAPI:
    state = {"service": service, "vram_peak": [0.0]}

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        try:
            service.load()
            yield
        finally:
            service.close()

    app = FastAPI(title="Jina decision v1 server", lifespan=lifespan)

    @app.get("/health")
    def health(response: Response):
        svc = state["service"]
        ready = svc.alive
        if not ready:
            response.status_code = 503
        peak, used, total = _vram_info(state["vram_peak"])
        return {
            "status": "ok" if ready else "unavailable",
            "ready": ready,
            "model": served_name,
            "engine": "vllm",
            "dtype": args.dtype,
            "max_model_len": args.max_model_len,
            "max_num_seqs": args.max_num_seqs,
            "max_num_batched_tokens": args.max_num_batched_tokens,
            "gpu_memory_utilization": args.gpu_memory_utilization,
            "enforce_eager": args.enforce_eager,
            "prefix_caching": args.enable_prefix_caching,
            "max_logprobs": args.max_logprobs,
            "peak_vram_gib": peak,
            "vram_used_gib": used,
            "vram_total_gib": total,
        }

    def _decide(request: DecisionRequest) -> dict:
        payload = {
            "state": request.state,
            "questions": {
                name: question.model_dump() for name, question in request.questions.items()
            },
        }
        try:
            answers, input_tokens, output_tokens = state["service"].decide(payload)
        except HTTPException:
            raise
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except Exception as exc:  # noqa: BLE001
            logger.exception("decision failed")
            raise HTTPException(status_code=500, detail=f"decision failed: {exc}") from exc
        return {
            "model": served_name,
            "usage": {
                "input_tokens": input_tokens,
                "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            },
            # `answers` is the jina-on-prem / hosted shape; `results` is kept as
            # an alias for clients that read the results key.
            "answers": answers,
            "results": answers,
        }

    @app.post("/v1/decisions")
    def decisions(request: DecisionRequest):
        return _decide(request)

    @app.post("/v1/systemone")
    def systemone(request: DecisionRequest):
        return _decide(request)

    return app


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Serve jina-decision-v1 on vLLM.")
    parser.add_argument("--model", default="jinaai/jina-decision-v1-nvfp4")
    parser.add_argument("--served-model-name", default=None)
    parser.add_argument("--dtype", default="bfloat16")
    parser.add_argument("--max-model-len", type=int, default=32768)
    parser.add_argument("--max-num-seqs", type=int, default=32)
    parser.add_argument("--max-num-batched-tokens", type=int, default=2048)
    parser.add_argument("--gpu-memory-utilization", type=float, default=0.94)
    parser.add_argument("--enforce-eager", action=argparse.BooleanOptionalAction, default=False)
    parser.add_argument(
        "--enable-prefix-caching", action=argparse.BooleanOptionalAction, default=True
    )
    parser.add_argument("--max-logprobs", type=int, default=0)
    parser.add_argument("--port", type=int, default=8080)
    parser.add_argument("--host", default="0.0.0.0")
    return parser.parse_args()


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    args = parse_args()
    os.environ.setdefault("VLLM_WORKER_MULTIPROC_METHOD", "spawn")

    snapshot = _snapshot_dir(args.model)
    _install_plugin("jina_decision_v1", "decision_vllm", snapshot)
    served_name = args.served_model_name
    if not served_name:
        base = os.path.basename(args.model.rstrip("/")) or args.model
        served_name = "jina-decision-v1" if base.startswith("jina-decision-v1") else base

    service = DecisionService(args, snapshot)
    import uvicorn

    app = create_app(args, service, served_name)
    uvicorn.run(app, host=args.host, port=args.port, workers=1)


if __name__ == "__main__":
    main()
