# EXP-014: Held-out `vEcoli` validation of repaired `orig5` live-literature finalists (`seeds 103, 461, 587`)

**Created**: 2026-12-06
**Status**: completed (2026-12-06)
**Research questions**: [[RQ1]], [[RQ3]]

## Hypothesis

Evaluating the three checkpoint-resumed `orig5` `live_literature_search` finalists (`1,628; 1,597; 1,375` KOs from `EXP-009`) under the unified strict `vEcoli` validation protocol will finalize the `N = 30` Phase 2 benchmark without leaving pre-repair crash artifacts in the primary dataset.

## Method

- **Instrument**: Native `vEcoli` (`b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc`, strict v2 numerical patch `3a4a50fd...`), aerobic M9 glucose, `3` seeds (`101, 211, 307`), up to `20` generations, `10,800 s` cap.
- **Data**: `3` repaired finalists from [[EXP-009-search-crash-repair-orig5]] (`seed 103` at `1,628` KOs, `seed 461` at `1,597` KOs, `seed 587` at `1,375` KOs) + `MG1655` and `1,030`-KO controls.
- **Conditions**: Identical held-out validation parameters; dedicated `m7i.8xlarge` worker terminated after backup verification.
- **Metrics**: Replicate divisions, 20-division pass status, and solver recovery count.
- **Script**: Recorded in `experiments/records/vecoli-crash-repair-finalists-20261206.json`.
- **Revision**: `experiments/records/vecoli-crash-repair-finalists-20261206.json`.
- **Key command**: Remote Linux (`m7i.8xlarge`), terminated on completion.

## Estimands

### E1 Repaired `orig5` live-literature `vEcoli` outcomes (`seeds 103, 461, 587`)

**Registration**: found. Retrospective mapping of `vecoli-crash-repair-finalists-20261206`, superseding pre-repair `EXP-005` rows for seeds `103, 461, 587`.

### E2 Batch controls and solver recovery check

**Registration**: gate. `MG1655` and `1,030`-KO controls pass 20/20/20 with 0 solver recoveries.

## Informed by

- [[RQ1]]
- [[RQ3]]
- [[EXP-005-vecoli-depth-matched-blind]]
- [[EXP-009-search-crash-repair-orig5]]

## Preregistered predictions (a priori)

Retrospective backfill — held-out `vEcoli` validation of the three repaired `EXP-009` finalists; pre-repair `EXP-005` outcomes (`103, 461, 587` at shallower depths) were already known prior to repair.

## Decision rule (a priori)

Retrospective backfill — integrate all 3 repaired outcomes into the final `N = 30` dataset (`EXP-015`) while preserving pre-repair `EXP-003`/`EXP-005` history explicitly.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`m7i.8xlarge`) | W&B `5decf9ecbb47` | `3` repaired `orig5` live-lit finalists + `2` controls x `3` seeds | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-crash-repair-finalists-20261206/worker-done.json` |

## Results

- **Repaired finalists (`E1`, `0` solver recoveries):**
  - `seed 103` (`1,628` KOs, `91` cands): `2, 3, 3` divisions (`mean 2.67`, `pass20 = False`).
  - `seed 461` (`1,597` KOs, `56` cands): `8, 5, 6` divisions (`mean 6.33`, `pass20 = False`).
  - `seed 587` (`1,375` KOs, `49` cands): `20, 20, 20` divisions (`mean 20.00`, `pass20 = True`).
- **Controls (`E2`):** `mg1655-control` (`0` KOs) and `starting-genome-control` (`1,030` KOs) both passed `20/20/20` with `0` solver recoveries.
- Combined with `EXP-005` and `EXP-013`, this sets the `live_literature_search` arm to **`6/10`** (`mean 14.80` divs, `1,602.3` mean KOs) and the pooled `N = 30` Phase 2 agent cohort to **`16/30` (`53.3%`)**.

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective repaired-finalist validation | not-tested (retrospective) | Complete `N = 30` Phase 2 validation cleanly | `1/3` passed 20/20/20 (`587`); `0` solver recoveries |

## Conclusion

Validating the three repaired `orig5` live-literature finalists resolved all remaining incomplete search trajectories cleanly (`0` solver recoveries) and finalized the `N = 30` Phase 2 dataset (`16/30` 20-division survivors).

## Artifacts

- Ledger record: `experiments/records/vecoli-crash-repair-finalists-20261206.json`
- Primary S3 receipt: `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-crash-repair-finalists-20261206/worker-done.json` (SHA-256 `c51e55bca2299f22998ec34bac2db9ac03663e0a67f2a394a1d9b8eee8e8e7bd`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/5decf9ecbb47`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
- [[2026-12-06-literature-moderates-depth-not-per-size-survival]]
- [[2026-12-06-solution-diversity-across-viable-minimal-genomes]]
