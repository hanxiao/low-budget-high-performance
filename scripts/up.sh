#!/bin/bash
# Bring up one box, trying zones until a GPU is actually in stock.
#   NAME=lbhp-a100 MACHINE=a2-highgpu-1g MODELS=$'repo|inc|dir\n...' bash scripts/up.sh zone1 zone2 ...
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1
ZONES=("$@")
for z in "${ZONES[@]}"; do
  echo "== try $z $(date -u +%H:%M:%S)"
  if NAME="$NAME" MACHINE="$MACHINE" ZONE="$z" DISK="${DISK:-250GB}" MODELS="$MODELS" bash scripts/provision.sh; then
    echo "== up in $z"
    exit 0
  fi
  scripts/g compute instances delete "$NAME" --zone="$z" --quiet >/dev/null 2>&1
  sleep 20
done
echo "== no zone had capacity"
exit 1
