# Experiment ledger

Start with the [11 November comparison](comparisons/depth-matched-20261111.json), [data catalog](comparisons/depth-matched-data-index-20261111.json), [figure](figures/depth-matched-20261111.pdf), and [frozen methods](../methods/20261111/README.md). The [complete ledger index](index.json) links all `93` recorded experiments (synchronized through 6 December 2026 and backed by S3 `s3://phd-research-storage-1758274488/yggdrisil/organized/catalog.json`) to exact inputs, results, W&B artifacts, private S3 objects, checksums, failed attempts, and cleanup evidence.

## Complete Cell Systems Benchmark & Study Lineage (6 December 2026)

Reproducible statistical, systems-biology, and figure notebooks consuming the paper provenance ledger live in `yggdrisil-paper` (`data/provenance/campaigns.csv`, `data/provenance/evaluated_runs.csv`). Key post-11-November study records indexed in [`index.json`](index.json):

| Date | Experiment ID | Scope / Cohort | Key Verified Outcome | Ledger Record | S3 Prefix |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 2026-11-12 | `finalist-systems-biology-20261112` | Post-hoc systems-biology audit | Cross-cohort pathway/operon tables | [`records/finalist-systems-biology-20261112.json`](records/finalist-systems-biology-20261112.json) | `s3://.../experiments/finalist-systems-biology-20261112/` |
| 2026-11-16 | `informed-baselines-100-20261116` | 100-cand Minesweeper (`n=20`) | Blind `9/10`, M9 `10/10` | [`records/informed-baselines-100-20261116.json`](records/informed-baselines-100-20261116.json) | `s3://.../experiments/informed-baselines-100-20261116/` |
| 2026-11-16 | `informed-baselines-2000-20261116` | 2,000-cand informed baselines (`n=40`) | Unattended & `<=1,720` checkpoints | [`records/informed-baselines-2000-20261116.json`](records/informed-baselines-2000-20261116.json) | `s3://.../experiments/informed-baselines-2000-20261116/` |
| 2026-11-16 | `vecoli-informed-baselines-20261116` | `vEcoli` 100-cand + unattended (`n=60`) | `0/40` unattended pass 20 gens | [`records/vecoli-informed-baselines-20261116.json`](records/vecoli-informed-baselines-20261116.json) | `s3://.../experiments/vecoli-informed-baselines-20261116/` |
| 2026-11-16 | `search-crash-repair-20261116` | Repair `orig5` Live lit (`103, 461, 587`) | Resumed from checkpoints (`1,628; 1,597; 1,375` KOs) | [`records/search-crash-repair-20261116.json`](records/search-crash-repair-20261116.json) | `s3://.../experiments/search-crash-repair-20261116/` |
| 2026-11-17 | `vecoli-depth-panel-20261117` | Size-window `vEcoli` panel (`84` genomes) | `252` cand lineages, `2,208` total divs | [`records/vecoli-depth-panel-20261117.json`](records/vecoli-depth-panel-20261117.json) | `s3://.../experiments/vecoli-depth-panel-20261117/` |
| 2026-11-17 | `vecoli-informed-depth-five-20261117` | `<=1,720` informed baselines (`n=20`) | `2/20` (`1/20` unassisted; seed 59 LP fallback) | [`records/vecoli-informed-depth-five-20261117.json`](records/vecoli-informed-depth-five-20261117.json) | `s3://.../experiments/vecoli-informed-depth-five-20261117/` |
| 2026-12-01 | `search-expansion-bedrock-20261201-v4` | `exp5` Bedrock expansion (`n=15`) | `5` seeds x `3` arms (`prompt v23`) | [`records/search-expansion-bedrock-20261201-v4.json`](records/search-expansion-bedrock-20261201-v4.json) | `s3://.../experiments/search-expansion-bedrock-20261201-v4/` |
| 2026-12-01 | `vecoli-bedrock-expansion-20261201` | `vEcoli` Wave 1+2 (`exp5`, `n=15`) | `9/15` pass 20 gens (`0` solver fallbacks) | [`records/vecoli-bedrock-expansion-20261201.json`](records/vecoli-bedrock-expansion-20261201.json) | `s3://.../experiments/vecoli-bedrock-expansion-20261201/` |
| 2026-12-06 | `vecoli-crash-repair-finalists-20261206` | `vEcoli` repaired `orig5` (`103, 461, 587`) | `2/3/3`, `8/5/6`, `20/20/20` -> pooled `16/30` | [`records/vecoli-crash-repair-finalists-20261206.json`](records/vecoli-crash-repair-finalists-20261206.json) | `s3://.../experiments/vecoli-crash-repair-finalists-20261206/` |

> **Note on historical sections below:** The 11 November and 9–10 November sections below preserve original pre-repair 5-seed snapshots (`1,468; 1,053; 1,281` deletions on crashed `adaptive_literature` seeds `103, 461, 587`), whereas `search-crash-repair-20261116` (`1,628; 1,597; 1,375` deletions) and `vecoli-crash-repair-finalists-20261206` (`2/3/3`, `8/5/6`, `20/20/20` divisions) supersede those three runs in the final `N = 30` *Cell Systems* benchmark.

