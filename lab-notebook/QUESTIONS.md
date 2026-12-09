# Research questions

## RQ1. Can LLM-guided state-graph search discover deeply reduced *E. coli* genomes that survive 20-generation held-out `vEcoli` validation using only local bioinformatics and FBA/RBA?

**Question**: Can Yggdrisil agents limited to 100 candidate genomes and fast local FBA/RBA screens (with zero `vEcoli` simulations during search) discover deeply reduced *E. coli* K-12 MG1655 genomes from a 1,030-deletion root that survive 20 divisions across 3 replicate seeds in held-out `vEcoli`?
**Status**: answered
**Answer**: Yes: across `N = 30` Phase 2 runs, `16/30` (53.3%, Wilson 95% CI 36.1%–69.8%) completed all 20 divisions across all 3 seeds (arm means 12.4–14.8 divisions) and removed up to 2,318/4,290 coding genes (54.0%; 43.7% of 1,915 `vEcoli`-modeled genes).
**Evidence**: [[EXP-001-phase1-pilot-ms56]], [[EXP-003-search-replication-orig5]], [[EXP-012-search-expansion-bedrock-exp5]], [[EXP-013-vecoli-bedrock-expansion-exp5]], [[EXP-014-vecoli-crash-repair-finalists]], [[EXP-015-pooled-benchmark-statistics]], [[2026-12-06-agentic-search-outperforms-baselines]]

## RQ2. How do Yggdrisil agents compare against 2,000-candidate non-agent baselines uncapped and at matched deletion size (`<= 1,720` KOs)?

**Question**: Do Yggdrisil agents (100-candidate budget) outperform 2,000-candidate random block, greedy block, and Minesweeper baselines (blind, M9-filtered, and KEGG-pathway-filtered) in 3-seed `vEcoli` survival both when baselines run uncapped and when stopped at `<= 1,720` total deletions?
**Status**: answered
**Answer**: Yes: agents achieved 16/30 20-division survival versus 0/40 for unattended baselines (Fisher `p = 5.86e-8`, MWU `p = 1.05e-11`) and 2/30 raw (`1/30` unassisted) for `<= 1,720`-stopped baselines (MWU `p = 1.89e-7`, Fisher `p = 1.45e-4`).
**Evidence**: [[EXP-004-baseline-depth-extension-2000]], [[EXP-005-vecoli-depth-matched-blind]], [[EXP-007-informed-baselines-2000]], [[EXP-008-vecoli-informed-unattended]], [[EXP-011-vecoli-informed-stopped-1720]], [[EXP-015-pooled-benchmark-statistics]], [[2026-12-06-agentic-search-outperforms-baselines]]

## RQ3. Does external literature access improve `vEcoli` survival at equal deletion depth or moderate deletion depth?

**Question**: Relative to no-retrieval local-tool search, does providing a precomputed Edison `PaperQA3` synthesis or live Europe PMC full-text search increase `vEcoli` division survival at matched deletion counts, or mainly moderate how deeply agents cut?
**Status**: answered
**Answer**: For *E. coli* K-12 MG1655, external literature mainly moderated deletion depth (1,602.3 live vs. 1,778.6 report vs. 1,823.9 no-lit) without improving survival at equal size across an 84-genotype size-window panel or overall arm survival (KW `p = 0.795`).
**Evidence**: [[EXP-003-search-replication-orig5]], [[EXP-010-vecoli-size-window-panel]], [[EXP-013-vecoli-bedrock-expansion-exp5]], [[EXP-015-pooled-benchmark-statistics]], [[2026-12-06-literature-moderates-depth-not-per-size-survival]]

## RQ4. Do independent viable deep reductions converge on a single minimal gene set or span diverse pathway combinations?

**Question**: Across surviving deeply reduced *E. coli* finalists, do independent search trajectories converge on a unique core deletion set or reach comparable modeled-gene floors via different combinations of dispensable genes?
**Status**: answered
**Answer**: Viable designs are highly diverse: `3,443/4,290` (80.3%) coding genes were deleted in at least one of the 16 Phase 2 survivors (`3,630` or 84.6% across 64 study-wide unassisted survivors, leaving 660 universally retained), with the two deepest survivors cutting 836 vs. 827 of 1,915 `vEcoli` genes via distinct unmodeled deletions.
**Evidence**: [[EXP-001-phase1-pilot-ms56]], [[EXP-016-systems-biology-and-trajectories]], [[2026-12-06-solution-diversity-across-viable-minimal-genomes]]

## RQ5. What mechanistic gene-level and dynamic trajectory differences explain why steady-state-feasible heuristics collapse after 2–4 `vEcoli` divisions?

**Question**: Why do FBA- and RBA-feasible baseline genomes collapse in `vEcoli` even when matched in deletion depth (`<= 1,720` KOs) and protected by M9-essentiality or KEGG-module filters?
**Status**: answered
**Answer**: Rigid KEGG locks prevented failing informed baselines from cutting unused sugar/anaerobic operons (8.3% vs. 80.7% in surviving agents) and pushed cuts into FBA/RBA-unmodeled division, envelope, ribosome/tRNA QC, dominant-isozyme, and Complex I (`nuoA–N`) loci; daughters divided 2–4 times on Generation-0 carryover before growth–division uncoupling (final/first birth mass mean 3.9x, up to 26.9x vs. 1.00x in surviving agents).
**Evidence**: [[EXP-011-vecoli-informed-stopped-1720]], [[EXP-016-systems-biology-and-trajectories]], [[2026-12-06-mechanistic-failure-modes-of-heuristics]]
