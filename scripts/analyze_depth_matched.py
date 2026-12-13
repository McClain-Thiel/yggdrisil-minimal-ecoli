import marimo

__generated_with = "0.25.2"
app = marimo.App(width="medium")


@app.cell(hide_code=True)
def imports():
    import hashlib
    import json
    import math
    from collections import Counter
    from pathlib import Path

    import marimo as mo
    import matplotlib
    import matplotlib.pyplot as plt
    import polars as pl
    from matplotlib.figure import Figure
    from matplotlib.lines import Line2D

    return (
        Counter,
        Figure,
        Line2D,
        Path,
        hashlib,
        json,
        math,
        matplotlib,
        mo,
        pl,
        plt,
    )


@app.cell(hide_code=True)
def reading_style(mo):
    def chapter(number: str, title: str, body: str) -> mo.Html:
        """Give narrative cells a consistent reading width and section anchor."""
        return mo.Html(
            f'<section class="ygg-prose" id="chapter-{number}">'
            f'<div class="ygg-kicker">{number}</div><h2>{title}</h2>'
            f"{mo.md(body).text}</section>"
        )

    reading_css = """
    <style>
    .ygg-prose, .ygg-cover {max-width:780px;margin:28px auto 20px;color:light-dark(#22252a,#e6e8e4);}
    .ygg-prose, .ygg-prose .paragraph, .ygg-prose p, .ygg-prose li {font-family:Georgia,'Times New Roman',serif;font-size:17px;line-height:1.75;}
    .ygg-prose h2,.ygg-cover h1 {font-family:'PT Sans',-apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;letter-spacing:-.025em;line-height:1.15;}
    .ygg-prose h2 {font-size:31px;margin:9px 0 22px;}
    .ygg-cover h1 {font-size:clamp(38px,5vw,57px);font-weight:700;margin:18px 0 22px;}
    .ygg-kicker {font:12px/1.5 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;text-transform:uppercase;letter-spacing:.13em;color:light-dark(#486957,#a9cbb3);}
    .ygg-cover .ygg-lead {font:22px/1.55 Georgia,serif;color:light-dark(#535b54,#c1c9c2);}
    .ygg-byline,.ygg-caption {font:13px/1.6 -apple-system,BlinkMacSystemFont,'Segoe UI',sans-serif;color:light-dark(#646b65,#adb6ae);}
    .ygg-note {border-left:3px solid #4e715b;padding:2px 0 2px 20px;margin:25px 0;}
    .ygg-nav {border-top:1px solid #cbd3cb;border-bottom:1px solid #cbd3cb;padding:18px 0;margin:30px 0;display:flex;gap:16px;flex-wrap:wrap;font:14px/1.5 sans-serif;}
    .ygg-prose a,.ygg-cover a {color:inherit;text-decoration-color:#809c87;text-underline-offset:3px;}
    .ygg-methods {display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:0;border-block:1px solid #cbd3cb;margin:25px 0;font:15px/1.55 sans-serif;}
    .ygg-methods > div {padding:22px 18px;border-right:1px solid #cbd3cb;}
    .ygg-methods > div:last-child {border:0;}
    .ygg-methods strong {display:block;margin-bottom:10px;}
    .ygg-prose table {font:14px/1.55 sans-serif;}
    .ygg-diagram {max-width:920px;margin:22px auto;}
    .ygg-diagram svg {width:100%;height:auto;display:block;background:#fafbf8;border-radius:3px;}
    @media(max-width:680px){.ygg-methods{grid-template-columns:repeat(2,minmax(0,1fr));}.ygg-prose,.ygg-cover{padding:0 10px;}.ygg-prose p,.ygg-prose li{font-size:16px;}}
    @media print {.ygg-prose,.ygg-cover{color:#22252a;}.ygg-prose h2{break-after:avoid;} .ygg-diagram{break-inside:avoid;}}
    </style>
    """
    return chapter, reading_css


@app.cell(hide_code=True)
def cover(mo, reading_css):
    mo.Html(
        reading_css
        + """
    <header class="ygg-cover">
    <div class="ygg-kicker">Yggdrisil · Genome reduction · Research discussion</div>
    <h1>Which genes can we<br>afford to lose?</h1>
    <p class="ygg-lead">Using agents to explore smaller E. coli genomes—and a whole-cell model to find out what the first screens missed.</p>
    <p class="ygg-byline">McClain Thiel · Notes for Chris · 11 November 2026</p>
    <nav class="ygg-nav" aria-label="Reading path">
    <a href="#chapter-01">The idea</a><a href="#chapter-03">The experiment</a>
    <a href="#chapter-06">Original results</a><a href="#chapter-08">Deeper baselines</a>
    <a href="#chapter-12">What next?</a><a href="#chapter-A">Data &amp; appendix</a>
    </nav>
    <div class="ygg-note"><p style="font:17px/1.7 Georgia,serif">We can find substantially reduced designs that keep dividing in the model. The interesting question is <em>how we find them</em>—and whether different ways of choosing deletions preserve different kinds of function.</p></div>
    <p class="ygg-caption">A working explainer built from saved, verified results. This notebook redraws figures; it does not run searches or simulations. Model persistence is evidence for a design, not proof of a viable laboratory strain.</p>
    </header>
    """
    )
    return


