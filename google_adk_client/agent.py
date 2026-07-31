"""Google ADK client/proxy for the remote Azure Foundry master agent."""

import os

import httpx
from google.adk.agents.remote_a2a_agent import RemoteA2aAgent

from .entra_auth import EntraAuth

CARD_PATH = "agentCard/v1.0"


def agent_card_url(base_url: str) -> str:
    return f"{base_url.rstrip('/')}/{CARD_PATH}"


def build_root_agent() -> RemoteA2aAgent:
    base_url = os.environ["FOUNDRY_MASTER_A2A_ENDPOINT"]
    client = httpx.AsyncClient(auth=EntraAuth(), timeout=httpx.Timeout(120))
    return RemoteA2aAgent(
        name="foundry_currency_master",
        description="Authenticated ADK proxy to the Azure Foundry currency master.",
        agent_card=agent_card_url(base_url),
        httpx_client=client,
        timeout=120,
        full_history_when_stateless=False,
    )


root_agent = build_root_agent()
