import json

import pytest

from coordinator.hosted_tool import run_currency_benchmark


def test_hosted_tool_description_does_not_label_all_results_as_fixtures() -> None:
    description = run_currency_benchmark.__doc__ or ""

    assert "using deterministic local fixture rates" not in description
    assert "source fields identify live versus" in description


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
