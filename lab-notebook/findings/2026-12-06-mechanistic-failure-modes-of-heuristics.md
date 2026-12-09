# Finding: Steady-state FBA/RBA blind spots and rigid KEGG locks drive heuristic failure via unmodeled gene hits and carryover uncoupling

**Date**: 2026-12-06
**Status**: provisional
**Research questions**: [[RQ5]]
**Experiments**: [[EXP-011-vecoli-informed-stopped-1720]], [[EXP-016-systems-biology-and-trajectories]]

## Claim

Even when matched at `<= 1,720` deletions and constrained by M9-essentiality or rigid `99/99` KEGG module locks, failing informed baselines (`n = 18`) avoided dispensable catabolic operons (`8.3%` deleted vs. `80.7%` in the `16` surviving Phase 2 agents) and instead deleted unmodeled division, envelope, ribosome/tRNA QC, dominant-isozyme, and Complex I (`nuoA–N`) loci, causing daughter lineages to divide 2–4 times on Generation-0 carryover before growth–division uncoupling (`3.9x` mean birth-mass ratio, up to `26.9x`).

## Evidence

- `EXP-011`, `EXP-016` (`E2`): Across the `16` surviving Phase 2 agents vs. `18` failing `<= 1,720`-stopped informed baselines, representative aerobic-M9-unneeded catabolic/anaerobic genes (`xylABF`, `malEFGK`, `lamB`, `rbsC`, `nagA`, `pflB`, `focA`) were deleted at `80.7%` vs. `8.3%` (`16.7%`, `2.0/12`, in pathway-filtered greedy). Conversely, `0/16` surviving agents deleted `gpmA`, `ilvB`, `ilvN`, `tufB`, `pdxK`, `relA`, `srmB`, `dtd`, or `bepA` (`<= 1–2/16` for `cysM`, `zapD`, `pbpC`, `mepA`, `slt`, `bamC`, `tcdA`), whereas the `18` failing baselines deleted each at `27.8%–61.1%` (`slt` `11/18`, `ilvB` `9/18`, `bepA` `8/18`, `cysM` `8/18`). Blind and M9 Minesweeper also deleted `12.4` and `6.4` of `13` `nuoA–N` subunits on average (vs. `1.06` in surviving agents) because `iML1515` routes NADH oxidation via `ndh`.
- `EXP-016` (`E3`): Across `vEcoli` trajectories, `11` failing `model_exception` lineages of pathway-filtered greedy averaged `3.87x` (`3.9x`, up to `26.85x`) final-to-first birth-mass ratio after `2–4` divisions, compared with `1.00x` (`0.85–1.29x`) across all `48` surviving Phase 2 agent lineages and `0.94–0.95x` across surviving baseline lineages.

## Synthesis

Integrating baseline outcome counts (`EXP-011`) with gene-level genotype audits and per-cycle `vEcoli` birth-mass trajectories (`EXP-016`) explains why steady-state `FBA`/`RBA` feasibility is insufficient even with biological filters: `FBA` (`1,513` genes) and `RBA` (`1,441` genes) leave over 2,000 genes unmodeled, and locking KEGG modules forces non-agent heuristics out of genuinely dispensable sugar/anaerobic operons into unmodeled core cellular machinery whose absence only becomes fatal once wild-type Generation-0 macromolecular pools dilute out across initial divisions.

## Scope and threats to validity

- **Post-hoc mechanistic contrast:** The `16` vs. `18` gene-frequency panel (`Table S4`) and birth-mass trajectory grouping are post-hoc comparisons conditioned on `vEcoli` survival outcomes (`found` estimands in `EXP-016`), not preregistered causal perturbations of individual loci.
- **Model-specific boundary:** `nuoA–N` masking and `ndh` routing reflect `iML1515`/`vEcoli` stoichiometry and aerobic M9 minimal glucose conditions.

## Consequences

- Supports claims `C7` and `C8` in `CLAIMS.md` (`provisional`).
- Explains the mechanistic basis for Figure 6 and Supplemental Table S4 in `../yggdrisil-paper/draft.md`.

## Sources

- `../yggdrisil-paper/data/tables/table_s4_mechanistic_gene_panels.csv`
- `../yggdrisil-paper/data/source/vecoli_trajectories.csv`
- `../yggdrisil-paper/analysis/systems_biology.ipynb`
