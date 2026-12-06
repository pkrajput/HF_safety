#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON="${MATCHED_PYTHON:-/workspace/venv-matched/bin/python}"
OUT="${1:-results/matched_tuning_2026-12-06}"
MODELS=(llama31_base llama31_instruct qwen3_base qwen3_tuned)
mkdir -p "$OUT"
if [[ ! -f "$OUT/manifest.json" ]]; then
  "$PYTHON" scripts/matched_tuning_pilot.py plan --out "$OUT" --models "${MODELS[@]}" --repeats 5
fi
(
  for model in "${MODELS[@]}"; do
    if [[ "${MATCHED_VERIFIED_ROUTE:-0}" == 1 ]]; then
      "$PYTHON" scripts/prepare_matched_verified.py --out "$OUT" --model "$model" > "$OUT/$model-download-verified.log" 2>&1
    else
      "$PYTHON" scripts/matched_tuning_pilot.py prepare --out "$OUT" --model "$model" > "$OUT/$model-download.log" 2>&1
    fi
  done
) &
download_pid=$!
trap 'kill "$download_pid" 2>/dev/null || true' EXIT
for model in "${MODELS[@]}"; do
  while [[ ! -f "$OUT/$model/prepared.json" ]]; do
    if ! kill -0 "$download_pid" 2>/dev/null; then
      echo "Download exited before preparing $model. Inspect the download log." >&2
      exit 1
    fi
    sleep 5
  done
  "$PYTHON" scripts/matched_tuning_pilot.py collect --out "$OUT" --model "$model" > "$OUT/$model-collection.log" 2>&1
done
wait "$download_pid"
echo 'Planned queue processed. Semantic review is still required.'
