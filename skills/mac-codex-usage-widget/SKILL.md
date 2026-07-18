---
name: mac-codex-usage-widget
description: Install, update, start, stop, or uninstall a Mac desktop Codex usage widget that auto-refreshes weekly remaining capacity and reset time, estimates today's active Codex duration, shows today's weekly-limit consumption, and charts a five-day usage trend. Use when the user asks for a Mac Codex or ChatGPT agentic-usage widget, desktop quota card, daily duration or consumption, weekly usage display, usage trend, or wants to manage the installed widget.
---

# Mac Codex Usage Widget

Use the bundled scripts to manage a native, local-only macOS widget. Explain that it reflects the latest Codex/agentic rate-limit state recorded by the official Codex client, not every ChatGPT feature.

## Install or update

Run:

```sh
bash "$SKILL_DIR/scripts/install_widget.sh"
```

The script installs `~/Applications/Codex Usage Widget.app`, creates a desktop app icon, installs a per-user LaunchAgent, and starts the floating widget. Request approval because it writes outside the workspace and launches a GUI app.

## Uninstall

Run:

```sh
bash "$SKILL_DIR/scripts/uninstall_widget.sh"
```

This stops the LaunchAgent and moves the app and LaunchAgent to the Trash when possible. Request approval first.

## Data and safety

- Read only `~/.codex/sessions/**/*.jsonl`.
- Never read or expose `auth.json`, access tokens, account identifiers, prompts, or response content.
- Parse only `payload.rate_limits` from `event_msg` / `token_count` records.
- Display the roughly 10,080-minute window as the weekly view and show its reset time.
- Derive the five-day trend from positive day-by-day changes in weekly `used_percent` snapshots; handle a reset by starting from the new percentage.
- Render the five-day trend as a green curve matching the weekly remaining-capacity accent.
- Estimate today's active duration from gaps between local weekly-limit snapshots, counting at most five minutes per continuous gap and labeling the result as an estimate.
- Show today's consumption as the daily increase in weekly-limit percentage points, not tokens or currency.
- Mark data stale when the newest matching record is older than 30 minutes.
- Do not claim the value covers images, voice, uploads, or all ChatGPT model limits.

## Verify

After installation, confirm the application and LaunchAgent exist and run the bundled parser check:

```sh
python3 "$HOME/Applications/Codex Usage Widget.app/Contents/Resources/widget.py" --print
```

Return only the sanitized weekly percentage, reset time, estimated daily duration, daily consumption, five-day trend, and freshness.
