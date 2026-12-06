#!/bin/bash
# Deploy one llama.cpp configuration to Cloud Run on an RTX PRO 6000 and wait
# for it to serve. Everything the container needs arrives through env vars.
#
#   MODEL=... DRAFT=... SPEC_TYPE=draft-mtp SPEC_N=4 GPU=1 bash cloudrun/deploy.sh
#
# GPU=0.5 gives the MIG 2g.48gb half card (47.6 GB), GPU=1 the whole card.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

GPU="${GPU:-1}"
CPU="${CPU:-20}"
MEM="${MEM:-80Gi}"
ENVS="MODEL=${MODEL:?},SPEC_TYPE=${SPEC_TYPE:-none},UB=${UB:-256},BATCH=${BATCH:-2048},PARALLEL=${PARALLEL:-1}"
for v in MMPROJ DRAFT SPEC_N KV CTX FIT_TARGET NCMOE LAZY EXTRA NOMAP; do
  eval "val=\${$v:-}"
  [ -n "$val" ] && ENVS="$ENVS,$v=$val"
done

exec scripts/g beta run deploy "${SERVICE:-lbhp-bench}" \
  --launch-stage=BETA \
  --image=us-central1-docker.pkg.dev/jinaai-dev/lbhp/llama-b12966 \
  --region=us-central1 --gpu="$GPU" --gpu-type=nvidia-rtx-pro-6000 \
  --cpu="$CPU" --memory="$MEM" --no-cpu-throttling \
  --min-instances=1 --max-instances=1 --timeout=3600 --execution-environment=gen2 \
  --add-volume=name=weights,type=cloud-storage,bucket=jinaai-dev-lbhp-weights,readonly=true \
  --add-volume-mount=volume=weights,mount-path=/weights \
  --startup-probe=httpGet.path=/health,initialDelaySeconds=20,timeoutSeconds=239,periodSeconds=240,failureThreshold=10 \
  --set-env-vars="$ENVS"
