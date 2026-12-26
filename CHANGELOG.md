# Changelog

## Unreleased

## 0.1.5 - 2026-12-26

### Improved

- Expand MCP tool and argument descriptions with accepted references, examples,
  actor behavior, label filters, ranking, and mode-specific scan limits.
- Add regression coverage for the local stdio and hosted HTTP tool schemas.

### Packaging

- Include the README logo asset in source distributions.

## 0.1.4 - 2026-12-20

### Added

- Add a project icon and website metadata for the MCP Registry listing.
- Link the project website, interactive demo, and Adriva Digital page from
  package metadata and the README.

## 0.1.3

### Changed

- Refresh the browser inspector with a responsive workspace and clearer
  evidence and next-action views.

### Added

- Add an opt-in GitHub Action that writes issue readiness reports to workflow
  summaries.
- Add an illustrative browser report explorer and a user feedback issue form.
- Add MCP setup examples for VS Code and Cursor.
- Add descriptions for every argument of both MCP tools.
- Add a Streamable HTTP MCP server for read-only issue checks and repository scans.
- Require a dedicated server-side GitHub token in public MCP mode, and bound
  remote request rates, cached reports, and scan candidates.
- Validate allowed public hostnames for the hosted MCP service.

## 0.1.2 - 2026-12-17

### Added

- Add a local stdio MCP server with read-only tools for issue inspection and
  repository scanning, available through the optional `mcp` extra.
- Add a read-only `scan` command that ranks a bounded sample of open repository
  issues using the existing readiness checks. Supports label filters, terminal
  and JSON reports, and partial inspection failures.

### Licensing

- License new source revisions under GNU Affero General Public License v3.0
  only (AGPL-3.0-only). Previously published 0.1.0 and 0.1.1 releases remain
  available under MIT; no previously granted rights are revoked.

## 0.1.1 - 2026-11-18

### Fixed

- Normalize right curly apostrophes (U+2019) before matching explicit work claims.
  Comments such as "I'd like to take this one" and "I'm working on this" are now
  recognized when typed using smart punctuation. Previously, an existing claim
  could be missed. See [PR #11](https://github.com/gokul-debugger/contribcheck/pull/11).
- Add regression coverage that keeps ownership questions, offers to help with
  tests, and quoted claims from being treated as explicit work claims.

No CLI, API, configuration, or dependency changes are required to use this fix.
