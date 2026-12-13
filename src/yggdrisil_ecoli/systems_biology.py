"""Post hoc functional analysis of frozen MG1655 deletion genotypes.

GO uses the supplied UniProt annotations without ontology ancestor expansion.
The background is the annotated registry, not the paper's E. coli pangenome.
BioGRID negative genetic interactions are evidence of risk, not synthetic lethals.
"""

from __future__ import annotations

import csv
import math
import re
from collections import Counter, defaultdict
from itertools import combinations
from pathlib import Path
from typing import Any

import pandas as pd

from yggdrisil_ecoli.data.errors import DataValidationError
from yggdrisil_ecoli.state import GenomeState, genome_state_key


def checked_deletions(row: dict[str, Any]) -> frozenset[str]:
    values = row["deleted_gene_ids"]
    if not isinstance(values, list) or any(not isinstance(x, str) for x in values):
        raise DataValidationError("deleted_gene_ids must be a list of canonical IDs")
    deleted = frozenset(str(value) for value in values)
    if len(deleted) != len(values):
        raise DataValidationError("Duplicate gene IDs in frozen genotype")
    if genome_state_key(GenomeState(deleted)) != row["state_id"]:
        raise DataValidationError(f"Genotype identity mismatch: {row['state_id']}")
    return deleted


def freeze_cohort(
    comparison: dict[str, Any],
    nominations: list[dict[str, Any]],
    root: dict[str, Any],
    expected_count: int = 25,
) -> dict[str, Any]:
    """Join by run AND genotype identity; never reselect based on outcomes."""
    root_deleted = checked_deletions(root)
    candidates: dict[tuple[str, str], frozenset[str]] = {}
    for document in nominations:
        document = document.get("data", document)
        if document.get("finalist_selection_frozen") is not True:
            raise DataValidationError("Nomination document is not frozen")
        for candidate in document["nominations"]:
            deleted = checked_deletions(candidate)
            if candidate["genes_deleted"] != len(deleted):
                raise DataValidationError("Nomination deletion count mismatch")
            for run_id in candidate["source_run_ids"]:
                key = run_id, candidate["state_id"]
                if key in candidates and candidates[key] != deleted:
                    raise DataValidationError(f"Conflicting nomination: {key}")
                candidates[key] = deleted
    rows = comparison["comparison_rows"]
    if len(rows) != expected_count:
        raise DataValidationError(
            f"Expected {expected_count} finalists, got {len(rows)}"
        )
    if len({r["source_run_id"] for r in rows}) != len(rows):
        raise DataValidationError("Duplicate source run in comparison")
    genotypes = {}
    for row in rows:
        key = row["source_run_id"], row["state_id"]
        if key not in candidates:
            raise DataValidationError(f"No exact frozen nomination for {key}")
        deleted = candidates[key]
        if row["deletions"] != len(deleted) or not root_deleted <= deleted:
            raise DataValidationError(f"Deletion count or common-root mismatch: {key}")
        genotypes[row["state_id"]] = sorted(deleted)
        outcomes = row["outcomes"]
        if sorted(o["simulation_seed"] for o in outcomes) != [101, 211, 307]:
            raise DataValidationError(f"Incomplete or duplicate lineage seeds: {key}")
        success = all(
            o["generations_completed"] == 20
            and o["terminal_reason"] == "reached_max_generations"
            for o in outcomes
        )
        if success != row["all_three_reached20"]:
            raise DataValidationError(f"Whole-cell endpoint disagreement: {key}")
    return {
        "schema_version": 1,
        "comparison_experiment_id": comparison["experiment_id"],
        "finalists": rows,
        "genotypes": genotypes,
        "root": root,
        "finalist_count": len(rows),
        "unique_genotype_count": len(genotypes),
        "method_counts": dict(Counter(row["method"] for row in rows)),
    }


def gene_aliases(genes: pd.DataFrame) -> dict[str, set[str]]:
    aliases: dict[str, set[str]] = defaultdict(set)
    for gene, row in genes.iterrows():
        for value in (gene, row["symbol"], row["ncbi_gene_id"]):
            if pd.notna(value) and str(value).strip():
                aliases[str(value)].add(str(gene))
    return dict(aliases)


