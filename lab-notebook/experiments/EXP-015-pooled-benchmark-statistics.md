# EXP-015: Pooled `N = 30` benchmark statistics, hypothesis tests, parity, and power analysis

**Created**: 2026-12-08
**Status**: completed (2026-12-08)
**Research questions**: [[RQ1]], [[RQ2]], [[RQ3]]

## Hypothesis

Pooling the verified `orig5` (`EXP-003`, `EXP-005`, `EXP-009`, `EXP-014`) and `exp5` (`EXP-012`, `EXP-013`) Phase 2 agent cohorts (`N = 30`, `10` per arm) against the 2,000-candidate unattended (`n = 40`, `EXP-008`) and `<= 1,720`-stopped (`n = 30`, `EXP-005` + `EXP-011`) baseline cohorts will confirm strong agent survival superiority, provider equivalence between OpenRouter and Bedrock, and lack of per-size or overall survival benefit from literature retrieval.

## Method

- **Instrument**: Deterministic verification script `../yggdrisil-paper/analysis/verify_manuscript.py` and executed notebook `../yggdrisil-paper/analysis/statistical_analysis.ipynb` consuming `../yggdrisil-paper/analysis/paper_data.py`.
- **Data**: Normalized hash-verified paper ledger (`../yggdrisil-paper/data/provenance/campaigns.csv` [14 campaigns], `evaluated_runs.csv` [132 rows], `genotypes.jsonl` [61 unique `state_id`s verified by SHA-256], `k12_gene_annotations.csv` [4,290 genes]).
- **Conditions**: Two-sided Fisher's exact test, two-sided Mann-Whitney *U* test, Kruskal-Wallis 3-arm test, Wilson 95% score CIs, exact unconditional Fisher power, and Monte Carlo Mann-Whitney power (`50,000` trials, seed `42`).
- **Metrics**: 20-division survival rate, mean divisions, deletion counts (K-12 `4,290`, `vEcoli` `1,915`, `EMine-737` `1,197` panels), exact `p`-values, and statistical power.
- **Script**: `../yggdrisil-paper/analysis/verify_manuscript.py`, `../yggdrisil-paper/analysis/statistical_analysis.ipynb`.
- **Revision**: `yggdrisil-paper` commit `03919df`.
- **Key command**: `python3 ../yggdrisil-paper/analysis/verify_manuscript.py --no-write-tables`

## Estimands

### E1 Pooled Phase 2 agent `N = 30` survival, depth, and `EMine-737` comparison

**Registration**: found. Analysis experiment pooling `orig5`, crash-repaired `orig5`, and `exp5` across `EXP-003`, `EXP-005`, `EXP-009`, `EXP-012`, `EXP-013`, `EXP-014`.

### E2 Pooled Phase 2 agents (`N = 30`) vs. unattended 2,000-cand baselines (`n = 40`)

**Registration**: found. Retrospective pooled contrast using `EXP-008` unattended outcomes against pooled `N = 30` agents.

### E3 Pooled Phase 2 agents (`N = 30`) vs. `<= 1,720`-stopped baselines (`n = 30` & `n = 20`)

**Registration**: found. Retrospective pooled contrast combining `EXP-005` (`n = 10`) and `EXP-011` (`n = 20`) stopped baselines against pooled `N = 30` agents.

### E4 Within-agent arm differences, `orig5` vs. `exp5` provider parity, and statistical power

**Registration**: found. Retrospective Kruskal-Wallis arm tests, OpenRouter vs. Bedrock Mann-Whitney parity tests, and power calculations.

## Informed by

- [[RQ1]]
- [[RQ2]]
- [[RQ3]]
- [[EXP-003-search-replication-orig5]]
- [[EXP-005-vecoli-depth-matched-blind]]
- [[EXP-008-vecoli-informed-unattended]]
- [[EXP-009-search-crash-repair-orig5]]
- [[EXP-010-vecoli-size-window-panel]]
- [[EXP-011-vecoli-informed-stopped-1720]]
- [[EXP-012-search-expansion-bedrock-exp5]]
- [[EXP-013-vecoli-bedrock-expansion-exp5]]
- [[EXP-014-vecoli-crash-repair-finalists]]

## Preregistered predictions (a priori)

Retrospective backfill — pooled `N = 30` statistical synthesis added after `exp5` expansion (`EXP-012`/`EXP-013`) and `orig5` crash repair (`EXP-009`/`EXP-014`).

