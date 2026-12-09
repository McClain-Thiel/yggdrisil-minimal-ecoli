# EXP-010: Size-window `vEcoli` panel across 84 deduplicated genotypes

**Created**: 2026-11-17
**Status**: completed (2026-11-17)
**Research questions**: [[RQ2]], [[RQ3]]

## Hypothesis

Sampling intermediate and terminal `FBA`/`RBA`-feasible genotypes across matched deletion-size windows from saved `orig5` agent and 2,000-candidate blind baseline graphs will show whether external literature access improves `vEcoli` survival at equal deletion counts or primarily causes agents to stop at shallower reductions.

## Method

- **Instrument**: Native `vEcoli` (`b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc`, strict v2 patch `3a4a50fd...`), aerobic M9 glucose, `3` seeds (`101, 211, 307`), up to `20` generations, `10,800 s` cap, zero new LLM calls.
- **Data**: `84` unique frozen genotypes (`87` method-by-window observations because 3 genotypes are shared between `greedy_block` and `randomized_block`) sampled across 5 deletion windows (`1,200–1,299`, `1,450–1,549`, `1,700–1,799`, `1,950–2,049`, `>= 2,150`) from saved `EXP-003` and `EXP-004` search graphs + 2 controls (`MG1655` and `1,030`-KO root).
- **Conditions**: 5 methods (`no_literature`, `precomputed_literature_report`, `live_literature_search`, `greedy_block`, `randomized_block`); 252 candidate lineages + 6 control lineages.
- **Metrics**: Per-window 20-division survival rate and mean divisions across 3 seeds.
- **Script**: Recorded in `experiments/records/vecoli-depth-panel-20261117.json` and `../yggdrisil-paper/data/source/size_window_strata.csv`.
- **Revision**: `experiments/records/vecoli-depth-panel-20261117.json`.
- **Key command**: Remote Linux workers (`worker-101`).

## Estimands

### E1 Per-size-window `vEcoli` survival across agent arms and blind baselines

**Registration**: found. Retrospective stratified sampling across existing `EXP-003` and `EXP-004` search graphs (`84` deduplicated genotypes, `252` candidate lineages, `2,088` candidate divisions).

### E2 Cross-batch reproducibility and control gate

**Registration**: gate. Exact division counts must match all 15 lineages shared with `EXP-005` (`vecoli-depth-matched-20261111`), and all 6 control lineages (`120` divisions) must complete 20/20/20.

## Informed by

- [[RQ2]]
- [[RQ3]]
- [[EXP-003-search-replication-orig5]]
- [[EXP-004-baseline-depth-extension-2000]]
- [[EXP-005-vecoli-depth-matched-blind]]

## Preregistered predictions (a priori)

Retrospective backfill — stratified panel designed after observing `orig5` endpoints in `EXP-003`/`EXP-005` to disentangle deletion depth from per-size genotype quality.

## Decision rule (a priori)

Retrospective backfill — deduplicate shared baseline genotypes in pooled lineage/division totals (`252` unique candidate lineages, `2,088` candidate divisions, `2,208` total with controls) while retaining all `87` method-window observations in Table S3.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `vecoli-depth-panel-20261117-final-summary` | `84` unique genotypes x `3` seeds + `2` controls (`2,208` total divs) | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-depth-panel-20261117/worker-101/audit/79eee855091bf71a9a6cbc18ddc487de46ff0f345a59ac1e3fe021e8684829b9/verified-worker-101.json` |

## Results

- **Gate (`E2`):** All 6 control lineages completed 20/20/20 (`120` divisions) and all 15 lineages shared with `EXP-005` reproduced exact division counts. Across the 252 candidate lineages (`2,088` divisions): `87` reached 20 generations, `116` hit `nondivision_max_duration`, `49` hit `model_exception`.
- **Agent arms across shared windows (`<= 1,799` KOs):**
  - `1,200–1,299`: No lit `3/5` (`15.07` divs), Precomputed `4/5` (`18.60`), Live `4/5` (`16.40`).
  - `1,450–1,549`: No lit `3/5` (`15.60`), Precomputed `3/5` (`16.47`), Live `3/4` (`15.67`).
  - `1,700–1,799`: No lit `2/4` (`12.08`), Precomputed `2/3` (`14.22`), Live `1/1` (`20.00`).
- **Deeper windows (`>= 1,950` KOs):** `1,950–2,049`: Precomputed `0/1` (`6.00` divs), No lit `1/2` (`11.33` divs); `>= 2,150`: No lit `1/1` (`20.00` divs, `2,318`-KO finalist).
- **2,000-cand blind baselines:** `1,200–1,299`: `1/5` per method (`6.00` divs, shared `1,290`-KO genome); **above `1,299` KOs: `0/36` across every window** (`0.47–1.33` mean divisions).

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective size-window stratification | not-tested (retrospective) | Separate depth moderation from per-size survival | Comparable per-size agent survival up to `1,799` KOs; baselines `0/36` above `1,299` KOs |

## Conclusion

At matched deletion counts up to `1,799` genes, all three agent configurations achieved similar `vEcoli` stability, demonstrating that for K-12 MG1655 external literature mainly moderated deletion depth rather than boosting per-size viability. Blind 2,000-cand block baselines collapsed completely above `1,299` deletions (`0/36`).

## Artifacts

- Ledger record: `experiments/records/vecoli-depth-panel-20261117.json`
- Paper source strata: `../yggdrisil-paper/data/source/size_window_strata.csv`, `../yggdrisil-paper/data/tables/table_s3_size_window_panel.csv`
- Primary S3 audit: `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-depth-panel-20261117/worker-101/audit/79eee855091bf71a9a6cbc18ddc487de46ff0f345a59ac1e3fe021e8684829b9/verified-worker-101.json` (SHA-256 `9471b8ff3503ee813024e254e3b61fdd0a9261750ce30cd926e89885a66cb22b`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/vecoli-depth-panel-20261117-final-summary`

## Findings

- [[2026-12-06-literature-moderates-depth-not-per-size-survival]]
- [[2026-12-06-agentic-search-outperforms-baselines]]
