import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell
def _():
    import hashlib
    import json
    from itertools import combinations, product
    from pathlib import Path

    import marimo as mo
    import matplotlib.pyplot as plt
    import numpy as np
    import polars as pl
    from matplotlib.patches import Patch
    from matplotlib.ticker import MaxNLocator, StrMethodFormatter

    return (
        MaxNLocator,
        Patch,
        Path,
        StrMethodFormatter,
        combinations,
        hashlib,
        json,
        mo,
        np,
        pl,
        plt,
        product,
    )


@app.cell
def _(mo):
    mo.md("""
    # Yggdrisil presentation figures

    This notebook renders the six data figures from the validated
    finalist systems-biology tables. From the repository root, run
    `.venv/bin/python scripts/plot_deck_figures.py` to export them to
    `runs/deck-figures/`, or open the notebook with
    `.venv/bin/marimo edit scripts/plot_deck_figures.py`.

    [Source analysis and run metadata](https://forge.coreweave.com/wandb/mcclain/yggdrisil/runs/jvkonsu5).
    """)
    return


@app.cell
def _(Path, hashlib, json, pl):
    repo = Path(__file__).resolve().parents[1]
    source = repo / "runs/finalist-systems-biology-20261112"
    export_dir = repo / "runs/deck-figures"
    receipt = json.loads((source / "result-validation.json").read_text())
    if receipt["status"] != "passed":
        raise ValueError(f"Source tables failed validation: {source}")

    def sha256(path):
        return hashlib.sha256(path.read_bytes()).hexdigest()

    def read_verified_table(name):
        path = source / "remote-final/results" / name
        if sha256(path) != receipt["tables"][name]["sha256"]:
            raise ValueError(f"Source checksum mismatch: {path}")
        return pl.read_csv(path, infer_schema_length=None)

    nominees = read_verified_table("finalist-metrics.csv")
    outcomes = read_verified_table("whole-cell-outcomes.csv")
    genotypes = read_verified_table("unique-genotype-metrics.csv")
    go_tests = read_verified_table("go-enrichment.csv")
    distances = read_verified_table("pairwise-distances.csv")
    return (
        distances,
        export_dir,
        genotypes,
        go_tests,
        nominees,
        outcomes,
        receipt,
        sha256,
    )


@app.cell
def _(genotypes, nominees, outcomes, pl):
    methods = {
        "no_retrieval": ("No retrieval", "#286AA2"),
        "frozen_dossier": ("Frozen literature", "#785594"),
        "adaptive_literature": ("Adaptive search", "#157A6C"),
        "greedy_block": ("Greedy block", "#A56A15"),
        "randomized_block": ("Randomized block", "#AD4D3A"),
    }
    labels = [label for label, _ in methods.values()]
    colors = [color for _, color in methods.values()]
    pilot_knockouts = 1030
    pilot = genotypes.filter(pl.col("genes_deleted") == pilot_knockouts).row(
        0, named=True
    )

    # The shared baseline genotype has two nomination labels and one set of outcomes.
    seeds = outcomes.group_by("source_run_id", "state_id").agg(
        pl.col("generations_completed").mean().alias("mean_divisions"),
        pl.col("simulation_seed").sort().alias("simulation_seeds"),
    )
    data = nominees.join(
        seeds, on=["source_run_id", "state_id"], how="left", validate="1:1"
    )
    if (
        data.height != 25
        or data["state_id"].n_unique() != 24
        or seeds.height != data.height
    ):
        raise ValueError("Expected 25 nominations and 24 distinct finalist genotypes")
    if any(row != [101, 211, 307] for row in data["simulation_seeds"].to_list()):
        raise ValueError("Every nominee needs one outcome from each whole-cell seed")

    data = data.with_columns(
        (pl.col("fba_growth_fraction_wt") * 100).alias("fba_percent_wt"),
        (pl.col("essential_deleted") - pilot["essential_deleted"]).alias(
            "new_essential_knockouts"
        ),
    )
    by_method = [data.filter(pl.col("method") == method) for method in methods]
    if [group.height for group in by_method] != [5] * len(methods):
        raise ValueError("Expected five nominations in each method")
    if data["genes_deleted"].min() <= pilot_knockouts:
        raise ValueError("Every finalist should extend the pilot")
    if (
        data.unique(["state_id", "mean_divisions"]).height
        != data["state_id"].n_unique()
    ):
        raise ValueError("Duplicate genotype outcomes disagree")
    unique = data.group_by("state_id", maintain_order=True).agg(
        pl.exclude("state_id", "method").first(),
        pl.when(pl.col("method").n_unique() > 1)
        .then(pl.lit("shared_baseline"))
        .otherwise(pl.col("method").first())
        .alias("method"),
    )
    return by_method, colors, labels, methods, pilot_knockouts, unique


