from collections.abc import Mapping
from datetime import UTC, datetime
from decimal import Decimal
from typing import Protocol


class RateProvider(Protocol):
    async def get_rate(self, source_currency: str, target_currency: str) -> tuple[Decimal, datetime]:
        """Return target units per source unit and its observation time."""


class StaticRateProvider:
    """Deterministic cross-rate provider for local development and tests.

    Values are currency units per USD. They are fixtures, not live financial data.
    """

    DEFAULT_UNITS_PER_USD: Mapping[str, Decimal] = {
        "USD": Decimal(1),
        "CAD": Decimal("1.35"),
        "EUR": Decimal("0.92"),
        "GBP": Decimal("0.79"),
        "JPY": Decimal(150),
        "AUD": Decimal("1.52"),
        "CHF": Decimal("0.88"),
        "NZD": Decimal("1.64"),
    }

    def __init__(
        self,
        units_per_usd: Mapping[str, Decimal] | None = None,
        *,
        observed_at: datetime | None = None,
    ) -> None:
        self._rates = dict(units_per_usd or self.DEFAULT_UNITS_PER_USD)
        self._observed_at = observed_at or datetime.now(UTC)

    async def get_rate(self, source_currency: str, target_currency: str) -> tuple[Decimal, datetime]:
        try:
            source = self._rates[source_currency]
            target = self._rates[target_currency]
        except KeyError as exc:
            raise ValueError(f"unsupported currency: {exc.args[0]}") from exc
        return target / source, self._observed_at
