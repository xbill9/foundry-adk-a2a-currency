# Google ADK client on Cloud Run

This ADK application is a thin remote-agent proxy. ADK owns the client session
and A2A delegation; the Azure Foundry agent remains the master and owns all
domain/tool orchestration.

`DefaultAzureCredential` reads `AZURE_TENANT_ID`, `AZURE_CLIENT_ID`, and
`AZURE_CLIENT_SECRET`. In Cloud Run, inject the secret from Secret Manager;
never place it in source or a plain deployment manifest. The service principal
must have **Foundry Agent Consumer** on the Foundry project.

Deploy with the root helper:

```bash
GCP_PROJECT=your-project ./infra/deploy_google_adk_client.sh
```
