from __future__ import annotations

import json
import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is required")
@pytest.mark.parametrize("actor", ["", "octocat"])
def test_action_writes_summary(tmp_path: Path, actor: str) -> None:
    executable = tmp_path / "contribcheck"
    executable.write_text(
        "#!/usr/bin/env python3\n"
        "import pathlib, sys\n"
        "assert sys.argv[1:3] == ['inspect', 'owner/repo#7']\n"
        "assert '--markdown' in sys.argv\n"
        f"assert ('--actor' in sys.argv) == {bool(actor)!r}\n"
        "pathlib.Path(sys.argv[sys.argv.index('--output') + 1]).write_text('Report\\n')\n",
        encoding="utf-8",
    )
    executable.chmod(0o755)
    summary = tmp_path / "summary"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "CC_REFERENCE": "owner/repo#7",
        "CC_ACTOR": actor,
        "GITHUB_STEP_SUMMARY": str(summary),
        "RUNNER_TEMP": str(tmp_path),
    }
    subprocess.run(["bash", str(ROOT / "scripts/action-report.sh")], env=env, check=True)
    assert summary.read_text(encoding="utf-8") == "Report\n"


@pytest.mark.skipif(shutil.which("bash") is None, reason="bash is required")
def test_action_propagates_inspection_failure(tmp_path: Path) -> None:
    executable = tmp_path / "contribcheck"
    executable.write_text("#!/bin/sh\nexit 1\n", encoding="utf-8")
    executable.chmod(0o755)
    summary = tmp_path / "summary"
    env = {
        **os.environ,
        "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}",
        "CC_REFERENCE": "owner/repo#7",
        "CC_ACTOR": "",
        "GITHUB_STEP_SUMMARY": str(summary),
        "RUNNER_TEMP": str(tmp_path),
    }
    result = subprocess.run(["bash", str(ROOT / "scripts/action-report.sh")], env=env, check=False)
    assert result.returncode == 1
    assert not summary.exists()


def test_mcp_examples_are_valid_json() -> None:
    guide = (ROOT / "docs/MCP_CLIENTS.md").read_text(encoding="utf-8")
    blocks = [part.split("```", 1)[0] for part in guide.split("```json\n")[1:]]
    vscode, cursor = (json.loads(block) for block in blocks)
    for entry in (vscode["servers"]["contribcheck"], cursor["mcpServers"]["contribcheck"]):
        assert entry["command"] == "/path/to/contribcheck"
        assert entry["args"] == ["mcp"]
