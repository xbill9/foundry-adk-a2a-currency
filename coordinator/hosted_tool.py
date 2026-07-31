"""Function tool exposed to the hosted coordinator.

Defaults to deterministic fixture adapters so it runs without credentials.
Set ``CURRENCY_A2A_ENDPOINT`` (and optionally ``CURRENCY_RATE_PROVIDER=frankfurter``
with ``CURRENCY_RATE_TRANSPORT=mcp-stdio``) to exercise the live protocol stack.
"""

import json
import os
from decimal import Decimal, InvalidOperation

from pydantic import ValidationError

from coordinator.local_adapters import DeterministicCurrencyAdapter
from coordinator.models import BenchmarkMode, ConversionRequest
from coordinator.providers import StaticRateProvider
from coordinator.service import CurrencyCoordinator


async def run_currency_benchmark(
    amount: str,
    source_currency: str,
    target_currencies: list[str],
    mode: str = "verified",
) -> str:
    """Run one currency interoperability benchmark mode.

    Args:
        amount: Positive decimal monetary amount, passed as a string.
        source_currency: Three-letter source currency code.
        target_currencies: One or more three-letter target currency codes.
        mode: mcp_only, a2a_only, or verified.

    Returns:
        A structured JSON result whose source fields identify live versus
        deterministic-fixture adapters. Treat only sources containing
        "deterministic-fixture" or "hosted-local" as non-live.
    """
    try:
        request = ConversionRequest(
            amount=Decimal(amount),
            source_currency=source_currency,
            target_currencies=target_currencies,
        )
        benchmark_mode = BenchmarkMode(mode)
    except (InvalidOperation, ValidationError, ValueError) as exc:
        return json.dumps({"error": "invalid_request", "detail": str(exc)})

    allow_fixtures = os.getenv("CURRENCY_ALLOW_LOCAL_FIXTURES", "").lower() in {
        "1",
        "true",
        "yes",
    }
    a2a_endpoint = os.getenv("CURRENCY_A2A_ENDPOINT", "").strip()
    if not a2a_endpoint and not allow_fixtures:
        return json.dumps(
            {
                "error": "configuration",
                "detail": "CURRENCY_A2A_ENDPOINT is required; local fixture fallback is disabled",
            }
        )

    provider = StaticRateProvider()
    if os.getenv("CURRENCY_RATE_TRANSPORT") == "mcp-stdio":
        from coordinator.mcp_stdio import McpStdioExchangeRateTool

        rate_tool = McpStdioExchangeRateTool()
    else:
        rate_tool = DeterministicCurrencyAdapter(provider, source="hosted-local-mcp")
    if a2a_endpoint:
        from coordinator.a2a_remote import A2ARemoteCurrencyAgent

        remote_agent = A2ARemoteCurrencyAgent(a2a_endpoint, source="hosted-adk-a2a")
    else:
        remote_agent = DeterministicCurrencyAdapter(provider, source="hosted-local-a2a")
    coordinator = CurrencyCoordinator(
        rate_tool,
        remote_agent,
        timeout_seconds=float(os.getenv("CURRENCY_TIMEOUT_SECONDS", "120")),
    )
    result = await coordinator.run(request, benchmark_mode)
    return result.model_dump_json()
