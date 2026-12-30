---
name: low-budget-high-performance
description: Find the cheapest verified GCP GPU tier and self-contained serving recipe for open-weight LLM, Image, Video, Audio, and Jina AI models through the low-budget-high-performance MCP server.
compatibility: Requires HTTPS access to https://mcp.hanxiao.io/low-budget from an MCP client with Streamable HTTP support, or curl for JSON-RPC.
---

# Low-Budget High-Performance GPU Recipes

Remote Streamable HTTP MCP server exposing a live GCP GPU Pareto frontier and secret-free serving recipes across LLM, Image, Video, Audio, and Jina AI. Every returned command uses `$ENV_VAR` placeholders and carries a `required_env_vars` checklist.

## When to use

- Pick a GCP GPU tier, pricing mode, or hourly budget for an open-weight model.
- Solve `min_cost(max_perf(model))` for a modality, task, context window, VRAM ceiling, or quality floor.
- Get a self-contained provisioning, serving, and teardown command without cloning the repository.
- Estimate wall-clock time and total USD for a target workload size.

## Connect

Claude Code:

```sh
claude mcp add --transport http low-budget https://mcp.hanxiao.io/low-budget
```

Codex:

```sh
codex mcp add low-budget --url https://mcp.hanxiao.io/low-budget
```

Generic MCP JSON (Cursor, Pi, Desktop):

```json
{
  "mcpServers": {
    "low-budget": {
      "type": "http",
      "url": "https://mcp.hanxiao.io/low-budget"
    }
  }
}
```

Direct curl JSON-RPC fallback:

```sh
curl -s https://mcp.hanxiao.io/low-budget \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json' \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'

curl -s https://mcp.hanxiao.io/low-budget \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json' \
  -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"recommend_model","arguments":{"task":"coding","max_usd_hr":1.0}}}'
```

Send JSON-RPC over `POST` to `https://mcp.hanxiao.io/low-budget` with `Content-Type: application/json`. The server is stateless: `GET` with `Accept: text/event-stream` returns `405` and `Allow: POST, DELETE, OPTIONS`, so never open a GET SSE stream. Discovery endpoints are available at `/llms.txt` and `/low-budget/server-card`.

## Workflow

1. `list_gpus`: list measured GCP GPU tiers with GCP SKU, VRAM, host RAM, memory bandwidth, on-demand/Flex-Start/Spot hourly prices, and peak model capability for a modality.
2. `recommend_model`: rank open-weight models on the Pareto frontier or by `optimize_for` (`pareto`, `quality`, `speed`, `cost`, `context`, `balanced`) and return `recipe_id` values plus per-unit and workload cost estimates.
3. `get_recipe`: return the provisioning command or Cloud Run YAML, `setup_cmd`, `serve_cmd`, `teardown_cmd`, `required_env_vars`, and `driver_notes` for one `recipe_id`.

## Key parameters

- `modality`: `llm`, `image`, `video`, `audio`, or `jina`.
- `task`: preset that sets modality, filters, and ranking, for example `coding`, `reasoning`, `vision`, `long_context`, `image_edit`, `video_i2v`, `tts`, `voice_clone`, `music`, `embedding`, `reranking`, `ocr`, `decision`. The last four set modality `jina` and rank the matching Jina AI family.
- `jina_task`: filter Jina AI recipes by `embedding`, `reranker`, `ocr`, or `decision`.
- `pricing`: `best` (lowest listed GCP rate per machine config), `ondemand`, `flex`, or `spot`.
- `gpu`, `max_vram_gb`, `max_usd_hr`, `serverless_only`, `engine`: hardware and cost filters.
- `needs_vision`, `needs_edit`, `needs_i2v`, `needs_clone`, `audio_type`, `min_ctx`, `min_aa_v5`, `min_decode_tps`, `min_elo`: capability floors.
- `thinking`, `pareto_only`, `limit`: ranking switches and result cap.
- `est_hours`, `est_output_tokens_m`, `est_images`, `est_video_minutes`, `est_audio_hours`, `est_embed_tokens_m`, `est_rerank_pairs_m`, `est_ocr_pages`, `est_decisions_m`: workload cost estimates.
- `billing`, `port`: override VM provisioning mode or the LLM server port in `get_recipe`.

## Resources

- `lbhp://catalog`: sanitized live catalog of machines and measured configurations for all modalities.
- `lbhp://frontier/llm`: compact Markdown table of the AA Index v5.0 vs `$/M` output tokens frontier.
- `lbhp://frontier/jina`: compact Markdown frontier table for Jina AI embeddings, reranker, OCR, and decision recipes.

## Environment placeholders

Returned commands never contain credentials, project IDs, or private bucket names. Fill every entry in `required_env_vars` before running `provision_cmd`. Placeholders include `$GCP_PROJECT`, `$GCP_ZONE`, `$GCP_REGION`, `$VM_NAME`, `$SERVICE_NAME`, `$MAX_RUN`, `$GCP_WEIGHTS_BUCKET`, `$GCP_LLAMA_IMAGE`, and `$GCP_SERVICE_ACCOUNT`. Export them in the shell or substitute them in a local copy of the command.

## Teardown rules

`get_recipe` only returns commands and never starts a machine. When you run `provision_cmd`, treat `teardown_cmd` as mandatory:

- Run `teardown_cmd` as soon as the probe, benchmark, or serving task finishes, including on failure.
- Flex-Start VMs self-delete after `MAX_RUN` (default `4h`), but delete early to stop paying for idle time.
- Spot VMs stop rather than delete when preempted, and the boot disk keeps billing, so run `teardown_cmd`.
- On-demand VMs and Cloud Run services bill until deleted.
- Run one VM or service per task and delete it before provisioning the next.

## Links

- Project llms.txt: https://hanxiao.io/low-budget-high-performance-model/llms.txt
- Project Markdown twin: https://hanxiao.io/low-budget-high-performance-model/index.md
- Published skill: https://hanxiao.io/low-budget-high-performance-model/SKILL.md
- Server Card: https://mcp.hanxiao.io/low-budget/server-card
- Registry name: `io.github.hanxiao/low-budget-high-performance`
