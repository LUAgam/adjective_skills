#!/usr/bin/env bash
set -euo pipefail

if [[ $# -lt 2 ]]; then
  cat >&2 <<'USAGE'
Usage:
  run_explicit_resume_test.sh STEP1_PROMPT_FILE STEP2_PROMPT_FILE [NEXT_PROMPT_FILE ...]

Environment:
  WORKDIR        Working directory for the initial codex exec run. Default: current directory.
  OUT_DIR        Directory for outputs/logs. Default: /tmp/codex-explicit-resume-test
  CODEX_PROFILE Optional Codex profile. Default: empty, so no --profile is used.

Behavior:
  1. Run STEP1_PROMPT_FILE with codex exec.
  2. Extract the explicit session id from step1.err.
  3. Resume the same session id for each following prompt file.
USAGE
  exit 2
fi

WORKDIR="${WORKDIR:-$(pwd)}"
OUT_DIR="${OUT_DIR:-/tmp/codex-explicit-resume-test}"
CODEX_PROFILE="${CODEX_PROFILE:-}"

mkdir -p "$OUT_DIR"

CODEX_BASE=(codex exec)
if [[ -n "$CODEX_PROFILE" ]]; then
  CODEX_BASE+=(--profile "$CODEX_PROFILE")
fi

STEP1_PROMPT="$1"
shift

"${CODEX_BASE[@]}" \
  --dangerously-bypass-approvals-and-sandbox \
  -C "$WORKDIR" \
  -o "$OUT_DIR/step1.out" \
  - < "$STEP1_PROMPT" 2>"$OUT_DIR/step1.err"

SESSION_ID="$(sed -n 's/^session id: //p' "$OUT_DIR/step1.err" | tail -n 1)"
if [[ -z "$SESSION_ID" ]]; then
  echo "Failed to extract session id from $OUT_DIR/step1.err" >&2
  exit 1
fi
printf '%s\n' "$SESSION_ID" > "$OUT_DIR/session_id.txt"

step=2
for prompt_file in "$@"; do
  "${CODEX_BASE[@]}" resume "$SESSION_ID" \
    --dangerously-bypass-approvals-and-sandbox \
    -o "$OUT_DIR/step${step}.out" \
    - < "$prompt_file" 2>"$OUT_DIR/step${step}.err"
  step=$((step + 1))
done

cat <<REPORT
Codex explicit-session resume test complete.
Session id: $SESSION_ID
Output dir: $OUT_DIR
Steps written: $((step - 1))

Review:
- $OUT_DIR/session_id.txt
- $OUT_DIR/step*.out
- $OUT_DIR/step*.err
REPORT
