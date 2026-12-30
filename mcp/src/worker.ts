/**
 * Remote Streamable HTTP MCP server at https://mcp.hanxiao.io
 *
 * Exposes live, sanitized GCP GPU Pareto frontier and self-contained deployment
 * recipes synced directly from https://raw.githubusercontent.com/hanxiao/low-budget-high-performance/main/catalog.json.
 * Zero credentials, project IDs, or private bucket names are ever returned:
 * all user-specific parameters use explicit $ENV_VAR placeholders documented in required_env_vars.
 */

import pkg from "../package.json";

export interface Env {
  CATALOG_URL: string;
  SITE_URL: string;
  REPO_URL: string;
}

const SERVER_NAME = "io.github.hanxiao/low-budget-high-performance";
const SERVER_TITLE = "Low-Budget High-Performance GPU Recipes";
const SERVER_DESCRIPTION = "GCP GPU Pareto frontier and verified serving recipes across LLM, Image, Video, Audio, and Jina AI.";
const SITE_URL = "https://hanxiao.io/low-budget-high-performance-model/";
const ENDPOINT_URL = "https://mcp.hanxiao.io/low-budget";
const SERVER_CARD_URL = "https://mcp.hanxiao.io/low-budget/server-card";
const LLMS_TXT_URL = "https://mcp.hanxiao.io/llms.txt";
const SERVER_CARD_SCHEMA = "https://static.modelcontextprotocol.io/schemas/v1/server-card.schema.json";
const ICON_URL = `${SITE_URL}icon.png`;
const SKILL_URL = `${SITE_URL}SKILL.md`;
const REPO_URL = "https://github.com/hanxiao/low-budget-high-performance";

const SERVER_INFO = {
  name: "low-budget-high-performance",
  title: SERVER_TITLE,
  description: SERVER_DESCRIPTION,
  version: pkg.version,
  websiteUrl: SITE_URL,
  icons: [{ src: ICON_URL, sizes: ["180x180"], mimeType: "image/png" }],
};

const SERVER_INSTRUCTIONS = [
  "Ground-truth GCP GPU serving Pareto frontier and self-contained provisioning recipes across five modalities (LLM, Image, Video, Audio/TTS, and Jina AI embeddings, reranking, OCR, and decision).",
  "Built for recursive self-improvement (RSI) and autonomous research fleets that need to saturate GCP GPUs with the strongest open-weight models at minimum cost and cycle time instead of defaulting to tiny models.",
  "Workflow: (1) call list_gpus to inspect available GCP GPU tiers, prices, and capability ceilings; (2) call recommend_model with your modality, GPU or hourly budget, and requirements to obtain Pareto-optimal recipe_ids; for Jina AI set modality='jina' and jina_task to one of embedding, reranker, ocr, or decision (task presets embedding, reranking, ocr, and decision infer the same); (3) call get_recipe(recipe_id) to get self-contained shell commands or Cloud Run YAML using $ENV_VAR placeholders and a required_env_vars checklist.",
  "Teardown: get_recipe never starts a machine; it only returns the provisioning command. When you run that command, always run the returned teardown_cmd as soon as the probe, benchmark, or serving task is finished, including on failure. Flex-Start VMs self-delete after MAX_RUN (default 4h), but standard/on-demand, Spot (which only stops, keeping the disk billed), and Cloud Run services bill until you delete them. One VM per task; delete before provisioning another.",
].join(" ");

const LLAMA_PORTABLE_URL =
  "https://github.com/unslothai/llama.cpp/releases/download/b13171-mix-8dc11a8/app-b13171-mix-8dc11a8-linux-x64-cuda12-portable.tar.gz";
const SDCPP_NEWER_URL =
  "https://github.com/unslothai/stable-diffusion.cpp/releases/download/master-982-0518b34-uc4b0713/sd-master-982-0518b34-uc4b0713-linux-x64-cuda12-newer.tar.gz";
const SDCPP_OLDER_URL =
  "https://github.com/unslothai/stable-diffusion.cpp/releases/download/master-982-0518b34-uc4b0713/sd-master-982-0518b34-uc4b0713-linux-x64-cuda12-older.tar.gz";
const GRID_DRIVER_GCS =
  "gs://gce-nvidia-vgpu-drivers/G4_VGPU/NVIDIA-Linux-x86_64-580.159.03-grid-gcp.run";

const TOOLS = [
  {
    name: "list_gpus",
    description:
      "List all measured GCP GPU tiers (NVIDIA GPU model + GCP SKU, VRAM, host RAM, memory bandwidth, lowest/on-demand/Flex-Start/Spot hourly prices, and peak model capability/speed). Call this first to see which GPUs fit your budget or model scale.",
    inputSchema: {
      type: "object",
      properties: {
        modality: {
          type: "string",
          enum: ["llm", "image", "video", "audio", "jina"],
          description: "Filter GPU tiers and ceiling stats to one modality: llm, image, video, audio, or jina (embeddings, reranking, OCR, decision). Default: llm.",
        },
        pricing: {
          type: "string",
          enum: ["best", "ondemand", "flex", "spot"],
          description: "Pricing basis: best (default) is the lowest listed GCP rate for each machine config (Spot where available, Flex-Start/on-demand otherwise, Cloud Run active rate), or specify ondemand, flex, or spot.",
        },
      },
      additionalProperties: false,
    },
  },
  {
    name: "recommend_model",
    description:
      "Recommend open-weight models for a GPU, budget, task, and agent preference (pareto frontier, fastest speed, lowest cost, longest context, highest quality, or balanced). Supports modality/task presets, vision/edit/I2V/voice-clone/VRAM/quality filters, and returns per-unit and workload cost_estimation (best/lowest, on-demand, and Spot). Pass returned recipe_ids to get_recipe.",
    inputSchema: {
      type: "object",
      properties: {
        modality: {
          type: "string",
          enum: ["llm", "image", "video", "audio", "jina"],
          description: "Target model modality: llm, image, video, audio, or jina. Default: llm (or inferred automatically from task).",
        },
        task: {
          type: "string",
          enum: [
            "general",
            "coding",
            "reasoning",
            "vision",
            "long_context",
            "batch_throughput",
            "image_gen",
            "image_edit",
            "video_gen",
            "video_i2v",
            "tts",
            "voice_clone",
            "music",
            "embedding",
            "reranking",
            "ocr",
            "decision",
          ],
          description:
            "Optional high-level task preset. Automatically sets modality and sensible filters/ranking (e.g. 'coding' favors SWE/high AA with thinking on; 'vision' requires image input; 'long_context' requires >=256k ctx; 'image_edit' sets image+edit; 'voice_clone' sets audio+tts+clone; 'embedding', 'reranking', 'ocr', and 'decision' set modality=jina and jina_task=embedding, reranker, ocr, and decision).",
        },
        jina_task: {
          type: "string",
          enum: ["embedding", "reranker", "ocr", "decision"],
          description: "For Jina modality: restrict to one Jina AI task. Pareto comparisons never cross task boundaries.",
        },
        optimize_for: {
          type: "string",
          enum: ["pareto", "quality", "speed", "cost", "context", "balanced"],
          description:
            "Agent optimization preference. 'pareto' (default) returns the non-dominated min_cost(max_perf) frontier; 'speed' maximizes throughput (tok/s, imgs/hr, clips/hr, RTF); 'cost' minimizes $/unit; 'context' maximizes served context window (LLM); 'quality' maximizes AA v5 / SWE / Elo; 'balanced' scores quality, speed, and cost together.",
        },
        gpu: {
          type: "string",
          description:
            "Optional GPU tier filter: t4, l4, g4-quarter, g4-half, cr-half, g4-full, cr-full, a100, or substring such as 'L4', 'RTX', 'g4-24'.",
        },
        max_vram_gb: {
          type: "number",
          description: "Optional maximum GPU VRAM in GB (e.g. 16, 24, 48, 96).",
        },
        max_usd_hr: {
          type: "number",
          description: "Optional maximum hourly GPU+host budget in USD (us-central1).",
        },
        pricing: {
          type: "string",
          enum: ["best", "ondemand", "flex", "spot"],
          description: "Pricing mode for filtering and cost ranking. Default: best (lowest listed GCP rate per machine config: Spot where available, Flex-Start/on-demand otherwise, Cloud Run active rate).",
        },
        thinking: {
          type: "string",
          enum: ["off", "on"],
          description: "For LLM modality: rank decode speed/cost under thinking off or on. Default: off (or 'on' for coding/reasoning tasks).",
        },
        needs_vision: {
          type: "boolean",
          description: "For LLM modality: require native image input (mmproj / GPU vision).",
        },
        needs_edit: {
          type: "boolean",
          description: "For Image modality: require image editing / I2I support.",
        },
        needs_i2v: {
          type: "boolean",
          description: "For Video modality: require Image-to-Video (I2V) support.",
        },
        needs_clone: {
          type: "boolean",
          description: "For Audio modality: require voice cloning support.",
        },
        audio_type: {
          type: "string",
          enum: ["tts", "music"],
          description: "For Audio modality: restrict to speech (tts) or music generation.",
        },
        serverless_only: {
          type: "boolean",
          description: "Restrict to Cloud Run scale-to-zero GPU services.",
        },
        min_ctx: {
          type: "integer",
          description: "For LLM modality: minimum served context window in tokens (e.g. 262144 or 1000000).",
        },
        min_aa_v5: {
          type: "number",
          description: "For LLM modality: minimum Artificial Analysis Intelligence Index v5.0 score (e.g. 19, 20, 28).",
        },
        min_decode_tps: {
          type: "number",
          description: "For LLM modality: minimum decode throughput in tokens/sec (e.g. 80 or 150).",
        },
        min_elo: {
          type: "number",
          description: "For Image or Audio TTS: minimum Artificial Analysis Arena Elo score (e.g. 1030 or 1100).",
        },
        engine: {
          type: "string",
          enum: ["llama.cpp", "SGLang", "diffusers", "sd.cpp", "vLLM", "vLLM 0.35.0", "vLLM v0.35.0", "vllm", "PyTorch", "PyTorch cu128", "PyTorch cu126", "PyTorch 2.8.0 + Transformers", "transformers"],
          description: "Restrict to one serving engine. Matches case-insensitive substrings such as 'vLLM', 'PyTorch', 'llama.cpp', 'SGLang', 'diffusers', or 'sd.cpp'.",
        },
        est_hours: {
          type: "number",
          minimum: 0.01,
          description: "Optional workload duration in hours to estimate total run cost and output volume.",
        },
        est_output_tokens_m: {
          type: "number",
          minimum: 0.01,
          description: "For LLM: optional workload size in millions of output tokens to estimate wall-clock hours and total USD.",
        },
        est_images: {
          type: "number",
          minimum: 1,
          description: "For Image: optional number of 1024x1024 images to estimate wall-clock hours and total USD.",
        },
        est_video_minutes: {
          type: "number",
          minimum: 0.1,
          description: "For Video: optional minutes of generated video to estimate clips, wall-clock hours, and total USD.",
        },
        est_audio_hours: {
          type: "number",
          minimum: 0.1,
          description: "For Audio: optional hours of generated audio to estimate wall-clock hours and total USD.",
        },
        est_embed_tokens_m: {
          type: "number",
          minimum: 0.01,
          description: "For Jina embeddings: optional workload size in millions of input tokens to estimate wall-clock hours and total USD.",
        },
        est_rerank_pairs_m: {
          type: "number",
          minimum: 0.01,
          description: "For Jina reranker: optional workload size in millions of query-document pairs to estimate wall-clock hours and total USD.",
        },
        est_ocr_pages: {
          type: "number",
          minimum: 1,
          description: "For Jina OCR: optional number of document pages to estimate wall-clock hours and total USD.",
        },
        est_decisions_m: {
          type: "number",
          minimum: 0.01,
          description: "For Jina decision: optional workload size in millions of decisions to estimate wall-clock hours and total USD.",
        },
        pareto_only: {
          type: "boolean",
          description: "Keep only non-dominated Pareto frontier configurations. Defaults to true when optimize_for='pareto', false otherwise.",
        },
        limit: {
          type: "integer",
          minimum: 1,
          maximum: 50,
          description: "Maximum configurations to return. Default: 8.",
        },
      },
      additionalProperties: false,
    },
  },
  {
    name: "get_recipe",
    description:
      "Return a complete, self-contained, secret-free GCP deployment recipe for a recipe_id across LLM, Image, Video, Audio, or Jina AI recipes (no need to clone any repo). All account-specific values use explicit $ENV_VAR placeholders ($GCP_PROJECT, $GCP_ZONE, $VM_NAME, $GCP_WEIGHTS_BUCKET, $GCP_LLAMA_IMAGE) with a structured required_env_vars checklist.",
    inputSchema: {
      type: "object",
      properties: {
        recipe_id: {
          type: "string",
          description: "Exact recipe ID from recommend_model (e.g. 'g4-half-flashnext-iq1s', 'g4-full-ds41-flash', 'g4-full-img-qwen-image-2.1-turbo', 'g4-quarter-jina-embed-v51-nano-merged', 'g4-full-jina-ocr-v1-fastmtp', 'g4-full-jina-decision-v1-nvfp4').",
        },
        billing: {
          type: "string",
          enum: ["FLEX_START", "STANDARD", "SPOT"],
          description: "Override GCE VM provisioning model (defaults to the lowest-priced mode: SPOT where available, otherwise FLEX_START on G4 or STANDARD elsewhere).",
        },
        port: {
          type: "integer",
          minimum: 1,
          maximum: 65535,
          description: "Server HTTP port for LLM recipes. Default: 8080.",
        },
      },
      required: ["recipe_id"],
      additionalProperties: false,
    },
  },
];

