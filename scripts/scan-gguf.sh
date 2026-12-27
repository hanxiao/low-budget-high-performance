#!/bin/bash
# Scan every Hugging Face repository referenced by recipes/*.md, README.md, and
# catalog.json media recipes for bytes appended after the last GGUF tensor and for
# poisoned chat templates. Uses HTTP Range requests to read only GGUF headers, file
# tails, and template metadata; model weights are never downloaded, except for the
# small metadata-only first shards that gguf-radar 0.2.8 rejects with HTTP 416.
#
#   pip install gguf-radar==0.2.8
#   scripts/scan-gguf.sh
#   scripts/scan-gguf.sh --workers 16 --json gguf-radar-report.json
#
# Set HF_TOKEN for gated or private repositories and higher rate limits.
# Exit codes: 0 no findings, 2 SUSPICIOUS/MALICIOUS, 1 unreadable target.
set -uo pipefail
cd "$(dirname "$0")/.." || exit 1

if ! command -v gguf-radar >/dev/null 2>&1; then
  echo "gguf-radar not found: pip install gguf-radar==0.2.8" >&2
  exit 1
fi
GGUF_RADAR=$(command -v gguf-radar)
export GGUF_RADAR

WORK=$(mktemp -d "${TMPDIR:-/tmp}/lbhp-gguf-scan.XXXXXX")
trap 'rm -rf "$WORK"' EXIT
TARGETS="$WORK/targets.txt"
REPORT="$WORK/report.json"
LOG="$WORK/scan.log"

ARGS=("$@")
PASS=()
JSON_OUT=""
for ((i = 0; i < ${#ARGS[@]}; i++)); do
  case "${ARGS[$i]}" in
    --json)
      i=$((i + 1))
      JSON_OUT="${ARGS[$i]:-}"
      ;;
    --json=*)
      JSON_OUT="${ARGS[$i]#--json=}"
      ;;
    *)
      PASS+=("${ARGS[$i]}")
      ;;
  esac
done

python3 - "$TARGETS" <<'PY'
import glob
import json
import re
import sys

repos = []
seen = set()
for path in sorted(glob.glob("recipes/*.md")) + ["README.md"]:
    text = open(path, encoding="utf-8").read().replace("\\\n", " ")
    for match in re.finditer(r"MODELS=\$?'((?:[^'\\]|\\.)*)'", text, re.S):
        value = match.group(1).replace("\\n", "\n")
        for line in value.splitlines():
            repo = line.split("|", 1)[0].strip()
            if "/" in repo and repo not in seen:
                seen.add(repo)
                repos.append(repo)

catalog = json.load(open("catalog.json", encoding="utf-8"))
for items in catalog.get("media", {}).values():
    for item in items:
        repo = (item.get("hf_id") or "").strip()
        if repo.lower().endswith("-gguf") and repo not in seen:
            seen.add(repo)
            repos.append(repo)

with open(sys.argv[1], "w", encoding="utf-8") as out:
    for repo in repos:
        out.write(repo + "\n")
print(f"Scanning {len(repos)} Hugging Face repositories referenced by recipes", file=sys.stderr)
PY

"$GGUF_RADAR" scan --list "$TARGETS" --accept-incomplete "${PASS[@]}" --json "$REPORT" > "$LOG" 2>&1
SCAN_RC=$?
if [ ! -s "$REPORT" ]; then
  cat "$LOG"
  exit "$SCAN_RC"
fi

python3 - "$REPORT" "$WORK" "$LOG" <<'PY'
import hashlib
import json
import os
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request

report_path, work, log_path = sys.argv[1], sys.argv[2], sys.argv[3]
report = json.load(open(report_path, encoding="utf-8"))
order = {"CLEAN": 0, "INCOMPLETE": 1, "ERROR": 2, "SUSPICIOUS": 3, "MALICIOUS": 4}
# Metadata-only first shards are a few MB. Anything larger is not the 416 shard case
# and must not be downloaded.
MAX_FALLBACK_BYTES = 64 * 1024 * 1024
token = os.environ.get("HF_TOKEN") or os.environ.get("HUGGING_FACE_HUB_TOKEN")

fallback = []  # (repo_id, filename, original_target)
for result in report.get("results", []):
    repo_id = result.get("repo_id") or ""
    for f in result.get("files", []):
        if (
            f.get("source_type") == "hf_gguf"
            and f.get("verdict") == "ERROR"
            and "HTTP 416" in (f.get("error") or "")
            and repo_id
        ):
            target = f.get("target") or ""
            prefix = repo_id + "/"
            filename = target[len(prefix):] if target.startswith(prefix) else target
            fallback.append((repo_id, filename, target))

