import argparse
import csv
from copy import deepcopy
from types import SimpleNamespace

import pandas as pd
import pytest
from scipy.stats import hypergeom

from scripts import analyze_finalist_systems_biology as runner
from yggdrisil_ecoli.data.errors import DataValidationError
from yggdrisil_ecoli.state import GenomeState, genome_state_key
from yggdrisil_ecoli.systems_biology import (
    GO_COLUMNS,
    benjamini_hochberg,
    freeze_cohort,
    gene_aliases,
    go_enrichment,
    pair_metrics,
    pairwise_distances,
    read_biogrid,
    read_uniprot_go,
    resolve_gene,
)


def state(deleted):
    return {
        "state_id": genome_state_key(GenomeState(frozenset(deleted))),
        "deleted_gene_ids": deleted,
    }


def cohort_inputs():
    candidate = state(["b0001", "b0002"])
    root = state(["b0001"])
    outcomes = [
        {
            "simulation_seed": seed,
            "generations_completed": 20,
            "terminal_reason": "reached_max_generations",
        }
        for seed in (101, 211, 307)
    ]
    rows = [
        {
            "source_run_id": run,
            "state_id": candidate["state_id"],
            "deletions": 2,
            "method": method,
            "outcomes": outcomes,
            "all_three_reached20": True,
        }
        for run, method in (("run-a", "greedy"), ("run-b", "random"))
    ]
    nominations = [
        {
            "finalist_selection_frozen": True,
            "nominations": [
                {**candidate, "genes_deleted": 2, "source_run_ids": ["run-a", "run-b"]}
            ],
        }
    ]
    return {"experiment_id": "test", "comparison_rows": rows}, nominations, root


def test_freeze_preserves_run_labels_and_deduplicates_genotypes():
    cohort = freeze_cohort(*cohort_inputs(), expected_count=2)
    assert cohort["finalist_count"] == 2
    assert cohort["unique_genotype_count"] == 1
    assert len(cohort["genotypes"]) == 1
    assert [r["source_run_id"] for r in cohort["finalists"]] == ["run-a", "run-b"]


@pytest.mark.parametrize(
    "change",
    [
        "state",
        "count",
        "root",
        "run",
        "seed",
        "endpoint",
        "duplicate_gene",
        "not_frozen",
    ],
)
def test_freeze_rejects_mismatched_provenance(change):
    comparison, nominations, root = deepcopy(cohort_inputs())
    if change == "state":
        nominations[0]["nominations"][0]["state_id"] = "wrong"
    elif change == "count":
        comparison["comparison_rows"][0]["deletions"] = 3
    elif change == "root":
        root = state(["b0003"])
    elif change == "run":
        comparison["comparison_rows"][0]["source_run_id"] = "missing"
    elif change == "seed":
        comparison["comparison_rows"][0]["outcomes"][0]["simulation_seed"] = 211
    elif change == "endpoint":
        comparison["comparison_rows"][0]["outcomes"][0]["terminal_reason"] = (
            "model_exception"
        )
    elif change == "duplicate_gene":
        nominations[0]["nominations"][0]["deleted_gene_ids"].append("b0001")
    else:
        nominations[0]["finalist_selection_frozen"] = False
    with pytest.raises(DataValidationError):
        freeze_cohort(comparison, nominations, root, expected_count=2)


def test_aliases_do_not_guess_ambiguous_or_unknown_canonical_ids():
    genes = pd.DataFrame(
        {"symbol": ["shared", "shared"], "ncbi_gene_id": ["101", "102"]},
        index=["b0001", "b0002"],
    )
    aliases = gene_aliases(genes)
    with pytest.raises(DataValidationError, match="Ambiguous"):
        resolve_gene(["shared"], aliases)
    assert resolve_gene(["b0001", "shared"], aliases) == "b0001"
    assert resolve_gene(["b9999", "101"], aliases) is None
    assert resolve_gene(["102"], aliases) == "b0002"


def write_tsv(path, fields, rows):
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fields, delimiter="\t")
        writer.writeheader()
        writer.writerows(rows)
    return path