@app.cell(hide_code=True)
def verified_data(Counter, Path, hashlib, json, math, pl):
    repo = Path(__file__).resolve().parents[1]
    source = repo / "experiments/comparisons/depth-matched-20261111.json"
    source_sha256 = "79b77329c643f5d799fe67fc85ab40d3c2a6212fd1bd18c49e382f78ca1adf3e"
    _raw = source.read_bytes()
    if hashlib.sha256(_raw).hexdigest() != source_sha256:
        raise ValueError(
            "The frozen comparison changed; inspect provenance before updating the analysis."
        )
    comparison = json.loads(_raw)
    method_order = [
        "no_retrieval",
        "frozen_dossier",
        "adaptive_literature",
        "greedy_block",
        "randomized_block",
    ]
    method_labels = {
        "no_retrieval": "No retrieval",
        "frozen_dossier": "Frozen dossier",
        "adaptive_literature": "Adaptive literature",
        "greedy_block": "Greedy",
        "randomized_block": "Randomized",
    }
    method_colors = dict(
        zip(method_order, ["#466b88", "#9a6885", "#367358", "#b7802a", "#ba573b"])
    )
    endpoint_labels = {
        "reached_max_generations": "20 divisions",
        "nondivision_max_duration": "Nondivision at cap",
        "model_exception": "Model / numerical error",
    }
    endpoint_markers = {
        "reached_max_generations": "o",
        "nondivision_max_duration": "v",
        "model_exception": "X",
    }
    headings = [
        ("No retrieval", ["no_retrieval"]),
        ("Frozen dossier", ["frozen_dossier"]),
        ("Adaptive literature", ["adaptive_literature"]),
        ("Baselines", ["greedy_block", "randomized_block"]),
    ]
    _rows, _lines, _cycles, _seen = [], [], [], {}
    for _row in comparison["comparison_rows"]:
        _outcomes = _row["outcomes"]
        if sorted(o["simulation_seed"] for o in _outcomes) != [101, 211, 307]:
            raise ValueError("Missing or duplicate simulation seed")
        _counts = Counter(o["terminal_reason"] for o in _outcomes)
        _all_three = _counts["reached_max_generations"] == 3
        if _all_three != _row["all_three_reached20"]:
            raise ValueError("Recorded nominee success disagrees with its trajectories")
        _shared = (
            sum(
                r["state_id"] == _row["state_id"] for r in comparison["comparison_rows"]
            )
            > 1
        )
        _base = {
            k: _row[k]
            for k in (
                "method",
                "search_seed",
                "state_id",
                "study",
                "source_run_id",
                "deletions",
            )
        }
        _rows.append(
            {
                **_base,
                "registry_percent": 100 * _row["deletions"] / 4290,
                "all_three_at20": _all_three,
                "at20": _counts["reached_max_generations"],
                "nondivision": _counts["nondivision_max_duration"],
                "errors": _counts["model_exception"],
                "shared_genotype": _shared,
            }
        )
        for _outcome in _outcomes:
            _n = _outcome["generations_completed"]
            _reason = _outcome["terminal_reason"]
            if (
                _reason not in endpoint_labels
                or type(_n) is not int
                or not 0 <= _n <= 20
            ):
                raise ValueError("Unexpected endpoint or division count")
            if (_reason == "reached_max_generations") != (_n == 20):
                raise ValueError("Endpoint label disagrees with the generation count")
            _durations, _folds = (
                _outcome["generation_durations_s"],
                _outcome["dry_mass_fold_changes"],
            )
            if (
                len(_durations) != _n
                or len(_folds) != _n
                or any(not math.isfinite(v) or v <= 0 for v in _durations + _folds)
            ):
                raise ValueError(
                    "Missing, nonfinite or nonpositive closed-cycle measurements"
                )
            _key = (_row["study"], _row["state_id"], _outcome["simulation_seed"])
            if _key in _seen and _seen[_key] != _outcome:
                raise ValueError("Shared genotype has conflicting trajectory records")
            _seen[_key] = _outcome
            _line = {
                **_base,
                "simulation_seed": _outcome["simulation_seed"],
                "divisions": _n,
                "endpoint": _reason,
                "shared_genotype": _shared,
            }
            _lines.append(_line)
            for _generation, (_duration, _fold) in enumerate(
                zip(_durations, _folds), 1
            ):
                _cycles.append(
                    {
                        **_line,
                        "generation": _generation,
                        "division_time_min": _duration / 60,
                        "dry_mass_fold": _fold,
                    }
                )
    nominees = pl.DataFrame(_rows)
    lineages = pl.DataFrame(_lines)
    cycles = pl.DataFrame(_cycles)
    physical_lineages = lineages.unique(
        subset=["study", "state_id", "simulation_seed"], maintain_order=True
    )
    physical_cycles = cycles.unique(
        subset=["study", "state_id", "simulation_seed", "generation"],
        maintain_order=True,
    )
    controls = pl.DataFrame(comparison["controls"])
    if nominees.height != 25 or physical_lineages.height != 72 or controls.height != 6:
        raise ValueError("Unexpected cohort size")
    for _method in method_order:
        _m = nominees.filter(pl.col("method") == _method)
        _terminal = Counter(
            lineages.filter(pl.col("method") == _method)["endpoint"].to_list()
        )
        _expected = comparison["method_summary"][_method]
        if (
            _m.height != _expected["assigned_searches"]
            or _m["all_three_at20"].sum() != _expected["all_three_reached20"]
            or dict(_terminal) != _expected["terminal_counts"]
        ):
            raise ValueError(f"Summary disagrees with original outcomes: {_method}")
    return (
        controls,
        endpoint_labels,
        endpoint_markers,
        headings,
        lineages,
        method_colors,
        method_labels,
        method_order,
        nominees,
        physical_cycles,
        physical_lineages,
        repo,
        source,
        source_sha256,
    )


@app.cell(hide_code=True)
def idea(chapter):
    chapter(
        "01",
        "A good edit is a hypothesis",
        """
    Imagine trying to make a complicated design smaller. You start with something
    that works, remove a piece, and check what happened. If it still works, you might
    keep going. If it breaks, the previous version is still there—you can return to
    it and try something else.

    That gives us a graph of alternative designs. **Nodes are states; edges are
    edits.** An edit creates a candidate, not a guaranteed improvement.

    For a genome, the difficulty is deciding what counts as “still works”. A gene can
    look dispensable by itself and matter in combination with another deletion.
    We therefore want informed proposals, several kinds of evidence, and a record
    of the paths that did not work as well as the ones that did.
    """,
    )
    return


@app.cell(hide_code=True)
def framework(chapter):
    chapter(
        "02",
        "Yggdrisil keeps the search legible",
        """
    Yggdrisil is the reusable search framework underneath this experiment. A policy
    chooses a saved state and proposes an edit. The application applies it, schedules
    its evaluations, and records the evidence. The policy can then choose where to
    go next. An LLM is one possible policy; a simple algorithm can use the same machinery.

    Equivalent states merge even if we reach them by different paths. Evaluations
    are cached against the state, evaluator version and configuration. States,
    decisions, feedback and failed attempts remain in a persistent graph, so we can
    inspect a result or resume from its checkpoint.

    The framework supplies that bookkeeping and search structure. **The E. coli
    application supplies the gene representation, biology tools and growth checks.**
    """,
    )
    return