Open the [analysis notebook](../scripts/analyze_depth_matched.py) with `uv run --extra notebooks marimo edit scripts/analyze_depth_matched.py`. It verifies the compact source checksum and provides interactive nominee tables, [deletion-depth outcomes](figures/depth-matched-analysis-20261111/deletion-depth-outcomes.pdf), [three-seed endpoint counts](figures/depth-matched-analysis-20261111/nominee-endpoint-success.pdf), and [growth trajectories](figures/depth-matched-analysis-20261111/growth-dynamics.pdf). The [analysis summary](comparisons/depth-matched-analysis-20261111.json) records cohort counts, package versions and figure checksums; the [preservation receipt](verification/analysis-notebook-20261111.json) links the exact notebook commit and independently downloaded private S3 copies. This is a descriptive analysis of existing results; it launches no scientific workloads.

## Deeper baselines and matched validation: 10–11 November 2026

The ten baseline searches continued their saved graphs. Four reached the 2,000-evaluation ceiling; six ended under the recorded user-approved early-stop amendment. Before new whole-cell outcomes, selection chose the deepest fully evaluated, growth-gate-passing genome at or below **1,720 total registry deletions** (the floored mean of the 15 original agent nominees). Nine nominees had 1,705–1,720 deletions; greedy seed 227 retained its 1,405-deletion shortfall. Original unrestricted endpoints and all partial/failed attempts remain preserved.

| Method | Nominees reaching 20 generations in all 3 simulation seeds |
| --- | ---: |
| No retrieval (original validation) | 2/5 |
| Frozen dossier (original validation) | 2/5 |
| Adaptive literature (original validation) | 4/5 |
| Greedy baseline (new validation) | 0/5 |
| Randomized baseline (new validation) | 0/5 |

![Deletion depth and whole-cell outcomes](figures/depth-matched-20261111.png)

The new validation followed **27 unique baseline trajectories and six controls**: 155 divisions in total; all six controls reached 20. Of the baseline trajectories, **23 ended without the next division within 10,800 simulated seconds**, after 0–4 completed divisions. **Four ended with model/numerical exceptions**, after 2–6 divisions, and remain inconclusive for viability. Greedy 349 and randomized 349 share the same genome and three trajectories; do not double-count them as independent evidence.

This supports the exploratory observation that passing the cheap growth gates and achieving many deletions do not guarantee sustained whole-cell division. The stopping/selection amendments followed the original study, agent results are reused, and deletion depth and realized search budgets are not exactly matched across methods. This is not a confirmatory superiority test or proof of laboratory viability. Counts include the common 1,030 deletions and use the 4,290-gene registry, not a model-functional denominator.

Use the [data catalog](comparisons/depth-matched-data-index-20261111.json) to follow each search ID and genotype hash to its outcomes, final search archive, three validation checkpoint indexes, two final worker archives, exact W&B versions and verification receipts. Full search graphs, trajectories, daughter states and detailed audits stay private in S3. Every indexed final archive member was independently verified (3,887 validation members); all 310 saved daughter hashes are covered. Both dedicated workers and disks were removed only after verification. Shared compute was retained.

The [search record](records/baseline-depth-extension-20261110.json) and [validation record](records/vecoli-depth-matched-20261111.json) retain costs, amendments, exceptions and provenance. [CSV results](comparisons/depth-matched-20261111.csv) and [PDF figure](figures/depth-matched-20261111.pdf) are available directly. Rebuild the figure offline with `python scripts/plot_depth_matched_comparison.py --output /tmp/depth-matched`; it reads only compact metadata and launches no science or API calls.

## Search replication: 9–10 November 2026

Five methods × five fresh searches started from the same 1,030-deletion genome. Each had a 100-candidate ceiling and one nominee frozen before whole-cell validation. Identical nominees were deduplicated: 20 candidate genomes plus two controls, each simulated for up to 20 generations using three fixed seeds. All science ran on remote Linux.

| Method | Nominees reaching 20 generations in all 3 seeds | Total registry deletions in successful nominees | Searches using all 100 evaluations |
| --- | ---: | --- | ---: |
| Adaptive literature | 4/5 | 1,053; 1,281; 1,622; 1,898 | 1/5 |
| Frozen dossier | 2/5 | 1,699; 1,745 | 5/5 |
| No retrieval | 2/5 | 1,933; 2,318 | 5/5 |
| Greedy block | 3/5 | 1,040; 1,040; 1,080 | 5/5 |
| Randomized block | 3/5 | 1,040; 1,040; 1,080 | 5/5 |

![Final deletion depth and persistence](figures/search-replication-20261109.png)

There were **927 divisions; 41/66 lineages reached 20 generations**. Eleven stopped without division at the fixed 10,800-second cell cap; 14 stopped with model/software exceptions. Three exceptions exposed a Python error-handling path in the equilibrium solver; 11 remain unresolved model/numerical failures. These categories do not establish genotype-caused death. Both controls passed in all three seeds.

