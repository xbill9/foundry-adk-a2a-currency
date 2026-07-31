"""Microsoft Entra authentication adapter for outbound A2A requests."""

import time
from collections.abc import AsyncGenerator

import httpx
from azure.core.credentials import AccessToken
from azure.identity.aio import DefaultAzureCredential

SCOPE = "https://ai.azure.com/.default"


class EntraAuth(httpx.Auth):
    """Attach a cached, automatically refreshed Entra token to every A2A request."""

    requires_request_body = True

    def __init__(self, credential=None, scope: str = SCOPE) -> None:
        self._credential = credential or DefaultAzureCredential()
        self._scope = scope
        self._token: AccessToken | None = None

    async def async_auth_flow(
        self, request: httpx.Request
    ) -> AsyncGenerator[httpx.Request, httpx.Response]:
        if self._token is None or self._token.expires_on - 300 <= time.time():
            self._token = await self._credential.get_token(self._scope)
        request.headers["Authorization"] = f"Bearer {self._token.token}"
        request.headers["A2A-Version"] = "1.0"
        yield request