@app.cell(hide_code=True)
def search_diagram(mo):
    mo.Html("""
    <figure class="ygg-diagram">
    <svg viewBox="0 0 940 335" role="img" aria-labelledby="search-title search-desc">
    <title id="search-title">Search keeps alternatives and failed candidates</title>
    <desc id="search-desc">A starting state branches into a passing child and a failing child. We return to the passing child for another edit. Choose, propose, evaluate and record form a repeating loop. This is a schematic, not an experiment trace.</desc>
    <defs><marker id="arrow-search" markerWidth="7" markerHeight="7" refX="6" refY="3" orient="auto"><path d="M0 0L6 3L0 6" fill="none" stroke="#87958a"/></marker></defs>
    <g font-family="sans-serif" font-size="15" fill="#283d2e">
    <text x="34" y="36" font-size="12" letter-spacing="2">THE SEARCH LOOP</text>
    <g fill="#edf2eb" stroke="#bccabc"><rect x="34" y="55" width="185" height="53" rx="5"/><rect x="262" y="55" width="185" height="53" rx="5"/><rect x="490" y="55" width="185" height="53" rx="5"/><rect x="718" y="55" width="185" height="53" rx="5"/></g>
    <text x="126" y="87" text-anchor="middle">Choose a saved state</text><text x="354" y="87" text-anchor="middle">Propose an edit</text><text x="582" y="87" text-anchor="middle">Evaluate the candidate</text><text x="810" y="87" text-anchor="middle">Record &amp; choose again</text>
    <g stroke="#87958a" fill="none" marker-end="url(#arrow-search)"><path d="M220 81H257"/><path d="M448 81H485"/><path d="M676 81H713"/><path d="M810 110V130H126V112"/></g>
    <g stroke="#a5b5a7" fill="none" stroke-width="1.5"><path d="M158 236L365 192L571 222L777 192"/><path d="M158 236L365 285"/><path d="M365 192L571 285"/></g>
    <g fill="#e0ece0" stroke="#56765c" stroke-width="1.5"><circle cx="158" cy="236" r="17"/><circle cx="365" cy="192" r="17"/><circle cx="571" cy="222" r="17"/><circle cx="777" cy="192" r="17"/></g>
    <g fill="#f4e4de" stroke="#b67b67" stroke-width="1.5"><circle cx="365" cy="285" r="13"/><circle cx="571" cy="285" r="13"/></g>
    <text x="158" y="277" text-anchor="middle">Starting design</text><text x="365" y="163" text-anchor="middle">Passes the screen</text><text x="777" y="163" text-anchor="middle">Another candidate</text>
    <text x="675" y="291" font-size="13" fill="#8a5545">Failed checks stay in the graph</text>
    </g></svg>
    <figcaption class="ygg-caption">Schematic only. Branches represent alternatives, not a predetermined march toward a smaller viable genome.</figcaption>
    </figure>
    """)
    return


@app.cell(hide_code=True)
def application(chapter):
    chapter(
        "03",
        "From a search graph to a smaller cell",
        """
    Here, a state is a set of deleted gene IDs. A proposal adds a bundle of deletions
    to a saved parent. We rank candidates by deletion count after they pass two
    growth checks: **positive flux-balance-analysis (FBA) growth**, and
    **resource-balance-analysis (RBA) feasibility at 0.1 h⁻¹**.

    FBA asks whether the metabolic network can carry a growth-supporting flux.
    RBA adds constraints on the resources needed to support growth. Gene annotations,
    experimental essentiality calls and pathway information give the policy more
    context, but they do not replace these gates.

    We then freeze one nominee per search and assess it with **vEcoli**, following
    one daughter through up to 20 generations. Whole-cell outcomes were not fed back
    into these searches. This later test can expose problems that the cheaper gates miss.
    """,
    )
    return


@app.cell(hide_code=True)
def evaluation_ladder(mo):
    mo.Html("""
    <figure class="ygg-diagram"><svg viewBox="0 0 940 184" role="img" aria-labelledby="ladder-title ladder-desc">
    <title id="ladder-title">Screen during search, freeze, then validate</title>
    <desc id="ladder-desc">Many proposals are screened by FBA and RBA. A fixed selection rule freezes one genome per search. Each nominee then has three whole-cell lineages. Whole-cell outcomes are not search feedback.</desc>
    <g font-family="sans-serif" fill="#263c2c"><path d="M40 76H899" stroke="#c0cdbf" stroke-width="2"/>
    <g fill="#f0f4ed" stroke="#a4b6a6"><rect x="30" y="37" width="242" height="78" rx="5"/><rect x="342" y="37" width="242" height="78" rx="5"/><rect x="654" y="37" width="255" height="78" rx="5"/></g>
    <text x="151" y="65" text-anchor="middle" font-size="17">Search &amp; cheap screens</text><text x="151" y="91" text-anchor="middle" font-size="13">Propose → FBA / RBA → record</text>
    <text x="463" y="65" text-anchor="middle" font-size="17">Freeze one nominee</text><text x="463" y="91" text-anchor="middle" font-size="13">Deletion count → FBA → state ID</text>
    <text x="781" y="65" text-anchor="middle" font-size="17">Whole-cell assessment</text><text x="781" y="91" text-anchor="middle" font-size="13">3 seeds × up to 20 generations</text>
    <text x="470" y="153" text-anchor="middle" font-size="13" fill="#637568">The genome is selected before its whole-cell outcome is known.</text></g></svg></figure>
    """)
    return


@app.cell(hide_code=True)
def methods(chapter, mo):
    mo.vstack(
        [
            chapter(
                "04",
                "What do we let the policy know?",
                """
    We compare three information conditions for the agent and two non-LLM policies.
    All use the same genotype representation and growth gates. “No retrieval” still
    has the normal gene annotations and tools; it does not mean the agent knows
    nothing about biology.
    """,
            ),
            mo.Html("""<div class="ygg-methods">
    <div><strong style="color:#466b88">No retrieval</strong>Agent proposes deletions using the ordinary tools and saved search feedback.</div>
    <div><strong style="color:#9a6885">Frozen dossier</strong>The same setup, with an immutable literature dossier supplied before search.</div>
    <div><strong style="color:#367358">Adaptive literature</strong>Starts with that same dossier and can retrieve more literature during search.</div>
    <div><strong style="color:#b7802a">Baselines</strong>Greedy and randomized deletion policies. Keep their results distinct; neither calls an LLM.</div>
    </div>"""),
        ]
    )
    return


