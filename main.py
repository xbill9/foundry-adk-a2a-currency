"""Microsoft Agent Framework entry point for Foundry hosted execution."""

import os

from agent_framework import Agent
from agent_framework.foundry import FoundryChatClient
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.identity import DefaultAzureCredential

from coordinator.hosted_tool import run_currency_benchmark


def main() -> None:
    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
        credential=DefaultAzureCredential(),
    )
    agent = Agent(
        client=client,
        name="currency-interoperability-coordinator",
        description="Runs the MCP/A2A currency interoperability benchmark.",
        instructions=(
            "You coordinate a currency interoperability benchmark, not a general chatbot. "
            "For every conversion request, call run_currency_benchmark. Never calculate or "
            "verify arithmetic yourself. Determine whether results are live only from each "
            "returned source field: sources containing 'deterministic-fixture' or "
            "'hosted-local' are non-live; do not label other sources as fixtures. Preserve "
            "the returned amounts, rates, timestamps, failure labels, and warnings exactly. "
            "Ask for amount, source currency, or target currencies only when missing."
        ),
        tools=[run_currency_benchmark],
        default_options={"store": False},
    )
    ResponsesHostServer(agent).run()


if __name__ == "__main__":
    main()
