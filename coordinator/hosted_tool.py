"""Deterministic function tool exposed to the hosted coordinator."""

import json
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
    """Run a currency benchmark mode using deterministic local fixture rates.

    Args:
        amount: Positive decimal monetary amount, passed as a string.
        source_currency: Three-letter source currency code.
        target_currencies: One or more three-letter target currency codes.
        mode: mcp_only, a2a_only, or verified.

    Returns:
        A structured JSON benchmark result. Fixture values are not live quotes.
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

    provider = StaticRateProvider()
    coordinator = CurrencyCoordinator(
        DeterministicCurrencyAdapter(provider, source="hosted-local-mcp"),
        DeterministicCurrencyAdapter(provider, source="hosted-local-a2a"),
    )
    result = await coordinator.run(request, benchmark_mode)
    return result.model_dump_json()
