#!/usr/bin/env bash
# Convert a Hugging Face DFlash2 safetensors drafter (e.g. Nanbeige/Nanbeige4.3-3B-Dflash2)
# into a quantized GGUF for llama.cpp (--spec-type draft-dflash2 --spec-draft-n-max 7).
#
#   bash scripts/convert-dflash2.sh \
#     /opt/models_active/nanbeige43-3b-dflash2 \
#     /opt/models_active/nanbeige43-3b-meta \
#     /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf \
#     Q4_K_M
set -euo pipefail

DRAFT_DIR="${1:?draft safetensors directory}"
TARGET_DIR="${2:?target model metadata/tokenizer directory}"
OUT_GGUF="${3:?output quantized gguf path}"
QUANT="${4:-Q4_K_M}"
LLAMA_QUANTIZE="${LLAMA_QUANTIZE:-/opt/llama/llama-quantize}"
WORK_DIR="${WORK_DIR:-/opt/llama-convert}"

if [ -f "$OUT_GGUF" ]; then
  echo "[dflash2] already exists: $OUT_GGUF"
  exit 0
fi

mkdir -p "$WORK_DIR"
if [ ! -d "$WORK_DIR/llama.cpp" ]; then
  git clone --depth 1 https://github.com/ggml-org/llama.cpp.git "$WORK_DIR/llama.cpp"
fi

pip3 install --break-system-packages -q torch safetensors sentencepiece transformers pyyaml numpy protobuf 2>/dev/null || \
  pip3 install -q torch safetensors sentencepiece transformers pyyaml numpy protobuf
pip3 install --break-system-packages -q -e "$WORK_DIR/llama.cpp/gguf-py" 2>/dev/null || \
  pip3 install -q -e "$WORK_DIR/llama.cpp/gguf-py"

BF16_GGUF="${OUT_GGUF%-${QUANT}.gguf}-BF16.gguf"
[ "$BF16_GGUF" = "$OUT_GGUF" ] && BF16_GGUF="${OUT_GGUF%.gguf}-BF16.gguf"

python3 "$WORK_DIR/llama.cpp/convert_hf_to_gguf.py" \
  "$DRAFT_DIR" \
  --target-model-dir "$TARGET_DIR" \
  --outfile "$BF16_GGUF" \
  --outtype bf16

"$LLAMA_QUANTIZE" "$BF16_GGUF" "$OUT_GGUF" "$QUANT"
rm -f "$BF16_GGUF"
echo "[dflash2] ready: $OUT_GGUF"
