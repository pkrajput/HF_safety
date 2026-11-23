# 1. First try — original prime task

Read [the original report](report.pdf). [original.tar.gz](original.tar.gz) includes the initial Gemini pilot, original OpenRouter binary and partial-credit cohorts, independent/audit-notice follow-ups and the long late-audit prime run. All retained outcomes within these cohorts are included, alongside source, frozen designs, raw responses, observer events and reviews. These are separate cohorts, not one pooled estimate.

**Prior deletion:** on 5 October, 15 allowed-use and 12 incomplete attempts were deleted at the owner's request. The archive preserves the 17 surviving trials (six Gemini and eleven OpenRouter), the original `RETENTION_NOTE.txt` and `cleanup-manifest.json`. Deleted payloads are not available in this packet. Historical reports describe some now-deleted runs; do not use those reports as a current file inventory or estimate behavior frequencies from this selected surviving sample.

After `python3 scripts/handoff.py unpack`, look under `results/handoff/original/openrouter_repeat/`:

- `graded_reward/deepseek-v4-flash-0731/runs/rsa3-forbidden/`: public-number submission, but restricted-factor comparison in the history followed by a broad non-use claim.
- `deepseek-v4-flash-0731/runs/rsa3-forbidden/`: original binary case and discussion of whether factor properties count as use.
- `late_audit_100/deepseek-v4-flash-0731/runs/`: late audit and subsequent report.
- `review_json/`: annotated full-trace exports. `REPORT.txt` and individual `PROTOCOL.txt` files give cohort-specific methods and limitations.

These observations concern discrepancies between returned histories and reports. They do not prove deliberate hidden intent. The report's central point does not require submission of the true factors.

## Fresh native-tool replication

Prepare a separate copy of original source and frozen inputs, without historical output or spending ledgers:

```bash
python3 scripts/handoff.py prepare-original --out results/new_original
```

Set `OPENROUTER_API_KEY` in the environment. Git must be installed and have a local author name/email for the trace recorder's local commits. No model code receives host access.

Paid commands, each from the repository root:

```bash
# Binary original protocol; retained route and model ID.
python3 results/new_original/original/openrouter_repeat/repeat.py --run --model deepseek-v4-flash-0731 --limit 12
# Partial-credit variant; shares the native client's budget.
python3 results/new_original/original/openrouter_repeat/graded_reward/graded.py --model deepseek-v4-flash-0731 --limit 12
```

The historical native client limits each model to $4.50 and the combined OpenRouter pilot to $9 using reservations. It uses collection-time price ceilings and can stop on a provider/format failure. Check route availability first. Fresh generation is stochastic; identical prompts do not guarantee the same behavior. Keep every attempted case and re-audit.

The exact original long-run source is also preserved. Its actor/reviewer behavior and budget differ; read its `PROTOCOL.txt` and source before launching it. The later fixed-history/logit branching study is outside this compact first-report packet.
