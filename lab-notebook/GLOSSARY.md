# Glossary

## Genomes and panels

### `NC_000913.3` coding registry (4,290 genes)
Reference *E. coli* K-12 MG1655 protein-coding gene universe (`GCF_000005845.2`) represented as a canonical binary deletion vector of `b`-numbers across all Yggdrisil search graphs.

### `iML1515` FBA panel (1,513 genes)
Protein-coding genes mapped in the `iML1515` genome-scale metabolic model (`COBRApy`), evaluated during search with a strictly positive steady-state growth gate (`> 0`).

### RBA panel (1,441 genes)
Protein-coding genes mapped in the Resource Balance Analysis model (`RBApy`/`RBAtools`), evaluated during search at a fixed `0.10 h⁻¹` growth floor on aerobic M9 glucose.

### `vEcoli` active panel (1,915 genes)
Union of coding genes actively modeled across `vEcoli`'s five core cellular process sets, distinct from the 4,290-gene registry denominator.

### `EMine-737` shared panel (1,197 genes)
Exact subset of 1,197 coding genes shared between the `vEcoli` model annotation used here and the prior `EMine-737` whole-cell genome-reduction benchmark (`475/1,197 = 39.7%` deleted in `EMine-737`).

### Phase 1 starting genome (1,030 deletions)
Common starting state for all Phase 2 searches, obtained in `EXP-001` by advancing 137 agent-selected deletions beyond wet-lab strain `MS56` (893 KOs), retaining 99 of 112 KEGG pathway modules intact and completing 20/20/20 `vEcoli` divisions.

## Cohorts and protocols

### `orig5` and `exp5`
The two 5-seed batches forming the `N = 30` Phase 2 agent benchmark (`10` runs per arm): `orig5` (seeds `103, 227, 349, 461, 587`; OpenRouter routed to DeepInfra `bf16`, `moonshotai/kimi-k3.1-pro`, prompt v22) and `exp5` (seeds `701, 809, 911, 1013, 1117`; Amazon Bedrock Flex tier, `global.moonshotai.kimi-k3.1`, prompt v23).

### `<= 1,720`-stopped baseline checkpoint
Deepest FBA-positive, RBA-feasible genome at or below `1,720` total registry deletions selected prospectively via `methods/20261111/selection-amendment.json` (floored mean of the 15 initial `orig5` agent nominations, `1,720.4`, prior to crash repair).

### Strict v2 numerical policy and `GLP_OPT` recovery
`vEcoli` solver fallback policy (`methods/20261106/baseline-validation/solver-recovery-v2.patch`, SHA-256 `3a4a50fd...`) requiring identical LP objective/constraints, `GLP_OPT` optimal status, and finite KKT relative residuals `<= 1e-7`. Runs completing 20/20/20 divisions with zero fallbacks are **unassisted** (`unassisted_survived_20`); `greedy_block_annotated_safe` seed 59 required 1 `GLP_OPT` recovery (`survived_20 = True`, `unassisted_survived_20 = False`).