const RESOURCES = [
  {
    uri: "lbhp://catalog",
    name: "GCP GPU Serving Catalog (JSON)",
    description: "Sanitized live catalog.json covering all verified LLM, Image, Video, Audio/TTS, and Jina AI configs.",
    mimeType: "application/json",
  },
  {
    uri: "lbhp://frontier/llm",
    name: "LLM Intelligence Pareto Frontier (Markdown)",
    description: "Compact summary of the current AA Index v5.0 vs $/M output tokens frontier on GCP.",
    mimeType: "text/markdown",
  },
  {
    uri: "lbhp://frontier/jina",
    name: "Jina AI Pareto Frontier (Markdown)",
    description: "Compact per-task summary of the Jina embeddings, reranker, OCR, and decision frontiers on GCP.",
    mimeType: "text/markdown",
  },
];

// Sanitize any account-specific GCP identifiers generically (zero hardcoded project/bucket literals)
function sanitizeText(s: string): string {
  return s
    .replace(/[a-z0-9-]+-docker\.pkg\.dev\/[^/\s"']+\/[^/\s"']+\/[^\s"']+/g, "${GCP_LLAMA_IMAGE}")
    .replace(/\b\d{10,14}-compute@developer\.gserviceaccount\.com\b/g, "${GCP_SERVICE_ACCOUNT}")
    .replace(/gs:\/\/[a-z0-9._-]+-weights\b/g, "gs://${GCP_WEIGHTS_BUCKET}");
}

const CATALOG_MEMO_MS = 60_000;
let catalogMemo: { at: number; data: any } | null = null;

async function fetchCatalog(env: Env): Promise<any> {
  if (catalogMemo && Date.now() - catalogMemo.at < CATALOG_MEMO_MS) {
    return catalogMemo.data;
  }
  const res = await fetch(env.CATALOG_URL, {
    cf: { cacheEverything: true, cacheTtl: 300 },
    headers: { "User-Agent": `lbhp-mcp/${pkg.version}` },
  });
  if (!res.ok) throw new Error(`Failed to fetch catalog.json: HTTP ${res.status}`);
  const data = await res.json();
  catalogMemo = { at: Date.now(), data };
  return data;
}

function getHourly(m: any, pricing: string): number {
  if (pricing === "ondemand") return m.usd_hr_ondemand;
  if (pricing === "flex") return m.usd_hr_flex ?? m.usd_hr_ondemand;
  if (pricing === "spot") return m.usd_hr_spot ?? m.usd_hr_ondemand;
  return m.best_usd_hr;
}

function priceModeFor(m: any, pricing: string): string {
  if (pricing === "ondemand") return "on-demand";
  if (pricing === "flex") return m.usd_hr_flex != null ? "flex-start" : (m.deploy_type === "cloudrun" ? "serverless" : "on-demand");
  if (pricing === "spot") return m.usd_hr_spot != null ? "spot" : (m.deploy_type === "cloudrun" ? "serverless" : "on-demand");
  return m.best_price_mode || "on-demand";
}

function getDecode(r: any, thinking: string): number {
  if (thinking === "on") return r.decode_thinking_on_tps ?? r.decode_thinking_off_tps ?? 0;
  return r.decode_thinking_off_tps ?? r.decode_thinking_on_tps ?? 0;
}

function getCost(modality: string, r: any, m: any, pricing: string, thinking: string): number {
  const hr = getHourly(m, pricing);
  if (modality === "llm") {
    const tps = getDecode(r, thinking);
    return tps > 0 ? +(hr / ((tps * 3600) / 1e6)).toFixed(2) : 999;
  }
  if (modality === "jina") {
    const divisor = r.cost_divisor || (r.task === "ocr" ? 1000 : 1000000);
    const unitsPerHr = ((r.throughput_val || 0) * 3600) / divisor;
    return unitsPerHr > 0 ? +(hr / unitsPerHr).toFixed(4) : 999;
  }
  if (modality === "image") return +(hr / (r.imgs_per_hr / 1000)).toFixed(2);
  if (modality === "video") return +(hr / r.vid_min_per_hr).toFixed(3);
  return +(hr / r.rtf).toFixed(4);
}

function getQuality(modality: string, r: any): number | null {
  if (modality === "llm") return r.aa_v5 ?? null;
  if (modality === "jina") return r.quality_score ?? null;
  if (modality === "image") return r.elo ?? null;
  if (modality === "video") return r.quality_tier ?? null;
  return r.elo ?? r.rtf ?? null;
}

function modalityList(cat: any, modality: string): any[] {
  if (modality === "llm") return cat.recipes || [];
  if (modality === "jina") return cat.jina || [];
  return (cat.media && cat.media[modality]) || [];
}

function handleListGpus(cat: any, args: any) {
  const modality = args?.modality || "llm";
  const pricing = args?.pricing || "best";
  const items = modalityList(cat, modality);
  const tiers = Object.entries(cat.machines)
    .filter(([k]) => items.some((r: any) => r.machine_key === k))
    .map(([k, m]: [string, any]) => {
      const sub = items.filter((r: any) => r.machine_key === k);
      const hr = getHourly(m, pricing);
      let ceiling: Record<string, any> = {};
      if (modality === "llm") {
        const best = [...sub].sort((a, b) => (b.aa_v5 ?? -1) - (a.aa_v5 ?? -1))[0];
        ceiling = {
          peak_aa_v5: best?.aa_v5 ?? null,
          strongest_model: best?.model,
          peak_decode_tps: Math.max(...sub.map((r: any) => getDecode(r, "off"))),
          max_ctx: Math.max(...sub.map((r: any) => r.ctx || 0)),
        };
      } else if (modality === "image") {
        const best = [...sub].sort((a, b) => (b.elo ?? 0) - (a.elo ?? 0))[0];
        ceiling = {
          peak_aa_elo: best?.elo,
          strongest_model: best?.model,
          fastest_sec_per_img: Math.min(...sub.map((r: any) => r.sec_per_img)),
        };
      } else if (modality === "video") {
        ceiling = {
          fastest_sec_per_5s_clip: Math.min(...sub.map((r: any) => r.sec_per_clip)),
          lowest_usd_per_min: Math.min(...sub.map((r: any) => getCost("video", r, m, pricing, "off"))),
          models: [...new Set(sub.map((r: any) => r.model))],
        };
      } else if (modality === "jina") {
        const taskOrder = ["embedding", "reranker", "ocr", "decision"];
        const bestByTask: Record<string, any> = {};
        for (const t of taskOrder) {
          const subT = sub.filter((r: any) => r.task === t);
          if (!subT.length) {
            bestByTask[t] = null;
            continue;
          }
          const cheapest = [...subT].sort((a, b) =>
            getCost("jina", a, m, pricing, "off") - getCost("jina", b, m, pricing, "off")
            || (b.throughput_val || 0) - (a.throughput_val || 0)
          )[0];
          bestByTask[t] = {
            recipe_id: cheapest.id,
            model: cheapest.model,
            throughput: cheapest.throughput_val,
            throughput_unit: cheapest.throughput_unit,
            unit_cost: getCost("jina", cheapest, m, pricing, "off"),
            cost_unit: cheapest.cost_unit,
          };
        }
        ceiling = {
          models_supported: [...new Set(sub.map((r: any) => r.model))],
          tasks_supported: taskOrder.filter((t) => sub.some((r: any) => r.task === t)),
          best_by_task: bestByTask,
        };
      } else {
        ceiling = {
          peak_speech_elo: Math.max(...sub.map((r: any) => r.elo || 0)),
          peak_rtf: Math.max(...sub.map((r: any) => r.rtf || 0)),
          models: [...new Set(sub.map((r: any) => r.model))],
        };
      }
      return {
        tier_id: k,
        gpu_name: m.gpu_name,
        gcp_sku: m.gcp_sku,
        deploy_type: m.deploy_type,
        vram_gb: m.vram_gb,
        ram_gb: m.ram_gb,
        bandwidth_gbs: m.bandwidth_gbs,
        usd_hr_selected: hr,
        price_mode_selected: priceModeFor(m, pricing),
        usd_hr_ondemand: m.usd_hr_ondemand,
        usd_hr_flex: m.usd_hr_flex,
        usd_hr_spot: m.usd_hr_spot,
        configs_measured: sub.length,
        ...ceiling,
      };
    });

  const basis = pricing === "best" ? "lowest available GCP rate per machine config (Spot where available, Flex-Start/on-demand otherwise, Cloud Run active rate)" : pricing;
  return {
    modality,
    pricing_basis: `${basis} (us-central1)`,
    tiers,
  };
}

