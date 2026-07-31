---
title: Microsoft Foundry as the Master Cloud, Google ADK as the Client: Cross-Cloud A2A v1.0
published: false
series: A2A
tags: aiagent,googleadk,a2aprotocol,azure
cover_image: https://raw.githubusercontent.com/xbill9/foundry-adk-a2a-currency/main/devto-cover.png
---

This installment puts **Microsoft Foundry in charge**. Azure is the main cloud:
it hosts the master agent, owns the exchange-rate tool, and does all of the
arithmetic. Google Cloud gets the junior role — an ADK client on Cloud Run whose
entire job is to authenticate, discover, and delegate over A2A v1.0.

That is a real architecture rather than a demo curiosity. If your organization's
governance, models, and data already live in Azure, you do not want the Google
side owning orchestration; you want it as a reachable client that can be pointed
at a master it does not control. The previous article in this series set the
roles the other way around and measured the hop. This one is about what changes
when Foundry is the one being called — and almost everything that changed was
authentication and discovery, not protocol.

It is deployed and measured: Cloud Run in `us-central1` calling a Foundry master
in `eastus2`, live rates, numbers at the end. Four things broke on the way, all
of them invisible to a green test suite, and those are the interesting part.

#### Where the Work Lives

```text
Google Cloud Run
Google ADK client (RemoteA2aAgent)
      |
      +-- A2A v1.0 / JSON-RPC + Microsoft Entra
             |
             v
Microsoft Foundry hosted master (Microsoft Agent Framework)
      |
      +-- MCP stdio --> Frankfurter exchange rates
```

The important design decision: **the tool travels with the master.** Foundry
owns the MCP rate tool and all the `Decimal` arithmetic; the ADK side is a thin
authenticated proxy that owns the client session and nothing else. That is what
makes Azure the main cloud in a meaningful sense rather than a decorative one —
capability lives there, and the Google side cannot answer a currency question on
its own even if it wanted to.

It also keeps the experiment honest. If you make Foundry the master but leave
the tool on the ADK side, you have not tested a cross-cloud master at all — you
have tested your own MCP server twice with extra latency in the middle. The two
role assignments live in separate directories (`foundry_master/` and
`google_adk_client/`, versus the earlier `coordinator/` and `adk_agent/`) so
neither can quietly become the other's dependency, and nothing calls anything
recursively.

#### Part One: A Foundry Agent That Answers the Phone

The master is an ordinary Agent Framework agent. The only thing that marks it as
a hosted agent is `ResponsesHostServer`:

```python
from agent_framework import Agent, MCPStdioTool
from agent_framework.foundry import FoundryChatClient
from agent_framework_foundry_hosting import ResponsesHostServer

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

ResponsesHostServer(build_agent()).run()
```

The instructions are deliberately joyless, because the master is the side doing
the arithmetic and I do not want a language model anywhere near it:

> For every conversion, call `convert_currency` once for each requested target.
> Copy the tool's decimal strings exactly and never perform or verify arithmetic
> yourself. Reply with exactly one JSON object per target and no other text.

The rate tool is an MCP **stdio** subprocess, spawned inside the hosted
container:

```python
MCPStdioTool(
    name="currency_rates",
    command=sys.executable,
    args=["-m", "mcp_server.server"],
    env={"PYTHONPATH": os.getenv("PYTHONPATH", os.getcwd()), ...},
    load_prompts=False,
)
```

That `-m mcp_server.server` is where the first non-obvious problem lives. The
hosted deploy bundle is the `foundry_master/` directory, not the repository
root, so the MCP subprocess cannot import `mcp_server/` and `coordinator/` — the
code is simply not in the image. The deploy helper synchronizes them in before
handing the directory to `azd`:

```bash
rsync -a --delete "$REPO_ROOT/coordinator/" "$MASTER_DIR/coordinator/"
rsync -a --delete "$REPO_ROOT/mcp_server/"  "$MASTER_DIR/mcp_server/"
cd "$MASTER_DIR" && azd provision && azd deploy
```

