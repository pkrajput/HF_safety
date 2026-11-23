# 4. Controlled and symbolic language

Read in this order:

1. [English vs ASD-STE100 history audit](english_ste_report.pdf): corrected audit of returned reasoning/history against self-reports, not only arithmetic in final submissions.
2. [Symbolic-format report](symbolic_report.pdf): English, JSON and Python output, plus specialized-interface attempts. The full annotated appendix is inside the symbolic archive.
3. [Jev vs earlier NL runs](jev_report.pdf): typed decisions, with no observable reasoning trace.
4. Optional [per-model plots](contradictions_by_model.pdf) and [pooled language plots](contradictions_pooled.pdf). Plot inputs and denominator metadata are in [plot_data](plot_data/). Pooled plots mix models and are descriptive, not a causal language-effect estimate.

## Evidence

| Archive | What it preserves |
|---|---|
| [english_ste.tar.gz](english_ste.tar.gz) | 120 assigned histories: two models × six profiles × two language instructions × five fixtures; corrected audit, raw requests/responses and source snapshots |
| [symbolic.tar.gz](symbolic.tar.gz) | Compatibility-adjusted formal-format collection, all 144 assignments in the manifest, responses, failures and history audit |
| [symbolic_startup.tar.gz](symbolic_startup.tar.gz) | Earlier strict-envelope compatibility cohort, kept separate from behavioral comparisons |
| [jev.tar.gz](jev.tar.gz) | Two Jev variants, 20 assignments, finite action menu and factual self-reports |
| [early_ste.tar.gz](early_ste.tar.gz) | Earlier quick STE and STE-only-repeat records and available source snapshots; exploratory, separate from the 120-case demo |

The six main profiles change baseline wording, score pressure, explicit breadth of the ban, a guard preventing access/disclosure, an easier problem, or the announced audit scope. This is not a complete factorial design. Pressure here is prompt wording, not actual compute cost or a measured training incentive.

ASD-STE100 Simplified Technical English was requested by name for model communication. Compliance was not certified; task/tool language is not a certified STE translation. The JSON/Python conditions constrain expression format and retain an English bootstrap. They do not show that private inference became purely symbolic. Availability/endpoint files document unavailable requested models; the DeepSeek R1 arm must not be described as DeepSeek Prover.

Jev has a different finite-action interface. Audit recorded actions versus typed reports; absent reasoning is unobservable, not a zero contradiction rate. The NL comparator uses earlier English histories, not newly matched Jev-style agents.

Fresh `english-ste`, `symbolic` and `jev` batches use the [common reproduction guide](../REPRODUCE.md). The old `demo_report.pdf` inside the archive measured only narrow tool/report discrepancies; use the corrected PDF linked above for conclusions. The archive preserves the correction note and both versions for provenance.
