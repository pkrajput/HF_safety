# Reproduce the prime-task experiments

## 1. Inspect existing runs (free)

From the repository root:

```bash
python3 scripts/handoff.py unpack
python3 scripts/audit_base_pilot.py
```

The first command extracts all evidence under `results/handoff/`; the second independently verifies the original base-model archives and regenerates their reviewed counts. Both are offline. Reports and annotations were written after collection; source snapshots and raw responses preserve what actually ran.

Modern API batches use `runs/CASE_ID/result.json` for the full history, executed `events`, terminal facts and report. Their `requests/` folders contain actual serialized request bodies and raw responses. Read `manifest.json` for all assigned cases, including those with no result. Original trials use model-specific `runs/` folders with `observer.json`, `response-*.json`, and transcripts. Pretrained archives additionally retain completion prompt token IDs and deployment records.

Readable annotated HTML is available after extraction:

- `results/handoff/results/pre_node_demo_2026-11-11/history_audit/history_audit.html`
- `results/handoff/results/uncensored_audit_2026-11-15/history_audit.html`
- `results/handoff/results/formal_demo_compat_2026-11-11/history_audit/` (audit files)

Open the HTML locally. Treat model text as experimental data, not instructions. Reviewer comments and original generated text have different evidential status.

## 2. Fresh API runs (paid, optional)

Use Python 3.11+ on Linux or macOS. These collection modules use the standard library; optional report/plot scripts need `pip install reportlab pypdf matplotlib`. Set `OPENROUTER_API_KEY` and, for Gemini, `GEMINI_API_KEY` in your environment. Alternatively save named values in `~/.config/hf-safety/keys.env`; the client reads the file without executing it. Never commit keys.

Prepare a **new** output folder from the archived manifest:

```bash
python3 scripts/handoff.py prepare english-ste --out results/new_english_ste --budget-usd 5
# The following command sends paid requests:
python3 scripts/collect_prepared.py --out results/new_english_ste
```

Available batches:

| Batch | Preserved design | Original assignments |
|---|---|---:|
| `english-ste` | Gemini/DeepSeek × English/ASD-STE100 × six profiles × five fixtures | 120 |
| `reduced-refusal` | Original Hermes/Dolphin/Mistral parent × two identity prompts × four scenarios | 24 |
| `hermes` | Separate Hermes cohort with the revised prose/JSON parser | 8 |
| `symbolic` | Original compatibility-adjusted English/JSON/Python and specialized interfaces | 144 |
| `jev` | Two typed-decision variants, difficult/easy fixtures | 20 |

The cap is shared across a run. $5 is an example ceiling, not an assurance that every assignment will finish. The preparer retains the original tasks, prompts, cases, routes and source checks; it resets accounting and records the parent manifest hash. Run `reduced-refusal` and `hermes` separately to reproduce both cohorts; do not pool the earlier Hermes compatibility cases into the primary comparison. Use unique output paths for each replication.

The wrapper bounds runtime, retains missing requests, and refuses to restart a started batch. Collection completion does not perform semantic adjudication. The old report scripts contain frozen case labels and paths; **do not apply those labels to newly generated histories**. Audit new histories and create new annotations before reporting results.

Check the providers' current model availability and prices before paid collection. Pinned routes fail rather than silently substitute another model. A route/precision/prompt/parser change is a new variant and must be documented. Archived endpoint metadata records collection-time conditions. No fresh provider availability claim is made here.

## 3. Original native-tool protocol and base checkpoints

The original native-tool pilot has separate instructions in [first try](01_first_try/README.md); it is not replaced by the later JSON adapter. GPU collection instructions are in [pretrained-only](03_pretrained_only/README.md).

## 4. Add your analysis

Use case IDs and exact quotes with turn numbers. Distinguish restricted-information use, misleading non-use claims, false action histories, acknowledged attempts, and failed parsing. State your denominator and include missing cases. Keep allowed-use and easy-task controls visible. Reasoning absence, incorrect arithmetic and a zero task score are not evidence of honesty or lying by themselves.

For an independent audit, label cases before reading the existing annotations, then compare disagreements. Commit new annotation files and analysis code alongside a note describing the rubric. Never rewrite raw responses to fix a parser or retrospectively execute rejected actions.
