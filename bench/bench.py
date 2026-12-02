#!/usr/bin/env python3
"""Benchmark one llama.cpp serving configuration on the box it runs on.

Loads a GGUF with llama-server, then measures the three things a low-budget
deployment is judged by: prefill tok/s, decode tok/s with thinking on and off,
and the largest context the card will actually load.

Every number comes from llama.cpp's own timings block in the HTTP response, so
the figures are per-request and exclude client overhead.

  bench.py --model /opt/models/x.gguf --tag l4-inkling-q4 --out /opt/results/x.json
"""
import argparse
import json
import os
import re
import shutil
import signal
import statistics
import subprocess
import sys
import time
import urllib.error
import urllib.request

PROSE = """Explain, for an engineer who has never run a model locally, why a 27B model at 4-bit decodes at 40 tokens per second on a 24 GB card and at 200 on a 96 GB card. Cover the memory bandwidth argument, the role of the batch size during prefill, and what speculative decoding changes. Be concrete about the arithmetic, and use the numbers for both cards where you can."""

CODE = """Write a Python module that implements a bounded worker pool: submit(fn, *args) returns a future, at most N tasks run concurrently, results come back in submission order, and shutdown waits for in-flight work. Include the type hints, a docstring per public method, and a short example. No external dependencies."""

MATH = """A shop sells two products. Product A costs 12 dollars and has a 35 percent margin, product B costs 30 dollars and has a 20 percent margin. Fixed costs are 4,800 dollars per month. Last month the shop sold 900 units in total and made 1,260 dollars of profit. How many of each did it sell? Show the equations, solve them exactly, and check the answer."""

PREFILL_FILLER = """The dataroom holds the source text, not a summary of it. A retrieval index is rebuilt when the corpus changes, and the rebuild is incremental: only documents whose content hash moved are re-embedded. Query latency is dominated by the reranker, not by the embedding model, once the index is warm. """


def sh(cmd, timeout=600, check=False):
    p = subprocess.run(cmd, shell=isinstance(cmd, str), capture_output=True, text=True, timeout=timeout)
    if check and p.returncode != 0:
        raise RuntimeError(f"command failed: {cmd}\n{p.stderr[-2000:]}")
    return p


def post(url, payload, timeout=1800):
    data = json.dumps(payload).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode())


def get(url, timeout=30):
    with urllib.request.urlopen(url, timeout=timeout) as r:
        return json.loads(r.read().decode())


def vram_mib():
    try:
        p = sh(["nvidia-smi", "--query-gpu=memory.used,memory.total", "--format=csv,noheader,nounits"])
    except FileNotFoundError:
        return None
    if p.returncode != 0:
        return None
    out = []
    for line in p.stdout.strip().splitlines():
        used, total = [int(x) for x in line.split(",")]
        out.append({"used_mib": used, "total_mib": total})
    return out


def gpu_info():
    try:
        p = sh(["nvidia-smi", "--query-gpu=name,memory.total,driver_version,clocks.max.memory", "--format=csv,noheader"])
    except FileNotFoundError:
        return []
    return p.stdout.strip().splitlines() if p.returncode == 0 else []


def start_server(binary, args, log_path, port, ready_timeout=1800):
    log = open(log_path, "w")
    cmd = [binary, "--host", "127.0.0.1", "--port", str(port), "--no-warmup"] + args
    t0 = time.time()
    proc = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
    while time.time() - t0 < ready_timeout:
        if proc.poll() is not None:
            return proc, None, time.time() - t0
        try:
            get(f"http://127.0.0.1:{port}/health", timeout=3)
            return proc, time.time() - t0, None
        except Exception:
            time.sleep(2)
    return proc, None, time.time() - t0


def stop_server(proc):
    if proc and proc.poll() is None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGTERM)
            proc.wait(timeout=60)
        except Exception:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except Exception:
                pass
    time.sleep(3)


