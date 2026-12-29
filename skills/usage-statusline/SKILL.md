---
name: usage-statusline
description: Manage, troubleshoot, or customize the Antigravity CLI bottom usage quota status line plugin.
---

# Usage Statusline Plugin

This plugin provides a persistent bottom status line script (`scripts/usage_statusline.py`) wired into `~/.gemini/antigravity-cli/settings.json` via `statusLine`.

## How It Works

- Whenever the Antigravity CLI updates session state (at most every 300ms), it pipes the live JSON payload (including `quota`, `plan_tier`, `context_window`, and `terminal_width`) to `scripts/usage_statusline.py` on `stdin`.
- The script renders remaining model quota percentages, reset countdowns, optional mini progress bars, context window remaining %, and the refresh timestamp (`↻HH:MM:SS`).
- Output automatically adapts across 4 responsive width tiers based on `terminal_width - 2` (Wide with mini progress bars → Standard → Compact short labels & `HH:MM` → Ultra-compact without context %), with ANSI-safe truncation as a final fallback.
- Last-seen quota values are cached locally under `~/.gemini/antigravity-cli/plugin_data/usage-statusline/quota_cache.json` so startup or empty-quota states still display recent quota (`[<Tier>~]`).

## Common Commands

- **Toggle status line in TUI**: `/statusline`
- **Enable / Disable**: `/statusline on` or `/statusline off`
- **Force backend quota refresh**: `/usage` (or `/quota`)
- **Revert to built-in status line only**: `/statusline delete`

## Customization

- Config file: `~/.gemini/antigravity-cli/settings.json` under `"statusLine"`:
  - `"stack_with_default": true` renders the usage bar below the default status line; set to `false` to replace the default line.
  - `"padding": 0` controls blank lines above the status line.
- Renderer script: `~/.gemini/config/plugins/usage-statusline/scripts/usage_statusline.py` (always exits `0` within <100ms to prevent the CLI's 30-failure auto-disable).
