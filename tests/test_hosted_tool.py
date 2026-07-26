import json

import pytest

from coordinator.hosted_tool import run_currency_benchmark


@pytest.mark.asyncio
async def test_hosted_tool_returns_structured_verified_result() -> None:
    payload = json.loads(
        await run_currency_benchmark("100", "usd", ["cad", "eur"], "verified")
    )

    assert payload["mode"] == "verified"
    assert len(payload["results"]) == 2
    assert payload["results"][0]["agreed"] is True


@pytest.mark.asyncio
async def test_hosted_tool_returns_structured_validation_error() -> None:
    payload = json.loads(await run_currency_benchmark("-1", "USD", ["CAD"]))

    assert payload["error"] == "invalid_request"
