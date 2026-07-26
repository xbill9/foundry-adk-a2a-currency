from datetime import datetime
from decimal import Decimal
from enum import StrEnum

from pydantic import BaseModel, Field, field_validator


class BenchmarkMode(StrEnum):
    MCP_ONLY = "mcp_only"
    A2A_ONLY = "a2a_only"
    VERIFIED = "verified"


class ConversionRequest(BaseModel):
    amount: Decimal = Field(gt=0)
    source_currency: str
    target_currencies: list[str] = Field(min_length=1)

    @field_validator("source_currency")
    @classmethod
    def normalize_source(cls, value: str) -> str:
        return _iso_code(value)

    @field_validator("target_currencies")
    @classmethod
    def normalize_targets(cls, values: list[str]) -> list[str]:
        normalized = [_iso_code(value) for value in values]
        if len(normalized) != len(set(normalized)):
            raise ValueError("target currencies must be unique")
        return normalized


class ConversionQuote(BaseModel):
    source: str
    source_currency: str
    target_currency: str
    amount: Decimal
    rate: Decimal = Field(gt=0)
    converted_amount: Decimal
    observed_at: datetime
    latency_ms: float = Field(ge=0)


class VerificationResult(BaseModel):
    mode: BenchmarkMode
    primary: ConversionQuote
    verifier: ConversionQuote | None = None
    relative_difference: Decimal | None = None
    agreed: bool | None = None
    warnings: list[str] = Field(default_factory=list)


def _iso_code(value: str) -> str:
    result = value.strip().upper()
    if len(result) != 3 or not result.isalpha():
        raise ValueError(f"invalid ISO 4217-style currency code: {value!r}")
    return result

