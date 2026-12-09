# EXP-009: Checkpoint repair of crashed `orig5` live-literature runs (`seeds 103, 461, 587`)

**Created**: 2026-11-16
**Status**: completed (2026-11-16)
**Research questions**: [[RQ1]], [[RQ3]]

## Hypothesis

Resuming the three `orig5` `live_literature_search` runs (`103, 461, 587`) that crashed during `EXP-003` from their preserved SQLite search graphs and ADK session databases will allow them to continue exploration up to their remaining step/model-call budgets without changing the search rules or resetting budgets.

## Method

- **Instrument**: Identical `orig5` live-literature search configuration (`moonshotai/kimi-k3.1-pro` via OpenRouter/DeepInfra `bf16`, `reasoning_effort=low`, prompt v22, Europe PMC research subagent + Edison report).
- **Data**: Preserved SQLite graphs and `agents.sqlite` checkpoints from [[EXP-003-search-replication-orig5]] (`seeds 103, 461, 587`).
- **Conditions**: Resumed strictly from saved checkpoints (`search-crash-repair-20261116`), preserving original `100`-candidate ceilings and model/step caps without altering evaluators.
- **Metrics**: Realized candidates evaluated and deepest `FBA`/`RBA`-feasible deletions nominated per seed.
- **Script**: Recorded in `experiments/records/search-crash-repair-20261116.json`.
- **Revision**: `experiments/records/search-crash-repair-20261116.json`.
- **Key command**: Remote Linux (`search-crash-repair-20261116-attempt-4`).

## Estimands

### E1 Repaired deletion depths and realized candidate counts (`seeds 103, 461, 587`)

**Registration**: found. Post-crash operational recovery resuming saved `EXP-003` checkpoints (`1,628; 1,597; 1,375` KOs supersede pre-repair `1,468; 1,053; 1,281` KOs in the final `N = 30` dataset).

## Informed by

- [[RQ1]]
- [[RQ3]]
- [[EXP-003-search-replication-orig5]]
- [[EXP-005-vecoli-depth-matched-blind]]

## Preregistered predictions (a priori)

Retrospective backfill — post-crash recovery resuming existing `EXP-003` checkpoints under unchanged budget rules; pre-repair outcomes in `EXP-005` had already been observed.

## Decision rule (a priori)

Retrospective backfill — freeze the deepest `FBA`/`RBA`-feasible state from each resumed graph and forward all three repaired nominees to held-out `vEcoli` validation (`EXP-014`).

## Decisions

- **2026-11-16** — Supersede the crashed `orig5` `live_literature_search` endpoints from [[EXP-003-search-replication-orig5]] (`1,468; 1,053; 1,281` KOs) with checkpoint-resumed endpoints (`1,628; 1,597; 1,375` KOs) rather than retaining mid-crash artifacts in the final `N = 30` cohort, while preserving the pre-repair snapshot in `EXP-003`, `EXP-005`, and `EXP-010`. Source: `experiments/records/search-crash-repair-20261116.json`.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `search-crash-repair-20261116-final-audit` | Resume `orig5` `live_literature_search` seeds `103, 461, 587` | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/search-crash-repair-20261116/final-audit/evidence/e248bd566ea44fd64035b14a626d59b49dc67a7b390a8b94aae89dafe638b4fb.json` |

## Results

- Seed `103`: resumed to **`91`** realized candidates, **`1,628`** deleted genes (supersedes pre-repair `1,468`).
- Seed `461`: resumed to **`56`** realized candidates, **`1,597`** deleted genes (supersedes pre-repair `1,053`).
- Seed `587`: resumed to **`49`** realized candidates, **`1,375`** deleted genes (supersedes pre-repair `1,281`).
- Held-out `vEcoli` results for these three repaired finalists are recorded in [[EXP-014-vecoli-crash-repair-finalists]].

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective checkpoint resumption | not-tested (retrospective) | Complete remaining search trajectory from checkpoints | Resumed to `91, 56, 49` cands (`1,628; 1,597; 1,375` KOs) |

## Conclusion

Checkpoint resumption allowed the three crashed `orig5` live-literature runs to advance deeper (`1,375–1,628` KOs across `49–91` realized candidates) before held-out `vEcoli` testing in [[EXP-014-vecoli-crash-repair-finalists]]. Because resumption occurred after `EXP-005` was observed, this arm repair is explicitly documented as a checkpoint recovery rather than an untouched initial batch.

## Artifacts

- Ledger record: `experiments/records/search-crash-repair-20261116.json`
- Primary S3 audit: `s3://phd-research-storage-1758274488/yggdrisil/experiments/search-crash-repair-20261116/final-audit/evidence/e248bd566ea44fd64035b14a626d59b49dc67a7b390a8b94aae89dafe638b4fb.json` (SHA-256 `e248bd566ea44fd64035b14a626d59b49dc67a7b390a8b94aae89dafe638b4fb`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/search-crash-repair-20261116-final-audit`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
- [[2026-12-06-literature-moderates-depth-not-per-size-survival]]
