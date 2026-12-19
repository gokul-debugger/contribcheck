"""ASGI entry point for the public, read-only MCP service."""

import os

from mcp.server.transport_security import TransportSecuritySettings
from starlette.applications import Starlette

from contribcheck.mcp_server import create_server


def _allowed_hosts() -> list[str]:
    configured = os.getenv("CONTRIBCHECK_MCP_ALLOWED_HOSTS", "")
    hosts = [host.strip() for host in configured.split(",") if host.strip()]
    if hosts:
        return list(dict.fromkeys(hosts))
    return ["127.0.0.1:*", "localhost:*", "[::1]:*"]


def create_app(*, allowed_hosts: list[str] | None = None) -> Starlette:
    """Build the remote app with DNS-rebinding protection and explicit hosts."""

    security = TransportSecuritySettings(
        allowed_hosts=_allowed_hosts() if allowed_hosts is None else allowed_hosts
    )
    return create_server(public_only=True).streamable_http_app(
        stateless_http=True,
        json_response=True,
        transport_security=security,
    )


app = create_app()
