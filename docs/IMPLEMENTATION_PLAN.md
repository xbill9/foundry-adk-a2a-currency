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
- Capture component latency and trace IDs. — per-quote latency and hosted
  trace correlation observed; exporting trace IDs into benchmark records
  remains.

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

Status: hosted agent version 1 deployed and active in eastus2 on 2026-07-26
with deterministic adapters (see `infra/README.md` for versions and the smoke
result). The hosted tool now switches to live adapters via environment
variables (`CURRENCY_A2A_ENDPOINT`, `CURRENCY_RATE_PROVIDER`,
`CURRENCY_RATE_TRANSPORT`), which `azure.yaml` passes through.

- Validate the current Agent Framework hosted-agent quickstart. — done.
- Add preview dependencies and immediately pin known-good versions. — done.
- Adapt the coordinator to the Responses protocol. — done.
- Deploy with `azd`. — done for version 1 (fixture adapters).
- Use Entra identity/Foundry project connections instead of embedded secrets.
  — done (`DefaultAzureCredential`).
- Expose the ADK A2A agent publicly and redeploy the coordinator. — done
  2026-07-27: `adk_agent` (agent + colocated MCP rate server) deployed to
  Cloud Run (`currency-adk-a2a`, us-central1, scale-to-zero; Gemini key via
  Secret Manager), hosted agent version 2 deployed via `infra/deploy_live.sh`
  with `CURRENCY_A2A_ENDPOINT`, `CURRENCY_RATE_PROVIDER=frankfurter`,
  `CURRENCY_RATE_TRANSPORT=mcp-stdio`, `CURRENCY_TIMEOUT_SECONDS=60`.

Exit condition met: the remote Foundry endpoint completed all three modes on
2026-07-27. verified mode returned agreed=true with relative_difference 0
(hosted MCP frankfurter-live vs Cloud Run Gemini agent), elapsed 2.7 s;
mcp_only elapsed 0.71 s. Operational findings: the 10 s default per-adapter
timeout is too tight for cross-cloud cold starts (hence the env override); one
cold-start reply omitted a requested target and was typed as a protocol
failure; one transient `AzureDeveloperCLICredential` kill failed an azd deploy
that succeeded on retry.

## Phase 5 — evaluation

Status: first full live run retained on 2026-07-27
(`evaluations/results/live-2026-07-27.jsonl` + summary). 38 cases x 3 modes;
fault-free cases ran against the live ADK agent (Gemini 2.5 Flash) and live
Frankfurter rates over MCP stdio; fault cases stayed on deterministic
injection. Success rate 1.0 in all modes. Median/p95 latency: mcp_only
297/1086 ms, a2a_only 1692/4820 ms, verified 1705/4150 ms. All 60
live-adapter records agreed within the 0.5% tolerance; the only disagreement
was the injected fault case.

- Expand `cases.jsonl` to 30–50 cases. — done (38).
- Run repeated warm and cold trials. — remaining (one warm trial retained).
- Export raw JSON/CSV and a reproducible summary. — done for the first run
  (`currency-evaluate --a2a-endpoint <url> --live-rates`).
- Calculate success rate, relative numeric error, tool-selection accuracy, A2A
  completion, recovery, median/p95 latency, tokens, and estimated cost. —
  success and latency done; tokens/cost and hosted-path metrics remaining.
- Manually inspect and classify failures. — remaining.

Exit condition: every published chart can be regenerated from retained raw data.

## Phase 6 — publication

- Add a final architecture diagram.
- Document exact versions, region, model, dates, and pricing assumptions.
- Write from `docs/ARTICLE_OUTLINE.md`.
- State preview limitations and distinguish observed facts from interpretation.
- Publish only measured claims backed by reproducible results.