@app.cell(hide_code=True)
def design(chapter):
    chapter(
        "05",
        "A comparison we can trace back",
        """
    The replicated study assigned **five searches per method**, starting from the
    same saved genome with **1,030 deletions**. Each search had a ceiling of 100 new
    candidate evaluations. We kept every assigned search, including early model
    errors and budget stops, and selected one terminal nominee using the frozen rule.

    Each unique nominee was tested with simulation seeds 101, 211 and 307 in aerobic
    M9 glucose at 37°C: one daughter followed, at most 20 generations, and a
    10,800-second cap per cell. A method's success count below is the number of its
    **five search nominees whose three lineages all reach 20**. The three cell seeds
    are repeated tests of a design, not three independent design searches.

    **What does a deletion percentage mean here?** We count gene IDs against a
    4,290-gene registry. Total deletions include the inherited 1,030; new deletions
    are total minus 1,030. That is not a percentage of DNA length. The functional
    panels and whole-cell mapping have separate denominators, and the simulation
    implements expression knockouts rather than building a shortened chromosome.

    The original primary contrast was no retrieval versus greedy; literature
    contrasts were secondary. Realized budgets differ: only one adaptive search
    reached 100 evaluations. That matters when interpreting a method comparison.
    """,
    )
    return


@app.cell(hide_code=True)
def original_data(hashlib, json, method_order, nominees, pl, repo):
    original_source = repo / "experiments/comparisons/search-replication-20261109.json"
    original_sha256 = "f70b6a2dc78416bc2c2bd49503470c17a9c24c999402dbd81c6e69bbe3458da2"
    _raw_original = original_source.read_bytes()
    if hashlib.sha256(_raw_original).hexdigest() != original_sha256:
        raise ValueError(
            "Original replication metadata changed; review the source before analysis"
        )
    original = json.loads(_raw_original)
    _original_rows, _original_lines = [], []
    for _genotype in original["genotypes"]:
        if _genotype["is_control"]:
            continue
        if sorted(v["seed"] for v in _genotype["lineages"]) != [101, 211, 307]:
            raise ValueError(
                "Original genotype has missing or duplicate simulation seeds"
            )
        for _search in _genotype["search_runs"]:
            _base = {
                "method": _search["method"],
                "search_seed": _search["seed"],
                "deletions": _genotype["deletions"],
                "state_id": _genotype["state_id"],
                "all_three_at20": _genotype["all_three_seeds_passed"],
                "evaluations": _search["evaluations"],
                "search_status": _search["search_status"],
                "model_spend_usd": _search["model_spend_usd"],
            }
            _original_rows.append(_base)
            for _line in _genotype["lineages"]:
                _original_lines.append(
                    {
                        **_base,
                        "simulation_seed": _line["seed"],
                        "divisions": _line["generations_completed"],
                        "endpoint": _line["terminal_reason"],
                    }
                )
    original_nominees = pl.DataFrame(_original_rows)
    original_lineages = pl.DataFrame(_original_lines)
    if original_nominees.height != 25 or original_lineages.height != 75:
        raise ValueError(
            "Original comparison must contain 25 nominations and 75 nominal trajectories"
        )
    for _method in method_order:
        _rows = original_nominees.filter(pl.col("method") == _method)
        if (
            _rows.height != 5
            or _rows["all_three_at20"].sum()
            != original["methods"][_method]["all_three_seed_primary_successes"]
        ):
            raise ValueError(f"Original method summary mismatch: {_method}")
        if _method in method_order[:3]:
            for _r in _rows.iter_rows(named=True):
                _matched = nominees.filter(
                    (pl.col("method") == _method)
                    & (pl.col("search_seed") == _r["search_seed"])
                )
                if _matched.height != 1 or any(
                    _matched[k][0] != _r[k]
                    for k in ("state_id", "deletions", "all_three_at20")
                ):
                    raise ValueError(
                        "Reused agent nominee differs from the original study"
                    )
    return (
        original,
        original_lineages,
        original_nominees,
        original_sha256,
        original_source,
    )


@app.cell(hide_code=True)
def original_story(chapter, method_order, original):
    _counts = [
        original["methods"][m]["all_three_seed_primary_successes"] for m in method_order
    ]
    chapter(
        "06",
        "The first result: depth changes the story",
        f"""
    The original three-seed completion counts were **{_counts[0]}/5 no retrieval,
    {_counts[1]}/5 frozen dossier, {_counts[2]}/5 adaptive literature, and
    {_counts[3]}/5 for each baseline**. So the simple baselines did produce designs
    that kept dividing. We should show that plainly.

    But their successful designs removed only **1,040–1,080 genes in total**:
    just **10–50 new deletions** beyond the starting genome. Several successful
    agent designs went much further. Plotting deletion depth alongside division
    outcomes shows a distinction that a success-rate bar alone would hide.

    Each point below is one cell lineage. A circle reaches the 20-generation
    endpoint, a triangle stops without its next division by the cap, and a cross
    ends in a model or numerical error. An error leaves that lineage's biological
    outcome unresolved.
    """,
    )
    return


