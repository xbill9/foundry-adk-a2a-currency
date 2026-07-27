# Foundry deployment

Use `azd` and the current Microsoft Foundry hosted-agent quickstart as the initial
deployment path. The hosted coordinator should use Microsoft Entra identity and
`DefaultAzureCredential`; do not commit API keys.

Provision only the MVP resources:

- Foundry account/project;
- one suitable model deployment;
- hosted Agent Framework coordinator;
- project connections for remote tools where required; and
- tracing/monitoring configured by the current Foundry template.

Candidate deployment versions validated locally on 2026-07-26:

- Azure Developer CLI: `1.28.1`
- `microsoft.foundry` azd extension: `1.0.0-beta.2`
- `azure.ai.agents` azd extension dependency: `1.0.0-beta.7`
- Python runtime: `3.13`
- Agent Framework core: `1.12.1`
- Agent Framework Foundry provider: `1.10.3`
- Agent Framework Foundry hosting: `1.0.0b260722`
- Azure Identity: `1.25.3`
- Foundry region: `eastus2`
- Model candidate: `gpt-5-mini`, version `2025-08-07`, Global Standard

Observed deployment result on 2026-07-26:

- Provisioning completed in `eastus2`.
- Hosted agent version `1` reached `active`.
- A remote Responses invocation completed through `gpt-5-mini`.
- The agent called the deterministic benchmark function and returned two
  verified quotes with exact `Decimal` results and fixture labeling.
- End-to-end server response time was 26.246 seconds; first byte was 8.256
  seconds. This is one smoke test, not benchmark evidence.
- The initial deployment attempt failed because the signed-in identity lacked
  the Foundry Project Manager data-plane permissions. Assigning role definition
  `eadc314b-1a2d-4efa-be10-5d325db5065e` at the Foundry account scope resolved
  the failure.

Version `1` used deterministic local adapters. Version `2`, deployed on
2026-07-27, used live Frankfurter rates over MCP stdio and called the Google
ADK agent on Cloud Run over A2A v1.0. The hosted endpoint completed all three
benchmark modes; verified mode agreed exactly in the retained smoke result.
See `docs/E2E_TESTING.md` for the tiered reproduction procedure.

`deploy_live.sh` intentionally contains no project ID or key path. Set
`GCP_PROJECT`; optionally set `GCP_REGION`, `CURRENCY_A2A_SERVICE`,
`GEMINI_SECRET_NAME`, and `GEMINI_KEY_FILE`. `GEMINI_KEY_FILE` is used only
when creating a missing Secret Manager secret.

Before deployment, verify the latest official instructions:

- https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/framework-hosted-agents
- https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/quickstart-deploy-own-code