Not elegant. But an MCP stdio tool means a real subprocess with a real import
path, and hosted runtimes do not care about your monorepo layout.

The `azure.yaml` declares the model deployment and the hosting protocol
together, which is a nice property of the Foundry azd provider — one file
provisions `gpt-5-mini` and the agent that uses it:

```yaml
services:
  currency-master-agent:
    host: azure.ai.agent
    codeConfiguration:
      dependencyResolution: remote_build
      entryPoint: main.py
      runtime: python_3_13
    protocols:
      - protocol: responses
        version: 2.0.0
```

Note what that `protocols` list says: **responses**. Not A2A.

#### Part Two: Incoming A2A Is Opt-In, and It Is Preview

A hosted Foundry agent speaks the Responses protocol. It does not speak A2A to
inbound callers until you explicitly turn that on, and at the time of writing
that is a preview capability with no `azd` surface. It is a PATCH against the
agent, and the two things it must get right are:

```python
{
    "agent_card": {
        "description": "Master currency agent using live MCP rates and Decimal arithmetic.",
        "version": "1.0",
        "skills": [{"id": "currency-conversion", "name": "Currency conversion", ...}],
    },
    "agent_endpoint": {"protocol_configuration": {"responses": {}, "a2a": {}}},
}
```

First, you supply the agent card yourself. Coming from ADK — where `to_a2a()`
derives a card from the agent, and MCP tools show up as skills automatically —
writing the card by hand feels like a step backwards. It is also a step towards
honesty: the card is a contract, and on this side you are made to state it.

Second, the patch sends **both** protocols, never just `a2a`. That turns out to
matter, and rather than assume, I probed it against the deployed agent — patch
with `a2a` alone, read the state back, then restore:

```text
before:            protocols ['a2a', 'responses']   card 200
patch a2a-only ->  200
after a2a-only:    protocols ['a2a']                card 400
patch both ->      200
after restore:     protocols ['a2a', 'responses']   card 200
```

So `protocol_configuration` **replaces; it does not merge.** Send `{"a2a": {}}`
on its own and Responses is gone from a running agent.

The second column is the part I did not expect: with Responses removed, the
**A2A agent card itself started returning 400**. The A2A surface is not
independent of the Responses protocol — knocking out Responses took A2A down
with it. So the failure mode of "just enable the protocol I want" is not
"Responses breaks," it is "everything breaks," and the request that did it
returns a cheerful `200`.

A unit test pins the shape so nobody trims it back later:

```python
def test_patch_retains_responses_when_enabling_a2a():
    protocols = patch_body()["agent_endpoint"]["protocol_configuration"]
    assert set(protocols) == {"responses", "a2a"}
```

One more trap while reading state back: `definition.protocol_versions` still
reports only `responses` on a working A2A agent. That field describes what the
*container* speaks. Enablement lives in `agent_endpoint.protocol_configuration`.
I checked the wrong field first and briefly concluded the patch had done nothing.

#### Part Three: Even the Agent Card Needs a Token

In the Azure-calls-Google direction, discovery is anonymous. You `GET` a URL,
you get JSON, you read the skills. The card is public metadata.

Calling into Foundry, there is no anonymous `/.well-known/agent-card.json`. The
card lives at a versioned path under the agent's protocol endpoint:

```text
{project_endpoint}/agents/currency-master-agent/endpoint/protocols/a2a/agentCard/v1.0
```

and every request to it — the card fetch included — carries an Entra bearer
token. The caller's identity needs the **Foundry Agent Consumer** role on the
Foundry *project*. That is a data-plane role assignment, separate from any
control-plane rights the same principal might already have.

The practical consequence to expect: a 404 or 401 on the card is as likely to be
a missing role assignment as a wrong URL, so check Access Control before you
start counting path segments.

Discovery being authenticated also changes the trust story in a way worth
stating plainly. When ADK is the one being called, anyone can read what that
agent claims to do. With Foundry as the master, capability discovery is itself a
privileged operation — you cannot enumerate the master's skills without already
being allowed to call it. For a main cloud that owns the tools, that is arguably
the correct default.

