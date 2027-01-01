#!/usr/bin/env bash
# Unified GCP GPU VM deployer for low-budget-high-performance.
# Handles every verified machine tier, driver quirk (including G4 fractional
# GRID vGPU + CUDA runtime), local NVMe RAID0 for 100GB+ models, ECC disable,
# zone capacity retries, and optional immediate llama-server startup.
#
# Examples:
#   # 1/4 RTX PRO 6000 (24 GB, $0.51/h Spot, $0.71/h Flex-Start) serving Gemma 4 26B-A4B QAT+MTP
#   NAME=gemma4-q TIER=g4-quarter PROV=SPOT \
#   MODELS='unsloth/gemma-4-26B-A4B-it-qat-GGUF|*UD-Q4_K_XL.gguf mtp-gemma-4-26B-A4B-it.gguf mmproj-F16.gguf|gemma4-26b' \
#   bash scripts/deploy-vm.sh
#
#   # 1x RTX PRO 6000 (96 GB VRAM + 180 GB RAM + 1.5 TB NVMe, $1.78/h Spot, $2.47/h Flex-Start) for 763B DeepSeek-V4.1-Flash
#   NAME=ds41-1gpu TIER=g4-full PROV=SPOT \
#   MODELS='unsloth/DeepSeek-V4.1-Flash-1017-GGUF|UD-IQ1_S/* *dspark-DeepSeek-V4.1-Flash-1017-Q8_0.gguf|ds41-flash' \
#   bash scripts/deploy-vm.sh
#
#   # Cheapest GPU on GCP: T4 16 GB ($0.31/h Spot, $0.54/h OD)
#   NAME=t4-box TIER=t4 PROV=SPOT \
#   MODELS='unsloth/LFM2.5-24B-A2B-GGUF|*UD-Q4_K_XL.gguf|lfm25' \
#   bash scripts/deploy-vm.sh
#
# MODELS entries are newline-separated: hf_repo_or_gs_uri|space-sep-globs|local-subdir
set -euo pipefail
cd "$(dirname "$0")/.." || exit 1

NAME="${NAME:?NAME required (e.g. lbhp-box)}"
TIER="${TIER:?TIER required: t4 | l4 | g4-quarter | g4-half | g4-full | a100}"
PROV="${PROV:-}"          # STANDARD | SPOT | FLEX_START (defaults by tier)
MAX_RUN="${MAX_RUN:-4h}"  # for FLEX_START
MODELS="${MODELS:-}"
LABELS="${LABELS:-}"       # optional GCE labels, e.g. jdh-run=abc123
ZONES_OVERRIDE="${ZONES:-}"
ENGINE_URL="${ENGINE_URL:-https://github.com/unslothai/llama.cpp/releases/download/b13171-mix-8dc11a8/app-b13171-mix-8dc11a8-linux-x64-cuda12-portable.tar.gz}"
GRID_DRIVER_GCS="${GRID_DRIVER_GCS:-gs://gce-nvidia-vgpu-drivers/G4_VGPU/NVIDIA-Linux-x86_64-580.159.03-grid-gcp.run}"
GCLOUD="scripts/g"

# Tier hardware defaults
MACHINE=""
ACCEL_ARGS=()
IMG_FAMILY="common-cu129-ubuntu-2404-nvidia-580"
IMG_PROJECT="deeplearning-platform-release"
DISK="200GB"
DISK_TYPE="pd-balanced"
LOCAL_SSDS=0
USE_VGPU_GRID=0
DEFAULT_ZONES=()

