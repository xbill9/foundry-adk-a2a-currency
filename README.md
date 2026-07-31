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

## Primary deployment: Foundry master calls Google

The supported benchmark deployment is the target architecture above. Use
`./infra/deploy_live.sh`: it deploys the Google ADK agent to Cloud Run, records
its A2A endpoint in the Foundry environment, and then deploys the Foundry
coordinator. Hosted execution fails closed when `CURRENCY_A2A_ENDPOINT` is
missing, so a deployment cannot silently substitute fixture results.

## Separate reverse-direction experiment

The repository also retains a separate reverse call direction:

```text
Google Cloud Run
Google ADK remote-agent client
       |
       +-- A2A v1.0 / JSON-RPC + Microsoft Entra
              |
              v
Azure Foundry hosted master (Microsoft Agent Framework)
       |
       +-- MCP stdio --> exchange-rate server
```

The reverse-only components are `google_adk_client/` and `foundry_master/`.
This path deliberately keeps ADK as the caller/proxy and Foundry as the master;
it is not used by `infra/deploy_live.sh` and does not make the two agents call
each other recursively.

Deploy the Foundry master first, grant the Google-side service principal the
**Foundry Agent Consumer** role, store its client secret in Google Secret
Manager, then deploy the ADK client:

```bash
./infra/deploy_foundry_master.sh
export FOUNDRY_MASTER_A2A_ENDPOINT="https://.../endpoint/protocols/a2a"
export GCP_PROJECT="your-project"
export AZURE_TENANT_ID="..."
export AZURE_CLIENT_ID="..."
./infra/deploy_google_adk_client.sh
```

The helpers never accept a raw secret value. Create the
`azure-foundry-client-secret` Secret Manager secret out of band or set
`AZURE_CLIENT_SECRET_NAME` to an existing secret name.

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
- hosted trace correlation, with benchmark trace-ID export still pending; and
- 30–50 repeatable evaluation cases.

Azure AI Search, Cosmos DB, Teams, Copilot Studio, and a custom web frontend are
explicitly out of scope for the MVP.

## Repository map

```text
coordinator/       Framework-independent domain types and coordinator adapters
adk_agent/         Runnable Google ADK agent exposed over A2A v1.0
mcp_server/        Exchange-rate MCP server adapter
evaluations/       Cases, runner, scorers, and generated results
infra/             Foundry/azd deployment assets
docs/              Architecture, implementation plan, and article guidance
tests/             Fast deterministic tests
```

## Run locally

The repository includes a credential-free implementation with deterministic
fixture rates. Fixture results exercise the orchestration and protocols; they
are not live financial quotes.

1. Install the project and development dependencies for your user account:

   ```bash
   pip3 install --user -e ".[dev]"
   ```

2. Run the local deterministic tests:

   ```bash
   pytest
   ```

3. Exercise all three paths from the CLI:

   ```bash
   currency-benchmark 100 USD CAD EUR --mode mcp_only
   currency-benchmark 100 USD CAD EUR --mode a2a_only
   currency-benchmark 100 USD CAD EUR --mode verified --json
   ```

   Add `--transport mcp-stdio` to route the rate tool through the local MCP
   stdio server (spawned as a subprocess) instead of the in-process fixture.

4. Run the 38-case benchmark matrix (114 records). Raw JSONL goes to `--output`;
   a per-mode summary (success rate, nearest-rank median/p95 latency, agreement
   rate) prints to stderr and can be written with `--summary`:

   ```bash
   currency-evaluate --output /tmp/currency-results.jsonl --summary /tmp/currency-summary.json
   ```

5. Start the local MCP stdio server:

   ```bash
   currency-mcp-server
   ```

   It implements `initialize`, `ping`, `tools/list`, and `tools/call` for the
   `convert_currency` tool using newline-delimited JSON-RPC. Configure an MCP
   client to launch that command over stdio.

## Deploy the hosted coordinator

The Foundry deployment uses Python 3.13 remote dependency resolution and does
not create or require a local isolated Python environment.

```bash
az login
azd auth login
azd provision
azd deploy
```

Direct hosted-agent dependencies are pinned in `requirements.txt`. Update those
pins only after a new end-to-end deployment has been verified, and retain the
working versions with the benchmark evidence.

Cloud deployment remains adapter work: copy `.env.example` to `.env`, keep it
uncommitted, and validate current preview SDK examples before pinning Microsoft
Agent Framework, Foundry, Google ADK, and A2A packages.

## Three benchmark modes

| Mode | Implementation | Purpose |
|---|---|---|
| `mcp_only` | Foundry coordinator calls the rate tool | Baseline |
| `a2a_only` | Foundry coordinator delegates to ADK | Measure remote-agent behavior |
| `verified` | MCP result checked by ADK over A2A | Accuracy/overhead tradeoff |

## Local implementation status

- Implemented: domain validation, `Decimal` cross-rate arithmetic, deterministic
  provider, three coordinator modes, concurrent verification, typed adapter
  failures, fallback policy, disagreement/staleness warnings, CLI, MCP stdio
  server and client adapter (subprocess JSON-RPC round trip), per-mode
  evaluation summaries, 38 evaluation cases, and deterministic tests.
- Not yet measured: MCP over a network transport, token usage, cloud cost,
  repeated warm/cold hosted distributions, or benchmark trace-ID export.
- Observed on 2026-07-26: Foundry provisioning, Entra-authenticated deployment,
  an active Responses-protocol hosted agent, trace correlation, model tool
  selection, and deterministic verified output. See `infra/README.md`.

## Full benchmark definition of done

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