@app.cell
def _(StrMethodFormatter, np, plt):
    def figure(widths, *, left, right=0.985, bottom=0.20, top=0.96, gap=0.30):
        fig, axes = plt.subplots(
            1,
            len(widths),
            figsize=(11.45, 3.95),
            width_ratios=widths,
            layout="none",
            facecolor="white",
            squeeze=False,
        )
        fig.subplots_adjust(left=left, right=right, bottom=bottom, top=top, wspace=gap)
        for ax in axes[0]:
            ax.tick_params(labelsize=12, length=0, pad=6, colors="#293848")
            ax.xaxis.label.set(color="#172432", fontsize=14)
            ax.yaxis.label.set(color="#172432", fontsize=14)
            for spine in ax.spines.values():
                spine.set_visible(False)
            ax.set_axisbelow(True)
        return fig, axes[0]

    def method_axis(ax, labels, xlabel, *, xmax=None, ticks=None):
        ax.set(
            yticks=np.arange(len(labels)),
            yticklabels=labels,
            ylim=(len(labels) - 0.5, -0.5),
            xlabel=xlabel,
        )
        ax.set_xlim(left=0, right=xmax)
        if ticks is not None:
            ax.set_xticks(ticks)
        ax.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        ax.grid(axis="x", color="#e0e7ed", linewidth=0.9)

    def divisions_axis(ax):
        ax.set(
            ylim=(-0.6, 20.8),
            yticks=[0, 5, 10, 15, 20],
            ylabel="Mean completed divisions",
        )
        ax.grid(axis="both", color="#e0e7ed", linewidth=0.9)

    return divisions_axis, figure, method_axis


@app.cell
def _(mo):
    mo.md("""
    ## Search outcomes

    **Calculation.** Each method nominated five genomes, one per search.
    Count total knockouts including the 1,030 inherited from the pilot.
    Average observed completed divisions across three whole-cell simulation
    seeds per genome, then average those values by method. All observed
    divisions count, including those before a model error. The cap was 20
    divisions per seed. Box plots show the median, quartiles and Tukey whiskers
    (up to 1.5 times the interquartile range), with every nominee drawn as a dot.

    **Interpretation.** The mean shows the trade-off between knockout depth
    and simulated persistence. The distributions show how widely outcomes
    varied across five searches. The deeper baselines were an exploratory
    extension with different search budgets. A model error leaves viability
    unresolved, and the 20-division cap limits the comparison.
    """)
    return


@app.cell
def _(
    Patch,
    by_method,
    colors,
    figure,
    labels,
    method_axis,
    np,
    pilot_knockouts,
):
    means_fig, _axes = figure([1, 1], left=0.168, bottom=0.28, gap=0.15)
    _y = np.arange(len(labels))
    _deleted = np.array([group["genes_deleted"].mean() for group in by_method])
    _divisions = [group["mean_divisions"].mean() for group in by_method]
    _inherited_color = "#CBD5DF"
    _axes[0].barh(_y, pilot_knockouts, color=_inherited_color, height=0.59)
    _axes[0].barh(
        _y, _deleted - pilot_knockouts, left=pilot_knockouts, color=colors, height=0.59
    )
    _axes[1].barh(_y, _divisions, color=colors, height=0.59)
    method_axis(
        _axes[0],
        labels,
        "Mean total knockouts",
        xmax=2100,
        ticks=[0, 500, 1000, 1500, 2000],
    )
    method_axis(
        _axes[1], labels, "Mean completed divisions", xmax=20, ticks=[0, 5, 10, 15, 20]
    )
    _axes[1].tick_params(labelleft=False)
    means_fig.legend(
        handles=[Patch(facecolor=_inherited_color, label="1,030 pilot knockouts")],
        loc="lower center",
        frameon=False,
        fontsize=11,
        bbox_to_anchor=(0.54, 0.01),
    )
    means_fig
    return (means_fig,)


