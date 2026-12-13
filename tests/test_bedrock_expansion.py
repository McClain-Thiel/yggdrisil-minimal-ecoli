import json
from decimal import Decimal
from pathlib import Path

import pytest

from scripts.plan_bedrock_expansion import (
    DEFAULT_MODEL,
    EXPANSION_SEEDS,
    STUDY_KIND,
    prepare,
    validate_approval,
    verify_bundle,
)
from scripts.run_search_replication import transient_transport_error
from yggdrisil_ecoli.agent_policy import AgentSearchConfig
from yggdrisil_ecoli.bedrock import compute_bedrock_cost_usd, read_bedrock_usage


def test_bedrock_cost_calculation_matches_rate_card():
    usage = {"prompt_tokens": 173, "completion_tokens": 96}
    standard = compute_bedrock_cost_usd(
        "global.moonshotai.kimi-k3.1", usage, service_tier="default"
    )
    flex = compute_bedrock_cost_usd(
        "global.moonshotai.kimi-k3.1", usage, service_tier="flex"
    )
    priority = compute_bedrock_cost_usd(
        "global.moonshotai.kimi-k3.1", usage, service_tier="priority"
    )
    assert standard == Decimal("0.002612")
    assert flex == Decimal("0.001306")
    assert priority == Decimal("0.004571")


def test_bedrock_cost_handles_cache_tokens_and_fallback():
    usage = {
        "prompt_tokens": 1000,
        "completion_tokens": 500,
        "cache_read_input_tokens": 600,
        "cache_creation_input_tokens": 100,
    }
    cost = compute_bedrock_cost_usd(
        "global.moonshotai.kimi-k3.1", usage, service_tier="flex"
    )
    # non_cached=300 * 4 + 500 * 20 + 600 * 0.2 + 100 * 5 = 1200 + 10000 + 120 + 500 = 11820
    # * 0.5 / 1e6 = 0.00591
    assert cost == Decimal("0.00591")

    fallback = compute_bedrock_cost_usd(
        "unknown.model", usage, litellm_response_cost=0.0123
    )
    assert fallback == Decimal("0.0123")


def test_bedrock_agent_search_config_settings_and_metadata(genes):
    config = AgentSearchConfig(
        model=DEFAULT_MODEL,
        mode="tool-rich",
        orchestration="manager",
        aws_region="us-east-1",
        bedrock_service_tier="flex",
        reasoning_effort="low",
        send_model_seed=False,
        temperature=None,
        seed=701,
    )
    assert config.is_bedrock
    assert config.bedrock_model_id == "global.moonshotai.kimi-k3.1"
    settings = config.settings
    assert settings["aws_region_name"] == "us-east-1"
    assert settings["service_tier"] == "flex"
    assert settings["reasoning_effort"] == "low"
    assert "extra_body" not in settings
    assert "seed" not in settings
    built = config.build_model(max_tokens=256)
    assert built.model == "bedrock/converse/global.moonshotai.kimi-k3.1"
    meta = config.metadata(genes)
    assert meta["provider"] == "bedrock"


def test_read_bedrock_usage_aggregates_jsonl(tmp_path: Path):
    log = tmp_path / "bedrock-usage.jsonl"
    log.write_text(
        json.dumps(
            {
                "input_tokens": 100,
                "output_tokens": 50,
                "cache_read_tokens": 10,
                "cache_write_tokens": 0,
                "cost_usd": "0.00125",
            }
        )
        + "\n"
        + json.dumps(
            {
                "input_tokens": 200,
                "output_tokens": 75,
                "cache_read_tokens": 20,
                "cache_write_tokens": 5,
                "cost_usd": "0.00250",
            }
        )
        + "\n",
        encoding="utf-8",
    )
    summary = read_bedrock_usage(log)
    assert summary["provider"] == "bedrock"
    assert summary["requests"] == 2
    assert summary["input_tokens"] == 300
    assert summary["output_tokens"] == 125
    assert summary["cache_read_tokens"] == 30
    assert summary["cache_write_tokens"] == 5
    assert Decimal(summary["usage_usd_exact"]) == Decimal("0.00375")


def test_plan_bedrock_expansion_prepares_and_verifies_15_jobs(tmp_path: Path):
    repo_root = Path.cwd()
    ref = repo_root / "methods/20261109/protocol.json"
    dossier = repo_root / "runs/phase2-depth-withheld-20261116-v2/inputs/dossier.json"
    start = (
        repo_root
        / "runs/phase2-depth-withheld-20261116-v2/inputs/starting-genotype.json"
    )
    if not (ref.exists() and dossier.exists() and start.exists()):
        pytest.skip("Local reference bundle fixtures not present in remote checkout")
    bundle = tmp_path / "bundle"
    manifest = prepare(
        reference_protocol=ref,
        dossier_path=dossier,
        starting_genotype_path=start,
        experiment_id="search-expansion-bedrock-20261201",
        repo_root=repo_root,
        output=bundle,
    )
    assert manifest["study_kind"] == STUDY_KIND
    assert manifest["agent_runs"] == 15
    spec, jobs = verify_bundle(bundle)
    assert len(jobs) == 15
    assert spec["tracking"]["entity"] == "mcclain"
    assert spec["tracking"]["project"] == "yggdrisil"
    assert spec["search_seeds"] == list(EXPANSION_SEEDS)
    assert all(j["agent_config"]["model"] == DEFAULT_MODEL for j in jobs)
    assert all(j["agent_config"]["send_model_seed"] is False for j in jobs)
    assert all(j["agent_config"]["bedrock_service_tier"] == "flex" for j in jobs)

    validate_approval(
        spec,
        jobs,
        {
            "per_agent_model_cap_usd": 30.0,
            "maximum_model_spend_usd": 450.0,
            "total_cap_usd": 500.0,
            "model_calls_allowed": True,
        },
    )
    with pytest.raises(ValueError):
        validate_approval(
            spec,
            jobs,
            {
                "per_agent_model_cap_usd": 30.0,
                "maximum_model_spend_usd": 450.0,
                "total_cap_usd": 500.0,
                "model_calls_allowed": False,
            },
        )


def test_bedrock_throttling_is_classified_as_transient():
    assert transient_transport_error(
        {"type": "ClientError", "message": "ThrottlingException: Too many requests"}
    )
    assert not transient_transport_error(
        {"type": "ValueError", "message": "Invalid deletion bundle"}
    )
