# Publication plan

**Last updated**: 2026-12-11
**Status**: A local author-review packet is ready. Submission depends on the separate manuscript audit, author approval and tested reviewer access to the release.

## Paper: Agentic deep genome reduction in *Escherichia coli*

**Paper key**: `cell-systems-2026`
**Manuscript**: `../yggdrisil-paper/draft.md (serving as manuscript)` (supported by `../yggdrisil-paper/supplemental_information.md`, `../yggdrisil-paper/analysis/`, `../yggdrisil-paper/figures/`)
**Target venue**: *Cell Systems*, Research Article.
**Packets**: Local author-review PDFs and Tables S1–S5 are in `~/Documents/ChatGPT/yggdrisil/yggdrisil-paper-worktrees/submission-prep/author-review/`. Built from paper revision `d7a79e61d75f` on 2026-12-11. The adjacent `submission-checklist.md` tracks the data deposit, software release, author declarations and portal proof.

### Headline result

Claims `C1`–`C8` in [[CLAIMS]]:
- Primary agent capability and depth (`C1`, `C4`): [[EXP-015-pooled-benchmark-statistics]], [[EXP-001-phase1-pilot-ms56]], [[EXP-003-search-replication-orig5]], [[EXP-013-vecoli-bedrock-expansion-exp5]], [[EXP-014-vecoli-crash-repair-finalists]]
- Superiority over uncapped and `<= 1,720`-stopped baselines (`C2`, `C3`): [[EXP-015-pooled-benchmark-statistics]], [[EXP-005-vecoli-depth-matched-blind]], [[EXP-008-vecoli-informed-unattended]], [[EXP-011-vecoli-informed-stopped-1720]]
- Literature regime behavior (`C5`): [[EXP-015-pooled-benchmark-statistics]], [[EXP-010-vecoli-size-window-panel]]
- Mechanistic systems biology and solution diversity (`C6`, `C7`, `C8`): [[EXP-016-systems-biology-and-trajectories]]

### Blocking issues

| Issue | Severity | State | Action |
|---|---|---|---|
| Human review gate on claim promotion (`C1`–`C8`) | Required gate | Open (ready since 2026-12-09) | Author review of direct `registered` vs. `found` evidence and wording before changing `provisional` to `supported` in [[CLAIMS]] |
| Data and software access | Peer review | Selection and rights review open | Freeze the necessary artifacts, issue versioned links and test signed-out access to both data and code. |
| Author declarations and submission files | Initial submission | Author-review copies staged | Confirm author and funding metadata, AI tool disclosures, permissions and the outcome of the separate audit. Rebuild and approve the portal proof. |
| Graphical abstract | Artwork decision | Candidate on the LaTeX branch | Authors verify the artwork’s provenance and journal specifications before including it. The local review PDF omits the placeholder. |

### Readiness notes

- The author-review packet includes six figures, Table 1, Notes S1–S3, Tables S1–S5 and a cover letter.
- The 14 primary objects in the locally corrected campaign ledger passed full SHA-256 verification. Bulk archive selection and destination verification are pending.

### Venues

| Venue | Deadline | Format limit | Fit | Source checked |
|---|---|---|---|---|
| *Cell Systems* (Research Article) | Recheck live portal | Seven main display items in the published final-format checklist | Primary target | [Journal checklist](https://els-jbs-prod-cdn.jbs.elsevierhealth.com/pb-assets/journals/research/cell-systems/do-not-delete/CSformatting-1622660466557.pdf) and [reviewer-access guidance](https://crosstalk.cell.com/blog/please-provide-data-and-code-at-submission), 2026-12-11 |
