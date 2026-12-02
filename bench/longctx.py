#!/usr/bin/env python3
"""Decode rate at depth: fill the context, then measure.

Decode measured on a 100-token prompt says nothing about a request that arrives
with 120k of context already in the cache. This builds the long prompt, prefills
it, and then decodes 512 tokens on top of it, reporting llama.cpp's own timings.

  longctx.py --base-url URL --tokens 120000 --tag half-qwen-120k
"""
import argparse
import json
import statistics
import time
import urllib.request

FILLER = ("The dataroom holds the source text, not a summary of it. A retrieval index is rebuilt "
          "when the corpus changes, and the rebuild is incremental. ")


def post(base, path, payload, timeout=3600):
    req = urllib.request.Request(base + path, data=json.dumps(payload).encode(),
                                 headers={"Content-Type": "application/json"})
    t = time.time()
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode()), time.time() - t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--base-url", required=True)
    ap.add_argument("--tokens", type=int, default=120000)
    ap.add_argument("--out", required=True)
    ap.add_argument("--reps", type=int, default=2)
    a = ap.parse_args()
    base = a.base_url.rstrip("/")

    prompt = FILLER * (a.tokens // 25)
    result = {"base_url": base, "requested_tokens": a.tokens, "runs": []}
    for _ in range(a.reps):
        r, wall = post(base, "/completion", {
            "prompt": prompt, "n_predict": 512, "temperature": 0.0, "top_k": 1, "top_p": 1.0,
            "cache_prompt": False, "ignore_eos": True, "stream": False,
        })
        t = r.get("timings", {})
        result["runs"].append({
            "prompt_n": t.get("prompt_n"),
            "prefill_tps": t.get("prompt_per_second"),
            "decode_tps": t.get("predicted_per_second"),
            "predicted_n": t.get("predicted_n"),
            "draft_n": t.get("draft_n"),
            "accept": round(t["draft_n_accepted"] / t["draft_n"], 3) if t.get("draft_n") else None,
            "wall_seconds": round(wall, 1),
        })
    ok = [r for r in result["runs"] if r.get("decode_tps")]
    if ok:
        result["depth"] = ok[0]["prompt_n"]
        result["prefill_tps"] = round(statistics.median([r["prefill_tps"] for r in ok]), 1)
        result["decode_tps"] = round(statistics.median([r["decode_tps"] for r in ok]), 1)
    json.dump(result, open(a.out, "w"), indent=2)
    print(f"[longctx] depth={result.get('depth')} prefill={result.get('prefill_tps')} decode={result.get('decode_tps')}")


if __name__ == "__main__":
    main()
