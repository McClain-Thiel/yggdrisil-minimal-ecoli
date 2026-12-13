"""Amazon Bedrock Converse model adapter with exact token-based cost tracking."""

from __future__ import annotations

import asyncio
import json
import os
import time
from collections.abc import Mapping
from contextvars import ContextVar
from decimal import Decimal
from pathlib import Path
from typing import Any, Literal

from google.adk.models.lite_llm import LiteLlm, LiteLLMClient

BedrockServiceTier = Literal["default", "flex", "priority"]

# Standard-tier Bedrock token pricing in USD per 1,000,000 tokens.
# Flex tier is 0.5x Standard; Priority tier is 1.75x Standard.
_STANDARD_RATES_PER_MILLION: dict[str, dict[str, Decimal]] = {
    "global.moonshotai.kimi-k3.1": {
        "input": Decimal("4.00"),
        "output": Decimal("20.00"),
        "cache_read": Decimal("0.20"),
        "cache_write": Decimal("5.00"),
    },
    "us.moonshotai.kimi-k3.1": {
        "input": Decimal("4.40"),
        "output": Decimal("22.00"),
        "cache_read": Decimal("0.22"),
        "cache_write": Decimal("5.50"),
    },
    "global.moonshotai.kimi-k3": {
        "input": Decimal("3.00"),
        "output": Decimal("15.00"),
        "cache_read": Decimal("0.36"),
        "cache_write": Decimal("3.75"),
    },
    "us.moonshotai.kimi-k3": {
        "input": Decimal("3.30"),
        "output": Decimal("16.50"),
        "cache_read": Decimal("0.40"),
        "cache_write": Decimal("4.125"),
    },
    "moonshotai.kimi-k2.5": {
        "input": Decimal("0.60"),
        "output": Decimal("3.00"),
        "cache_read": Decimal("0.06"),
        "cache_write": Decimal("0.75"),
    },
}

_TIER_MULTIPLIER: dict[str, Decimal] = {
    "default": Decimal("1"),
    "flex": Decimal("0.5"),
    "priority": Decimal("1.75"),
}

_TRANSIENT_MARKERS = (
    "throttlingexception",
    "toomanyrequestsexception",
    "serviceunavailableexception",
    "modeltimeoutexception",
    "internalserverexception",
    "ratelimiterror",
    "serviceunavailableerror",
    "apiconnectionerror",
    "timeout",
    "timed out",
    "429",
    "503",
    "502",
    "504",
    "connection reset",
    "temporarily unavailable",
)

_bedrock_billed_cost: ContextVar[Decimal | None] = ContextVar(
    "yggdrisil_ecoli_bedrock_billed_cost", default=None
)

_PATCHED_CONVERSE_REASONING = False


def ensure_bedrock_kimi_reasoning_patch() -> None:
    """Ensure LiteLLM forwards reasoning_effort to additionalModelRequestFields for Moonshot/Kimi.

    LiteLLM 1.106.4 passes reasoning_effort straight through for gpt-oss/deepseek
    on Bedrock Converse, but falls through to Anthropic's `thinking` schema for
    Moonshot/Kimi (which Bedrock Kimi K3.1 ignores). Passing reasoning_effort
    directly cuts Kimi K3.1 reasoning tokens ~4x and prevents MAX_TOKENS=8000
    truncations.
    """
    global _PATCHED_CONVERSE_REASONING
    if _PATCHED_CONVERSE_REASONING:
        return
    from litellm.llms.bedrock.chat.converse_transformation import AmazonConverseConfig

    orig = AmazonConverseConfig._handle_reasoning_effort_parameter

    def _patched(
        self: Any, model: str, reasoning_effort: str, optional_params: dict[str, Any]
    ) -> None:
        if "kimi" in model.lower() or "moonshot" in model.lower():
            optional_params["reasoning_effort"] = reasoning_effort
            return
        orig(self, model, reasoning_effort, optional_params)

    AmazonConverseConfig._handle_reasoning_effort_parameter = _patched  # type: ignore[method-assign]
    _PATCHED_CONVERSE_REASONING = True