@app.cell(hide_code=True)
def plot_style(
    Figure,
    Line2D,
    endpoint_labels,
    endpoint_markers,
    headings,
    method_colors,
    method_labels,
    method_order,
    pl,
    plt,
):
    plot_style = {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "text.color": "#29342d",
        "axes.labelcolor": "#3e4c42",
        "xtick.color": "#526157",
        "ytick.color": "#526157",
        "axes.edgecolor": "#bdc8be",
        "grid.color": "#b6c4b8",
        "pdf.fonttype": 42,
        "svg.fonttype": "none",
    }

    def outcome_plot(data: pl.DataFrame, title: str, note: str) -> Figure:
        """Keep identical axes and endpoint encodings across the two studies."""
        with plt.rc_context(plot_style):
            fig, axes = plt.subplots(
                1, 4, figsize=(14.6, 4.6), sharex=True, sharey=True
            )
            for ax, (heading, methods) in zip(axes, headings):
                for method in methods:
                    for row in data.filter(pl.col("method") == method).iter_rows(
                        named=True
                    ):
                        offset = {101: -7, 211: 0, 307: 7}[row["simulation_seed"]]
                        # Nested marks keep identical greedy/randomized trajectories visible.
                        ax.scatter(
                            row["deletions"] + offset,
                            row["divisions"],
                            marker=endpoint_markers[row["endpoint"]],
                            color=method_colors[method],
                            s=62 if method == "greedy_block" else 34,
                            alpha=0.85,
                            edgecolors="white",
                            linewidths=0.4,
                        )
                ax.set_title(heading, weight="bold")
                ax.set_xlabel("Total genes deleted")
                ax.set_xlim(1000, 2400)
                ax.set_xticks([1000, 1500, 2000])
                ax.set_ylim(-0.8, 21.3)
                ax.set_yticks([0, 5, 10, 15, 20])
                ax.grid(axis="y", alpha=0.35)
                ax.spines[["right", "top"]].set_visible(False)
            axes[0].set_ylabel("Completed divisions")
            handles = [
                Line2D(
                    [],
                    [],
                    color="#526157",
                    marker=marker,
                    linestyle="none",
                    label=endpoint_labels[reason],
                )
                for reason, marker in endpoint_markers.items()
            ]
            handles += [
                Line2D(
                    [],
                    [],
                    color=method_colors[m],
                    marker="o",
                    linestyle="none",
                    label=method_labels[m],
                )
                for m in method_order[-2:]
            ]
            fig.legend(
                handles=handles,
                loc="lower center",
                ncol=5,
                frameon=False,
                bbox_to_anchor=(0.5, 0.075),
            )
            fig.suptitle(title, fontsize=16, weight="bold")
            fig.text(0.5, 0.015, note, ha="center", fontsize=8)
            fig.tight_layout(rect=(0, 0.19, 1, 0.94))
            plt.close(fig)
        return fig

    return outcome_plot, plot_style


@app.cell(hide_code=True)
def original_outcomes(original_lineages, outcome_plot):
    original_figure = outcome_plot(
        original_lineages,
        "Original study · successful baselines made smaller additional reductions",
        "Five searches per method; one nominee and three simulation seeds per search. Greedy/randomized share all five original genomes.\nOffsets of ±7 genes reveal cell seeds. Total deletions include the common 1,030-gene starting set; errors are unresolved outcomes.",
    )
    original_figure
    return (original_figure,)


@app.cell(hide_code=True)
def followup_story(chapter):
    chapter(
        "07",
        "What if we push the baselines further?",
        """
    We continued all ten saved baseline searches, allowing up to **2,000 total
    evaluations per search**, including the original 100. Four used that budget;
    six were closed early under a recorded stopping-rule amendment once deeper
    saved candidates were available.

    Before looking at their new whole-cell outcomes, we selected the deepest
    fully evaluated, growth-gate-passing candidate at or below **1,720 total
    deletions**—the floor of the mean across the 15 original agent nominees.
    We kept the shortfall: greedy seed 227 only supplied 1,405 deletions under
    the rule. The other nine nominees have 1,705–1,720.

    This gets the baseline depth much closer to the agent designs, but it is an
    **exploratory follow-up**, with more search evaluations and an amended stopping
    rule. It is not a perfectly depth-matched or equal-budget comparison.
    """,
    )
    return


@app.cell(hide_code=True)
def baseline_depth_shift(
    method_colors,
    method_labels,
    method_order,
    nominees,
    original_nominees,
    pl,
    plot_style,
    plt,
):
    baseline_pairs = (
        original_nominees.filter(pl.col("method").is_in(method_order[-2:]))
        .select(
            "method", "search_seed", pl.col("deletions").alias("original_deletions")
        )
        .join(
            nominees.select("method", "search_seed", "deletions"),
            on=["method", "search_seed"],
            how="inner",
        )
        .sort(["method", "search_seed"])
    )
    if baseline_pairs.height != 10:
        raise ValueError(
            "Every baseline search needs an original and follow-up nominee"
        )
    with plt.rc_context(plot_style):
        depth_shift_figure, _axes = plt.subplots(
            1, 2, figsize=(10.5, 3.8), sharex=True, sharey=True
        )
        for _ax, _method in zip(_axes, method_order[-2:]):
            _rows = baseline_pairs.filter(pl.col("method") == _method)
            for _y, _r in enumerate(_rows.iter_rows(named=True)):
                _ax.plot(
                    [_r["original_deletions"], _r["deletions"]],
                    [_y, _y],
                    color="#c0cbc1",
                    linewidth=2,
                )
                _ax.scatter(
                    _r["original_deletions"],
                    _y,
                    facecolor="white",
                    edgecolor=method_colors[_method],
                    s=40,
                    zorder=3,
                )
                _ax.scatter(
                    _r["deletions"], _y, color=method_colors[_method], s=40, zorder=3
                )
                _ax.text(
                    _r["deletions"] + 15,
                    _y,
                    str(_r["deletions"]),
                    va="center",
                    fontsize=9,
                )
            _ax.set_yticks(range(5), [str(v) for v in _rows["search_seed"]])
            _ax.set_title(method_labels[_method], weight="bold")
            _ax.set_xlim(1000, 1855)
            _ax.set_xticks([1030, 1400, 1720])
            _ax.axvline(1720, color="#849788", linestyle=":", linewidth=1)
            _ax.set_xlabel("Total genes deleted")
            _ax.spines[["right", "top"]].set_visible(False)
        _axes[0].set_ylabel("Search seed")
        depth_shift_figure.suptitle(
            "Saved searches, deeper nominees", weight="bold", fontsize=15
        )
        depth_shift_figure.text(
            0.5,
            0.02,
            "Open circle: original nominee. Filled circle: follow-up nominee. Dotted line: pre-validation selection ceiling.",
            ha="center",
            fontsize=9,
        )
        depth_shift_figure.tight_layout(rect=(0, 0.09, 1, 0.94))
        plt.close(depth_shift_figure)
    depth_shift_figure
    return (depth_shift_figure,)


