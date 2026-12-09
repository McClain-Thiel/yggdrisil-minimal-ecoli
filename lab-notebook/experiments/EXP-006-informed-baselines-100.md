# EXP-006: 100-candidate Minesweeper baselines (blind and M9-filtered)

**Created**: 2026-11-16
**Status**: completed (2026-11-16)
**Research questions**: [[RQ2]]

## Hypothesis

At an equal 100-candidate budget matching Yggdrisil agents, staged divide-and-conquer `Minesweeper` baselines (both blind and M9-essentiality-filtered) will remain confined to shallow deletions beyond the `1,030`-KO Phase 1 root because `FBA` and `RBA` reject large unguided blocks.

## Method

- **Instrument**: Yggdrisil `Minesweeper` baseline policies (`minesweeper_blind`, `minesweeper_m9_nonessential`) with `FBA` (`> 0`) and `RBA` (`>= 0.10 h⁻¹`) gates.
- **Data**: `1,030`-deletion Phase 1 root (`EXP-001`), Choe 2023 M9 essentiality table (`minesweeper_m9_nonessential`).
- **Conditions**: `n = 10` seeds per arm (`20` runs total), strict `100`-candidate budget, zero LLM calls.
- **Metrics**: Total deleted coding genes and additional post-Phase-1 deletions at `100` candidates.
- **Script**: Recorded in `experiments/records/informed-baselines-100-20261116.json` (`bundle_manifest_sha256`).
- **Revision**: `experiments/records/informed-baselines-100-20261116.json`.
- **Key command**: Remote Linux (`i-0b4fcbdaf665cf652`, `us-east-1`).

## Estimands

### E1 100-candidate Minesweeper deletion depth

**Registration**: found. Retrospective mapping of `informed-baselines-100-20261116`.

## Informed by

- [[RQ2]]
- [[EXP-001-phase1-pilot-ms56]]
- [[EXP-003-search-replication-orig5]]

## Preregistered predictions (a priori)

Retrospective backfill — no formal preregistration file in `lab-notebook/`; expected shallow deletion progress (`<= 100` added KOs) at a 100-candidate ceiling based on `EXP-002`/`EXP-003`.

## Decision rule (a priori)

Retrospective backfill — freeze the deepest `FBA`/`RBA`-feasible state at `100` evaluated candidates per run and forward all 20 finalists to held-out `vEcoli` validation (`EXP-008`).

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | `i-0b4fcbdaf665cf652` / W&B `37d34fc906b36230` | `20` `100`-cand Minesweeper runs (`10` blind, `10` M9-filtered) | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/informed-baselines-100-20261116/` |

## Results

- `minesweeper_blind` (`n = 10`, `100` cands): `1,080–1,130` deleted genes (mean `1,101.5`, median `1,085.5`, only `+50` to `+100` post-Phase-1 deletions).
- `minesweeper_m9_nonessential` (`n = 10`, `100` cands): `1,130` deleted genes across all 10 runs (mean `1,130.0`, `+100` post-Phase-1 deletions).
- Paired `vEcoli` outcomes in [[EXP-008-vecoli-informed-unattended]]: `9/10` blind and `10/10` M9-filtered passed 20 divisions at these shallow `1,080–1,130` depths.

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective 100-cand depth expectation | not-tested (retrospective) | Shallow `<= 100` post-Phase-1 deletions | `1,080–1,130` KOs (`+50` to `+100` KOs) |

## Conclusion

At a matched 100-candidate budget, `Minesweeper` adds at most 100 deletions beyond the 1,030-KO root, confirming that a 20x higher baseline budget (`2,000` candidates, `EXP-007`) is needed to test Minesweeper and informed greedy baselines at deep reductions.

## Artifacts

- Ledger record: `experiments/records/informed-baselines-100-20261116.json`
- S3 prefix & manifest SHA-256: `s3://phd-research-storage-1758274488/yggdrisil/experiments/informed-baselines-100-20261116/` (`83062ff83f3789a557c2dfe67348047a8e063dd23aa5bafd1250dac80e01b01a`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/37d34fc906b36230`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