function buildCostEstimation(modality: string, r: any, m: any, thinking: string, args: any) {
  const hrBest = m.best_usd_hr;
  const hrOd = m.usd_hr_ondemand;
  const hrSpot = m.usd_hr_spot ?? null;
  const bestMode = m.best_price_mode || (m.usd_hr_flex ? "flex-start" : m.deploy_type === "cloudrun" ? "serverless" : "on-demand");

  if (modality === "jina") {
    const costBest = getCost("jina", r, m, "best", thinking);
    const costOd = getCost("jina", r, m, "ondemand", thinking);
    const costSpot = hrSpot != null ? getCost("jina", r, m, "spot", thinking) : null;
    const unitsPerHr = +((r.throughput_val || 0) * 3600).toFixed(2);
    const est: Record<string, any> = {
      hourly_usd: {
        best: +hrBest.toFixed(3),
        best_mode: bestMode,
        ondemand: +hrOd.toFixed(3),
        spot: hrSpot != null ? +hrSpot.toFixed(3) : null,
      },
      unit_label: r.cost_unit,
      unit_cost: {
        unit: r.cost_unit,
        best: costBest,
        ondemand: costOd,
        spot: costSpot,
      },
      unit_cost_best: costBest,
      unit_cost_ondemand: costOd,
      unit_cost_spot: costSpot,
      per_1h_run: {
        units_per_hr: unitsPerHr,
        unit: r.throughput_unit,
        usd_best: +hrBest.toFixed(2),
        usd_ondemand: +hrOd.toFixed(2),
        usd_spot: hrSpot != null ? +hrSpot.toFixed(2) : null,
      },
    };
    const workloadTargets: Array<{ arg: string; mult: number; label: string }> = [
      { arg: "est_embed_tokens_m", mult: 1e6, label: "tokens" },
      { arg: "est_rerank_pairs_m", mult: 1e6, label: "pairs" },
      { arg: "est_ocr_pages", mult: 1, label: "pages" },
      { arg: "est_decisions_m", mult: 1e6, label: "decisions" },
    ];
    for (const wt of workloadTargets) {
      const val = args?.[wt.arg];
      if (val && unitsPerHr > 0) {
        const targetUnits = +(val * wt.mult).toFixed(2);
        const hrs = targetUnits / unitsPerHr;
        est.workload_estimate = {
          input: wt.arg,
          target_units: targetUnits,
          unit: wt.label,
          est_wall_hours: +hrs.toFixed(2),
          total_usd_best: +(hrs * hrBest).toFixed(2),
          total_usd_ondemand: +(hrs * hrOd).toFixed(2),
          total_usd_spot: hrSpot != null ? +(hrs * hrSpot).toFixed(2) : null,
        };
        break;
      }
    }
    if (args?.est_hours) {
      const h = args.est_hours;
      est.duration_estimate = {
        duration_hours: h,
        est_units: +(unitsPerHr * h).toFixed(2),
        unit: r.throughput_unit,
        total_usd_best: +(h * hrBest).toFixed(2),
        total_usd_ondemand: +(h * hrOd).toFixed(2),
        total_usd_spot: hrSpot != null ? +(h * hrSpot).toFixed(2) : null,
      };
    }
    return est;
  }

  const unitLabel =
    modality === "llm" ? "usd_per_1m_output_tokens"
    : modality === "image" ? "usd_per_1k_images_1024px"
    : modality === "video" ? "usd_per_min_video"
    : "usd_per_hr_audio";

  const est: Record<string, any> = {
    hourly_usd: {
      best: +hrBest.toFixed(3),
      best_mode: bestMode,
      ondemand: +hrOd.toFixed(3),
      spot: hrSpot != null ? +hrSpot.toFixed(3) : null,
    },
    unit_cost: {
      unit: unitLabel,
      best: getCost(modality, r, m, "best", thinking),
      ondemand: getCost(modality, r, m, "ondemand", thinking),
      spot: hrSpot != null ? getCost(modality, r, m, "spot", thinking) : null,
    },
  };

  // Standard 1-hour run output + cost summary
  if (modality === "llm") {
    const tps = getDecode(r, thinking);
    const mTokPerHr = tps > 0 ? +((tps * 3600) / 1e6).toFixed(3) : 0;
    est.per_1h_run = { output_tokens_m: mTokPerHr, usd_best: +hrBest.toFixed(2), usd_spot: hrSpot != null ? +hrSpot.toFixed(2) : null };
    if (args?.est_output_tokens_m && tps > 0) {
      const hrs = args.est_output_tokens_m / mTokPerHr;
      est.workload_estimate = {
        target_output_tokens_m: args.est_output_tokens_m,
        est_wall_hours: +hrs.toFixed(2),
        total_usd_best: +(hrs * hrBest).toFixed(2),
        total_usd_ondemand: +(hrs * hrOd).toFixed(2),
        total_usd_spot: hrSpot != null ? +(hrs * hrSpot).toFixed(2) : null,
      };
    }
  } else if (modality === "image") {
    est.per_1h_run = { images_1024px: Math.round(r.imgs_per_hr), usd_best: +hrBest.toFixed(2), usd_spot: hrSpot != null ? +hrSpot.toFixed(2) : null };
    if (args?.est_images && r.imgs_per_hr > 0) {
      const hrs = args.est_images / r.imgs_per_hr;
      est.workload_estimate = {
        target_images_1024px: args.est_images,
        est_wall_hours: +hrs.toFixed(2),
        total_usd_best: +(hrs * hrBest).toFixed(2),
        total_usd_ondemand: +(hrs * hrOd).toFixed(2),
        total_usd_spot: hrSpot != null ? +(hrs * hrSpot).toFixed(2) : null,
      };
    }
  } else if (modality === "video") {
    est.per_1h_run = { clips_5s: +r.clips_per_hr.toFixed(1), video_minutes: +r.vid_min_per_hr.toFixed(2), usd_best: +hrBest.toFixed(2), usd_spot: hrSpot != null ? +hrSpot.toFixed(2) : null };
    if (args?.est_video_minutes && r.vid_min_per_hr > 0) {
      const hrs = args.est_video_minutes / r.vid_min_per_hr;
      est.workload_estimate = {
        target_video_minutes: args.est_video_minutes,
        est_clips_5s: Math.ceil((args.est_video_minutes * 60) / (r.clip_sec || 5.06)),
        est_wall_hours: +hrs.toFixed(2),
        total_usd_best: +(hrs * hrBest).toFixed(2),
        total_usd_ondemand: +(hrs * hrOd).toFixed(2),
        total_usd_spot: hrSpot != null ? +(hrs * hrSpot).toFixed(2) : null,
      };
    }
  } else {
    est.per_1h_run = { generated_audio_hours: +r.rtf.toFixed(2), usd_best: +hrBest.toFixed(2), usd_spot: hrSpot != null ? +hrSpot.toFixed(2) : null };
    if (args?.est_audio_hours && r.rtf > 0) {
      const hrs = args.est_audio_hours / r.rtf;
      est.workload_estimate = {
        target_audio_hours: args.est_audio_hours,
        est_wall_hours: +hrs.toFixed(2),
        total_usd_best: +(hrs * hrBest).toFixed(2),
        total_usd_ondemand: +(hrs * hrOd).toFixed(2),
        total_usd_spot: hrSpot != null ? +(hrs * hrSpot).toFixed(2) : null,
      };
    }
  }

  if (args?.est_hours) {
    const h = args.est_hours;
    const byHours: Record<string, any> = {
      duration_hours: h,
      total_usd_best: +(h * hrBest).toFixed(2),
      total_usd_ondemand: +(h * hrOd).toFixed(2),
      total_usd_spot: hrSpot != null ? +(h * hrSpot).toFixed(2) : null,
    };
    if (modality === "llm") byHours.est_output_tokens_m = +((getDecode(r, thinking) * 3600 * h) / 1e6).toFixed(2);
    else if (modality === "image") byHours.est_images_1024px = Math.round(r.imgs_per_hr * h);
    else if (modality === "video") byHours.est_video_minutes = +(r.vid_min_per_hr * h).toFixed(2);
    else byHours.est_audio_hours = +(r.rtf * h).toFixed(2);
    est.duration_estimate = byHours;
  }

  return est;
}

function getSpeedMetric(modality: string, r: any, thinking: string): number {
  if (modality === "llm") return getDecode(r, thinking);
  if (modality === "jina") return r.throughput_val || 0;
  if (modality === "image") return r.imgs_per_hr || 0;
  if (modality === "video") return r.clips_per_hr || 0;
  return r.rtf || 0;
}

