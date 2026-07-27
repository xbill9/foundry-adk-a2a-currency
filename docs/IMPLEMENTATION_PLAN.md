# Implementation plan

## Phase 1 — deterministic local core

Status: implemented and locally verified.

- Implement input validation and result types.
- Add a fake exchange-rate provider.
- Add quote comparison with configurable tolerance.
- Expand unit tests for rounding, mismatches, stale data, and failures.
- Define the JSON result schema used by both adapters.

Exit condition: tests run without cloud credentials or model calls.

## Phase 2 — MCP baseline

Status: local stdio server and client adapter implemented; `mcp_only` (and
`verified`) run end-to-end over stdio JSON-RPC via
`currency-benchmark --transport mcp-stdio`. Malicious tool text is exercised
at the deterministic layer (carried as opaque data). Client approval flows,
model-level injection resistance, and hosted trace capture remain unobserved.

- Wrap the provider in an MCP server. — done
- Add a local MCP client adapter behind `ExchangeRateTool`. — done
  (`coordinator/mcp_stdio.py`)
- Exercise tool approval behavior and malicious tool-output cases. — partial;
  approval flows need a real MCP client host.
- Capture component latency and trace IDs. — per-quote latency captured;
  trace IDs need OpenTelemetry wiring.

Exit condition: `mcp_only` passes the basic, validation, and failure cases.

## Phase 3 — Google ADK over A2A

Status: implemented and locally verified on 2026-07-27. `a2a_only` and
`verified` run end-to-end against a live ADK agent (Gemini 2.5 Flash + live
Frankfurter rates via MCP); `verified` correctly flagged a 4.56% fixture/live
disagreement.

- Point to the existing currency-agent repository and pin a commit. — done;
  `xbill9/currency-agent@aeef3c4`, adapted in `adk_agent/` (A2UI removed).
- Expose/verify its A2A v1.0 agent card and JSON-RPC endpoint. — done; required
  google-adk 2.5.0 (first release allowing a2a-sdk>=1.0). The upstream agent's
  A2UI dependency pins a2a-sdk<0.4 (A2A v0.3.0) and cannot speak to the
  Microsoft Agent Framework client (`MethodNotFoundError`: `SendMessage` vs
  `message/send`). Findings recorded in `adk_agent/README.md`.
- Implement `RemoteCurrencyAgent` with the Microsoft Agent Framework A2A client.
  — done (`coordinator/a2a_remote.py`, `--a2a-endpoint` CLI flag).
- Record any schema or protocol translation required. — done; remote replies
  are prompted into one JSON object per target and parsed by pure functions
  with typed protocol/transport/timeout/authentication failures.

Exit condition met: `a2a_only` works locally and its failures are typed.

## Phase 4 — Microsoft Foundry hosting

- Validate the current Agent Framework hosted-agent quickstart.
- Add preview dependencies and immediately pin known-good versions.
- Adapt the coordinator to the Responses protocol.
- Deploy with `azd`.
- Use Entra identity/Foundry project connections instead of embedded secrets.

Exit condition: a remote Foundry endpoint completes all three modes.

## Phase 5 — evaluation

- Expand `cases.jsonl` to 30–50 cases.
- Run repeated warm and cold trials.
- Export raw JSON/CSV and a reproducible summary.
- Calculate success rate, relative numeric error, tool-selection accuracy, A2A
  completion, recovery, median/p95 latency, tokens, and estimated cost.
- Manually inspect and classify failures.

Exit condition: every published chart can be regenerated from retained raw data.

## Phase 6 — publication

- Add a final architecture diagram.
- Document exact versions, region, model, dates, and pricing assumptions.
- Write from `docs/ARTICLE_OUTLINE.md`.
- State preview limitations and distinguish observed facts from interpretation.
- Publish only measured claims backed by reproducible results.
