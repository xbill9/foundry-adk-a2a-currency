"""Azure Foundry hosted master agent exposed to Google ADK over A2A v1.0."""

import os
import sys

from agent_framework import Agent, MCPStdioTool
from agent_framework.foundry import FoundryChatClient
from agent_framework_foundry_hosting import ResponsesHostServer
from azure.identity import DefaultAzureCredential

INSTRUCTIONS = (
    "You are the master agent for a cross-framework currency benchmark, not a "
    "general chatbot. For every conversion, call convert_currency once for each "
    "requested target. Copy the tool's decimal strings exactly and never perform "
    "or verify arithmetic yourself. Reply with exactly one JSON object per target "
    "and no other text. Each object must contain source_currency, target_currency, "
    "rate, converted_amount, observed_at, and source."
)


def build_rate_tool() -> MCPStdioTool:
    return MCPStdioTool(
        name="currency_rates",
        description="Live exchange rates and deterministic Decimal conversions.",
        command=sys.executable,
        args=["-m", "mcp_server.server"],
        env={
            "CURRENCY_RATE_PROVIDER": os.getenv("CURRENCY_RATE_PROVIDER", "frankfurter"),
            "PATH": os.getenv("PATH", "/usr/local/bin:/usr/bin:/bin"),
            "PYTHONPATH": os.getenv("PYTHONPATH", os.getcwd()),
            "PYTHONUNBUFFERED": "1",
        },
        load_prompts=False,
    )


def build_agent() -> Agent:
    client = FoundryChatClient(
        project_endpoint=os.environ["FOUNDRY_PROJECT_ENDPOINT"],
        model=os.environ["AZURE_AI_MODEL_DEPLOYMENT_NAME"],
        credential=DefaultAzureCredential(),
    )
    return Agent(
        client=client,
        name="currency-master-agent",
        description="Master currency agent called remotely by Google ADK.",
        instructions=INSTRUCTIONS,
        tools=[build_rate_tool()],
        default_options={"store": False},
    )


def main() -> None:
    ResponsesHostServer(build_agent()).run()


if __name__ == "__main__":
    main()