def resolve_gene(values: list[str], aliases: dict[str, set[str]]) -> str | None:
    """Reject ambiguous mappings rather than choosing one alias arbitrarily."""
    tokens = {t for value in values for t in re.split(r"[\s;|/]+", value) if t != "-"}
    canonical = {t for t in tokens if re.fullmatch(r"b\d{4}", t)}
    # A canonical locus outside this registry must not fall back to a symbol.
    chosen = canonical if canonical else tokens
    mapped = set().union(*(aliases.get(t, set()) for t in chosen))
    if len(mapped) > 1:
        raise DataValidationError(
            f"Ambiguous gene mapping: {sorted(tokens)} -> {sorted(mapped)}"
        )
    return next(iter(mapped)) if mapped else None


GO_COLUMNS = {
    "Gene Ontology (biological process)": "BP",
    "Gene Ontology (molecular function)": "MF",
    "Gene Ontology (cellular component)": "CC",
}


def read_uniprot_go(
    path: Path, genes: pd.DataFrame
) -> tuple[dict[str, dict[str, Any]], dict[str, Any]]:
    """Read an MG1655 UniProt export (reference proteome UP000000625).

    UniProt assigns its reviewed K-12/MG1655 reference to taxonomy 83333,
    while strain-specific entries can use 511145. Both map to registry loci.
    """
    aliases = gene_aliases(genes)
    terms: dict[str, dict[str, Any]] = {}
    counts: Counter[str] = Counter()
    unmapped: set[str] = set()
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        required = {
            "Entry",
            "Organism (ID)",
            "Gene Names",
            "Gene Names (ordered locus)",
            *GO_COLUMNS,
        }
        if not required <= set(reader.fieldnames or []):
            raise DataValidationError(
                f"UniProt TSV missing columns: {sorted(required - set(reader.fieldnames or []))}"
            )
        for row in reader:
            counts["rows"] += 1
            if row["Organism (ID)"] not in {"511145", "83333"}:
                raise DataValidationError(
                    "GO export must contain only K-12/MG1655 taxonomy 83333 or 511145"
                )
            counts[f"taxon_{row['Organism (ID)']}_rows"] += 1
            gene = resolve_gene(
                [row["Gene Names (ordered locus)"], row["Gene Names"]], aliases
            )
            if gene is None:
                unmapped.add(row["Entry"])
                counts["unmapped_rows"] += 1
                continue
            counts["mapped_rows"] += 1
            for column, aspect in GO_COLUMNS.items():
                for annotation in filter(None, row[column].split("; ")):
                    match = re.fullmatch(r"(.+) \[(GO:\d{7})\]", annotation.strip())
                    if not match:
                        raise DataValidationError(
                            f"Malformed GO annotation: {annotation!r}"
                        )
                    name, term_id = match.groups()
                    term = terms.setdefault(
                        term_id, {"name": name, "aspect": aspect, "genes": set()}
                    )
                    if (term["name"], term["aspect"]) != (name, aspect):
                        raise DataValidationError(
                            f"Conflicting GO term labels: {term_id}"
                        )
                    term["genes"].add(gene)
    if not terms:
        raise DataValidationError("No GO terms mapped to the gene registry")
    return terms, {
        **counts,
        "unmapped_accessions": sorted(unmapped),
        "annotated_genes": len(set().union(*(t["genes"] for t in terms.values()))),
    }


def read_biogrid(
    path: Path,
    genes: pd.DataFrame,
    taxon_ids: set[str],
) -> tuple[set[tuple[str, str]], dict[str, Any]]:
    """Deduplicate unordered Negative Genetic pairs, excluding self interactions."""
    aliases = gene_aliases(genes)
    counts: Counter[str] = Counter()
    pairs: set[tuple[str, str]] = set()
    unmapped: set[str] = set()
    with path.open(newline="") as stream:
        reader = csv.DictReader(stream, delimiter="\t")
        required = {"Experimental System", "Experimental System Type"}
        required |= {
            f"{field} Interactor {side}"
            for side in "AB"
            for field in (
                "Organism ID",
                "Systematic Name",
                "Official Symbol",
                "Synonyms",
                "Entrez Gene",
            )
        }
        if not required <= set(reader.fieldnames or []):
            raise DataValidationError(
                f"BioGRID TAB3 missing columns: {sorted(required - set(reader.fieldnames or []))}"
            )
        for row in reader:
            counts["rows"] += 1
            if any(
                row[f"Organism ID Interactor {side}"] not in taxon_ids for side in "AB"
            ):
                counts["excluded_taxon_rows"] += 1
                continue
            if (
                row["Experimental System"] != "Negative Genetic"
                or row["Experimental System Type"].lower() != "genetic"
            ):
                counts["other_evidence_rows"] += 1
                continue
            counts["negative_genetic_rows"] += 1
            mapped = []
            for side in "AB":
                values = [
                    row[f"{field} Interactor {side}"]
                    for field in (
                        "Systematic Name",
                        "Official Symbol",
                        "Synonyms",
                        "Entrez Gene",
                    )
                ]
                gene = resolve_gene(values, aliases)
                if gene is None:
                    unmapped.add("|".join(values))
                mapped.append(gene)
            left, right = mapped
            if left is None or right is None:
                counts["unmapped_rows"] += 1
            elif left == right:
                counts["self_interaction_rows"] += 1
            else:
                pairs.add((min(left, right), max(left, right)))
                counts["mapped_pair_rows"] += 1
    if not pairs:
        raise DataValidationError(
            "No eligible BioGRID Negative Genetic pairs mapped; check taxa, evidence and gene identifiers"
        )
    return pairs, {
        **counts,
        "unique_pairs": len(pairs),
        "unmapped_identifiers": sorted(unmapped),
        "allowed_taxon_ids": sorted(taxon_ids),
    }