def test_uniprot_parses_native_columns_and_unions_duplicate_annotations(
    tmp_path, genes
):
    gene = genes.index[0]
    fields = [
        "Entry",
        "Organism (ID)",
        "Gene Names",
        "Gene Names (ordered locus)",
        *GO_COLUMNS,
    ]
    row = dict.fromkeys(fields, "")
    row.update(
        {
            "Entry": "P001",
            "Organism (ID)": "511145",
            "Gene Names (ordered locus)": gene,
            next(iter(GO_COLUMNS)): "test process [GO:0000001]",
        }
    )
    path = write_tsv(
        tmp_path / "go.tsv",
        fields,
        [row, row, {**row, "Entry": "unmapped", "Gene Names (ordered locus)": "b9999"}],
    )
    terms, coverage = read_uniprot_go(path, genes)
    assert terms["GO:0000001"]["genes"] == {gene}
    assert coverage["annotated_genes"] == 1
    assert coverage["unmapped_rows"] == 1
    write_tsv(path, fields, [{**row, "Organism (ID)": "9606"}])
    with pytest.raises(DataValidationError, match="taxonomy"):
        read_uniprot_go(path, genes)


def test_biogrid_filters_evidence_taxa_self_pairs_and_deduplicates(tmp_path, genes):
    a, b = genes.index[:2]
    row = {
        "#BioGRID Interaction ID": "1",
        "Experimental System": "Negative Genetic",
        "Experimental System Type": "genetic",
    }
    for side, gene in zip("AB", (a, b), strict=True):
        row.update(
            {
                f"{key} Interactor {side}": value
                for key, value in {
                    "Organism ID": "511145",
                    "Systematic Name": gene,
                    "Official Symbol": "-",
                    "Synonyms": "-",
                    "Entrez Gene": "-",
                }.items()
            }
        )
    rows = [
        row,
        {**row, "Systematic Name Interactor A": b, "Systematic Name Interactor B": a},
        {**row, "Experimental System": "Synthetic Lethality"},
        {**row, "Organism ID Interactor A": "9606"},
        {**row, "Systematic Name Interactor B": a},
        {**row, "Systematic Name Interactor B": "b9999"},
    ]
    path = write_tsv(tmp_path / "pairs.tab3.txt", list(row), rows)
    pairs, coverage = read_biogrid(path, genes, {"511145"})
    assert pairs == {tuple(sorted((a, b)))}
    assert coverage["negative_genetic_rows"] == 4
    assert coverage["unmapped_rows"] == 1
    assert coverage["self_interaction_rows"] == 1
    assert coverage["other_evidence_rows"] == 1
    assert coverage["excluded_taxon_rows"] == 1


def test_go_enrichment_uses_annotated_background_and_all_tested_terms():
    terms = {
        "GO:0000001": {"name": "first", "aspect": "BP", "genes": {"b0001", "b0002"}},
        "GO:0000002": {"name": "second", "aspect": "MF", "genes": {"b0003", "b0004"}},
        "GO:0000003": {"name": "third", "aspect": "CC", "genes": {"b0001", "b0003"}},
    }
    universe = {f"b{i:04}" for i in range(1, 101)}
    rows = go_enrichment(frozenset({"b0001", "b0002", "b0099"}), terms, universe, 1)
    assert rows[0]["background_genes"] == 4
    assert rows[0]["deleted_annotated_genes"] == 2
    assert rows[0]["p_value"] == pytest.approx(hypergeom.sf(1, 4, 2, 2))
    assert rows[0]["q_value"] == pytest.approx(0.5)
    assert rows[1]["observed_deleted"] == 0
    assert rows[1]["p_value"] == 1
    incremental = go_enrichment(frozenset({"b0002"}), terms, universe - {"b0001"}, 1)
    assert incremental[0]["background_genes"] == 3
    assert incremental[0]["background_term_genes"] == 1
    empty = go_enrichment(frozenset(), terms, universe, 1)
    assert all(r["p_value"] == 1 and r["enrichment_ratio"] is None for r in empty)