fell_back = 0
if fallback:
    dl_dir = os.path.join(work, "errfiles")
    os.makedirs(dl_dir, exist_ok=True)
    local_targets = []
    local_to_orig = {}
    for repo_id, filename, orig_target in fallback:
        url = (
            "https://huggingface.co/"
            + repo_id
            + "/resolve/main/"
            + urllib.parse.quote(filename, safe="/")
        )
        digest = hashlib.sha256(f"{repo_id}/{filename}".encode()).hexdigest()[:16]
        local_path = os.path.join(dl_dir, digest + ".gguf")
        headers = {"User-Agent": "gguf-radar/0.2.8"}
        if token:
            headers["Authorization"] = f"Bearer {token}"
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=120) as resp:
                size = resp.headers.get("Content-Length")
                if size and int(size) > MAX_FALLBACK_BYTES:
                    raise ValueError(f"file too large for local fallback ({size} bytes)")
                total = 0
                with open(local_path, "wb") as out:
                    while True:
                        chunk = resp.read(1024 * 1024)
                        if not chunk:
                            break
                        total += len(chunk)
                        if total > MAX_FALLBACK_BYTES:
                            raise ValueError(f"file too large for local fallback (> {MAX_FALLBACK_BYTES} bytes)")
                        out.write(chunk)
        except Exception as exc:
            print(f"Local fallback download failed for {orig_target}: {exc}", file=sys.stderr)
            try:
                os.unlink(local_path)
            except OSError:
                pass
            continue
        local_targets.append(local_path)
        local_to_orig[local_path] = orig_target

    if local_targets:
        list_path = os.path.join(work, "local-targets.txt")
        with open(list_path, "w", encoding="utf-8") as out:
            for p in local_targets:
                out.write(p + "\n")
        local_report_path = os.path.join(work, "local-report.json")
        local_log_path = os.path.join(work, "local-scan.log")
        cmd = [
            os.environ["GGUF_RADAR"], "scan", "--list", list_path,
            "--accept-incomplete", "--json", local_report_path, "--no-color",
        ]
        with open(local_log_path, "wb") as lf:
            subprocess.run(cmd, stdout=lf, stderr=subprocess.STDOUT, check=False)
        if os.path.exists(local_report_path):
            local_report = json.load(open(local_report_path, encoding="utf-8"))
            replacements = {}
            for result in local_report.get("results", []):
                for f in result.get("files", []):
                    path = f.get("target")
                    orig = local_to_orig.get(path)
                    if orig:
                        f["target"] = orig
                        replacements[orig] = f
            for result in report.get("results", []):
                changed = False
                for i, f in enumerate(result.get("files", [])):
                    orig = f.get("target")
                    if orig in replacements:
                        result["files"][i] = replacements[orig]
                        changed = True
                if changed:
                    verdicts = [f.get("verdict", "ERROR") for f in result.get("files", [])]
                    if verdicts:
                        if all(v == "ERROR" for v in verdicts):
                            result["verdict"] = "ERROR"
                        else:
                            result["verdict"] = max(verdicts, key=lambda v: order.get(v, 0))
                    if result.get("files_not_scanned") and result.get("verdict") == "CLEAN":
                        result["verdict"] = "INCOMPLETE"
                    fell_back += sum(
                        1 for orig in replacements if any(f.get("target") == orig for f in result.get("files", []))
                    )

with open(report_path, "w", encoding="utf-8") as out:
    json.dump(report, out, indent=2, ensure_ascii=True)
    out.write("\n")

with open(os.path.join(work, "fell_back"), "w") as out:
    out.write(str(fell_back))

if fell_back:
    print(
        f"Re-scanned {fell_back} metadata-only first shard(s) that gguf-radar 0.2.8 rejected with HTTP 416 "
        "by downloading them locally to a temporary directory; their templates and tails are now checked.",
        file=sys.stderr,
    )

has_bad = any(r.get("verdict") in ("MALICIOUS", "SUSPICIOUS") for r in report.get("results", []))
has_error = any(r.get("verdict") == "ERROR" for r in report.get("results", []))
rc = 2 if has_bad else (1 if has_error else 0)
with open(os.path.join(work, "next_rc"), "w") as out:
    out.write(str(rc))
