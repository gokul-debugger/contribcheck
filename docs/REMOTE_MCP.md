# Remote MCP

ContribCheck can serve the same two read-only tools over Streamable HTTP.
The remote entry point is separate from the browser app and the local stdio
server. It uses public GitHub data only; it does not use a hosting environment's
GitHub credentials. Public GitHub API limits apply and can affect availability.

## Run locally

From a source checkout:

```bash
pip install '.[mcp,server]'
uvicorn contribcheck.remote_mcp:app --host 127.0.0.1 --port 8000
```

Connect a compatible client to `http://127.0.0.1:8000/mcp`. The tools are
`check_issue_readiness` and `scan_repository`. Existing stdio installations
continue to work as described in [MCP client setup](MCP_CLIENTS.md).

## Hosting and discovery

For a separate Python web service, install with `pip install '.[mcp,server]'`
and start `uvicorn contribcheck.remote_mcp:app --host 0.0.0.0 --port $PORT`.
The service validates the HTTP `Host` header to retain DNS-rebinding protection.
Set `CONTRIBCHECK_MCP_ALLOWED_HOSTS` to a comma-separated list of the exact
public hostname and its port pattern, for example
`contribcheck-mcp.onrender.com,contribcheck-mcp.onrender.com:*`. If unset, only
loopback hosts are allowed. Do not use a wildcard hostname for a public service.
The repository's default Dockerfile starts the browser app instead. These
commands describe the entry point; public-host compatibility must still be
verified before deployment.

Verify the deployed URL with
an MCP client, including tool discovery and a real public issue inspection,
before listing it. The example URL in
[registry-server.example.json](registry-server.example.json) is a proposed
address, not a confirmed live endpoint. Replace it with the verified HTTPS URL
and align the version with the deployed release before publishing `server.json`.

The registry listing is a discovery mechanism, not automatic installation in
every AI client. Users still choose to connect it. See the
[MCP Registry remote server guide](https://github.com/modelcontextprotocol/registry/blob/main/docs/modelcontextprotocol-io/remote-servers.mdx)
for publishing requirements.

## Connect after deployment

For Codex, substitute the verified URL:

```bash
codex mcp add contribcheck --url https://YOUR_HOST/mcp
codex mcp list
```

For other clients, add a Streamable HTTP server using their MCP settings and
the same verified URL. Ask the client to check an issue before beginning work.

The reusable [ContribCheck skill](../skills/contribcheck/SKILL.md) describes
when to call the tools. Install it according to your agent's skill support;
the skill does not install or connect the MCP server itself.
