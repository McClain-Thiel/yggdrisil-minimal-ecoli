# EXP-004: Blind baseline depth extension to 2,000 evaluations and `<= 1,720`-deletion checkpoint selection

**Created**: 2026-11-10
**Status**: completed (2026-11-11)
**Research questions**: [[RQ2]]

## Hypothesis

Extending the 10 saved `orig5` blind `randomized_block` and `greedy_block` graphs (`EXP-003`) to up to 2,000 evaluated candidates will allow them to pass `FBA` and `RBA` at `~1,700` total deletions, enabling a size-matched comparison against agent finalists at `<= 1,720` deletions.

## Method

- **Instrument**: `block-v1` baseline continuations (`methods/20261111/search-protocol.json`) on saved SQLite graphs from `EXP-003`, retaining all 100 prior evaluations plus up to `1,900` additional evaluations (`2,000` ceiling).
- **Data**: 10 saved graphs (`randomized_block` and `greedy_block`, seeds `103, 227, 349, 461, 587`).
- **Conditions**: Identical `FBA`/`RBA` gates (`EXP-003`), no LLM calls, stopped early under `methods/20261111/early-stop-authorization.json` once 9/10 searches had fully evaluated candidates at `1,705–1,720` deletions (`4` budget-complete, `6` user-stopped).
- **Metrics**: Deepest `FBA`-positive, `RBA`-feasible candidate `<= 1,720` deletions (floored mean `1,720.4` of the 15 initial `orig5` agent nominations), tie-broken by FBA growth and state ID.
- **Script**: Frozen methods snapshot in `methods/20261111/` (`search-protocol.json`, `selection-amendment.json`, `early-stop-authorization.json`).
- **Revision**: `methods/20261111/selection-amendment.json` (SHA-256 `1fe6c567a15745d00fdd4317c6c5d593b4901d5bdc18a312e0aeb09e0fd9c904`).
- **Key command**: Remote Linux workers (`i-05b12ad155a4aff74`, two 16-vCPU workers, `4` jobs/worker).

## Estimands

### E1 Blind block baseline deletion depth at `<= 1,720` selection ceiling

**Registration**: registered. Selection rule (`<= 1,720` deletions, tie-break, preserve shortfalls) frozen in `methods/20261111/selection-amendment.json` before any `vEcoli` evaluation of the extended baselines.

## Informed by

- [[RQ2]]
- [[EXP-003-search-replication-orig5]]

## Preregistered predictions (a priori)

- **P1 (`E1`, `methods/20261111/selection-amendment.json`)**: Blind block continuations will supply `FBA`/`RBA`-feasible candidates near `1,720` deletions without outcome-driven nominee replacement.

## Decision rule (a priori)

- Frozen in `methods/20261111/selection-amendment.json`: select the deepest fully evaluated `FBA`-positive / `RBA`-feasible state `<= 1,720` deletions per search, retain any shortfall (`greedy` seed 227), and never replace nominees after observing `vEcoli` outcomes.

## Decisions

- **2026-11-11** — Freeze `<= 1,720`-deletion selection ceiling (`methods/20261111/selection-amendment.json`) rather than validating unrestricted 2,000-cand depths alone, matching the floored `orig5` agent mean (`1,720.4`); costs exact evaluation-budget matching across arms. Source: `methods/20261111/README.md`.
- **2026-11-11** — Authorize user-approved early stop (`methods/20261111/early-stop-authorization.json`, SHA-256 `c7116e48...`) after 4 budget-complete and 6 partial runs reached `1,705–1,720` KOs (except greedy seed 227 at `1,405` KOs), retaining greedy seed 227 shortfall in all denominators. Source: `methods/20261111/early-stop-authorization.json`.

## Runs

| Backend | Job ID | Description | Status | Artifacts |
|---|---|---|---|---|
| remote-linux (`aws-ec2`) | W&B `baseline-depth-extension-20261110-study` | 10 blind block graph extensions to `2,000` cands (`4` complete, `6` user-stopped) | completed | `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-depth-matched-20261111/metadata/8253012168c11cfcf908c73f2ab6417d1cdaac53d17bd083d1b741270a8151c9.json` |

## Results

- `randomized_block` (`n = 5`): nominated `1,705–1,715` deletions (mean `1,711.0`, median `1,715.0`).
- `greedy_block` (`n = 5`): nominated `1,405–1,720` deletions (mean `1,652.0`, median `1,715.0`; seed `227` retained at `1,405` KOs).
- `greedy_block` seed `349` and `randomized_block` seed `349` selected the **same genotype** (`9` unique genomes across `10` nominations).

### Outcomes against preregistered predictions

| Prediction | Verdict | Predicted | Observed |
|---|---|---|---|
| P1 (`E1` `<= 1,720` nomination) | confirmed | Feasible checkpoints near `1,720` KOs preserving shortfalls | 9 nominees at `1,705–1,720` KOs + greedy seed `227` retained at `1,405` KOs |

## Conclusion

Extending blind block search to 2,000 candidates produced `FBA`/`RBA`-feasible checkpoints matched in size to agent nominees (`1,652–1,711` mean KOs), ready for held-out `vEcoli` validation in [[EXP-005-vecoli-depth-matched-blind]].

## Artifacts

- Ledger record: `experiments/records/baseline-depth-extension-20261110.json`
- Frozen protocol & amendments: `methods/20261111/search-protocol.json`, `methods/20261111/selection-amendment.json`, `methods/20261111/early-stop-authorization.json`
- Primary S3 metadata: `s3://phd-research-storage-1758274488/yggdrisil/experiments/vecoli-depth-matched-20261111/metadata/8253012168c11cfcf908c73f2ab6417d1cdaac53d17bd083d1b741270a8151c9.json` (SHA-256 `8253012168c11cfcf908c73f2ab6417d1cdaac53d17bd083d1b741270a8151c9`)
- W&B run: `https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/baseline-depth-extension-20261110-study`

## Findings

- [[2026-12-06-agentic-search-outperforms-baselines]]