@app.cell(hide_code=True)
def followup_results(
    Counter,
    chapter,
    controls,
    method_order,
    physical_lineages,
    pl,
):
    _baseline = physical_lineages.filter(pl.col("method").is_in(method_order[-2:]))
    _counts = Counter(_baseline["endpoint"].to_list())
    chapter(
        "08",
        "Passing the first screens was not enough",
        f"""
    None of the deeper baseline nominees reached the three-seed endpoint.
    Across **{_baseline.height} unique baseline lineages**, **{_counts["nondivision_max_duration"]}** stopped without
    their next division by the cell cap and **{_counts["model_exception"]}** ended in model or numerical
    exceptions. All **{controls.height} control lineages** reached 20 generations.

    The plot reuses the **original agent trajectories unchanged**, alongside the
    new baseline outcomes. Ten baseline nominations represent nine unique genomes;
    the shared genotype is not an extra independent experiment.

    This is the clearest current observation: baseline candidates could pass the
    same inexpensive growth gates at deeper deletion counts and still fail to
    sustain division in the whole-cell model. It does not establish the cause of
    each stop, or prove that every agent method is superior at equal depth and cost.
    """,
    )
    return


@app.cell(hide_code=True)
def followup_outcomes(lineages, outcome_plot):
    endpoint_figure = outcome_plot(
        lineages,
        "Deeper follow-up · baseline persistence did not carry over",
        "Original agent trajectories reused; new baseline validation. Nine unique baseline genomes, 27 physical lineages; six controls reached 20.\nNondivision = no next division by 10,800 s; errors remain unresolved. Shared baseline trajectories appear in both colors.",
    )
    endpoint_figure
    return (endpoint_figure,)


@app.cell(hide_code=True)
def growth_story(chapter):
    chapter(
        "09",
        "Look at the trajectory, not just the endpoint",
        """
    A lineage can divide several times and still become unstable later. Division
    times and dry-mass changes help us see how it got to its endpoint.

    These plots include **closed, dividing cells only**. A stopped lineage does not
    gain artificial zeros, and the mass axis is logarithmic so large values remain
    visible. They describe the cycles we observed, not a survival curve.

    Six closed cycles have dry-mass ratios outside the descriptive 1–4 inspection
    range. All belong to lineages that eventually end in model exceptions. That
    points us toward useful diagnostics; it does not show that the mass ratio
    caused the exception. The detailed rows are in the appendix.
    """,
    )
    return


@app.cell(hide_code=True)
def growth_outcomes(
    Line2D,
    headings,
    method_colors,
    method_labels,
    method_order,
    physical_cycles,
    pl,
    plot_style,
    plt,
):
    with plt.rc_context(plot_style):
        growth_figure, _axes = plt.subplots(
            2, 4, figsize=(14.6, 6.8), sharex=True, sharey="row"
        )
        for _column, (_heading, _methods) in enumerate(headings):
            _subset = physical_cycles.filter(pl.col("method").is_in(_methods))
            for _trajectory in _subset.partition_by(
                ["study", "state_id", "simulation_seed"], maintain_order=True
            ):
                _trajectory = _trajectory.sort("generation")
                _color = method_colors[_trajectory["method"][0]]
                _axes[0, _column].plot(
                    _trajectory["generation"],
                    _trajectory["division_time_min"],
                    color=_color,
                    alpha=0.6,
                    linewidth=0.9,
                    marker=".",
                    markersize=3,
                )
                _axes[1, _column].plot(
                    _trajectory["generation"],
                    _trajectory["dry_mass_fold"],
                    color=_color,
                    alpha=0.6,
                    linewidth=0.9,
                    marker=".",
                    markersize=3,
                )
            _axes[0, _column].set_title(_heading, weight="bold")
            _axes[1, _column].set_xlabel("Generation")
            _axes[1, _column].set_yscale("log")
            _axes[1, _column].axhline(2, color="#64748b", linestyle=":", linewidth=0.8)
            for _ax in _axes[:, _column]:
                _ax.set_xlim(0.5, 20.5)
                _ax.set_xticks([1, 5, 10, 15, 20])
                _ax.grid(axis="y", alpha=0.18)
                _ax.spines[["right", "top"]].set_visible(False)
        _axes[0, 0].set_ylabel("Division time (minutes)")
        _axes[1, 0].set_ylabel("Dry mass at division / birth\n(log scale)")
        growth_figure.suptitle(
            "Growth trajectories, with large mass ratios retained",
            fontsize=15,
            weight="bold",
        )
        growth_figure.legend(
            handles=[
                Line2D([], [], color=method_colors[_m], label=method_labels[_m])
                for _m in method_order[-2:]
            ],
            loc="lower right",
            bbox_to_anchor=(0.98, 0.08),
            ncol=2,
            frameon=False,
        )
        growth_figure.text(
            0.5,
            0.025,
            "One line per physical candidate trajectory; the shared baseline genome is drawn once. Only completed cycles are shown.\nDotted reference: twofold dry-mass growth. Controls lack cycle-level metrics in this compact file and are not imputed.",
            ha="center",
            fontsize=8,
        )
        growth_figure.tight_layout(rect=(0, 0.08, 1, 0.95))
        plt.close(growth_figure)
    growth_figure
    return (growth_figure,)


@app.cell(hide_code=True)
def biology_next(chapter):
    chapter(
        "10",
        "What did the successful designs keep?",
        """
    Deletion count is only one coordinate. Two genomes can lose the same number of
    genes and preserve very different capabilities. This is where the biological
    analysis can make the story more useful.

    The next pass should compare shared and method-specific deletion sets, then ask
    which functions are retained or depleted. Separate the inherited 1,030-gene set
    from each search's additions. For GO or pathway enrichment, declare the eligible
    gene background, account for annotation coverage, and correct for multiple tests.

    We should also map essentiality discrepancies and whole-cell model coverage,
    and inspect the early error cases before interpreting them as design failures.
    **These are proposed analyses, not results already present in this notebook.**
    """,
    )
    return