def test_bh_known_values_and_invalid_input():
    assert benjamini_hochberg([0.01, 0.04, 0.03, 0.002]) == pytest.approx(
        [0.02, 0.04, 0.04, 0.008]
    )
    with pytest.raises(DataValidationError):
        benjamini_hochberg([float("nan")])


def test_new_interactions_include_root_to_new_cross_pairs():
    root = frozenset({"b0001", "b0002"})
    pairs = {("b0001", "b0002"), ("b0001", "b0003"), ("b0003", "b0004")}
    result = pair_metrics(root | {"b0003"}, root, pairs)
    assert result["negative_pairs_codeleted"] == 2
    assert result["negative_pairs_newly_codeleted"] == 1


def test_jaccard_distinguishes_retained_deleted_and_additional_sets():
    genotypes = {"a": frozenset({"b0001", "b0002"}), "b": frozenset({"b0001", "b0003"})}
    rows = pairwise_distances(
        genotypes, {"b0001", "b0002", "b0003", "b0004", "b0005"}, frozenset({"b0001"})
    )
    assert rows[0]["retained_jaccard_distance"] == 0.5
    assert rows[0]["deleted_jaccard_distance"] == pytest.approx(2 / 3)
    assert rows[0]["additional_deleted_jaccard_distance"] == 1


def test_mac_run_is_rejected_before_inputs_or_tracking(monkeypatch):
    monkeypatch.setattr(runner.platform, "system", lambda: "Darwin")
    with pytest.raises(RuntimeError, match="remote Linux"):
        runner.run(argparse.Namespace())


@pytest.mark.parametrize("status,growth", [("optimal", 0.2), ("infeasible", None)])
def test_genotype_metrics_keep_infeasibility_distinct_from_zero_growth(
    genes, status, growth
):
    genes = genes.assign(iml1515_gene_id=list(genes.index))
    a, b = genes.index[:2]
    deleted, root = frozenset({a, b}), frozenset({a})
    model = SimpleNamespace(
        reactions=[SimpleNamespace(gene_reaction_rule="a and b", functional=False)],
        optimize=lambda: SimpleNamespace(status=status, objective_value=growth),
    )
    fba = SimpleNamespace(model_for=lambda _: model)
    modules = SimpleNamespace(
        wt_complete_module_ids=("M00001",),
        score_deleted=lambda d: ("M00001",) if b in d else (),
    )
    terms = {
        "GO:0000001": {"name": "process", "aspect": "BP", "genes": set(genes.index)}
    }
    result = runner.analyse_genotype(
        "test", deleted, root, genes, terms, {(a, b)}, fba, modules, 0.8, 1
    )
    metrics = result["metrics"]
    assert metrics["fba_growth_h_inverse"] == growth
    assert metrics["fba_growth_fraction_wt"] == (0.25 if status == "optimal" else None)
    assert metrics["fba_supports_growth"] == (status == "optimal")
    assert metrics["kegg_modules_newly_broken"] == 1
    assert metrics["negative_pairs_newly_codeleted"] == 1
    model.optimize = lambda: SimpleNamespace(status="time_limit", objective_value=None)
    with pytest.raises(RuntimeError, match="did not establish feasibility"):
        runner.analyse_genotype(
            "test", deleted, root, genes, terms, {(a, b)}, fba, modules, 0.8, 1
        )


def test_ledger_updates_same_run_and_rejects_reused_id(tmp_path):
    import json

    path = tmp_path / "experiments.json"
    path.write_text(json.dumps({"experiments": [{"id": "existing"}]}))
    row = {"id": "new", "output_root": "/run/new", "status": "running"}
    runner.record_experiment(path, row)
    runner.record_experiment(path, {**row, "status": "completed"})
    assert json.loads(path.read_text())["experiments"] == [
        {"id": "existing"},
        {**row, "status": "completed"},
    ]
    with pytest.raises(ValueError, match="another output directory"):
        runner.record_experiment(path, {**row, "output_root": "/run/other"})
