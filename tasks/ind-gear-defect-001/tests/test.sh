#!/usr/bin/env bash
set -euo pipefail
here="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
out="${VLE_LOG_DIR:-/logs/verifier}"
workspace="${VLE_WORKSPACE_DIR:-/workspace}"
mkdir -p "$out"
"${VLE_PYTHON:-python3}" -I "$here/evaluate.py" \
    --gt "$here/gt.json" --pred "$workspace/answer.json" \
    --reward "$out/reward.txt" --report "$out/report.json"
