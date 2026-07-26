from datetime import UTC, datetime
from decimal import Decimal

import pytest

from coordinator.compare import compare_quotes
from coordinator.models import ConversionQuote, ConversionRequest


def quote(source: str, converted: str) -> ConversionQuote:
    return ConversionQuote(
        source=source,
        source_currency="CAD",
        target_currency="USD",
        amount=Decimal("4500"),
        rate=Decimal(converted) / Decimal("4500"),
        converted_amount=Decimal(converted),
        observed_at=datetime.now(UTC),
        latency_ms=10,
    )


def test_request_normalizes_currency_codes() -> None:
    request = ConversionRequest(
        amount=Decimal("4500"),
        source_currency="cad",
        target_currencies=["usd", " eur "],
    )
    assert request.source_currency == "CAD"
    assert request.target_currencies == ["USD", "EUR"]


def test_close_quotes_agree() -> None:
    result = compare_quotes(quote("mcp", "3300.00"), quote("a2a", "3301.00"))
    assert result.agreed is True
    assert result.warnings == []


def test_material_difference_is_flagged() -> None:
    result = compare_quotes(quote("mcp", "3300.00"), quote("a2a", "3200.00"))
    assert result.agreed is False
    assert result.warnings


def test_mismatched_conversions_are_rejected() -> None:
    other = quote("a2a", "3300.00").model_copy(update={"target_currency": "EUR"})
    with pytest.raises(ValueError, match="same conversion"):
        compare_quotes(quote("mcp", "3300.00"), other)

