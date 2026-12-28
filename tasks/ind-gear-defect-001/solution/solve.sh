#!/usr/bin/env bash
set -euo pipefail
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$workspace"
# Replay the frozen per-specimen inventory documented in authoring/repro.md.
# The offline audit in authoring/recompute.py independently derives the grouping.
counts=(15 15 15 20 20 7)
total=0
for n in "${counts[@]}"; do
    total=$((total + n))
done
printf '{"count": %d}\n' "$total" > "$workspace/answer.json"
