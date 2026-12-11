#!/usr/bin/env python3
"""Plot observed growth-gate attainment, explicitly showing unresolved early stops."""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from scripts.select_depth_strata import THRESHOLDS

COLORS = {
    "no_retrieval": "#416c91",
    "frozen_dossier": "#956388",
    "adaptive_literature": "#36805c",
    "greedy_block": "#b48731",
    "randomized_block": "#b85442",
}


def plot(
    original: Path,
    extension: Path,
    output: Path,
    *,
    original_label: str = "Original study · 5 searches per method",
) -> None:
    if output.exists():
        raise FileExistsError("Refusing to overwrite a figure")
    studies = [json.loads(p.read_bytes()) for p in (original, extension)]
    fig, axes = plt.subplots(5, 2, figsize=(10, 12), sharey=True, layout="constrained")
    for column, study in enumerate(studies):
        methods = [m for m in COLORS if any(r["method"] == m for r in study["runs"])]
        maximum = max(r["candidate_budget"] for r in study["runs"])
        budgets = list(range(1, maximum + 1))
        for index, threshold in enumerate(THRESHOLDS):
            ax = axes[index, column]
            for method in methods:
                cohort = [r for r in study["runs"] if r["method"] == method]
                first = [
                    next(
                        (
                            p["attempted_candidates"]
                            for p in r["progress"]
                            if p["best_feasible_deletions"] >= threshold
                        ),
                        None,
                    )
                    for r in cohort
                ]
                lower, upper = [], []
                for budget in budgets:
                    reached = sum(n is not None and n <= budget for n in first)
                    unresolved = sum(
                        (n is None or n > budget)
                        and r["completed_evaluations"] < budget
                        for n, r in zip(first, cohort, strict=True)
                    )
                    lower.append(100 * reached / len(cohort))
                    upper.append(100 * (reached + unresolved) / len(cohort))
                ax.step(
                    budgets,
                    lower,
                    where="post",
                    color=COLORS[method],
                    label=method.replace("_", " "),
                    linewidth=1.6,
                )
                ax.fill_between(
                    budgets, lower, upper, step="post", color=COLORS[method], alpha=0.06
                )
            ax.set(xlim=(0, maximum), ylim=(-3, 103), yticks=[0, 50, 100])
            ax.grid(axis="y", color="#e7e7e7", linewidth=0.6)
            ax.spines[["top", "right"]].set_visible(False)
            if column == 0:
                ax.set_ylabel(f"≥ {threshold:,} knockouts\nAssigned searches (%)")
            if index == 4:
                ax.set_xlabel("Attempted unique candidates (root excluded)")
        axes[0, column].set_title(
            original_label
            if column == 0
            else "Baseline continuation · same 5 searches",
            fontsize=11,
            pad=16,
        )
    handles, labels = axes[0, 0].get_legend_handles_labels()
    fig.legend(handles, labels, loc="outside lower center", ncol=3, frameon=False)
    fig.suptitle(
        "Growth-gate attainment versus search budget\nShading: unresolved attainment after early stops, not a confidence interval",
        fontsize=13,
    )
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=160, facecolor="white")
    plt.close(fig)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", type=Path, required=True)
    parser.add_argument("--extension", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument(
        "--original-label", default="Original study · 5 searches per method"
    )
    args = parser.parse_args()
    plot(
        args.original,
        args.extension,
        args.output,
        original_label=args.original_label,
    )


if __name__ == "__main__":
    main()
