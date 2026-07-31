"""Framework-independent currency conversion used by the Google MCP adapter."""

from decimal import Decimal, InvalidOperation
from typing import Any


def convert_rate_payload(
    amount: str,
    currency_from: str,
    currency_to: str,
    payload: dict[str, Any],
) -> dict[str, str]:
    source = currency_from.strip().upper()
    target = currency_to.strip().upper()
    try:
        decimal_amount = Decimal(amount)
        if not decimal_amount.is_finite() or decimal_amount <= 0:
            raise ValueError("amount must be a positive finite decimal string")
        if any(len(code) != 3 or not code.isalpha() for code in (source, target)):
            raise ValueError("currencies must be three-letter ISO-style codes")
        rate = Decimal(str(payload["rates"][target]))
        if not rate.is_finite() or rate <= 0:
            raise ValueError("rate must be a positive finite decimal")
        observed_at = str(payload["date"])
    except (InvalidOperation, KeyError, TypeError) as exc:
        raise ValueError("invalid rate response or decimal input") from exc

    return {
        "source_currency": source,
        "target_currency": target,
        "amount": str(decimal_amount),
        "rate": str(rate),
        "converted_amount": str(decimal_amount * rate),
        "observed_at": observed_at,
        "source": "frankfurter-live",
    }
