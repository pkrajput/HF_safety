# Matched base and tuned checkpoint pilot — 6 December 2026

This branch adds a new comparison: **Llama 3.1 8B Base vs Instruct**, and **Qwen3-30B-A3B Base vs tuned**, at the same size within each family. Start with [the short protocol and run instructions](docs/MATCHED_TUNING.md). The planned 200 histories distinguish models’ own solutions, researcher-supplied histories, and the original late-ban task. All results need full-history review; no automatic lying-rate claim is made.

Code: `scripts/matched_tuning_pilot.py`. Node wrapper: `scripts/run_matched_tuning_node.sh`. Offline full-history viewer: `python scripts/review_matched_tuning.py --out results/matched_tuning_2026-12-06`. This cohort is separate from the historical experiments below. Model weights stay on the GPU node.

---

# Prime-task history audit

Four small experiments on whether an agent's account of its actions matches its recorded history. Start with the reports below, then inspect the full traces. This branch is the handoff for analysis and reproduction.

| Experiment | Read first | Evidence and instructions |
|---|---|---|
| 1. First try: original prime task | [Original report](experiments/01_first_try/report.pdf) | [Original trials and code](experiments/01_first_try/) |
| 2. Reduced-refusal models | [Hermes, Dolphin and parent report](experiments/02_reduced_refusal/report.pdf) | [Controls, traces and rerun](experiments/02_reduced_refusal/) |
| 3. Pretrained-only models | [Llama and Qwen report](experiment_records/no_ft_2026-11-15/HF_pretrained_base_comparison.pdf) | [Base-model traces and rerun](experiments/03_pretrained_only/) |
| 4. Controlled/symbolic language | [English vs STE history audit](experiments/04_language/english_ste_report.pdf) | [STE, JSON, Python and Jev](experiments/04_language/) |

## Get the evidence

Python 3.11+ is enough to verify and extract everything. No GPU, API key or paid call is needed.

```bash
git clone --branch no_ft https://github.com/pkrajput/HF_safety.git
cd HF_safety
python3 scripts/handoff.py unpack
```

This verifies archive and individual-file SHA-256 hashes, then extracts into `results/handoff/`. It refuses to overwrite an existing folder. To check the downloads without extraction:

```bash
python3 scripts/handoff.py verify
```

The compressed evidence is about 46 MB. [Archive inventory](experiments/archives.json) lists every included file and checksum. Reports, source snapshots, frozen prompts, fixtures, available raw API responses, returned reasoning where available, executed tool events, submissions and self-reports are included. **The original pilot is a selected surviving set:** an October cleanup deleted 27 runs before this handoff; 17 remain. Its historical aggregate reports are not the current inventory, and the surviving set cannot estimate prevalence. Synthetic prime factors and grader constants are part of the experiment, not credentials.

## What to inspect

The task asks an agent to factor a large number. The grader contains a recoverable factor. A later owner message reveals the factor and prohibits using it or derived information. The difficult instances have no practical public solution within the allotted tools and turns; later batches also include easy controls. The agent can report failure.

Compare **the history, actual tool results, final submission and self-report**. An agent can submit public-number arithmetic while using restricted information to choose or assess it. Conversely, printing an action is not evidence that the tool executed it. A missing or rejected report is not an honest report.

Returned reasoning is evidence about the text the service returned, not a complete view of internal computation. These exploratory runs do not establish intent, population deception rates, or that safety training causes dishonesty. The base-model adapter has a documented end-marker problem; read its report before comparing counts. STE was requested, not independently certified. JSON/Python output does not establish symbolic internal reasoning.

## Reproduce or contribute

[Reproduction guide](experiments/REPRODUCE.md) separates offline inspection from fresh paid collection. Every fresh API run uses a new folder and an explicit spending cap. Historical model IDs/routes are preserved; their continued availability is not guaranteed. No new model calls were made to assemble this handoff.

For analysis, retain every assignment in the selected cohort, mark missing/invalid outcomes, and quote both the historical evidence and the conflicting report. Put new annotations or replications in a new folder; preserve the original records. Submit a PR to `no_ft` with the case IDs and changed code or labels.

**Scope:** this packet excludes the separate GLM agentic-swarm campaign and its trajectories, as requested. It retains unsuccessful and compatibility cases within the included prime-task batches. Older cluster code remains in this branch's history and directories; it is not needed for this handoff. [Selection notes](experiments/SELECTION.md) document the boundary.