@app.cell
def _(by_method, colors, figure, labels, method_axis, np):
    box_fig, _axes = figure([1, 1], left=0.168, gap=0.15)
    for _ax, _field, _xlabel, _xmax, _ticks in zip(
        _axes,
        ["genes_deleted", "mean_divisions"],
        ["Total knockouts per nominee", "Mean completed divisions per nominee"],
        [2300, 20.8],
        [[0, 500, 1000, 1500, 2000], [0, 5, 10, 15, 20]],
        strict=True,
    ):
        for _row, (_group, _color) in enumerate(zip(by_method, colors, strict=True)):
            _values = _group[_field].to_numpy()
            _ax.boxplot(
                _values,
                positions=[_row],
                orientation="horizontal",
                widths=0.46,
                manage_ticks=False,
                patch_artist=True,
                showfliers=False,
                boxprops={
                    "facecolor": _color + "24",
                    "edgecolor": _color,
                    "linewidth": 1.4,
                },
                medianprops={"color": _color, "linewidth": 2.0},
                whiskerprops={"color": _color},
                capprops={"color": _color},
            )
            _ax.scatter(
                np.sort(_values),
                _row + np.linspace(-0.15, 0.15, len(_values)),
                s=29,
                color=_color,
                edgecolor="white",
                linewidth=0.5,
                zorder=4,
            )
        method_axis(_ax, labels, _xlabel, xmax=_xmax, ticks=_ticks)
    _axes[1].tick_params(labelleft=False)
    _axes[1].set_xlim(left=-0.65)
    box_fig
    return (box_fig,)


@app.cell
def _(mo):
    mo.md("""
    ## Growth and functional retention

    **Calculation.** Express predicted FBA growth as a percentage of the
    wild-type MG1655 prediction and plot it against mean observed divisions
    for each distinct genotype. Count KEGG modules newly incomplete relative
    to the pilot, among the modules complete in wild type. Count additional
    knockouts of genes annotated essential beyond the pilot's 53. The
    retention plot shows the range and mean across five nominees per method.

    **Interpretation.** FBA measures predicted metabolic growth, while
    whole-cell division tests persistence in the simulation. One adaptive
    nominee had near-wild-type FBA growth but few observed divisions. KEGG and
    essentiality counts summarize annotations and depend on model coverage and
    conditions. FBA and KEGG reuse information available during search.
    """)
    return


@app.cell
def _(divisions_axis, figure, methods, pl, unique):
    fba_fig, (_ax,) = figure([1], left=0.111, right=0.76)
    _legend = methods | {"shared_baseline": ("Shared baseline", "#697485")}
    for _method, (_label, _color) in _legend.items():
        _subset = unique.filter(pl.col("method") == _method)
        _ax.scatter(
            _subset["fba_percent_wt"],
            _subset["mean_divisions"],
            s=65,
            color=_color,
            edgecolors="white",
            linewidth=0.7,
            label=_label,
        )
    _ax.set(
        xlim=(-2, 104),
        xticks=[0, 20, 40, 60, 80, 100],
        xlabel="FBA growth (% of wild type)",
    )
    divisions_axis(_ax)
    _ax.legend(
        loc="center left",
        bbox_to_anchor=(1.02, 0.5),
        frameon=False,
        fontsize=12,
        labelspacing=0.85,
    )
    fba_fig
    return (fba_fig,)


