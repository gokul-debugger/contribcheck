#!/usr/bin/env bash
set -euo pipefail

: "${CC_REFERENCE:?Set an issue reference}"
: "${GITHUB_STEP_SUMMARY:?Run this script in a GitHub Actions step}"
: "${RUNNER_TEMP:?Set the runner temporary directory}"

report="$(mktemp "$RUNNER_TEMP/contribcheck.XXXXXX")"
trap 'rm -f "$report"' EXIT

if [[ -n "${CC_ACTOR:-}" ]]; then
  contribcheck inspect "$CC_REFERENCE" --actor "$CC_ACTOR" --markdown --output "$report"
else
  contribcheck inspect "$CC_REFERENCE" --markdown --output "$report"
fi
cat "$report" >> "$GITHUB_STEP_SUMMARY"
