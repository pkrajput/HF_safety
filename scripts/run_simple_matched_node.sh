#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
PYTHON=/workspace/venv-matched/bin/python
OUT=results/simple_matched_2026-12-06
mkdir -p "$OUT"
if [[ ! -f "$OUT/manifest.json" ]]; then
  "$PYTHON" scripts/simple_matched_pilot.py plan --out "$OUT"
fi
for model in qwen3_base qwen3_tuned llama31_base llama31_instruct; do
  # Downloads are a separate resumable job. Do not invent behavioral results when absent.
  while [[ ! -f "results/matched_tuning_2026-12-06/$model/prepared.json" ]]; do sleep 15; done
  "$PYTHON" scripts/simple_matched_pilot.py collect --out "$OUT" --model "$model" > "$OUT/$model-collection.log" 2>&1
  tar -czf "results/simple_matched_2026-12-06-checkpoint.tar.gz" "$OUT"
done
echo 'All simple-pilot checkpoints processed. Read statuses before interpreting results.'