@app.cell(hide_code=True)
def reproducibility(chapter):
    chapter(
        "11",
        "Every plotted point has a route back to the data",
        """
    The useful unit is a complete chain: **search ID → saved graph and decision
    history → frozen nominee → gene-set identity → simulation seed → cell outputs**.
    That lets us distinguish a poor proposal from a broken simulation, and prevents
    an operational retry from silently replacing the original scientific attempt.

    Git contains the frozen methods and compact results. Private S3 holds the full
    scientific data; the catalog records exact object locations, hashes and W&B
    artifact versions. Final archives were checked by full download and member
    hashes before the dedicated disks were removed. This notebook verifies its two
    compact inputs by SHA256 before drawing anything.

    Start with the [results ledger](https://github.com/McClain-Thiel/yggdrisil-minimal-ecoli/blob/29aca0a30f51c4e18e43285b00b89841b9755509/experiments/README.md),
    the [original study methods](https://github.com/McClain-Thiel/yggdrisil-minimal-ecoli/blob/29aca0a30f51c4e18e43285b00b89841b9755509/methods/20261109/README.md),
    or the [deeper follow-up and data catalog](https://github.com/McClain-Thiel/yggdrisil-minimal-ecoli/blob/29aca0a30f51c4e18e43285b00b89841b9755509/methods/20261111/README.md).
    Full S3 and W&B data require the research account; these links contain no credentials.
    """,
    )
    return


@app.cell(hide_code=True)
def discussion(chapter):
    chapter(
        "12",
        "The result is promising. The claim should be specific.",
        """
    We have a traceable way to search genome designs, several substantially reduced
    agent nominees that persist for 20 simulated generations, and a deeper-baseline
    follow-up showing that cheap-screen feasibility is not enough to predict that
    persistence.

    Adaptive literature has the highest observed three-seed completion count:
    **4/5 nominees**, versus **2/5** for each other agent condition. That makes it
    worth investigating. Five searches per method, different realized budgets and
    deletion depths, and unresolved exceptions leave the benefit of retrieval open.

    For the paper, I would focus the next discussion on three questions:

    1. Which retained functions distinguish the persistent designs from the others?
    2. Which early stops are model failures, and which are genuine nondivision under the fixed protocol?
    3. What comparison best separates proposal quality from deletion depth and search cost?

    Twenty generations in one simulated environment do not establish laboratory
    viability or a globally minimal genome. The current contribution is a method
    and an auditable computational comparison, with a clear next set of biological
    questions.
    """,
    )
    return


@app.cell(hide_code=True)
def appendix_heading(chapter):
    chapter(
        "A",
        "Appendix · inspect the evidence",
        """
    The main narrative ends above. Below are the exact nominee summaries, original
    search budgets and costs, numerical inspection flags, controls and source IDs.
    The method-level unit is the search nominee. Shared genotypes count once in
    pooled physical-lineage summaries.

    Tone and layout draw on the earlier [Yggdrisil walkthrough](https://mcclainthiel.com/blog/yggdrisil-minimal-ecoli/).
    Its teaching examples and older experiment settings are not the protocol for
    the November studies shown here.
    """,
    )
    return


@app.cell(hide_code=True)
def method_table(method_labels, method_order, mo, nominees, pl):
    _summary = []
    for _method in method_order:
        _m = nominees.filter(pl.col("method") == _method)
        _summary.append(
            {
                "Method": method_labels[_method],
                "Search nominees": _m.height,
                "All 3 seeds at 20": int(_m["all_three_at20"].sum()),
                "Lineages at 20": int(_m["at20"].sum()),
                "Nondivision": int(_m["nondivision"].sum()),
                "Numerical/model errors": int(_m["errors"].sum()),
                "Min deletions": _m["deletions"].min(),
                "Median deletions": _m["deletions"].median(),
                "Max deletions": _m["deletions"].max(),
            }
        )
    method_table = pl.DataFrame(_summary)
    mo.vstack(
        [
            mo.md(
                "## Descriptive summary\nFive assigned search nominees per method. The greedy and randomized rows each include their shared genotype; do not sum them as independent physical lineages."
            ),
            mo.ui.table(method_table, selection=None),
        ]
    )
    return (method_table,)


@app.cell(hide_code=True)
def completion_counts(
    headings,
    method_colors,
    method_labels,
    nominees,
    pl,
    plot_style,
    plt,
):
    with plt.rc_context(plot_style):
        success_figure, _axes = plt.subplots(
            1,
            4,
            figsize=(12, 3.7),
            sharey=True,
            gridspec_kw={"width_ratios": [1, 1, 1, 1.7]},
        )
        for _ax, (_heading, _methods) in zip(_axes, headings):
            for _x, _method in enumerate(_methods):
                _m = nominees.filter(pl.col("method") == _method)
                _success = int(_m["all_three_at20"].sum())
                _ax.bar(_x, _success, color=method_colors[_method], width=0.55)
                _ax.text(
                    _x, _success + 0.13, f"{_success}/5", ha="center", weight="bold"
                )
            _ax.set_title(_heading, weight="bold")
            _ax.set_xticks(
                range(len(_methods)),
                [method_labels[m] if len(_methods) > 1 else "" for m in _methods],
            )
            _ax.set_xlim(-0.7, len(_methods) - 0.3)
            _ax.set_ylim(0, 5.3)
            _ax.set_yticks(range(6))
            _ax.grid(axis="y", alpha=0.2)
            _ax.spines[["top", "right"]].set_visible(False)
        _axes[0].set_ylabel("Nominees with all 3 seeds at 20")
        success_figure.suptitle(
            "Repeatable endpoint completion within each nominee",
            fontsize=15,
            weight="bold",
        )
        success_figure.text(
            0.5,
            0.015,
            "Descriptive counts, five search nominees per method. Different realized search budgets and deletion depths; no significance claim.\nFailure to meet this endpoint includes unresolved model errors. Greedy/randomized share one genome.",
            ha="center",
            fontsize=8,
        )
        success_figure.tight_layout(rect=(0, 0.13, 1, 0.94))
        plt.close(success_figure)
    success_figure
    return (success_figure,)


@app.cell(hide_code=True)
def budget_table(
    method_labels,
    method_order,
    mo,
    original,
    original_nominees,
    pl,
):
    mo.vstack(
        [
            mo.md(
                "### Original searches: realized budgets and recorded model cost\nThese are reported model costs, not total infrastructure spending. Intermediate growth-gate passes are not whole-cell-validated designs."
            ),
            mo.ui.table(
                pl.DataFrame(
                    [
                        {
                            "Method": method_labels[m],
                            "Completed evaluations": original["methods"][m][
                                "completed_evaluations"
                            ],
                            "Searches reaching 100": original["methods"][m][
                                "searches_reaching_full_evaluation_budget"
                            ],
                            "Growth-gate passes": original["methods"][m][
                                "growth_gate_passing_candidates"
                            ],
                            "Reported model cost (USD)": round(
                                original["methods"][m]["model_spend_usd_reported"], 2
                            ),
                        }
                        for m in method_order
                    ]
                ),
                selection=None,
            ),
            mo.ui.table(
                original_nominees.sort(["method", "search_seed"]), selection=None
            ),
        ]
    )
    return


