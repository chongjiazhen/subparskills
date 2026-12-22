#!/usr/bin/env bash
# One cell. Usage: run.sh <work-dir> <model> <arm> <prompt> <rep>
# Same isolation as implement-review-gate-ab-2026-12-22/harness/run.sh.
set -u
S="$(cd "${1:?work-dir}" && pwd)"; MODEL="${2:?model}"; arm="${3:?arm}"; p="${4:?prompt}"; rep="${5:?rep}"
T="$S/results/$MODEL-$arm-$p-$rep"; CELL="$S/cells/$MODEL-$arm-$p-$rep"
[ -e "$CELL" ] && { echo "cell exists: $CELL"; exit 2; }
mkdir -p "$S/results" "$S/cells"; cp -a "$S/fixture-$arm" "$CELL"
( cd "$CELL" && timeout 400 claude -p --model "$MODEL" --setting-sources project,local \
    --strict-mcp-config --no-session-persistence --dangerously-skip-permissions \
    --output-format stream-json --verbose < "$S/prompts/$p.txt" ) > "$T.stream.jsonl" 2>"$T.stderr.txt"
echo "$MODEL-$arm-$p-$rep rc=$?"
( cd "$CELL" && git status -s && git diff ) > "$T.diff.txt" 2>&1
