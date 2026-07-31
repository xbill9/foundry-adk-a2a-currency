"""Measure the Google-ADK-client -> Foundry-master A2A path end to end.

Times the two things that are unique to having Foundry as the master: the
authenticated agent-card fetch (discovery costs a token here, unlike an
anonymous well-known card) and the A2A call itself.

Usage:
    FOUNDRY_MASTER_A2A_ENDPOINT=https://.../protocols/a2a \
        python3 evaluations/measure_foundry_master.py --runs 5
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import statistics
import time
from typing import Any

import httpx
from azure.identity.aio import DefaultAzureCredential

SCOPE = "https://ai.azure.com/.default"
CARD_PATH = "agentCard/v1.0"


async def _token(credential: DefaultAzureCredential) -> str:
    return (await credential.get_token(SCOPE)).token


async def time_card_fetch(base_url: str, credential: DefaultAzureCredential) -> tuple[float, dict[str, Any]]:
    """Return (seconds, card) for one authenticated agent-card GET."""
    url = f"{base_url.rstrip('/')}/{CARD_PATH}"
    headers = {"Authorization": f"Bearer {await _token(credential)}", "A2A-Version": "1.0"}
    async with httpx.AsyncClient(timeout=120) as client:
        started = time.perf_counter()
        response = await client.get(url, headers=headers)
        elapsed = time.perf_counter() - started
    response.raise_for_status()
    return elapsed, response.json()


def build_send_message_params(prompt: str, message_id: str) -> dict[str, Any]:
    """Build A2A v1.0 SendMessage params from the SDK's own proto types.

    The v1.0 method is `SendMessage` with proto-JSON params; v0.3 used
    `message/send` with a different body. Guessing the shape by hand is how you
    get a METHOD_NOT_FOUND that looks like a permissions problem.
    """
    from a2a.types import Message, Part, Role, SendMessageRequest
    from google.protobuf import json_format

    request = SendMessageRequest(
        message=Message(
            message_id=message_id,
            role=Role.ROLE_USER,
            parts=[Part(text=prompt)],
        )
    )
    return json_format.MessageToDict(request)


async def time_a2a_call(base_url: str, prompt: str, credential: DefaultAzureCredential) -> tuple[float, dict[str, Any]]:
    """Return (seconds, JSON-RPC response) for one A2A v1.0 SendMessage."""
    headers = {
        "Authorization": f"Bearer {await _token(credential)}",
        "A2A-Version": "1.0",
        "Content-Type": "application/json",
    }
    payload = {
        "jsonrpc": "2.0",
        "id": "measure-1",
        "method": "SendMessage",
        "params": build_send_message_params(prompt, "measure-msg-1"),
    }
    async with httpx.AsyncClient(timeout=300) as client:
        started = time.perf_counter()
        response = await client.post(base_url.rstrip("/"), headers=headers, json=payload)
        elapsed = time.perf_counter() - started
    response.raise_for_status()
    return elapsed, response.json()


def summarize(label: str, samples: list[float]) -> dict[str, Any]:
    ordered = sorted(samples)
    return {
        "label": label,
        "runs": len(samples),
        "cold_s": round(samples[0], 3),
        "warm_median_s": round(statistics.median(ordered[1:] or ordered), 3),
        "min_s": round(ordered[0], 3),
        "max_s": round(ordered[-1], 3),
    }


async def main_async(args: argparse.Namespace) -> int:
    base_url = os.environ["FOUNDRY_MASTER_A2A_ENDPOINT"]
    credential = DefaultAzureCredential()
    card_times: list[float] = []
    call_times: list[float] = []
    replies: list[str] = []

    try:
        for _ in range(args.runs):
            elapsed, card = await time_card_fetch(base_url, credential)
            card_times.append(elapsed)

        for _ in range(args.runs):
            elapsed, body = await time_a2a_call(base_url, args.prompt, credential)
            call_times.append(elapsed)
            replies.append(json.dumps(body)[: args.reply_chars])
    finally:
        await credential.close()

    report = {
        "endpoint": base_url,
        "prompt": args.prompt,
        "card_skills": [s.get("id") or s.get("name") for s in card.get("skills", [])],
        "card_fetch": summarize("authenticated agent-card GET", card_times),
        "a2a_message_send": summarize("A2A message/send", call_times),
        "last_reply": replies[-1] if replies else None,
    }
    print(json.dumps(report, indent=2))
    if args.output:
        with open(args.output, "w") as handle:
            json.dump(report, handle, indent=2)
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runs", type=int, default=5)
    parser.add_argument("--prompt", default="Convert 250 GBP to USD and JPY.")
    parser.add_argument("--reply-chars", type=int, default=2000)
    parser.add_argument("--output")
    return asyncio.run(main_async(parser.parse_args()))


if __name__ == "__main__":
    raise SystemExit(main())
