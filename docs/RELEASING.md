# Release Process

ContribCheck publishes signed distributions to PyPI through GitHub Trusted Publishing. No PyPI password or long-lived API token is stored in the repository.

## One-time PyPI configuration

Create a pending Trusted Publisher on PyPI with these exact values:

| Field | Value |
|---|---|
| PyPI project name | `contribcheck` |
| GitHub owner | `gokul-debugger` |
| Repository | `contribcheck` |
| Workflow | `publish.yml` |
| Environment | `pypi` |

Create a GitHub environment named `pypi`. Add required-reviewer protection before publishing if the repository plan supports it.

## Release checklist

1. Confirm `main` is clean and CI is passing.
2. Set the same release version in `pyproject.toml` and `src/contribcheck/__init__.py`.
   Choose a version that has not already been published to PyPI.
3. Update `uv.lock` when the project version or dependencies change.
   Update `CHANGELOG.md` with the release notes and confirm that it is included in the source distribution.
4. Confirm the release's license identifier and bundled `LICENSE` file agree.
   The repository's license changed to AGPL-3.0-only after the 0.1.1 release;
   do not replace or overwrite the already-published MIT 0.1.0 or 0.1.1 files.
5. Run the full local quality suite.
6. Build both distributions and inspect their contents.
7. Create an annotated `vX.Y.Z` tag from the intended commit.
8. Publish a GitHub release for that tag.
9. Wait for the `Publish to PyPI` workflow to finish.
10. Verify installation in a clean environment with `pipx install contribcheck`.
    Check `contribcheck --version`, the GitHub latest release, and the PyPI
    project page. README badges and third-party directories may refresh later;
    a stale badge alone is not a reason to republish.

For a release that updates the hosted MCP server, deploy the merged release
commit and verify MCP initialization, tool discovery, and successful live calls
to both tools before publishing the matching Registry manifest. Do not publish
the candidate manifest against an older deployed server.

The workflow refuses to publish when the release tag and package metadata versions differ. PyPI does not permit replacing an uploaded version, so publish only from a reviewed commit.
