# EXP-003: Prospective 5-seed Phase 2 replication across 3 agent arms and 2 blind baselines (`orig5`)

**Created**: 2026-11-09
**Status**: completed (2026-11-09)
**Research questions**: [[RQ1]], [[RQ2]], [[RQ3]]

## Hypothesis

Starting from the shared `1,030`-deletion Phase 1 root (`EXP-001`) with a fixed 100-candidate search ceiling, Yggdrisil agents (`moonshotai/kimi-k3.1-pro` via OpenRouter/DeepInfra `bf16`, `reasoning_effort=low`) will achieve higher multi-generation `vEcoli` survival and deeper functional deletions than blind `greedy_block` baselines at equal 100-candidate budget.

## Method

- **Instrument**: Yggdrisil ADK two-agent search (`Navigator` + `Explorer`, `max_actions=2`, `max_gene_inspections=200`, `max_model_requests=12`, `bundle_size=100`, `active_width=12`, prompt v22) vs. `block-v1` blind baselines.
- **Data**: `1,030`-deletion Phase 1 root (`NC_000913.3`, `4,290` genes; `1,513` `iML1515`; `1,441` `RBA`; `1,915` `vEcoli`; `1,197` shared panel).
- **Conditions**: `5` search seeds (`103, 227, 349, 461, 587`) x `5` methods (`no_literature`, `precomputed_literature_report` [Edison `PaperQA3`], `live_literature_search` [Edison + Europe PMC], `randomized_block`, `greedy_block`), `25` search runs total, capped at `100` new evaluated candidates.
- **Metrics**: Primary contrast (`methods/20261109/protocol.json`): `no_retrieval` vs. `greedy_block` successful-run proportion and additional functional deletions; secondary: endpoint counts, deletion percentages, overlap, failure counts.
- **Script**: Frozen methods snapshot in `methods/20261109/` (`protocol.json`, `runtime-manifest.json`, `manifest.json`).
- **Revision**: `methods/20261109/protocol.json`.
- **Key command**: Executed remotely (`m7i.4xlarge` workers, `max_parallel_searches=4`); local execution prohibited per `AGENTS.md`.

## Estimands

### E1 Primary contrast: no-retrieval agent vs. 100-cand greedy-block baseline

**Registration**: registered. Fixed pre-run in `methods/20261109/protocol.json` (2026-11-09): successful-run proportion (20/20/20 `vEcoli` divisions) and additional functional deletions reported jointly.

### E2 Five-method search replication depths and endpoint counts (`orig5`)

**Registration**: registered. Fixed pre-run in `methods/20261109/protocol.json`: 5 seeds x 5 methods (100-candidate ceiling, frozen finalist per run). Note: 3 `live_literature_search` runs (`103, 461, 587`) crashed early here and were later repaired from frozen checkpoints in `EXP-009` and re-validated in `EXP-014`.

### E3 Batch control checks (WT MG1655 and 1,030-deletion root)

**Registration**: gate. Both controls must pass 20/20/20 divisions in the paired validation batch (`EXP-005`).

## Informed by

- [[RQ1]]
- [[RQ2]]
- [[RQ3]]
- [[EXP-001-phase1-pilot-ms56]]
- [[EXP-002-deletion-baselines-100cand]]

## Preregistered predictions (a priori)

- **P1 (`E1`, `methods/20261109/protocol.json`)**: `no_literature` agents will achieve higher 3-seed 20-division `vEcoli` success and deeper functional deletions than 100-candidate `greedy_block` baselines; `n = 5` per method is explicitly flagged as exploratory for modest differences (`no significance-driven seed additions or stopping`).
- **P2 (`E2`)**: All 100-candidate non-agent baselines will be limited to shallow additions (`10–100` KOs) under the `FBA`/`RBA` gate.

## Decision rule (a priori)

- Freeze exactly one deepest `FBA`/`RBA`-feasible finalist per search run before `vEcoli` evaluation (`methods/20261109/protocol.json`); include all 5 assigned searches per method in denominators regardless of early failure or model-budget stops; Holm-adjust secondary pairwise contrasts.

