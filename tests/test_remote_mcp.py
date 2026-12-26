from __future__ import annotations

import json
from pathlib import Path

import pytest
from mcp import Client
from mcp.server.transport_security import TransportSecuritySettings
from mcp.types import TextContent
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
from contribcheck.remote_mcp import _allowed_hosts, create_app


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
        assert all(
            prop.get("description", "").strip()
            for tool in tools
            for prop in tool["inputSchema"]["properties"].values()
        )
        issue = next(tool for tool in tools if tool["name"] == "check_issue_readiness")
        issue_properties = issue["inputSchema"]["properties"]
        assert "owner/repo#123" in issue_properties["reference"]["description"]
        assert "GITHUB_ACTOR" not in issue_properties["actor"]["description"]
        scan = next(tool for tool in tools if tool["name"] == "scan_repository")
        scan_properties = scan["inputSchema"]["properties"]
        assert "https://github.com/owner/repo" in scan_properties["repository"]["description"]
        assert "comma-separated label names" in scan_properties["label"]["description"]
        assert scan_properties["candidates"]["default"] == 3
        assert scan_properties["candidates"]["maximum"] == 3
        assert scan_properties["limit"]["default"] == 3
        assert "Default 3; range 1 to 3" in scan_properties["candidates"]["description"]
        assert "Default 3; range 1 to 3" in scan_properties["limit"]["description"]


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
    assert manifest["websiteUrl"] == "https://debuggerpaco.pages.dev/contribcheck/"
    assert manifest["icons"][0]["mimeType"] == "image/png"
    assert manifest["icons"][0]["src"].endswith("/docs/contribcheck-logo.png")
    assert Path("docs/contribcheck-logo.png").is_file()
    assert manifest["version"] == __version__


def test_remote_http_tool_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CONTRIBCHECK_MCP_GITHUB_TOKEN", "test-read-token")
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
            candidate_limit=3,
            results=[],
            summary=BatchSummary(total=0, succeeded=0, failed=0, ready=0, caution=0, blocked=0),
        )

    monkeypatch.setattr("contribcheck.mcp_server.IssueAnalyzer.inspect", inspect)
    monkeypatch.setattr("contribcheck.mcp_server.run_scan", scan)
    headers = {
        "Accept": "application/json, text/event-stream",
        "MCP-Protocol-Version": "2025-11-25",
    }
    with TestClient(create_app(), base_url="http://127.0.0.1:8000") as client:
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


async def test_public_server_uses_server_token_and_ignores_environment_actor(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "example-token")
    monkeypatch.setenv("GITHUB_API_URL", "https://git.example.com/api/v3")
    monkeypatch.setenv("GITHUB_ACTOR", "environment-user")
    monkeypatch.setenv("CONTRIBCHECK_MCP_GITHUB_TOKEN", "server-read-token")
    observed: dict[str, object] = {}
    tokens: list[str | None] = []
    inspect_calls = 0

    class FakeClient:
        def __init__(self, *, token: str | None, base_url: str) -> None:
            tokens.append(token)
            observed["base_url"] = base_url

        async def __aenter__(self) -> FakeClient:
            return self

        async def __aexit__(self, *_: object) -> None:
            return None

    async def inspect(
        self: object, reference: str, *, actor: str | None = None
    ) -> InspectionReport:
        nonlocal inspect_calls
        inspect_calls += 1
        observed["issue_actor"] = actor
        return InspectionReport(
            target=IssueTarget(owner="owner", repository="repo", number=1),
            title="Example",
            status=OverallStatus.READY,
            checks=[],
            next_actions=[],
        )

    async def scan(*args: object, **kwargs: object) -> ScanReport:
        observed["scan_actor"] = kwargs["actor"]
        observed["scan_actor_environment"] = kwargs["use_environment_actor"]
        return ScanReport(
            repository="https://github.com/owner/repo",
            label=None,
            candidate_limit=1,
            results=[],
            summary=BatchSummary(total=0, succeeded=0, failed=0, ready=0, caution=0, blocked=0),
        )

    monkeypatch.setattr("contribcheck.mcp_server.GitHubClient", FakeClient)
    monkeypatch.setattr("contribcheck.mcp_server.IssueAnalyzer.inspect", inspect)
    monkeypatch.setattr("contribcheck.mcp_server.run_scan", scan)
    async with Client(create_server(public_only=True), read_timeout_seconds=10) as client:
        issue_result = await client.call_tool(
            "check_issue_readiness", {"reference": "owner/repo#1"}
        )
        cached_result = await client.call_tool(
            "check_issue_readiness", {"reference": "owner/repo#1"}
        )
        scan_result = await client.call_tool(
            "scan_repository", {"repository": "owner/repo", "candidates": 1, "limit": 1}
        )
        assert not issue_result.is_error and not cached_result.is_error and not scan_result.is_error
    assert observed == {
        "base_url": "https://api.github.com",
        "issue_actor": None,
        "scan_actor": None,
        "scan_actor_environment": False,
    }
    assert tokens == ["server-read-token"]
    assert inspect_calls == 1


async def test_public_server_requires_dedicated_token(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GITHUB_TOKEN", "generic-token-must-not-be-used")
    monkeypatch.delenv("CONTRIBCHECK_MCP_GITHUB_TOKEN", raising=False)
    async with Client(create_server(public_only=True), read_timeout_seconds=10) as client:
        issue_result = await client.call_tool(
            "check_issue_readiness", {"reference": "owner/repo#1"}
        )
        scan_result = await client.call_tool("scan_repository", {"repository": "owner/repo"})
    for result in (issue_result, scan_result):
        assert result.is_error
        assert isinstance(result.content[0], TextContent)
        assert "CONTRIBCHECK_MCP_GITHUB_TOKEN" in result.content[0].text
