"""Shared inspection, discovery, and ranking for user interfaces."""

from __future__ import annotations

import asyncio
import os
from urllib.parse import urlsplit

import httpx

from contribcheck.analyzer import IssueAnalyzer
from contribcheck.exceptions import ContribCheckError
from contribcheck.github import GitHubClient, normalize_api_base_url
from contribcheck.models import BatchItem, BatchSummary, OverallStatus, ScanReport
from contribcheck.parsing import parse_repository_reference


def api_coordinates(base_url: str | None) -> tuple[str, str]:
    """Resolve the configured API endpoint and its browser host."""

    endpoint = normalize_api_base_url(
        base_url if base_url is not None else os.getenv("GITHUB_API_URL")
    )
    host = urlsplit(endpoint).netloc.casefold()
    return endpoint, "github.com" if host == "api.github.com" else host


def resolve_actor(actor: str | None, *, use_environment: bool = True) -> str | None:
    return actor or (os.getenv("GITHUB_ACTOR") if use_environment else None)


async def scan_repository(
    repository: str,
    *,
    label: str | None,
    candidates: int,
    limit: int,
    actor: str | None,
    token: str | None = None,
    base_url: str | None = None,
    use_environment_actor: bool = True,
) -> ScanReport:
    """Inspect a bounded sample and rank successful reports by readiness."""

    endpoint, host = api_coordinates(base_url)
    name = parse_repository_reference(repository, host=host)
    repository_url = f"https://{host}/{name}"

    async with GitHubClient(token=token, base_url=endpoint) as client:
        numbers = await client.list_open_issue_numbers(name, label=label, limit=candidates)
        references = [f"{repository_url}/issues/{number}" for number in numbers]
        results = await inspect_many(
            IssueAnalyzer(client),
            references,
            actor=actor,
            concurrency=2,
            use_environment_actor=use_environment_actor,
        )

    ranked: list[BatchItem] = []
    for status in (OverallStatus.READY, OverallStatus.CAUTION, OverallStatus.BLOCKED):
        ranked.extend(item for item in results if item.report and item.report.status == status)
    return ScanReport(
        repository=repository_url,
        label=label,
        candidate_limit=candidates,
        results=ranked[:limit] + [item for item in results if item.report is None],
        summary=summarize(results),
    )


async def inspect_many(
    analyzer: IssueAnalyzer,
    references: list[str],
    *,
    actor: str | None,
    concurrency: int,
    use_environment_actor: bool = True,
) -> list[BatchItem]:
    """Inspect concurrently while retaining input order and per-item failures."""

    resolved_actor = resolve_actor(actor, use_environment=use_environment_actor)
    semaphore = asyncio.Semaphore(concurrency)

    async def inspect_one(reference: str) -> BatchItem:
        async with semaphore:
            try:
                report = await analyzer.inspect(reference, actor=resolved_actor)
            except (ContribCheckError, httpx.HTTPError, ValueError) as error:
                return BatchItem(reference=reference, error=str(error))
            return BatchItem(reference=reference, report=report)

    return await asyncio.gather(*(inspect_one(reference) for reference in references))


def summarize(results: list[BatchItem]) -> BatchSummary:
    reports = [item.report for item in results if item.report is not None]
    return BatchSummary(
        total=len(results),
        succeeded=len(reports),
        failed=len(results) - len(reports),
        ready=sum(report.status == OverallStatus.READY for report in reports),
        caution=sum(report.status == OverallStatus.CAUTION for report in reports),
        blocked=sum(report.status == OverallStatus.BLOCKED for report in reports),
    )
