# EXP-013: Held-out `vEcoli` validation of `exp5` Bedrock expansion finalists (`n = 15`)

**Created**: 2026-12-01
**Status**: completed (2026-12-01)
**Research questions**: [[RQ1]], [[RQ3]]

## Hypothesis

The 15 `exp5` Bedrock agent finalists (`EXP-012`) will sustain multi-generation `vEcoli` division at rates comparable to `orig5` (`EXP-005`) with zero solver recoveries.

## Method

- **Instrument**: Native `vEcoli` (`b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc`, strict v2 patch `3a4a50fd...`), aerobic M9 glucose, `3` seeds (`101, 211, 307`), up to `20` generations, `10,800 s` cap.
- **Data**: All `15` unique `exp5` finalists from [[EXP-012-search-expansion-bedrock-exp5]] + controls.
- **Conditions**: Wave 1 + Wave 2 remote Linux workers; strict numerical policy (`0` unrecorded fallbacks).
- **Metrics**: 3-seed 20-division survival, partial-seed counts, total cell cycles, and solver recovery events.
- **Script**: Recorded in `experiments/records/vecoli-bedrock-expansion-20261201.json`.
- **Revision**: `experiments/records/vecoli-bedrock-expansion-20261201.json`.
- **Key command**: Remote Linux workers (`Wave 1` + `Wave 2`), terminated after 14,860 verified S3 files.

## Estimands

### E1 Phase 2 `exp5` 20-generation `vEcoli` survival (`n = 15`)

**Registration**: found. Retrospective mapping of `vecoli-bedrock-expansion-20261201`.

### E2 Batch control and zero-fallback gate

**Registration**: gate. Controls verified (`20/20/20`) and solver fallback generations checked (`0`).

## Informed by

- [[RQ1]]
- [[RQ3]]
- [[EXP-005-vecoli-depth-matched-blind]]
- [[EXP-012-search-expansion-bedrock-exp5]]

## Preregistered predictions (a priori)

Retrospective backfill — held-out evaluation of all 15 frozen `exp5` nominees under the identical `vEcoli` protocol used in `EXP-005`.

## Decision rule (a priori)

Retrospective backfill — retain all 15 runs unconditionally in `N = 30` pooled statistics (`EXP-015`).

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `ec73b119c591` | Wave 1 + Wave 2 `vEcoli` for `15` `exp5` finalists (`844` cycles) | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-bedrock-expansion-20261201/final-summary.json` |

## Results

- Overall `exp5` survival: **`9/15` (`60%`)** completed 20/20/20 divisions (`2` partial-seed passes, `4` zero-seed passes; `844` completed cell cycles; **`0` solver fallback generations**).
- By configuration:
  - `no_literature`: **`4/5`** (`701` at `2,144` KOs, `809` at `1,608` KOs, `911` at `1,446` KOs, `1013` at `1,445` KOs all `20/20/20`; `1117` at `1,974` KOs gave `4/3/5`, mean `16.80` divs).
  - `precomputed_literature_report`: **`2/5`** (`911` at `1,272` KOs and `1013` at `1,795` KOs `20/20/20`; mean `11.27` divs).
  - `live_literature_search`: **`3/5`** (`809` at `1,563` KOs, `911` at `1,616` KOs, `1013` at `1,671` KOs `20/20/20`; `701` gave `20/20/10`, `1117` gave `3/3/1`; mean `15.80` divs).
- Controls verified (`20/20/20`); provider parity vs. `orig5` confirmed in [[EXP-015-pooled-benchmark-statistics]].

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective `exp5` `vEcoli` validation | not-tested (retrospective) | Comparable multi-gen stability vs `orig5` | `9/15` (`60%`) 20/20/20 survival; `0` solver recoveries |

## Conclusion

Nine of 15 `exp5` Bedrock finalists survived all 20 `vEcoli` generations across 3 replicate seeds with zero solver fallbacks—including a `2,144`-KO (`49.98%`) `no_literature` design—confirming replication across providers and seeds.

## Artifacts

- Ledger record: `experiments/records/vecoli-bedrock-expansion-20261201.json`
- Primary S3 summary: `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-bedrock-expansion-20261201/final-summary.json` (SHA-256 `2910f8f0df4b62be418d2ae6d310733d55f541275a259f48269c91bebc003a7b`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/ec73b119c591`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
- [[2026-12-06-literature-moderates-depth-not-per-size-survival]]
- [[2026-12-06-solution-diversity-across-viable-minimal-genomes]]
