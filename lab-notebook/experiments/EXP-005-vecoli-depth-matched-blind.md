# EXP-005: Held-out `vEcoli` validation of `orig5` agents and `<= 1,720`-stopped blind baselines

**Created**: 2026-11-11
**Status**: completed (2026-11-11)
**Research questions**: [[RQ1]], [[RQ2]]

## Hypothesis

Under unified 3-seed, 20-generation `vEcoli` simulation in aerobic M9 glucose, `<= 1,720`-stopped blind block baselines (`EXP-004`) will fail sustained division despite passing `FBA` and `RBA` screens, whereas `orig5` agent finalists (`EXP-003`) will maintain multi-generation reproduction.

## Method

- **Instrument**: Native `vEcoli` commit `b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc` with strict v2 numerical patch (`methods/20261106/baseline-validation/solver-recovery-v2.patch`, SHA-256 `3a4a50fdc7b4d16277b7ce8d3cb76e2e2fd69132937a4d57cbb232b01a06592a`), Nextflow `25.10.4`, Python `3.12.12`.
- **Data**: `9` unique `<= 1,720` blind baseline genomes (`EXP-004`), plus paired `orig5` agent and `100`-candidate baseline cohorts (`EXP-003`), plus `MG1655` and `1,030`-KO controls.
- **Conditions**: Unsupplemented aerobic M9 glucose at 37 C, `1` followed daughter per division, up to `20` generations, `10,800 s` per-cell cap, seeds `101, 211, 307`. Identical seed-349 baseline genotype simulated once and mapped to both originating runs.
- **Metrics**: Primary endpoint (`methods/20261111/validation-plan.json`): nominee reaches `20` generations in all 3 seeds with exact-knockout, finite-output, and strict numerical checks.
- **Script**: Frozen validation plan in `methods/20261111/validation-plan.json` and `methods/20261111/README.md`.
- **Revision**: `methods/20261111/validation-plan.json`.
- **Key command**: Two dedicated remote Linux workers (`primary` seeds `101, 211`; `secondary` seed `307`).

## Estimands

### E1 Blind `<= 1,720` baseline 20-generation survival vs. `orig5` agents

**Registration**: registered. Validation plan frozen pre-run in `methods/20261111/validation-plan.json` (2026-11-11). Note: pre-repair `orig5` `live_literature_search` seeds `103, 461, 587` evaluated here (`1,468; 1,053; 1,281` KOs) were later superseded by `EXP-014` (`1,628; 1,597; 1,375` KOs).

### E2 Worker 2-generation calibration and 20-generation control gate

**Registration**: gate. Both workers pass 2-gen MG1655 calibration (`<= 4 GiB` peak RSS) and WT `MG1655` + `1,030`-KO controls pass 20/20/20 divisions.

## Informed by

- [[RQ1]]
- [[RQ2]]
- [[EXP-003-search-replication-orig5]]
- [[EXP-004-baseline-depth-extension-2000]]

## Preregistered predictions (a priori)

- **P1 (`E1`, `methods/20261111/validation-plan.json`)**: `<= 1,720`-stopped blind block baselines will fail to sustain 20-generation `vEcoli` division despite passing `FBA`/`RBA` gates.

## Decision rule (a priori)

- Frozen in `methods/20261111/validation-plan.json`: control failure invalidates batch pending operational diagnosis; deduplicate identical genotypes; separate `nondivision_max_duration` from `model_exception` and `infrastructure_failure`; zero outcome-driven repairs (`no_repairs_after_results = true`).

## Decisions

- **2026-11-11** — Deduplicate shared seed-349 genotype between `greedy_block` and `randomized_block` in `vEcoli` execution (simulating 9 unique genotypes, 27 candidate trajectories + 6 controls = 155 main-study divisions) while preserving all 10 method rows with explicit non-independence disclosure (`methods/20261111/validation-plan.json`).

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `vecoli-depth-matched-20261111` | `22` units (`orig5` agents + `100`-cand + `<= 1,720` blind baselines + controls) | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-depth-matched-20261111/metadata/4c9f1a2c1c70998b223344112c88203c22367b699a2869cd251f2ab4608b6acd.csv` |

## Results

- **Calibration & controls (`E2`):** Both workers passed 2-generation calibration; all 6 control lineages (`MG1655` and `1,030`-KO root) completed `20/20/20` divisions.
- **`<= 1,720`-stopped blind baselines (`E1`):**
  - `randomized_block` (`n = 5`, `1,705–1,715` KOs): **`0/5`** completed 20 divisions, mean **`1.00`** divisions (`0` solver recoveries).
  - `greedy_block` (`n = 5`, `1,405–1,720` KOs): **`0/5`** completed 20 divisions, mean **`1.53`** divisions (`0` solver recoveries).
  - Across the 27 unique baseline trajectories (`155` divisions), `23` stopped without dividing within `10,800 s` (`0–4` divisions) and `4` raised model/numerical exceptions (`2–6` divisions).
- **`orig5` agents (non-crashed + pre-repair baseline record):** `no_literature` `2/5` (`mean 11.40` divs), `precomputed_literature_report` `2/5` (`mean 13.60` divs), `live_literature_search` un-crashed seeds `227, 349` both `20/20/20` (`2/2`; crashed seeds `103, 461, 587` superseded by [[EXP-014-vecoli-crash-repair-finalists]]).
- **`100`-cand blind block cohorts:** `3/5` (`mean 12.33` divs) for both `randomized_block` and `greedy_block` (`1,040–1,130` KOs).

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| P1 (`E1` blind baseline collapse at `<= 1,720`) | confirmed | Collapse despite FBA/RBA feasibility | `0/5` random (`1.0` divs), `0/5` greedy (`1.53` divs) |

## Conclusion

Passing steady-state `FBA` and `RBA` screens at `~1,700` deletions does not imply whole-cell viability: `0/10` blind block baseline runs at `<= 1,720` deletions sustained 20 divisions in `vEcoli`. Informed (M9/KEGG-filtered and Minesweeper) baselines were subsequently tested in `EXP-006`–`EXP-008` and `EXP-011`.

## Artifacts

- Ledger record: `experiments/records/vecoli-depth-matched-20261111.json`
- Comparison summary & index: `experiments/comparisons/depth-matched-20261111.json`, `experiments/comparisons/depth-matched-data-index-20261111.json`
- Primary S3 CSV: `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-depth-matched-20261111/metadata/4c9f1a2c1c70998b223344112c88203c22367b699a2869cd251f2ab4608b6acd.csv` (SHA-256 `4c9f1a2c1c70998b223344112c88203c22367b699a2869cd251f2ab4608b6acd`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/vecoli-depth-matched-20261111`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