@app.cell
def _(by_method, colors, figure, labels, method_axis):
    retention_fig, _axes = figure([1, 1], left=0.168, bottom=0.28, gap=0.15)
    for _ax, _field, _xlabel in zip(
        _axes,
        ["kegg_modules_newly_broken", "new_essential_knockouts"],
        ["Newly incomplete KEGG modules", "New knockouts annotated essential"],
        strict=True,
    ):
        for _row, (_group, _color) in enumerate(zip(by_method, colors, strict=True)):
            _values = _group[_field]
            _ax.hlines(
                _row,
                _values.min(),
                _values.max(),
                color=_color,
                linewidth=2,
                alpha=0.65,
            )
            _ax.scatter(
                _values.mean(), _row, s=62, color=_color, edgecolor="white", zorder=3
            )
        method_axis(_ax, labels, _xlabel, xmax=46, ticks=[0, 10, 20, 30, 40])
    _axes[1].tick_params(labelleft=False)
    _range = _axes[0].plot([], [], color="#526174", lw=2, label="Min–max")[0]
    _mean = _axes[0].scatter([], [], color="#526174", s=40, label="Mean")
    retention_fig.legend(
        handles=[_range, _mean],
        loc="lower center",
        frameon=False,
        fontsize=11,
        ncols=2,
        bbox_to_anchor=(0.54, 0.01),
    )
    retention_fig
    return (retention_fig,)


@app.cell
def _(mo):
    mo.md("""
    ## Gene Ontology enrichment

    **Calculation.** Use the additional knockouts after the pilot, with
    annotated genes still present in the pilot as the background. Test direct
    GO annotations with at least five background genes for overrepresentation
    by hypergeometric test. Control false discovery rate within each genome and
    scope with Benjamini–Hochberg. Rank terms by the number of distinct finalist
    genotypes with q ≤ 0.05, breaking ties by lowest q and then GO ID. Display
    the top five terms and count significant nominations out of five per method.

    **Interpretation.** All five adaptive nominees had more knockouts of genes
    annotated for anaerobic electron transport than expected from their deletion
    sets. These genes support [respiration with alternative electron acceptors](https://pmc.ncbi.nlm.nih.gov/articles/PMC1169511/).
    The simulation used aerobic glucose. The microcompartment and ethanolamine
    terms overlap because the [ethanolamine utilization pathway](https://pubmed.ncbi.nlm.nih.gov/39023255/)
    uses a bacterial microcompartment. The two terms shared eight or nine deleted
    genes in four adaptive nominees. These are recurring annotation signals in
    selected genomes. Growth under alternative conditions and a retrieval effect
    remain open questions.
    """)
    return


@app.cell
def _(by_method, figure, go_tests, labels, np, pl, unique):
    _passing = go_tests.filter(
        (pl.col("scope") == "additional_to_root") & (pl.col("q_value") <= 0.05)
    ).join(unique.select("state_id"), on="state_id", how="semi")
    _top = (
        _passing.group_by("go_id", "name")
        .agg(pl.col("state_id").n_unique().alias("recurrence"), pl.col("q_value").min())
        .sort(["recurrence", "q_value", "go_id"], descending=[True, False, False])
        .head(5)
    )
    _counts = np.array(
        [
            [
                _passing.filter(
                    (pl.col("go_id") == _term)
                    & pl.col("state_id").is_in(_group["state_id"].to_list())
                ).height
                for _group in by_method
            ]
            for _term in _top["go_id"]
        ]
    )
    go_fig, (_ax,) = figure([1], left=0.277, right=0.98, bottom=0.27)
    _heatmap = _ax.imshow(_counts, cmap="Blues", aspect="auto", vmin=0, vmax=5)
    _ax.set(xticks=range(len(labels)), yticks=range(_top.height))
    _ax.set_xticklabels(labels, rotation=24, ha="right", rotation_mode="anchor")
    _ax.set_yticklabels(
        _top["name"].str.replace(" transmembrane transport", " transport").to_list()
    )
    _bar = go_fig.colorbar(_heatmap, ax=_ax, pad=0.025, ticks=range(6), fraction=0.036)
    _bar.set_label("Enriched nominees (of 5)", fontsize=12, color="#172432")
    _bar.ax.tick_params(labelsize=11, length=0, colors="#293848")
    _bar.outline.set_visible(False)
    go_fig
    return (go_fig,)


