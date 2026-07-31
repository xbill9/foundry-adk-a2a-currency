from decimal import Decimal

import pytest

from adk_agent.currency_conversion import convert_rate_payload


def test_adk_tool_performs_decimal_conversion() -> None:
    result = convert_rate_payload(
        "10.25", "usd", "cad", {"date": "2026-07-30", "rates": {"CAD": 1.35}}
    )

    assert Decimal(result["rate"]) == Decimal("1.35")
    assert Decimal(result["converted_amount"]) == Decimal("13.8375")
    assert result["source"] == "frankfurter-live"


def test_adk_tool_rejects_non_finite_amount() -> None:
    with pytest.raises(ValueError, match="positive finite"):
        convert_rate_payload(
            "NaN", "USD", "CAD", {"date": "2026-07-30", "rates": {"CAD": 1.35}}
        )
