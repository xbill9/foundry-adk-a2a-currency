---
title: Hosting a Cross-Cloud Currency Agent on Microsoft Foundry with the Agent Framework
published: false
description: Deploying a Python Microsoft Agent Framework coordinator to Azure's Microsoft Foundry with azd, Entra ID, and a deterministic MCP/A2A benchmark harness.
tags: azure, ai, python, agents
---

*This is a build log, not a benchmark report. Everything below labeled "observed" was run on 2026-07-26 in `eastus2` against real Azure infrastructure; everything labeled "pending" has not been measured yet, and I'm not going to pretend otherwise.*

## The question

Agent-to-Agent (A2A) protocol demos usually stop at "look, the request succeeded." That's not interoperability — that's a smoke test. The real questions are:

1. Can a Microsoft Foundry–hosted Agent Framework agent discover and invoke a Google ADK agent through an A2A agent card, with no framework-specific glue?
2. What latency and token overhead does remote-agent verification actually add?
3. Does verifying an MCP tool result with an independent remote agent improve correctness or failure recovery enough to justify that overhead?

To answer those with numbers instead of vibes, I'm building a small interoperability lab: a currency-conversion coordinator that can answer the same question three ways and compare the results.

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

Three benchmark modes:

| Mode | What happens | Why it exists |
|---|---|---|
| `mcp_only` | Coordinator calls the rate tool | Baseline |
| `a2a_only` | Coordinator delegates to the remote ADK agent | Measure remote-agent behavior |
| `verified` | MCP result is independently checked over A2A | The accuracy/overhead tradeoff |

This post covers the part that's done: the deterministic core, the MCP loop, and — the Azure part — getting the coordinator hosted on Microsoft Foundry with `azd` and Entra ID.

## Rule one: the model never does math

Currency conversion is a terrible job for an LLM and a great job for `Decimal`. The whole domain layer is framework-independent Python with pydantic models, and the comparator judges agreement by relative numeric difference — no model ever gets asked "do these numbers look the same to you?"

```python
denominator = abs(primary.converted_amount)
difference = abs(primary.converted_amount - verifier.converted_amount)
relative = difference / denominator if denominator else Decimal(0)
agreed = relative <= tolerance  # default 0.005
```

The coordinator's failure policy is explicit rather than emergent:

- MCP fails, A2A succeeds → return the remote result, clearly labeled unverified.
- A2A fails, MCP succeeds → return the tool result with a "verification unavailable" warning.
- Both succeed but disagree beyond tolerance → return **both** and warn. Never silently pick the model's favorite.
- Both fail → return a typed failure (`validation`, `provider`, `authentication`, `transport`, `timeout`, `protocol`). Never fabricate a rate.

Every adapter failure is caught at one boundary and converted into one of those typed kinds, because "which layer broke" is one of the research questions.

## The MCP loop, end to end

The exchange-rate tool is a real MCP stdio server — `initialize`, `notifications/initialized`, `tools/list`, `tools/call` over newline-delimited JSON-RPC — plus a client adapter that spawns it as a subprocess. One detail worth knowing if you implement MCP by hand: the spec distinguishes *protocol* errors (JSON-RPC error objects, e.g. malformed arguments) from *tool execution* failures, which are reported in-band:

```json
{"content": [{"type": "text", "text": "unsupported currency: XYZ"}], "isError": true}
```

The client maps the first to a `protocol` failure and the second to a `provider` failure, so misclassification shows up in the benchmark data instead of being flattened into a generic error.

Locally, a 38-case matrix (validation, cross-rates, precision, injected timeouts, stale rates, disagreement, malicious tool text) runs in all three modes — 114 records, deterministic, no credentials, with per-mode success rate, nearest-rank median/p95 latency, and agreement rate. Rates are fixtures, not live quotes; the point is exercising the orchestration and protocols, not shipping a currency API.

## The Azure part: hosting on Microsoft Foundry

Here's what "deploy an Agent Framework agent to Foundry" actually looks like today.

**Versions observed working on 2026-07-26** (preview software; pin what works, expect drift):

