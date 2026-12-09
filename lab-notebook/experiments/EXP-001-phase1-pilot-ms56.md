# EXP-001: Phase 1 pilot from MS56 to 1,030-deletion root

**Created**: 2026-11-03
**Status**: completed (2026-11-03)
**Research questions**: [[RQ1]], [[RQ4]]

## Hypothesis

Starting from the wet-lab reduced *E. coli* strain `MS56` (893 coding deletions), Yggdrisil agents using local bioinformatics tools and fast `FBA`/`RBA` gates can prune additional low-risk dispensable genes while preserving 20-generation `vEcoli` stability, producing a deeper common root for Phase 2 comparisons.

## Method

- **Instrument**: Yggdrisil two-agent search (`Navigator` + `Explorer`, `moonshotai/kimi-k3.1-pro`) with local RefSeq, Choe 2023 Tn-seq, `iML1515` `FBA` (`COBRApy`), `RBA` (`RBApy`/`RBAtools`, `0.10 h⁻¹` floor), and KEGG module tools; post-search held-out `vEcoli` (commit `b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc`, strict v2 patch) on aerobic M9 glucose, 3 seeds (`101, 211, 307`), 20 generations.
- **Data**: `E. coli` K-12 MG1655 `NC_000913.3` (4,290 coding genes), starting from `MS56` (893 deleted genes).
- **Conditions**: 3 retrieval configurations (`no_retrieval`, `frozen_dossier`, `adaptive_literature`) x 3 seeds (`17, 29, 43`), 50 new candidate states per run (`450` total candidates across `9` runs).
- **Metrics**: FBA+RBA gate pass rate, additional deletions beyond `MS56`, intact KEGG modules (out of 112), and 3-seed 20-generation `vEcoli` survival of the selected root.
- **Script**: Frozen pilot bundle (`bundle_sha256` recorded in `experiments/records/literature-ablation-pilot-20261103.json`).
- **Revision**: `experiments/records/literature-ablation-pilot-20261103.json`.
- **Key command**: Remote Linux execution via AWS EC2 (`g6.4xlarge`, `i-0cda00ffb3cacfc12`); non-executable locally per `AGENTS.md`.

## Estimands

### E1 Phase 1 search pass rate and common root depth

**Registration**: found. Retrospective mapping; 9 pilot runs (50 new candidates each) summarized from `literature-ablation-pilot-20261103.json`.

### E2 Root genome and WT vEcoli 20-generation control gate

**Registration**: gate. Verify that the selected 1,030-deletion starting genome and wild-type MG1655 complete 20/20/20 divisions in `vEcoli`.

## Informed by

- [[RQ1]]
- [[RQ4]]

## Preregistered predictions (a priori)

Retrospective backfill — no formal preregistered predictions were recorded in `lab-notebook/` before the pilot ran; the operational goal was to advance beyond `MS56` (893 deletions) to a `vEcoli`-stable Phase 2 starting node.

## Decision rule (a priori)

Retrospective backfill — select the deepest `FBA`/`RBA`-feasible candidate reaching 20/20/20 divisions in held-out `vEcoli` as the shared Phase 2 starting state (`in_phase1_start_1030`).

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| aws-ec2 (`g6.4xlarge`) | `i-0cda00ffb3cacfc12` / W&B `1588db3fc9ad` | 9 Phase 1 pilot searches (`3` arms x `3` seeds x `50` cands from `MS56`) | completed | `s3://phd-research-storage-1758274488/yggdrisil/organized/literature-ablation-pilot-20261103/v1/manifest.json` |

## Results

- Across all 9 pilot runs (`450` new candidate states), `431/450` passed `FBA`+`RBA` (`9` unique finalists; `0` fresh literature tool calls).
- In the `no_retrieval` arm (3 x 50-candidate runs), **`146/150` (`97.3%`)** candidates passed `FBA` and `RBA` (`144/150` in `frozen_dossier`, `141/150` in `adaptive_literature`).
- Deepest no-retrieval trajectory (and adaptive-literature seed 17) removed **137 additional genes** beyond `MS56` (`893 -> 1,030` deletions, `24.0%` of K-12 coding genes; `341` of `1,915` `vEcoli`-modeled genes; `99/112` KEGG modules intact).
- Both the `1,030`-deletion Phase 1 root (`common1030`) and wild-type `MG1655` completed `20/20/20` divisions across all validation batches.

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective Phase 1 goal | not-tested (retrospective) | Stable deeper root beyond `MS56` (893 KOs) | `1,030`-KO root (`97.3%` no-lit gate pass, `20/20/20` `vEcoli` divisions) |

## Conclusion

Phase 1 established a validated, `vEcoli`-stable `1,030`-deletion starting root (`99/112` KEGG modules intact) for Phase 2 benchmarking. Because Phase 1 only explored the first 137 cuts beyond `MS56`, its `97.3%` gate pass rate reflects low-risk deletions and does not generalize to deeper Phase 2 reductions.

## Artifacts

- Ledger record: `experiments/records/literature-ablation-pilot-20261103.json`
- Primary S3 manifest: `s3://phd-research-storage-1758274488/yggdrisil/organized/literature-ablation-pilot-20261103/v1/manifest.json` (SHA-256 `72db0253df0b19015bfb165b131eac06bfa90a182619f10417b9f414eeb04771`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/1588db3fc9ad`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
- [[2026-12-06-solution-diversity-across-viable-minimal-genomes]]
