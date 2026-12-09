# EXP-008: Held-out `vEcoli` validation of 100-candidate Minesweeper and 2,000-candidate unattended baselines

**Created**: 2026-11-16
**Status**: completed (2026-11-17)
**Research questions**: [[RQ2]]

## Hypothesis

Unattended 2,000-candidate `Minesweeper` and informed `greedy_block` baselines (`EXP-007`) will fail 20-generation `vEcoli` validation despite remaining `FBA`- and `RBA`-feasible, because `FBA`/`RBA` omit over half of *E. coli*'s coding genome, whereas 100-candidate Minesweeper runs (`EXP-006`) survive only because they delete at most `100` post-Phase-1 genes.

## Method

- **Instrument**: Native `vEcoli` (`b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc`) with strict v2 numerical patch (`3a4a50fd...`), aerobic M9 glucose, `3` seeds (`101, 211, 307`), up to `20` generations, `10,800 s` cap.
- **Data**: `20` frozen finalists from [[EXP-006-informed-baselines-100]] + `40` unattended finalists from [[EXP-007-informed-baselines-2000]] (`60` candidate genomes total, verified non-overlapping with prior runs) + `MG1655` and `1,030`-KO controls.
- **Conditions**: Same unified validation regime; strict solver policy (`0` unrecorded fallbacks).
- **Metrics**: 3-seed 20-division survival (`survived_20`), mean divisions completed, and solver recoveries.
- **Script**: Recorded in `experiments/records/vecoli-informed-baselines-20261116.json`.
- **Revision**: `experiments/records/vecoli-informed-baselines-20261116.json`.
- **Key command**: Remote Linux workers (`worker-101`, terminated after independent archive verification).

## Estimands

### E1 Unattended 2,000-cand (`n = 40`) and 100-cand Minesweeper (`n = 20`) `vEcoli` survival

**Registration**: found. Retrospective mapping of `vecoli-informed-baselines-20261116`.

### E2 Batch control gate

**Registration**: gate. Fresh `MG1655` and `1,030`-KO controls pass 20/20/20 divisions.

## Informed by

- [[RQ2]]
- [[EXP-006-informed-baselines-100]]
- [[EXP-007-informed-baselines-2000]]

## Preregistered predictions (a priori)

Retrospective backfill — approved validation scope (`vecoli-informed-baselines-20261116.json`) froze all 60 finalists and controls under the strict v2 policy before execution; formal `CLAIMS.md` mapping is retrospective.

## Decision rule (a priori)

Retrospective backfill — report all 60 runs without replacement and retain all `model_exception` / `nondivision_max_duration` outcomes distinctly.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `vecoli-informed-baselines-20261116-worker-101-recovery1` | `60` genomes (`20` `100`-cand Minesweeper + `40` unattended `2,000`-cand) x `3` seeds + controls | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-informed-baselines-20261116/worker-101/audit/ddfe6bfe3fe9e26eac2ca4ff5421ec6d289065c50de1e1eeccb7e1e1f327e17e/verified-worker-101.json` |

## Results

- **Unattended 2,000-candidate baselines (`n = 40`):** **`0/40` (`0%`)** completed 20 divisions across all 4 policies (`0` solver recoveries):
  - `minesweeper_blind` (`n = 10`, mean `3,065.2` KOs): `0/10` pass, mean **`0.70`** divisions.
  - `minesweeper_m9_nonessential` (`n = 10`, mean `3,511.2` KOs): `0/10` pass, mean **`0.07`** divisions.
  - `greedy_block_m9_nonessential` (`n = 10`, mean `3,391.0` KOs): `0/10` pass, mean **`0.03`** divisions.
  - `greedy_block_annotated_safe` (`n = 10`, mean `3,323.3` KOs): `0/10` pass, mean **`4.47`** divisions.
- **100-candidate Minesweeper (`n = 20`):**
  - `minesweeper_blind` (`n = 10`, `1,080–1,130` KOs): `9/10` pass, mean `18.10` divisions.
  - `minesweeper_m9_nonessential` (`n = 10`, `1,130` KOs): `10/10` pass, mean `20.00` divisions.

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| Retrospective unattended collapse vs shallow 100-cand | not-tested (retrospective) | Unattended `0/40` failure; shallow `100`-cand survival | Unattended `0/40` (`0.03–4.47` divs); 100-cand `19/20` |

## Conclusion

When left uncapped to 2,000 evaluations, all four `FBA`/`RBA`-gated heuristics strip over 3,000 genes and suffer complete failure (`0/40` surviving 20 divisions), establishing why size-matched stopping (`EXP-011`) and mechanistic gene-level inspection (`EXP-016`) are required.

## Artifacts

- Ledger record: `experiments/records/vecoli-informed-baselines-20261116.json`
- Primary S3 audit: `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-informed-baselines-20261116/worker-101/audit/ddfe6bfe3fe9e26eac2ca4ff5421ec6d289065c50de1e1eeccb7e1e1f327e17e/verified-worker-101.json` (SHA-256 `39f7c022103825312d2536279453a53c41f60fcd267486ec67366f8339ee576f`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/vecoli-informed-baselines-20261116-worker-101-recovery1`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
