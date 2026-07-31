import asyncio
from unittest.mock import Mock

import httpx
from azure.core.credentials import AccessToken

from google_adk_client.entra_auth import EntraAuth
from infra.enable_foundry_master_a2a import a2a_base_url, patch_body


def test_foundry_a2a_base_url_uses_master_agent():
    assert a2a_base_url("https://example/api/projects/demo/") == (
        "https://example/api/projects/demo/agents/currency-master-agent/endpoint/protocols/a2a"
    )


def test_patch_retains_responses_when_enabling_a2a():
    protocols = patch_body()["agent_endpoint"]["protocol_configuration"]
    assert set(protocols) == {"responses", "a2a"}


def test_adk_client_card_url_and_auth_headers(monkeypatch):
    credential = Mock()

    async def get_token(scope):
        assert scope == "https://ai.azure.com/.default"
        return AccessToken("test-token", 4_000_000_000)

    credential.get_token = get_token
    auth = EntraAuth(credential)
    request = httpx.Request("GET", "https://example/a2a/agentCard/v1.0")

    async def apply_auth():
        flow = auth.async_auth_flow(request)
        return await anext(flow)

    authenticated = asyncio.run(apply_auth())
    assert authenticated.headers["Authorization"] == "Bearer test-token"
    assert authenticated.headers["A2A-Version"] == "1.0"
