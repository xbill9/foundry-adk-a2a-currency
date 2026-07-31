# Azure Foundry master

This hosted Microsoft Agent Framework agent owns orchestration and currency
tool use. The Google ADK service is only the remote A2A client/proxy.

The deploy bundle must include the repository's `mcp_server/` and
`coordinator/` directories because the MCP subprocess imports them. The
deployment helper performs that synchronization.

Deploy and enable incoming A2A from the repository root:

```bash
az login
azd auth login
./infra/deploy_foundry_master.sh
```

Incoming A2A is preview, requires the responses protocol, and requires Entra
authentication even for the agent card. The caller needs the **Foundry Agent
Consumer** role on the Foundry project.
