// Persistent llama.cpp embedding bridge for jina-reranker-v3.5 GGUF.
//
// Loads the GGUF model and context once and returns raw hidden states at
// requested token positions through a C ABI, so the Python server performs no
// subprocess spawn or model reload per query.
//
// Build against littlewine/llama.cpp (branch qwen3-swa):
//   g++ -O3 -std=c++17 -shared -fPIC jina/jina_rerank_bridge.cpp \
//     -I<llama.cpp>/include -I<llama.cpp>/ggml/include \
//     -L<llama.cpp>/build/bin -lllama -Wl,-rpath,'$ORIGIN' \
//     -Wl,--disable-new-dtags -o libjina_rerank.so

#include "llama.h"

#include <algorithm>
#include <cstdint>
#include <cstring>
#include <mutex>

namespace {

struct jina_rerank_handle {
    llama_model * model = nullptr;
    llama_context * ctx = nullptr;
    int32_t n_embd = 0;
    uint32_t n_ctx = 0;
    uint32_t n_batch = 0;
};

std::once_flag g_backend_once;

} // namespace

extern "C" {

void * jina_rerank_init(const char * model_path, int32_t n_ctx, int32_t n_batch,
                        int32_t n_gpu_layers, int32_t n_threads, int32_t flash_attn) {
    if (model_path == nullptr || n_ctx <= 0) {
        return nullptr;
    }
    if (n_batch <= 0) {
        n_batch = n_ctx;
    }

    std::call_once(g_backend_once, []() { llama_backend_init(); });

    llama_model_params mparams = llama_model_default_params();
    mparams.n_gpu_layers = n_gpu_layers;

    llama_model * model = llama_model_load_from_file(model_path, mparams);
    if (model == nullptr) {
        return nullptr;
    }

    llama_context_params cparams = llama_context_default_params();
    cparams.n_ctx = static_cast<uint32_t>(n_ctx);
    cparams.n_batch = static_cast<uint32_t>(n_batch);
    cparams.n_ubatch = static_cast<uint32_t>(n_batch);
    cparams.n_seq_max = 1;
    if (n_threads > 0) {
        cparams.n_threads = n_threads;
        cparams.n_threads_batch = n_threads;
    }
    cparams.embeddings = true;
    cparams.pooling_type = LLAMA_POOLING_TYPE_NONE;
    cparams.flash_attn_type = flash_attn ? LLAMA_FLASH_ATTN_TYPE_ENABLED : LLAMA_FLASH_ATTN_TYPE_DISABLED;
    cparams.kv_unified = true;

    llama_context * ctx = llama_init_from_model(model, cparams);
    if (ctx == nullptr) {
        llama_model_free(model);
        return nullptr;
    }

    auto * h = new jina_rerank_handle();
    h->model = model;
    h->ctx = ctx;
    h->n_embd = llama_model_n_embd(model);
    h->n_ctx = llama_n_ctx(ctx);
    h->n_batch = llama_n_batch(ctx);
    return h;
}

int32_t jina_rerank_n_embd(void * handle) {
    auto * h = static_cast<jina_rerank_handle *>(handle);
    return h == nullptr ? 0 : h->n_embd;
}

int32_t jina_rerank_eval(void * handle, const int32_t * tokens, int32_t n_tokens,
                         const int32_t * output_positions, int32_t n_outputs,
                         float * out_buf) {
    auto * h = static_cast<jina_rerank_handle *>(handle);
    if (h == nullptr || h->ctx == nullptr || tokens == nullptr || n_tokens <= 0) {
        return -1;
    }
    if (output_positions == nullptr || n_outputs <= 0 || out_buf == nullptr) {
        return -1;
    }
    if (static_cast<uint32_t>(n_tokens) > h->n_ctx) {
        return -2;
    }
    for (int32_t k = 0; k < n_outputs; ++k) {
        const int32_t pos = output_positions[k];
        if (pos < 0 || pos >= n_tokens) {
            return -3;
        }
    }

    llama_memory_clear(llama_get_memory(h->ctx), true);

    const int32_t chunk_max = static_cast<int32_t>(h->n_batch);
    for (int32_t start = 0; start < n_tokens; start += chunk_max) {
        const int32_t len = std::min(chunk_max, n_tokens - start);
        llama_batch batch = llama_batch_init(len, 0, 1);
        batch.n_tokens = len;
        for (int32_t i = 0; i < len; ++i) {
            batch.token[i] = tokens[start + i];
            batch.pos[i] = start + i;
            batch.n_seq_id[i] = 1;
            batch.seq_id[i][0] = 0;
            batch.logits[i] = 0;
        }
        for (int32_t k = 0; k < n_outputs; ++k) {
            const int32_t pos = output_positions[k];
            if (pos >= start && pos < start + len) {
                batch.logits[pos - start] = 1;
            }
        }

        const int32_t ret = llama_decode(h->ctx, batch);
        if (ret != 0) {
            llama_batch_free(batch);
            return ret > 0 ? -ret : ret;
        }

        for (int32_t k = 0; k < n_outputs; ++k) {
            const int32_t pos = output_positions[k];
            if (pos < start || pos >= start + len) {
                continue;
            }
            const float * embd = llama_get_embeddings_ith(h->ctx, pos - start);
            if (embd == nullptr) {
                llama_batch_free(batch);
                return -4;
            }
            std::memcpy(out_buf + static_cast<size_t>(k) * static_cast<size_t>(h->n_embd),
                        embd, static_cast<size_t>(h->n_embd) * sizeof(float));
        }
        llama_batch_free(batch);
    }

    return 0;
}

void jina_rerank_free(void * handle) {
    auto * h = static_cast<jina_rerank_handle *>(handle);
    if (h == nullptr) {
        return;
    }
    if (h->ctx != nullptr) {
        llama_free(h->ctx);
    }
    if (h->model != nullptr) {
        llama_model_free(h->model);
    }
    delete h;
}

} // extern "C"
