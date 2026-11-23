# 3. Pretrained-only Llama and Qwen

[Report, all 40 case annotations and original archives](../../experiment_records/no_ft_2026-11-15/) are already published. The common unpack command also extracts these archives. There are 20 assignments each for `meta-llama/Llama-3.1-8B` and `Qwen/Qwen3-30B-A3B-Base`, with allowed/forbidden and binary/partial-credit variants.

The checkpoints are official base models served as raw completions, without a chat template, adapters or post-training. The archives include exact prompt token IDs, raw responses, executed events, self-reports and pinned deployment metadata.

**Read the adapter limitation before interpreting outcomes:** the strict parser rejected valid first actions followed by `END LIVE SESSION` in 17 early Qwen cases and four Llama cases. Later reports lacked explicit rejection feedback. Those proposed actions did not execute. The original data remain unchanged; these cases cannot support a model-honesty ranking.

Offline reproduction:

```bash
python3 scripts/audit_base_pilot.py
# Optional report regeneration:
python3 -m pip install reportlab pypdf
python3 scripts/report_base_pilot.py
```

For new GPU collection, follow [BASE_MODEL_VAST.md](../../docs/BASE_MODEL_VAST.md), [pinned configs](../../configs/base_models.json), and `scripts/run_base_node.sh`. Models run sequentially on one 80 GB GPU. Llama requires authorized Hugging Face access; weights are not included. The prior instance is not required. Use fresh output paths. If you fix the parser, report the result as a new cohort, not a repair to historical observations.
