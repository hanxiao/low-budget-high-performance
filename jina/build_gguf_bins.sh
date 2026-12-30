#!/usr/bin/env bash
# Build the portable Jina GGUF binaries under /opt/jina-gguf:
#
#   omni/llama-server         jina-ai/llama.cpp feat-v5-omni
#                             (commit 89a5c5fc801995a07abbc925a2cdf3041c6c6f1a)
#   rerank/libjina_rerank.so  littlewine/llama.cpp qwen3-swa (commit 491219a2bf)
#                             plus jina/jina_rerank_bridge.cpp
#
# Every binary and shared library gets RPATH=$ORIGIN so the directory is
# portable when extracted anywhere. Re-running is a no-op after a successful
# build. Pass --pack FILE to produce a release tarball of both directories.
#
#   bash jina/build_gguf_bins.sh
#   bash jina/build_gguf_bins.sh --pack /opt/jina-gguf-cuda12.tar.gz
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
PREFIX="${JINA_GGUF_PREFIX:-/opt/jina-gguf}"
BUILD_ROOT="${JINA_GGUF_BUILD:-/opt/jina-gguf-build}"
CUDA_ARCHS="${CUDA_ARCHS:-75;80;89;120}"
JOBS="${JOBS:-$(nproc 2>/dev/null || echo 8)}"
PACK=""
BRIDGE_SRC="$REPO_ROOT/jina/jina_rerank_bridge.cpp"

OMNI_URL="https://github.com/jina-ai/llama.cpp.git"
OMNI_REF="feat-v5-omni"
OMNI_COMMIT="89a5c5fc801995a07abbc925a2cdf3041c6c6f1a"
RERANK_URL="https://github.com/littlewine/llama.cpp.git"
RERANK_REF="qwen3-swa"
RERANK_COMMIT="491219a2bf"

while [ $# -gt 0 ]; do
  case "$1" in
    --pack) PACK="${2:?--pack requires a path}"; shift 2 ;;
    --prefix) PREFIX="${2:?--prefix requires a path}"; shift 2 ;;
    --build-root) BUILD_ROOT="${2:?--build-root requires a path}"; shift 2 ;;
    -h|--help) sed -n '1,18p' "$0"; exit 0 ;;
    *) echo "unknown argument: $1" >&2; exit 1 ;;
  esac
done

ensure_dir() {
  local dir="$1"
  if mkdir -p "$dir" 2>/dev/null; then
    return 0
  fi
  sudo mkdir -p "$dir"
  sudo chown -R "$(id -u):$(id -g)" "$dir"
}

ensure_repo() {
  local dir="$1" url="$2" ref="$3" want="$4"
  if [ ! -d "$dir/.git" ]; then
    git clone --filter=blob:none --no-checkout "$url" "$dir"
  fi
  git -C "$dir" remote set-url origin "$url"
  local cur
  cur="$(git -C "$dir" rev-parse HEAD 2>/dev/null || true)"
  if [[ "$cur" == "$want"* ]]; then
    return 0
  fi
  if ! git -C "$dir" cat-file -e "${want}^{commit}" 2>/dev/null; then
    git -C "$dir" fetch --filter=blob:none origin "$ref" 2>/dev/null || true
    if ! git -C "$dir" cat-file -e "${want}^{commit}" 2>/dev/null; then
      git -C "$dir" fetch origin "$want"
    fi
  fi
  git -C "$dir" checkout --detach "${want}^{commit}"
  cur="$(git -C "$dir" rev-parse HEAD)"
  if [[ "$cur" != "$want"* ]]; then
    echo "commit mismatch: wanted $want, got $cur" >&2
    exit 1
  fi
}

patch_rpath() {
  local dir="$1"
  if ! command -v patchelf >/dev/null 2>&1; then
    return 0
  fi
  local f
  while IFS= read -r -d '' f; do
    patchelf --set-rpath '$ORIGIN' "$f"
  done < <(find "$dir" -maxdepth 1 -type f \( -name '*.so*' -o -name 'llama-server' \) -print0)
}

ensure_dir "$PREFIX/omni"
ensure_dir "$PREFIX/rerank"
ensure_dir "$BUILD_ROOT"

# ---------------------------------------------------------------------------
# 1. jina-ai/llama.cpp (feat-v5-omni): llama-server + shared libs
# ---------------------------------------------------------------------------
OMNI_SRC="$BUILD_ROOT/jina-llama.cpp"
OMNI_BUILD="$BUILD_ROOT/omni-build"
ensure_repo "$OMNI_SRC" "$OMNI_URL" "$OMNI_REF" "$OMNI_COMMIT"

