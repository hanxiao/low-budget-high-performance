#!/bin/bash
# Scan every Hugging Face repository referenced by recipes/*.md for bytes
# appended after the last GGUF tensor and for poisoned chat templates.
# Uses HTTP Range requests to read only GGUF headers, file tails, and template
# metadata; model weights are never downloaded.
#
#   pip install gguf-radar==0.2.8
#   scripts/scan-gguf.sh
#   scripts/scan-gguf.sh --workers 16 --json gguf-radar-report.json
#
# Set HF_TOKEN for gated or private repositories and higher rate limits.
# Exit codes: 0 no findings, 2 SUSPICIOUS/MALICIOUS, 1 unreadable target.
set -euo pipefail
cd "$(dirname "$0")/.." || exit 1

if ! command -v gguf-radar >/dev/null 2>&1; then
  echo "gguf-radar not found: pip install gguf-radar==0.2.8" >&2
  exit 1
fi

TARGETS=$(mktemp "${TMPDIR:-/tmp}/lbhp-gguf-targets.XXXXXX")
trap 'rm -f "$TARGETS"' EXIT

python3 - "$TARGETS" <<'PY'
import glob
import re
import sys

repos = []
seen = set()
for path in sorted(glob.glob("recipes/*.md")) + ["README.md"]:
    text = open(path, encoding="utf-8").read().replace("\\\n", " ")
    for match in re.finditer(r"MODELS=\$?'((?:[^'\\]|\\.)*)'", text, re.S):
        value = match.group(1).replace("\\n", "\n")
        for line in value.splitlines():
            repo = line.split("|", 1)[0].strip()
            if "/" in repo and repo not in seen:
                seen.add(repo)
                repos.append(repo)

with open(sys.argv[1], "w", encoding="utf-8") as out:
    for repo in repos:
        out.write(repo + "\n")
print(f"Scanning {len(repos)} Hugging Face repositories referenced by recipes", file=sys.stderr)
PY

gguf-radar scan --list "$TARGETS" --accept-incomplete "$@"
