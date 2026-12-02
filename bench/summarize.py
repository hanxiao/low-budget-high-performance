#!/usr/bin/env python3
"""Turn the result JSONs into the tables the README carries."""
import glob
import json
import sys


def row(d):
    pf = {p.get("target"): p.get("prefill_tps") for p in d.get("prefill", []) if p.get("prefill_tps")}
    on = d.get("thinking_on", {})
    off = d.get("thinking_off", {})
    prose_on = (on.get("prompts", {}).get("prose") or {}).get("decode_tps")
    acc = (on.get("prompts", {}).get("prose") or {}).get("accept")
    return {
        "tag": d.get("tag"),
        "status": d.get("status"),
        "ctx": d.get("served_ctx"),
        "kv": d.get("kv"),
        "spec": f"{d.get('spec_type') or '-'}/{d.get('spec_n_max') or '-'}",
        "prefill_short": sorted(pf.values())[0] if pf else None,
        "prefill_long": sorted(pf.values())[-1] if pf else None,
        "decode_on": on.get("decode_tps_median"),
        "decode_off": off.get("decode_tps_median"),
        "prose_on": prose_on,
        "accept": acc,
        "load_s": d.get("load_seconds"),
    }


def main():
    rows = []
    for path in sorted(glob.glob("results/*.json")):
        try:
            rows.append(row(json.load(open(path))))
        except Exception as e:
            print(f"skip {path}: {e}", file=sys.stderr)
    print("| config | ctx | prefill 6k | prefill 52k | decode on | decode off | accept | kv | spec | load s |")
    print("| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | ---: |")
    for r in rows:
        print(f"| {r['tag']} | {r['ctx']} | {r['prefill_short']} | {r['prefill_long']} | {r['decode_on']} | "
              f"{r['decode_off']} | {r['accept']} | {r['kv'] or 'f16'} | {r['spec']} | {r['load_s']} |")


if __name__ == "__main__":
    main()