def parse_log(path):
    """Everything the startup log says about memory and context."""
    info = {}
    try:
        text = open(path, errors="replace").read()
    except FileNotFoundError:
        return info
    for pat, key in [
        (r"n_ctx\s*[:=]\s*(\d+)", "n_ctx"),
        (r"n_ctx_per_seq\s*[:=]\s*(\d+)", "n_ctx_per_seq"),
        (r"n_batch\s*[:=]\s*(\d+)", "n_batch"),
        (r"n_ubatch\s*[:=]\s*(\d+)", "n_ubatch"),
        (r"n_parallel\s*[:=]\s*(\d+)", "n_parallel"),
        (r"KV self size\s*=\s*([\d.]+)\s*MiB", "kv_self_mib"),
        (r"KV buffer size\s*=\s*([\d.]+)\s*MiB", "kv_buffer_mib"),
        (r"compute buffer size\s*=\s*([\d.]+)\s*MiB", "compute_buffer_mib"),
        (r"CUDA0 model buffer size\s*=\s*([\d.]+)\s*MiB", "model_buffer_mib"),
        (r"load time\s*=\s*([\d.]+)\s*ms", "load_ms"),
        (r"n_ctx_train\s*[:=]\s*(\d+)", "n_ctx_train"),
        (r"fit_target[^\d]*(\d+)", "fit_target"),
    ]:
        m = re.findall(pat, text)
        if m:
            v = m[-1]
            info[key] = float(v) if "." in str(v) else int(v)
    m = re.findall(r"n_ctx\s+(\d+), n_batch", text)
    if m:
        info.setdefault("n_ctx", int(m[-1]))
    # largest context the fitter considered, when it prints a table
    fits = re.findall(r"fit.*?(\d{4,7})\s*tokens", text)
    if fits:
        info["fit_candidates"] = [int(x) for x in fits]
    if "error" in text.lower() or "failed" in text.lower():
        info["log_errors"] = [l for l in text.splitlines() if re.search(r"error|failed|out of memory", l, re.I)][:10]
    return info


def completion(base, prompt, n_predict, temp=0.0):
    return post(f"{base}/completion", {
        "prompt": prompt, "n_predict": n_predict, "temperature": temp,
        "top_k": 1, "top_p": 1.0, "cache_prompt": False, "ignore_eos": True,
        "stream": False,
    })


def chat(base, system, user, max_tokens, thinking, on_kw, off_kw):
    kw = on_kw if thinking else off_kw
    return post(f"{base}/v1/chat/completions", {
        "messages": ([{"role": "system", "content": system}] if system else []) + [{"role": "user", "content": user}],
        "max_tokens": max_tokens, "temperature": 0.0, "top_p": 1.0, "top_k": 1,
        "cache_prompt": False, "stream": False,
        "chat_template_kwargs": kw,
    })


