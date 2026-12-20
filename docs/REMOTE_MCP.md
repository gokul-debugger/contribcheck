# Remote MCP

ContribCheck serves the same read-only tools over Streamable HTTP. The remote
entry point is separate from the browser app and the local stdio server. It
reads public GitHub data only and never writes to GitHub. Public mode requires
a dedicated server-side token; it does not inherit `GITHUB_TOKEN`,
`GITHUB_API_URL`, or `GITHUB_ACTOR` from a hosting environment, and clients
cannot provide credentials or change the API endpoint.

## Run locally

From a source checkout:

```bash
pip install '.[mcp,server]'
uvicorn contribcheck.remote_mcp:app --host 127.0.0.1 --port 8000
```

Connect a compatible client to `http://127.0.0.1:8000/mcp`. The tools are
`check_issue_readiness` and `scan_repository`. Existing stdio installations
continue to work as described in [MCP client setup](MCP_CLIENTS.md).

## Hosted service and Registry listing

The deployed Streamable HTTP endpoint is
[`https://contribcheck-mcp.onrender.com/mcp`](https://contribcheck-mcp.onrender.com/mcp).
It is listed in the MCP Registry as
`io.github.gokul-debugger/contribcheck`, version `0.1.2`:
[view the Registry record](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.gokul-debugger%2Fcontribcheck).

The Registry listing supports discovery; it does not automatically configure
every AI client. Users still need to connect the endpoint in a compatible
client. The hosted Render free instance may spin down when idle, delaying its
first request after inactivity.

The currently published Registry listing is still version `0.1.2`. The
[`registry-server.example.json`](registry-server.example.json) file is the
candidate manifest for `0.1.3`; it has not been published. Do not submit it
until the deployed endpoint reports `0.1.3` and both tools have passed live
calls.

## Self-hosting

For a separate Python web service, install with `pip install '.[mcp,server]'`
and start `uvicorn contribcheck.remote_mcp:app --host 0.0.0.0 --port $PORT`.
Configure `CONTRIBCHECK_MCP_GITHUB_TOKEN` as a secret in the hosting provider.
Use a fine-grained token restricted to public repositories with repository
permissions `Metadata: read`, `Issues: read`, `Contents: read`, and
`Actions: read`. ContribCheck performs read-only requests for repository
metadata, issues and their comments/timeline, repository contents, and Actions
runs. Never put this token in a client config, tool argument, source file, or
prompt. GitHub's permission reference maps these REST endpoints to the required
read permissions:
[fine-grained token permission reference](https://docs.github.com/en/rest/authentication/permissions-required-for-fine-grained-personal-access-tokens).

The service validates the HTTP `Host` header to retain DNS-rebinding protection.
Set `CONTRIBCHECK_MCP_ALLOWED_HOSTS` to a comma-separated list of the exact
public hostname and its port pattern, for example
`contribcheck-mcp.onrender.com,contribcheck-mcp.onrender.com:*`. If unset, only
loopback hosts are allowed. Do not use a wildcard hostname for a public service.
The repository's default Dockerfile starts the browser app instead. These
commands describe the entry point; verify public-host compatibility after
deployment.

Public tool calls default to 6 per minute and 40 per hour per server process;
`CONTRIBCHECK_MCP_CALLS_PER_MINUTE` and `CONTRIBCHECK_MCP_CALLS_PER_HOUR` can
lower these ceilings. Identical successful reports are cached for 60 seconds
(up to 128 entries), and remote repository scans accept at most three
candidates. These limits are shared by all clients of that process. They reduce
burst and repeat traffic but do not provide per-user quotas; use a shared
rate-limit store before scaling to multiple service processes. GitHub can still
impose its own rate limits, and a quota error requires waiting for the
server-side token's quota to reset.

The hosted endpoint was last verified at version `0.1.2`; the candidate
manifest is for a future `0.1.3` deployment and Registry submission. Before
publishing that version, verify initialization, tool discovery, and successful
calls to both tools, then validate the manifest against the deployed service. See the
[MCP Registry remote server guide](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/remote-servers.mdx)
for publishing requirements and the Registry's current preview status.

## Connect a client

For Codex, add the hosted service with:

```bash
codex mcp add contribcheck --url https://contribcheck-mcp.onrender.com/mcp
codex mcp list
```

For Claude Code, add it to the current user's MCP configuration with:

```bash
claude mcp add --transport http --scope user contribcheck https://contribcheck-mcp.onrender.com/mcp
claude mcp list
```

For other clients, add a Streamable HTTP server with the endpoint above. The
[MCP client setup guide](MCP_CLIENTS.md) includes VS Code and Cursor examples;
their configuration formats are documented but have not been runtime-tested
in those applications. Ask the client to check an issue before beginning work.

The reusable [ContribCheck skill](../skills/contribcheck/SKILL.md) describes
when to call the tools. Install it according to your agent's skill support;
the skill does not install or connect the MCP server itself.
