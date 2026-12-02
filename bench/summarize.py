#!/usr/bin/env python3
"""Summarize raw results/*.json into Markdown tables and validate catalog.json."""
import argparse
import glob
import json
import os
import sys


def row(d):
    pf = [p.get("prefill_tps") for p in d.get("prefill", []) if isinstance(p, dict) and p.get("prefill_tps")]
    on = d.get("thinking_on") or {}
    off = d.get("thinking_off") or {}
    prose_on = (on.get("prompts", {}).get("prose") or {}).get("decode_tps")
    acc = (on.get("prompts", {}).get("prose") or {}).get("accept")
    return {
        "tag": d.get("tag"),
        "status": d.get("status"),
        "ctx": d.get("served_ctx"),
        "kv": d.get("kv"),
        "spec": f"{d.get('spec_type') or '-'}/{d.get('spec_n_max') or '-'}",
        "prefill_short": pf[0] if pf else None,
        "prefill_long": pf[-1] if len(pf) > 1 else (pf[0] if pf else None),
        "decode_on": on.get("decode_tps_median"),
        "decode_off": off.get("decode_tps_median"),
        "prose_on": prose_on,
        "accept": acc,
        "load_s": d.get("load_seconds"),
    }


def validate_catalog(path="catalog.json"):
    cat = json.load(open(path))
    errors = []
    for r in cat["recipes"]:
        rf = r["result_file"]
        if rf.startswith("external:"):
            continue
        if not os.path.exists(rf):
            errors.append(f"{r['id']}: missing {rf}")
            continue
        raw = json.load(open(rf))
        if raw.get("served_ctx") != r["ctx"]:
            errors.append(f"{r['id']}: ctx mismatch {r['ctx']} vs {raw.get('served_ctx')}")
        on = (raw.get("thinking_on") or {}).get("decode_tps_median")
        off = (raw.get("thinking_off") or {}).get("decode_tps_median")
        if on != r["decode_thinking_on_tps"] or off != r["decode_thinking_off_tps"]:
            errors.append(f"{r['id']}: decode mismatch {r['decode_thinking_on_tps']}/{r['decode_thinking_off_tps']} vs {on}/{off}")
    if errors:
        print("CATALOG VALIDATION FAILED:", file=sys.stderr)
        for e in errors:
            print("  -", e, file=sys.stderr)
        return 1
    print(f"OK: all {len(cat['recipes'])} recipes in {path} match raw results/*.json")
    return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--validate", action="store_true", help="verify catalog.json against results/*.json")
    ap.add_argument("--catalog", action="store_true", help="print sorted catalog table instead of raw results")
    a = ap.parse_args()

    if a.validate:
        return validate_catalog()

    if a.catalog:
        cat = json.load(open("catalog.json"))
        print("| Recipe ID | Machine | $/h (best) | Model | Quant | Speculation | Context | Prefill | Decode on / off | $/M out |")
        print("| --- | --- | ---: | --- | --- | --- | ---: | --- | --- | ---: |")
        for r in sorted(cat["recipes"], key=lambda x: x["usd_per_m_out_best"]):
            pf = f"{r['prefill_short_tps']:.0f} / {r['prefill_long_tps']:.0f}" if r["prefill_long_tps"] else (f"{r['prefill_short_tps']:.0f}" if r["prefill_short_tps"] else "-")
            print(f"| `{r['id']}` | {r['machine_key']} | {r['usd_hr_best']:.2f} | {r['model']} | {r['quant']} | {r['speculation']} | {r['ctx']:,} | {pf} | {r['decode_thinking_on_tps']} / {r['decode_thinking_off_tps']} | ${r['usd_per_m_out_best']:.2f} |")
        return 0

    rows = []
    for path in sorted(glob.glob("results/*.json")):
        try:
            rows.append(row(json.load(open(path))))
        except Exception as e:
            print(f"skip {path}: {e}", file=sys.stderr)
    print("| config | ctx | prefill short | prefill long | decode on | decode off | accept | kv | spec | load s |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |")
    for r in rows:
        print(f"| {r['tag']} | {r['ctx']} | {r['prefill_short']} | {r['prefill_long']} | {r['decode_on']} | "
              f"{r['decode_off']} | {r['accept']} | {r['kv'] or 'f16'} | {r['spec']} | {r['load_s']} |")
    return 0


if __name__ == "__main__":
    sys.exit(main())
