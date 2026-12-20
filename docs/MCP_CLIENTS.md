# MCP client setup

Install the optional server and locate its executable:

```bash
pipx install 'contribcheck[mcp]'
pipx list
```

Use the absolute path to the installed `contribcheck` executable in the
configuration below. The paths are placeholders, not executable commands.
The server runs locally over standard input and output.

The hosted endpoint has been smoke-tested through Codex and Claude Code. The
VS Code and Cursor configurations below follow their current vendor docs but
have not been runtime-tested in those applications.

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

## Try it

Ask the client to check an issue using `check_issue_readiness`, or to shortlist
recent issues using `scan_repository`. A verdict is evidence to review, not
permission to start work. If the client cannot find the executable, check the
absolute path and run `contribcheck mcp` from a terminal to confirm it starts.
