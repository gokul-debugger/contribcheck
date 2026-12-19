from __future__ import annotations

import json
from pathlib import Path

import pytest
from mcp import Client
from mcp.server.transport_security import TransportSecuritySettings
from starlette.testclient import TestClient

from contribcheck import __version__
from contribcheck.mcp_server import create_server
from contribcheck.models import (
    BatchSummary,
    InspectionReport,
    IssueTarget,
    OverallStatus,
    ScanReport,
)
from contribcheck.remote_mcp import _allowed_hosts, app, create_app


def test_remote_mcp_lists_tools_over_streamable_http() -> None:
    headers = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-11-25",
    }
    test_app = create_server(public_only=True).streamable_http_app(
        stateless_http=True, json_response=True
    )
    with TestClient(test_app, base_url="http://127.0.0.1:8000") as client:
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


def test_remote_mcp_allows_configured_host_and_rejects_unknown_host() -> None:
    hostname = "contribcheck-mcp.onrender.com"
    test_app = create_app(allowed_hosts=[hostname, f"{hostname}:*"])
    with TestClient(test_app, base_url="https://contribcheck-mcp.onrender.com") as client:
        response = client.post(
            "/mcp",
            headers={"Accept": "application/json, text/event-stream"},
            json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
        )
        assert response.status_code == 200

    restricted_app = create_server(public_only=True).streamable_http_app(
        stateless_http=True,
        json_response=True,
        transport_security=TransportSecuritySettings(
            allowed_hosts=["trusted.example", "trusted.example:*"]
        ),
    )
    with TestClient(restricted_app, base_url="https://untrusted.example") as client:
        response = client.post(
            "/mcp",
            headers={"Accept": "application/json, text/event-stream"},
            json={"jsonrpc": "2.0", "id": 1, "method": "ping"},
        )
        assert response.status_code == 421


def test_remote_host_allowlist_defaults_to_loopback(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CONTRIBCHECK_MCP_ALLOWED_HOSTS", raising=False)
    assert _allowed_hosts() == ["127.0.0.1:*", "localhost:*", "[::1]:*"]


def test_remote_host_allowlist_reads_and_deduplicates_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv(
        "CONTRIBCHECK_MCP_ALLOWED_HOSTS",
        "mcp.example.com, mcp.example.com:*,mcp.example.com",
    )
    assert _allowed_hosts() == ["mcp.example.com", "mcp.example.com:*"]


def test_registry_example_identifies_remote_transport() -> None:
    manifest = json.loads(Path("docs/registry-server.example.json").read_text())
    assert manifest["name"] == "io.github.gokul-debugger/contribcheck"
    assert manifest["remotes"][0]["type"] == "streamable-http"
    assert manifest["remotes"][0]["url"].startswith("https://")
    assert manifest["version"] == __version__


def test_remote_http_tool_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    report = InspectionReport(
        target=IssueTarget(owner="owner", repository="repo", number=7),
        title="Example issue",
        status=OverallStatus.READY,
        checks=[],
        next_actions=["Read the issue discussion"],
    )

    async def inspect(*args: object, **kwargs: object) -> InspectionReport:
        return report

    async def scan(*args: object, **kwargs: object) -> ScanReport:
        return ScanReport(
            repository="https://github.com/owner/repo",
            label=None,
            candidate_limit=5,
            results=[],
            summary=BatchSummary(total=0, succeeded=0, failed=0, ready=0, caution=0, blocked=0),
        )

    monkeypatch.setattr("contribcheck.mcp_server.IssueAnalyzer.inspect", inspect)
    monkeypatch.setattr("contribcheck.mcp_server.run_scan", scan)
    headers = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-11-25",
    }
    with TestClient(app, base_url="http://127.0.0.1:8000") as client:
        for name, arguments, expected in (
            ("check_issue_readiness", {"reference": "owner/repo#7"}, "title"),
            ("scan_repository", {"repository": "owner/repo"}, "summary"),
        ):
            response = client.post(
                "/mcp",
                headers=headers,
                json={
                    "jsonrpc": "2.0",
                    "id": 1,
                    "method": "tools/call",
                    "params": {"name": name, "arguments": arguments},
                },
            )
            assert response.status_code == 200
            result = response.json()["result"]
            assert not result.get("isError", False)
            assert expected in result["structuredContent"]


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