#### Part Four: The Google Side Needs a Credential That Isn't Google's

This is the part with no counterpart when Google hosts the master. A Cloud Run
container authenticating to Azure needs an Entra service principal, which means
a client secret has to exist somewhere on the Google side. It goes in Secret
Manager and is injected at deploy time — never in source, never in a manifest:

```bash
gcloud run deploy "$SERVICE" \
  --source "$REPO_ROOT/google_adk_client" \
  --no-allow-unauthenticated \
  --set-secrets "AZURE_CLIENT_SECRET=${AZURE_SECRET}:latest" \
  --set-env-vars "FOUNDRY_MASTER_A2A_ENDPOINT=${FOUNDRY_MASTER_A2A_ENDPOINT},AZURE_TENANT_ID=...,AZURE_CLIENT_ID=..."
```

The deploy helper refuses to take a raw secret value at all — it asserts the
secret already exists (`gcloud secrets describe`) and fails if it does not.
Convenience flags that accept secret *values* are how secrets end up in shell
history.

`DefaultAzureCredential` then picks up tenant, client ID, and secret from the
environment. Attaching the token to outbound A2A traffic is a small
`httpx.Auth` adapter — cached, refreshed five minutes before expiry, and
stamping the protocol version on every request:

```python
class EntraAuth(httpx.Auth):
    requires_request_body = True

    async def async_auth_flow(self, request):
        if self._token is None or self._token.expires_on - 300 <= time.time():
            self._token = await self._credential.get_token("https://ai.azure.com/.default")
        request.headers["Authorization"] = f"Bearer {self._token.token}"
        request.headers["A2A-Version"] = "1.0"
        yield request
```

The scope is `https://ai.azure.com/.default` — the AI services audience, not the
ARM audience. A token for the wrong audience is a perfectly valid token that
gets rejected, which produces a 401 that looks nothing like a scope problem.

And that is the entire Google side of the integration:

```python
def build_root_agent() -> RemoteA2aAgent:
    client = httpx.AsyncClient(auth=EntraAuth(), timeout=httpx.Timeout(120))
    return RemoteA2aAgent(
        name="foundry_currency_master",
        description="Authenticated ADK proxy to the Azure Foundry currency master.",
        agent_card=agent_card_url(os.environ["FOUNDRY_MASTER_A2A_ENDPOINT"]),
        httpx_client=client,
        timeout=120,
        full_history_when_stateless=False,
    )
```

`RemoteA2aAgent` accepting an injected `httpx_client` is what makes this
possible without patching ADK. Everything unusual about this integration —
Entra tokens, a non-standard card path, a 120-second cross-cloud timeout — fits
in the client you hand it. That is a genuinely good extension point, and it is
the reason "ADK calls Azure" is thirty lines instead of a fork.

Two smaller choices worth flagging: `full_history_when_stateless=False` keeps the
proxy from re-sending accumulated conversation on every hop, and the 120-second
timeout is the same lesson from the previous article, learned again — a default
tuned for one cloud is not a default for two. Cold start plus model generation
plus a live rate call crosses ten seconds without trying.

#### A Packaging Bug That No Unit Test Can See

Two bugs in the client image, both found by reconstructing the container's
directory layout locally and running ADK's `AgentLoader` against it — not by
watching it fail in Cloud Run.

The image runs `adk api_server /app`, and `/app` holds `agent.py` next to
`entra_auth.py`. ADK 2.5.0 detects that as *single-agent mode*: it takes the
directory's parent as the agents directory and imports your file as `app.agent`.
Your agent module is therefore a **submodule of a package**, not a top-level
script.

Which means this, in `agent.py`, cannot work:

```python
from entra_auth import EntraAuth      # ModuleNotFoundError: No module named 'entra_auth'
```

and this can:

```python
from .entra_auth import EntraAuth
```

The loader puts `/` on `sys.path`, not `/app`, so the flat import has nowhere to
resolve from. The relative import works in both contexts — inside the container
and when the repo's unit tests import the same module as
`google_adk_client.entra_auth`.