if [ ! -x "$PREFIX/omni/llama-server" ] || [ ! -d "$OMNI_BUILD" ]; then
  echo "[jina-gguf] configuring omni llama.cpp ($OMNI_COMMIT)"
  cmake -S "$OMNI_SRC" -B "$OMNI_BUILD" \
    -DCMAKE_BUILD_TYPE=Release \
    -DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON \
    -DGGML_CUDA=ON \
    -DCMAKE_CUDA_ARCHITECTURES="$CUDA_ARCHS" \
    -DBUILD_SHARED_LIBS=ON \
    -DLLAMA_BUILD_TESTS=OFF \
    -DLLAMA_BUILD_EXAMPLES=OFF \
    -DLLAMA_BUILD_WEBUI=OFF \
    -DLLAMA_OPENSSL=OFF \
    -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON \
    '-DCMAKE_BUILD_RPATH=$ORIGIN' \
    '-DCMAKE_INSTALL_RPATH=$ORIGIN' \
    '-DCMAKE_EXE_LINKER_FLAGS=-Wl,-rpath,$ORIGIN -Wl,--disable-new-dtags' \
    '-DCMAKE_SHARED_LINKER_FLAGS=-Wl,-rpath,$ORIGIN -Wl,--disable-new-dtags'
fi
echo "[jina-gguf] building omni llama-server"
cmake --build "$OMNI_BUILD" --target llama-server --parallel "$JOBS"
cp -a "$OMNI_BUILD/bin/llama-server" "$PREFIX/omni/"
cp -a "$OMNI_BUILD/bin"/lib*.so* "$PREFIX/omni/"
patch_rpath "$PREFIX/omni"

# ---------------------------------------------------------------------------
# 2. littlewine/llama.cpp (qwen3-swa): shared libs + bridge
# ---------------------------------------------------------------------------
RERANK_SRC="$BUILD_ROOT/rerank-llama.cpp"
RERANK_BUILD="$BUILD_ROOT/rerank-build"
ensure_repo "$RERANK_SRC" "$RERANK_URL" "$RERANK_REF" "$RERANK_COMMIT"

if [ ! -x "$PREFIX/rerank/libjina_rerank.so" ] || [ ! -d "$RERANK_BUILD" ]; then
  echo "[jina-gguf] configuring rerank llama.cpp ($RERANK_COMMIT)"
  cmake -S "$RERANK_SRC" -B "$RERANK_BUILD" \
    -DCMAKE_BUILD_TYPE=Release \
    -DGGML_NATIVE=OFF -DGGML_AVX2=ON -DGGML_FMA=ON -DGGML_F16C=ON \
    -DGGML_CUDA=ON \
    -DCMAKE_CUDA_ARCHITECTURES="$CUDA_ARCHS" \
    -DBUILD_SHARED_LIBS=ON \
    -DLLAMA_BUILD_TESTS=OFF \
    -DLLAMA_BUILD_EXAMPLES=OFF \
    -DLLAMA_BUILD_TOOLS=OFF \
    -DLLAMA_BUILD_SERVER=OFF \
    -DLLAMA_BUILD_APP=OFF \
    -DLLAMA_BUILD_UI=OFF \
    -DLLAMA_USE_PREBUILT_UI=OFF \
    -DLLAMA_OPENSSL=OFF \
    -DCMAKE_BUILD_WITH_INSTALL_RPATH=ON \
    '-DCMAKE_BUILD_RPATH=$ORIGIN' \
    '-DCMAKE_INSTALL_RPATH=$ORIGIN' \
    '-DCMAKE_SHARED_LINKER_FLAGS=-Wl,-rpath,$ORIGIN -Wl,--disable-new-dtags'
fi
echo "[jina-gguf] building rerank llama.cpp libs"
cmake --build "$RERANK_BUILD" --target llama --parallel "$JOBS"
cp -a "$RERANK_BUILD/bin"/lib*.so* "$PREFIX/rerank/"

echo "[jina-gguf] building libjina_rerank.so"
g++ -O3 -std=c++17 -shared -fPIC \
  -I"$RERANK_SRC/include" \
  -I"$RERANK_SRC/ggml/include" \
  "$BRIDGE_SRC" \
  -L"$RERANK_BUILD/bin" -lllama \
  -Wl,-rpath-link,"$RERANK_BUILD/bin" \
  -Wl,-rpath,'$ORIGIN' -Wl,--disable-new-dtags \
  -o "$PREFIX/rerank/libjina_rerank.so"
patch_rpath "$PREFIX/rerank"

# ---------------------------------------------------------------------------
# 3. Optional portable tarball
# ---------------------------------------------------------------------------
if [ -n "$PACK" ]; then
  ensure_dir "$(dirname "$PACK")"
  tar -czf "$PACK" -C "$PREFIX" omni rerank
  echo "[jina-gguf] packed $PACK ($(du -h "$PACK" | cut -f1))"
fi

echo "[jina-gguf] ready in $PREFIX"
echo "  $PREFIX/omni/llama-server"
echo "  $PREFIX/rerank/libjina_rerank.so"
