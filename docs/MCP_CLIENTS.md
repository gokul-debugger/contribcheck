# MCP client setup

Install the optional server and locate its executable:

```bash
pipx install 'contribcheck[mcp]'
pipx list
```

Use the absolute path to the installed `contribcheck` executable in the
configuration below. The paths are placeholders, not executable commands.
The server runs locally over standard input and output.

## VS Code

Add this to `.vscode/mcp.json` in your workspace, replacing the command path:

```json
{
  "servers": {
    "contribcheck": {
      "type": "stdio",
      "command": "/path/to/contribcheck",
      "args": ["mcp"]
    }
  }
}
```

Use **MCP: List Servers** in the Command Palette to start or inspect the server.
See the [VS Code MCP guide](https://code.visualstudio.com/docs/agent-customization/mcp-servers).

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

## Try it

Ask the client to check an issue using `check_issue_readiness`, or to shortlist
recent issues using `scan_repository`. A verdict is evidence to review, not
permission to start work. If the client cannot find the executable, check the
absolute path and run `contribcheck mcp` from a terminal to confirm it starts.