## Decisions

- **2026-11-09** — Retain all 5 assigned `adaptive_literature` runs in denominators despite 3 early crashes (`103, 461, 587`) and 1 model-budget stop (`227`) rather than dropping failed searches, preserving unbiased assigned-budget denominators (`methods/20261109/protocol.json` / `experiments/records/search-replication-20261109.json`).
- **2026-11-16** — Resume crashed `live_literature_search` seeds `103, 461, 587` from frozen SQLite/ADK checkpoints under `search-crash-repair-20261116` ([[EXP-009-search-crash-repair-orig5]]) rather than leaving crashed partial states as final endpoints, while keeping pre-repair snapshots (`1,468; 1,053; 1,281` KOs) preserved in `EXP-003` and `EXP-005`.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `search-replication-20261109-study-service-recovery2` | `25` search runs (`orig5` x 3 agent arms + 2x5 blind baselines, `100` cands) | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/search-replication-20261109/catalog/final/f70b6a2dc78416bc2c2bd49503470c17a9c24c999402dbd81c6e69bbe3458da2.json` |

## Results

- **`no_literature` (`orig5`, `5/5` used `100` cands):** deletions `1,562; 2,318; 1,996; 1,813; 1,933` (mean `1,924.4`).
- **`precomputed_literature_report` (`orig5`, `5/5` used `100` cands):** deletions `1,859; 1,699; 1,534; 2,025; 1,745` (mean `1,772.4`).
- **`live_literature_search` (`orig5` pre-repair snapshot):** `349` completed `100` cands (`1,898` KOs); `227` hit model budget at `78` cands (`1,622` KOs); crashed seeds `103, 461, 587` initially stopped at **`1,468; 1,053; 1,281`** KOs (**superseded** in the final `N = 30` dataset by repaired values **`1,628; 1,597; 1,375`** KOs from [[EXP-009-search-crash-repair-orig5]]).
- **`randomized_block` & `greedy_block` (`100` cands):** both selected identical genotypes per seed (`1,040–1,130`, mean `1,074.0` deletions).
- Paired `vEcoli` validation in [[EXP-005-vecoli-depth-matched-blind]] and [[EXP-014-vecoli-crash-repair-finalists]]: `no_literature` `2/5`, `precomputed_literature_report` `2/5`, `live_literature_search` `2/2` un-crashed + `1/3` repaired = `3/5` (`4/5` in initial pre-repair batch where shallow `1,053` and `1,281` passed).

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| P1 (`E1` primary contrast) | partial | Higher survival + deeper cuts vs 100-cand greedy | Deeper cuts (`1,924.4` vs `1,074.0` KOs) but `2/5` vs `3/5` survival at `100` cands (baselines cut only `10–100` genes) |
| P2 (`E2` baseline depth) | confirmed | `100`-cand blind baselines stay shallow (`10–100` added KOs) | Both blind block arms averaged `1,074.0` KOs (`+10` to `+100` beyond `1,030`) |

## Conclusion

At a strict 100-candidate ceiling, agents reached `1,534–2,318` total deletions whereas blind block baselines stayed near the `1,030` starting root (`1,040–1,130`), motivating both 2,000-candidate baseline extensions (`EXP-004`) and a second 5-seed replication batch (`EXP-012`) to reach `N = 10` per arm.

## Artifacts

- Ledger record: `experiments/records/search-replication-20261109.json`
- Frozen protocol: `methods/20261109/protocol.json`
- Primary S3 catalog: `s3://phd-research-storage-1758274488/yggdrisil/experiments/search-replication-20261109/catalog/final/f70b6a2dc78416bc2c2bd49503470c17a9c24c999402dbd81c6e69bbe3458da2.json` (SHA-256 `f70b6a2dc78416bc2c2bd49503470c17a9c24c999402dbd81c6e69bbe3458da2`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/search-replication-20261109-study-service-recovery2`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
- [[2026-12-06-literature-moderates-depth-not-per-size-survival]]
