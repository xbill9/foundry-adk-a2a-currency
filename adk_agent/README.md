# Google ADK agent

Start by reusing the existing `currency-agent` implementation rather than copying
it wholesale. Document the upstream repository and commit SHA used for each
benchmark.

The integration must expose:

- an A2A v1.0 agent card;
- a JSON-RPC endpoint compatible with the selected A2A SDK;
- structured amount, currency, rate, timestamp, and source fields;
- deterministic arithmetic after the model selects the operation; and
- a health/readiness endpoint for benchmark setup.

Record any adapter required between Google ADK's emitted card/messages and the
Microsoft Agent Framework A2A client. That interoperability result is part of the
article.

