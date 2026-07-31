# Google ADK agent

Runnable benchmark agent derived from `xbill9/currency-agent@aeef3c4`, with the
A2UI extension removed. See `agent.py` for why: `a2ui-agent-sdk` (through 0.4.0)
pins `a2a-sdk<0.4`, which serves the A2A v0.3.0 wire methods (`message/send`),
while the Microsoft Agent Framework A2A client requires `a2a-sdk>=1.0`, which
calls the v1.0 methods (`SendMessage`). The two cannot interoperate; upgrading
to `google-adk==2.5.0` (the first release allowing `a2a-sdk<2`) and dropping
A2UI lets this agent serve A2A v1.0.

## Recorded interoperability findings

- `MethodNotFoundError` is the observable symptom of the v0.3.0/v1.0 skew:
  a2a-sdk 1.x clients call `SendMessage`; 0.3.x servers only route
  `message/send`. There is no version negotiation from the agent card.
- The v1.0 agent card moved `url`/`protocolVersion` into `supportedInterfaces`.
- ADK auto-advertises MCP tools (`convert_currency`) as A2A skills on the card.
- `convert_currency` performs multiplication with `Decimal`; Gemini only copies
  its structured result and is never responsible for monetary arithmetic.
- With A2UI removed, replies arrive as plain text parts, which
  `coordinator/a2a_remote.py` parses as one JSON object per target currency.

## Run

The agent needs `GOOGLE_API_KEY` (or `GEMINI_API_KEY`) in the environment or a
`.env` file, and a running MCP exchange-rate server (default
`http://127.0.0.1:8081/mcp`; override with `MCP_SERVER_URL`). The
included FastMCP server provides live Frankfurter rates and deterministic
conversion:

```bash
cd adk_agent && uv sync
MCP_PORT=8081 uv run python mcp_server.py &
MCP_SERVER_URL=http://127.0.0.1:8081/mcp uv run uvicorn agent:a2a_app --host 127.0.0.1 --port 10001
```

Verify with:

```bash
curl http://127.0.0.1:10001/health
curl http://127.0.0.1:10001/.well-known/agent-card.json
currency-benchmark 100 USD EUR --mode a2a_only --a2a-endpoint http://127.0.0.1:10001
```
