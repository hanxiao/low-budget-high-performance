#!/usr/bin/env python3
"""HTTP benchmark and parity harness for Jina AI serving recipes.

Runs on the GPU VM against a local server so client overhead is negligible, and
speaks the shared Jina HTTP contract:

  GET  /health             server metadata
  POST /v1/embeddings      jina-embeddings-v5.1-omni-small / nano
  POST /v1/rerank          jina-reranker-v3.5
  POST /v1/chat/completions (OCR)  jina-ocr-v1
  POST /v1/decisions       jina-decision-v1

Results are written to results/jina/<tag>.json. `--ref-json` compares a run
against a previously saved result for parity (base64 vs float vectors, FastMTP
vs standard decoding, BF16 vs NVFP4 decisions, and reference ranking order).

  bench_jina.py --family embedding --model jina-embeddings-v5.1-omni-small --tag l4-omni-small
  bench_jina.py --family ocr --prepare-ocr-pages /opt/ocr_pages
  bench_jina.py --family decision --model jina-decision-v1 --tag g4-quarter-decision-nvfp4
"""
import argparse
import base64
import concurrent.futures
import difflib
import hashlib
import json
import math
import os
import random
import statistics
import struct
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DEFAULT_RESULTS_DIR = os.path.join(REPO_ROOT, "results", "jina")
DEFAULT_MODELS = {
    "embedding": "jina-embeddings-v5.1-omni-small",
    "reranker": "jina-reranker-v3.5",
    "ocr": "jina-ocr-v1",
    "decision": "jina-decision-v1",
}
HEALTHY_STATUS = {"ok", "ready", "healthy", None}

OCR_EVAL_PROMPT = """Just return the plain text representation of this document as if you were reading it naturally.
Turn equations and math symbols into a LaTeX representation, make sure to use $ and $ as a delimiter for inline math, and $$ and $$ for block math. Do NOT use ascii or unicode math symbols such as ∈ ∉ ⊂ ⊃ ⊆ ⊇ ∅ ∪ ∩ ∀ ∃ ¬, just use LaTeX syntax, ex $ \\in $ $ \\notin $ etc. If you were going to surround a math expression in \\( \\) or \\[ \\] delimiters, surround it with $ $ or $$ $$ instead.
Convert tables into HTML format. Keep the syntax simple, but use <th> for header rows, and use rowspan and colspans appropriately. Don't use <br> inside of table cells, just split that into new rows as needed. Do NOT use LaTeX or Markdown table syntax.
Ignore all graphical content in the image document. Do not attempt to describe or convert the images.
Remove the headers and footers, but keep references and footnotes.
Read any natural handwriting.
This is likely one page out of several in the document, so be sure to preserve any sentences that come from the previous page, or continue onto the next page, exactly as they are.
If there is no text at all that you think you should read, you can output null."""

HF_OCR_DATASET = "allenai/olmOCR-bench"
HF_OCR_TREE = "https://huggingface.co/api/datasets/allenai/olmOCR-bench/tree/main/bench_data/pdfs/"
HF_OCR_RESOLVE = "https://huggingface.co/datasets/allenai/olmOCR-bench/resolve/main/"
OCR_CATEGORIES = [
    ("arxiv_math", 12),
    ("headers_footers", 10),
    ("long_tiny_text", 8),
    ("multi_column", 10),
    ("old_scans", 8),
    ("old_scans_math", 6),
    ("tables", 10),
]
OCR_LONG_EDGE = 1288

# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------


def utcnow():
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def percentile(values, q):
    if not values:
        return None
    s = sorted(values)
    if len(s) == 1:
        return s[0]
    pos = (len(s) - 1) * q
    lo = int(math.floor(pos))
    hi = int(math.ceil(pos))
    if lo == hi:
        return s[lo]
    return s[lo] + (s[hi] - s[lo]) * (pos - lo)


def round_n(value, digits=2):
    return None if value is None else round(float(value), digits)


def load_json_file(path):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        raise RuntimeError(f"file not found: {path}") from None


def write_json_atomic(path, payload):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(payload, f, indent=2, ensure_ascii=False)
    os.replace(tmp, path)


# ---------------------------------------------------------------------------
# Hardware and server metadata
# ---------------------------------------------------------------------------


