#!/bin/bash
# Cloud Run entrypoint: one llama-server, configured entirely by env vars.
# Weights are mounted read-only at /weights (Cloud Storage volume).
set -u
PORT="${PORT:-8080}"
MODEL="${MODEL:?MODEL env var required, e.g. /weights/flashnext/UD-IQ1_S/...gguf}"

ARGS=(-m "$MODEL" -ngl 99 --host 0.0.0.0 --port "$PORT" --jinja)

[ -n "${MMPROJ:-}" ] && ARGS+=(--mmproj "$MMPROJ")
[ -n "${DRAFT:-}" ] && ARGS+=(-md "$DRAFT")
[ -n "${SPEC_TYPE:-}" ] && ARGS+=(--spec-type "$SPEC_TYPE")
[ -n "${SPEC_N:-}" ] && ARGS+=(--spec-draft-n-max "$SPEC_N")
[ -n "${KV:-}" ] && ARGS+=(-fa on --cache-type-k "$KV" --cache-type-v "$KV")
[ -n "${UB:-}" ] && ARGS+=(-ub "$UB")
[ -n "${BATCH:-}" ] && ARGS+=(-b "$BATCH")
[ -n "${PARALLEL:-}" ] && ARGS+=(--parallel "$PARALLEL")
[ -n "${NCMOE:-}" ] && ARGS+=(--n-cpu-moe "$NCMOE")
[ -n "${NOMAP:-}" ] && ARGS+=(--load-mode none)
[ -n "${LAZY:-}" ] && ARGS+=(--lazy-mode "$LAZY")
if [ -n "${CTX:-}" ] && [ "${CTX}" != "auto" ]; then
  ARGS+=(-c "$CTX")
else
  ARGS+=(--fit-target "${FIT_TARGET:-768}")
fi
[ -n "${EXTRA:-}" ] && ARGS+=($EXTRA)

echo "[entrypoint] $(date -u +%H:%M:%S) llama-server ${ARGS[*]}"
exec /llama/llama-server "${ARGS[@]}"