function handleRecommendModel(cat: any, args: any) {
  const task = args?.task || null;
  const jinaTaskFromPreset =
    task === "embedding" ? "embedding"
    : task === "reranking" ? "reranker"
    : task === "ocr" ? "ocr"
    : task === "decision" ? "decision"
    : null;
  const jinaTask = args?.jina_task || jinaTaskFromPreset;
  // Infer modality & smart defaults from task preset if caller omitted them
  let modality = args?.modality || (
    jinaTaskFromPreset ? "jina"
    : task === "image_gen" || task === "image_edit" ? "image"
    : task === "video_gen" || task === "video_i2v" ? "video"
    : task === "tts" || task === "voice_clone" || task === "music" ? "audio"
    : jinaTask ? "jina"
    : "llm"
  );
  const pricing = args?.pricing || "best";
  const thinking = args?.thinking || ((task === "coding" || task === "reasoning") ? "on" : "off");
  const optimizeFor = args?.optimize_for || (
    task === "long_context" ? "context"
    : task === "batch_throughput" ? "cost"
    : (task === "coding" || task === "reasoning") ? "quality"
    : "pareto"
  );
  const paretoOnly = args?.pareto_only !== undefined ? Boolean(args.pareto_only) : optimizeFor === "pareto";
  const limit = Math.min(50, Math.max(1, args?.limit ?? 8));
  const gpuFilter = args?.gpu ? String(args.gpu).toLowerCase() : null;

  const needsVision = args?.needs_vision ?? (task === "vision");
  const needsEdit = args?.needs_edit ?? (task === "image_edit");
  const needsI2v = args?.needs_i2v ?? (task === "video_i2v");
  const needsClone = args?.needs_clone ?? (task === "voice_clone");
  const audioType = args?.audio_type ?? (task === "music" ? "music" : (task === "tts" || task === "voice_clone") ? "tts" : null);
  const minCtx = args?.min_ctx ?? (task === "long_context" ? 262144 : null);

  let items = modalityList(cat, modality).filter((r: any) => {
    const m = cat.machines[r.machine_key];
    if (!m) return false;
    if (gpuFilter) {
      const hay = `${r.machine_key} ${m.gpu_name} ${m.gcp_sku} ${m.gcp_short}`.toLowerCase();
      if (!hay.includes(gpuFilter)) return false;
    }
    if (args?.max_vram_gb != null && (m.vram_gb || 0) > args.max_vram_gb) return false;
    if (args?.max_usd_hr != null && getHourly(m, pricing) > args.max_usd_hr) return false;
    if (args?.serverless_only && m.deploy_type !== "cloudrun") return false;
    if (args?.engine && !String(r.engine || "").toLowerCase().includes(String(args.engine).toLowerCase())) return false;

    if (modality === "llm") {
      if (needsVision && !r.vision) return false;
      if (minCtx != null && (r.ctx || 0) < minCtx) return false;
      if (args?.min_aa_v5 != null && (r.aa_v5 ?? -1) < args.min_aa_v5) return false;
      if (args?.min_decode_tps != null && getDecode(r, thinking) < args.min_decode_tps) return false;
    } else if (modality === "image") {
      if (needsEdit && !r.edit) return false;
      if (args?.min_elo != null && (r.elo ?? -1) < args.min_elo) return false;
    } else if (modality === "video") {
      if (needsI2v && !r.i2v) return false;
    } else if (modality === "audio") {
      if (audioType && r.sub !== audioType) return false;
      if (needsClone && !r.clone) return false;
      if (args?.min_elo != null && (r.elo ?? -1) < args.min_elo) return false;
    } else if (modality === "jina") {
      if (jinaTask && r.task !== jinaTask) return false;
    }
    return true;
  });

  // Compute Pareto frontier on (min cost, max quality)
  const withScores = items.map((r: any) => {
    const m = cat.machines[r.machine_key];
    const cost = getCost(modality, r, m, pricing, thinking);
    const quality = getQuality(modality, r);
    const speed = getSpeedMetric(modality, r, thinking);
    return { r, m, cost, quality, speed };
  });

  const frontierIds = new Set<string>();
  if (modality === "jina") {
    // Never compare Pareto across different Jina tasks.
    const byTask = new Map<string, typeof withScores>();
    for (const x of withScores) {
      const t = jinaTask || x.r.task;
      if (!byTask.has(t)) byTask.set(t, []);
      byTask.get(t)!.push(x);
    }
    for (const [, group] of byTask) {
      for (const a of group) {
        const aq = a.quality ?? -Infinity;
        const at = a.speed || 0;
        const dominated = group.some((b) => {
          if (b.r.id === a.r.id) return false;
          const bq = b.quality ?? -Infinity;
          const bt = b.speed || 0;
          return b.cost <= a.cost && bq >= aq && bt >= at && (b.cost < a.cost || bq > aq || bt > at);
        });
        if (!dominated) frontierIds.add(a.r.id);
      }
    }
  } else {
    const rated = withScores.filter((x) => x.quality != null).sort((a, b) => a.cost - b.cost || (b.quality! - a.quality!));
    let bestQ = -Infinity;
    for (const x of rated) {
      if (x.quality! > bestQ) {
        frontierIds.add(x.r.id);
        bestQ = x.quality!;
      }
    }
  }

  let selected = paretoOnly && frontierIds.size > 0
    ? withScores.filter((x) => frontierIds.has(x.r.id))
    : withScores;

  const jinaTaskOrder = ["embedding", "reranker", "ocr", "decision"];
  if (modality === "jina" && !jinaTask) {
    selected.sort((a, b) =>
      jinaTaskOrder.indexOf(a.r.task) - jinaTaskOrder.indexOf(b.r.task)
      || a.cost - b.cost
      || (b.quality ?? -1) - (a.quality ?? -1)
    );
  } else if (optimizeFor === "speed") {
    selected.sort((a, b) => b.speed - a.speed || a.cost - b.cost);
  } else if (optimizeFor === "cost") {
    selected.sort((a, b) => a.cost - b.cost || (b.quality ?? -1) - (a.quality ?? -1));
  } else if (optimizeFor === "context" && modality === "llm") {
    selected.sort((a, b) => (b.r.ctx || 0) - (a.r.ctx || 0) || (b.quality ?? -1) - (a.quality ?? -1) || a.cost - b.cost);
  } else if (optimizeFor === "balanced") {
    const maxQ = Math.max(1, ...selected.map((x) => x.quality ?? 0));
    const maxS = Math.max(1, ...selected.map((x) => x.speed || 0));
    const minC = Math.max(0.001, Math.min(...selected.map((x) => x.cost || 999)));
    const bal = (x: any) => 0.45 * ((x.quality ?? 0) / maxQ) + 0.30 * (x.speed / maxS) + 0.25 * (minC / Math.max(minC, x.cost));
    selected.sort((a, b) => bal(b) - bal(a));
  } else if (task === "coding" && modality === "llm") {
    const codeScore = (x: any) => x.r.deepswe ?? (x.r.swe_v != null ? x.r.swe_v * 0.72 : (x.quality ?? -1) * 2.2);
    selected.sort((a, b) => codeScore(b) - codeScore(a) || a.cost - b.cost);
  } else {
    // pareto & quality: highest quality first, tie-break by lowest cost
    selected.sort((a, b) => (b.quality ?? -1) - (a.quality ?? -1) || a.cost - b.cost);
  }
  selected = selected.slice(0, limit);

  const costUnit =
    modality === "llm" ? "usd_per_1m_out_tokens"
    : modality === "jina" ? "unit_cost"
    : modality === "image" ? "usd_per_1k_images_1024px"
    : modality === "video" ? "usd_per_min_video"
    : "usd_per_hr_audio";

  const results = selected.map(({ r, m, cost }) => {
    const base: Record<string, any> = {
      recipe_id: r.id,
      pareto: frontierIds.has(r.id),
      model: r.model,
      gpu: m.gpu_name,
      gcp_sku: m.gcp_sku,
      deploy_type: m.deploy_type,
      vram_gb: m.vram_gb,
      engine: r.engine,
      usd_hr: getHourly(m, pricing),
      price_mode: priceModeFor(m, pricing),
      [costUnit]: cost,
    };
    if (modality === "jina") {
      base.task = r.task;
      base.hf_id = r.hf_id;
      base.params = r.params;
      base.dtype = r.dtype;
      base.optimization = r.optimization;
      base.ctx = r.ctx;
      base.quality_metric = r.quality_metric;
      base.quality_score = r.quality_score;
      base.quality_secondary = r.quality_secondary;
      base.concurrency = r.concurrency;
      base.throughput_val = r.throughput_val;
      base.throughput_unit = r.throughput_unit;
      base.throughput_short = r.throughput_short;
      base.latency_p50_ms = r.latency_p50_ms;
      base.peak_vram_gib = r.peak_vram_gib;
      base.cost_unit = r.cost_unit;
      base.cost_unit_label = r.cost_unit_label;
      base.cost_divisor = r.cost_divisor;
      base[r.cost_unit] = cost;
      base.unit_cost_best = getCost("jina", r, m, "best", thinking);
      base.unit_cost_ondemand = getCost("jina", r, m, "ondemand", thinking);
      base.unit_cost_flex = m.usd_hr_flex != null ? getCost("jina", r, m, "flex", thinking) : null;
      base.unit_cost_spot = m.usd_hr_spot != null ? getCost("jina", r, m, "spot", thinking) : null;
      base.metrics = r.metrics;
    } else if (modality === "llm") {
      base.aa_v5 = r.aa_v5;
      base.swe_verified = r.swe_v;
      base.deepswe = r.deepswe;
      base.vision = r.vision;
      base.quant = r.quant;
      base.speculation = r.speculation;
      base.ctx = r.ctx;
      base.decode_tps_on = r.decode_thinking_on_tps;
      base.decode_tps_off = r.decode_thinking_off_tps;
      base.prefill_tps = r.prefill_short_tps;
    } else if (modality === "image") {
      base.aa_image_elo = r.elo;
      base.edit_i2i = r.edit;
      base.resolution = r.resolution;
      base.steps = r.steps;
      base.sec_per_img = r.sec_per_img;
      base.imgs_per_hr = r.imgs_per_hr;
      base.peak_vram_gib = r.peak_vram_gib;
    } else if (modality === "video") {
      base.resolution = r.resolution;
      base.fps = r.fps;
      base.i2v = r.i2v;
      base.sec_per_5s_clip = r.sec_per_clip;
      base.clips_per_hr = r.clips_per_hr;
      base.peak_vram_gib = r.peak_vram_gib;
    } else {
      base.type = r.sub;
      base.speech_elo = r.elo;
      base.voice_clone = r.clone;
      base.rtf = r.rtf;
      base.usd_per_1m_chars = r.usd_per_1m_chars_best;
      base.peak_vram_gib = r.peak_vram_gib;
    }
    base.cost_estimation = buildCostEstimation(modality, r, m, thinking, args);
    return base;
  });

  return {
    modality,
    task,
    optimize_for: optimizeFor,
    pricing,
    ...(modality === "jina" ? { jina_task: jinaTask } : {}),
    thinking: modality === "llm" ? thinking : undefined,
    pareto_only: paretoOnly,
    matched_total: items.length,
    returned: results.length,
    results,
    next_step: "Call get_recipe(recipe_id) to get self-contained provisioning, serving, and teardown commands. Delete the VM or Cloud Run service as soon as the task or probe ends.",
  };
}

