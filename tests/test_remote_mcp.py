from __future__ import annotations

import json
from pathlib import Path

import pytest
from mcp import Client
from starlette.testclient import TestClient

from contribcheck.mcp_server import create_server
from contribcheck.remote_mcp import app


def test_remote_mcp_lists_tools_over_streamable_http() -> None:
    headers = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-11-25",
    }
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        response = client.post(
            "/mcp",
            headers=headers,
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "initialize",
                "params": {
                    "protocolVersion": "2025-11-25",
                    "capabilities": {},
                    "clientInfo": {"name": "test", "version": "1"},
                },
            },
        )
        assert response.status_code == 200
        assert response.json()["result"]["serverInfo"]["name"] == "ContribCheck"
        response = client.post(
            "/mcp", headers=headers, json={"jsonrpc": "2.0", "id": 2, "method": "tools/list"}
        )
        assert response.status_code == 200
        tools = response.json()["result"]["tools"]
        assert {tool["name"] for tool in tools} == {"check_issue_readiness", "scan_repository"}
        assert all(tool["annotations"]["readOnlyHint"] for tool in tools)


def test_registry_example_identifies_remote_transport() -> None:
    manifest = json.loads(Path("docs/registry-server.example.json").read_text())
    assert manifest["name"] == "io.github.gokul-debugger/contribcheck"
    assert manifest["remotes"][0]["type"] == "streamable-http"
    assert manifest["remotes"][0]["url"].startswith("https://")


async def test_public_server_uses_public_github_without_environment_credentials(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "example-token")
    monkeypatch.setenv("GITHUB_API_URL", "https://git.example.com/api/v3")
    calls: list[str] = []

    def make_client(*, token: str | None, base_url: str) -> None:
        assert token == ""
        assert base_url == "https://api.github.com"
        calls.append("inspect")
        raise ValueError

    async def scan(*args: object, **kwargs: object) -> None:
        assert kwargs["token"] == ""
        assert kwargs["base_url"] == "https://api.github.com"
        calls.append("scan")
        raise ValueError

    monkeypatch.setattr("contribcheck.mcp_server.GitHubClient", make_client)
    monkeypatch.setattr("contribcheck.mcp_server.run_scan", scan)
    async with Client(create_server(public_only=True), read_timeout_seconds=10) as client:
        assert (
            await client.call_tool("check_issue_readiness", {"reference": "owner/repo#1"})
        ).is_error
        assert (await client.call_tool("scan_repository", {"repository": "owner/repo"})).is_error
    assert calls == ["inspect", "scan"]