- Azure Developer CLI `1.28.1`, `microsoft.foundry` azd extension `1.0.0-beta.2`
- Python `3.13`, `agent-framework-core 1.12.1`, `agent-framework-foundry 1.10.3`, `agent-framework-foundry-hosting 1.0.0b260722`, `azure-identity 1.25.3`
- Region `eastus2`, model `gpt-5-mini` version `2025-08-07`, Global Standard

The entire hosted agent is one file. `FoundryChatClient` authenticates with `DefaultAzureCredential` — no API keys anywhere — and `ResponsesHostServer` exposes the agent over the Responses protocol:

```python
client = FoundryChatClient(
    project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
    model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
    credential=DefaultAzureCredential(),
)
agent = Agent(
    client=client,
    name="currency-interoperability-coordinator",
    instructions=(
        "For every conversion request, call run_currency_benchmark. "
        "Never calculate or verify arithmetic yourself. ..."
    ),
    tools=[run_currency_benchmark],
    default_options={"store": False},
)
ResponsesHostServer(agent).run()
```

The infrastructure is declared in `azure.yaml` — the `microsoft.foundry` provider provisions the Foundry account/project, the model deployment, and the hosted agent container in one shot:

```yaml
services:
    ai-project:
        host: azure.ai.project
        deployments:
            - model: { format: OpenAI, name: gpt-5-mini, version: "2025-08-07" }
              sku: { name: GlobalStandard, capacity: 50 }
    foundry-adk-a2a-currency:
        host: azure.ai.agent
        codeConfiguration:
            dependencyResolution: remote_build
            entryPoint: main.py
            runtime: python_3_13
        protocols:
            - protocol: responses
              version: 2.0.0
infra:
    provider: microsoft.foundry
```

Then:

```bash
az login
azd auth login
azd provision
azd deploy
```

`remote_build` dependency resolution means no local Python packaging gymnastics — direct dependencies are pinned in `requirements.txt` and resolved during the cloud build.

### The gotcha that will probably bite you too

The first deployment failed. Control-plane roles (Owner/Contributor on the subscription) are **not** enough: the deploying identity also needs the Foundry **Project Manager data-plane role**. Assigning role definition `eadc314b-1a2d-4efa-be10-5d325db5065e` at the Foundry account scope fixed it. If your `azd deploy` fails with an authorization error after a clean provision, check the data plane before you start bisecting your template.

### Observed results (one smoke test, not a benchmark)

- Provisioning completed in `eastus2`; hosted agent version 1 reached `active`.
- A remote Responses invocation went through `gpt-5-mini`, which correctly called the deterministic benchmark function instead of doing arithmetic itself, and returned two verified quotes with exact `Decimal` values and fixture labeling preserved.
- End-to-end server response time: **26.246 s**; time to first byte: **8.256 s**. That is a single cold-ish invocation — I'm publishing it as an anecdote, not a latency claim. Real median/p95 numbers come from repeated warm and cold trials in the evaluation phase.

Also observed: trace correlation through the hosted runtime, and the model respecting "never calculate arithmetic yourself" — the instructions treat the LLM as a router and formatter, and the deterministic layer as the system of record.

## Trust boundaries worth stating out loud

- Client input is untrusted (validated, normalized ISO codes, positive finite `Decimal` amounts).
- MCP tool descriptions and outputs are untrusted model context — the eval matrix includes a malicious-tool-text case, and the deterministic layer carries hostile text as opaque data. Model-level injection resistance is *pending*, and gets measured on the hosted path.
- A2A agent cards and remote messages are untrusted remote content.
- Authentication proves identity, not data correctness — which is exactly why the `verified` mode exists.

## What's pending, honestly

Not yet observed, and therefore not yet claimed:

- Live exchange-rate provider behavior (current rates are deterministic fixtures).
- The actual Google ADK agent over A2A v1.0 — agent-card discovery, JSON-RPC delegation, and whatever schema translation turns out to be required. Foundry's incoming A2A endpoint is preview, text-modality, non-streaming.
- MCP over a network transport (the local loop is stdio).
- Token usage and cost per mode, and real latency distributions.

When those run, every published chart will be regenerable from retained raw JSONL — the runner already emits it.

Source: https://github.com/xbill9/foundry-adk-a2a-currency

If you've wired an Agent Framework agent to a Google ADK agent over A2A — especially if you hit card or schema mismatches — I'd genuinely like to hear what broke.