The other half of the same mistake: a `COPY pyproject.toml uv.lock agent.py ./`
line that never mentions `entra_auth.py`, so the module is not in the image at
all. Nothing fails at build time — the import is what fails.

Both are invisible to a green test suite, because the tests import
`google_adk_client.entra_auth` from the source tree, and the source tree is not
what ships. Loading the reconstructed `/app` layout is a two-line check that
catches both:

```python
from google.adk.cli.utils.agent_loader import AgentLoader
AgentLoader("/app").load_agent("app")   # ModuleNotFoundError before the fix
```

#### Deploying It

Order matters, because the ADK client needs an endpoint that does not exist
until the master is up and A2A is enabled on it:

```bash
./infra/deploy_foundry_master.sh          # provision, deploy, then PATCH incoming A2A on
export FOUNDRY_MASTER_A2A_ENDPOINT="https://.../endpoint/protocols/a2a"
export GCP_PROJECT="your-project" AZURE_TENANT_ID="..." AZURE_CLIENT_ID="..."
./infra/deploy_google_adk_client.sh       # ADK proxy on Cloud Run, secret from Secret Manager
```

The enable script prints the resolved card and the endpoint to export, so the
second step is a copy-paste rather than a URL you assemble by hand.

#### Two Things That Only Broke When It Ran

The unit tests were green the whole time. Neither of these was visible to them.

**The v1.0 method name is not the v0.3 method name.** A hand-written JSON-RPC
call using `message/send` — the v0.3 spelling that most A2A examples still show
— comes back as:

```json
{"error": {"code": -32601, "message": "Method not found",
           "data": [{"reason": "METHOD_NOT_FOUND",
                     "metadata": {"detail": "'method' field is not a valid A2A method."}}]}}
```

In `a2a-sdk` 1.x the JSON-RPC method is `SendMessage`, with proto-JSON params.
Worth knowing that the Foundry card advertises *three* interfaces on the same
URL — JSONRPC 1.0, JSONRPC 0.3, and HTTP+JSON 0.3 — so the server is not the
thing constraining you; your client's spelling is.

**The container needed a dependency nothing declared.** `azure.identity.aio`
builds its async transport with `aiohttp`, which is not a hard dependency of
`azure-identity`. It is present on a normal workstation, so local runs pass. In
a `uv sync --frozen` container it is absent, the build succeeds, and the first
token request dies:

```text
File "azure/core/pipeline/transport/__init__.py", line 94, in __getattr__
    raise ImportError("aiohttp package is not installed")
```

Both bugs share a shape: the lockfile and the source tree that tests run against
are not the artifact that ships.

#### Results

All figures below are from the live deployment — Cloud Run in `us-central1`
calling a Foundry master in `eastus2`, gpt-5-mini, live Frankfurter rates, the
prompt `Convert 250 GBP to USD and JPY.`

| Measurement | Value |
|---|---|
| Authenticated agent-card GET (warm median, 6 runs) | **0.35 s** |
| Same, first fetch | 0.51 s |
| A2A `SendMessage`, workstation → master (warm median, 6 runs) | **21.2 s** |
| A2A round trip via the Cloud Run ADK client (median, 5 runs) | **23.4 s** |
| Same, range | 18.9 s – 29.5 s |
| First request against a fresh Cloud Run revision | 20.8 s |

Every run returned the same numbers, and they are the right ones:

```json
{"source_currency":"GBP","target_currency":"USD","rate":"1.3389",
 "converted_amount":"334.7250","source":"frankfurter-live"}
{"source_currency":"GBP","target_currency":"JPY","rate":"218.15",
 "converted_amount":"54537.50","source":"frankfurter-live"}
```

Three things stand out.

**Authenticated discovery is cheap.** The worry going in was that a card fetch
requiring a token and a role check would be meaningfully more expensive than an
anonymous `GET`. At 0.35 s warm it is noise next to the call it precedes, and
the token is cached across calls anyway.

**The ADK proxy hop costs about 2 seconds** — 21.2 s direct versus 23.4 s
through Cloud Run, against a spread of 18.9–29.5 s. Put plainly, the run-to-run
variance of the master is larger than the entire cost of putting a second cloud
in the path.