def _int_field(mapping: Mapping[str, Any], *keys: str) -> int:
    for key in keys:
        value = mapping.get(key)
        if value is not None:
            return int(value)
    return 0


def compute_bedrock_cost_usd(
    model_id: str,
    usage: Mapping[str, Any],
    *,
    service_tier: str | None = None,
    litellm_response_cost: Any = None,
) -> Decimal:
    """Compute exact USD cost for one Bedrock invocation from token usage."""
    tier = service_tier or "default"
    multiplier = _TIER_MULTIPLIER.get(tier)
    if multiplier is None:
        raise ValueError(f"Unsupported Bedrock service tier: {tier!r}")

    rates = _STANDARD_RATES_PER_MILLION.get(model_id)
    if rates is None:
        if litellm_response_cost is not None:
            return Decimal(str(litellm_response_cost))
        raise ValueError(
            f"No Bedrock pricing rate configured for {model_id!r} and LiteLLM omitted response_cost"
        )

    prompt_tokens = _int_field(usage, "prompt_tokens", "input_tokens", "inputTokens")
    completion_tokens = _int_field(
        usage, "completion_tokens", "output_tokens", "outputTokens"
    )
    cache_read = _int_field(usage, "cache_read_input_tokens", "cacheReadInputTokens")
    cache_write = _int_field(
        usage, "cache_creation_input_tokens", "cacheWriteInputTokens"
    )
    if cache_read == 0 or cache_write == 0:
        details = usage.get("prompt_tokens_details")
        if isinstance(details, Mapping):
            if cache_read == 0:
                cache_read = _int_field(details, "cached_tokens")
            if cache_write == 0:
                cache_write = _int_field(
                    details, "cache_write_tokens", "cache_creation_tokens"
                )

    # LiteLLM's Bedrock Converse adapter reports prompt_tokens inclusive of
    # cached/cache-write tokens or separately depending on version; clamp to >=0.
    non_cached_input = max(0, prompt_tokens - cache_read - cache_write)
    million = Decimal("1000000")
    cost = (
        (
            Decimal(non_cached_input) * rates["input"]
            + Decimal(completion_tokens) * rates["output"]
            + Decimal(cache_read) * rates["cache_read"]
            + Decimal(cache_write) * rates["cache_write"]
        )
        * multiplier
        / million
    )
    return cost


def _is_transient_bedrock_error(exc: Exception) -> bool:
    text = f"{type(exc).__name__}: {exc}".lower()
    return any(marker in text for marker in _TRANSIENT_MARKERS)


