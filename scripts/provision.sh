#!/usr/bin/env bash
# Provision one benchmark box: CUDA image, ECC off, llama.cpp prebuilt, weights.
# The box does nothing else; bench.py is driven over SSH once /opt/ready exists.
#
#   NAME=lbhp-l4 MACHINE=g2-standard-8 ZONE=us-central1-a \
#   MODELS='unsloth/Inkling-2-Mini-GGUF|*UD-Q4_K_XL.gguf *dspark-Q8_0.gguf|inkling' \
#   bash scripts/provision.sh
#
# MODELS entries are repo|include-patterns|local-dir, space separated.
set -euo pipefail

NAME="${NAME:?instance name}"
MACHINE="${MACHINE:-g2-standard-8}"
ZONE="${ZONE:?zone}"
MODELS="${MODELS:-}"
DISK="${DISK:-200GB}"
ENGINE_URL="${ENGINE_URL:-https://github.com/unslothai/llama.cpp/releases/download/b12966-mix-e49c75f/app-b12966-mix-e49c75f-linux-x64-cuda12-portable.tar.gz}"
GCLOUD="scripts/g"
IMG_FAMILY="${IMG_FAMILY:-common-cu129-ubuntu-2204-nvidia-580}"

STARTUP="$(mktemp)"
cat > "$STARTUP" <<SH
#!/bin/bash
exec >>/var/log/lbhp-startup.log 2>&1
echo "[startup] boot \$(date -u +%H:%M:%S) on \$(hostname)"
if nvidia-smi --query-gpu=ecc.mode.current --format=csv,noheader 2>/dev/null | grep -qi Enabled; then
  echo "[startup] ECC on: disabling and rebooting"
  nvidia-smi -e 0 || true
  reboot
  exit 0
fi
export DEBIAN_FRONTEND=noninteractive
echo "[startup] phase 2 \$(date -u +%H:%M:%S)"
mkdir -p /opt/models /opt/results /opt/llama
chown -R hanxiao:hanxiao /opt/models /opt/results /opt/llama

( apt-get update -qq && apt-get install -y -qq python3-pip curl jq bc >/dev/null ) &
APT=\$!
( curl -sL "$ENGINE_URL" -o /opt/llama.tar.gz && tar -xzf /opt/llama.tar.gz -C /opt/llama --strip-components=1 && rm /opt/llama.tar.gz ) &
ENG=\$!
wait \$APT
pip3 install -q -U "huggingface_hub[hf_transfer]" 2>&1 | tail -2
export HF_HUB_ENABLE_HF_TRANSFER=1

download() {
  local spec="\$1" repo includes dir
  repo="\$(echo "\$spec" | cut -d'|' -f1)"
  includes="\$(echo "\$spec" | cut -d'|' -f2)"
  dir="\$(echo "\$spec" | cut -d'|' -f3)"
  local args=()
  for p in \$includes; do args+=(--include "\$p"); done
  echo "[startup] hf download \$repo -> /opt/models/\$dir \$(date -u +%H:%M:%S)"
  hf download "\$repo" "\${args[@]}" --local-dir "/opt/models/\$dir" 2>&1 | tail -3
}
cat > /opt/models.txt <<'SPECS'
$MODELS
SPECS
while IFS= read -r spec; do
  [ -n "\$spec" ] && download "\$spec" &
done < /opt/models.txt
wait \$ENG
wait
chmod +x /opt/llama/llama-server /opt/llama/llama-cli 2>/dev/null || true
/opt/llama/llama-server --version 2>&1 | head -3
echo "[startup] ready \$(date -u +%H:%M:%S)"
touch /opt/ready
SH

echo "▶ creating $NAME ($MACHINE, $ZONE, ${PROVISIONING:-STANDARD})"
PROV_ARGS=()
case "${PROVISIONING:-STANDARD}" in
  SPOT) PROV_ARGS=(--provisioning-model=SPOT --instance-termination-action=STOP) ;;
  FLEX_START) PROV_ARGS=(--provisioning-model=FLEX_START --max-run-duration="${MAX_RUN:-4h}" --instance-termination-action=DELETE) ;;
esac
$GCLOUD compute instances create "$NAME" \
  --zone="$ZONE" --machine-type="$MACHINE" \
  "${PROV_ARGS[@]+\"${PROV_ARGS[@]}\"}" \
  --image-family="$IMG_FAMILY" --image-project=deeplearning-platform-release \
  --boot-disk-size="$DISK" --boot-disk-type="${DISK_TYPE:-pd-balanced}" \
  --maintenance-policy=TERMINATE --restart-on-failure \
  --metadata=install-nvidia-driver=True \
  --metadata-from-file=startup-script="$STARTUP" \
  --tags=lbhp --format="value(name,networkInterfaces[0].accessConfigs[0].natIP)"

IP="$($GCLOUD compute instances describe "$NAME" --zone="$ZONE" --format='value(networkInterfaces[0].accessConfigs[0].natIP)')"
SSH="ssh -i $HOME/.ssh/google_compute_engine -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5 hanxiao@$IP"
echo "▶ ip $IP; waiting for /opt/ready"
for i in $(seq 1 240); do
  if $SSH 'test -f /opt/ready' 2>/dev/null; then
    echo "▶ ready after ~$((i*10))s"
    $GCLOUD compute instances describe "$NAME" --zone="$ZONE" --format='value(name)' >/dev/null
    echo "$NAME $IP"
    exit 0
  fi
  sleep 10
done
echo "✗ not ready; check: ssh hanxiao@$IP 'tail -50 /var/log/lbhp-startup.log'"
exit 1