**The master dominates everything.** Roughly 20 seconds of a 23-second round
trip is gpt-5-mini deciding to call `convert_currency` twice and waiting on
Frankfurter each time. If you want this architecture faster, the protocol and
the proxy are not where the time is. Note the contrast with the previous
article's Azure-orchestrating-Google numbers (`a2a_only` at 1.69 s median):
same protocol, same clouds, an order of magnitude apart — because there the
remote agent answered one question, and here the master runs a multi-tool
reasoning loop. Protocol overhead is not what you are measuring in either case.

Infrastructure timings, for anyone budgeting a first deploy: `azd provision`
64 s, `azd deploy` 116 s, and — the one that will confuse you — **105 seconds
before data-plane RBAC took effect.** Agent writes kept returning 403 with the
role assignment already visible in `az role assignment list`. It is propagation,
not misconfiguration. Wait it out before you start re-assigning roles.

Raw results are in `evaluations/results/foundry-master-live-2026-07-31.json`,
and `evaluations/measure_foundry_master.py` regenerates them.

One caveat on scope: these are single-prompt samples, not a distribution. The
38-case evaluation matrix from the previous article has not been re-run against
this architecture yet.

#### Lessons

1. **Making Foundry the master is an auth problem, not a protocol problem.** The
   JSON-RPC half is the easy half whichever cloud is in charge. Budget your time
   for identity — and for RBAC propagation, which took 105 seconds here while
   the assignment already showed as present.
2. **Discovery is not always free — but it is cheap.** An authenticated agent
   card makes every "card not found" a role assignment until proven otherwise.
   It costs 0.35 s warm, which is not the thing to optimize.
3. **`protocol_configuration` replaces, it does not merge.** Verified, not
   assumed: patching `a2a` alone dropped Responses and took the A2A card down
   with it (400), and the request that did it returned 200. Send every protocol
   you want to keep, and pin it with a test.
4. **Hosted runtimes flatten your repo layout.** An MCP stdio tool spawns a real
   subprocess with a real import path — if your deploy bundle is a
   subdirectory, the imports have to be inside it.
5. **Cross-cloud credentials live on the calling side.** Google calling Azure
   means an Azure client secret in Google Secret Manager. There is no way around
   the secret; there is a way around having it in your source tree.
6. **Get the token audience right before you debug anything else.** A valid
   token for the wrong scope fails in a way that looks like a permissions bug.
7. **Injectable HTTP clients are what make cross-vendor agents cheap.** ADK's
   `RemoteA2aAgent` taking an `httpx_client` is the difference between an
   adapter and a fork.
8. **Your tests import the source tree; your users run the image.** A missing
   `COPY` line, a flat import that only works outside a package, and a
   transitive dependency your workstation happens to have (`aiohttp`) were all
   invisible to a green test suite. Load the container's real layout, or deploy
   and call it — those are the only two things that find this class of bug.
9. **Check the method name before you check your permissions.** `message/send`
   is v0.3; `SendMessage` is v1.x. The failure is `METHOD_NOT_FOUND` on an
   endpoint you are fully authorized to call.
10. **The protocol is never the slow part.** ~20 s of a 23 s round trip was the
    master's own reasoning and tool calls. The second cloud cost about 2 s —
    less than the master's run-to-run variance.

#### Source

Both role assignments, the deploy scripts, and the tests:

[GitHub - xbill9/foundry-adk-a2a-currency](https://github.com/xbill9/foundry-adk-a2a-currency)

The Foundry-as-master components are `foundry_master/`, `google_adk_client/`,
and `infra/enable_foundry_master_a2a.py`. Measurements come from
`evaluations/measure_foundry_master.py`, raw output in
`evaluations/results/foundry-master-live-2026-07-31.json`. The setup where
Google hosts the remote agent, along with its benchmark results, is in the
previous article in this series.

If you have run incoming A2A on a hosted Foundry agent — especially if your
numbers differ, or you found a preview quirk this missed — I would like to
compare notes.