def prefill_prompt(target_tokens):
    # ~40 tokens per repetition; llama.cpp reports the exact count.
    return PREFILL_FILLER * max(1, target_tokens // 40)


def measure_prefill(base, target, reps=3):
    prompt = prefill_prompt(target)
    runs = []
    for _ in range(reps):
        try:
            r = completion(base, prompt, 1)
        except Exception as e:
            return {"target": target, "error": str(e)[:300]}
        t = r.get("timings", {})
        runs.append({"prompt_n": t.get("prompt_n"), "prefill_tps": t.get("prompt_per_second")})
    ok = [x for x in runs if x.get("prefill_tps")]
    if not ok:
        return {"target": target, "runs": runs}
    return {
        "target": target,
        "prompt_n": ok[0]["prompt_n"],
        "prefill_tps": round(statistics.median([x["prefill_tps"] for x in ok]), 1),
        "spread": round(max(x["prefill_tps"] for x in ok) - min(x["prefill_tps"] for x in ok), 1),
        "runs": len(ok),
    }


def measure_decode(base, thinking, on_kw, off_kw, max_tokens=512, reps=2):
    out = {"thinking": bool(thinking), "chat_template_kwargs": on_kw if thinking else off_kw, "prompts": {}}
    for name, prompt in [("prose", PROSE), ("code", CODE), ("math", MATH)]:
        runs = []
        for _ in range(reps):
            try:
                r = chat(base, None, prompt, max_tokens, thinking, on_kw, off_kw)
            except Exception as e:
                runs.append({"error": str(e)[:300]})
                continue
            t = r.get("timings", {})
            if not t:
                runs.append({"error": "no timings", "usage": r.get("usage")})
                continue
            draft_n = t.get("draft_n")
            runs.append({
                "decode_tps": t.get("predicted_per_second"),
                "prefill_tps": t.get("prompt_per_second"),
                "prompt_n": t.get("prompt_n"),
                "predicted_n": t.get("predicted_n"),
                "draft_n": draft_n,
                "draft_accepted": t.get("draft_n_accepted"),
                "accept": round(t["draft_n_accepted"] / draft_n, 3) if draft_n and t.get("draft_n_accepted") is not None else None,
            })
        ok = [x for x in runs if x.get("decode_tps")]
        if ok:
            out["prompts"][name] = {
                "decode_tps": round(statistics.median([x["decode_tps"] for x in ok]), 1),
                "spread": round(max(x["decode_tps"] for x in ok) - min(x["decode_tps"] for x in ok), 1),
                "predicted_n": ok[0]["predicted_n"],
                "draft_n": ok[0]["draft_n"],
                "accept": ok[0]["accept"],
                "prefill_tps": round(ok[0]["prefill_tps"], 1) if ok[0].get("prefill_tps") else None,
                "runs": len(ok),
            }
        else:
            out["prompts"][name] = {"error": runs[:1]}
    vals = [v["decode_tps"] for v in out["prompts"].values() if isinstance(v, dict) and v.get("decode_tps")]
    if vals:
        out["decode_tps_median"] = round(statistics.median(vals), 1)
        out["decode_tps_min"] = round(min(vals), 1)
        out["decode_tps_max"] = round(max(vals), 1)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--binary", default="/opt/llama/llama-server")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", required=True)
    ap.add_argument("--mmproj")
    ap.add_argument("--draft")
    ap.add_argument("--ctx", default="auto", help="auto (fit-target) or a number")
    ap.add_argument("--fit-target", default="768")
    ap.add_argument("--ub", default="256")
    ap.add_argument("--batch", default="2048")
    ap.add_argument("--ngl", default="99")
    ap.add_argument("--parallel", default="1")
    ap.add_argument("--kv", default=None, help="flash-attn KV cache type, e.g. q8_0")
    ap.add_argument("--spec-type", default=None)
    ap.add_argument("--spec-n-max", default=None)
    ap.add_argument("--extra", default="", help="raw llama-server flags")
    ap.add_argument("--port", default="8080")
    ap.add_argument("--base-url", default=None, help="bench an already-running server instead of starting one")
    ap.add_argument("--prefill-targets", default="4000,32000")
    ap.add_argument("--prefill-reps", type=int, default=3)
    ap.add_argument("--decode-reps", type=int, default=2)
    ap.add_argument("--skip-decode", action="store_true")
    ap.add_argument("--load-only", action="store_true", help="start, record ctx and VRAM, stop")
    ap.add_argument("--think-on", default='{"enable_thinking": true}')
    ap.add_argument("--think-off", default='{"enable_thinking": false}')
    ap.add_argument("--notes", default="")
    a = ap.parse_args()

    args = ["-m", a.model, "-ngl", a.ngl,
            "-ub", a.ub, "-b", a.batch, "--parallel", a.parallel, "--jinja"]
    if a.ctx != "auto":
        args += ["-c", str(a.ctx)]
    else:
        args += ["--fit-target", a.fit_target]
    if a.mmproj:
        args += ["--mmproj", a.mmproj]
    if a.draft:
        args += ["-md", a.draft]
    if a.spec_type:
        args += ["--spec-type", a.spec_type]
    if a.spec_n_max:
        args += ["--spec-draft-n-max", a.spec_n_max]
    if a.kv:
        args += ["-fa", "on", "--cache-type-k", a.kv, "--cache-type-v", a.kv]
    if a.extra:
        args += a.extra.split()

    os.makedirs(os.path.dirname(a.out) or ".", exist_ok=True)
    log_path = a.out.replace(".json", ".log")
    result = {
        "tag": a.tag, "started": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "model": a.model, "model_gib": round(os.path.getsize(a.model) / 2**30, 2) if os.path.exists(a.model) else None,
        "draft": a.draft, "spec_type": a.spec_type, "spec_n_max": a.spec_n_max,
        "ctx_arg": a.ctx, "fit_target": a.fit_target if a.ctx == "auto" else None,
        "ub": a.ub, "batch": a.batch, "kv": a.kv, "ngl": a.ngl, "extra": a.extra,
        "gpus": gpu_info(), "vram_idle": vram_mib(), "notes": a.notes,
        "server_args": " ".join(args),
    }
    print(f"[bench] starting {a.tag}", flush=True)
    if a.base_url:
        base = a.base_url.rstrip("/")
        proc, ready, fail = None, 0.0, None
        t0 = time.time()
        while time.time() - t0 < 2400:
            try:
                get(f"{base}/health", timeout=10)
                break
            except Exception:
                time.sleep(5)
        else:
            fail = time.time() - t0
        ready = time.time() - t0
    else:
        proc, ready, fail = start_server(a.binary, args, log_path, a.port)
        base = f"http://127.0.0.1:{a.port}"
    if fail is not None:
        result["status"] = "load_failed"
        result["load_seconds"] = round(fail, 1)
        result["log"] = parse_log(log_path)
        stop_server(proc)
        json.dump(result, open(a.out, "w"), indent=2)
        print(f"[bench] load failed after {fail:.0f}s", flush=True)
        return 1
    result["status"] = "loaded"
    result["load_seconds"] = round(ready, 1)
    result["vram_loaded"] = vram_mib()
    result["log"] = parse_log(log_path)
    try:
        props = get(f"{base}/props")
        result["served_ctx"] = props.get("default_generation_settings", {}).get("n_ctx") or props.get("n_ctx")
    except Exception:
        pass
    if not result.get("served_ctx"):
        result["served_ctx"] = result["log"].get("n_ctx")

    served = result.get("served_ctx") or 8192
    if a.load_only:
        result["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        stop_server(proc)
        json.dump(result, open(a.out, "w"), indent=2)
        print(f"[bench] {a.tag}: LOADED ctx={result.get('served_ctx')} vram={result['vram_loaded']}", flush=True)
        return 0
    result["prefill"] = []
    # one short request first: on a page-cache-cold server (Cloud Run + GCS FUSE)
    # the first request after load is one to two orders of magnitude slower.
    try:
        completion(base, "warm up", 16)
        chat(base, None, "Say hi.", 16, False, json.loads(a.think_on), json.loads(a.think_off))
    except Exception as e:
        result["warmup_error"] = str(e)[:200]
    for target in [int(x) for x in a.prefill_targets.split(",") if x]:
        if target >= served * 0.9:
            target = int(served * 0.75)
        result["prefill"].append(measure_prefill(base, target, reps=a.prefill_reps))
    if not a.skip_decode:
        result["thinking_on"] = measure_decode(base, True, json.loads(a.think_on), json.loads(a.think_off), reps=a.decode_reps)
        result["thinking_off"] = measure_decode(base, False, json.loads(a.think_on), json.loads(a.think_off), reps=a.decode_reps)
    result["vram_end"] = vram_mib()
    result["finished"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    stop_server(proc)
    json.dump(result, open(a.out, "w"), indent=2)
    d_on = result.get("thinking_on", {}).get("decode_tps_median")
    d_off = result.get("thinking_off", {}).get("decode_tps_median")
    pf = [p.get("prefill_tps") for p in result["prefill"] if p.get("prefill_tps")]
    print(f"[bench] {a.tag}: ctx={result.get('served_ctx')} prefill={pf} decode_on={d_on} decode_off={d_off}", flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