function buildSelfContainedVmProvision(m: any, tier: string, billing: string, modelsSpec: string | null, isMedia: boolean, engine?: string, isJina = false, ghcrImage?: string | null): string {
  const isGrid = tier === "g4-quarter" || tier === "g4-half";
  const isG4Full = tier === "g4-full";
  const machine =
    tier === "t4" ? "n1-standard-4"
    : tier === "l4" ? "g2-standard-8"
    : tier === "g4-quarter" ? "g4-standard-12"
    : tier === "g4-half" ? "g4-standard-24"
    : tier === "g4-full" ? "g4-standard-48"
    : "a2-highgpu-1g";

  const accelFlag = tier === "t4" ? "  --accelerator=type=nvidia-tesla-t4,count=1 \\\n" : "";
  const imgFlags = isGrid
    ? "  --image-family=ubuntu-2404-lts-amd64 --image-project=ubuntu-os-cloud \\\n"
    : "  --image-family=common-cu129-ubuntu-2404-nvidia-580 --image-project=deeplearning-platform-release \\\n  --metadata=install-nvidia-driver=True \\\n";
  const diskType = (isGrid || isG4Full) ? "hyperdisk-balanced" : "pd-balanced";
  const diskSize = isG4Full ? "150GB" : "250GB";
  const nvmeFlags = isG4Full
    ? "  --local-ssd=interface=NVME --local-ssd=interface=NVME --local-ssd=interface=NVME --local-ssd=interface=NVME \\\n"
    : "";
  const provFlags =
    billing === "FLEX_START"
      ? "  --provisioning-model=FLEX_START --max-run-duration=${MAX_RUN:-4h} --instance-termination-action=DELETE --no-restart-on-failure \\\n"
      : billing === "SPOT"
      ? "  --provisioning-model=SPOT --instance-termination-action=STOP --no-restart-on-failure \\\n"
      : "  --restart-on-failure \\\n";

  const engineLower = String(engine || "").toLowerCase();
  const isJinaLlamaCpp = isJina && engineLower.includes("llama.cpp");
  const llamaBuildPkgs = isJinaLlamaCpp ? " cmake ninja-build git build-essential libcurl4-openssl-dev" : "";

  const driverBlock = isGrid
    ? [
        `apt-get update -qq && apt-get install -y -qq build-essential linux-headers-$(uname -r) python3-pip python3-venv python3-dev curl jq pkg-config libglvnd-dev libsndfile1 ffmpeg${llamaBuildPkgs} >/dev/null`,
        `gcloud storage cp ${GRID_DRIVER_GCS} /tmp/grid.run && chmod +x /tmp/grid.run && /tmp/grid.run -s --no-questions --dkms && rm -f /tmp/grid.run`,
        "pip3 install --break-system-packages --ignore-installed -q nvidia-cuda-runtime-cu12 nvidia-cublas-cu12 huggingface_hub",
        `python3 -c 'import nvidia.cuda_runtime, nvidia.cublas, os; print(os.path.join(nvidia.cuda_runtime.__path__[0],"lib")+"\\n"+os.path.join(nvidia.cublas.__path__[0],"lib"))' > /etc/ld.so.conf.d/nvidia-pip-cu12.conf && ldconfig`,
      ].join("\n")
    : [
        "if nvidia-smi --query-gpu=ecc.mode.current --format=csv,noheader 2>/dev/null | grep -qi Enabled; then nvidia-smi -e 0 && reboot && exit 0; fi",
        `apt-get update -qq && apt-get install -y -qq python3-pip python3-venv python3-dev curl jq mdadm ffmpeg libsndfile1 espeak-ng${llamaBuildPkgs} >/dev/null`,
        "pip3 install --break-system-packages --ignore-installed -q huggingface_hub || pip3 install -q huggingface_hub",
      ].join("\n");

  const nvmeBlock = isG4Full
    ? [
        "SCRATCH=(/dev/disk/by-id/google-local-nvme-ssd-*)",
        "mdadm --create /dev/md0 --level=0 --raid-devices=${#SCRATCH[@]} \"${SCRATCH[@]}\" --force && mkfs.ext4 -F /dev/md0 && mkdir -p /mnt/nvme && mount -o discard,defaults,noatime /dev/md0 /mnt/nvme",
        "BASE=/mnt/nvme",
      ].join("\n")
    : "BASE=/opt";

  const sdUrl = tier === "t4" ? SDCPP_OLDER_URL : SDCPP_NEWER_URL;
  const hasNanbeigeDflash2 = Boolean(modelsSpec && modelsSpec.includes("Nanbeige4.3-3B-Dflash2"));
  const jinaVllmDocker = isJina && engineLower.includes("vllm");
  const jinaTorchTag = engineLower.includes("cu126") ? "cu126" : "cu128";
  const runtimeBlock = engine === "sd.cpp"
    ? [
        "mkdir -p $BASE/hf_cache /opt/sdcpp && ln -sfn $BASE/hf_cache /opt/hf_cache",
        `curl -sL ${sdUrl} -o /opt/sdcpp.tar.gz && tar -xzf /opt/sdcpp.tar.gz -C /opt/sdcpp --strip-components=1 && rm -f /opt/sdcpp.tar.gz`,
        "chmod +x /opt/sdcpp/sd-cli && ln -sf /opt/sdcpp/sd-cli /usr/local/bin/sd-cli",
      ].join("\n")
    : isJina
    ? (jinaVllmDocker
        ? [
            "mkdir -p $BASE/hf_cache /opt/hf_cache /opt/jina && ln -sfn $BASE/hf_cache /opt/hf_cache",
            "apt-get update -qq && apt-get install -y -qq ca-certificates curl gnupg >/dev/null",
            "if ! command -v docker >/dev/null 2>&1; then curl -fsSL https://get.docker.com | sh; fi",
            "systemctl enable --now docker >/dev/null 2>&1 || true",
            "install -m 0755 -d /usr/share/keyrings",
            "curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | gpg --batch --yes --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg",
            "curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | sed 's#deb https://#deb [signed-by=/usr/share/keyrings/nvidia-container-toolkit-keyring.gpg] https://#' > /etc/apt/sources.list.d/nvidia-container-toolkit.list",
            "apt-get update -qq && apt-get install -y -qq nvidia-container-toolkit >/dev/null",
            "nvidia-ctk runtime configure --runtime=docker >/dev/null && systemctl restart docker",
          ].join("\n")
        : isJinaLlamaCpp
        ? [
            "mkdir -p $BASE/hf_cache && if [ \"$BASE/hf_cache\" != \"/opt/hf_cache\" ]; then ln -sfn $BASE/hf_cache /opt/hf_cache; fi",
          ].join("\n")
        : [
            "mkdir -p $BASE/hf_cache /opt/venv && ln -sfn $BASE/hf_cache /opt/hf_cache",
            "python3 -m venv /opt/venv",
            "/opt/venv/bin/pip install -q --upgrade pip",
            `/opt/venv/bin/pip install -q torch --index-url https://download.pytorch.org/whl/${jinaTorchTag}`,
            "/opt/venv/bin/pip install -q transformers accelerate safetensors huggingface_hub fastapi uvicorn pydantic pillow numpy httpx",
          ].join("\n"))
    : isMedia
    ? [
        "mkdir -p $BASE/hf_cache /opt/venv && ln -sfn $BASE/hf_cache /opt/hf_cache",
        "python3 -m venv /opt/venv",
        "/opt/venv/bin/pip install -q torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu128",
        '/opt/venv/bin/pip install -q "git+https://github.com/huggingface/diffusers.git" accelerate peft safetensors soundfile scipy imageio imageio-ffmpeg kokoro misaki chatterbox-tts omnivoice',
        '/opt/venv/bin/pip install -q --upgrade "git+https://github.com/huggingface/transformers.git" "tokenizers>=0.23.1" "huggingface_hub>=0.34.0"',
      ].join("\n")
    : [
        "mkdir -p $BASE/models /opt/llama && ln -sfn $BASE/models /opt/models_active",
        `curl -sL ${LLAMA_PORTABLE_URL} -o /opt/llama.tar.gz && tar -xzf /opt/llama.tar.gz -C /opt/llama --strip-components=1 && rm -f /opt/llama.tar.gz`,
        "chmod +x /opt/llama/llama-server /opt/llama/llama-cli /opt/llama/llama-quantize 2>/dev/null || true",
        modelsSpec
          ? `python3 -c 'import os; from huggingface_hub import snapshot_download; [snapshot_download(repo_id=s.split("|")[0], allow_patterns=s.split("|")[1].split(), local_dir=os.path.join(os.path.realpath("/opt/models_active"), s.split("|")[2])) for s in ${JSON.stringify(modelsSpec.replace(/^\$?'|'$/g, "").split("\\n"))} if s.strip()]'`
          : "",
        hasNanbeigeDflash2
          ? [
              "git clone --depth 1 https://github.com/ggml-org/llama.cpp.git /opt/llama-convert/llama.cpp",
              "pip3 install --break-system-packages -q torch safetensors sentencepiece transformers pyyaml numpy protobuf || pip3 install -q torch safetensors sentencepiece transformers pyyaml numpy protobuf",
              "pip3 install --break-system-packages -q -e /opt/llama-convert/llama.cpp/gguf-py || pip3 install -q -e /opt/llama-convert/llama.cpp/gguf-py",
              "python3 /opt/llama-convert/llama.cpp/convert_hf_to_gguf.py /opt/models_active/nanbeige43-3b-dflash2 --target-model-dir /opt/models_active/nanbeige43-3b-meta --outfile /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-BF16.gguf --outtype bf16",
              "/opt/llama/llama-quantize /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-BF16.gguf /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-Q4_K_M.gguf Q4_K_M",
              "rm -f /opt/models_active/nanbeige43-3b-dflash2/Nanbeige4.3-3B-DFlash2-BF16.gguf",
            ].join("\n")
          : "",
      ].filter(Boolean).join("\n");

  return `cat > startup.sh <<'EOF'
#!/bin/bash
set -euo pipefail
export DEBIAN_FRONTEND=noninteractive
${driverBlock}
${nvmeBlock}
${runtimeBlock}
touch /opt/ready
EOF

gcloud compute instances create "$VM_NAME" \\
  --project="$GCP_PROJECT" \\
  --zone="$GCP_ZONE" \\
  --machine-type=${machine} \\
${accelFlag}${provFlags}${imgFlags}  --boot-disk-size=${diskSize} --boot-disk-type=${diskType} \\
${nvmeFlags}  --maintenance-policy=TERMINATE --scopes=cloud-platform \\
  --metadata-from-file=startup-script=startup.sh`;
}

function buildSanitizedCloudRunYaml(r: any, m: any): string {
  const gpu = m.tier === "cr-half" ? "0.5" : "1";
  const cpu = m.tier === "cr-half" ? "10" : "20";
  const mem = m.tier === "cr-half" ? "40Gi" : "80Gi";
  const beta = gpu === "0.5" ? "\n    run.googleapis.com/launch-stage: BETA" : "";
  const isQwen4 = r.model === "Qwen4-35B-A3B";
  const specParts = (r.speculation || "none").split(" ");
  const specType = specParts[0];
  const specN = specParts.find((p: string) => p.startsWith("n="))?.slice(2);
  const extraEnvs = isQwen4
    ? `
        - name: MMPROJ
          value: /weights/models/qwen4-35b-a3b/mmproj-F16.gguf
        - name: SPEC_N
          value: '${specN || "2"}'
        - name: KV
          value: q8_0
        - name: FIT_TARGET
          value: '${gpu === "0.5" ? "768" : "1024"}'
        - name: UB
          value: '512'
        - name: NOMAP
          value: '1'
        - name: LAZY
          value: 'off'
        - name: EXTRA
          value: -ot per_layer_token_embd=CPU`
    : `
        - name: KV
          value: q4_0`;
  const modelVal = isQwen4
    ? "/weights/models/qwen4-35b-a3b/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf"
    : "/weights/models/...   # Stage GGUF into gs://${GCP_WEIGHTS_BUCKET} first";
  return `apiVersion: serving.knative.dev/v1
kind: Service
metadata:
  annotations:
    run.googleapis.com/ingress: all${beta}
  name: \${SERVICE_NAME}
spec:
  template:
    metadata:
      annotations:
        autoscaling.knative.dev/maxScale: '1'
        autoscaling.knative.dev/minScale: '0'
        run.googleapis.com/cpu-throttling: 'false'
        run.googleapis.com/execution-environment: gen2
        run.googleapis.com/gpu-zonal-redundancy-disabled: 'true'
    spec:
      containers:
      - image: \${GCP_LLAMA_IMAGE}
        ports:
        - containerPort: 8080
        env:
        - name: MODEL
          value: ${modelVal}
        - name: SPEC_TYPE
          value: '${specType}'${extraEnvs}
        resources:
          limits:
            cpu: '${cpu}'
            memory: ${mem}
            nvidia.com/gpu: '${gpu}'
        volumeMounts:
        - mountPath: /weights
          name: weights
      nodeSelector:
        run.googleapis.com/accelerator: nvidia-rtx-pro-6000
      volumes:
      - csi:
          driver: gcsfuse.run.googleapis.com
          readOnly: true
          volumeAttributes:
            bucketName: \${GCP_WEIGHTS_BUCKET}
        name: weights`;
}

