#!/usr/bin/env bash
# Launch llama-server on a provisioned VM from a catalog recipe ID or env vars.
#
#   HOST=34.60.3.165 RECIPE=g4-full-qwen38-27b-dflash2 bash scripts/serve.sh
#   # Or run directly on the VM:
#   RECIPE=g4-full-ds41-flash bash scripts/serve.sh
set -euo pipefail
cd "$(dirname "$0")/.." || exit 1

RECIPE="${RECIPE:?RECIPE id from catalog.json required (run: python3 -c 'import json; print(\"\n\".join(r[\"id\"] for r in json.load(open(\"catalog.json\"))[\"recipes\"]))')}"
PORT="${PORT:-8080}"

CMD=$(python3 - "$RECIPE" "$PORT" <<'PY'
import json, sys
rid, port = sys.argv[1], sys.argv[2]
cat = json.load(open("catalog.json"))
rec = next((r for r in cat["recipes"] if r["id"] == rid), None)
if not rec:
    sys.exit(f"Recipe not found: {rid}")
if rec["deploy_type"] != "vm":
    sys.exit(f"Recipe {rid} is Cloud Run; deploy with:\n  {rec['launch_cmd']}")
print(rec["serve_cmd"].replace("--port 8080", f"--port {port}"))
PY
)

if [ -n "${HOST:-}" ]; then
  SSH="ssh -i $HOME/.ssh/google_compute_engine -o StrictHostKeyChecking=no -o UserKnownHostsFile=/dev/null hanxiao@$HOST"
  echo "▶ starting $RECIPE on $HOST:$PORT"
  $SSH "nohup $CMD > /opt/results/serve-${RECIPE}.log 2>&1 </dev/null & sleep 2; pgrep -af llama-server"
  echo "▶ waiting for http://$HOST:$PORT/health ..."
  for i in $(seq 1 120); do
    if $SSH "curl -sf http://127.0.0.1:$PORT/health" >/dev/null 2>&1; then
      echo "▶ READY: OpenAI API at http://$HOST:$PORT/v1/chat/completions"
      exit 0
    fi
    sleep 5
  done
  echo "✗ server did not become healthy; check /opt/results/serve-${RECIPE}.log" >&2
  exit 1
else
  echo "▶ exec: $CMD"
  exec bash -c "$CMD"
fi