def _run_nvidia_smi(query, timeout=3):
    try:
        p = subprocess.run(
            ["nvidia-smi", f"--query-gpu={query}", "--format=csv,noheader,nounits"],
            capture_output=True, text=True, timeout=timeout,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return None
    if p.returncode != 0:
        return None
    return [line.strip() for line in p.stdout.splitlines() if line.strip()]


def collect_hardware_static():
    hw = {
        "gpu": None,
        "gpu_count": 0,
        "vram_total_mib": None,
        "vram_total_gib": None,
        "driver_version": None,
        "peak_vram_mib": None,
        "peak_vram_gib": None,
        "nvidia_smi": False,
    }
    rows = _run_nvidia_smi("name,memory.total,driver_version")
    if not rows:
        return hw
    names, totals, drivers = [], [], []
    for line in rows:
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 3:
            continue
        names.append(parts[0])
        try:
            totals.append(int(float(parts[1])))
        except ValueError:
            pass
        if parts[2] and parts[2] != "[N/A]":
            drivers.append(parts[2])
    if not names:
        return hw
    hw["nvidia_smi"] = True
    hw["gpu"] = " + ".join(names)
    hw["gpu_count"] = len(names)
    if totals:
        total = sum(totals)
        hw["vram_total_mib"] = total
        hw["vram_total_gib"] = round(total / 1024.0, 2)
    hw["driver_version"] = drivers[0] if drivers else None
    return hw


class VramSampler:
    """Polls nvidia-smi while the benchmark runs and records peak used MiB."""

    def __init__(self, interval=0.5):
        self.interval = interval
        self.peak_mib = None
        self._stop = threading.Event()
        self._thread = None
        self.enabled = bool(_run_nvidia_smi("memory.used"))

    def _sample(self):
        rows = _run_nvidia_smi("memory.used")
        if not rows:
            return
        total = 0
        for line in rows:
            try:
                total += int(float(line.split(",")[0]))
            except ValueError:
                return
        if self.peak_mib is None or total > self.peak_mib:
            self.peak_mib = total

    def _loop(self):
        while not self._stop.wait(self.interval):
            self._sample()

    def start(self):
        if not self.enabled:
            return
        self._sample()
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def stop(self):
        if not self.enabled:
            return
        self._stop.set()
        if self._thread is not None:
            self._thread.join(timeout=3)
        self._sample()


def apply_peak_vram(hw, peak_mib):
    if peak_mib is None:
        return
    hw["peak_vram_mib"] = int(peak_mib)
    hw["peak_vram_gib"] = round(peak_mib / 1024.0, 2)


# ---------------------------------------------------------------------------
# Deterministic text corpora and synthetic images
# ---------------------------------------------------------------------------

EN_SENTENCES = [
    "A dense retrieval index maps each document passage into a fixed-width vector so that nearest-neighbor search runs in sublinear time with approximate graphs or quantized codes.",
    "The embedding model applies last-token pooling over the full context window, then normalizes the result so that cosine similarity equals a plain inner product.",
    "Serving throughput depends on how much of the request pipeline is spent on tokenization, forward passes, pooling, and serialization of the returned vectors.",
    "When the client asks for base64 output, the server encodes little-endian float32 bytes instead of printing thousands of decimal numbers into the JSON body.",
    "Batching several passages together improves GPU utilization because matrix multiplications become compute bound instead of limited by kernel launch overhead.",
    "A reranker scores the top candidates returned by the first-stage retriever and reorders the list with a listwise objective over every document in the request.",
    "Speculative decoding accepts a draft prefix when it matches the verifier's greedy tokens, which preserves the exact output sequence while cutting decode steps.",
    "The KV cache stores attention keys and values for every layer, so long contexts consume memory linearly with the number of tokens and the sequence concurrency.",
    "Mixed-language corpora stress the tokenizer, because Chinese, German, Spanish, and English sentences produce different token counts for similar semantic content.",
    "Quantized checkpoints reduce weight memory by grouping values into blocks, but attention math and activation buffers remain in higher precision.",
    "An OCR pipeline renders pages at a fixed pixel budget, encodes visual tiles with a vision transformer, and decodes structured Markdown with an autoregressive model.",
    "Prefix caching lets many prompts that share a long system prompt and state payload reuse computed key-value blocks instead of recomputing the prefill.",
    "Latency percentiles matter more than average throughput when interactive clients issue small requests while bulk indexing jobs run in the background.",
    "Matryoshka embeddings allow operators to truncate a vector to a smaller dimension and renormalize, trading a small amount of recall for lower storage cost.",
    "A production deployment records peak GPU memory, driver version, precision, and server metadata alongside every throughput number so recipes can be compared fairly.",
    "Observability dashboards track queue depth, request rate, token throughput, and error counts to catch memory pressure before the serving process crashes.",
    "Speculative decoding with FastMTP uses one dense draft head recursively for three steps, and greedy verification preserves the verifier output token for token.",
    "A recursive draft head shares a single block across speculative steps, which keeps draft overhead small while raising accepted tokens per verification pass.",
    "Memory bandwidth limits single-stream decoding because each generated token requires reading the active weights from high-bandwidth memory.",
    "Tensor parallelism splits attention heads and matrix weights across GPUs, adding an all-reduce in every layer and reducing per-card memory footprint.",
    "Continuous batching schedules new requests into running batches at every decode step so that idle slots do not stall the GPU.",
    "A decision model emits probabilities over marker tokens for closed questions, choices, yes-or-no answers, and ordered severity scales.",
    "Cold start time includes downloading weights, initializing CUDA graphs, and warming the attention kernels before the first user request is served.",
    "Cost per million tokens follows from the hourly GPU price divided by measured token throughput at the target concurrency and context length.",
]

ZH_SENTENCES = [
    "向量检索系统把每段文档编码成固定维度的稠密向量，再通过近似最近邻索引在毫秒级返回候选结果。",
    "嵌入模型在完整上下文上做末位池化，并对输出做 L2 归一化，因此余弦相似度可以直接用内积计算。",
    "批量请求能够提高显卡利用率，因为矩阵乘法会从受限于算子启动开销变成受限于算力本身。",
    "当客户端要求 base64 编码时，服务端直接返回小端浮点字节，避免在 JSON 里输出大量十进制数字。",
    "重排序模型接收第一阶段检索出的候选文档，对同一请求内的所有文档进行列表式打分并重新排序。",
    "推测解码在前缀与验证器的贪心结果一致时接受草稿词，从而在保持输出完全一致的同时减少解码步数。",
    "键值缓存保存每一层的注意力状态，因此长上下文会随词元数量和并发度线性占用显存。",
    "多语言语料会考验分词器，因为中文、德文、西班牙文和英文表达同样含义时产生的词元数量并不相同。",
    "量化权重通过分块缩放减少显存占用，但注意力计算和激活缓冲区仍需要保持较高精度。",
    "文档解析流水线先把页面渲染到固定像素预算，再由视觉编码器切分图块，最后用自回归解码输出结构化文本。",
    "前缀缓存让共享同一段系统提示和状态数据的多个请求复用已经计算好的键值块，减少重复预填充。",
    "当后台批量索引任务与前台交互请求同时运行时，延迟分位数比平均吞吐量更能反映真实用户体验。",
    "俄罗斯套娃嵌入允许把向量截断到更小维度并重新归一化，以少量召回下降换取更低的存储成本。",
    "生产部署需要把峰值显存、驱动版本、数值精度和服务端元数据与吞吐指标一起记录，方便公平比较不同配置。",
    "监控面板跟踪队列深度、请求速率、词元吞吐和错误数量，可以在服务进程崩溃之前发现显存压力。",
    "上下文窗口扩大以后，预填充阶段的计算量显著增加，因此连续批处理与前缀共享成为降低单位成本的关键。",
]

DE_SENTENCES = [
    "Ein dichter Retrieval-Index bildet jeden Abschnitt auf einen Vektor fester Breite ab, damit die Suche in sublinearer Zeit bleibt.",
    "Das Embedding-Modell poolt das letzte Token über das gesamte Kontextfenster und normalisiert die Ausgabe für die Kosinusähnlichkeit.",
    "Der Durchsatz hängt davon ab, wie viel Zeit in Tokenisierung, Vorwärtsdurchlauf, Pooling und die Serialisierung der Vektoren fließt.",
    "Bei base64-Ausgabe kodiert der Server Float32-Bytes im Little-Endian-Format, statt tausende Dezimalzahlen in den JSON-Body zu schreiben.",
    "Mehrere Abschnitte gemeinsam zu batchen erhöht die GPU-Auslastung, weil Matrixmultiplikationen dann rechengebunden sind.",
    "Ein Reranker bewertet die Kandidaten der ersten Stufe und ordnet die gesamte Liste mit einem listenweisen Verfahren neu.",
    "Spekulatives Dekodieren akzeptiert einen Entwurf, wenn er den gierigen Tokens des Verifiers entspricht, und spart so Dekodierschritte.",
    "Der KV-Cache speichert Schlüssel und Werte jeder Schicht, daher wächst der Speicherbedarf linear mit Kontextlänge und Parallelität.",
    "Mehrsprachige Korpora belasten den Tokenizer, weil chinesische, deutsche, spanische und englische Sätze unterschiedlich viele Tokens erzeugen.",
    "Quantisierte Gewichte reduzieren den Speicherbedarf durch Blockgruppen, während Attention und Aktivierungen in höherer Präzision bleiben.",
    "Eine OCR-Pipeline rendert Seiten auf ein festes Pixelbudget, kodiert Kacheln mit einem Vision-Transformer und erzeugt strukturiertes Markdown.",
    "Prefix-Caching erlaubt es, gemeinsam genutzte Systemanweisungen und Zustandsdaten wiederzuverwenden, statt den Prefill erneut zu berechnen.",
    "Latenzperzentile sind wichtiger als der Durchschnitt, wenn interaktive Anfragen parallel zu großen Indexierungsaufträgen laufen.",
    "Matroschka-Embeddings erlauben das Kürzen auf kleinere Dimensionen mit Renormalisierung und senken so die Speicherkosten.",
    "Ein Produktivbetrieb dokumentiert Spitzenspeicher, Treiberversion, Präzision und Servermetadaten zusammen mit jedem Durchsatzwert.",
    "Überwachungswerkzeuge verfolgen Warteschlange, Anfragerate, Token-Durchsatz und Fehler, um Speicherdruck früh zu erkennen.",
]

ES_SENTENCES = [
    "Un índice de recuperación densa convierte cada pasaje en un vector de ancho fijo para que la búsqueda se ejecute en tiempo sublineal.",
    "El modelo de embeddings aplica pooling sobre el último token de todo el contexto y normaliza la salida para que la similitud coseno sea un producto interno.",
    "El rendimiento depende del tiempo dedicado a la tokenización, la pasada directa, el pooling y la serialización de los vectores devueltos.",
    "Cuando el cliente pide formato base64, el servidor codifica bytes float32 little-endian en lugar de imprimir miles de decimales en el cuerpo JSON.",
    "Agrupar varios pasajes en un lote mejora el uso de la GPU porque las multiplicaciones de matrices pasan a depender del cálculo.",
    "Un reranker puntúa los candidatos de la primera etapa y reordena la lista completa con un objetivo de lista sobre todos los documentos.",
    "La decodificación especulativa acepta un borrador cuando coincide con los tokens voraces del verificador y mantiene la salida exacta.",
    "La caché KV guarda claves y valores de cada capa, así que la memoria crece de forma lineal con la longitud del contexto y la concurrencia.",
    "Los corpus multilingües exigen al tokenizador porque el chino, el alemán, el español y el inglés generan cantidades distintas de tokens.",
    "Los pesos cuantizados reducen la memoria mediante bloques, pero la atención y los búferes de activación siguen en mayor precisión.",
    "Un flujo de OCR renderiza páginas con un presupuesto fijo de píxeles, codifica mosaicos con un transformador visual y decodifica Markdown estructurado.",
    "El almacenamiento en caché de prefijos permite reutilizar bloques clave-valor compartidos entre solicitudes que usan el mismo estado largo.",
    "Los percentiles de latencia importan más que el promedio cuando hay solicitudes interactivas pequeñas junto a trabajos masivos de indexación.",
    "Los embeddings matrioska permiten truncar el vector a una dimensión menor y renormalizar, cambiando algo de recall por menos almacenamiento.",
    "Un despliegue registra memoria máxima, versión del controlador, precisión y metadatos del servidor junto a cada cifra de rendimiento.",
    "Los paneles de observabilidad siguen la cola, la tasa de solicitudes, el rendimiento de tokens y los errores para detectar presión de memoria.",
]

RERANK_QUERY = (
    "How does a recursive shared draft head speed up OCR page transcription while preserving greedy output?"
)
RERANK_RELEVANT_SENTENCE = EN_SENTENCES[16]

CORPUS_SPECS = {
    "en": (EN_SENTENCES, lambda s: len(s.split()), (160, 176), (29, 36), " "),
    "zh": (ZH_SENTENCES, lambda s: len(s), (280, 335), (45, 58), ""),
    "de": (DE_SENTENCES, lambda s: len(s.split()), (88, 101), (14, 18), " "),
    "es": (ES_SENTENCES, lambda s: len(s.split()), (128, 145), (19, 23), " "),
}
PARITY_INDICES = [0, 1, 2, 3, 64, 65, 66, 67, 128, 129, 130, 131, 192, 193, 194, 195]


def _compose_passage(rng, sentences, unit, target, sep):
    order = list(range(len(sentences)))
    rng.shuffle(order)
    chosen, total = [], 0
    for idx in order:
        if total >= target and chosen:
            break
        chosen.append(sentences[idx])
        total += unit(sentences[idx])
    while total < target:
        rng.shuffle(order)
        for idx in order:
            if total >= target:
                break
            chosen.append(sentences[idx])
            total += unit(sentences[idx])
    return sep.join(chosen)


def build_corpus(seed=20261229):
    rng = random.Random(seed)
    long_passages, short_passages = [], []
    for lang in ("en", "zh", "de", "es"):
        sentences, unit, long_range, short_range, sep = CORPUS_SPECS[lang]
        for kind, target_range, out in (("long", long_range, long_passages), ("short", short_range, short_passages)):
            seen = set()
            for _ in range(64):
                target = rng.randint(*target_range)
                text = ""
                for _attempt in range(100):
                    text = _compose_passage(rng, sentences, unit, target, sep)
                    if text not in seen:
                        break
                seen.add(text)
                out.append(text)
    return long_passages, short_passages


def generate_en_docs(seed, count, min_words, max_words, relevant_first=False):
    rng = random.Random(seed)
    docs, seen = [], set()
    for i in range(count):
        text = ""
        for _attempt in range(50):
            target = rng.randint(min_words, max_words)
            order = list(range(len(EN_SENTENCES)))
            rng.shuffle(order)
            chosen, total = [], 0
            if relevant_first and i == 0:
                chosen.append(RERANK_RELEVANT_SENTENCE)
                total += len(RERANK_RELEVANT_SENTENCE.split())
            for idx in order:
                if total >= target:
                    break
                sentence = EN_SENTENCES[idx]
                if sentence in chosen:
                    continue
                chosen.append(sentence)
                total += len(sentence.split())
            while total < target:
                rng.shuffle(order)
                for idx in order:
                    if total >= target:
                        break
                    sentence = EN_SENTENCES[idx]
                    chosen.append(sentence)
                    total += len(sentence.split())
            text = " ".join(chosen)
            if text not in seen:
                break
        seen.add(text)
        docs.append(text)
    return docs


def estimate_tokens(text):
    cjk = sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")
    if cjk > len(text) * 0.2:
        return len(text) * 0.68
    return len(text) / 4.0


def generate_stress_docs(corpus, targets):
    docs = []
    for i, target in enumerate(targets):
        parts, est, k = [], 0.0, 0
        while est < target:
            idx = (i * 13 + k * 29) % len(corpus)
            passage = corpus[idx]
            parts.append(passage)
            est += estimate_tokens(passage)
            k += 1
        docs.append("\n\n".join(parts))
    return docs


def _encode_png(width, height, rows):
    def chunk(tag, data):
        return (
            struct.pack(">I", len(data)) + tag + data
            + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)
        )

    raw = b"".join(b"\x00" + row for row in rows)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (
        b"\x89PNG\r\n\x1a\n"
        + chunk(b"IHDR", ihdr)
        + chunk(b"IDAT", zlib.compress(raw, 6))
        + chunk(b"IEND", b"")
    )


