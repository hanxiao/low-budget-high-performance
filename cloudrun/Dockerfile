FROM nvidia/cuda:12.9.1-runtime-ubuntu22.04

RUN apt-get update && apt-get install -y --no-install-recommends \
      ca-certificates curl libcurl4 libgomp1 python3 && rm -rf /var/lib/apt/lists/*

# Unsloth's llama.cpp build: the one that carries draft-mtp / draft-dspark for
# the 2026 Qwen3.8 and Inkling GGUFs.
ARG ENGINE_URL=https://github.com/unslothai/llama.cpp/releases/download/b12966-mix-e49c75f/app-b12966-mix-e49c75f-linux-x64-cuda12-portable.tar.gz
RUN curl -sL "$ENGINE_URL" -o /tmp/llama.tar.gz \
 && mkdir -p /llama && tar -xzf /tmp/llama.tar.gz -C /llama --strip-components=1 \
 && rm /tmp/llama.tar.gz

ENV LD_LIBRARY_PATH=/llama
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh
ENTRYPOINT ["/entrypoint.sh"]
