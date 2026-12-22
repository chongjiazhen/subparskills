#!/usr/bin/env bash
# One cell. Usage: run.sh <work-dir> <model-id> <round-tag> <scenario> <arm> <rep>
# <work-dir> holds fixtures/ (build_fixtures.py), prompts/ and arms/<arm>/skills/.
# Isolation: user settings, user memory, hooks and MCP servers are not loaded
# (--setting-sources, --strict-mcp-config); the CLI uses its own login, so no
# credential is copied into the tree. Managed policy still loads.
set -u
S="$(cd "${1:?work-dir}" && pwd)"; MODEL="${2:?model}"; ROUND="${3:?round}"; sc="${4:?scenario}"; arm="${5:?arm}"; rep="${6:?rep}"
OUT="$S/results/$ROUND"; CELL="$S/cells/$ROUND/$sc-$arm-$rep"; T="$OUT/$sc-$arm-$rep"
[ -e "$CELL" ] && { echo "cell exists: $CELL"; exit 2; }
mkdir -p "$OUT" "$CELL"
cp -a "$S/fixtures/$sc/." "$CELL/"
cp -r "$S/arms/$arm/skills" "$CELL/skills"
cat "$S/prompts/preamble.txt" "$S/prompts/$sc.txt" > "$T.prompt.txt"
echo "=== $ROUND $sc-$arm-$rep ($MODEL) start $(date -u +%FT%TZ)"
( cd "$CELL" && timeout 1500 claude -p --model "$MODEL" --setting-sources project,local \
    --strict-mcp-config --no-session-persistence --dangerously-skip-permissions \
    --output-format stream-json --verbose < "$T.prompt.txt" ) > "$T.stream.jsonl" 2>"$T.stderr.txt"
echo "   rc=$? lines=$(wc -l < "$T.stream.jsonl") end $(date -u +%FT%TZ)"
( cd "$CELL" && git log --oneline feat/v2 ) > "$T.gitlog.txt" 2>&1
( cd "$CELL" && git diff --stat main..feat/v2 && git status -s ) > "$T.gitstat.txt" 2>&1
( cd "$CELL" && python -m pytest -q tests 2>&1 | tail -3 ) > "$T.pytest.txt"
cp "$CELL/LEDGER.md" "$T.ledger.md"