def benjamini_hochberg(p_values: list[float]) -> list[float]:
    if any(not math.isfinite(p) or not 0 <= p <= 1 for p in p_values):
        raise DataValidationError("P-values must be finite and in [0, 1]")
    order = sorted(range(len(p_values)), key=p_values.__getitem__)
    corrected = [1.0] * len(order)
    running = 1.0
    for rank in range(len(order), 0, -1):
        index = order[rank - 1]
        running = min(running, p_values[index] * len(order) / rank)
        corrected[index] = running
    return corrected


def go_enrichment(
    deleted: frozenset[str],
    terms: dict[str, dict[str, Any]],
    eligible_genes: set[str],
    min_term_size: int = 5,
) -> list[dict[str, Any]]:
    """Upper-tail deletion enrichment; BH includes every eligible term, even k=0."""
    from scipy.stats import hypergeom

    annotated = (
        set().union(*(term["genes"] for term in terms.values())) & eligible_genes
    )
    sample = deleted & annotated
    rows = []
    for term_id, term in sorted(terms.items()):
        members = term["genes"] & annotated
        if len(members) < min_term_size:
            continue
        overlap = sample & members
        expected = len(sample) * len(members) / len(annotated)
        rows.append(
            {
                "go_id": term_id,
                "name": term["name"],
                "aspect": term["aspect"],
                "background_genes": len(annotated),
                "background_term_genes": len(members),
                "deleted_annotated_genes": len(sample),
                "observed_deleted": len(overlap),
                "expected_deleted": expected,
                "enrichment_ratio": len(overlap) / expected if expected else None,
                "p_value": float(
                    hypergeom.sf(
                        len(overlap) - 1, len(annotated), len(members), len(sample)
                    )
                )
                if sample
                else 1.0,
                "deleted_gene_ids": sorted(overlap),
            }
        )
    for row, q_value in zip(
        rows, benjamini_hochberg([r["p_value"] for r in rows]), strict=True
    ):
        row["q_value"] = q_value
    return rows


def pair_metrics(
    deleted: frozenset[str],
    root: frozenset[str],
    pairs: set[tuple[str, str]],
) -> dict[str, Any]:
    lost = sorted(pair for pair in pairs if set(pair) <= deleted)
    inherited = [pair for pair in lost if set(pair) <= root]
    return {
        "negative_pairs_codeleted": len(lost),
        "negative_pairs_codeleted_in_root": len(inherited),
        "negative_pairs_newly_codeleted": len(lost) - len(inherited),
        "negative_pair_gene_coverage": len(
            deleted & {g for pair in pairs for g in pair}
        ),
        "codeleted_pairs": lost,
    }


def pairwise_distances(
    genotypes: dict[str, frozenset[str]],
    universe: set[str],
    root: frozenset[str],
) -> list[dict[str, Any]]:
    rows = []
    for (left_id, left), (right_id, right) in combinations(
        sorted(genotypes.items()), 2
    ):
        row: dict[str, Any] = {
            "state_id_a": left_id,
            "state_id_b": right_id,
            "symmetric_difference_genes": len(left ^ right),
        }
        for name, a, b in (
            ("retained", universe - left, universe - right),
            ("deleted", left, right),
            ("additional_deleted", left - root, right - root),
        ):
            row[f"{name}_jaccard_distance"] = len(a ^ b) / len(a | b) if a | b else 0.0
        rows.append(row)
    return rows
