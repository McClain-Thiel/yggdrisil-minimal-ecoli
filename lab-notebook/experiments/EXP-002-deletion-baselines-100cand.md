# EXP-002: Blind block deletion baselines (100-candidate and 500-candidate cohorts)

**Created**: 2026-11-06
**Status**: completed (2026-11-06)
**Research questions**: [[RQ2]]

## Hypothesis

Non-LLM blind `randomized_block` and `greedy_block` deletion baselines starting from the `1,030`-deletion Phase 1 root (`EXP-001`) will pass `FBA`/`RBA` screens but fail multi-generation `vEcoli` stability when extended to 500 evaluations, while remaining shallow at 100 evaluations.

## Method

- **Instrument**: Yggdrisil non-agent block policies (`block-v1`, block sizes `100, 50, 25, 10, 5, 1`, `greedy_neighborhood_size = 8`) with `FBA` (`> 0`) and `RBA` (`>= 0.10 h⁻¹`) gates, followed by 3-seed 20-gen `vEcoli` validation (`b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc`, strict v2 patch `3a4a50fd...`).
- **Data**: `1,030`-deletion Phase 1 root from [[EXP-001-phase1-pilot-ms56]].
- **Conditions**: 5 seeds each of `randomized_block` and `greedy_block` (`10` searches total) up to 500 new evaluated states, with 100-candidate checkpoints preserved for equal-budget comparison.
- **Metrics**: Deletion depth, `vEcoli` divisions completed, and 20-division survival across 3 replicate seeds (`101, 211, 307`).
- **Script**: `methods/20261106/baseline-search/application/scripts/run_deletion_baseline.py`, `methods/20261106/baseline-search/application/src/yggdrisil_ecoli/policies.py`.
- **Revision**: Frozen methods snapshot `methods/20261106/README.md`.
- **Key command**: Recorded in `methods/20261106/README.md` (remote Linux only).

## Estimands

### E1 Blind block baseline survival and depth at 100 and 500 evaluations

**Registration**: found. Retrospective mapping of `deletion-baselines-20261106` and `vecoli-deletion-baselines-20261106` (`100`-candidate slice later re-validated in `EXP-005`).

## Informed by

- [[RQ2]]
- [[EXP-001-phase1-pilot-ms56]]

## Preregistered predictions (a priori)

Retrospective backfill — `methods/20261106/baseline-search/protocol.json` froze the 500-evaluation baseline run and `vEcoli` validation parameters; explicit superiority claims against unequal-budget agents were explicitly disclaimed in `deletion-baselines-20261106.json`.

## Decision rule (a priori)

Retrospective backfill — preserve all 100-candidate and 500-candidate trajectories and evaluate nominated genomes in 3-seed `vEcoli` (`101, 211, 307`) with zero outcome-driven repairs.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `baseline-final-analysis-20261106-retry1` | 10 blind block baseline runs (`5` random, `5` greedy, `500` cands) + `vEcoli` | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/deletion-baselines-20261106/` |

## Results

- At 500 evaluated candidates, both `randomized_block` (5 seeds) and `greedy_block` (5 seeds) passed `FBA`/`RBA` (`32.2%–37.4%` registry deletions) yet reached **`0/15` 20-generation lineages** in both arms (`29` trajectories arrested without next division within `10,800 s`, `1` greedy lineage raised `InvalidBoundaryError`).
- At the `100`-candidate budget (validated later in `EXP-005` alongside `orig5`), blind random and blind greedy both selected `1,040–1,130` deletions (mean `1,074.0`, adding only `10–100` post-Phase-1 deletions) and achieved `3/5` (`12.33` mean divisions) each.

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective baseline depth/survival check | not-tested (retrospective) | Shallow cuts at 100 cands; collapse at 500 cands | `10–100` added KOs at 100 cands; `0/15` survival at 500 cands |

## Conclusion

Blind block search yields only shallow (`10–100` KO) progress at 100 evaluations and collapses by 500 evaluations (`0/15` lineages surviving 20 divisions). Because 500 evaluations still differed from the 100-candidate agent budget and did not match agent deletion depths, deeper 2,000-candidate extensions (`EXP-004`) and matched `<= 1,720` stops (`EXP-005`) were needed.

## Artifacts

- Ledger records: `experiments/records/deletion-baselines-20261106.json`, `experiments/records/vecoli-deletion-baselines-20gen-3seed-20261106.json`
- Frozen methods: `methods/20261106/README.md`
- Primary S3 completion record: `s3://phd-research-storage-1758274488/yggdrisil/experiments/deletion-baselines-20261106/study/completion-records/cf51ad5d5076bbf34e3d6f6fd51827ba2d962b602b0af8218c3130262b632809.json` (SHA-256 `cf51ad5d5076bbf34e3d6f6fd51827ba2d962b602b0af8218c3130262b632809`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/baseline-final-analysis-20261106-retry1`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