## Decision rule (a priori)

Retrospective backfill — report both raw (`2/30`, `2/20`) and zero-fallback unassisted (`1/30`, `1/20`) stopped-baseline survival counts and verify every genotype SHA-256 before writing Tables S1–S3.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| local-python (`verify_manuscript.py`) | `yggdrisil-paper@03919df` | Recompute & assert all `N = 30` stats and SHA-256 hashes | completed | `../yggdrisil-paper/data/tables/table_s1_phase2_agents.csv`, `table_s2_phase2_baselines.csv`, `table_s3_size_window_panel.csv` |

## Results

- **Pooled Phase 2 agents (`E1`, `N = 30`, `0` solver recoveries):**
  - Overall: **`16/30` (`53.3%`**, Wilson 95% CI `36.1%–69.8%`), mean deletions **`1,734.9`** (range `1,272–2,318`; max `54.0%` of K-12 coding genes, up to `43.7%` of `1,915` `vEcoli` genes; `1,898`-KO live-lit survivor cut `481/1,197 = 40.2%` vs. `475/1,197 = 39.7%` for `EMine-737`).
  - `no_literature` (`n = 10`): `6/10` (`60%`, CI `31.3%–83.2%`), mean `1,823.9` KOs (SD `300.4`, median `1,873.0`), mean `14.10` divisions.
  - `precomputed_literature_report` (`n = 10`): `4/10` (`40%`, CI `16.8%–68.7%`), mean `1,778.6` KOs (SD `253.5`, median `1,770.0`), mean `12.43` divisions.
  - `live_literature_search` (`n = 10`): `6/10` (`60%`, CI `31.3%–83.2%`), mean `1,602.3` KOs (SD `141.1`, median `1,619.0`), mean `14.80` divisions.
- **Agents vs. unattended 2,000-cand baselines (`E2`):** `16/30` vs. `0/40` (`mean 0.03–4.47` divs) -> Fisher `p = 5.86e-8`, MWU `p = 1.05e-11`.
- **Agents vs. `<= 1,720`-stopped baselines (`E3`):**
  - vs. all `30` stopped baselines (`2/30` raw, `1/30` unassisted): MWU `p = 1.89e-7`, Fisher `p = 1.45e-4`.
  - vs. `20` Minesweeper & informed greedy stopped baselines (`2/20` raw, `1/20` unassisted): MWU `p = 2.3e-5`, Fisher `p = 0.0023`. Each 10-run agent arm also exceeded stopped baselines on divisions at `p <= 0.0047`.
- **Arm tests, provider parity, and power (`E4`):**
  - Kruskal-Wallis across 3 agent arms: deletions `p = 0.1289`, divisions `p = 0.795`.
  - `orig5` (`n = 15`) vs. `exp5` (`n = 15`) provider parity: MWU deletions `p = 0.455`, divisions `p = 0.514`.
  - Unconditional Fisher power (`30` vs `30` at `16/30` vs `2/30`): `98.3%`; (`30` vs `20` at `16/30` vs `2/20`): `90.6%`; (`10` vs `10` at `0.60` vs `0.00`): `83.4%`. Monte Carlo MWU power (`10` vs `10`, `d = 1.40`): `80.2%`.

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective pooled synthesis | not-tested (retrospective) | Consistent `N = 30` superiority and parity | All assertions verified in `verify_manuscript.py` |

## Conclusion

The pooled `N = 30` analysis verifies that Yggdrisil agents outperform both unattended (`p = 5.86e-8`) and size-stopped (`p = 1.45e-4`) 2,000-candidate baselines with high statistical power (`>= 90.6%`), show statistical parity across OpenRouter and Bedrock batches (`p >= 0.455`), and exhibit no significant `vEcoli` division difference across retrieval regimes (`p = 0.795`).

## Artifacts

- Verification script & loader: `../yggdrisil-paper/analysis/verify_manuscript.py`, `../yggdrisil-paper/analysis/paper_data.py`
- Notebook: `../yggdrisil-paper/analysis/statistical_analysis.ipynb`
- Generated tables: `../yggdrisil-paper/data/tables/table_s1_phase2_agents.csv`, `../yggdrisil-paper/data/tables/table_s2_phase2_baselines.csv`, `../yggdrisil-paper/data/tables/table_s3_size_window_panel.csv`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
- [[2026-12-06-literature-moderates-depth-not-per-size-survival]]
