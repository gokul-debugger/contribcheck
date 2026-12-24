<p align="center">
  <img src="docs/contribcheck-logo.png" alt="ContribCheck logo" width="220">
</p>

# ContribCheck: GitHub Issue Readiness Checker

An evidence-based CLI, HTTP API, and MCP server that check whether a GitHub issue is genuinely ready for an open-source contribution.

[![CI](https://github.com/gokul-debugger/contribcheck/actions/workflows/ci.yml/badge.svg)](https://github.com/gokul-debugger/contribcheck/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/contribcheck?logo=pypi&logoColor=white)](https://pypi.org/project/contribcheck/)
[![PyPI Downloads](https://static.pepy.tech/personalized-badge/contribcheck?period=total&units=INTERNATIONAL_SYSTEM&left_color=BLACK&right_color=GREEN&left_text=downloads)](https://pepy.tech/projects/contribcheck)
[![mcptry](https://mcptry.com/badge/io.github.gokul-debugger/contribcheck)](https://mcptry.com/servers/io.github.gokul-debugger/contribcheck)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/API-FastAPI-009688?logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![License: AGPL-3.0-only](https://img.shields.io/badge/License-AGPL--3.0--only-blue.svg)](https://www.gnu.org/licenses/agpl-3.0.html)
[![Cite ContribCheck](https://img.shields.io/badge/DOI-10.5281%2Fzenodo.25598365-1682D4?logo=zenodo&logoColor=white)](https://doi.org/10.5281/zenodo.25598365)

**[Open the live ContribCheck app](https://contribcheck.onrender.com)** ·
[Explore sample reports](https://contribcheck.onrender.com/demo) ·
[Latest release](https://github.com/gokul-debugger/contribcheck/releases/latest)

**Project website:** [ContribCheck](https://debuggerpaco.pages.dev/contribcheck/) ·
[Try the project demo](https://debuggerpaco.pages.dev/contribcheck/projectdemo/) ·
[Adriva Digital project page](https://adriva-digital.pages.dev/projects/contribcheck/)

ContribCheck identifies blockers that issue-discovery lists often miss: dependency issues, missing base branches, existing assignments, comment claims, competing pull requests, unhealthy default-branch CI, and missing contribution guidance.

It does not predict whether a maintainer will merge a pull request. Every result is linked to observable GitHub state, and signals that cannot be verified are reported as `unknown` instead of silently passing.

## Quick Start

| Interface | Get started |
|---|---|
| Browser | [Open the live inspector](https://contribcheck.onrender.com) and paste a public GitHub issue URL. |
| Hosted MCP | [Connect an MCP client](#hosted-mcp-quick-start) without installing Python or supplying a GitHub token. |
| CLI | [Install with pipx](#cli-quick-start) and inspect an issue from your terminal. |

### Hosted MCP Quick Start

1. Add `https://contribcheck-mcp.onrender.com/mcp` as a **Streamable HTTP** server in your MCP client. See the [Codex and Claude Code commands](#hosted-streamable-http) or [setup examples for other clients](docs/MCP_CLIENTS.md).
2. Ask your client: "Use ContribCheck to check `gokul-debugger/contribcheck#4`. Explain the verdict and link to the issue." This issue is closed, so expect a `blocked` verdict.

The hosted service checks public GitHub issues only. Its first request after
inactivity may take longer while the service starts up.

### CLI Quick Start

Install with Python 3.11 or newer, then inspect an issue:

```bash
pipx install contribcheck
contribcheck inspect owner/repository#123 --actor your-username
```

Replace the example reference and username with the issue and GitHub account
you want to check. Review the linked evidence and next actions before starting
work. Results reflect the GitHub state at the time of the check.

For local alternatives to the hosted service, see the [browser interface](#browser-interface)
and [local MCP setup](#mcp-for-coding-clients). If you already installed
ContribCheck with pipx, add the MCP extra with
`pipx inject contribcheck 'contribcheck[mcp]'`.

## Real-World Example

These example reports are snapshots, not live verdicts. Issue state, assignments
and CI can change; run the commands again to see current evidence.

### Blocked by a prerequisite

```bash
contribcheck inspect https://github.com/sigma67/ytmusicapi/issues/986 \
  --actor gokul-debugger
```

```text
Lyrics models
https://github.com/sigma67/ytmusicapi/issues/986
Verdict: BLOCKED

FAILURE  Dependencies        Blocked by 1 open issue(s).
FAILURE  Base branch         Required branch `ytmusicapi-2` does not exist.
PASS     Assignment          Assigned to the requested contributor.
PASS     Competing PRs       No open pull request referencing this issue was found.

Next actions
- Wait for the listed dependency issues to close.
- Ask the maintainer to create or clarify the required base branch.
- Read the repository contribution guide before creating a branch.
```

ContribCheck prevents work from starting too early: the contributor is assigned, but the required dependency and base branch are not ready.

### Ready for contribution

```bash
contribcheck inspect https://github.com/sigma67/ytmusicapi/issues/941
```

```text
get_song() can return stale likeStatus right after rate_song()
https://github.com/sigma67/ytmusicapi/issues/941
Verdict: READY

PASS  Dependencies        No open blockers reported.
PASS  Assignment          The issue is unassigned.
PASS  Comment claims      No other contributor appears to have claimed it.
PASS  Competing PRs       No open pull request referencing this issue was found.
PASS  Default branch CI   Latest runs for 4 workflow(s) are green.
PASS  Maintainer response A maintainer first replied after approximately 8 hours.

Next actions
- Read the repository contribution guide before creating a branch.
- Comment with a concise implementation plan before starting work.
```

Here the evidence supports beginning the contribution workflow, while still recommending coordination with the maintainer.

## Why It Exists

Labels such as `good first issue` and `help wanted` are useful discovery signals, but they do not guarantee that an issue is actionable. A contribution can still be blocked by another issue, depend on a branch that has not been created, overlap an existing pull request, or wait in a repository whose default CI is already failing.

ContribCheck performs that second-stage verification before a contributor invests hours in setup and implementation.

## Checks

| Check | Evidence | Effect |
|---|---|---|
| Issue state | GitHub issue state | Closed issues block work |
| Dependencies | GitHub issue dependency API | Open dependencies block work |
| Base branch | Explicit branch named in the issue body | A missing required branch blocks work |
| Assignment | Current assignees | Another assignee blocks uncoordinated work |
| Comment claims | Explicit work-claim phrases | Produces a caution |
| Competing PRs | Timeline cross-references and PR search | Produces a caution |
| Scope | Issue body and acceptance-language markers | Warns when clarification may be needed |
| Contribution guide | Repository tree | Warns when standard guidance is absent |
| Repository health | Archive status and recent push activity | Blocks archived repositories, warns on inactivity |
| Default CI | Latest completed workflow run per workflow | Warns about pre-existing failures |
| Maintainer response | Comment author association and timestamps | Reports issue-level responsiveness |

The overall result is one of:

- `ready`: no blocking, warning, or unknown signals were found
- `caution`: manual review is needed
- `blocked`: a hard prerequisite is not satisfied

## Installation

ContribCheck requires Python 3.11 or newer.

```bash
pipx install contribcheck
```

Already installed with pipx? Run `pipx upgrade contribcheck`, then check your
installed version with `contribcheck --version`.

Alternatively, install it into an existing Python environment with `pip install contribcheck`. The optional web service is available with `pip install "contribcheck[server]"`.

Public GitHub requests work without authentication, but GitHub applies a much smaller anonymous rate limit. Set a token for regular use:

```bash
export GITHUB_TOKEN="your-fine-grained-token"
```

Read-only access to public metadata is sufficient. Do not grant write permissions.

## CLI

Inspect by URL:

```bash
contribcheck inspect https://github.com/owner/repository/issues/123
```

Inspect by shorthand and emit JSON:

```bash
contribcheck inspect owner/repository#123 --actor your-username --json
```

Use the result in CI or a script:

```bash
contribcheck inspect owner/repository#123 --fail-on caution
```

Exit codes are `0` for a completed inspection, `1` for an operational error, and `2` when the configured readiness threshold is reached.

Render a portable GitHub-flavored Markdown report:

```bash
contribcheck inspect owner/repository#123 --markdown
contribcheck inspect owner/repository#123 --markdown --output report.md
```

Markdown reports include the issue title and URL, verdict, check summaries, linked evidence, and next actions. `--markdown` and `--json` cannot be used together. Existing terminal output remains the default.

Inspect several candidates from a text file while preserving input order:

```text
# candidates.txt
sigma67/ytmusicapi#986
https://github.com/plotly/plotly.js/issues/7750
```

```bash
contribcheck batch candidates.txt --actor your-username
contribcheck batch candidates.txt --json --fail-on caution
```

Batch JSON uses a stable top-level object with `schema_version`, ordered `results`, and a `summary` containing total, success, failure, and verdict counts. Each failed item is reported independently instead of discarding successful inspections. Batch concurrency defaults to four and can be changed with `--concurrency`.

Batch exit codes are `0` when processing completes without reaching the configured threshold, `1` when input or processing fails for at least one item, and `2` when a successful report reaches the configured `--fail-on` threshold.

### Scan a Repository

Find candidate issues without collecting links first:

```bash
contribcheck scan owner/repository --label "good first issue" --candidates 12 --limit 5
contribcheck scan https://github.com/owner/repository --actor your-username --json
```

The command inspects up to five recently
updated open issues by default. It skips pull requests, ranks `ready` before
`caution` before `blocked`, and preserves discovery order within each verdict.
It uses the same checks as `inspect` and never writes to GitHub.

`--candidates` sets the inspection budget (maximum 30); discovery is capped at
three GitHub result pages. `--limit` caps displayed successful reports, while
errors and summary counts cover the whole sample. This is a shortlist, not an
exhaustive repository audit. Use a read-only `GITHUB_TOKEN` for larger scans.
An empty scan exits `0`; a discovery or inspection error exits `1` without
discarding any successful inspections. JSON results include the full evidence
for displayed candidates.

### GitHub Enterprise Server

Set the API endpoint with `GITHUB_API_URL`, or override it for one command with `--base-url`:

```bash
export GITHUB_API_URL="https://github.example.com/api/v3"
contribcheck inspect https://github.example.com/team/project/issues/123
contribcheck inspect team/project#123 --base-url https://github.example.com/api/v3
```

The precedence is CLI option, `GITHUB_API_URL`, then `https://api.github.com`. The endpoint must be HTTP or HTTPS and cannot contain credentials, query parameters, or fragments. Tokens are sent only to the configured API endpoint.

## Python SDK

```python
import asyncio

from contribcheck import GitHubClient, IssueAnalyzer


async def main() -> None:
    async with GitHubClient() as client:
        report = await IssueAnalyzer(client).inspect(
            "https://github.com/sigma67/ytmusicapi/issues/986",
            actor="gokul-debugger",
        )
    print(report.status)
    print(report.check("dependencies").summary)


asyncio.run(main())
```

## HTTP API

Install server dependencies from PyPI and start FastAPI:

```bash
pip install 'contribcheck[server]'
contribcheck serve
```

For an editable source checkout, use `pip install -e '.[server]'` instead.

Open `http://127.0.0.1:8000/` for the browser interface or `http://127.0.0.1:8000/docs` for the interactive API documentation. The browser interface sends only the issue reference and optional actor to the local API. It does not accept, store, or log GitHub tokens.

Visit `http://127.0.0.1:8000/demo` to explore illustrative reports without
making a live GitHub request.

### Browser interface

**Redesigned inspector**

![Redesigned ContribCheck inspector with an illustrative report](docs/contribcheck-inspector.jpg)

<details>
<summary>Previous browser interface</summary>

![Previous ContribCheck browser interface](docs/contribcheck-ui.png)

</details>

Call the API directly:

```bash
curl -X POST http://127.0.0.1:8000/v1/inspect \
  -H 'Content-Type: application/json' \
  -d '{
    "url": "https://github.com/sigma67/ytmusicapi/issues/986",
    "actor": "gokul-debugger"
  }'
```

The service accepts an optional `Authorization: Bearer ...` header. It never stores the token.

## MCP for Coding Clients

Install `contribcheck[mcp]` with `pipx` or `pip`. From a source checkout, use
`uv sync --extra mcp` instead. Add a local stdio server in your MCP client's
settings with the absolute path to the installed executable:

```json
{
  "command": "/absolute/path/to/contribcheck",
  "args": ["mcp"]
}
```

The client starts the process and connects over stdin and stdout; there is no
MCP HTTP endpoint to deploy. The server exposes two read-only tools:

| Tool | Example request |
|---|---|
| `check_issue_readiness` | Check `owner/repository#123` and explain what blocks it. |
| `scan_repository` | Find a shortlist in `owner/repository` with the `good first issue` label. |

Both return structured verdicts, linked evidence, and next actions when available.
See the [VS Code and Cursor setup examples](docs/MCP_CLIENTS.md), including
hosted setup.
For deployment details, see [Remote MCP](docs/REMOTE_MCP.md).

### Hosted Streamable HTTP

ContribCheck is also available as a hosted MCP server:

- Endpoint: `https://contribcheck-mcp.onrender.com/mcp`
- Registry name: `io.github.gokul-debugger/contribcheck`
- [Find ContribCheck in the MCP Registry](https://registry.modelcontextprotocol.io/v0.1/servers?search=io.github.gokul-debugger%2Fcontribcheck)

Add the endpoint to a compatible client using the Streamable HTTP transport.
For a new Codex setup:

```bash
codex mcp add contribcheck --url https://contribcheck-mcp.onrender.com/mcp
```

For Claude Code, add the hosted endpoint to your user-level MCP configuration:

```bash
claude mcp add --transport http --scope user contribcheck https://contribcheck-mcp.onrender.com/mcp
claude mcp list
```

The Registry listing helps people discover the server; each client still needs
to connect it. The hosted service keeps its GitHub token server-side. Local
stdio uses `GITHUB_TOKEN` and `GITHUB_API_URL` from its own process. Local stdio
MCP scans accept at most ten candidates; the shared remote service caps scans
at three and applies process-wide call limits and a short result cache.
The public remote service instead requires the hosting secret
`CONTRIBCHECK_MCP_GITHUB_TOKEN`, uses GitHub.com, and ignores environment actor
defaults. Never send a token as a tool argument or in a prompt. Only inspect
repositories whose issue data you are willing to share with your MCP client.

## GitHub Action

The opt-in composite Action writes an inspection to the workflow summary. It
does not comment on issues or change repository state. Install it from the
[GitHub Marketplace](https://github.com/marketplace/actions/contribcheck). The
published `v0.1.4` release can be used directly in a workflow:

```yaml
name: Issue readiness
on:
  issues:
    types: [labeled]
permissions:
  contents: read
  issues: read
jobs:
  inspect:
    if: github.event.label.name == 'good first issue'
    runs-on: ubuntu-latest
    steps:
      - uses: gokul-debugger/contribcheck@v0.1.4
        with:
          reference: ${{ github.event.issue.html_url }}
          token: ${{ github.token }}
```

The optional `actor` input identifies the contributor to check. If omitted,
the CLI uses the workflow's `GITHUB_ACTOR` when available. A failed inspection
fails the step; a blocked verdict is reported in the summary without failing it.

## Feedback

Share a reproducible experience through the
[feedback form](https://github.com/gokul-debugger/contribcheck/issues/new?template=feedback.yml).
Include the interface, version and what you expected to see.

## Docker

```bash
docker build -t contribcheck .
docker run --rm -p 8000:8000 -e GITHUB_TOKEN contribcheck
```

## Development

This repository uses `uv` for reproducible development environments:

```bash
uv sync --all-extras --dev
uv run ruff check .
uv run ruff format --check .
uv run mypy src tests
uv run pytest --cov=contribcheck --cov-report=term-missing
```

Tests use a mocked GitHub transport and do not consume API quota.

## Contributing

Contributions are welcome. Start with the [good first issues](https://github.com/gokul-debugger/contribcheck/issues?q=is%3Aissue%20state%3Aopen%20label%3A%22good%20first%20issue%22) or browse tasks marked [help wanted](https://github.com/gokul-debugger/contribcheck/issues?q=is%3Aissue%20state%3Aopen%20label%3A%22help%20wanted%22).

Read [CONTRIBUTING.md](https://github.com/gokul-debugger/contribcheck/blob/main/CONTRIBUTING.md), comment with a short implementation plan, and wait for confirmation before starting work that changes a public contract.

## Current Limitations

- Comment-claim detection is conservative text matching, not proof of ownership.
- Competing PR detection can miss work that never references the issue.
- Maintainer responsiveness is measured only on the inspected issue in this release.
- Explicit base-branch detection depends on recognizable wording in the issue body.
- Private repositories require a compatible local or self-hosted setup and a token with appropriate read access. Hosted MCP only supports public GitHub data.
- GitHub remains the source of truth; always review linked evidence before acting.

## Roadmap

- Repository-wide maintainer response statistics
- Local clone and development-environment readiness checks
- GitHub App checks embedded directly in issue conversations
- Browser extension for one-click inspection
- Configurable organization policies and output formats

## Citation

If you use ContribCheck in research or a published workflow, cite the software
version used. The archived source snapshot
[0.1.4](https://doi.org/10.5281/zenodo.25598365) is available on
Zenodo. Citation metadata, including the author ORCID, is available in
[CITATION.cff](CITATION.cff).

## License

The current repository source is licensed under the GNU Affero General Public
License v3.0 only (AGPL-3.0-only); see [LICENSE](LICENSE). If you modify this
software and let users interact with it over a network, AGPL-3.0-only requires
you to offer those users the corresponding source code under the license terms.

The previously published ContribCheck 0.1.0 and 0.1.1 releases, including the
[0.1.1 Zenodo snapshot](https://doi.org/10.5281/zenodo.25127566), were released
under MIT. That existing MIT grant remains in effect for those versions; this
change does not revoke permissions already granted.

Copyright (C) 2026 Gokul Krishna.
