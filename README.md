# Foundry + ADK Cross-Cloud Currency Agent

A buildable interoperability lab in which a Microsoft Agent Framework coordinator,
hosted by Microsoft Foundry, verifies currency conversions by combining:

- a live exchange-rate tool exposed through MCP;
- a remote Google ADK currency agent exposed through A2A v1.0; and
- deterministic comparison and evaluation code.

The goal is not another currency chatbot. The goal is to measure what A2A adds to
a normal tool-calling workflow: accuracy, latency, cost, failure recovery, and
cross-framework portability.

## Target architecture

```text
CLI / test runner
       |
Microsoft Foundry hosted agent
Microsoft Agent Framework (Python)
       |
       +-- MCP --> exchange-rate server
       |
       +-- A2A v1.0 --> Google ADK currency agent
       |
       +-- OpenTelemetry traces + evaluation results
```

## Research questions

1. Can a Foundry-hosted Agent Framework agent discover and invoke a Google ADK
   agent through an A2A agent card without framework-specific glue?
2. What latency and token overhead does remote-agent verification add?
3. Does MCP plus independent A2A verification improve numeric correctness or
   failure recovery enough to justify that overhead?
4. Which failures are protocol, authentication, framework, model, or application
   failures?

## MVP

The first publishable version has only:

- one Python Microsoft Agent Framework coordinator;
- one existing Google ADK currency agent;
- one MCP exchange-rate server;
- one Foundry-hosted deployment;
- Microsoft Entra authentication via `DefaultAzureCredential`;
- A2A agent-card discovery;
- structured conversion results;
- OpenTelemetry traces; and
- 30–50 repeatable evaluation cases.

Azure AI Search, Cosmos DB, Teams, Copilot Studio, and a custom web frontend are
explicitly out of scope for the MVP.

## Repository map

```text
coordinator/       Framework-independent domain types and coordinator adapters
adk_agent/         Integration notes/placeholders for the existing ADK agent
mcp_server/        Exchange-rate MCP server adapter
evaluations/       Cases, runner, scorers, and generated results
infra/             Foundry/azd deployment assets
docs/              Architecture, implementation plan, and article guidance
tests/             Fast deterministic tests
```

## Start here

1. Read [docs/IMPLEMENTATION_PLAN.md](docs/IMPLEMENTATION_PLAN.md).
2. Copy `.env.example` to `.env` and fill in non-secret endpoint/configuration
   values. Never commit `.env`.
3. Create a Python environment and install development dependencies:

   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```

4. Run the local deterministic tests:

   ```bash
   pytest
   ```

5. Replace the adapter placeholders only after confirming the current preview
   SDK examples in Microsoft Learn.

## Three benchmark modes

| Mode | Implementation | Purpose |
|---|---|---|
| `mcp_only` | Foundry coordinator calls the rate tool | Baseline |
| `a2a_only` | Foundry coordinator delegates to ADK | Measure remote-agent behavior |
| `verified` | MCP result checked by ADK over A2A | Accuracy/overhead tradeoff |

## Definition of done

- A fresh user can reproduce the local tests from the README.
- A deployed coordinator calls both MCP and A2A endpoints.
- Every result records rate timestamp, source, amount, currencies, latency, and
  agreement status.
- At least 30 evaluation cases run in all three modes.
- Results include median/p95 latency, numeric accuracy, completion rate, tool
  selection accuracy, recovery rate, token use, and estimated cost.
- The article reports preview limitations and failed experiments as well as wins.

## Current platform references

- [Host Microsoft Agent Framework agents in Foundry](https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/framework-hosted-agents)
- [Enable an incoming A2A endpoint](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/enable-agent-to-agent-endpoint)
- [Agent Framework A2A provider](https://learn.microsoft.com/en-us/agent-framework/agents/providers/agent-to-agent)
- [Connect Foundry agents to MCP servers](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/tools/model-context-protocol)

These APIs include preview functionality. Pin working versions once the first
end-to-end deployment succeeds, and record them in the article.
