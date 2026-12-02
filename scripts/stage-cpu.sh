#!/bin/bash
# Stage weights into the GCS bucket from a CPU box (no GPU hours spent on I/O).
set -x
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq && apt-get install -y -qq python3-pip curl >/dev/null
pip3 install -q -U huggingface_hub 2>&1 | tail -1
curl -sL https://github.com/unslothai/llama.cpp/releases/download/b12858-mix-86f7dbf/app-b12858-mix-86f7dbf-linux-x64-cuda12-portable.tar.gz -o /opt/llama.tar.gz
mkdir -p /opt/llama && tar -xzf /opt/llama.tar.gz -C /opt/llama --strip-components=1
/opt/llama/llama-server --help 2>&1 | grep -A6 "load-mode" | head -12
mkdir -p /opt/models/inkling /opt/models/qwen38-27b
hf download unsloth/Inkling-2-Mini-GGUF --include "*UD-Q8_K_XL.gguf" --include "*UD-Q4_K_XL.gguf" --include "*dspark-Inkling-2-Mini-Q8_0.gguf" --include "*mmproj-F16.gguf" --local-dir /opt/models/inkling
hf download unsloth/Qwen3.8-27B-GGUF --include "*UD-Q4_K_XL.gguf" --include "*mtp-Qwen3.8-27B-Q4_0.gguf" --include "*mmproj-F16.gguf" --local-dir /opt/models/qwen38-27b
for f in $(find /opt/models -name '*.gguf'); do
  rel=${f#/opt/models/}
  echo "[up] $rel"
  gcloud storage cp "$f" "gs://jinaai-dev-lbhp-weights/models/$rel" 2>&1 | tail -1
done
echo DONE_STAGE
touch /opt/ready
