from __future__ import annotations

import sys

import httpx
import pytest
from mcp import Client, StdioServerParameters
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import TextContent

from contribcheck.github import GitHubClient
from contribcheck.mcp_server import _ToolCallLimiter, create_server


async def test_stdio_discovers_read_only_tools_and_rejects_other_hosts() -> None:
    server = StdioServerParameters(
        command=sys.executable,
        args=["-m", "contribcheck.cli", "mcp"],
        env={"GITHUB_API_URL": "https://api.github.com"},
    )
    # A handshake-era client exercises compatibility with existing MCP hosts.
    async with Client(server, mode="legacy", read_timeout_seconds=10) as client:
        tools = {tool.name: tool for tool in (await client.list_tools()).tools}
        assert set(tools) == {"check_issue_readiness", "scan_repository"}
        issue_properties = tools["check_issue_readiness"].input_schema["properties"]
        assert (
            "https://github.com/owner/repo/issues/123"
            in issue_properties["reference"]["description"]
        )
        assert "GITHUB_ACTOR" in issue_properties["actor"]["description"]
        scan_properties = tools["scan_repository"].input_schema["properties"]
        assert "https://github.com/owner/repo" in scan_properties["repository"]["description"]
        assert "comma-separated label names" in scan_properties["label"]["description"]
        assert scan_properties["candidates"]["default"] == 5
        assert scan_properties["candidates"]["maximum"] == 10
        assert scan_properties["limit"]["default"] == 5
        assert "shortlist" in (tools["scan_repository"].description or "").lower()
        assert "permission" in (tools["check_issue_readiness"].description or "").lower()
        assert "Default 5; range 1 to 10" in scan_properties["candidates"]["description"]
        assert "Default 5; range 1 to 10" in scan_properties["limit"]["description"]
        for tool in tools.values():
            assert tool.annotations and tool.annotations.read_only_hint is True
            assert tool.output_schema is not None
            assert {"token", "base_url"}.isdisjoint(tool.input_schema["properties"])
            assert all(
                prop.get("description", "").strip()
                for prop in tool.input_schema["properties"].values()
            )

        result = await client.call_tool(
            "check_issue_readiness", {"reference": "https://other.example/owner/repo/issues/1"}
        )
        assert result.is_error
        assert isinstance(result.content[0], TextContent)
        assert "configured GitHub host" in result.content[0].text


async def test_mcp_returns_shared_evidence_and_partial_scan_results(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GITHUB_API_URL", "https://git.example.com/api/v3")
    monkeypatch.setenv("GITHUB_ACTOR", "me")
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    root = "/api/v3/repos/owner/repo"

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.host == "git.example.com"
        path = request.url.path
        if path == root:
            return httpx.Response(200, json={"default_branch": "main"})
        if path == f"{root}/issues":
            assert request.url.params["labels"] == "help wanted"
            return httpx.Response(200, json=[{"state": "open", "number": n} for n in (7, 9)])
        if path == f"{root}/issues/7":
            return httpx.Response(200, json={"state": "open", "assignees": [{"login": "me"}]})
        if path == f"{root}/issues/7/dependencies/blocked_by":
            return httpx.Response(
                200,
                json=[
                    {
                        "state": "open",
                        "number": 6,
                        "title": "Required work",
                        "html_url": "https://git.example.com/owner/repo/issues/6",
                    }
                ],
            )
        if path == f"{root}/issues/9":
            return httpx.Response(404, json={"message": "Not found"})
        if path == f"{root}/actions/runs":
            return httpx.Response(403, json={"message": "Forbidden"})
        if path == f"{root}/git/trees/main":
            return httpx.Response(200, json={"tree": [{"path": "CONTRIBUTING.md"}]})
        if path == "/api/v3/search/issues":
            return httpx.Response(200, json={"items": []})
        assert path in {f"{root}/issues/7/comments", f"{root}/issues/7/timeline"}
        return httpx.Response(200, json=[])

    def make_client(*, token: str | None = None, base_url: str | None = None) -> GitHubClient:
        return GitHubClient(token=token, base_url=base_url, transport=httpx.MockTransport(handler))

    monkeypatch.setattr("contribcheck.mcp_server.GitHubClient", make_client)
    monkeypatch.setattr("contribcheck.workflows.GitHubClient", make_client)

    async with Client(create_server(), read_timeout_seconds=10) as client:
        result = await client.call_tool("check_issue_readiness", {"reference": "owner/repo#7"})
        report = result.structured_content
        assert not result.is_error and report is not None
        assert report["status"] == "blocked"
        assert report["target"]["url"] == "https://git.example.com/owner/repo/issues/7"
        checks = {check["key"]: check for check in report["checks"]}
        assert checks["assignment"]["status"] == "pass"
        assert checks["default_branch_ci"]["status"] == "unknown"
        assert checks["dependencies"]["evidence"][0]["url"].endswith("/issues/6")
        assert report["next_actions"]

        scan = await client.call_tool(
            "scan_repository", {"repository": "owner/repo", "label": "help wanted"}
        )
        payload = scan.structured_content
        assert not scan.is_error and payload is not None
        assert payload["summary"]["blocked"] == 1
        assert payload["summary"]["failed"] == 1
        assert payload["results"][0]["report"]["status"] == "blocked"
        assert "404" in payload["results"][1]["error"]

        failure = await client.call_tool("check_issue_readiness", {"reference": "owner/repo#9"})
        assert failure.is_error
        assert isinstance(failure.content[0], TextContent)
        assert "Check the reference" in failure.content[0].text


async def test_scan_tool_rejects_out_of_budget_requests() -> None:
    async with Client(create_server(), read_timeout_seconds=10) as client:
        result = await client.call_tool(
            "scan_repository", {"repository": "owner/repo", "candidates": 11}
        )
        assert result.is_error


def test_tool_call_limiter_enforces_minute_and_hour_windows(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from contribcheck import mcp_server

    moments = iter([0.0, 61.0, 62.0])
    monkeypatch.setattr(mcp_server, "monotonic", lambda: next(moments))
    limiter = _ToolCallLimiter(per_minute=2, per_hour=2)
    limiter.acquire()
    limiter.acquire()
    with pytest.raises(ToolError, match="hourly limit"):
        limiter.acquire()


def test_tool_call_limiter_enforces_minute_limit(monkeypatch: pytest.MonkeyPatch) -> None:
    from contribcheck import mcp_server

    moments = iter([0.0, 1.0, 2.0])
    monkeypatch.setattr(mcp_server, "monotonic", lambda: next(moments))
    limiter = _ToolCallLimiter(per_minute=2, per_hour=10)
    limiter.acquire()
    limiter.acquire()
    with pytest.raises(ToolError, match="Remote MCP limit"):
        limiter.acquire()