@app.cell
def _(mo):
    mo.md("""
    ## Knockout overlap and interaction pairs

    **Calculation.** Compare additional knockout sets by Jaccard overlap
    (intersection divided by union). For each pair of methods, take the median
    across genome pairs, excluding self-comparisons. Count known negative
    genetic-interaction pairs whose genes are both deleted in the nominee,
    subtracting pairs already co-deleted in the pilot.

    **Interpretation.** Most pairs of distinct genomes shared a small fraction
    of their new knockouts. Co-deleted pair counts were strongly associated with
    knockout depth and showed little rank association with observed divisions
    in this sample. The interactions come from mapped W3110 BioGRID data, with
    incomplete coverage of MG1655.
    """)
    return


@app.cell
def _(
    MaxNLocator,
    StrMethodFormatter,
    by_method,
    combinations,
    distances,
    figure,
    labels,
    np,
    product,
    unique,
):
    _overlap = {
        frozenset((a, b)): 100 * (1 - distance)
        for a, b, distance in distances.select(
            "state_id_a", "state_id_b", "additional_deleted_jaccard_distance"
        ).iter_rows()
    }
    if len(_overlap) != unique.height * (unique.height - 1) // 2:
        raise ValueError("Expected one distance for every distinct genotype pair")

    _ids = [group["state_id"].to_list() for group in by_method]
    _matrix = np.zeros((len(_ids), len(_ids)))
    for _i, _left in enumerate(_ids):
        for _j, _right in enumerate(_ids):
            _pairs = combinations(_left, 2) if _i == _j else product(_left, _right)
            _matrix[_i, _j] = np.median(
                [_overlap[frozenset((a, b))] for a, b in _pairs if a != b]
            )

    overlap_fig, (_heat, _scatter) = figure(
        [1, 1.05], left=0.164, bottom=0.27, gap=0.60
    )
    _color_max = int(np.ceil(_matrix.max() / 10)) * 10
    _map = _heat.imshow(_matrix, cmap="Blues", aspect="auto", vmin=0, vmax=_color_max)
    _heat.set(xticks=range(len(labels)), yticks=range(len(labels)))
    _heat.set_xticklabels(
        labels, rotation=30, ha="right", rotation_mode="anchor", fontsize=11
    )
    _heat.set_yticklabels(labels)
    _bar = overlap_fig.colorbar(
        _map, ax=_heat, pad=0.04, ticks=range(0, _color_max + 1, 10), fraction=0.055
    )
    _bar.set_label("Median overlap (%)", fontsize=11, color="#172432")
    _bar.ax.tick_params(labelsize=10, length=0, colors="#293848")
    _bar.outline.set_visible(False)
    _scatter.scatter(
        unique["additional_deletions"],
        unique["negative_pairs_newly_codeleted"],
        s=58,
        color="#286AA2",
        edgecolors="white",
        linewidth=0.7,
    )
    _scatter.set(xlabel="Additional knockouts", ylabel="Newly co-deleted pairs")
    _scatter.grid(axis="both", color="#e0e7ed", linewidth=0.9)
    for _axis in [_scatter.xaxis, _scatter.yaxis]:
        _axis.set_major_locator(MaxNLocator(nbins=4, integer=True))
        _axis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
    overlap_fig
    return (overlap_fig,)


@app.cell
def _(
    box_fig,
    export_dir,
    fba_fig,
    go_fig,
    json,
    means_fig,
    mo,
    overlap_fig,
    receipt,
    retention_fig,
    sha256,
):
    export_dir.mkdir(parents=True, exist_ok=True)
    _figures = {
        "comparison-means": means_fig,
        "comparison-boxplots": box_fig,
        "fba-division": fba_fig,
        "functional-retention": retention_fig,
        "go-enrichment": go_fig,
        "knockout-overlap": overlap_fig,
    }
    _files = {}
    for _stem, _fig in _figures.items():
        _file = export_dir / f"{_stem}.png"
        _fig.savefig(_file, dpi=240, facecolor="white")
        _files[_file.name] = sha256(_file)
    _manifest = {
        "source_experiment": receipt["experiment_id"],
        "source_tables": receipt["tables"],
        "figures": _files,
    }
    (export_dir / "manifest.json").write_text(json.dumps(_manifest, indent=2) + "\n")
    mo.md(f"Saved {len(_files)} verified-input figure exports to `{export_dir}`.")
    return


if __name__ == "__main__":
    app.run()
