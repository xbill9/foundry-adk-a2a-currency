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

Pin the first known-good CLI, extension, SDK, and model deployment versions in
this file. Preview APIs can change, so preserve the exact deployment evidence
used for the article.

Before deployment, verify the latest official instructions:

- https://learn.microsoft.com/en-us/azure/foundry/how-to/develop/framework-hosted-agents
- https://learn.microsoft.com/en-us/azure/foundry/agents/quickstarts/quickstart-deploy-own-code

