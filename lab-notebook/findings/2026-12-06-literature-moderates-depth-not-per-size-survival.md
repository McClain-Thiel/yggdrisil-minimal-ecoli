# Finding: External literature retrieval moderates deletion depth rather than raising per-size `vEcoli` survival

**Date**: 2026-12-06
**Status**: provisional
**Research questions**: [[RQ3]]
**Experiments**: [[EXP-003-search-replication-orig5]], [[EXP-009-search-crash-repair-orig5]], [[EXP-010-vecoli-size-window-panel]], [[EXP-012-search-expansion-bedrock-exp5]], [[EXP-013-vecoli-bedrock-expansion-exp5]], [[EXP-014-vecoli-crash-repair-finalists]], [[EXP-015-pooled-benchmark-statistics]]

## Claim

Across the `N = 30` Phase 2 agent cohorts (`10` runs per arm) and the `84`-genotype size-window panel (`252` candidate lineages), providing a precomputed Edison `PaperQA3` report or live Europe PMC full-text search moderated how deeply agents cut (`1,602.3` live vs. `1,778.6` report vs. `1,823.9` no-literature KOs) rather than increasing `vEcoli` 20-division survival at matched deletion sizes or overall (KW divisions `p = 0.795`).

## Evidence

- `EXP-015` (`E1`, `E4`): Across `N = 30` finalists, 20-division survival was `6/10` (`14.10` mean divs, `1,823.9` KOs) for `no_literature`, `4/10` (`12.43` divs, `1,778.6` KOs) for `precomputed_literature_report`, and `6/10` (`14.80` divs, `1,602.3` KOs) for `live_literature_search` (Kruskal-Wallis deletions `p = 0.1289`, divisions `p = 0.795`).
- `EXP-010` (`E1`): Across shared deletion-size windows up to `1,799` KOs (`84` deduplicated genotypes from `orig5` and 2,000-cand blind baselines), survival rates and mean divisions were similar across all three agent arms (`1,200–1,299`: `3/5` [`15.07`], `4/5` [`18.60`], `4/5` [`16.40`]; `1,450–1,549`: `3/5` [`15.60`], `3/5` [`16.47`], `3/4` [`15.67`]; `1,700–1,799`: `2/4` [`12.08`], `2/3` [`14.22`], `1/1` [`20.00`]).

## Synthesis

Combining the full `N = 30` endpoint comparisons (`EXP-015`) with intermediate trajectory sampling at fixed genome sizes (`EXP-010`) separates two effects that finalist-only endpoints confound: for a richly annotated model organism like *E. coli* K-12 MG1655 (well represented in RefSeq, Choe Tn-seq, `iML1515`, KEGG, and model pretraining), external literature warnings did not make fixed-size genotypes measurably healthier in `vEcoli`; instead, live literature queries caused agents to halt earlier (mean realized candidates `82.7` vs. `100` in other arms; shallower `1,602.3` mean deletions), preserving higher survival (`6/10`) by stopping before the `~1,800`-KO viability cliff.

## Scope and threats to validity

- **Organism specificity:** This finding is specific to *E. coli* K-12 MG1655, whose gene biology is unusually well curated locally and in pretraining; less-characterized organisms could benefit more from live literature retrieval.
- **Unequal realized candidate budgets & sparse deep cells:** Live-literature searches averaged `82.7` realized candidates (partly due to early agent stops and `orig5` crashes repaired in `EXP-009`), and deeper windows (`>= 1,700` KOs) in `EXP-010` have small cell counts (`n = 1` to `4`).

## Consequences

- Supports claim `C5` in `CLAIMS.md` (`provisional`).
- Frames the neutral-to-conservative retrieval interpretation in Figure 4 and Results subsection 4 of `../yggdrisil-paper/draft.md`.

## Sources

- `../yggdrisil-paper/data/source/size_window_strata.csv`
- `../yggdrisil-paper/data/tables/table_s1_phase2_agents.csv`
- `../yggdrisil-paper/data/tables/table_s3_size_window_panel.csv`