case "$TIER" in
  t4)
    MACHINE="n1-standard-4"
    ACCEL_ARGS=(--accelerator=type=nvidia-tesla-t4,count=1)
    DISK="120GB"
    PROV="${PROV:-STANDARD}"
    DEFAULT_ZONES=(us-central1-a us-central1-b us-central1-f us-east1-b us-west1-a)
    ;;
  l4)
    MACHINE="g2-standard-8"
    IMG_FAMILY="common-cu129-ubuntu-2404-nvidia-580"
    DISK="200GB"
    PROV="${PROV:-STANDARD}"
    DEFAULT_ZONES=(us-central1-a us-central1-b us-east1-b us-west1-a asia-southeast1-a asia-southeast1-b europe-west4-a)
    ;;
  g4-quarter)
    MACHINE="g4-standard-12"
    IMG_FAMILY="ubuntu-2404-lts-amd64"
    IMG_PROJECT="ubuntu-os-cloud"
    DISK="200GB"
    DISK_TYPE="hyperdisk-balanced"
    USE_VGPU_GRID=1
    PROV="${PROV:-FLEX_START}"
    DEFAULT_ZONES=(us-central1-b us-central1-c us-east4-b us-west1-a)
    ;;
  g4-half)
    MACHINE="g4-standard-24"
    IMG_FAMILY="ubuntu-2404-lts-amd64"
    IMG_PROJECT="ubuntu-os-cloud"
    DISK="250GB"
    DISK_TYPE="hyperdisk-balanced"
    USE_VGPU_GRID=1
    PROV="${PROV:-FLEX_START}"
    DEFAULT_ZONES=(us-central1-b us-central1-c us-east4-b us-west1-a)
    ;;
  g4-full)
    MACHINE="g4-standard-48"
    DISK="150GB"
    DISK_TYPE="hyperdisk-balanced"
    LOCAL_SSDS=4  # G4-48 requires 0 or 4 local NVMe SSDs (4 x 375 GiB = 1.5 TB RAID0, $0/h)
    PROV="${PROV:-FLEX_START}"
    DEFAULT_ZONES=(us-central1-b us-central1-c us-central1-f us-east4-b us-west1-a asia-southeast2-c)
    ;;
  a100)
    MACHINE="a2-highgpu-1g"
    IMG_FAMILY="common-cu129-ubuntu-2204-nvidia-580"
    DISK="200GB"
    PROV="${PROV:-STANDARD}"
    DEFAULT_ZONES=(us-central1-f us-central1-c us-central1-a us-east1-b europe-west4-a)
    ;;
  *)
    echo "Unknown TIER=$TIER (use: t4 | l4 | g4-quarter | g4-half | g4-full | a100)" >&2
    exit 1
    ;;
esac

if [ -n "$ZONES_OVERRIDE" ]; then
  read -r -a ZONES <<< "$ZONES_OVERRIDE"
else
  ZONES=("${DEFAULT_ZONES[@]}")
fi

STARTUP="$(mktemp)"
trap 'rm -f "$STARTUP"' EXIT

cat > "$STARTUP" <<SH
#!/bin/bash
exec >>/var/log/lbhp-startup.log 2>&1
echo "[startup] boot \$(date -u +%H:%M:%S) tier=$TIER machine=$MACHINE host=\$(hostname)"
export DEBIAN_FRONTEND=noninteractive

if [ "$USE_VGPU_GRID" = "1" ]; then
  if ! nvidia-smi >/dev/null 2>&1; then
    echo "[startup] installing NVIDIA G4 GRID vGPU driver (580.159.03)..."
    apt-get update -qq
    apt-get install -y -qq build-essential linux-headers-\$(uname -r) python3-pip curl jq bc pkg-config libglvnd-dev >/dev/null
    gcloud storage cp "$GRID_DRIVER_GCS" /tmp/grid.run || \
      curl -sL "https://storage.googleapis.com/${GRID_DRIVER_GCS#gs://}" -o /tmp/grid.run
    chmod +x /tmp/grid.run
    /tmp/grid.run -s --no-questions --dkms
    rm -f /tmp/grid.run
  fi
  # Clean Ubuntu lacks CUDA runtime libs required by llama.cpp's libggml-cuda.so
  pip3 install --break-system-packages --ignore-installed -q nvidia-cuda-runtime-cu12 nvidia-cublas-cu12 huggingface_hub
  CUDA_LIBS=\$(python3 -c 'import nvidia.cuda_runtime, nvidia.cublas, os; print(os.path.join(nvidia.cuda_runtime.__path__[0], "lib") + "\\n" + os.path.join(nvidia.cublas.__path__[0], "lib"))')
  echo "\$CUDA_LIBS" > /etc/ld.so.conf.d/nvidia-pip-cu12.conf
  ldconfig
