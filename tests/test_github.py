from __future__ import annotations

import json

import httpx
import pytest

from contribcheck import __version__
from contribcheck.exceptions import GitHubAPIError, GitHubRateLimitError
from contribcheck.github import API_VERSION, GitHubClient, normalize_api_base_url
from contribcheck.models import IssueTarget

TARGET = IssueTarget(owner="owner", repository="repo", number=7)


@pytest.mark.asyncio
async def test_client_sends_version_and_authentication_headers() -> None:
    async def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["X-GitHub-Api-Version"] == API_VERSION
        assert request.headers["Authorization"] == "Bearer secret"
        assert request.headers["User-Agent"] == f"contribcheck/{__version__}"
        return httpx.Response(200, json={"default_branch": "main"})

    async with GitHubClient(token="secret", transport=httpx.MockTransport(handler)) as client:
        repository = await client.get_repository(TARGET)

    assert repository["default_branch"] == "main"


@pytest.mark.asyncio
async def test_explicit_api_url_overrides_environment(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_API_URL", "https://env.example/api/v3")

    async def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url).startswith("https://explicit.example/api/v3/")
        return httpx.Response(200, json={"default_branch": "main"})

    async with GitHubClient(
        base_url="https://explicit.example/api/v3/",
        transport=httpx.MockTransport(handler),
    ) as client:
        await client.get_repository(TARGET)


def test_normalize_api_base_url_rejects_credentials_and_query() -> None:
    assert (
        normalize_api_base_url("https://github.example/api/v3/") == "https://github.example/api/v3"
    )
    with pytest.raises(ValueError):
        normalize_api_base_url("https://user:secret@github.example/api/v3")
    with pytest.raises(ValueError):
        normalize_api_base_url("https://github.example/api/v3?token=secret")


@pytest.mark.asyncio
async def test_branch_exists_returns_false_for_404() -> None:
    transport = httpx.MockTransport(lambda _: httpx.Response(404, json={"message": "Not Found"}))

    async with GitHubClient(transport=transport) as client:
        exists = await client.branch_exists(TARGET, "missing")

    assert exists is False


@pytest.mark.asyncio
async def test_rate_limit_has_specific_error() -> None:
    transport = httpx.MockTransport(
        lambda _: httpx.Response(
            403,
            headers={"X-RateLimit-Remaining": "0"},
            json={"message": "API rate limit exceeded"},
        )
    )

    async with GitHubClient(transport=transport) as client:
        with pytest.raises(GitHubRateLimitError):
            await client.get_issue(TARGET)


@pytest.mark.asyncio
async def test_transient_failure_is_retried() -> None:
    responses = iter(
        [
            httpx.Response(503, json={"message": "Unavailable"}),
            httpx.Response(200, content=json.dumps({"title": "Ready"}).encode()),
        ]
    )
    transport = httpx.MockTransport(lambda _: next(responses))

    async with GitHubClient(transport=transport) as client:
        issue = await client.get_issue(TARGET)

        assert client.request_count == 2
    assert issue["title"] == "Ready"


async def test_discovery_pages_past_prs_and_deduplicates_issues() -> None:
    pull = {"state": "open", "number": 99, "pull_request": {}}

    def issue(number: int) -> dict[str, str | int]:
        return {"state": "open", "number": number}

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.path == "/repos/owner/repo/issues"
        assert request.url.params["state"] == "open"
        assert request.url.params["sort"] == "updated"
        assert request.url.params["direction"] == "desc"
        assert request.url.params["labels"] == "good first issue"
        if request.url.params["page"] == "1":
            return httpx.Response(200, json=[pull] * 99 + [issue(8)])
        assert request.url.params["page"] == "2"
        return httpx.Response(
            200, json=[issue(8), {**issue(9), "state": "closed"}, issue(2), issue(3)]
        )

    async with GitHubClient(transport=httpx.MockTransport(handler)) as client:
        assert await client.list_open_issue_numbers(
            "owner/repo", label="good first issue", limit=2
        ) == [8, 2]
        assert client.request_count == 2


async def test_discovery_stops_at_page_budget() -> None:
    transport = httpx.MockTransport(
        lambda _: httpx.Response(200, json=[{"pull_request": {}}] * 100)
    )
    async with GitHubClient(transport=transport) as client:
        assert await client.list_open_issue_numbers("owner/repo", label=None, limit=5) == []
        assert client.request_count == 3


async def test_discovery_rejects_malformed_open_issue() -> None:
    transport = httpx.MockTransport(
        lambda _: httpx.Response(200, json=[{"state": "open", "number": True}])
    )
    async with GitHubClient(transport=transport) as client:
        with pytest.raises(GitHubAPIError, match="Invalid issue number"):
            await client.list_open_issue_numbers("owner/repo", label=None, limit=5)