def synthetic_png(index, width=512, height=512):
    """Deterministic RGB test image; no Pillow or numpy needed."""
    rows = []
    for y in range(height):
        row = bytearray(width * 3)
        for x in range(width):
            mode = index % 4
            if mode == 0:
                r = (x * 255) // max(1, width - 1)
                g = (y * 255) // max(1, height - 1)
                b = 240 if ((x * 8 // width) + (y * 8 // height)) % 2 == 0 else 32
            elif mode == 1:
                dx = x - width // 2
                dy = y - height // 2
                d = int(math.hypot(dx, dy))
                r = (d * 5) & 255
                g = (128 + dx // 4) & 255
                b = (128 + dy // 4) & 255
            elif mode == 2:
                stripe = ((x + y) // max(1, width // 32)) & 1
                r = 220 if stripe else 30
                g = (x * 255) // max(1, width - 1)
                b = (y * 255) // max(1, height - 1)
            else:
                bx = x * 8 // width
                by = y * 8 // height
                palette = ((30, 80, 200), (220, 180, 40), (40, 160, 120), (200, 60, 80), (90, 90, 90))
                r, g, b = palette[(bx + by * 3) % len(palette)]
                r = (r + ((x * 7 + y * 13) & 31)) & 255
                g = (g + ((x * 5 + y * 11) & 31)) & 255
                b = (b + ((x * 3 + y * 17) & 31)) & 255
            o = 3 * x
            row[o] = r
            row[o + 1] = g
            row[o + 2] = b
        rows.append(bytes(row))
    return _encode_png(width, height, rows)


# ---------------------------------------------------------------------------
# Decision state and questions
# ---------------------------------------------------------------------------

DECISION_STATE = {
    "incident_id": "INC-2026-1229-0417",
    "reported_at": "2026-12-29T14:07:12Z",
    "status": "investigating",
    "reporter": {
        "name": "Dana Whitfield",
        "role": "on-call site reliability engineer",
        "team": "platform-reliability",
        "channel": "slack#incidents",
    },
    "service": {
        "name": "document-index",
        "tier": "tier-1",
        "region": "us-central1",
        "version": "2026.12.3",
        "deployment": "blue",
        "dependencies": ["auth-gateway", "vector-store", "object-storage", "billing-events"],
        "slo_availability": 0.999,
    },
    "summary": (
        "At 14:02 UTC the API key rotation job for document-index finished. Since then most publish requests "
        "fail with HTTP 401 invalid_api_key from auth-gateway. A small number of successful calls using a "
        "revoked key originated from an unfamiliar network range, which the security team is reviewing."
    ),
    "symptoms": [
        {"time": "14:03:10Z", "signal": "publish_error_rate", "value": 0.72, "baseline": 0.004, "note": "HTTP 401 invalid_api_key"},
        {"time": "14:05:30Z", "signal": "index_write_queue_depth", "value": 18400, "baseline": 120, "note": "writes rejected before queue drain"},
        {"time": "14:06:02Z", "signal": "search_availability", "value": 0.9997, "baseline": 0.9999, "note": "reads remain healthy"},
    ],
    "recent_changes": [
        {"time": "13:58:00Z", "actor": "ci-bot@company", "change": "scheduled api key rotation for document-index", "ticket": "OPS-4821"},
        {"time": "14:02:04Z", "actor": "key-rotator", "change": "activated key version v7", "ticket": "OPS-4821"},
        {"time": "12:40:00Z", "actor": "release-bot", "change": "deployed document-index 2026.12.3", "ticket": "REL-9917"},
    ],
    "alerts": [
        {"name": "PublishAuthFailure", "severity": "critical", "fired_at": "14:03:20Z", "condition": "5xx+401 ratio > 20% for 2m"},
        {"name": "UnexpectedKeyUsage", "severity": "high", "fired_at": "14:05:41Z", "condition": "revoked key accepted from new ASN"},
        {"name": "WriteQueueBacklog", "severity": "warning", "fired_at": "14:04:10Z", "condition": "queue depth > 10000"},
    ],
    "logs": [
        "14:02:11 document-index ERROR publish rejected status=401 invalid_api_key key_id=v6 count=141",
        "14:03:47 auth-gateway WARN accepted request with revoked key_id=v6 remote_asn=AS64512",
        "14:04:03 security-audit NOTICE anomalous key usage key_id=v6 caller_ip=203.0.113.47",
        "14:05:12 document-index INFO reads healthy search_latency_p99=96ms",
    ],
    "metrics": {
        "publish_success_rate_15m": 0.28,
        "publish_success_rate_1h": 0.61,
        "search_request_rate_per_s": 1840,
        "publish_request_rate_per_s": 95,
        "active_api_keys": {"v6": "revoked at 14:02", "v7": "active"},
    },
    "affected_customers": [
        {"account": "acct-1029", "plan": "enterprise", "tickets_last_hour": 12, "note": "cannot publish quarterly filings"},
        {"account": "acct-2210", "plan": "business", "tickets_last_hour": 4, "note": "webhook retries failing"},
    ],
    "security_signals": [
        {"signal": "revoked_key_success_count", "value": 7, "window_minutes": 6, "source": "auth-gateway"},
        {"signal": "new_caller_asn", "value": "AS64512", "geo": "unknown", "note": "not seen in baseline"},
        {"signal": "audit_log_status", "value": "enabled", "retention_days": 90},
        {"signal": "data_exfiltration_indicators", "value": 0, "note": "no bulk reads from the anomalous session"},
    ],
    "ticket_history": [
        {"id": "SUP-77120", "opened": "14:06:02Z", "priority": "high", "summary": "Publishing API returns 401 after maintenance"},
    ],
    "runbook_state": {
        "incident_commander": "dana.whitfield",
        "comms_owner": "unassigned",
        "status_page": "no update posted",
        "rollback_attempted": False,
    },
    "attachments": [
        {"name": "publish_errors_14h.png", "kind": "chart", "note": "step change at 14:02"},
    ],
}


def _decision_questions():
    return {
        "owner_team": {
            "type": "choice",
            "instructions": "Which team should own the incident response?",
            "criteria": {
                "platform": "Service reliability and infrastructure operations",
                "security": "Credential compromise and suspicious access investigation",
                "billing": "Invoices, payments, and refund handling",
                "support": "Customer tickets and communication",
                "data_engineering": "Index pipelines and schema migrations",
            },
        },
        "severity": {
            "type": "choice",
            "instructions": "What incident severity should be assigned?",
            "criteria": {
                "sev1": "Total outage or confirmed critical security breach",
                "sev2": "Major feature unavailable for many customers or active security risk",
                "sev3": "Partial degradation with a workaround",
                "sev4": "Minor issue affecting a small group",
                "sev5": "Cosmetic or informational",
            },
        },
        "customer_impact": {
            "type": "choice",
            "instructions": "What is the customer-facing impact?",
            "criteria": {
                "none": "No customer-visible behavior changed",
                "degraded": "Slower responses or intermittent errors",
                "partial_outage": "A core capability such as publishing is broadly unavailable",
                "full_outage": "The entire service is unavailable",
            },
        },
        "root_cause": {
            "type": "choice",
            "instructions": "Which root cause is best supported by the state?",
            "criteria": {
                "credential_rotation": "The API key rotation activated v7 while callers still use revoked v6",
                "schema_migration": "The recent database schema change broke writes",
                "network_partition": "A network path between services is unavailable",
                "disk_exhaustion": "Storage on the indexing workers is full",
                "code_regression": "Version 2026.12.3 introduced an authentication bug",
                "upstream_outage": "An external provider is down",
            },
        },
        "is_security_incident": {
            "type": "noul",
            "instructions": "Does the state indicate a security incident requiring security team escalation?",
        },
        "requires_customer_notification": {
            "type": "noul",
            "instructions": "Should the incident trigger a customer notification?",
        },
        "is_data_loss": {
            "type": "noul",
            "instructions": "Is there evidence of customer data loss or corruption?",
        },
        "recommended_urgency": {
            "type": "score",
            "instructions": "What response urgency does this state warrant?",
            "criteria": [
                "monitor only",
                "routine follow-up",
                "fix within business hours",
                "fix within one hour",
                "immediate all-hands response",
            ],
        },
    }


DECISION_QUESTIONS = _decision_questions()
DECISION_STATE_JSON = json.dumps(DECISION_STATE, ensure_ascii=False, separators=(",", ":"))
DECISION_3Q_KEYS = ("owner_team", "is_security_incident", "recommended_urgency")


def _decision_255_questions():
    criteria = {
        f"category_{i:03d}": f"Requests that belong to category {i:03d}"
        for i in range(1, 256)
    }
    return {
        "category_255": {
            "type": "choice",
            "instructions": "Select the single best matching category.",
            "criteria": criteria,
        },
        "urgency_10": {
            "type": "score",
            "instructions": "Rate the recommended response urgency.",
            "criteria": [
                "no action required",
                "informational only",
                "monitor for a day",
                "routine follow-up this week",
                "fix within business hours",
                "fix within four hours",
                "fix within one hour",
                "immediate response during business hours",
                "immediate response around the clock",
                "all-hands emergency response now",
            ],
        },
    }


# ---------------------------------------------------------------------------
# HTTP client and deterministic dry-run mock
# ---------------------------------------------------------------------------


class HttpClient:
    def __init__(self, base_url, timeout=600):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get_json(self, path, timeout=15):
        req = urllib.request.Request(self.base_url + path, headers={"Accept": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read(400).decode("utf-8", "replace")
            raise RuntimeError(f"GET {path} -> HTTP {e.code}: {detail}") from None
        except urllib.error.URLError as e:
            raise RuntimeError(f"GET {path} failed: {e.reason}") from None

    def post_json(self, path, payload, timeout=None):
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            self.base_url + path, data=data, method="POST",
            headers={"Content-Type": "application/json", "Accept": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout or self.timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            detail = e.read(400).decode("utf-8", "replace")
            raise RuntimeError(f"POST {path} -> HTTP {e.code}: {detail}") from None
        except urllib.error.URLError as e:
            raise RuntimeError(f"POST {path} failed: {e.reason}") from None


def _det_embed(key, dim):
    seed = hashlib.sha256(key.encode("utf-8")).digest()
    values = []
    counter = 0
    while len(values) < dim:
        block = hashlib.sha256(seed + counter.to_bytes(4, "little")).digest()
        for off in range(0, 32, 4):
            u = struct.unpack("<I", block[off:off + 4])[0]
            values.append(u / 2147483648.0 - 1.0)
            if len(values) == dim:
                break
        counter += 1
    norm = math.sqrt(sum(v * v for v in values)) or 1.0
    return [v / norm for v in values]


class MockClient:
    """In-memory stand-in for --dry-run schema and logic checks."""

    def __init__(self, model_id):
        self.model_id = model_id
        self._lock = threading.Lock()
        self.calls = 0

    def get_json(self, path, timeout=10):
        if path == "/health":
            return {
                "status": "ok", "ready": True, "model": self.model_id,
                "engine": "dry-run", "dtype": "bf16", "dry_run": True,
            }
        raise RuntimeError(f"unexpected GET {path} in dry-run")

    def post_json(self, path, payload, timeout=None):
        time.sleep(0.002)
        with self._lock:
            self.calls += 1
        if path == "/v1/embeddings":
            return self._embeddings(payload)
        if path == "/v1/rerank":
            return self._rerank(payload)
        if path == "/v1/chat/completions":
            return self._chat(payload)
        if path == "/v1/decisions":
            return self._decisions(payload)
        raise RuntimeError(f"unexpected POST {path} in dry-run")

    def _embed_dim(self):
        return 768 if "nano" in self.model_id else 1024

    def _embeddings(self, payload):
        inputs = payload.get("input") or []
        if not isinstance(inputs, list):
            inputs = [inputs]
        task = payload.get("task") or "retrieval.passage"
        fmt = payload.get("encoding_format", "float")
        dim = self._embed_dim()
        data, total_tokens = [], 0
        for i, item in enumerate(inputs):
            if isinstance(item, dict):
                key = "media:" + hashlib.sha256(
                    json.dumps(item, sort_keys=True).encode("utf-8")
                ).hexdigest()
                total_tokens += 256
            else:
                key = f"{task}:{item}"
                total_tokens += max(1, len(str(item)) // 4)
            vec = _det_embed(key, dim)
            vec32 = struct.unpack(f"<{dim}f", struct.pack(f"<{dim}f", *vec))
            if fmt == "base64":
                emb = base64.b64encode(struct.pack(f"<{dim}f", *vec32)).decode("ascii")
            else:
                emb = list(vec32)
            data.append({"object": "embedding", "index": i, "embedding": emb})
        return {
            "model": self.model_id, "object": "list", "data": data,
            "usage": {"prompt_tokens": total_tokens, "total_tokens": total_tokens},
        }

    def _rerank(self, payload):
        query = str(payload.get("query", ""))
        docs = payload.get("documents") or []
        texts = [d["text"] if isinstance(d, dict) else str(d) for d in docs]
        results = []
        for i, doc in enumerate(texts):
            h = hashlib.sha256(f"{query}\x00{doc}".encode("utf-8")).digest()
            score = struct.unpack("<I", h[:4])[0] / 4294967295.0
            results.append({"index": i, "relevance_score": round(score, 8)})
        results.sort(key=lambda r: (-r["relevance_score"], r["index"]))
        top_n = payload.get("top_n") or len(results)
        results = results[:int(top_n)]
        tokens = (len(query) + sum(len(t) for t in texts)) // 4
        return {
            "model": self.model_id, "object": "list", "results": results,
            "usage": {"total_tokens": tokens},
        }

    def _chat(self, payload):
        content = payload.get("messages", [{}])[-1].get("content", "")
        url = ""
        if isinstance(content, list):
            for part in content:
                if part.get("type") == "image_url":
                    url = (part.get("image_url") or {}).get("url", "")
        raw = base64.b64decode(url.split(",", 1)[-1]) if url else b""
        h = hashlib.sha256(raw).hexdigest()
        markdown = (
            f"# Mock page\n\nDocument hash {h[:16]}.\n\n"
            "| Item | Value |\n| --- | --- |\n| alpha | 1 |\n"
        )
        comp = 12 + (int(h[:4], 16) % 80)
        return {
            "id": "chatcmpl-dryrun", "object": "chat.completion", "model": self.model_id,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": markdown},
                "finish_reason": "stop",
            }],
            "usage": {"prompt_tokens": 1024, "completion_tokens": comp, "total_tokens": 1024 + comp},
        }

    def _decisions(self, payload):
        state = payload.get("state", "")
        state_text = state if isinstance(state, str) else json.dumps(state, ensure_ascii=False, sort_keys=True)
        state_tag = hashlib.sha256(state_text.encode("utf-8")).hexdigest()[:16]
        questions = payload.get("questions") or {}
        answers = {}
        input_chars = len(state_text)
        for qid, q in questions.items():
            input_chars += len(json.dumps(q, ensure_ascii=False))
            typ = q.get("type")
            if typ == "choice":
                options = list((q.get("criteria") or {}).keys())
                raw = []
                for opt in options:
                    h = hashlib.sha256(f"{qid}\x00{opt}\x00{state_tag}".encode("utf-8")).digest()
                    raw.append(struct.unpack("<I", h[:4])[0] / 4294967296.0 + 0.05)
                total = sum(raw)
                probs = {opt: round(v / total, 6) for opt, v in zip(options, raw)}
                choice = max(probs, key=probs.get)
                answers[qid] = {
                    "type": "choice", "choice": choice,
                    "confidence": probs[choice], "probabilities": probs,
                }
            elif typ == "noul":
                h = hashlib.sha256(f"{qid}\x00{state_tag}".encode("utf-8")).digest()
                p = 0.05 + 0.9 * (struct.unpack("<I", h[:4])[0] / 4294967296.0)
                answers[qid] = {"type": "noul", "noul": round(p, 6)}
            elif typ == "score":
                levels = q.get("criteria") or []
                raw = []
                for i in range(len(levels)):
                    h = hashlib.sha256(f"{qid}\x00{i}\x00{state_tag}".encode("utf-8")).digest()
                    raw.append(struct.unpack("<I", h[:4])[0] / 4294967296.0 + 0.05)
                total = sum(raw)
                probs = {str(i): round(v / total, 6) for i, v in enumerate(raw)}
                expected = sum(i * probs[str(i)] for i in range(len(levels)))
                top = max(probs, key=lambda k: probs[k])
                answers[qid] = {
                    "type": "score", "score": round(expected, 4),
                    "confidence": probs[top],
                    "legend": {str(i): str(level) for i, level in enumerate(levels)},
                    "probabilities": probs,
                }
            else:
                raise RuntimeError(f"dry-run: unknown question type {typ!r}")
        input_tokens = max(1, input_chars // 4)
        output_tokens = len(questions)
        return {
            "model": self.model_id,
            "usage": {
                "input_tokens": input_tokens, "output_tokens": output_tokens,
                "total_tokens": input_tokens + output_tokens,
            },
            "answers": answers,
        }


def _health_ready(health):
    """Jina servers return {status, ready}; llama-server returns {"status": "ok"}."""
    if not isinstance(health, dict):
        return False
    status = health.get("status")
    if status not in HEALTHY_STATUS:
        return False
    ready = health.get("ready")
    if ready is None:
        return status in ("ok", "ready", "healthy")
    return bool(ready)


def wait_ready(client, timeout=900, poll=3.0):
    deadline = time.monotonic() + timeout
    last_error = None
    while time.monotonic() < deadline:
        try:
            health = client.get_json("/health", timeout=10)
            if _health_ready(health):
                return health
            last_error = f"unhealthy /health: {health}"
        except Exception as e:
            last_error = str(e)
        time.sleep(poll)
    raise RuntimeError(f"server not ready after {timeout:.0f}s: {last_error}")


# ---------------------------------------------------------------------------
# Load driver
# ---------------------------------------------------------------------------


def run_load(client, path, make_payload, extract, duration, concurrency, dry_run=False, dry_iters=3):
    records, errors = [], []
    lock = threading.Lock()
    barrier = threading.Barrier(concurrency)
    deadline = time.monotonic() + duration

    def worker(wid):
        local_records, local_errors = [], []
        barrier.wait()
        i = 0
        while True:
            if dry_run:
                if i >= dry_iters:
                    break
            elif time.monotonic() >= deadline:
                break
            i += 1
            payload = make_payload(wid, i)
            t0 = time.monotonic()
            try:
                resp = client.post_json(path, payload)
                dt = time.monotonic() - t0
                rec = extract(resp, payload)
                if not isinstance(rec, dict):
                    rec = {"value": rec}
                rec["latency_s"] = dt
                local_records.append(rec)
            except Exception as e:
                local_errors.append(f"{type(e).__name__}: {str(e)[:300]}")
                if len(local_errors) >= 5 and not local_records:
                    break
        if local_records or local_errors:
            with lock:
                records.extend(local_records)
                errors.extend(local_errors)

    threads = [threading.Thread(target=worker, args=(w,), daemon=True) for w in range(concurrency)]
    t0 = time.monotonic()
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    wall = time.monotonic() - t0
    return {"records": records, "errors": errors, "wall_seconds": wall}


def summarize_load(run, units_key="docs"):
    recs = run["records"]
    wall = run["wall_seconds"]
    latencies = [r["latency_s"] for r in recs]
    units = sum(int(r.get(units_key, 0)) for r in recs)
    tokens = sum(int(r.get("tokens", 0)) for r in recs)
    return {
        "requests": len(recs),
        "error_count": len(run["errors"]),
        "errors": run["errors"][:3],
        "wall_seconds": round(wall, 3),
        "units": units,
        "tokens": tokens,
        "units_per_s": round(units / wall, 2) if wall > 0 else 0.0,
        "tok_per_s": round(tokens / wall, 1) if wall > 0 else 0.0,
        "requests_per_s": round(len(recs) / wall, 2) if wall > 0 else 0.0,
        "p50_ms": round(percentile(latencies, 0.5) * 1000, 1) if latencies else None,
        "p95_ms": round(percentile(latencies, 0.95) * 1000, 1) if latencies else None,
    }


# ---------------------------------------------------------------------------
# Family 1: embeddings
# ---------------------------------------------------------------------------


def _decode_emb64(text):
    raw = base64.b64decode(text)
    if len(raw) % 4 != 0:
        raise ValueError(f"base64 embedding has {len(raw)} bytes, not a multiple of 4")
    return list(struct.unpack(f"<{len(raw) // 4}f", raw))


def _normalize(vec):
    norm = math.sqrt(sum(float(x) * float(x) for x in vec))
    if norm == 0 or not math.isfinite(norm):
        raise ValueError("embedding has zero or non-finite norm")
    return [float(x) / norm for x in vec]


def _cosine(a, b):
    na, nb = _normalize(a), _normalize(b)
    return sum(x * y for x, y in zip(na, nb))


def _embed_extract(fmt):
    def extract(resp, payload):
        usage = resp.get("usage") or {}
        tokens = usage.get("prompt_tokens")
        if tokens is None:
            tokens = usage.get("total_tokens", 0)
        data = resp.get("data")
        if not isinstance(data, list) or not data:
            raise ValueError("embeddings response has no data")
        if fmt == "base64" and not isinstance(data[0].get("embedding"), str):
            raise ValueError("expected base64 string embedding")
        if fmt == "float" and not isinstance(data[0].get("embedding"), list):
            raise ValueError("expected float list embedding")
        return {"tokens": int(tokens or 0), "docs": len(data)}
    return extract


def run_embedding(client, args, metrics, dry_run):
    long_passages, short_passages = build_corpus()
    if len(long_passages) != 256 or len(short_passages) != 256:
        raise RuntimeError("corpus size mismatch")
    parity_texts = [long_passages[i] for i in PARITY_INDICES]
    model = args.request_model
    duration = args.duration

    prefix = args.text_prefix or ""

    def text_payload(texts, fmt, task="retrieval.passage"):
        payload = {
            "model": model,
            "input": [prefix + t for t in texts] if prefix else list(texts),
            "encoding_format": fmt,
            "normalized": True,
        }
        if not prefix:
            payload["task"] = task
        return payload

    def payload(texts, fmt):
        return text_payload(texts, fmt, "retrieval.passage")

    def make_bulk_b64(wid, i):
        start = ((i * 8 + wid) * 32) % 256
        batch = [long_passages[(start + j) % 256] for j in range(32)]
        return text_payload(batch, "base64")

    def make_bulk_float(wid, i):
        start = ((i * 8 + wid) * 32) % 256
        batch = [long_passages[(start + j) % 256] for j in range(32)]
        return text_payload(batch, "float")

    def make_short_b64(wid, i):
        start = ((i * 8 + wid) * 32) % 256
        batch = [short_passages[(start + j) % 256] for j in range(32)]
        return text_payload(batch, "base64")

    def make_interactive(wid, i):
        text = long_passages[((i * 32 + wid) * 7) % 256]
        return text_payload([text], "base64", "retrieval.query")

    # Warmup
    warmup = client.post_json(
        "/v1/embeddings",
        payload(long_passages[:4], "base64"),
        timeout=args.timeout,
    )
    _embed_extract("base64")(warmup, None)
    short_warm = client.post_json(
        "/v1/embeddings",
        payload(short_passages[:4], "base64"),
        timeout=args.timeout,
    )
    _embed_extract("base64")(short_warm, None)

    bulk_run = run_load(
        client, "/v1/embeddings", make_bulk_b64, _embed_extract("base64"),
        duration, 8, dry_run=dry_run,
    )
    bulk = summarize_load(bulk_run)
    metrics.update({
        "tok_per_s_bulk": bulk["tok_per_s"],
        "docs_per_s_bulk": bulk["units_per_s"],
        "p50_ms_bulk": bulk["p50_ms"],
        "p95_ms_bulk": bulk["p95_ms"],
        "bulk_requests": bulk["requests"],
        "bulk_error_count": bulk["error_count"],
        "bulk_errors": bulk["errors"],
    })

    float_run = run_load(
        client, "/v1/embeddings", make_bulk_float, _embed_extract("float"),
        10, 8, dry_run=dry_run,
    )
    flt = summarize_load(float_run)
    metrics.update({
        "tok_per_s_float": flt["tok_per_s"],
        "docs_per_s_float": flt["units_per_s"],
        "p50_ms_float": flt["p50_ms"],
        "p95_ms_float": flt["p95_ms"],
        "float_requests": flt["requests"],
        "float_error_count": flt["error_count"],
        "base64_vs_float_ratio": round(bulk["tok_per_s"] / flt["tok_per_s"], 3) if flt["tok_per_s"] else None,
    })

    conc_run = run_load(
        client, "/v1/embeddings", make_interactive, _embed_extract("base64"),
        15, 32, dry_run=dry_run,
    )
    conc = summarize_load(conc_run)
    metrics.update({
        "docs_per_s_conc32": conc["units_per_s"],
        "p50_ms_conc32": conc["p50_ms"],
        "p95_ms_conc32": conc["p95_ms"],
        "conc32_requests": conc["requests"],
        "conc32_error_count": conc["error_count"],
    })

    short_run = run_load(
        client, "/v1/embeddings", make_short_b64, _embed_extract("base64"),
        10, 8, dry_run=dry_run,
    )
    short = summarize_load(short_run)
    metrics.update({
        "tok_per_s_50t": short["tok_per_s"],
        "docs_per_s_50t": short["units_per_s"],
        "p50_ms_50t": short["p50_ms"],
        "p95_ms_50t": short["p95_ms"],
        "short_requests": short["requests"],
        "short_error_count": short["error_count"],
    })

    # Multimodal smoke test
    if args.skip_mm:
        metrics["mm_skipped"] = True
    else:
        images = [synthetic_png(i, 512, 512) for i in range(4)]
        b64_images = [base64.b64encode(png).decode("ascii") for png in images]

        if args.llama_mm:
            mm_path = "/embeddings"

            def mm_payload(b64):
                return {"content": [{"prompt_string": "<__media__>", "multimodal_data": [b64]}]}

            def mm_vector(resp):
                items = resp if isinstance(resp, list) else (resp.get("data") or [])
                if not items or not isinstance(items[0], dict):
                    raise ValueError("multimodal response returned no embedding")
                emb = items[0].get("embedding")
                if isinstance(emb, str):
                    return _decode_emb64(emb)
                while isinstance(emb, list) and emb and isinstance(emb[0], list):
                    emb = emb[0]
                if not isinstance(emb, list) or not emb:
                    raise ValueError("multimodal response missing embedding vector")
                return [float(x) for x in emb]
        else:
            mm_path = "/v1/embeddings"

            def mm_payload(b64):
                return {
                    "model": model,
                    "input": [{
                        "type": "image_base64",
                        "image_base64": {"base64": b64, "mime_type": "image/png"},
                    }],
                    "task": "retrieval.passage",
                    "encoding_format": "base64",
                    "normalized": True,
                }

            def mm_vector(resp):
                data = resp.get("data") or []
                if not data or not isinstance(data[0].get("embedding"), str):
                    raise ValueError("multimodal response missing base64 embedding")
                return _decode_emb64(data[0]["embedding"])

        mm_ok = True
        mm_error = None
        mm_dims = []
        try:
            warm = client.post_json(mm_path, mm_payload(b64_images[0]), timeout=args.timeout)
            if not mm_vector(warm):
                raise ValueError("multimodal warmup returned no data")
            t0 = time.monotonic()
            for b64 in b64_images:
                resp = client.post_json(mm_path, mm_payload(b64), timeout=args.timeout)
                vec = mm_vector(resp)
                if not vec:
                    raise ValueError("multimodal embedding is empty")
                mm_dims.append(len(vec))
            mm_wall = time.monotonic() - t0
            metrics["mm_imgs_per_s"] = round(len(b64_images) / mm_wall, 3) if mm_wall > 0 else 0.0
            metrics["mm_ms_per_img"] = round(mm_wall * 1000.0 / len(b64_images), 1)
            metrics["mm_dim"] = mm_dims[0]
            metrics["mm_wall_seconds"] = round(mm_wall, 3)
        except Exception as e:
            mm_ok = False
            mm_error = f"{type(e).__name__}: {str(e)[:300]}"
            metrics["mm_imgs_per_s"] = 0.0
        metrics["mm_ok"] = mm_ok
        if mm_error:
            metrics["mm_error"] = mm_error

    # Parity check: base64 float32 bytes == float response; save reference vectors
    b64_resp = client.post_json("/v1/embeddings", payload(parity_texts, "base64"), timeout=args.timeout)
    float_resp = client.post_json("/v1/embeddings", payload(parity_texts, "float"), timeout=args.timeout)
    b64_items = {int(d["index"]): d["embedding"] for d in b64_resp.get("data") or []}
    float_items = {int(d["index"]): d["embedding"] for d in float_resp.get("data") or []}
    if len(b64_items) != len(parity_texts) or len(float_items) != len(parity_texts):
        raise RuntimeError(f"parity response sizes {len(b64_items)}/{len(float_items)} != {len(parity_texts)}")
    max_diff = 0.0
    dim = None
    vectors = []
    for i in range(len(parity_texts)):
        vb = _decode_emb64(b64_items[i])
        vf = [float(x) for x in float_items[i]]
        if len(vb) != len(vf):
            raise AssertionError(f"parity dimension mismatch at index {i}: {len(vb)} vs {len(vf)}")
        dim = len(vb)
        for a, b in zip(vb, vf):
            diff = abs(a - b)
            if diff > max_diff:
                max_diff = diff
        vectors.append(_normalize(vf))
    metrics["parity_max_abs_diff"] = max_diff
    metrics["parity_ok"] = max_diff < 1e-5
    metrics["embedding_dim"] = dim
    metrics["reference_vectors"] = {
        "normalized": True,
        "dim": dim,
        "texts": parity_texts,
        "vectors": [[round(x, 7) for x in vec] for vec in vectors],
    }
    if max_diff >= 1e-5:
        raise AssertionError(f"base64 vs float parity failed: max abs diff {max_diff:.3g} >= 1e-5")

    if args.ref_json:
        ref = load_json_file(args.ref_json)
        ref_block = ref.get("reference_vectors") or {}
        ref_texts = ref_block.get("texts") or []
        ref_vectors = ref_block.get("vectors") or []
        if not ref_vectors:
            raise RuntimeError("--ref-json has no reference_vectors.vectors")
        ref_map = dict(zip(ref_texts, ref_vectors)) if ref_texts else {}
        cos_vals, delta_vals = [], []
        for i, (text, cur) in enumerate(zip(parity_texts, vectors)):
            rv = ref_map.get(text)
            if rv is None and len(ref_vectors) == len(vectors):
                rv = ref_vectors[i]
            if rv is None:
                raise RuntimeError("--ref-json reference texts do not match the parity texts")
            if len(rv) != len(cur):
                raise RuntimeError(f"--ref-json vector dim {len(rv)} != current dim {len(cur)}")
            cos_vals.append(_cosine(cur, rv))
            delta_vals.append(max(abs(a - b) for a, b in zip(_normalize(cur), _normalize(rv))))
        metrics["min_cosine_vs_ref"] = round(min(cos_vals), 6)
        metrics["mean_cosine_vs_ref"] = round(sum(cos_vals) / len(cos_vals), 6)
        metrics["max_abs_delta_vs_ref"] = round(max(delta_vals), 6)


# ---------------------------------------------------------------------------
# Family 2: reranker
# ---------------------------------------------------------------------------

STRESS_29K_TARGETS = [
    850, 1260, 1680, 1260, 2520, 2100, 2940, 1680,
    2100, 1050, 2730, 3150, 1470, 2100, 1260, 1890,
]


def _rerank_extract(resp, payload):
    usage = resp.get("usage") or {}
    tokens = usage.get("total_tokens")
    if tokens is None:
        tokens = usage.get("prompt_tokens", 0)
    results = resp.get("results")
    if not isinstance(results, list) or not results:
        raise ValueError("rerank response has no results")
    docs = payload.get("documents") or []
    return {"tokens": int(tokens or 0), "pairs": len(docs)}


def _pearson(x, y):
    n = len(x)
    if n < 2:
        return None
    mx, my = sum(x) / n, sum(y) / n
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    dx = math.sqrt(sum((a - mx) ** 2 for a in x))
    dy = math.sqrt(sum((b - my) ** 2 for b in y))
    if dx == 0 or dy == 0:
        return None
    return num / (dx * dy)


def _ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        avg = (i + j) / 2.0 + 1.0
        for k in range(i, j + 1):
            ranks[order[k]] = avg
        i = j + 1
    return ranks


def _spearman(x, y):
    return _pearson(_ranks(x), _ranks(y))


def _rerank_scores(resp):
    by_index = {}
    for item in resp.get("results") or []:
        by_index[int(item["index"])] = float(item["relevance_score"])
    return by_index


def _top10_order(by_index):
    return [idx for idx, _ in sorted(by_index.items(), key=lambda kv: (-kv[1], kv[0]))[:10]]


def run_reranker(client, args, metrics, dry_run):
    model = args.request_model
    long_corpus, _ = build_corpus()
    docs_50 = generate_en_docs(7001, 32, 32, 40, relevant_first=True)
    docs_256 = generate_en_docs(7002, 32, 185, 205)
    docs_500 = generate_en_docs(7003, 32, 385, 410)

    def make_payload(docs, top_n=None):
        return {
            "model": model,
            "query": RERANK_QUERY,
            "documents": list(docs),
            "top_n": top_n if top_n is not None else len(docs),
        }

    # Warmup
    warm = client.post_json(
        "/v1/rerank", make_payload(docs_50[:8], top_n=8), timeout=args.timeout
    )
    _rerank_extract(warm, {"documents": docs_50[:8]})

    concurrency = args.rerank_concurrency
    phases = [
        ("50t", docs_50, 30, "pairs_per_s_50t", "p50_ms_50t", "p95_ms_50t"),
        ("256t", docs_256, 20, "pairs_per_s_256t", "p50_ms_256t", "p95_ms_256t"),
        ("500t", docs_500, 15, "pairs_per_s_500t", "p50_ms_500t", "p95_ms_500t"),
    ]
    for name, docs, duration, rate_key, p50_key, p95_key in phases:
        def make_phase(wid, i, _docs=docs):
            shift = (wid + i * concurrency) % len(_docs)
            rotated = _docs[shift:] + _docs[:shift]
            return make_payload(rotated)

        run = run_load(
            client, "/v1/rerank", make_phase, _rerank_extract,
            duration, concurrency, dry_run=dry_run,
        )
        summary = summarize_load(run, units_key="pairs")
        metrics[rate_key] = summary["units_per_s"]
        metrics[p50_key] = summary["p50_ms"]
        metrics[p95_key] = summary["p95_ms"]
        metrics[f"{name}_requests"] = summary["requests"]
        metrics[f"{name}_error_count"] = summary["error_count"]
        metrics[f"{name}_tok_per_s"] = summary["tok_per_s"]

    # Fixed 32-doc scores for reproducibility checks
    score_resp = client.post_json(
        "/v1/rerank", make_payload(docs_50, top_n=32), timeout=args.timeout
    )
    by_index = _rerank_scores(score_resp)
    if len(by_index) != 32:
        raise RuntimeError(f"expected 32 rerank scores, got {len(by_index)}")
    metrics["scores_32doc"] = {
        "query": RERANK_QUERY,
        "num_docs": 32,
        "results": [
            {"index": i, "relevance_score": by_index[i]} for i in sorted(by_index)
        ],
    }

    if args.stress_29k:
        stress_docs = generate_stress_docs(long_corpus, STRESS_29K_TARGETS)
        try:
            t0 = time.monotonic()
            resp = client.post_json(
                "/v1/rerank", make_payload(stress_docs, top_n=16), timeout=args.timeout
            )
            elapsed = time.monotonic() - t0
            usage = resp.get("usage") or {}
            tokens = usage.get("total_tokens", 0)
            metrics.update({
                "stress_29k_ok": True,
                "stress_29k_seconds": round(elapsed, 3),
                "stress_29k_prompt_tokens": int(tokens or 0),
                "stress_29k_pairs_per_s": round(16.0 / elapsed, 3) if elapsed > 0 else 0.0,
                "stress_29k_tokens_est": int(sum(
                    estimate_tokens(d) for d in stress_docs
                )),
            })
        except Exception as e:
            metrics.update({
                "stress_29k_ok": False,
                "stress_29k_error": f"{type(e).__name__}: {str(e)[:300]}",
            })

    if args.ref_json:
        ref = load_json_file(args.ref_json)
        ref_block = ref.get("scores_32doc") or {}
        ref_results = ref_block.get("results") or []
        if not ref_results:
            raise RuntimeError("--ref-json has no scores_32doc.results")
        ref_by_index = {int(r["index"]): float(r["relevance_score"]) for r in ref_results}
        common = sorted(set(by_index) & set(ref_by_index))
        if len(common) < 2:
            raise RuntimeError("--ref-json has too few matching indices for comparison")
        cur_scores = [by_index[i] for i in common]
        ref_scores = [ref_by_index[i] for i in common]
        cur_top10 = _top10_order({i: by_index[i] for i in common})
        ref_top10 = _top10_order({i: ref_by_index[i] for i in common})
        metrics["top10_order_match"] = cur_top10 == ref_top10
        metrics["top10_set_match"] = set(cur_top10) == set(ref_top10)
        metrics["pearson_r_vs_ref"] = round_n(_pearson(cur_scores, ref_scores), 6)
        metrics["spearman_r_vs_ref"] = round_n(_spearman(cur_scores, ref_scores), 6)
        metrics["max_abs_score_delta_vs_ref"] = round(
            max(abs(a - b) for a, b in zip(cur_scores, ref_scores)), 8
        )


# ---------------------------------------------------------------------------
# Family 3: OCR
# ---------------------------------------------------------------------------


def _hf_list_pdfs(category):
    url = HF_OCR_TREE + category
    req = urllib.request.Request(url, headers={"User-Agent": "jina-bench/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:
        raise RuntimeError(f"failed to list {HF_OCR_DATASET}/{category}: {e}") from None
    if not isinstance(data, list):
        raise RuntimeError(f"unexpected HuggingFace tree response for {category}: {str(data)[:200]}")
    paths = sorted(e["path"] for e in data if isinstance(e, dict) and str(e.get("path", "")).endswith(".pdf"))
    if not paths:
        raise RuntimeError(f"no PDFs listed for category {category}")
    return paths


def _pick_even(paths, count):
    if count >= len(paths):
        return list(paths)
    if count == 1:
        return [paths[len(paths) // 2]]
    return [paths[round(k * (len(paths) - 1) / (count - 1))] for k in range(count)]


def _download_file(url, dest, timeout=120):
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    tmp = dest + ".part"
    req = urllib.request.Request(url, headers={"User-Agent": "jina-bench/1.0"})
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r, open(tmp, "wb") as f:
            while True:
                chunk = r.read(1 << 16)
                if not chunk:
                    break
                f.write(chunk)
        with open(tmp, "rb") as f:
            head = f.read(5)
        if head[:4] != b"%PDF":
            raise RuntimeError(f"not a PDF: {url}")
        os.replace(tmp, dest)
    except Exception:
        try:
            os.remove(tmp)
        except OSError:
            pass
        raise


def _ensure_pdf_renderer():
    for module in ("pypdfium2", "fitz", "pdf2image"):
        try:
            __import__(module)
            return
        except Exception:
            continue
    raise RuntimeError(
        "no PDF renderer available to prepare OCR pages; install one with "
        "`pip install pypdfium2 pillow` (or PyMuPDF `pip install pymupdf`), "
        "or pass --pages-dir pointing to pre-rendered 1288px PNG pages"
    )


def _render_pdf_first_page(pdf_path, png_path, long_edge=OCR_LONG_EDGE):
    errors = []
    try:
        import pypdfium2 as pdfium
        doc = pdfium.PdfDocument(str(pdf_path))
        try:
            page = doc[0]
            w, h = page.get_size()
            scale = long_edge / max(w, h)
            bitmap = page.render(scale=scale)
            try:
                img = bitmap.to_pil()
                if img.mode != "RGB":
                    img = img.convert("RGB")
                img.save(str(png_path), format="PNG")
                return
            except Exception:
                arr = bitmap.to_numpy()
                height, width = arr.shape[0], arr.shape[1]
                rows = []
                for y in range(height):
                    row = bytearray(width * 3)
                    for x in range(width):
                        o = 3 * x
                        px = arr[y, x]
                        row[o], row[o + 1], row[o + 2] = int(px[0]), int(px[1]), int(px[2])
                    rows.append(bytes(row))
                with open(png_path, "wb") as f:
                    f.write(_encode_png(width, height, rows))
                return
        finally:
            doc.close()
    except Exception as e:
        errors.append(f"pypdfium2: {type(e).__name__}: {e}")
    try:
        import fitz
        doc = fitz.open(str(pdf_path))
        try:
            page = doc[0]
            rect = page.rect
            zoom = long_edge / max(rect.width, rect.height)
            pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)
            pix.save(str(png_path))
            return
        finally:
            doc.close()
    except Exception as e:
        errors.append(f"fitz: {type(e).__name__}: {e}")
    try:
        from pdf2image import convert_from_path
        from PIL import Image
        images = convert_from_path(str(pdf_path), first_page=1, last_page=1, dpi=200)
        img = images[0]
        w, h = img.size
        scale = long_edge / max(w, h)
        if abs(scale - 1.0) > 0.01:
            img = img.resize((max(1, round(w * scale)), max(1, round(h * scale))), Image.LANCZOS)
        img.convert("RGB").save(str(png_path), format="PNG")
        return
    except Exception as e:
        errors.append(f"pdf2image: {type(e).__name__}: {e}")
    raise RuntimeError(
        "failed to render PDF to PNG; install pypdfium2+pillow or pymupdf "
        f"({'; '.join(errors)})"
    )


def prepare_ocr_pages(out_dir, long_edge=OCR_LONG_EDGE):
    """Download a deterministic 64-page olmOCR-bench slice and render to PNG."""
    count = sum(n for _, n in OCR_CATEGORIES)
    os.makedirs(out_dir, exist_ok=True)
    manifest_path = os.path.join(out_dir, "manifest.json")
    if os.path.exists(manifest_path):
        try:
            manifest = load_json_file(manifest_path)
            if manifest.get("page_count") == count and manifest.get("long_edge_px") == long_edge:
                files = [p["file"] for p in manifest.get("pages", [])]
                if len(files) == count and all(os.path.exists(os.path.join(out_dir, f)) for f in files):
                    print(f"[ocr] reusing {count} prepared pages in {out_dir}")
                    return manifest
        except Exception:
            pass

    print(f"[ocr] selecting {count} stratified pages from {HF_OCR_DATASET} ...")
    queues = []
    for category, want in OCR_CATEGORIES:
        paths = _hf_list_pdfs(category)
        queues.append((category, _pick_even(paths, want)))
    chosen = []
    while any(lst for _, lst in queues):
        for category, lst in queues:
            if lst:
                chosen.append((category, lst.pop(0)))
    if len(chosen) != count:
        raise RuntimeError(f"expected {count} pages, selected {len(chosen)}")

    entries, todo = [], []
    prefix = "bench_data/pdfs/"
    for i, (category, hf_path) in enumerate(chosen):
        rel = hf_path[len(prefix):] if hf_path.startswith(prefix) else hf_path
        fname = f"page_{i:03d}.png"
        url = HF_OCR_RESOLVE + urllib.parse.quote(hf_path)
        entry = {
            "index": i, "file": fname, "category": category,
            "pdf": rel, "pdf_url": url,
        }
        entries.append(entry)
        if not os.path.exists(os.path.join(out_dir, fname)):
            todo.append((i, rel, url))

    if todo:
        _ensure_pdf_renderer()
        for done, (i, rel, url) in enumerate(todo, 1):
            local_pdf = os.path.join(out_dir, "pdfs", rel)
            if not os.path.exists(local_pdf):
                print(f"[ocr] download {done}/{len(todo)} {rel}")
                _download_file(url, local_pdf)
            print(f"[ocr] render page_{i:03d}.png <- {rel}")
            _render_pdf_first_page(local_pdf, os.path.join(out_dir, f"page_{i:03d}.png"), long_edge)

    manifest = {
        "dataset": HF_OCR_DATASET,
        "long_edge_px": long_edge,
        "page_count": len(entries),
        "selection": "deterministic stratified even-spacing per category",
        "categories": [{"category": c, "count": n} for c, n in OCR_CATEGORIES],
        "pages": entries,
    }
    write_json_atomic(manifest_path, manifest)
    print(f"[ocr] prepared {len(entries)} pages in {out_dir}")
    return manifest


def load_ocr_pages(pages_dir, max_pages=64):
    manifest_path = os.path.join(pages_dir, "manifest.json")
    entries = []
    if os.path.exists(manifest_path):
        try:
            manifest = load_json_file(manifest_path)
            for p in manifest.get("pages", []):
                if os.path.exists(os.path.join(pages_dir, p["file"])):
                    entries.append(p)
        except Exception:
            entries = []
    if not entries:
        if not os.path.isdir(pages_dir):
            raise RuntimeError(f"pages directory not found: {pages_dir}")
        names = sorted(n for n in os.listdir(pages_dir) if n.lower().endswith(".png"))
        entries = [{"file": n, "category": None} for n in names]
    entries = entries[:max_pages]
    if not entries:
        raise RuntimeError(f"no PNG pages found in {pages_dir}")
    pages = []
    for p in entries:
        path = os.path.join(pages_dir, p["file"])
        with open(path, "rb") as f:
            data = f.read()
        if not data.startswith(b"\x89PNG"):
            raise RuntimeError(f"not a PNG: {path}")
        pages.append({"file": p["file"], "category": p.get("category"), "png": data})
    return pages


def make_dry_ocr_pages(count=64):
    return [
        {"file": f"page_{i:03d}.png", "category": "dry-run", "png": synthetic_png(i, 64, 64)}
        for i in range(count)
    ]


def _ocr_payload(model, png_bytes):
    b64 = base64.b64encode(png_bytes).decode("ascii")
    return {
        "model": model,
        "messages": [{
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{b64}"}},
                {"type": "text", "text": OCR_EVAL_PROMPT},
            ],
        }],
        "temperature": 0.0,
        "max_tokens": 8192,
        "repetition_penalty": 1.05,
        "stream": False,
    }


def _parse_chat_response(resp):
    choices = resp.get("choices") or []
    if not choices:
        raise ValueError("chat response has no choices")
    content = (choices[0].get("message") or {}).get("content")
    if content is None:
        raise ValueError("chat response has no message content")
    usage = resp.get("usage") or {}
    tokens = usage.get("completion_tokens")
    if tokens is None:
        tokens = usage.get("output_tokens", 0)
    return str(content), int(tokens or 0)


def run_ocr(client, args, metrics, dry_run):
    model = args.request_model
    concurrency = args.concurrency or 16
    pages_dir = args.pages_dir
    if pages_dir:
        pages = load_ocr_pages(pages_dir, max_pages=64)
    elif dry_run:
        pages = make_dry_ocr_pages(64)
    else:
        cache_dir = os.environ.get("JINA_BENCH_OCR_PAGES") or os.path.join(
            os.environ.get("JINA_BENCH_CACHE") or os.path.join(os.path.expanduser("~"), ".cache", "jina-bench"),
            "olmocr_64_1288px",
        )
        prepare_ocr_pages(cache_dir)
        pages = load_ocr_pages(cache_dir, max_pages=64)
    if not pages:
        raise RuntimeError("no OCR pages to benchmark")
    metrics.update({
        "concurrency": concurrency,
        "pages_total": len(pages),
        "max_tokens": 8192,
        "temperature": 0.0,
        "repetition_penalty": 1.05,
        "prompt": "eval",
        "pages_dir": pages_dir or ("dry-run" if dry_run else "cache"),
    })

    # Warmup with the first page
    warm_payload = _ocr_payload(model, pages[0]["png"])
    warm = client.post_json("/v1/chat/completions", warm_payload, timeout=args.timeout)
    _parse_chat_response(warm)

    def run_page(index):
        page = pages[index]
        t0 = time.monotonic()
        try:
            resp = client.post_json(
                "/v1/chat/completions",
                _ocr_payload(model, page["png"]),
                timeout=args.timeout,
            )
            content, tokens = _parse_chat_response(resp)
            return {
                "index": index, "file": page["file"], "ok": True,
                "seconds": time.monotonic() - t0, "markdown": content,
                "tokens": tokens, "error": None,
            }
        except Exception as e:
            return {
                "index": index, "file": page["file"], "ok": False,
                "seconds": time.monotonic() - t0, "markdown": None,
                "tokens": 0, "error": f"{type(e).__name__}: {str(e)[:300]}",
            }

    t0 = time.monotonic()
    with concurrent.futures.ThreadPoolExecutor(max_workers=min(concurrency, len(pages))) as pool:
        results = list(pool.map(run_page, range(len(pages))))
    wall = time.monotonic() - t0
    results.sort(key=lambda r: r["index"])

    ok = [r for r in results if r["ok"]]
    failed = [r for r in results if not r["ok"]]
    if not ok:
        first_err = failed[0]["error"] if failed else "unknown error"
        raise RuntimeError(f"all OCR pages failed: {first_err}")
    latencies = [r["seconds"] for r in ok]
    total_tokens = sum(r["tokens"] for r in ok)
    metrics.update({
        "pages_completed": len(ok),
        "error_count": len(failed),
        "errors": [r["error"] for r in failed[:3]],
        "wall_seconds": round(wall, 3),
        "pages_per_s": round(len(ok) / wall, 3) if wall > 0 else 0.0,
        "out_tok_per_s": round(total_tokens / wall, 1) if wall > 0 else 0.0,
        "mean_out_tokens_per_page": round(total_tokens / len(ok), 1),
        "p50_sec_per_page": round(percentile(latencies, 0.5), 3),
        "p95_sec_per_page": round(percentile(latencies, 0.95), 3),
    })

    first5 = []
    for r in results[:5]:
        first5.append({
            "index": r["index"],
            "file": r["file"],
            "markdown": r["markdown"],
            "completion_tokens": r["tokens"],
            "seconds": round(r["seconds"], 3),
            "error": r["error"],
        })
    metrics["first_5_pages"] = first5

    if args.ref_json:
        ref = load_json_file(args.ref_json)
        ref_pages = ref.get("first_5_pages") or []
        if not ref_pages:
            raise RuntimeError("--ref-json has no first_5_pages outputs")
        ref_by_index = {int(p.get("index", i)): p for i, p in enumerate(ref_pages)}
        exact_matches = []
        similarities = []
        for i, cur in enumerate(first5):
            ref_item = ref_by_index.get(cur["index"])
            ref_text = ref_item.get("markdown") if ref_item else None
            cur_text = cur["markdown"]
            if ref_text is None or cur_text is None:
                exact_matches.append(False)
                similarities.append(0.0)
                continue
            exact_matches.append(ref_text == cur_text)
            similarities.append(difflib.SequenceMatcher(None, cur_text, ref_text).ratio())
        metrics.update({
            "exact_text_match_5pages": bool(exact_matches) and all(exact_matches),
            "exact_text_match_count_5pages": sum(1 for x in exact_matches if x),
            "exact_text_matches": exact_matches,
            "char_similarity_5pages": [round(x, 6) for x in similarities],
            "char_similarity_ratio_5pages": round(sum(similarities) / len(similarities), 6),
            "char_similarity_min_5pages": round(min(similarities), 6),
        })


# ---------------------------------------------------------------------------
# Family 4: decision
# ---------------------------------------------------------------------------


def _decision_answer_payload(model, state, questions):
    return {"model": model, "state": state, "questions": questions}


def _parse_decision_response(resp, questions):
    answers = resp.get("answers")
    if answers is None:
        answers = resp.get("results")
    if not isinstance(answers, dict):
        raise ValueError("decision response missing answers/results object")
    parsed = {}
    for qid, q in questions.items():
        a = answers.get(qid)
        if not isinstance(a, dict):
            raise ValueError(f"decision response missing answer for {qid!r}")
        typ = q.get("type")
        if typ == "choice":
            probs = a.get("probabilities")
            if isinstance(probs, dict):
                probs = {str(k): float(v) for k, v in probs.items()}
            else:
                probs = {}
            choice = a.get("choice")
            if choice is None and probs:
                choice = max(probs, key=probs.get)
            parsed[qid] = {
                "type": "choice",
                "argmax": choice,
                "probabilities": probs,
                "confidence": a.get("confidence"),
            }
        elif typ == "noul":
            p = a.get("noul")
            if p is None:
                p = a.get("p_true")
            if p is None:
                probs = a.get("probabilities") or {}
                if isinstance(probs, dict) and ("true" in probs or True in probs):
                    p = probs.get("true", probs.get(True))
            if p is None:
                raise ValueError(f"noul answer for {qid!r} has no probability")
            p = float(p)
            parsed[qid] = {
                "type": "noul",
                "argmax": bool(p >= 0.5),
                "p_true": round(p, 8),
                "probabilities": {"false": round(1.0 - p, 8), "true": round(p, 8)},
            }
        elif typ == "score":
            probs = a.get("probabilities")
            if isinstance(probs, list):
                probs = {str(i): float(v) for i, v in enumerate(probs)}
            elif isinstance(probs, dict):
                probs = {str(k): float(v) for k, v in probs.items()}
            else:
                probs = {}
            levels = len(q.get("criteria") or [])
            argmax = None
            if probs:
                top_key = max(probs, key=lambda k: probs[k])
                try:
                    argmax = int(top_key)
                except (TypeError, ValueError):
                    argmax = top_key
            expected = a.get("score")
            if expected is None and probs:
                try:
                    expected = sum(int(k) * v for k, v in probs.items())
                except (TypeError, ValueError):
                    expected = None
            parsed[qid] = {
                "type": "score",
                "argmax": argmax,
                "score": round(float(expected), 6) if expected is not None else None,
                "confidence": a.get("confidence"),
                "probabilities": probs,
                "num_levels": levels,
            }
        else:
            raise ValueError(f"unknown question type {typ!r}")
    return parsed


def _decision_extract(resp, payload):
    questions = payload.get("questions") or {}
    answers = resp.get("answers")
    if answers is None:
        answers = resp.get("results")
    if not isinstance(answers, dict):
        raise ValueError("decision response missing answers/results")
    usage = resp.get("usage") or {}
    tokens = usage.get("input_tokens", 0)
    if not tokens:
        tokens = usage.get("total_tokens", 0)
    return {"tokens": int(tokens or 0), "questions": len(answers)}


def _prob_vector(answer):
    probs = answer.get("probabilities") or {}
    if answer["type"] == "score":
        keys = sorted(probs, key=lambda k: int(k) if str(k).isdigit() else str(k))
    elif answer["type"] == "noul":
        keys = ["false", "true"]
    else:
        keys = sorted(probs)
    return [(k, float(probs[k])) for k in keys if k in probs]


def run_decision(client, args, metrics, dry_run):
    model = args.request_model
    concurrency = args.concurrency or 8
    duration = args.duration
    state = DECISION_STATE_JSON
    questions = DECISION_QUESTIONS
    metrics.update({
        "concurrency": concurrency,
        "questions_pack": len(questions),
        "state_chars": len(state),
        "state_est_tokens": int(round(len(state) / 3.8)),
    })

    # Warmup and the 8-question capture
    warm = client.post_json(
        "/v1/decisions",
        _decision_answer_payload(model, state, {
            "warmup": {"type": "noul", "instructions": "Is this a warm-up request?"}
        }),
        timeout=args.timeout,
    )
    _decision_extract(warm, {"questions": {}})

    capture_payload = _decision_answer_payload(model, state, questions)
    t_capture = time.monotonic()
    capture_resp = client.post_json("/v1/decisions", capture_payload, timeout=args.timeout)
    capture_seconds = time.monotonic() - t_capture
    parsed_capture = _parse_decision_response(capture_resp, questions)
    metrics["outputs_8q"] = parsed_capture
    metrics["capture_8q_seconds"] = round(capture_seconds, 3)

    def make_8q(wid, i):
        return _decision_answer_payload(model, state, questions)

    run8 = run_load(
        client, "/v1/decisions", make_8q, _decision_extract,
        duration, concurrency, dry_run=dry_run,
    )
    s8 = summarize_load(run8, units_key="questions")
    metrics.update({
        "questions_per_s": s8["units_per_s"],
        "requests_per_s": s8["requests_per_s"],
        "p50_ms": s8["p50_ms"],
        "p95_ms": s8["p95_ms"],
        "pack8_requests": s8["requests"],
        "pack8_error_count": s8["error_count"],
        "pack8_errors": s8["errors"],
        "pack8_input_tok_per_s": s8["tok_per_s"],
    })

    # Single-request 3-question pack (10 runs)
    q3 = {k: questions[k] for k in DECISION_3Q_KEYS}
    payload3 = _decision_answer_payload(model, state, q3)
    lat3 = []
    for _ in range(10):
        t0 = time.monotonic()
        resp = client.post_json("/v1/decisions", payload3, timeout=args.timeout)
        lat3.append(time.monotonic() - t0)
        _decision_extract(resp, payload3)
    metrics.update({
        "p50_3q_ms": round(percentile(lat3, 0.5) * 1000, 1),
        "p95_3q_ms": round(percentile(lat3, 0.95) * 1000, 1),
        "runs_3q": len(lat3),
    })

    # Single-request 255-option choice + 10-level score (5 runs)
    q255 = _decision_255_questions()
    payload255 = _decision_answer_payload(model, state, q255)
    lat255 = []
    for _ in range(5):
        t0 = time.monotonic()
        resp = client.post_json("/v1/decisions", payload255, timeout=args.timeout)
        lat255.append(time.monotonic() - t0)
        _decision_extract(resp, payload255)
    metrics.update({
        "p50_255opt_ms": round(percentile(lat255, 0.5) * 1000, 1),
        "p95_255opt_ms": round(percentile(lat255, 0.95) * 1000, 1),
        "runs_255opt": len(lat255),
    })

    # Single-question-per-request load, isolates prefix-cache behavior
    if not args.skip_1q:
        qkeys = list(questions.keys())

        def make_1q(wid, i):
            qid = qkeys[(wid + i * concurrency) % len(qkeys)]
            return _decision_answer_payload(model, state, {qid: questions[qid]})

        run1 = run_load(
            client, "/v1/decisions", make_1q, _decision_extract,
            15, concurrency, dry_run=dry_run,
        )
        s1 = summarize_load(run1, units_key="questions")
        metrics.update({
            "questions_per_s_1q": s1["units_per_s"],
            "requests_per_s_1q": s1["requests_per_s"],
            "p50_ms_1q": s1["p50_ms"],
            "p95_ms_1q": s1["p95_ms"],
            "pack1_requests": s1["requests"],
            "pack1_error_count": s1["error_count"],
        })

    if args.ref_json:
        ref = load_json_file(args.ref_json)
        ref_outputs = ref.get("outputs_8q") or {}
        if not ref_outputs:
            raise RuntimeError("--ref-json has no outputs_8q")
        matches, total = 0, 0
        deltas = []
        for qid, cur in parsed_capture.items():
            ref_ans = ref_outputs.get(qid)
            if not isinstance(ref_ans, dict):
                continue
            total += 1
            if cur.get("argmax") == ref_ans.get("argmax"):
                matches += 1
            cur_probs = dict(_prob_vector(cur))
            ref_probs = dict(_prob_vector(ref_ans))
            common = [k for k in cur_probs if k in ref_probs]
            if not common and len(cur_probs) == len(ref_probs):
                common = None
                for (_, a), (_, b) in zip(_prob_vector(cur), _prob_vector(ref_ans)):
                    deltas.append(abs(a - b))
            else:
                for k in common:
                    deltas.append(abs(cur_probs[k] - ref_probs[k]))
        if total == 0:
            raise RuntimeError("--ref-json outputs_8q does not match any question id")
        metrics["argmax_match_rate"] = round(matches / total, 4)
        metrics["argmax_matches"] = matches
        metrics["argmax_total"] = total
        metrics["median_prob_delta"] = round(statistics.median(deltas), 6) if deltas else None
        if deltas:
            metrics["max_prob_delta"] = round(max(deltas), 6)


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------


def build_arg_parser():
    ap = argparse.ArgumentParser(
        description="Benchmark and parity-check Jina AI model servers over HTTP.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    ap.add_argument("--family", choices=["embedding", "reranker", "ocr", "decision"], default="embedding",
                    help="model family to benchmark")
    ap.add_argument("--model", default=None,
                    help="model name recorded in results (default: family's Jina model)")
    ap.add_argument("--request-model", default=None,
                    help="model field sent in request payloads (default: --model)")
    ap.add_argument("--tier", default=None, help="hardware tier label, e.g. l4, g4-quarter")
    ap.add_argument("--tag", default=None, help="result tag; output goes to results/jina/<tag>.json")
    ap.add_argument("--variant", default=None, help="model variant label, e.g. nvfp4, bf16")
    ap.add_argument("--engine", default=None, help="serving engine label")
    ap.add_argument("--dtype", default=None, help="weight/activation dtype label")
    ap.add_argument("--optimization", default=None, help="optimization label, e.g. fastmtp-k3, compile")
    ap.add_argument("--base-url", default=None,
                    help="server base URL (default: http://127.0.0.1:<port>)")
    ap.add_argument("--port", type=int, default=8080, help="server port when --base-url is unset")
    ap.add_argument("--timeout", type=float, default=600.0, help="per-request HTTP timeout in seconds")
    ap.add_argument("--ready-timeout", type=float, default=900.0,
                    help="seconds to wait for GET /health before starting")
    ap.add_argument("--duration", type=float, default=30.0,
                    help="steady-state seconds for bulk embedding and decision 8-question load")
    ap.add_argument("--concurrency", type=int, default=None,
                    help="OCR concurrency (default 16) or decision concurrency (default 8)")
    ap.add_argument("--rerank-concurrency", type=int, default=1,
                    help="concurrent requests for reranker steady-state phases")
    ap.add_argument("--ref-json", default=None,
                    help="previous result JSON to compare parity against")
    ap.add_argument("--skip-mm", action="store_true", help="skip multimodal embedding smoke test")
    ap.add_argument("--text-prefix", default="",
                    help="prefix prepended to embedding text inputs; omits the task field "
                         "(for raw llama-server /v1/embeddings, e.g. 'Document: ')")
    ap.add_argument("--llama-mm", action="store_true",
                    help="test multimodal image embeddings via llama-server /embeddings content API")
    ap.add_argument("--stress-29k", action="store_true",
                    help="run 16-document ~29K-token reranker stress test")
    ap.add_argument("--skip-1q", action="store_true",
                    help="skip single-question-per-request decision load test")
    ap.add_argument("--pages-dir", default=None,
                    help="directory of pre-rendered 1288px PNG OCR pages")
    ap.add_argument("--prepare-ocr-pages", metavar="DIR", default=None,
                    help="download and render the 64-page olmOCR-bench slice into DIR, then exit")
    ap.add_argument("--out", default=None,
                    help="explicit result JSON path (default: results/jina/<tag>.json)")
    ap.add_argument("--dry-run", action="store_true",
                    help="use deterministic in-memory mock server (no network, short iterations)")
    return ap


def main(argv=None):
    args = build_arg_parser().parse_args(argv)

    if args.prepare_ocr_pages:
        try:
            manifest = prepare_ocr_pages(args.prepare_ocr_pages)
        except Exception as e:
            print(f"[bench_jina] prepare failed: {e}", file=sys.stderr)
            return 1
        print(json.dumps({
            "pages_dir": args.prepare_ocr_pages,
            "page_count": manifest["page_count"],
            "long_edge_px": manifest["long_edge_px"],
        }, indent=2))
        return 0

    family = args.family
    model = args.model or DEFAULT_MODELS[family]
    request_model = args.request_model or model
    base_url = args.base_url.rstrip("/") if args.base_url else f"http://127.0.0.1:{args.port}"
    tag = args.tag
    if not tag:
        tag = f"dry-run-{family}" if args.dry_run else f"{args.tier or 'local'}-{family}"
    out_path = args.out or os.path.join(DEFAULT_RESULTS_DIR, f"{tag}.json")

    started = utcnow()
    result = {
        "tag": tag,
        "family": family,
        "model": model,
        "request_model": request_model,
        "tier": args.tier,
        "variant": args.variant,
        "engine": args.engine,
        "dtype": args.dtype,
        "optimization": args.optimization,
        "timestamp": started,
        "started": started,
        "finished": None,
        "base_url": base_url,
        "dry_run": bool(args.dry_run),
        "status": "running",
        "error": None,
        "hardware": collect_hardware_static(),
        "server": None,
    }

    sampler = VramSampler()
    client = MockClient(request_model) if args.dry_run else HttpClient(base_url, timeout=args.timeout)
    metrics = result
    t_start = time.monotonic()
    try:
        if args.dry_run:
            health = client.get_json("/health")
        else:
            health = wait_ready(client, timeout=args.ready_timeout)
        result["server"] = health
        sampler.start()

        if family == "embedding":
            run_embedding(client, args, metrics, args.dry_run)
        elif family == "reranker":
            run_reranker(client, args, metrics, args.dry_run)
        elif family == "ocr":
            run_ocr(client, args, metrics, args.dry_run)
        elif family == "decision":
            run_decision(client, args, metrics, args.dry_run)
        else:
            raise ValueError(f"unknown family {family}")
        result["status"] = "ok"
    except Exception as e:
        result["status"] = "error"
        result["error"] = f"{type(e).__name__}: {str(e)[:1000]}"
        print(f"[bench_jina] {family} failed: {result['error']}", file=sys.stderr)
    finally:
        sampler.stop()
        apply_peak_vram(result["hardware"], sampler.peak_mib)
        result["bench_seconds"] = round(time.monotonic() - t_start, 3)
        result["finished"] = utcnow()
        write_json_atomic(out_path, result)

    summary_keys = [
        "status", "error", "tok_per_s_bulk", "docs_per_s_bulk", "pairs_per_s_50t",
        "pages_per_s", "out_tok_per_s", "questions_per_s", "p50_3q_ms", "p50_255opt_ms",
    ]
    summary = {k: result.get(k) for k in summary_keys if result.get(k) is not None}
    print(f"[bench_jina] {tag}: {json.dumps(summary)} -> {out_path}")
    return 0 if result["status"] == "ok" else 1


if __name__ == "__main__":
    sys.exit(main())
