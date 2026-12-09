# EXP-011: Held-out `vEcoli` validation of `<= 1,720`-stopped informed and Minesweeper baselines

**Created**: 2026-11-17
**Status**: completed (2026-11-17)
**Research questions**: [[RQ2]], [[RQ5]]

## Hypothesis

Even when 2,000-candidate `Minesweeper` and M9/KEGG-filtered `greedy_block` baselines are stopped at the prospectively frozen `<= 1,720`-deletion ceiling (`EXP-007:E2`), they will still largely fail 20-generation `vEcoli` validation because steady-state `FBA`/`RBA` and simple filters miss unmodeled housekeeping, isozyme, and division dependencies.

## Method

- **Instrument**: Native `vEcoli` (`b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc`, strict v2 numerical patch `3a4a50fd...`), aerobic M9 glucose, `3` seeds (`101, 211, 307`), up to `20` generations, `10,800 s` cap.
- **Data**: `20` frozen `<= 1,720`-KO intermediate genomes (`5` per policy from [[EXP-007-informed-baselines-2000]]) + `6` matched controls (`MG1655` and `1,030`-KO root).
- **Conditions**: 4 policies (`minesweeper_blind`, `minesweeper_m9_nonessential`, `greedy_block_m9_nonessential`, `greedy_block_annotated_safe`), tracking every `GLP_OPT` LP fallback explicitly.
- **Metrics**: Raw 20-division survival (`survived_20`), unassisted survival (`unassisted_survived_20`, 0 solver fallbacks), mean divisions, and solver recovery events.
- **Script**: Recorded in `experiments/records/vecoli-informed-depth-five-20261117.json`.
- **Revision**: `experiments/records/vecoli-informed-depth-five-20261117.json`.
- **Key command**: Remote Linux (`worker-101`), 2-gen calibration + 20-gen batch.

## Estimands

### E1 Informed and Minesweeper `<= 1,720` baseline `vEcoli` survival (`n = 20`)

**Registration**: found. Retrospective mapping of `vecoli-informed-depth-five-20261117` (note: checkpoint selection itself used the frozen `EXP-007:E2` ceiling before `vEcoli` outcomes).

### E2 Batch controls and strict solver recovery audit

**Registration**: gate. 6 matched controls pass 20/20/20 and all `GLP_OPT` LP fallback events are explicitly logged.

## Informed by

- [[RQ2]]
- [[RQ5]]
- [[EXP-005-vecoli-depth-matched-blind]]
- [[EXP-007-informed-baselines-2000]]

## Preregistered predictions (a priori)

Retrospective backfill — approved validation scope (`authorization_sha256`: `b7fa6485...`) froze all 20 checkpoints and the strict v2 solver policy prior to `vEcoli` execution; formal claim link is mapped retrospectively.

## Decision rule (a priori)

Retrospective backfill — report both raw (`survived_20`) and zero-fallback (`unassisted_survived_20`) counts without dropping LP-assisted survivors (`seed 59`).

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `vecoli-informed-depth-five-20261117-worker-101` | `20` `<= 1,720` informed/Minesweeper genomes x `3` seeds + `6` controls | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-informed-depth-five-20261117/worker-101/audit/78bd62663451eb48c99af44351d92af71b2f7ad12c860611477b6a19d44f202b/verified-worker-101.json` |

## Results

- **Raw 20-division survival (`E1`):** **`2/20` (`10%`)** across the four `<= 1,720` informed/Minesweeper cohorts (`0` controls failed):
  - `minesweeper_blind` (`n = 5`, mean `1,705.6` KOs): **`0/5`**, mean **`2.93`** divisions.
  - `minesweeper_m9_nonessential` (`n = 5`, mean `1,695.4` KOs): **`1/5`**, mean **`6.33`** divisions (`1` unassisted).
  - `greedy_block_m9_nonessential` (`n = 5`, mean `1,685.0` KOs): **`0/5`**, mean **`0.47`** divisions.
  - `greedy_block_annotated_safe` (`n = 5`, mean `1,714.0` KOs): **`1/5`**, mean **`6.13`** divisions (`0/5` unassisted — **seed 59** completed 20/20/20 with **`1` `GLP_OPT` simplex recovery**).
- **Unassisted 20-division survival (`0` solver recoveries):** **`1/20` (`5%`)**. Combined with the 10 blind `<= 1,720` runs in `EXP-005`: **`2/30` raw (`6.7%`)**, **`1/30` unassisted (`3.3%`)**.

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective `<= 1,720` informed baseline check | not-tested (retrospective) | Low survival despite M9/KEGG filters | `2/20` raw (`1/20` unassisted); mean `0.47–6.33` divisions |

## Conclusion

Biological filtering (M9 essentiality or rigid 99/99 KEGG module preservation) and `Minesweeper` divide-and-conquer improved survival only marginally at `~1,700` deletions (`2/20` raw, `1/20` unassisted), providing the `18` failing stopped informed genomes dissected in [[EXP-016-systems-biology-and-trajectories]].

## Artifacts

- Ledger record: `experiments/records/vecoli-informed-depth-five-20261117.json`
- Primary S3 audit: `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-informed-depth-five-20261117/worker-101/audit/78bd62663451eb48c99af44351d92af71b2f7ad12c860611477b6a19d44f202b/verified-worker-101.json` (SHA-256 `ff4b3cdc1e277fa63c4ac74cfadc454e8a4999952fdd34bbe9f686f2074226fb`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/vecoli-informed-depth-five-20261117-worker-101`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
- [[2026-12-06-mechanistic-failure-modes-of-heuristics]]
