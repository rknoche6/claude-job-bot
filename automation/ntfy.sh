#!/usr/bin/env bash
# Push a notification to your phone via ntfy.sh. The topic name is in automation/ntfy_topic (gitignored).
# Usage: automation/ntfy.sh <priority: low|default|high|urgent> "<title>" "<message>" [click-url]
set -euo pipefail
cd "$(dirname "$0")"
topic=$(cat ntfy_topic)
priority=${1:-default}
title=${2:-Job search}
message=${3:-}
click=${4:-}
args=(-s -o /dev/null -w '%{http_code}' -H "Title: $title" -H "Priority: $priority" -H "Tags: briefcase")
[ -n "$click" ] && args+=(-H "Click: $click")
code=$(curl "${args[@]}" -d "$message" "https://ntfy.sh/$topic")
echo "ntfy $code"
