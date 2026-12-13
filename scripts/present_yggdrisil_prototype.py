import marimo

__generated_with = "0.25.2"
app = marimo.App(
    width="full", layout_file="layouts/present_yggdrisil_prototype.slides.json"
)


@app.cell(hide_code=True)
def imports():
    import hashlib
    import json
    from pathlib import Path

    import marimo as mo

    return Path, hashlib, json, mo


@app.cell(hide_code=True)
def data(Path, hashlib, json):
    repo = Path(__file__).resolve().parents[1]
    _raw = (repo / "experiments/comparisons/depth-matched-20261111.json").read_bytes()
    if (
        hashlib.sha256(_raw).hexdigest()
        != "79b77329c643f5d799fe67fc85ab40d3c2a6212fd1bd18c49e382f78ca1adf3e"
    ):
        raise ValueError(
            "Comparison checksum changed; review the source before presenting."
        )
    comparison = json.loads(_raw)
    labels = {
        "no_retrieval": "No retrieval",
        "frozen_dossier": "Frozen dossier",
        "adaptive_literature": "Adaptive literature",
        "greedy_block": "Greedy",
        "randomized_block": "Randomized",
    }
    candidates = {
        f"{labels[row['method']]} · seed {row['search_seed']} · {row['deletions']:,} knockouts": row
        for row in comparison["comparison_rows"]
    }
    return candidates, labels, repo


@app.cell(hide_code=True)
def controls(candidates, mo):
    candidate_picker = mo.ui.dropdown(
        options=list(candidates),
        value="No retrieval · seed 227 · 2,318 knockouts",
        label="Inspect a nominee",
        full_width=True,
    )
    return (candidate_picker,)


@app.cell(hide_code=True)
def cover(mo):
    mo.md("""
    # Agent-guided search that we can inspect

    **Yggdrisil: a reusable search framework, demonstrated through E. coli genome reduction.**

    The framework records the states explored, proposed edits, tool evidence and evaluator outcomes.
    Agents use that evidence to choose what to try next.

    The case study asks whether this system can find substantial knockout sets that keep dividing in a whole-cell simulation.

    *A short interactive walkthrough using saved results. November 2026.*
    """)
    return


@app.cell(hide_code=True)
def comparison_slide(mo, repo):
    mo.vstack(
        [
            mo.md("## Five search methods, evaluated by reduction and division"),
            mo.image(repo / "runs/deck-figures/comparison-boxplots.png", height=480),
            mo.md(
                "Each dot is one search nominee. Three simulation seeds per distinct genome; divisions capped at 20. Baselines use the deeper follow-up."
            ),
        ]
    )
    return


@app.cell(hide_code=True)
def candidate_slide(candidate_picker, candidates, labels, mo):
    _row = candidates[candidate_picker.value]
    _outcomes = [
        {
            "Simulation seed": o["simulation_seed"],
            "Completed divisions": o["generations_completed"],
            "Endpoint": o["terminal_reason"].replace("_", " "),
            "Solver-assisted cells": o["solver_assisted_cells"],
        }
        for o in _row["outcomes"]
    ]
    mo.vstack(
        [
            mo.md("## From method averages to one concrete design"),
            candidate_picker,
            mo.md(
                f"**{_row['deletions']:,} total expression knockouts** / 4,290 registry genes · "
                f"**{_row['deletions'] - 1030:,} added** beyond the shared pilot."
            ),
            mo.ui.table(_outcomes, selection=None),
            mo.md(
                "The next slide opens the recorded **no-retrieval seed 227** search. "
                "Changing this selector compares outcomes; it does not change that walkthrough's graph."
            ),
        ]
    )
    return


@app.cell(hide_code=True)
def graph_slide(mo):
    mo.vstack(
        [
            mo.md("## Walk through the saved search"),
            mo.Html(
                '<iframe title="Yggdrisil recorded search inspector" src="http://127.0.0.1:8766/" style="width:100%;height:520px;border:1px solid #d5d8d5;border-radius:8px"></iframe>'
            ),
            mo.md(
                "Select a node, then **Eval** or **Trace**. Select an edge to inspect the proposed deletion. "
                "[Open the full viewer](http://127.0.0.1:8766/). "
                "The graph contains 101 states and 106 recorded decisions; no search is running."
            ),
        ]
    )
    return


@app.cell(hide_code=True)
def discussion_slide(mo):
    mo.md("""
    ## What the walkthrough should make concrete

    1. **A decision:** what genes were proposed, what evidence was consulted and what the growth screens returned.
    2. **An alternative:** which branch was tried next after an unpromising result.
    3. **The nominee:** how the chosen genotype connects to its three whole-cell outcomes.

    **Methods appendix to add:** assigned and used budgets, actual model spend and stopping reasons; exact knockout semantics and model coverage; endpoint definitions and the failed-cell growth traces.

    Spending and evaluation limits are part of the system. Provider failures and invalid responses should be identified separately.
    """)
    return


if __name__ == "__main__":
    app.run()
