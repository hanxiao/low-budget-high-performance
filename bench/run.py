#!/usr/bin/env python3
"""Drive bench.py on a provisioned box over SSH and pull the result JSONs back.

  python3 bench/run.py --host 1.2.3.4 --configs bench/configs/l4.json [--only tag]
"""
import argparse
import json
import os
import subprocess
import sys

SSH_OPTS = ["-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null",
            "-o", "ConnectTimeout=10", "-o", "ServerAliveInterval=30"]


def ssh(host, cmd, timeout=3600):
    return subprocess.run(["ssh", "-i", os.path.expanduser("~/.ssh/google_compute_engine")] + SSH_OPTS +
                          [f"hanxiao@{host}", cmd], capture_output=True, text=True, timeout=timeout)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--host", required=True)
    ap.add_argument("--configs", required=True)
    ap.add_argument("--only", default=None)
    ap.add_argument("--outdir", default="results")
    a = ap.parse_args()

    configs = json.load(open(a.configs))
    if a.only:
        configs = [c for c in configs if c["tag"] == a.only]

    # ship the benchmark
    p = ssh(a.host, "mkdir -p ~/lbhp ~/lbhp/results", timeout=60)
    if p.returncode != 0:
        print(p.stderr, file=sys.stderr)
        return 1
    with open(os.path.join(os.path.dirname(__file__), "bench.py")) as f:
        src = f.read()
    p = subprocess.run(["ssh", "-i", os.path.expanduser("~/.ssh/google_compute_engine")] + SSH_OPTS +
                       [f"hanxiao@{a.host}", "cat > ~/lbhp/bench.py"],
                       input=src, text=True, capture_output=True, timeout=60)
    if p.returncode != 0:
        print(p.stderr, file=sys.stderr)
        return 1

    os.makedirs(a.outdir, exist_ok=True)
    for c in configs:
        tag = c.pop("tag")
        remote_out = f"~/lbhp/results/{tag}.json"
        flags = []
        for k, v in c.items():
            name = f'--{k.replace("_", "-")}'
            if v is True:
                flags.append(name)
            elif v is False or v is None:
                continue
            elif isinstance(v, str) and (" " in v or v.startswith("{")):
                flags.append(f'{name} {json.dumps(v)}')
            else:
                flags.append(f'{name} {v}')
        flags = " ".join(flags)
        cmd = f"cd ~/lbhp && python3 bench.py --tag {tag} --out {remote_out} {flags}"
        print(f"[run] {tag}", flush=True)
        p = ssh(a.host, cmd, timeout=5400)
        print(p.stdout[-3000:], flush=True)
        if p.returncode != 0:
            print(p.stderr[-2000:], file=sys.stderr)
        local = os.path.join(a.outdir, f"{tag}.json")
        subprocess.run(["scp", "-i", os.path.expanduser("~/.ssh/google_compute_engine")] + SSH_OPTS +
                       [f"hanxiao@{a.host}:lbhp/results/{tag}.json", local],
                       capture_output=True, timeout=120)
        subprocess.run(["scp", "-i", os.path.expanduser("~/.ssh/google_compute_engine")] + SSH_OPTS +
                       [f"hanxiao@{a.host}:lbhp/results/{tag}.log", local.replace(".json", ".log")],
                       capture_output=True, timeout=120)
    return 0


if __name__ == "__main__":
    sys.exit(main())
