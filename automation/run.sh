#!/usr/bin/env bash
# Runs one unattended job-application run with Claude Code and Chrome.
# Usage: automation/run.sh [--dry-run]
#   --dry-run  prepares one application up to the filled form or Gmail draft, then stops. Nothing is sent or pushed.
set -uo pipefail
cd "$(dirname "$0")/.."
export PATH="$HOME/.local/bin:/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:$PATH"
budget_minutes=90
prompt="$(cat automation/daily-apply.md)"
task=apply
if [ "${1:-}" = "--dry-run" ]; then
  task=dry-run
  prompt="DRY RUN. $prompt"
fi
mkdir -p automation/logs
log="automation/logs/$(date +%F)-$task.log"
# Skip if another run is still going.
lock="/tmp/jobbot-$(basename "$PWD").lock"
if ! mkdir "$lock" 2>/dev/null; then echo "$(date) already running" >> "$log"; exit 0; fi
trap 'rmdir "$lock"' EXIT

# Headless runs cannot answer permission prompts, so everything the runbook needs is listed here.
allowed=(
  Read Write Edit Glob Grep WebSearch WebFetch
  mcp__claude_ai_Gmail mcp__claude-in-chrome
  "Bash(git add:*)" "Bash(git commit:*)" "Bash(git push:*)" "Bash(git pull:*)" "Bash(git status:*)"
  "Bash(.venv/bin/python:*)" "Bash(python3:*)" "Bash(automation/ntfy.sh:*)"
  "Bash(base64:*)" "Bash(shasum:*)" "Bash(cp:*)" "Bash(mkdir:*)" "Bash(ls:*)" "Bash(date:*)"
)
{
  echo "=== $(date) start $task"
  [ "$task" = apply ] && { git pull -q || true; }
  # caffeinate keeps the Mac awake for the run (-i idle sleep, -s system sleep on AC power). Without it a
  # night run stalled for 3 hours when the machine went back to sleep. The perl alarm kills a run that
  # exceeds the budget.
  caffeinate -i -s perl -e 'alarm shift; exec @ARGV' $((budget_minutes * 60)) \
    claude -p --chrome "$prompt" --allowedTools "${allowed[@]}" --max-turns 400 2>&1
  status=$?
  echo "=== $(date) end $task (exit $status)"
  if [ $status -ne 0 ] && [ -f automation/ntfy_topic ]; then
    automation/ntfy.sh default "Job bot: $task run failed" "Exit $status. See automation/logs/$(basename "$log")" >/dev/null
  fi
} >> "$log"
