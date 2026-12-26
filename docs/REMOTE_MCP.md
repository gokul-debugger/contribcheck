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

## Tool inputs

MCP clients receive these descriptions and constraints through tool discovery.
`check_issue_readiness` accepts a GitHub issue URL such as
`https://github.com/owner/repo/issues/123` or shorthand `owner/repo#123`;
repository-only references and pull-request URLs are rejected. Its optional
`actor` is the GitHub username whose assignment and explicit work claims should
be considered. If omitted, local stdio may use `GITHUB_ACTOR`; hosted public
mode does not assume a username from the server environment.

`scan_repository` accepts `owner/repo` or a repository URL. Its optional `label`
is one label name or a comma-separated list. `candidates` controls how many
recently updated open issues are inspected, while `limit` controls how many
successful reports are returned. Pull requests are excluded; reports are
ranked ready, caution, then blocked, and per-issue errors remain visible.

The local stdio server defaults both scan limits to 5 and accepts values from 1
to 10. Hosted public mode defaults both to 3 and accepts values from 1 to 3.
Neither mode's `actor` value is a GitHub credential. Never pass a token to a
tool. A readiness result is evidence to review, not maintainer permission or a
prediction of merge.

## Hosted service and Registry listing

The deployed Streamable HTTP endpoint is
[`https://contribcheck-mcp.onrender.com/mcp`](https://contribcheck-mcp.onrender.com/mcp).
It is listed in the MCP Registry as
`io.github.gokul-debugger/contribcheck`:
[view the Registry record](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.gokul-debugger%2Fcontribcheck).
The listing includes the project website and ContribCheck icon.

The Registry listing supports discovery; it does not automatically configure
every AI client. Users still need to connect the endpoint in a compatible
client. The hosted Render free instance may spin down when idle, delaying its
first request after inactivity.

The active Registry versions and metadata are visible in the official record.
Registry versions are immutable, so publish a new manifest version only after
the matching server release is deployed and live initialization, discovery, and
both tool calls have been verified. The example manifest in
[`registry-server.example.json`](registry-server.example.json) is prepared for
the next release; it is not evidence that the candidate is already deployed or
published. GitHub releases and PyPI distributions are separate versioned
records. A successful smoke test verifies that deployment at that time, not
continuous availability.

[MCPTry's ContribCheck listing](https://mcptry.com/servers/io.github.gokul-debugger/contribcheck)
is a third-party directory and may refresh its Registry metadata separately.
Use the official MCP Registry record above as the source of truth for the
published server version.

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
[MCP client setup guide](MCP_CLIENTS.md) has examples for additional clients.
Only the hosted Codex and Claude Code connections have been runtime-smoke-tested;
other examples follow the clients' documented configuration formats and should
be verified in the target application. Ask the client to check an issue before
beginning work.

The reusable [ContribCheck skill](../skills/contribcheck/SKILL.md) describes
when to call the tools. Install it according to your agent's skill support;
the skill does not install or connect the MCP server itself.
