# Experiment index

Canonical notebook records (`EXP-001`–`EXP-016`) mapping the 14 study campaigns in `../yggdrisil-paper/data/provenance/campaigns.csv` plus the 2 pooled statistical and systems-biology analysis experiments (`EXP-015`, `EXP-016`).

> **Raw 93-record archive index:** The complete operational ledger across all historical pilots, smoke tests, and backups remains preserved in [`../experiments/index.json`](../experiments/index.json) and [`../experiments/records/`](../experiments/records/).

## Completed experiments

### Phase 1 root generation
- [[EXP-001-phase1-pilot-ms56]] (`completed`, 2026-11-03, `RQ1`, `RQ4`): Phase 1 pilot from `MS56` generating the 1,030-deletion starting node (`literature-ablation-pilot-20261103`).

### Phase 2 search & validation campaigns (`orig5`, `exp5`, baselines, size-window panel)
- [[EXP-002-deletion-baselines-100cand]] (`completed`, 2026-11-06, `RQ2`): 500-cand / 100-cand blind random and greedy block baselines (`deletion-baselines-20261106`).
- [[EXP-003-search-replication-orig5]] (`completed`, 2026-11-09, `RQ1`, `RQ2`, `RQ3`): Initial 5-seed (`orig5`) x 3 agent arms + 10 blind block searches (`search-replication-20261109`; crashed live-lit seeds `103, 461, 587` superseded by `EXP-009`/`EXP-014`).
- [[EXP-004-baseline-depth-extension-2000]] (`completed`, 2026-11-10, `RQ2`): Blind random/greedy extension to 2,000-cand ceiling with `<= 1,720` selection amendment (`baseline-depth-extension-20261110`).
- [[EXP-005-vecoli-depth-matched-blind]] (`completed`, 2026-11-11, `RQ1`, `RQ2`): Held-out 3-seed 20-gen `vEcoli` validation of `orig5` agents and `<= 1,720`-stopped blind baselines (`vecoli-depth-matched-20261111`; pre-repair seeds `103, 461, 587` superseded by `EXP-014`).
- [[EXP-006-informed-baselines-100]] (`completed`, 2026-11-16, `RQ2`): 100-cand blind and M9-filtered Minesweeper searches (`informed-baselines-100-20261116`).
- [[EXP-007-informed-baselines-2000]] (`completed`, 2026-11-16, `RQ2`): 2,000-cand Minesweeper and informed greedy searches with unattended endpoints and `<= 1,720` checkpoints (`informed-baselines-2000-20261116`).
- [[EXP-008-vecoli-informed-unattended]] (`completed`, 2026-11-16, `RQ2`): 3-seed `vEcoli` validation of 20 100-cand Minesweeper and 40 unattended 2,000-cand baseline finalists (`vecoli-informed-baselines-20261116`).
- [[EXP-009-search-crash-repair-orig5]] (`completed`, 2026-11-16, `RQ1`, `RQ3`): Checkpoint resumption of crashed `orig5` live-literature seeds `103, 461, 587` (`search-crash-repair-20261116`).
- [[EXP-010-vecoli-size-window-panel]] (`completed`, 2026-11-17, `RQ2`, `RQ3`): 84-genotype / 252-lineage size-window `vEcoli` panel across 5 deletion windows (`vecoli-depth-panel-20261117`).
- [[EXP-011-vecoli-informed-stopped-1720]] (`completed`, 2026-11-17, `RQ2`, `RQ5`): 3-seed `vEcoli` validation of 20 `<= 1,720`-stopped informed and Minesweeper baselines (`vecoli-informed-depth-five-20261117`).
- [[EXP-012-search-expansion-bedrock-exp5]] (`completed`, 2026-12-01, `RQ1`, `RQ3`): 15-run Bedrock `exp5` expansion across seeds `701, 809, 911, 1013, 1117` x 3 arms (`search-expansion-bedrock-20261201-v4`).
- [[EXP-013-vecoli-bedrock-expansion-exp5]] (`completed`, 2026-12-01, `RQ1`, `RQ3`): 3-seed `vEcoli` validation of all 15 `exp5` finalists (`vecoli-bedrock-expansion-20261201`).
- [[EXP-014-vecoli-crash-repair-finalists]] (`completed`, 2026-12-06, `RQ1`, `RQ3`): 3-seed `vEcoli` validation of repaired `orig5` live-literature finalists (`vecoli-crash-repair-finalists-20261206`).

### Pooled manuscript analyses
- [[EXP-015-pooled-benchmark-statistics]] (`completed`, 2026-12-08, `RQ1`, `RQ2`, `RQ3`): Pooled `N = 30` agent vs. baseline statistical tests, provider parity, KW arm tests, and power checks (`verify_manuscript.py`, `statistical_analysis.ipynb`).
- [[EXP-016-systems-biology-and-trajectories]] (`completed`, 2026-12-08, `RQ4`, `RQ5`): Survivor deletion unions, 28-gene mechanistic panel, Complex I (`nuoA–N`) erosion, and `vEcoli` birth-mass dilution trajectories (`finalist-systems-biology-20261112`, `systems_biology.ipynb`).
