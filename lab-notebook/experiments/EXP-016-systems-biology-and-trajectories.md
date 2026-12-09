# EXP-016: Systems biology, gene-panel deletion frequencies, and birth-mass trajectories

**Created**: 2026-12-08
**Status**: completed (2026-12-08)
**Research questions**: [[RQ4]], [[RQ5]]

## Hypothesis

Comparing all 16 surviving Phase 2 agent genotypes against the 18 failing `<= 1,720`-stopped informed baseline genotypes (`EXP-011`) and the 64 study-wide unassisted survivors will reveal (a) broad path diversity across viable solutions, (b) systematic differences in conditional catabolic operon pruning vs. unmodeled housekeeping/isozyme/`nuoA–N` erosion, and (c) multi-generation carryover dilution followed by birth-mass uncoupling in failing baseline trajectories.

## Method

- **Instrument**: Python analysis via `../yggdrisil-paper/analysis/systems_biology.ipynb`, `../yggdrisil-paper/analysis/verify_manuscript.py`, and historical post-hoc audit `experiments/records/finalist-systems-biology-20261112.json`.
- **Data**: `../yggdrisil-paper/data/source/genotypes.jsonl` (61 SHA-256-verified genotypes), `k12_gene_annotations.csv` (4,290 genes), `vecoli_trajectories.csv` (186 trajectories), and `study_constants.json` (`201` evaluated unique genotypes across full study, `64` unassisted 20-div survivors).
- **Conditions**: Cross-cohort comparisons between `16` clean Phase 2 agent survivors, `18` failing `<= 1,720` stopped informed/Minesweeper baselines, and `64` study-wide unassisted survivors.
- **Metrics**: Survivor deletion union & universally retained genes, 28-gene curated Table S4 deletion frequencies, Complex I (`nuoA–N`, 13 subunits) mean deletions, and `birth_mass_last_over_first` across lineages.
- **Script**: `../yggdrisil-paper/analysis/systems_biology.ipynb`, `../yggdrisil-paper/analysis/verify_manuscript.py`.
- **Revision**: `yggdrisil-paper` commit `03919df`; audit `experiments/records/finalist-systems-biology-20261112.json`.
- **Key command**: `python3 ../yggdrisil-paper/analysis/verify_manuscript.py --no-write-tables`

## Estimands

### E1 Survivor deletion union and modeled vs. unmodeled path diversity

**Registration**: found. Post-hoc genomic census across the 16 Phase 2 survivors (`3,443/4,290`) and 64 study-wide unassisted survivors (`3,630/4,290`).

### E2 Curated 28-gene mechanistic panel (`Table S4`) and Complex I (`nuoA–N`) erosion

**Registration**: found. Post-hoc gene-level comparison across 16 surviving Phase 2 agents vs. 18 failing stopped informed baselines (`EXP-011`).

### E3 `vEcoli` birth-mass trajectory ratio (`birth_mass_last_over_first`)

**Registration**: found. Post-hoc trajectory analysis comparing surviving agent lineages (`n = 48`), arresting agent lineages (`n = 37`), and failing `model_exception` pathway-filtered baseline lineages (`n = 11`).

## Informed by

- [[RQ4]]
- [[RQ5]]
- [[EXP-001-phase1-pilot-ms56]]
- [[EXP-005-vecoli-depth-matched-blind]]
- [[EXP-011-vecoli-informed-stopped-1720]]
- [[EXP-013-vecoli-bedrock-expansion-exp5]]
- [[EXP-014-vecoli-crash-repair-finalists]]

## Preregistered predictions (a priori)

Retrospective backfill — exploratory mechanistic dissection performed after survival outcomes were observed (`finalist-systems-biology-20261112.json` and `systems_biology.ipynb`).

## Decision rule (a priori)

Retrospective backfill — verify every genotype by SHA-256 and report exact cohort denominators (`16` surviving agents, `18` failing stopped informed baselines, `48` / `37` / `11` trajectory counts).

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| aws-ec2 (`c7i.2xlarge`) | `i-0438ff88aea199e6a` / W&B `finalist-systems-biology-20261112-verification-and-cleanup:v0` | Initial post-hoc BioGRID & pathway audit on 25 depth-matched finalists | completed | `experiments/records/finalist-systems-biology-20261112.json` |
| local-python (`systems_biology.ipynb`) | `yggdrisil-paper@03919df` | Full `N = 30` survivor unions, `Table S4`, `nuoA–N`, & birth-mass ratios | completed | `../yggdrisil-paper/data/tables/table_s4_mechanistic_gene_panels.csv` |