PY

FELL_BACK=$(cat "$WORK/fell_back" 2>/dev/null || echo 0)
if [ "$JSON_OUT" != "-" ]; then
if [ "$FELL_BACK" -gt 0 ]; then
  python3 - "$REPORT" <<'PY'
import json
import sys

report = json.load(open(sys.argv[1], encoding="utf-8"))
counts = {"MALICIOUS": 0, "SUSPICIOUS": 0, "CLEAN": 0, "INCOMPLETE": 0, "ERROR": 0}


def fmt_bytes(n):
    if n is None:
        return "unknown"
    for unit in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or unit == "TB":
            return f"{n} B" if unit == "B" else f"{n:.2f} {unit}"
        n /= 1000.0
    return f"{n:.2f} TB"


for r in report.get("results", []):
    verdict = r.get("verdict", "ERROR")
    counts[verdict] = counts.get(verdict, 0) + 1
    print(f"[{verdict}] {r.get('repo_id') or r.get('target')}")
    if r.get("error") and not r.get("files"):
        print(f"  Note: {r['error']}")
    for f in r.get("files", []):
        print(f"  [{f.get('verdict', 'ERROR')}] {f.get('target')}")
        if f.get("error"):
            print(f"      Error: {f['error']}")
            continue
        meta = []
        if f.get("gguf_version") is not None:
            meta.append(f"GGUF v{f['gguf_version']}")
        if f.get("architecture"):
            meta.append(f"arch={f['architecture']}")
        if f.get("file_size") is not None:
            meta.append(f"size={fmt_bytes(f['file_size'])}")
        if f.get("source_type") == "hf_gguf" and f.get("bytes_inspected"):
            meta.append(f"fetched={fmt_bytes(f['bytes_inspected'])}")
        if f.get("alignment") is not None:
            meta.append(f"alignment={f['alignment']}B")
        if meta:
            print(f"      Info: {', '.join(meta)}")
        if f.get("overlay_bytes", 0) > 0:
            print(f"      Overlay: +{f['overlay_bytes']:,} bytes past expected EOF "
                  f"(entropy={f.get('overlay_entropy', 0.0):.2f})")
        if f.get("slack_nonzero_bytes", 0) > 0:
            print(f"      Alignment slack: {f['slack_nonzero_bytes']:,} non-zero hidden bytes")
        if f.get("template_findings"):
            print(f"      Chat template findings (highest risk: {f.get('template_risk_score', 0)}/100, "
                  f"sha256={f.get('template_sha256', '')[:16]}...):")
            for tf in f["template_findings"]:
                where = f" (in {tf['template_key']})" if tf.get("template_key") else ""
                print(f"        - [{tf.get('severity')}] {tf.get('category')}: {tf.get('description')}{where}")
        for nc in f.get("not_checked", []):
            label = "Not checked" if nc.get("status") == "not_checked" else "Partly checked"
            part = {"weights": "the weights", "padding": "the padding", "end_of_file": "the bytes after the last tensor"}.get(
                nc.get("part", ""), nc.get("part", "")
            )
            print(f"      {label}: {part} ({nc.get('reason', '')})")
    if r.get("files_not_scanned"):
        print(f"  Not scanned: {len(r['files_not_scanned'])} GGUF file(s), left out by --max-files")
    if r.get("note"):
        print(f"  Note: {r['note']}")
    print()

print(
    f"Summary ({'authenticated' if report.get('authenticated') else 'unauthenticated (public API)'}): "
    f"{report.get('targets_scanned', len(report.get('results', [])))} target(s) | "
    f"MALICIOUS={counts['MALICIOUS']} SUSPICIOUS={counts['SUSPICIOUS']} "
    f"CLEAN={counts['CLEAN']} INCOMPLETE={counts['INCOMPLETE']} ERROR={counts['ERROR']}"
)
PY
else
  grep -v '^JSON report written to: ' "$LOG" || true
fi
fi

if [ "$JSON_OUT" = "-" ]; then
  cat "$REPORT"
elif [ -n "$JSON_OUT" ]; then
  mkdir -p "$(dirname "$JSON_OUT")"
  cp "$REPORT" "$JSON_OUT"
  echo "JSON report written to: $JSON_OUT"
fi

if [ -f "$WORK/next_rc" ]; then
  exit "$(cat "$WORK/next_rc")"
else
  exit "$SCAN_RC"
fi
