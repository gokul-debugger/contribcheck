from __future__ import annotations

import json
from collections.abc import Callable

import httpx
import pytest
from typer.testing import CliRunner

from contribcheck.cli import app
from contribcheck.github import GitHubClient
from contribcheck.workflows import resolve_actor

runner = CliRunner()
ROOT = "/repos/owner/repo"


def test_actor_environment_fallback_can_be_disabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("GITHUB_ACTOR", "deployment-account")
    assert resolve_actor(None) == "deployment-account"
    assert resolve_actor("explicit-user", use_environment=False) == "explicit-user"
    assert resolve_actor(None, use_environment=False) is None


def _mock_github(
    monkeypatch: pytest.MonkeyPatch, handler: Callable[[httpx.Request], httpx.Response]
) -> None:
    monkeypatch.delenv("GITHUB_TOKEN", raising=False)
    monkeypatch.delenv("GITHUB_ACTOR", raising=False)
    monkeypatch.delenv("GITHUB_API_URL", raising=False)

    def client(**kwargs: str | None) -> GitHubClient:
        return GitHubClient(
            token=kwargs["token"],
            base_url=kwargs["base_url"],
            transport=httpx.MockTransport(handler),
        )

    monkeypatch.setattr("contribcheck.workflows.GitHubClient", client)


@pytest.mark.parametrize("limit", [2, 5])
def test_scan_ranks_sample_and_keeps_failed_inspections(
    monkeypatch: pytest.MonkeyPatch, limit: int
) -> None:
    inspected: set[int] = set()

    def handler(request: httpx.Request) -> httpx.Response:
        assert request.method == "GET"
        assert request.url.host == "git.example.com"
        path = request.url.path.removeprefix("/api/v3")
        if path == f"{ROOT}/issues":
            assert request.url.params["labels"] == "good first issue"
            return httpx.Response(
                200,
                json=[{"number": 20, "state": "open", "pull_request": {}}]
                + [{"number": n, "state": "open"} for n in (7, 8, 10, 9, 11, 12)],
            )
        if path == ROOT:
            return httpx.Response(200, json={"default_branch": "main"})
        if path == "/search/issues":
            return httpx.Response(200, json={"items": []})
        if path == f"{ROOT}/git/trees/main":
            return httpx.Response(200, json={"tree": [{"path": "CONTRIBUTING.md"}]})
        if path == f"{ROOT}/actions/runs":
            return httpx.Response(200, json={"workflow_runs": []})
        assert path.startswith(f"{ROOT}/issues/")
        number, _, signal = path.removeprefix(f"{ROOT}/issues/").partition("/")
        if signal:
            assert signal in {"dependencies/blocked_by", "comments", "timeline"}
            return httpx.Response(200, json=[])
        inspected.add(int(number))
        if number == "11":
            return httpx.Response(404, json={"message": "Not found"})
        return httpx.Response(
            200,
            json={
                "title": f"Issue {number}",
                "state": "open",
                "body": "Too short" if number == "8" else "Scope: " * 35,
                "assignees": [{"login": "other" if number == "7" else "me"}],
            },
        )

    _mock_github(monkeypatch, handler)
    result = runner.invoke(
        app,
        [
            "scan",
            "https://git.example.com/owner/repo",
            "--base-url",
            "https://git.example.com/api/v3",
            "--actor",
            "me",
            "--label",
            "good first issue",
            "--limit",
            str(limit),
            "--json",
        ],
    )

    assert result.exit_code == 1, result.output
    payload = json.loads(result.stdout)
    assert payload["schema_version"] == 1
    assert payload["candidate_limit"] == 5
    assert payload["summary"] == {
        "total": 5,
        "succeeded": 4,
        "failed": 1,
        "ready": 2,
        "caution": 1,
        "blocked": 1,
    }
    assert inspected == {7, 8, 9, 10, 11}
    rows = payload["results"]
    assert [row["report"]["target"]["number"] for row in rows[:-1]] == [10, 9, 8, 7][:limit]
    assert rows[0]["report"]["target"]["url"] == "https://git.example.com/owner/repo/issues/10"
    assert rows[0]["report"]["checks"]
    assert rows[-1]["reference"].endswith("/11")
    assert "Not found" in rows[-1]["error"]


def test_empty_scan_succeeds(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock_github(monkeypatch, lambda _: httpx.Response(200, json=[]))
    result = runner.invoke(app, ["scan", "owner/repo"])
    assert result.exit_code == 0
    assert "No matching open issues" in result.stdout


def test_failed_discovery_is_not_an_empty_success(monkeypatch: pytest.MonkeyPatch) -> None:
    _mock_github(monkeypatch, lambda _: httpx.Response(404, json={"message": "Not found"}))
    result = runner.invoke(app, ["scan", "owner/repo", "--json"])
    assert result.exit_code == 1
    assert result.stdout == ""
    assert "Scan failed" in result.stderr


@pytest.mark.parametrize("option", ["--limit", "--candidates"])
def test_scan_rejects_unbounded_requests(option: str) -> None:
    result = runner.invoke(app, ["scan", "owner/repo", option, "31"])
    assert result.exit_code == 2


def test_scan_rejects_blank_label() -> None:
    result = runner.invoke(app, ["scan", "owner/repo", "--label", "  "])
    assert result.exit_code == 2
    assert "Label cannot be blank" in result.output