def _record_usage_event(event: dict[str, Any]) -> None:
    log_path = os.environ.get("YGGDRISIL_BEDROCK_USAGE_LOG")
    if not log_path:
        return
    path = Path(log_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(event, sort_keys=True) + "\n"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()


def read_bedrock_usage(log_path: Path) -> dict[str, Any]:
    """Aggregate cumulative token counts and USD spend from a job's Bedrock ledger."""
    total_cost = Decimal("0")
    input_tokens = 0
    output_tokens = 0
    cache_read_tokens = 0
    cache_write_tokens = 0
    requests = 0
    if log_path.exists():
        for raw in log_path.read_text(encoding="utf-8").splitlines():
            raw = raw.strip()
            if not raw:
                continue
            item = json.loads(raw)
            total_cost += Decimal(str(item["cost_usd"]))
            input_tokens += int(item.get("input_tokens", 0))
            output_tokens += int(item.get("output_tokens", 0))
            cache_read_tokens += int(item.get("cache_read_tokens", 0))
            cache_write_tokens += int(item.get("cache_write_tokens", 0))
            requests += 1
    return {
        "provider": "bedrock",
        "usage": float(total_cost),
        "usage_usd_exact": str(total_cost),
        "requests": requests,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "cache_read_tokens": cache_read_tokens,
        "cache_write_tokens": cache_write_tokens,
    }


class _BedrockCostClient(LiteLLMClient):
    def __init__(self, *, model_id: str, service_tier: str | None = None) -> None:
        ensure_bedrock_kimi_reasoning_patch()
        super().__init__()
        self._model_id = model_id
        self._service_tier = service_tier

    async def acompletion(
        self, model: Any, messages: Any, tools: Any = None, **kwargs: Any
    ) -> Any:
        retries = max(0, int(os.environ.get("YGGDRISIL_RATE_LIMIT_RETRIES", "4")))
        last_exc: Exception | None = None
        response: Any = None
        for attempt in range(retries + 1):
            try:
                response = await super().acompletion(
                    model=model, messages=messages, tools=tools, **kwargs
                )
                break
            except Exception as exc:
                last_exc = exc
                if attempt >= retries or not _is_transient_bedrock_error(exc):
                    raise
                delay = min(60.0, 2.0 * (2**attempt))
                await asyncio.sleep(delay)
        if response is None:
            assert last_exc is not None
            raise last_exc

        usage_obj = (
            response.get("usage")
            if hasattr(response, "get")
            else getattr(response, "usage", None)
        )
        usage_map: dict[str, Any] = {}
        if isinstance(usage_obj, Mapping):
            usage_map = dict(usage_obj)
        elif usage_obj is not None and hasattr(usage_obj, "model_dump"):
            usage_map = usage_obj.model_dump()
        elif usage_obj is not None:
            usage_map = dict(getattr(usage_obj, "__dict__", {}))

        hidden = getattr(response, "_hidden_params", None) or {}
        litellm_cost = (
            hidden.get("response_cost") if isinstance(hidden, Mapping) else None
        )
        cost = compute_bedrock_cost_usd(
            self._model_id,
            usage_map,
            service_tier=self._service_tier,
            litellm_response_cost=litellm_cost,
        )
        _bedrock_billed_cost.set(cost)

        _record_usage_event(
            {
                "time_unix": time.time(),
                "model": self._model_id,
                "service_tier": self._service_tier or "default",
                "input_tokens": _int_field(
                    usage_map, "prompt_tokens", "input_tokens", "inputTokens"
                ),
                "output_tokens": _int_field(
                    usage_map, "completion_tokens", "output_tokens", "outputTokens"
                ),
                "cache_read_tokens": _int_field(
                    usage_map, "cache_read_input_tokens", "cacheReadInputTokens"
                ),
                "cache_write_tokens": _int_field(
                    usage_map, "cache_creation_input_tokens", "cacheWriteInputTokens"
                ),
                "cost_usd": str(cost),
                "litellm_response_cost": str(litellm_cost)
                if litellm_cost is not None
                else None,
            }
        )
        return response


class BedrockBilledModel(LiteLlm):
    """ADK LiteLlm wrapper for Amazon Bedrock Converse with cost_usd metadata."""

    def __init__(
        self,
        model_id: str,
        *,
        service_tier: str | None = None,
        **settings: Any,
    ) -> None:
        effective_tier = service_tier or settings.get("service_tier")
        if effective_tier is not None:
            settings["service_tier"] = effective_tier
        client = _BedrockCostClient(model_id=model_id, service_tier=effective_tier)
        super().__init__(
            model=f"bedrock/converse/{model_id}",
            llm_client=client,
            **settings,
        )

    @property
    def capabilities(self) -> Any:
        # Match yggdrisil._BilledModel: use ADK's result tool for domain-validation feedback.
        return super().capabilities.model_copy(
            update={"output_schema_and_tools": False}
        )

    async def generate_content_async(
        self, llm_request: Any, stream: bool = False
    ) -> Any:
        _bedrock_billed_cost.set(None)
        async for response in super().generate_content_async(llm_request, stream):
            cost = _bedrock_billed_cost.get()
            response.custom_metadata = {
                **(response.custom_metadata or {}),
                "cost_usd": str(cost) if cost is not None else None,
            }
            yield response