function handleGetRecipe(cat: any, args: any, env: Env) {
  const rid = args?.recipe_id;
  if (!rid) throw new Error("recipe_id is required");

  let modality = "llm";
  let rec = (cat.recipes || []).find((x: any) => x.id === rid);
  if (!rec) {
    for (const mod of ["image", "video", "audio"]) {
      rec = ((cat.media && cat.media[mod]) || []).find((x: any) => x.id === rid);
      if (rec) { modality = mod; break; }
    }
  }
  if (!rec) {
    rec = (cat.jina || []).find((x: any) => x.id === rid);
    if (rec) modality = "jina";
  }
  if (!rec) {
    throw new Error(`Unknown recipe_id '${rid}'. Call recommend_model first to list valid recipe IDs.`);
  }

  const isJina = modality === "jina";
  const m = cat.machines[rec.machine_key];
  const port = args?.port ?? 8080;
  const billing = args?.billing || (m.best_price_mode === "spot" ? "SPOT" : m.best_price_mode === "flex-start" ? "FLEX_START" : "STANDARD");

  const requiredEnvVars: Array<{ name: string; required: boolean; example: string; description: string }> = [
    { name: "GCP_PROJECT", required: true, example: "my-gcp-project", description: "Your Google Cloud project ID" },
  ];

  const replacePort = (cmd: string) => {
    const p = String(port);
    return cmd
      .replace(/--port\s+8080\b/g, `--port ${p}`)
      .replace(/--port=8080\b/g, `--port=${p}`)
      .replace(/-p\s+8080:8080\b/g, `-p ${p}:${p}`)
      .replace(/(127\.0\.0\.1|localhost|<vm-ip>):8080\b/g, (_match, host) => `${host}:${p}`);
  };

  let provisionCmd = "";
  let teardownCmd = "";
  let serveCmd = replacePort(sanitizeText(rec.serve_cmd || ""));
  const setupCmd = rec.setup_cmd ? sanitizeText(rec.setup_cmd) : "";
  const clientCmd = rec.client_cmd
    ? replacePort(sanitizeText(rec.client_cmd))
    : (isJina ? `curl -sS "http://127.0.0.1:${port}/health"` : "");
  let cloudrunYaml: string | undefined;
  const driverNotes: string[] = [];

  if (rec.engine === "SGLang") {
    requiredEnvVars.push(
      { name: "GCP_REGION", required: true, example: "us-central1", description: "Cloud Run region with RTX PRO 6000 quota" },
      { name: "GCP_WEIGHTS_BUCKET", required: true, example: "my-weights-bucket", description: "GCS bucket for quantized NVFP4/FP8 weights" },
      { name: "SERVICE_NAME", required: true, example: rec.id, description: "Cloud Run service name (delete it with teardown_cmd when done)" }
    );
    provisionCmd = sanitizeText(rec.launch_cmd);
    teardownCmd = `# Delete the Cloud Run service when the task or probe is done\ngcloud run services delete "$SERVICE_NAME" --project="$GCP_PROJECT" --region="$GCP_REGION" --quiet`;
    driverNotes.push("Uses SGLang v0.5.22 with ModelOpt NVFP4/FP8 quantization (8 concurrent slots). Set your own GCP project and bucket in the cloned repo configs before running.");
    driverNotes.push("Delete the Cloud Run service as soon as the task or probe ends; it bills for every active GPU-minute otherwise.");
  } else if (m.deploy_type === "cloudrun") {
    requiredEnvVars.push(
      { name: "GCP_REGION", required: true, example: "us-central1", description: "Cloud Run region (us-central1 or europe-west4 for fractional RTX PRO 6000)" },
      { name: "SERVICE_NAME", required: true, example: rec.id, description: "Cloud Run service name" },
      { name: "GCP_WEIGHTS_BUCKET", required: true, example: "my-lbhp-weights", description: "GCS bucket holding the downloaded GGUF files" },
      { name: "GCP_LLAMA_IMAGE", required: true, example: "us-central1-docker.pkg.dev/$GCP_PROJECT/lbhp/llama-b12966", description: "Artifact Registry image built from cloudrun/Dockerfile" }
    );
    cloudrunYaml = buildSanitizedCloudRunYaml(rec, m);
    provisionCmd = `# Render env vars into service.yaml and deploy via gcloud beta (required for fractional GPU)\nenvsubst < service.yaml > /tmp/service.rendered.yaml\ngcloud beta run services replace /tmp/service.rendered.yaml --project="$GCP_PROJECT" --region="$GCP_REGION"`;
    teardownCmd = `gcloud run services delete "$SERVICE_NAME" --project="$GCP_PROJECT" --region="$GCP_REGION" --quiet`;
    driverNotes.push("Cloud Run fractional RTX PRO 6000 (0.5 GPU) requires launch-stage: BETA and gcloud beta run services replace.");
    driverNotes.push("minScale is 0, so the service scales to zero when idle, but delete it with teardown_cmd as soon as the task or probe ends.");
    if (rec.model === "Qwen4-35B-A3B") {
      driverNotes.push("On Cloud Run with GCS FUSE, NOMAP=1 (--load-mode none) and LAZY=off (--lazy-mode off) eagerly load the 11.5 GB Engram table into host RAM at startup so inference avoids remote FUSE page faults.");
    }
  } else {
    const defZone =
      rec.machine_key === "l4" ? "asia-southeast1-a"
      : rec.machine_key === "t4" ? "us-central1-a"
      : rec.machine_key === "a100" ? "us-central1-f"
      : "us-central1-b";
    requiredEnvVars.push(
      { name: "GCP_ZONE", required: true, example: defZone, description: "Compute Engine zone with capacity for this GPU tier" },
      { name: "VM_NAME", required: true, example: `rsi-${rec.machine_key}-01`, description: "Name for the new GCE VM instance" }
    );
    if (billing === "FLEX_START") {
      requiredEnvVars.push({ name: "MAX_RUN", required: false, example: "4h", description: "DWS Flex-Start defined duration (up to 7d)" });
    }
    const modelsMatch = (rec.launch_cmd || "").match(/MODELS=(\$?'[^']+')/);
    const modelsSpec = isJina ? null : (modelsMatch ? modelsMatch[1] : null);
    provisionCmd = buildSelfContainedVmProvision(m, rec.machine_key, billing, modelsSpec, modality !== "llm", rec.engine, isJina, rec.ghcr_image ?? null);
    if (/\$\{?HF_TOKEN\b/.test(`${setupCmd}\n${serveCmd}`)) {
      requiredEnvVars.push({ name: "HF_TOKEN", required: false, example: "hf_your_token", description: "Optional Hugging Face token for gated or private checkpoints" });
    }
    teardownCmd = `gcloud compute instances delete "$VM_NAME" --project="$GCP_PROJECT" --zone="$GCP_ZONE" --quiet`;
    if (billing === "FLEX_START") {
      driverNotes.push(`Flex-Start VM self-deletes after MAX_RUN (default 4h), but run teardown_cmd as soon as the task or probe ends so you do not pay for idle time.`);
    } else if (billing === "SPOT") {
      driverNotes.push("Spot instances stop rather than delete when preempted, and Stopped VMs still bill for their boot disk. Run teardown_cmd as soon as the task or probe ends.");
    } else {
      driverNotes.push("On-demand VM has no automatic termination. Run teardown_cmd as soon as the task or probe ends; leaving it up bills every hour.");
    }
    if (rec.machine_key === "g4-quarter" || rec.machine_key === "g4-half") {
      driverNotes.push("Fractional G4 (g4-standard-12/24) exposes an SR-IOV vGPU (10de:2bb5) and rejects standard DLVM drivers. The startup script boots clean ubuntu-2404-lts-amd64, installs NVIDIA GRID 580.159.03 from gs://gce-nvidia-vgpu-drivers/G4_VGPU/, and registers pip CUDA 12 runtime libs via ldconfig.");
    } else if (rec.machine_key === "g4-full") {
      driverNotes.push("g4-standard-48 requires hyperdisk-balanced boot disk and either 0 or 4 local NVMe SSDs (4 x 375 GiB = 1.5 TB RAID0 at $0/h).");
    } else {
      driverNotes.push("Disables GPU ECC on first boot for ~10% extra memory bandwidth.");
    }
    if (setupCmd) {
      const jinaLlama = isJina && String(rec.engine || "").toLowerCase().includes("llama.cpp");
      driverNotes.push(jinaLlama
        ? "Run setup_cmd on the VM after provisioning and before serve_cmd; it builds the Jina GGUF binaries with jina/build_gguf_bins.sh and downloads the GGUF weights."
        : isJina
        ? "Run setup_cmd on the VM after provisioning and before serve_cmd; it downloads model weights and installs the serving dependencies for this Jina recipe."
        : "Run setup_cmd on the VM after provisioning and before serve_cmd; it builds the model-specific llama.cpp engine that serve_cmd runs.");
    }
    if (isJina) {
      const engLower = String(rec.engine || "").toLowerCase();
      if (engLower.includes("vllm")) {
        driverNotes.push("vLLM runs in Docker from vllm/vllm-openai:v0.35.0 with the NVIDIA Container Toolkit; serve_cmd launches it with --gpus all.");
        if (rec.ghcr_image) {
          driverNotes.push(`The prebuilt Jina container image ${rec.ghcr_image} packages the same checkpoint and server for registry-based deployments.`);
        }
      } else if (engLower.includes("llama.cpp")) {
        driverNotes.push("llama.cpp GGUF Q8_0 and BF16 preserve parity with min_cosine >= 0.9994 for embeddings and top10_order_match = true with Pearson r >= 0.9994 for the reranker; Q4_K_M regresses and is intentionally excluded.");
        if (rec.task === "embedding") {
          driverNotes.push("For v5.1-omni GGUF embeddings, llama-server uses -np 4 -b 4096 -ub 4096; higher -np raises quadratic non-causal embedding attention cost. Prepend \"Query: \" or \"Document: \" to inputs.");
        } else if (rec.task === "reranker") {
          driverNotes.push("jina-reranker-v3.5 GGUF serves through serve_reranker_gguf.py and the persistent libjina_rerank.so bridge with zero subprocess reload and zero PyTorch dependency.");
        }
        if (rec.machine_key === "g4-quarter" || rec.machine_key === "g4-half") {
          driverNotes.push("On clean Ubuntu G4, the GRID driver provides runtime libraries but not nvcc. Install the CUDA toolkit from NVIDIA's CUDA repository and export PATH=/usr/local/cuda/bin:$PATH before running setup_cmd.");
        }
      } else {
        driverNotes.push("PyTorch and Transformers run from a Python virtualenv installed with the CUDA wheel index matching the recipe engine.");
      }
      if (rec.task === "ocr") {
        driverNotes.push("FastMTP speculative decoding runs inside the vLLM OCR server with FLASHINFER attention and a 32K context window.");
      } else if (rec.task === "decision") {
        driverNotes.push("The decision server exposes /v1/decisions and reads marker-token logprobs for one generated token per question; prefix caching keeps repeated state prefixes fast.");
      }
    }
  }

  return {
    recipe_id: rec.id,
    modality,
    model: rec.model,
    gpu_name: m.gpu_name,
    gcp_sku: m.gcp_sku,
    vram_gb: m.vram_gb,
    ram_gb: m.ram_gb,
    engine: rec.engine,
    billing_mode: m.deploy_type === "cloudrun" ? "serverless" : billing,
    price_mode_best: m.best_price_mode,
    usd_hr_best: m.best_usd_hr,
    usd_hr_ondemand: m.usd_hr_ondemand,
    usd_hr_flex: m.usd_hr_flex,
    usd_hr_spot: m.usd_hr_spot,
    expected_metrics: modality === "jina"
      ? {
          throughput: rec.throughput_val,
          throughput_unit: rec.throughput_unit,
          concurrency: rec.concurrency,
          unit_cost_best: getCost("jina", rec, m, "best", "off"),
          unit_cost_ondemand: getCost("jina", rec, m, "ondemand", "off"),
          unit_cost_flex: m.usd_hr_flex != null ? getCost("jina", rec, m, "flex", "off") : null,
          unit_cost_spot: m.usd_hr_spot != null ? getCost("jina", rec, m, "spot", "off") : null,
          cost_unit: rec.cost_unit,
          p50_latency_ms: rec.latency_p50_ms,
          peak_vram_gib: rec.peak_vram_gib,
          quality_metric: rec.quality_metric,
          quality_score: rec.quality_score,
          quality_secondary: rec.quality_secondary,
          metrics: rec.metrics,
        }
      : modality === "llm"
      ? { aa_v5: rec.aa_v5, swe_verified: rec.swe_v, deepswe: rec.deepswe, vision: rec.vision, ctx: rec.ctx, prefill_tps: rec.prefill_short_tps, decode_tps_on: rec.decode_thinking_on_tps, decode_tps_off: rec.decode_thinking_off_tps, usd_per_1m_out: rec.usd_per_m_out_best }
      : modality === "image"
      ? { aa_image_elo: rec.elo, edit: rec.edit, resolution: rec.resolution, steps: rec.steps, sec_per_img: rec.sec_per_img, imgs_per_hr: rec.imgs_per_hr, peak_vram_gib: rec.peak_vram_gib, usd_per_1k_imgs: rec.usd_per_1k_best }
      : modality === "video"
      ? { resolution: rec.resolution, fps: rec.fps, i2v: rec.i2v, sec_per_5s_clip: rec.sec_per_clip, clips_per_hr: rec.clips_per_hr, peak_vram_gib: rec.peak_vram_gib, usd_per_min_video: rec.usd_per_min_best }
      : { type: rec.sub, speech_elo: rec.elo, voice_clone: rec.clone, rtf: rec.rtf, peak_vram_gib: rec.peak_vram_gib, usd_per_hr_audio: rec.usd_per_hr_audio_best, usd_per_1m_chars: rec.usd_per_1m_chars_best },
    required_env_vars: requiredEnvVars,
    provision_cmd: provisionCmd,
    ...(setupCmd ? { setup_cmd: setupCmd } : {}),
    serve_cmd: serveCmd,
    teardown_cmd: teardownCmd,
    teardown_required: true,
    ...(cloudrunYaml ? { cloudrun_yaml: cloudrunYaml } : {}),
    ...(isJina
      ? {
          task: rec.task,
          hf_id: rec.hf_id,
          ghcr_image: rec.ghcr_image ?? null,
          dtype: rec.dtype,
          optimization: rec.optimization,
          client_cmd: clientCmd,
          result_file: rec.result_file,
        }
      : {}),
    driver_notes: driverNotes,
    interactive_url: `${env.SITE_URL}#${modality}`,
  };
}

async function handleRpcMessage(msg: any, env: Env): Promise<any | null> {
  const { id, method, params } = msg || {};
  // Notifications have no id and expect no response body
  if (method === "notifications/initialized" || method === "notifications/cancelled") {
    return null;
  }
  try {
    if (method === "initialize") {
      const clientVer = params?.protocolVersion || "2025-03-26";
      return {
        jsonrpc: "2.0",
        id,
        result: {
          protocolVersion: clientVer,
          capabilities: {
            tools: { listChanged: false },
            resources: { subscribe: false, listChanged: false },
          },
          serverInfo: SERVER_INFO,
          instructions: SERVER_INSTRUCTIONS,
        },
      };
    }
    if (method === "ping") {
      return { jsonrpc: "2.0", id, result: {} };
    }
    if (method === "tools/list") {
      return { jsonrpc: "2.0", id, result: { tools: TOOLS } };
    }
    if (method === "tools/call") {
      const cat = await fetchCatalog(env);
      const name = params?.name;
      const args = params?.arguments || {};
      let data: any;
      if (name === "list_gpus") data = handleListGpus(cat, args);
      else if (name === "recommend_model") data = handleRecommendModel(cat, args);
      else if (name === "get_recipe") data = handleGetRecipe(cat, args, env);
      else throw new Error(`Unknown tool: ${name}`);
      return {
        jsonrpc: "2.0",
        id,
        result: {
          content: [{ type: "text", text: JSON.stringify(data, null, 2) }],
          structuredContent: data,
          isError: false,
        },
      };
    }
    if (method === "resources/list") {
      return { jsonrpc: "2.0", id, result: { resources: RESOURCES } };
    }
    if (method === "resources/read") {
      const uri = params?.uri;
      const cat = await fetchCatalog(env);
      if (uri === "lbhp://catalog") {
        const clean = sanitizeText(JSON.stringify(cat));
        return {
          jsonrpc: "2.0",
          id,
          result: { contents: [{ uri, mimeType: "application/json", text: clean }] },
        };
      }
      if (uri === "lbhp://frontier/llm") {
        const front = handleRecommendModel(cat, { modality: "llm", pareto_only: true, limit: 15 });
        const lines = [
          "# GCP LLM Intelligence Pareto Frontier (AA Index v5.0)",
          "",
          "| Recipe ID | Model | AA v5 | Vision | GPU (GCP SKU) | Decode tok/s | Context | $/M out |",
          "| --- | --- | ---: | :---: | --- | ---: | ---: | ---: |",
          ...front.results.map((r: any) => `| \`${r.recipe_id}\` | ${r.model} | ${r.aa_v5} | ${r.vision ? "Yes" : "No"} | ${r.gpu} (${r.gcp_sku}) | ${r.decode_tps_off} | ${r.ctx} | $${r.usd_per_1m_out_tokens} |`),
        ];
        return {
          jsonrpc: "2.0",
          id,
          result: { contents: [{ uri, mimeType: "text/markdown", text: lines.join("\n") }] },
        };
      }
      if (uri === "lbhp://frontier/jina") {
        const front = handleRecommendModel(cat, { modality: "jina", pareto_only: true, limit: 50 });
        const groups = [
          { task: "embedding", heading: "## Embeddings" },
          { task: "reranker", heading: "## Reranker" },
          { task: "ocr", heading: "## OCR" },
          { task: "decision", heading: "## Decision" },
        ];
        const lines = [
          "# GCP Jina AI Pareto Frontier",
          "",
          "Non-dominated recipes per Jina task on lowest unit cost, highest quality, and highest throughput.",
        ];
        for (const g of groups) {
          const rows = front.results.filter((r: any) => r.task === g.task);
          lines.push("", g.heading, "");
          if (!rows.length) {
            lines.push("No matching recipes.");
            continue;
          }
          lines.push(
            "| Model | GPU | Optimization | Quality | Throughput | Peak VRAM | Lowest Unit Cost | Recipe ID |",
            "| --- | --- | --- | ---: | ---: | ---: | ---: | --- |",
            ...rows.map((r: any) =>
              `| ${r.model} | ${r.gpu} | ${r.optimization} | ${r.quality_score} ${r.quality_metric} | ${r.throughput_val} ${r.throughput_unit} | ${r.peak_vram_gib} GiB | $${r.unit_cost} ${r.cost_unit_label} | \`${r.recipe_id}\` |`
            )
          );
        }
        return {
          jsonrpc: "2.0",
          id,
          result: { contents: [{ uri, mimeType: "text/markdown", text: lines.join("\n") }] },
        };
      }
      throw new Error(`Unknown resource URI: ${uri}`);
    }
    return {
      jsonrpc: "2.0",
      id,
      error: { code: -32601, message: `Method not found: ${method}` },
    };
  } catch (err: any) {
    return {
      jsonrpc: "2.0",
      id,
      result: {
        content: [{ type: "text", text: `Error: ${err?.message || String(err)}` }],
        isError: true,
      },
    };
  }
}

type Counts = { llm: number; image: number; video: number; audio: number; jina: number };
const FALLBACK_COUNTS: Counts = { llm: 118, image: 25, video: 10, audio: 23, jina: 32 };

function countsFromCatalog(cat: any): Counts {
  return {
    llm: (cat.recipes || []).length,
    image: (cat.media?.image || []).length,
    video: (cat.media?.video || []).length,
    audio: (cat.media?.audio || []).length,
    jina: (cat.jina || []).length,
  };
}

async function loadCounts(env: Env): Promise<Counts> {
  try {
    return countsFromCatalog(await fetchCatalog(env));
  } catch {
    return FALLBACK_COUNTS;
  }
}

function serverCard() {
  return {
    $schema: SERVER_CARD_SCHEMA,
    name: SERVER_NAME,
    title: SERVER_TITLE,
    description: SERVER_DESCRIPTION,
    version: pkg.version,
    websiteUrl: SITE_URL,
    repository: {
      url: REPO_URL,
      source: "github",
      id: "1479962531",
      subfolder: "mcp",
    },
    icons: [{ src: ICON_URL, sizes: ["180x180"], mimeType: "image/png" }],
    remotes: [
      {
        type: "streamable-http",
        url: ENDPOINT_URL,
        supportedProtocolVersions: ["2025-11-25", "2025-06-18", "2025-03-26"],
      },
    ],
    authentication: { type: "none", required: false },
    documentation: `${SITE_URL}llms.txt`,
    skill: SKILL_URL,
  };
}

function legacyServerCard() {
  return {
    ...serverCard(),
    capabilities: {
      tools: { listChanged: false },
      resources: { subscribe: false, listChanged: false },
    },
    tools: TOOLS,
    resources: RESOURCES,
  };
}

function mcpDescriptor() {
  return {
    server: SERVER_INFO,
    instructions: SERVER_INSTRUCTIONS,
    endpoint: ENDPOINT_URL,
    registry_name: SERVER_NAME,
    server_card: SERVER_CARD_URL,
    llms_txt: LLMS_TXT_URL,
    tools: TOOLS.map((t) => t.name),
    resources: RESOURCES.map((r) => r.uri),
  };
}

function renderLlmsTxt(counts: Counts): string {
  const total = counts.llm + counts.image + counts.video + counts.audio + counts.jina;
  return [
    "# Low-Budget High-Performance GPU Recipes",
    "",
    `> ${SERVER_DESCRIPTION}`,
    "",
    `${total} verified GCP GPU serving configs (${counts.llm} LLM, ${counts.image} Image, ${counts.video} Video, ${counts.audio} Audio/TTS, ${counts.jina} Jina AI), live-synced from catalog.json. Zero credentials: every command uses $ENV_VAR placeholders.`,
    "",
    `Endpoint: ${ENDPOINT_URL} (Streamable HTTP, no authentication)`,
    `Registry name: ${SERVER_NAME}`,
    `Server Card: ${SERVER_CARD_URL}`,
    "",
    "## Connect",
    "",
    "Claude Code:",
    "",
    "```sh",
    `claude mcp add --transport http low-budget ${ENDPOINT_URL}`,
    "```",
    "",
    "Codex:",
    "",
    "```sh",
    `codex mcp add low-budget --url ${ENDPOINT_URL}`,
    "```",
    "",
    "Generic MCP JSON:",
    "",
    "```json",
    JSON.stringify({ mcpServers: { "low-budget": { type: "http", url: ENDPOINT_URL } } }, null, 2),
    "```",
    "",
    "## Tools",
    "",
    "- `list_gpus`: measured GCP GPU tiers, prices by pricing mode, and peak model capability and speed for a modality.",
    "- `recommend_model`: Pareto-optimal `recipe_id` values for a modality, GPU, budget, and capability constraints, with cost estimates. For Jina AI set `modality='jina'` and `jina_task` to embedding, reranker, ocr, or decision.",
    "- `get_recipe`: self-contained provisioning, serving, and `teardown_cmd` commands plus `required_env_vars` for one recipe across LLM, Image, Video, Audio, and Jina AI.",
    "",
    "## Resources",
    "",
    "- `lbhp://catalog`: sanitized live catalog of machines and measured configs across all five modalities.",
    "- `lbhp://frontier/llm`: Markdown table of the AA Index v5.0 vs $/M output tokens frontier.",
    "- `lbhp://frontier/jina`: Markdown tables of the Jina AI embeddings, reranker, OCR, and decision frontiers.",
    "",
    "## Teardown",
    "",
    "`get_recipe` never starts a machine. Run the returned `teardown_cmd` as soon as the probe, benchmark, or serving task finishes, including on failure. Flex-Start VMs self-delete after MAX_RUN (default 4h); Spot VMs stop and keep billing the disk; on-demand VMs and Cloud Run services bill until deleted. One VM per task.",
    "",
    "`GET` with `Accept: text/event-stream` returns 405. Use `POST` for JSON-RPC.",
    "",
    "## Links",
    "",
    `- Project: ${SITE_URL}`,
    `- Project llms.txt: ${SITE_URL}llms.txt`,
    `- Project Markdown twin: ${SITE_URL}index.md`,
    `- Skill: ${SKILL_URL}`,
    `- Server Card: ${SERVER_CARD_URL}`,
    `- Repository: ${REPO_URL}`,
    "",
  ].join("\n");
}

function landingHtml(counts: Counts): string {
  const total = counts.llm + counts.image + counts.video + counts.audio + counts.jina;
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>mcp.hanxiao.io · min_cost(max_perf(model))</title>
<style>
:root{--bg:#fff;--ink:#141517;--soft:rgba(20,21,23,.62);--line:rgba(20,21,23,.14);--acc:#c83e2b;--mono:"SF Mono",ui-monospace,Menlo,Consolas,monospace;--serif:Georgia,serif}
@media(prefers-color-scheme:dark){:root{--bg:#0c0d0f;--ink:#ecebe6;--soft:rgba(236,235,230,.62);--line:rgba(236,235,230,.16);--acc:#e25b47}}
*{box-sizing:border-box;margin:0;padding:0}
body{background:var(--bg);color:var(--ink);font-family:var(--mono);font-size:12.5px;line-height:1.55;max-width:780px;margin:0 auto;padding:36px 20px 64px}
h1{font-family:var(--serif);font-size:26px;font-weight:400;margin-bottom:8px}
h1 em{color:var(--acc);font-style:italic}
.p{color:var(--soft);margin-bottom:22px}
h2{font-size:10.5px;letter-spacing:.14em;text-transform:uppercase;color:var(--soft);margin:24px 0 8px;border-bottom:1px solid var(--line);padding-bottom:4px}
pre{border:1px solid var(--ink);padding:12px;overflow-x:auto;font-size:11.5px;line-height:1.5;margin:8px 0 16px}
table{width:100%;border-collapse:collapse;margin:8px 0}
td,th{text-align:left;padding:7px 8px;border-bottom:1px solid var(--line);vertical-align:top}
th{font-size:10px;text-transform:uppercase;letter-spacing:.1em;color:var(--soft)}
a{color:inherit;border-bottom:1px solid var(--line);text-decoration:none}
a:hover{border-color:var(--ink)}
</style>
</head>
<body>
<h1>min<sub><em>cost</em></sub> ( max<sub>perf</sub> ( <i>model</i> ) ) · MCP</h1>
<p class="p">Remote Streamable HTTP MCP server for autonomous research and RSI agents. Live-synced to ${total} verified GCP GPU serving recipes (${counts.llm} LLM, ${counts.image} Image, ${counts.video} Video, ${counts.audio} Audio/TTS, ${counts.jina} Jina AI). Zero secrets: all commands use explicit <code>$ENV_VAR</code> placeholders.</p>

<h2>Endpoint</h2>
<pre>https://mcp.hanxiao.io/low-budget</pre>

<h2>Connect</h2>
<pre># Claude Code
claude mcp add --transport http low-budget https://mcp.hanxiao.io/low-budget

# Generic MCP JSON (Cursor / Codex / Pi / Desktop)
{
  "mcpServers": {
    "low-budget": {
      "type": "http",
      "url": "https://mcp.hanxiao.io/low-budget"
    }
  }
}</pre>

<h2>Tools</h2>
<table>
  <tr><th>Tool</th><th>Purpose</th></tr>
  <tr><td><code>list_gpus</code></td><td>Survey all 8 GCP GPU tiers (NVIDIA GPU + GCP SKU, VRAM/RAM, OD/Flex/Spot $/h, peak capability).</td></tr>
  <tr><td><code>recommend_model</code></td><td>Solve min_cost(max_perf(model)) for LLM, Image, Video, Audio, or Jina AI embeddings, reranking, OCR, and decision, with GPU, budget, or capability constraints.</td></tr>
  <tr><td><code>get_recipe</code></td><td>Return self-contained gcloud + server/Python commands or Cloud Run YAML with <code>required_env_vars</code> for any recipe.</td></tr>
</table>

<h2>Links</h2>
<p class="p"><a href="https://hanxiao.io/low-budget-high-performance-model/">Interactive Pareto Explorer</a> · <a href="/llms.txt">/llms.txt</a> · <a href="/low-budget/server-card">Server Card</a> · <a href="https://hanxiao.io/low-budget-high-performance-model/llms.txt">llms.txt</a> · <a href="https://hanxiao.io/low-budget-high-performance-model/SKILL.md">SKILL.md</a> · <a href="https://hanxiao.io/low-budget-high-performance-model/catalog.json">catalog.json</a> · <a href="/health">/health</a></p>
</body>
</html>`;
}

const CORS = {
  "Access-Control-Allow-Origin": "*",
  "Access-Control-Allow-Methods": "GET, HEAD, POST, DELETE, OPTIONS",
  "Access-Control-Allow-Headers": "Content-Type, Accept, Mcp-Session-Id, MCP-Protocol-Version",
};

const OAUTH_PROTECTED_RESOURCE = {
  resource: ENDPOINT_URL,
  authorization_servers: [],
  resource_name: SERVER_TITLE,
  resource_documentation: `${SITE_URL}llms.txt`,
};

const AI_CATALOG = {
  specVersion: "1.0",
  entries: [
    {
      identifier: "urn:air:hanxiao.io:mcp:low-budget",
      type: "application/mcp-server-card+json",
      url: SERVER_CARD_URL,
    },
  ],
};

const MCP_PATHS = new Set(["/low-budget", "/low-budget/", "/mcp", "/mcp/"]);
const OAUTH_PATHS = new Set([
  "/.well-known/oauth-protected-resource",
  "/.well-known/oauth-protected-resource/low-budget",
  "/low-budget/.well-known/oauth-protected-resource",
]);
const LEGACY_CARD_PATHS = new Set([
  "/.well-known/mcp/server-card.json",
  "/.well-known/mcp.json",
  "/low-budget/.well-known/mcp/server-card.json",
]);
const LLMS_PATHS = new Set(["/llms.txt", "/low-budget/llms.txt"]);

export default {
  async fetch(request: Request, env: Env): Promise<Response> {
    const url = new URL(request.url);
    const method = request.method;
    const isRead = method === "GET" || method === "HEAD";
    const reply = (body: string | null, init: ResponseInit) =>
      new Response(method === "HEAD" ? null : body, init);

    if (method === "OPTIONS") {
      return new Response(null, { status: 204, headers: CORS });
    }

    if (url.pathname === "/health" || url.pathname === "/low-budget/health") {
      if (!isRead) return new Response("Not Found", { status: 404, headers: CORS });
      try {
        const cat = await fetchCatalog(env);
        const counts = countsFromCatalog(cat);
        return reply(JSON.stringify({
          status: "ok",
          server: SERVER_INFO,
          endpoint: ENDPOINT_URL,
          catalog_version: cat.schema_version,
          counts,
          total_recipes: counts.llm + counts.image + counts.video + counts.audio + counts.jina,
        }, null, 2), { headers: { ...CORS, "Content-Type": "application/json; charset=utf-8" } });
      } catch (e: any) {
        return reply(JSON.stringify({ status: "error", error: String(e) }), {
          status: 502, headers: { ...CORS, "Content-Type": "application/json; charset=utf-8" },
        });
      }
    }

    if (isRead && url.pathname === "/robots.txt") {
      return reply("User-agent: *\nAllow: /\n", {
        headers: { ...CORS, "Content-Type": "text/plain; charset=utf-8" },
      });
    }

    if (isRead && url.pathname === "/.well-known/ai-catalog.json") {
      return reply(JSON.stringify(AI_CATALOG, null, 2), {
        headers: { ...CORS, "Content-Type": "application/ai-catalog+json; charset=utf-8", "Cache-Control": "public, max-age=300" },
      });
    }

    if (isRead && OAUTH_PATHS.has(url.pathname)) {
      return reply(JSON.stringify(OAUTH_PROTECTED_RESOURCE, null, 2), {
        headers: { ...CORS, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=300" },
      });
    }

    if (isRead && url.pathname === "/low-budget/server-card") {
      return reply(JSON.stringify(serverCard(), null, 2), {
        headers: { ...CORS, "Content-Type": "application/mcp-server-card+json; charset=utf-8", "Cache-Control": "public, max-age=300" },
      });
    }

    if (isRead && LEGACY_CARD_PATHS.has(url.pathname)) {
      return reply(JSON.stringify(legacyServerCard(), null, 2), {
        headers: { ...CORS, "Content-Type": "application/json; charset=utf-8", "Cache-Control": "public, max-age=300" },
      });
    }

    if (isRead && LLMS_PATHS.has(url.pathname)) {
      const counts = await loadCounts(env);
      return reply(renderLlmsTxt(counts), {
        headers: { ...CORS, "Content-Type": "text/markdown; charset=utf-8", "Cache-Control": "public, max-age=300" },
      });
    }

    const isMcpPath = MCP_PATHS.has(url.pathname);

    if (isRead && isMcpPath) {
      const accept = (request.headers.get("Accept") || "").toLowerCase();
      const wantsHtml = accept.includes("text/html");
      if (accept.includes("text/event-stream") && !wantsHtml) {
        return new Response(null, { status: 405, headers: { ...CORS, "Allow": "POST, DELETE, OPTIONS" } });
      }
      if (accept.includes("text/markdown") && !wantsHtml) {
        const counts = await loadCounts(env);
        return reply(renderLlmsTxt(counts), {
          headers: { ...CORS, "Content-Type": "text/markdown; charset=utf-8", "Cache-Control": "public, max-age=300" },
        });
      }
      if (accept.includes("application/json") && !wantsHtml) {
        return reply(JSON.stringify(mcpDescriptor(), null, 2), {
          headers: { ...CORS, "Content-Type": "application/json; charset=utf-8" },
        });
      }
      const counts = await loadCounts(env);
      return reply(landingHtml(counts), { headers: { ...CORS, "Content-Type": "text/html; charset=utf-8" } });
    }

    if (isRead && url.pathname === "/") {
      const accept = (request.headers.get("Accept") || "").toLowerCase();
      const wantsHtml = accept.includes("text/html");
      if (accept.includes("text/markdown") && !wantsHtml) {
        const counts = await loadCounts(env);
        return reply(renderLlmsTxt(counts), {
          headers: { ...CORS, "Content-Type": "text/markdown; charset=utf-8", "Cache-Control": "public, max-age=300" },
        });
      }
      if (accept.includes("application/json") && !wantsHtml) {
        return reply(JSON.stringify(mcpDescriptor(), null, 2), {
          headers: { ...CORS, "Content-Type": "application/json; charset=utf-8" },
        });
      }
      const counts = await loadCounts(env);
      return reply(landingHtml(counts), { headers: { ...CORS, "Content-Type": "text/html; charset=utf-8" } });
    }

    if (request.method === "POST" && isMcpPath) {
      let body: any;
      try {
        body = await request.json();
      } catch {
        return new Response(JSON.stringify({ jsonrpc: "2.0", id: null, error: { code: -32700, message: "Parse error" } }), {
          status: 400, headers: { ...CORS, "Content-Type": "application/json" },
        });
      }
      if (Array.isArray(body)) {
        const res = (await Promise.all(body.map((m) => handleRpcMessage(m, env)))).filter((x) => x !== null);
        if (!res.length) return new Response(null, { status: 202, headers: CORS });
        return new Response(JSON.stringify(res), { headers: { ...CORS, "Content-Type": "application/json" } });
      }
      const out = await handleRpcMessage(body, env);
      if (out === null) return new Response(null, { status: 202, headers: CORS });
      return new Response(JSON.stringify(out), { headers: { ...CORS, "Content-Type": "application/json" } });
    }

    if (request.method === "DELETE" && isMcpPath) {
      return new Response(null, { status: 204, headers: CORS });
    }

    return reply("Not Found", { status: 404, headers: CORS });
  },
};
