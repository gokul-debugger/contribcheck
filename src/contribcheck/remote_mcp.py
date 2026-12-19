"""ASGI entry point for the public, read-only MCP service."""

from contribcheck.mcp_server import create_server

app = create_server(public_only=True).streamable_http_app(
    stateless_http=True,
    json_response=True,
)
