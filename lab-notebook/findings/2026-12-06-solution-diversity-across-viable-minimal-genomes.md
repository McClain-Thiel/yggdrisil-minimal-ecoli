# Finding: Viable deep *E. coli* reductions span diverse gene combinations rather than a single minimal set

**Date**: 2026-12-06
**Status**: provisional
**Research questions**: [[RQ1]], [[RQ4]]
**Experiments**: [[EXP-001-phase1-pilot-ms56]], [[EXP-013-vecoli-bedrock-expansion-exp5]], [[EXP-014-vecoli-crash-repair-finalists]], [[EXP-016-systems-biology-and-trajectories]]

## Claim

Independent 20-division `vEcoli` survivors do not converge onto one minimal genotype: `3,443/4,290` (`80.3%`) K-12 coding genes were deleted in at least one of the `16` Phase 2 agent survivors (`3,630/4,290` or `84.6%` across all `64` study-wide unassisted survivors, leaving `660` universally retained), and the deepest survivors (`1,898` and `2,318` KOs) reached comparable `vEcoli` modeled-gene floors (`836` vs. `827` of `1,915`) through different combinations of unmodeled genes.

## Evidence

- `EXP-001` (`E1`): Phase 1 established a shared `1,030`-deletion root (`99/112` KEGG modules intact) from which all Phase 2 trajectories diverged.
- `EXP-013`, `EXP-014`, `EXP-016` (`E1`): Across the `16` clean Phase 2 agent survivors (`1,272–2,318` KOs), the union of deleted genes spans `3,443/4,290` (`80.3%`; `2,413` post-Phase-1, `847` retained across all `16`). Across all `64` unique unassisted 20-division survivors out of `201` evaluated study-wide genotypes (`1,040–2,318` KOs), the union expands to `3,630/4,290` (`84.6%`), leaving `660` universally retained genes.
- `EXP-016` (`E1`): The `1,898`-KO live-literature survivor (`orig5` seed `349`) and the `2,318`-KO no-literature survivor (`orig5` seed `227`) deleted `836` and `827` of `1,915` `vEcoli`-modeled genes respectively, while differing by `429` unmodeled deletions (`1,062` vs. `1,491`).

## Synthesis

Combining all surviving Phase 2 genotypes across both `orig5` (`EXP-005`, `EXP-014`) and `exp5` (`EXP-013`) with the broader size-window and study-wide survivor census (`EXP-016`) demonstrates that deep genome reduction exhibits massive combinatorial path degeneracy: many distinct dispensable-pathway subsets remain viable at `~830` modeled deletions, while individual deletions above `~1,800` total KOs mainly reflect different subsets of unmodeled K-12 coding genes.

## Scope and threats to validity

- **Unmodeled-gene sensitivity:** Because `vEcoli` models `1,915` of `4,290` K-12 coding genes, deleting `1,491` unmodeled genes in the `2,318`-KO survivor is only partially constrained by the whole-cell simulator; wet-lab validation is required to test whether unmodeled genes remain dispensable in vivo.
- **Post-hoc union census:** Union counts (`3,443` and `3,630`) are retrospective descriptive summaries (`found` estimands) across surviving genotypes rather than an exhaustive enumeration of all viable combinations.

## Consequences

- Supports claims `C4` and `C6` in `CLAIMS.md` (`provisional`).
- Underpins Figure 5 and the path-diversity discussion in `../yggdrisil-paper/draft.md`.

## Sources

- `../yggdrisil-paper/data/source/genotypes.jsonl`
- `../yggdrisil-paper/data/source/study_constants.json`
- `../yggdrisil-paper/analysis/systems_biology.ipynb`
