#!/bin/bash
set -euo pipefail

APP_DIR="$HOME/Applications/Codex Usage Widget.app"
LAUNCH_AGENT="$HOME/Library/LaunchAgents/com.local.codex-usage-widget.plist"
DESKTOP_ICON="$HOME/Desktop/Codex 用量.app"
STAMP="$(date +%Y%m%d-%H%M%S)"

/bin/launchctl bootout "gui/$(id -u)/com.local.codex-usage-widget" 2>/dev/null || true
mkdir -p "$HOME/.Trash"
if [ -e "$APP_DIR" ]; then mv "$APP_DIR" "$HOME/.Trash/Codex Usage Widget-$STAMP.app"; fi
if [ -e "$LAUNCH_AGENT" ]; then mv "$LAUNCH_AGENT" "$HOME/.Trash/com.local.codex-usage-widget-$STAMP.plist"; fi
if [ -L "$DESKTOP_ICON" ]; then mv "$DESKTOP_ICON" "$HOME/.Trash/Codex 用量-$STAMP.app"; fi
echo "Uninstalled to Trash."