The two baseline methods selected the same five genotypes. Their shared trajectories are not independent validation evidence. Four adaptive searches ended early (three errors, one model-budget stop), so the arms had equal assigned ceilings but unequal realized evaluation budgets. The summary retains every assigned search and provides registry, current-functional, and shared-functional deletion percentages using the frozen mapping. Simulation seeds are repeated trajectories, not independent searches. Five searches per method support an exploratory comparison; these data do not establish a retrieval benefit or a universal agent survival advantage.

The baseline audit found 998/1,000 evaluations used the coarse 100- or 50-gene block settings, with 12 growth-gate-passing proposals. The [original deeper-baseline draft](../methods/20261109/baseline-depth-extension-draft.json) was subsequently authorized and completed, with the later selection and stopping amendments explicitly recorded in the [11 November methods](../methods/20261111/README.md). The original draft remains unchanged as historical provenance. Survival, failure, and inability to reach a threshold are all informative; nominees must never be chosen for anticipated failure.

Use the [study record](records/search-replication-20261109.json) → `final_results` and `data_preservation` for the compact analysis, three worker archives, aggregate archive, catalog, independent member audits, and exact W&B versions. Full graphs, histories, daughter states, failed attempts, and source input identities remain in private S3. Git contains screened source and compact results only. The old operational `coordinator/status.json` ended with a stale running label; the closed final catalog is authoritative.

## Historical comparison: 6 November 2026

| Search condition | Independent genomes | Registry genes deleted | Current functional genes deleted | 20-generation lineages |
| --- | ---: | ---: | ---: | ---: |
| Agent, no retrieval | 1 | 1,919/4,290 (44.73%) | 789/1,915 (41.20%) | 2/3; third reached 14 then model error |
| Agent, frozen dossier | 1 | 1,765/4,290 (41.14%) | 666/1,915 (34.78%) | 3/3 |
| Agent, adaptive literature | 1 | 1,823/4,290 (42.49%) | 664/1,915 (34.67%) | 3/3 |
| Randomized block baseline | 5 | See exact per-genome comparison | See exact per-genome comparison | 0/15 |
| Greedy block baseline | 5 | See exact per-genome comparison | See exact per-genome comparison | 0/15 |
| MG1655 and common starting-genome controls | 2 | 0 and 1,030 | 0 and 341 | 6/6 in each validation study |

All ten baseline genomes divided once in all three simulation seeds. Twenty-nine trajectories then reached the fixed 10,800-second cell limit without another division. One greedy-baseline trajectory raised `InvalidBoundaryError`; retain this as a model exception. The eight successful agent trajectories reached 20 divisions. The remaining agent trajectory also ended with a model exception.

These are expression-knockout model outcomes in aerobic M9 glucose, not physical DNA shortening or laboratory viability. The current functional denominator follows the recorded five-process rule; it is not an exhaustive census of every dependency in modern vEcoli. The comparison JSON also reports the exact 1,197-gene panel shared with the published reference.

Each agent condition has one search seed and an inherited search graph. Each baseline method has five search seeds, starting from the common 1,030-deletion genome. Baselines consumed 500 new evaluated states per run; the agent searches stopped on model budgets. Simulation seeds are repeated trajectories of the same genome. These runs do not establish a matched-budget, statistically replicated method advantage or an independent benefit from literature retrieval. Both validation studies used the same strict numerical fallback policy; assisted generations and exceptions remain recorded.

## Records and data locations

- [Agent search continuation](records/literature-ablation-kimi-continuation-20261106.json) → [agent vEcoli validation](records/vecoli-kimi-continuation-20gen-3seed-20261106.json).
- [Ten baseline searches](records/deletion-baselines-20261106.json) → [baseline vEcoli validation](records/vecoli-deletion-baselines-20gen-3seed-20261106.json).
- [Methods and frozen source files](../methods/20261106/README.md).
- [S3 verification receipt](verification/backup-check-20261107.json).

Git contains the source and compact records. Private S3 contains full graphs, trajectories, daughter states, inputs, detailed analyses, and immutable archive indexes. W&B artifact versions and checksums are recorded alongside S3 references. Failed attempts remain preserved. The dedicated workers and their disks were removed after independent backup verification; shared compute remains untouched.

The full working `experiments.json` remains available locally and in private S3. It is excluded from Git to avoid a growing monolithic data file. `index.json` plus `records/*.json` reconstructs that ledger without discarding fields or historical entries. To reconstruct it offline into a new file, run `python scripts/export_experiment_ledger.py restore --output /path/to/new-ledger.json`. The restore refuses to overwrite an existing file and checks every record's size and SHA256.

Rebuild the comparison from the verified compact final analyses with `python scripts/build_agent_baseline_comparison.py --output experiments/comparisons/agent-baselines-20261106.json`. This reads existing metadata only; it launches no science or API calls.
