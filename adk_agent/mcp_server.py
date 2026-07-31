"""FastMCP exchange-rate server colocated with the benchmark agent container.

Copied from xbill9/currency-agent@aeef3c4 mcp-server/server.py (IPv4 pin
dropped; it was a local-sandbox workaround). Serves live Frankfurter rates
over streamable HTTP so the ADK agent's MCP tool works identically on Cloud
Run and locally.
"""

import asyncio
import logging
import os

import httpx
from fastmcp import FastMCP

from currency_conversion import convert_rate_payload

logger = logging.getLogger(__name__)
logging.basicConfig(format="[%(levelname)s]: %(message)s", level=logging.INFO)

mcp = FastMCP("Currency MCP Server 💵")


@mcp.tool()
def convert_currency(
    amount: str,
    currency_from: str = "USD",
    currency_to: str = "EUR",
    currency_date: str = "latest",
):
    """Convert money using deterministic Decimal arithmetic.

    Args:
        amount: Positive decimal amount represented as a string.
        currency_from: The currency to convert from (e.g., "USD").
        currency_to: The currency to convert to (e.g., "EUR").
        currency_date: The date for the exchange rate or "latest". Defaults to "latest".

    Returns:
        A dictionary containing the exchange rate data, or an error message if the request fails.
    """
    source = currency_from.strip().upper()
    target = currency_to.strip().upper()
    try:
        logger.info("convert_currency called for %s to %s", source, target)
        response = httpx.get(
            f"https://api.frankfurter.dev/v1/{currency_date}",
            params={"from": source, "to": target},
            timeout=15,
        )
        response.raise_for_status()

        data = response.json()
        return convert_rate_payload(amount, source, target, data)
    except httpx.HTTPError as e:
        logger.error("API request failed: %s", e)
        return {"error": f"API request failed: {e}"}
    except ValueError as exc:
        logger.error("Invalid conversion input or API response: %s", exc)
        return {"error": str(exc)}


if __name__ == "__main__":
    logger.info(f"🚀 MCP server started on port {os.getenv('MCP_PORT', 8081)}")
    asyncio.run(
        mcp.run_async(
            transport="http",
            host="127.0.0.1",
            port=int(os.getenv("MCP_PORT", 8081)),
        )
    )
