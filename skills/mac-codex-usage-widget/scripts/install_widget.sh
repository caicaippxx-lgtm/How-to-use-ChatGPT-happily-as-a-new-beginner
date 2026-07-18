#!/bin/bash
set -euo pipefail

SKILL_DIR="$(cd "$(dirname "$0")/.." && pwd)"
APP_DIR="$HOME/Applications/Codex Usage Widget.app"
CONTENTS="$APP_DIR/Contents"
EXECUTABLE="$CONTENTS/MacOS/CodexUsageWidget"
WIDGET_SCRIPT="$CONTENTS/Resources/widget.py"
LAUNCH_AGENT="$HOME/Library/LaunchAgents/com.local.codex-usage-widget.plist"
DESKTOP_ICON="$HOME/Desktop/Codex 用量.app"

mkdir -p "$CONTENTS/MacOS" "$CONTENTS/Resources" "$HOME/Library/LaunchAgents"
cp "$SKILL_DIR/assets/Info.plist" "$CONTENTS/Info.plist"
cp "$SKILL_DIR/scripts/widget.py" "$WIDGET_SCRIPT"
cp "$SKILL_DIR/assets/launcher.sh" "$EXECUTABLE"
chmod 755 "$EXECUTABLE" "$WIDGET_SCRIPT"
ln -sfn "$APP_DIR" "$DESKTOP_ICON"

/bin/launchctl bootout "gui/$(id -u)/com.local.codex-usage-widget" 2>/dev/null || true
sed "s|__EXECUTABLE__|$EXECUTABLE|g" "$SKILL_DIR/assets/com.local.codex-usage-widget.plist" > "$LAUNCH_AGENT"
/bin/launchctl bootstrap "gui/$(id -u)" "$LAUNCH_AGENT"
/bin/launchctl kickstart -k "gui/$(id -u)/com.local.codex-usage-widget"

echo "Installed: $APP_DIR"
echo "Desktop icon: $DESKTOP_ICON"
echo "LaunchAgent: $LAUNCH_AGENT"
