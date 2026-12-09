# EXP-007: 2,000-candidate Minesweeper and informed greedy baselines (unattended endpoints & `<= 1,720` checkpoints)

**Created**: 2026-11-16
**Status**: completed (2026-11-16)
**Research questions**: [[RQ2]]

## Hypothesis

With a 20x larger `2,000`-candidate budget and biological filters (Choe 2023 M9 nonessentiality or KEGG pathway preservation), `Minesweeper` and `greedy_block` baselines will push deep into `FBA`/`RBA`-feasible deletions (`> 3,000` KOs unattended), while supplying matched-size `<= 1,720` checkpoints for 5-seed `vEcoli` validation.

## Method

- **Instrument**: Four informed/Minesweeper baseline policies (`minesweeper_blind`, `minesweeper_m9_nonessential`, `greedy_block_m9_nonessential`, `greedy_block_annotated_safe` [pathway-filtered preserving 99 starting KEGG modules]) with `FBA` (`> 0`) and `RBA` (`>= 0.10 h⁻¹`) gates.
- **Data**: `1,030`-deletion Phase 1 root (`EXP-001`), M9 essentiality table, and 112-module KEGG catalog.
- **Conditions**: `n = 10` seeds per policy (`40` runs total), `2,000`-candidate ceiling; two frozen readout sets: (a) final unattended 2,000-cand endpoints (`n = 40`), and (b) `<= 1,720`-KO intermediate checkpoints for 5 seeds per policy (`n = 20`) selected under the frozen `methods/20261111/selection-amendment.json` rule.
- **Metrics**: Total deleted coding genes at 2,000-cand endpoint and at `<= 1,720` checkpoint.
- **Script**: Recorded in `experiments/records/informed-baselines-2000-20261116.json`.
- **Revision**: `experiments/records/informed-baselines-2000-20261116.json`.
- **Key command**: Distributed remote Linux EC2 cluster (`i-0b4fcbdaf665cf652` + 9 worker instances).

## Estimands

### E1 Unattended 2,000-candidate deletion depths (`n = 40`)

**Registration**: found. Retrospective mapping of `informed-baselines-2000-20261116` unattended endpoints across the 4 policies.

### E2 Prospective `<= 1,720`-KO informed baseline checkpoints (`n = 20`)

**Registration**: registered. Selected using the already-frozen `<= 1,720` selection rule (`methods/20261111/selection-amendment.json`) prior to `vEcoli` evaluation in `EXP-011`.

## Informed by

- [[RQ2]]
- [[EXP-004-baseline-depth-extension-2000]]
- [[EXP-006-informed-baselines-100]]

## Preregistered predictions (a priori)

- **P1 (`E2`, carrying forward `methods/20261111/selection-amendment.json`)**: All 20 designated informed baseline trajectories will supply `FBA`/`RBA`-feasible checkpoints near `1,680–1,720` deletions before any `vEcoli` run.

## Decision rule (a priori)

- Freeze all 40 unattended endpoints for [[EXP-008-vecoli-informed-unattended]] and freeze the 20 `<= 1,720` checkpoints for [[EXP-011-vecoli-informed-stopped-1720]] prior to reading `vEcoli` results.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `22aa18a0e3f10ec7` | `40` `2,000`-cand Minesweeper & informed greedy runs | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/informed-baselines-2000-20261116/informed-baselines-2000-20261116-greedy-block-annotated-safe-seed-101/indexes/83f0f5e4d44f6ea89ab171cce0273c0c03a829161d05ecc547a0b48330115b7f.json` |

## Results

- **Unattended 2,000-candidate endpoints (`E1`, `n = 40`):**
  - `minesweeper_blind` (`n = 10`): `2,538–3,239` deletions (mean `3,065.2`, median `3,153.5`).
  - `minesweeper_m9_nonessential` (`n = 10`): `3,465–3,558` deletions (mean `3,511.2`, median `3,522.5`).
  - `greedy_block_m9_nonessential` (`n = 10`): `3,095–3,495` deletions (mean `3,391.0`, median `3,415.0`).
  - `greedy_block_annotated_safe` (`n = 10`): `3,273–3,378` deletions (mean `3,323.3`, median `3,321.0`).
- **Stopped `<= 1,720` checkpoints (`E2`, `n = 20`, 5 per arm):**
  - `minesweeper_blind`: `1,700–1,711` (mean `1,705.6`).
  - `minesweeper_m9_nonessential`: `1,680–1,718` (mean `1,695.4`).
  - `greedy_block_m9_nonessential`: `1,680–1,705` (mean `1,685.0`).
  - `greedy_block_annotated_safe`: `1,710–1,715` (mean `1,714.0`).

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| P1 (`E2` `<= 1,720` checkpoint nomination) | confirmed | Feasible checkpoints near `1,720` KOs across all 4 arms | 20/20 checkpoints nominated at `1,680–1,718` KOs |

## Conclusion

With 2,000 evaluations, all four baseline algorithms passed `FBA`/`RBA` while cutting over `3,000` genes unattended, and yielded 20 matched-size `<= 1,720`-KO checkpoints for held-out `vEcoli` validation (`EXP-008`, `EXP-011`).

## Artifacts

- Ledger record: `experiments/records/informed-baselines-2000-20261116.json`
- Primary S3 index: `s3://phd-research-storage-1758274488/yggdrisil/experiments/informed-baselines-2000-20261116/informed-baselines-2000-20261116-greedy-block-annotated-safe-seed-101/indexes/83f0f5e4d44f6ea89ab171cce0273c0c03a829161d05ecc547a0b48330115b7f.json` (SHA-256 `83f0f5e4d44f6ea89ab171cce0273c0c03a829161d05ecc547a0b48330115b7f`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/22aa18a0e3f10ec7`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
