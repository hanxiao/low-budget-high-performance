#!/usr/bin/env bash
# Install Docker Engine and the NVIDIA Container Toolkit on an Ubuntu 22.04/24.04
# GCP GPU VM, then restart Docker so `docker run --gpus all` works.
#
# Safe to re-run: every step is skipped when its result is already present.
#   bash jina/setup_docker.sh
set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

if [ "$(id -u)" -eq 0 ]; then
  SUDO=""
else
  SUDO="sudo"
fi

apt_install() {
  $SUDO apt-get update -qq
  $SUDO apt-get install -y -qq "$@"
}

if ! command -v curl >/dev/null 2>&1 || ! command -v gpg >/dev/null 2>&1; then
  apt_install ca-certificates curl gnupg
fi

# Docker Engine
if ! command -v docker >/dev/null 2>&1; then
  echo "▶ installing Docker Engine"
  curl -fsSL https://get.docker.com | $SUDO sh
fi
$SUDO systemctl enable --now docker >/dev/null 2>&1 || true
if [ -n "${SUDO_USER:-}" ] && id -u "$SUDO_USER" >/dev/null 2>&1; then
  $SUDO usermod -aG docker "$SUDO_USER" || true
fi

# NVIDIA Container Toolkit
if ! command -v nvidia-ctk >/dev/null 2>&1 && ! dpkg-query -W -f='${Status}' nvidia-container-toolkit 2>/dev/null | grep -q "install ok installed"; then
  echo "▶ installing nvidia-container-toolkit"
  $SUDO install -m 0755 -d /usr/share/keyrings
  curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey \
    | $SUDO gpg --batch --yes --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
  curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list \
    | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#g' \
    | $SUDO tee /etc/apt/sources.list.d/nvidia-container-toolkit.list >/dev/null
  apt_install nvidia-container-toolkit
fi

if command -v nvidia-ctk >/dev/null 2>&1; then
  $SUDO nvidia-ctk runtime configure --runtime=docker >/dev/null
fi

echo "▶ restarting docker"
$SUDO systemctl restart docker
for _ in $(seq 1 30); do
  if $SUDO docker info >/dev/null 2>&1; then
    break
  fi
  sleep 1
done
$SUDO docker info >/dev/null

if command -v nvidia-smi >/dev/null 2>&1; then
  echo "▶ verification"
  $SUDO docker run --rm --gpus all ubuntu:22.04 true >/dev/null
  echo "✓ docker + GPU runtime ready"
else
  echo "✓ docker + nvidia-container-toolkit installed (no NVIDIA driver on this host yet)"
fi