## Results

- **Solution diversity (`E1`):**
  - Across `16` Phase 2 agent survivors (`1,272–2,318` KOs): **`3,443/4,290` (`80.3%`)** coding genes deleted in `>= 1` survivor (`2,413` post-Phase-1; `847` retained across all 16).
  - Across `64` study-wide unassisted 20-division survivors (`201` unique evaluated genotypes, `1,040–2,318` KOs): union **`3,630/4,290` (`84.6%`)**, **`660`** universally retained.
  - Deepest functional vs. overall designs: `1,898`-KO live-lit survivor cut `836/1,915` `vEcoli` genes (`1,062` unmodeled); `2,318`-KO no-lit survivor cut `827/1,915` (`1,491` unmodeled).
- **Mechanistic gene panels (`E2`, `16` surviving agents vs. `18` failing stopped informed baselines):**
  - **Catabolic operons unneeded in aerobic M9 glucose** (`xylABF`, `malEFGK`, `lamB`, `rbsC`, `nagA`, `pflB`, `focA`): agents deleted **`80.7%`** on average vs. **`8.3%`** in the 18 failing stopped baselines (**`16.7%`**, `2.0/12`, in pathway-filtered greedy).
  - **Unmodeled division/envelope, ribosome/tRNA QC, & dominant isozymes**: `0/16` surviving agents deleted `gpmA`, `ilvB`, `ilvN`, `tufB`, `pdxK`, `relA`, `srmB`, `dtd`, or `bepA`, and `<= 1–2/16` (`6.2%–12.5%`, category averages `1.0%–6.2%`) deleted `cysM`, `zapD`, `pbpC`, `mepA`, `slt`, `bamC`, or `tcdA`; the `18` failing baselines deleted each at **`27.8%–61.1%`** (`slt` `11/18`, `ilvB` `9/18`, `bepA` `8/18`, `cysM` `8/18`).
  - **Respiratory Complex I (`nuoA–N`, `13` subunits):** mean **`1.06`** (`1.1`) deleted in surviving agents vs. **`12.40`** in blind Minesweeper, **`6.40`** in M9 Minesweeper, `2.60` in M9 greedy, and `0.00` in pathway greedy.
- **Birth-mass trajectory uncoupling (`E3`):**
  - `48` surviving Phase 2 agent lineages: mean ratio **`1.00`** (`0.85–1.29`).
  - `37` arresting Phase 2 agent lineages (`< 20` divs): mean ratio **`1.23`** (`0.42–5.43`).
  - `11` failing `model_exception` pathway-filtered greedy lineages: mean ratio **`3.87` (`3.9x`)**, range **`0.42–26.85` (`26.9x`)** after typically `2–4` carryover divisions. (`6` surviving stopped baseline lineages: `0.94–0.95`, `0.85–1.06`).

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective mechanistic & trajectory analysis | not-tested (retrospective) | Pathway lock + unmodeled gene hits + carryover uncoupling | `80.7%` vs `8.3%` catabolic cuts; `0–12.5%` vs `28–61%` core hits; `3.9x` (`26.9x` max) birth mass |

## Conclusion

Gene-level and trajectory analyses explain why steady-state `FBA`/`RBA` screens fail to protect heuristic designs: rigid KEGG locks force cuts out of dispensable catabolic operons into unmodeled division, envelope, QC, dominant-isozyme, and `nuoA–N` loci, causing lethal birth-mass uncoupling once Generation-0 inherited proteins dilute out. Because these contrasts compare post-hoc cohorts (`16` survivors vs. `18` failures), they are recorded as `found` mechanistic syntheses rather than preregistered confirmatory trials.

## Artifacts

- Historical audit record: `experiments/records/finalist-systems-biology-20261112.json`
- Analysis notebook & verifier: `../yggdrisil-paper/analysis/systems_biology.ipynb`, `../yggdrisil-paper/analysis/verify_manuscript.py`
- Generated table: `../yggdrisil-paper/data/tables/table_s4_mechanistic_gene_panels.csv`

## Findings

- [[2026-12-06-mechanistic-failure-modes-of-heuristics]]
- [[2026-12-06-solution-diversity-across-viable-minimal-genomes]]