@app.cell(hide_code=True)
def nominee_filter(method_labels, mo):
    method_filter = mo.ui.dropdown(
        {
            "All methods": "all",
            **{label: method for method, label in method_labels.items()},
        },
        value="All methods",
        label="Inspect nominees",
    )
    method_filter
    return (method_filter,)


@app.cell(hide_code=True)
def nominee_table(method_filter, mo, nominees, pl):
    _selected = (
        nominees
        if method_filter.value == "all"
        else nominees.filter(pl.col("method") == method_filter.value)
    )
    mo.ui.table(
        _selected.select(
            "method",
            "search_seed",
            "deletions",
            "registry_percent",
            "at20",
            "nondivision",
            "errors",
            "shared_genotype",
            "state_id",
            "source_run_id",
        ),
        selection=None,
    )
    return


@app.cell(hide_code=True)
def diagnostics(controls, mo, physical_cycles, pl):
    inspection_flags = physical_cycles.filter(
        (pl.col("dry_mass_fold") > 4) | (pl.col("dry_mass_fold") < 1)
    )
    mo.vstack(
        [
            mo.md(
                f"### Values to inspect: {inspection_flags.height} closed cycles\nThis descriptive flag shows dry-mass ratios outside 1–4; it does **not** change any original endpoint classification or exclude any result."
            ),
            mo.ui.table(
                inspection_flags.select(
                    "method",
                    "search_seed",
                    "simulation_seed",
                    "generation",
                    "division_time_min",
                    "dry_mass_fold",
                    "endpoint",
                ),
                selection=None,
            ),
            mo.md("### Control endpoint check"),
            mo.ui.table(controls, selection=None),
        ]
    )
    return (inspection_flags,)


@app.cell(hide_code=True)
def source_receipt(
    controls,
    mo,
    nominees,
    original_sha256,
    original_source,
    physical_cycles,
    physical_lineages,
    repo,
    source,
    source_sha256,
):
    mo.accordion(
        {
            "Input identities and counting checks": mo.md(f"""
        - Original study: `{original_source.relative_to(repo)}` · SHA256 `{original_sha256}`.
        - Follow-up comparison: `{source.relative_to(repo)}` · SHA256 `{source_sha256}`.
        - Follow-up display: {nominees.height} nominations, {physical_lineages.height} unique candidate lineages,
          {physical_cycles.height} closed candidate cycles, plus {controls.height} controls.
        - Registry denominator: 4,290 gene IDs; inherited deletions: 1,030.
        - Native vEcoli: `b2078bd8e226c5d319bb9ddaa10a1f2f1fcfdbbc`, with the frozen strict numerical policy.
        - Original protocols, failed attempts and published analysis outputs remain unchanged.
        """)
        }
    )
    return


@app.cell(hide_code=True)
def export_explainer(
    controls,
    depth_shift_figure,
    endpoint_figure,
    growth_figure,
    hashlib,
    inspection_flags,
    json,
    matplotlib,
    method_table,
    mo,
    nominees,
    original_figure,
    original_sha256,
    original_source,
    physical_cycles,
    physical_lineages,
    pl,
    repo,
    source,
    source_sha256,
    success_figure,
):
    figure_folder = repo / "experiments/figures/chris-explainer-20261111"
    figure_folder.mkdir(parents=True, exist_ok=True)
    figure_files = []
    for _name, _figure in [
        ("original-replicated-outcomes", original_figure),
        ("baseline-depth-shift", depth_shift_figure),
        ("deletion-depth-outcomes", endpoint_figure),
        ("nominee-endpoint-success", success_figure),
        ("growth-dynamics", growth_figure),
    ]:
        for _suffix in ("png", "pdf"):
            _path = figure_folder / f"{_name}.{_suffix}"
            _metadata = (
                {"CreationDate": None, "ModDate": None} if _suffix == "pdf" else {}
            )
            _figure.savefig(
                _path,
                dpi=105 if _name == "growth-dynamics" else 130,
                facecolor="white",
                metadata=_metadata,
            )
            _content = _path.read_bytes()
            figure_files.append(
                {
                    "path": str(_path.relative_to(repo)),
                    "sha256": hashlib.sha256(_content).hexdigest(),
                    "bytes": len(_content),
                }
            )
    analysis_summary = {
        "schema_version": 1,
        "kind": "descriptive_analysis_no_new_science",
        "source": str(source.relative_to(repo)),
        "source_sha256": source_sha256,
        "original_source": str(original_source.relative_to(repo)),
        "original_source_sha256": original_sha256,
        "presentation_inspiration": "https://mcclainthiel.com/blog/yggdrisil-minimal-ecoli/",
        "notebook": "scripts/analyze_depth_matched.py",
        "registry_denominator": 4290,
        "inherited_deletions": 1030,
        "nominees": nominees.height,
        "physical_candidate_lineages": physical_lineages.height,
        "closed_candidate_cycles": physical_cycles.height,
        "control_lineages": controls.height,
        "method_summary": method_table.to_dicts(),
        "mass_ratio_inspection_flags": inspection_flags.height,
        "versions": {
            "marimo": mo.__version__,
            "matplotlib": matplotlib.__version__,
            "polars": pl.__version__,
        },
        "figures": figure_files,
        "interpretation": "Exploratory, unequal realized budgets and deletion depths; model exceptions unresolved; shared baseline genotype counted once in pooled physical summaries; not laboratory viability.",
    }
    analysis_path = repo / "experiments/comparisons/chris-explainer-20261111.json"
    analysis_path.write_text(
        json.dumps(analysis_summary, indent=2, sort_keys=True, allow_nan=False) + "\n"
    )
    mo.md(
        f"Saved **{len(figure_files)} figure files** (PNG and PDF) and a compact provenance summary. Figures: `{figure_folder.relative_to(repo)}`."
    )
    return


if __name__ == "__main__":
    app.run()