else
  if nvidia-smi --query-gpu=ecc.mode.current --format=csv,noheader 2>/dev/null | grep -qi Enabled; then
    echo "[startup] ECC enabled: disabling for ~10% bandwidth gain and rebooting"
    nvidia-smi -e 0 || true
    reboot
    exit 0
  fi
  apt-get update -qq && apt-get install -y -qq python3-pip curl jq bc mdadm >/dev/null
  pip3 install --break-system-packages --ignore-installed -q huggingface_hub 2>/dev/null || \
    pip3 install -q huggingface_hub
fi

BASE=/opt
if [ "$LOCAL_SSDS" -gt 0 ]; then
  SCRATCH=()
  for d in /dev/disk/by-id/google-local-nvme-ssd-*; do [ -e "\$d" ] && SCRATCH+=("\$d"); done
  if [ \${#SCRATCH[@]} -gt 1 ]; then
    mdadm --create --verbose /dev/md0 --level=0 --raid-devices=\${#SCRATCH[@]} "\${SCRATCH[@]}" --force
    mkfs.ext4 -F /dev/md0
    mkdir -p /mnt/nvme && mount -o discard,defaults,noatime /dev/md0 /mnt/nvme
    BASE=/mnt/nvme
  elif [ \${#SCRATCH[@]} -eq 1 ]; then
    mkfs.ext4 -F "\${SCRATCH[0]}"
    mkdir -p /mnt/nvme && mount -o discard,defaults,noatime "\${SCRATCH[0]}" /mnt/nvme
    BASE=/mnt/nvme
  fi
fi

mkdir -p "\$BASE/models" /opt/results /opt/llama
ln -sfn "\$BASE/models" /opt/models_active

curl -sL "$ENGINE_URL" -o /opt/llama.tar.gz
tar -xzf /opt/llama.tar.gz -C /opt/llama --strip-components=1
rm -f /opt/llama.tar.gz
chmod +x /opt/llama/llama-server /opt/llama/llama-cli /opt/llama/llama-quantize 2>/dev/null || true

cat > /opt/models.txt <<'SPECS'
$MODELS
SPECS

if [ -s /opt/models.txt ]; then
  python3 - <<'PY'
import os, subprocess, concurrent.futures
from huggingface_hub import snapshot_download
base = os.path.realpath("/opt/models_active")
specs = [l.strip() for l in open("/opt/models.txt") if l.strip()]
def fetch(spec):
    repo, inc, sub = spec.split("|")
    out = os.path.join(base, sub)
    os.makedirs(out, exist_ok=True)
    if repo.startswith("gs://"):
        subprocess.run(["gcloud", "storage", "cp", "-r", repo, out + "/"], check=True)
    else:
        snapshot_download(repo_id=repo, allow_patterns=inc.split(), local_dir=out)
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as ex:
    for f in [ex.submit(fetch, s) for s in specs]:
        f.result()
PY
fi

if [ -f "/opt/models_active/nanbeige43-3b-dflash2/model.safetensors" ] && [ ! -f "/opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf" ]; then
  echo "[startup] converting Nanbeige4.3-3B-Dflash2 safetensors -> Q4_K_M GGUF..."
  git clone --depth 1 https://github.com/ggml-org/llama.cpp.git /opt/llama-convert/llama.cpp
  pip3 install --break-system-packages -q torch safetensors sentencepiece transformers pyyaml numpy protobuf 2>/dev/null || \
    pip3 install -q torch safetensors sentencepiece transformers pyyaml numpy protobuf
  pip3 install --break-system-packages -q -e /opt/llama-convert/llama.cpp/gguf-py 2>/dev/null || \
    pip3 install -q -e /opt/llama-convert/llama.cpp/gguf-py
  python3 /opt/llama-convert/llama.cpp/convert_hf_to_gguf.py \
    /opt/models_active/nanbeige43-3b-dflash2 \
    --target-model-dir /opt/models_active/nanbeige43-3b-meta \
    --outfile /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-BF16.gguf \
    --outtype bf16
  /opt/llama/llama-quantize \
    /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-BF16.gguf \
    /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf Q4_K_M
  rm -f /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-BF16.gguf
fi

chown -R "\${SUDO_USER:-hanxiao}:\${SUDO_USER:-hanxiao}" "\$BASE/models" /opt/results /opt/llama 2>/dev/null || true
nvidia-smi --query-gpu=name,memory.total,driver_version --format=csv,noheader
/opt/llama/llama-cli --list-devices 2>&1 | head -n 6
echo "[startup] ready \$(date -u +%H:%M:%S)"
touch /opt/ready
SH

PROV_ARGS=()
case "$PROV" in
  STANDARD)   PROV_ARGS=(--restart-on-failure) ;;
  SPOT)       PROV_ARGS=(--provisioning-model=SPOT --instance-termination-action=STOP --no-restart-on-failure) ;;
  FLEX_START) PROV_ARGS=(--provisioning-model=FLEX_START --max-run-duration="$MAX_RUN" --instance-termination-action=DELETE --no-restart-on-failure) ;;
  *) echo "Unknown PROV=$PROV (STANDARD | SPOT | FLEX_START)" >&2; exit 1 ;;
esac

SSD_ARGS=()
for ((i=0; i<LOCAL_SSDS; i++)); do SSD_ARGS+=(--local-ssd=interface=NVME); done

META_ARGS=(--metadata-from-file=startup-script="$STARTUP")
[ "$USE_VGPU_GRID" = "0" ] && META_ARGS+=(--metadata=install-nvidia-driver=True)

CREATED_ZONE=""
for z in "${ZONES[@]}"; do
  echo "▶ trying $NAME ($TIER / $MACHINE / $PROV) in $z ..."
  if $GCLOUD compute instances create "$NAME" \
    --zone="$z" --machine-type="$MACHINE" \
    ${ACCEL_ARGS[@]+"${ACCEL_ARGS[@]}"} "${PROV_ARGS[@]}" ${SSD_ARGS[@]+"${SSD_ARGS[@]}"} \
    --image-family="$IMG_FAMILY" --image-project="$IMG_PROJECT" \
    --boot-disk-size="$DISK" --boot-disk-type="$DISK_TYPE" \
    --maintenance-policy=TERMINATE --scopes=cloud-platform \
    "${META_ARGS[@]}" --tags=lbhp ${LABELS:+--labels="$LABELS"} \
    --format="value(name,zone,networkInterfaces[0].accessConfigs[0].natIP)"; then
    CREATED_ZONE="$z"
    break
  fi
done

if [ -z "$CREATED_ZONE" ]; then
  echo "✗ no zone had capacity for $TIER ($MACHINE / $PROV)" >&2
  exit 1
fi

IP="$($GCLOUD compute instances describe "$NAME" --zone="$CREATED_ZONE" --format='value(networkInterfaces[0].accessConfigs[0].natIP)')"
SSH="ssh -i $HOME/.ssh/google_compute_engine -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null -o ConnectTimeout=5 hanxiao@$IP"
echo "▶ created $NAME in $CREATED_ZONE ($IP); waiting for /opt/ready ..."
for i in $(seq 1 240); do
  if $SSH 'test -f /opt/ready' 2>/dev/null; then
    echo "▶ READY: $NAME zone=$CREATED_ZONE ip=$IP (~$((i*10))s)"
    exit 0
  fi
  sleep 10
done
echo "✗ timed out waiting for /opt/ready; check: ssh hanxiao@$IP 'tail -40 /var/log/lbhp-startup.log'" >&2
exit 1
