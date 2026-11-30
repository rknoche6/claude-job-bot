#!/usr/bin/env bash
# Manages the launchd job that starts automation/run.sh on this Mac.
# Usage: automation/schedule.sh install|pause|resume|status|uninstall|print
#   install    write the plist (runs at 00:15 and every 3 hours after) and load it
#   pause      stop scheduling, keep the plist
#   resume     start scheduling again
#   status     show whether the job is loaded and when it last ran
#   uninstall  unload the job and delete the plist
#   print      print the plist without installing it
# Change the hours with JOBBOT_HOURS, e.g. JOBBOT_HOURS="9 13 17" automation/schedule.sh install
set -euo pipefail
repo="$(cd "$(dirname "$0")/.." && pwd)"
label="com.jobbot.$(basename "$repo" | tr -c 'A-Za-z0-9\n' '-')"
plist="$HOME/Library/LaunchAgents/$label.plist"
domain="gui/$(id -u)"
hours=${JOBBOT_HOURS:-"0 3 6 9 12 15 18 21"}

render() {
  echo '<?xml version="1.0" encoding="UTF-8"?>'
  echo '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
  echo '<plist version="1.0"><dict>'
  echo "  <key>Label</key><string>$label</string>"
  echo "  <key>ProgramArguments</key><array><string>/bin/bash</string><string>$repo/automation/run.sh</string></array>"
  echo '  <key>StartCalendarInterval</key><array>'
  for h in $hours; do
    echo "    <dict><key>Hour</key><integer>$h</integer><key>Minute</key><integer>15</integer></dict>"
  done
  echo '  </array>'
  echo "  <key>StandardOutPath</key><string>$repo/automation/logs/launchd.out</string>"
  echo "  <key>StandardErrorPath</key><string>$repo/automation/logs/launchd.err</string>"
  echo '</dict></plist>'
}

case "${1:-}" in
  print) render ;;
  install)
    mkdir -p "$repo/automation/logs" "$HOME/Library/LaunchAgents"
    launchctl bootout "$domain/$label" 2>/dev/null || true
    render > "$plist"
    launchctl enable "$domain/$label"
    launchctl bootstrap "$domain" "$plist"
    echo "installed $label (hours: $hours, minute 15)" ;;
  pause)
    launchctl bootout "$domain/$label" 2>/dev/null || true
    launchctl disable "$domain/$label"
    echo "paused $label (plist kept)" ;;
  resume)
    launchctl enable "$domain/$label"
    launchctl bootstrap "$domain" "$plist"
    echo "resumed $label" ;;
  status)
    launchctl print "$domain/$label" 2>/dev/null | grep -E "state =|last exit code|runs =" || echo "$label is not loaded"
    ls -t "$repo/automation/logs/"*.log 2>/dev/null | head -3 ;;
  uninstall)
    launchctl bootout "$domain/$label" 2>/dev/null || true
    rm -f "$plist"
    echo "removed $label" ;;
  *) sed -n '2,10p' "$0"; exit 2 ;;
esac
