# EXP-012: Phase 2 agent expansion batch across 5 new seeds on Amazon Bedrock (`exp5`)

**Created**: 2026-12-01
**Status**: completed (2026-12-01)
**Research questions**: [[RQ1]], [[RQ3]]

## Hypothesis

Replicating the three Phase 2 Yggdrisil agent arms across five fresh random seeds (`701, 809, 911, 1013, 1117`) using Amazon Bedrock (`global.moonshotai.kimi-k3.1`, prompt v23) will achieve deletion depths and provider parity consistent with the initial `orig5` OpenRouter batch (`EXP-003`), expanding Phase 2 to `N = 10` per arm (`N = 30` total).

## Method

- **Instrument**: Yggdrisil ADK two-agent search (`global.moonshotai.kimi-k3.1`, Amazon Bedrock Flex tier `us-east-1`, `reasoning_effort=low`, prompt v23, `100`-candidate budget).
- **Data**: Identical `1,030`-deletion Phase 1 root (`EXP-001`) and local bioinformatics / `FBA` / `RBA` tools.
- **Conditions**: `5` new seeds (`701, 809, 911, 1013, 1117`) x `3` configurations (`no_literature`, `precomputed_literature_report`, `live_literature_search`), `15` search runs total.
- **Metrics**: Realized candidate counts, deleted coding genes, and batch parity vs. `orig5` (`EXP-015`).
- **Script**: Recorded in `experiments/records/search-expansion-bedrock-20261201-v4.json`.
- **Revision**: `experiments/records/search-expansion-bedrock-20261201-v4.json`.
- **Key command**: Remote Linux execution via Bedrock Flex tier.

## Estimands

### E1 Phase 2 `exp5` agent deletion depths and realized candidate counts (`n = 15`)

**Registration**: found. Retrospective mapping of `search-expansion-bedrock-20261201-v4` (`exp5` replication expansion).

## Informed by

- [[RQ1]]
- [[RQ3]]
- [[EXP-001-phase1-pilot-ms56]]
- [[EXP-003-search-replication-orig5]]

## Preregistered predictions (a priori)

Retrospective backfill — added `5` fresh seeds (`exp5`) on Bedrock to raise statistical power from `n = 5` to `n = 10` per arm; parity against `orig5` was tested after `EXP-013` and `EXP-014` (`EXP-015`).

## Decision rule (a priori)

Retrospective backfill — freeze all 15 deepest `FBA`/`RBA`-feasible finalists and validate all 15 in held-out 3-seed `vEcoli` (`EXP-013`).

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux + Amazon Bedrock | W&B `search-expansion-bedrock-20261201-v4-study` | `15` Phase 2 `exp5` agent searches (`seeds 701–1117` x `3` arms) | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/search-expansion-bedrock-20261201-v4/search-expansion-bedrock-20261201-v4-study/final-catalog/415b7f8a980f3bf60f8bd76d787f0c07bddf3f2296adeda38b680c9e640476b8.tar.gz` |

## Results

- **`no_literature` (`exp5`, `5/5` at `100` cands):** `2,144; 1,608; 1,446; 1,445; 1,974` KOs (mean `1,723.4`).
- **`precomputed_literature_report` (`exp5`, `5/5` at `100` cands):** `1,711; 2,006; 1,272; 1,795; 2,140` KOs (mean `1,784.8`).
- **`live_literature_search` (`exp5`, `80–100` cands):** `1,629 (100); 1,563 (88); 1,616 (85); 1,671 (100); 1,424 (80)` KOs (mean `1,580.6`).
- All 15 finalists were transferred cleanly to held-out `vEcoli` validation in [[EXP-013-vecoli-bedrock-expansion-exp5]].

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective `exp5` expansion | not-tested (retrospective) | Replicate 3 agent arms on 5 new seeds | `15` clean finalists (`1,272–2,144` KOs) |

## Conclusion

The `exp5` Bedrock expansion completed all 15 agent runs cleanly (`1,272–2,144` KOs), reproducing the shallower stopping behavior in `live_literature_search` (`1,580.6` mean KOs) relative to `no_literature` (`1,723.4`) and `precomputed_literature_report` (`1,784.8`).

## Artifacts

- Ledger record: `experiments/records/search-expansion-bedrock-20261201-v4.json`
- Primary S3 archive: `s3://phd-research-storage-1758274488/yggdrisil/experiments/search-expansion-bedrock-20261201-v4/search-expansion-bedrock-20261201-v4-study/final-catalog/415b7f8a980f3bf60f8bd76d787f0c07bddf3f2296adeda38b680c9e640476b8.tar.gz` (SHA-256 `415b7f8a980f3bf60f8bd76d787f0c07bddf3f2296adeda38b680c9e640476b8`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/search-expansion-bedrock-20261201-v4-study`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
- [[2026-12-06-literature-moderates-depth-not-per-size-survival]]
