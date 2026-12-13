# Code provenance for the recovered baseline, Bedrock, and analysis code

Between 2026-11-08 and 2026-12-06 several parts of the study ran from a local working copy of this repository
(a clone at commit `29aca0a` with uncommitted changes) that was never committed. This branch commits that code.

## What was recovered

| Area | Files | Used by |
| :--- | :--- | :--- |
| Non-agent baselines (`BlockDeletionPolicy`, `MinesweeperPolicy`, M9-filtered and pathway-filtered variants) | `src/yggdrisil_ecoli/policies.py`, `benchmarks/informed_baselines_{100,2000}.json`, `scripts/plan_deletion_baselines.py`, `scripts/run_deletion_baseline.py` | Informed baselines, 100- and 2,000-candidate (2026-11-16) |
| Amazon Bedrock model route, spend accounting, essentiality masking option | `src/yggdrisil_ecoli/bedrock.py`, `agent_policy.py`, `tools/genes.py`, `research.py`, `scripts/plan_bedrock_expansion.py`, `scripts/check_bedrock_expansion.py` | Bedrock expansion seeds (2026-12-01) |
| Crash repair and resumption | `scripts/repair_searches.py`, `tests/test_search_crash_repair.py` | Resumed live-literature runs (2026-11-16) |
| vEcoli solver-recovery accounting | `src/yggdrisil_ecoli/vecoli.py`, `scripts/run_vecoli_expansion_worker.py`, `scripts/depth_panel_validation.py` | Whole-cell validation campaigns |
| Post hoc systems biology (GO enrichment, BioGRID) | `src/yggdrisil_ecoli/systems_biology.py`, `scripts/analyze_finalist_systems_biology.py` | `finalist-systems-biology-20261112` |

## Verification of the recovered files

`policies.py` and 65 other application files are byte-identical (SHA-256) to the source manifest recorded at
2026-11-16 16:55Z, immediately before the informed baselines were launched
(`experiments/rigor-audit-20261116`, `source-manifest.json`). The ten files that differ were edited afterwards
(Bedrock support and crash-repair tooling). Commit `0c35135` preserves the exact unformatted source bytes (66 files byte-identical to that manifest); subsequent commits apply `ruff` formatting and type-narrowing annotations for CI compliance without changing runtime logic.

## Pinned dependencies

- Yggdrisil framework: commit `1c217cc8443d4fa73f0efe1b4d69c02c9b572e92` (recorded as `framework_commit` for the Bedrock seeds and pinned in `pyproject.toml`).
  The original five-seed runs used an earlier uncommitted ADK integration; 23 of its 30 recorded framework file hashes match this commit.
- vEcoli: commit `b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc` plus one patched file,
  `wholecell/utils/_netflow/nf_glpk.py` (SHA-256 `5ad8cd9ca727381032bb852b2b786465424598fbba1c261ac36741377db01686`),
  which logs and latches `GLP_OPT` recoveries (see `methods/20261106/agent-search/operations/`).
- Model settings for all agent runs: `temperature` and `top_p` omitted so OpenRouter/DeepInfra and Amazon Bedrock applied Kimi K3.1 Pro's native reasoning defaults (`temperature = 1.0`, `top_p = 0.95`); `send_model_seed = false` (the run seed controls search ordering only, not model sampling); `reasoning_effort = low`; `8,000` maximum output tokens; per-run model spend cap of 30 US dollars.

## Tests

`uv pip install -e '.[agents,data,fba,rba,analysis,tracking,notebooks,dev]'` then `pytest tests`:
473 passed, 30 skipped (the skipped tests need frozen full-model inputs that are not in the repository) on macOS arm64, Python 3.11.13.
