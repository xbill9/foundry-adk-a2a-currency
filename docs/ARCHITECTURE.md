# Architecture and trust boundaries

## Components

1. **Client** submits a structured conversion request.
2. **Foundry-hosted coordinator** uses Microsoft Agent Framework to choose the
   benchmark path and produce the final explanation.
3. **MCP server** obtains a timestamped exchange rate and performs deterministic
   decimal arithmetic.
4. **Google ADK agent** independently calculates or verifies the conversion and
   is invoked through A2A v1.0.
5. **Comparator** checks identity fields and relative numeric difference without
   asking a model to judge arithmetic.
6. **Evaluation runner** captures correctness, latency, cost, failures, versions,
   and trace correlation.

## Trust boundaries

- The client input is untrusted.
- MCP tool descriptions and outputs are untrusted model context.
- A2A cards and remote-agent messages are untrusted remote content.
- Authentication proves an identity, not the correctness of returned data.
- Model prose is never the system of record for amounts or rates.
- Secrets must remain in Foundry project connections or workload identity.

## Failure policy

- If MCP fails and A2A succeeds, return a clearly labeled unverified remote result.
- If A2A fails and MCP succeeds, return the tool result with verification missing.
- If both succeed but disagree beyond tolerance, return both and warn; never
  silently choose the model's preferred answer.
- If both fail, return a typed failure without fabricating a rate.
- If the rate is stale, show its timestamp and flag it.

## Preview constraints to test and document

- Foundry A2A support is preview.
- A2A v1.0 uses JSON-RPC on the Foundry incoming endpoint.
- Incoming A2A currently supports text modality and not streaming responses.
- Preview package names, permissions, and deployment shapes may change.

