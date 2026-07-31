"""Enable incoming A2A v1.0 on the deployed Foundry master."""

import json
import os
import sys

import httpx
from azure.identity import DefaultAzureCredential

SCOPE = "https://ai.azure.com/.default"
API_VERSION = "v1"
AGENT_NAME = "currency-master-agent"
AGENT_CARD = {
    "description": "Master currency agent using live MCP rates and Decimal arithmetic.",
    "version": "1.0",
    "skills": [
        {
            "id": "currency-conversion",
            "name": "Currency conversion",
            "description": "Converts an amount to ISO 4217 target currencies.",
        }
    ],
}


def a2a_base_url(project_endpoint: str, agent_name: str = AGENT_NAME) -> str:
    return f"{project_endpoint.rstrip('/')}/agents/{agent_name}/endpoint/protocols/a2a"


def patch_body() -> dict:
    return {
        "agent_card": AGENT_CARD,
        "agent_endpoint": {"protocol_configuration": {"responses": {}, "a2a": {}}},
    }


def main() -> int:
    endpoint = os.getenv("FOUNDRY_PROJECT_ENDPOINT")
    agent_name = os.getenv("FOUNDRY_AGENT_NAME", AGENT_NAME)
    if not endpoint:
        print("Set FOUNDRY_PROJECT_ENDPOINT.", file=sys.stderr)
        return 2
    token = DefaultAzureCredential().get_token(SCOPE).token
    headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
    url = f"{endpoint.rstrip('/')}/agents/{agent_name}?api-version={API_VERSION}"
    response = httpx.patch(url, headers=headers, json=patch_body(), timeout=60)
    response.raise_for_status()
    base_url = a2a_base_url(endpoint, agent_name)
    card = httpx.get(f"{base_url}/agentCard/v1.0", headers=headers, timeout=60)
    card.raise_for_status()
    print(json.dumps(card.json(), indent=2))
    print(f"\nFOUNDRY_MASTER_A2A_ENDPOINT={base_url}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
