# MCP client setup

For hosted MCP, add `https://contribcheck-mcp.onrender.com/mcp` to a compatible
client as a Streamable HTTP server. No ContribCheck installation or client-side
GitHub token is needed. See [Hosted Streamable HTTP](../README.md#hosted-streamable-http)
for Codex and Claude Code commands, or use the hosted examples below. Accepted
inputs, defaults, and local-versus-hosted scan limits are documented in the
[tool input reference](REMOTE_MCP.md#tool-inputs).

For local stdio, install the optional server and locate its executable:

```bash
pipx install 'contribcheck[mcp]'
pipx list
```

Use the absolute path to the installed `contribcheck` executable in the
configuration below. The paths are placeholders, not executable commands.
The server runs locally over standard input and output.

The hosted endpoint has been smoke-tested through Codex and Claude Code. The
other remote configurations below are documentation examples, not claims that
ContribCheck has been tested inside each listed client. Check the MCP status in
your client after saving its configuration.

## VS Code Copilot

For new Copilot-harness setups, use a workspace-root `.mcp.json` or the
user-level `~/.copilot/mcp-config.json`. The following local stdio example
works in either file; replace the command path with the installed executable:

```json
{
  "mcpServers": {
    "contribcheck": {
      "type": "stdio",
      "command": "/path/to/contribcheck",
      "args": ["mcp"],
      "tools": ["check_issue_readiness", "scan_repository"]
    }
  }
}
```

For the hosted service, use an HTTP entry instead:

```json
{
  "mcpServers": {
    "contribcheck": {
      "type": "http",
      "url": "https://contribcheck-mcp.onrender.com/mcp",
      "tools": ["check_issue_readiness", "scan_repository"]
    }
  }
}
```

Select the Copilot harness in the chat session, then add the server through
Chat: Open Customizations > MCP Servers or use the configuration file above.
The older `.vscode/mcp.json` `servers` format is for the deprecated Local
harness and is not the recommended setup for new Copilot configurations. See
the [VS Code MCP configuration reference](https://code.visualstudio.com/docs/agents/reference/mcp-configuration).

## Cursor

Add this to `.cursor/mcp.json` in your project, or use the equivalent user
configuration in `~/.cursor/mcp.json`:

```json
{
  "mcpServers": {
    "contribcheck": {
      "command": "/path/to/contribcheck",
      "args": ["mcp"]
    }
  }
}
```

Enable the server in Cursor's MCP settings. See the
[Cursor MCP guide](https://cursor.com/docs/mcp).

For the hosted service, use the URL-based entry:

```json
{
  "mcpServers": {
    "contribcheck": {
      "url": "https://contribcheck-mcp.onrender.com/mcp"
    }
  }
}
```

The hosted service keeps its GitHub token server-side; do not add a GitHub
token to this client config.

## Zed

Add the hosted endpoint in Settings > AI > MCP Servers, or merge this entry
into Zed's `settings.json`:

```json
{
  "context_servers": {
    "contribcheck": {
      "url": "https://contribcheck-mcp.onrender.com/mcp"
    }
  }
}
```

No authorization header or client token is needed for this public service. See
the [Zed MCP guide](https://zed.dev/docs/ai/mcp).

## LM Studio

In LM Studio, open **Program > Install > Edit mcp.json** and add:

```json
{
  "mcpServers": {
    "contribcheck": {
      "url": "https://contribcheck-mcp.onrender.com/mcp"
    }
  }
}
```

See [LM Studio's MCP guide](https://lmstudio.ai/docs/app/mcp).

## Goose

Add this extension entry to Goose's `config.yaml`:

```yaml
extensions:
  contribcheck:
    type: streamable_http
    name: contribcheck
    enabled: true
    uri: https://contribcheck-mcp.onrender.com/mcp
    timeout: 300
```

See [Goose's configuration guide](https://github.com/aaif-goose/goose/blob/main/documentation/docs/guides/config-files.md).

## Gemini CLI

Add this server to Gemini CLI's `settings.json` under `mcpServers`:

```json
{
  "mcpServers": {
    "contribcheck": {
      "httpUrl": "https://contribcheck-mcp.onrender.com/mcp"
    }
  }
}
```

Or run:

```bash
gemini mcp add --transport http contribcheck https://contribcheck-mcp.onrender.com/mcp
```

See the
[Gemini CLI MCP guide](https://github.com/google-gemini/gemini-cli/blob/main/docs/tools/mcp-server.md).

## Windsurf Cascade

Windsurf's MCP configuration has changed alongside its transition to Devin
Desktop. For older Cascade installations, open the MCP configuration from the
Cascade panel and add:

```json
{
  "mcpServers": {
    "contribcheck": {
      "serverUrl": "https://contribcheck-mcp.onrender.com/mcp"
    }
  }
}
```

Use the configuration file opened by your installed version rather than
assuming a fixed path. The
[Windsurf MCP documentation](https://docs.windsurf.com/windsurf/cascade/mcp)
may now redirect to Devin Desktop documentation; confirm the server appears in
the MCP list after saving.

## Try it

Ask the client to check an issue using `check_issue_readiness`, or to shortlist
recent issues using `scan_repository`. A verdict is evidence to review, not
permission to start work. If the client cannot find the executable, check the
absolute path and run `contribcheck mcp` from a terminal to confirm it starts.
