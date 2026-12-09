# Finding: Yggdrisil agents outperform 2,000-candidate heuristics across held-out `vEcoli` evaluations

**Date**: 2026-12-06
**Status**: provisional
**Research questions**: [[RQ1]], [[RQ2]]
**Experiments**: [[EXP-001-phase1-pilot-ms56]], [[EXP-003-search-replication-orig5]], [[EXP-005-vecoli-depth-matched-blind]], [[EXP-008-vecoli-informed-unattended]], [[EXP-011-vecoli-informed-stopped-1720]], [[EXP-013-vecoli-bedrock-expansion-exp5]], [[EXP-014-vecoli-crash-repair-finalists]], [[EXP-015-pooled-benchmark-statistics]]

## Claim

Using a 100-candidate search budget and zero `vEcoli` simulations during search, Phase 2 Yggdrisil agents achieved `16/30` (`53.3%`, Wilson 95% CI `36.1%–69.8%`) 3-seed 20-division `vEcoli` survival and removed up to `2,318/4,290` coding genes (`54.0%`), substantially outperforming 2,000-candidate unattended (`0/40`, Fisher `p = 5.86e-8`) and `<= 1,720`-stopped (`2/30` raw / `1/30` unassisted, MWU `p = 1.89e-7`, Fisher `p = 1.45e-4`) baselines in aerobic M9 glucose `vEcoli` validation.

## Evidence

- `EXP-001` (`E1`): Phase 1 no-retrieval agent runs from `MS56` (`893` KOs) passed `FBA`/`RBA` on `146/150` (`97.3%`) candidates and yielded the `20/20/20`-stable `1,030`-KO Phase 2 starting genome.
- `EXP-003`, `EXP-012`, `EXP-013`, `EXP-014`, `EXP-015` (`E1`): Across `N = 30` Phase 2 agent runs (`10` per arm across `orig5` OpenRouter and `exp5` Bedrock, `0` solver recoveries), `16/30` reached 20/20/20 divisions (`6/10` no-lit at `14.1` mean divs / `1,823.9` KOs; `4/10` precomputed report at `12.4` divs / `1,778.6` KOs; `6/10` live-lit at `14.8` divs / `1,602.3` KOs). Deepest survivors reached `2,318` (`54.0%`) and `2,144` (`50.0%`) K-12 coding genes, `43.7%` (`836/1,915`) of `vEcoli` genes, and `40.2%` (`481/1,197`) vs. `39.7%` (`475/1,197`) for `EMine-737`.
- `EXP-008`, `EXP-015` (`E2`): Unattended `2,000`-candidate Minesweeper and informed greedy baselines (`n = 40`) deleted `3,065.2–3,511.2` KOs while passing `FBA`/`RBA`, yet `0/40` survived 20 divisions (`0.03–4.47` mean divs; Fisher `p = 5.86e-8`, MWU `p = 1.05e-11`).
- `EXP-005`, `EXP-011`, `EXP-015` (`E3`): Stopped `<= 1,720`-KO baselines (`n = 30`: `10` blind, `20` informed/Minesweeper) achieved `2/30` raw (`1/30` unassisted after excluding `seed 59` `GLP_OPT` recovery) and `0.47–6.33` mean divisions (MWU `p = 1.89e-7`, Fisher `p = 1.45e-4`; vs. `20` informed/Minesweeper runs: MWU `p = 2.3e-5`, Fisher `p = 0.0023`).

## Synthesis

Combining `orig5` (`EXP-003`/`EXP-005`/`EXP-009`/`EXP-014`) with `exp5` (`EXP-012`/`EXP-013`) and pooling across both blind (`EXP-005`) and biologically filtered (`EXP-008`, `EXP-011`) baselines shows that the agent advantage does not stem merely from shallower deletion counts or simple gene-essentiality/KEGG filters: even at matched `~1,700`-KO depth and 20x candidate budget, fixed heuristics fail almost universally (`1/30` unassisted) whereas agents succeed in over half of runs (`16/30`).

## Scope and threats to validity

- **In silico scope:** Results reflect expression-knockout simulations in `vEcoli` under unsupplemented aerobic M9 minimal glucose (37 C, 20 generations, 1 followed daughter) rather than physical DNA synthesis or wet-lab growth.
- **Retrospective pooling & repair:** Pooled `N = 30` inference combines two provider/prompt batches (`orig5` prompt v22 on OpenRouter/DeepInfra and `exp5` prompt v23 on Bedrock, though parity tests in `EXP-015` showed `p = 0.455`/`0.514`), and `orig5` `live_literature_search` seeds `103, 461, 587` were checkpoint-resumed after initial crashes (`EXP-009`, `EXP-014`).
- **Matched-size baseline selection:** `<= 1,720`-KO baseline stopping was introduced prospectively via `selection-amendment.json` after `orig5` search depths were observed, and realized evaluation budgets differ between 100-candidate agents and 2,000-candidate baselines.

## Consequences

- Supports claims `C1`, `C2`, `C3` in `CLAIMS.md` (currently `provisional`, awaiting human review).
- Establishes the core empirical comparison for Table 1 and Figures 2–3 in `../yggdrisil-paper/draft.md`.

## Sources

- `../yggdrisil-paper/data/provenance/campaigns.csv`
- `../yggdrisil-paper/data/provenance/evaluated_runs.csv`
- `../yggdrisil-paper/analysis/verify_manuscript.py`
