# antigravity-usage-statusline

[English](README.md) | [简体中文](README.zh-CN.md)

A lightweight, zero-dependency status line plugin for **Antigravity CLI** (`agy`) that persistently displays live model usage quota, reset countdowns, context window remaining percentage, and refresh timestamp at the bottom of your terminal.

## Preview

The renderer automatically fits the output to your terminal width (`terminal_width - 2`) across 4 responsive tiers:

```text
# Wide (>= ~135 cols, with mini progress bars)
[Pro] Claude/GPT 5h:████ 98%(4h12m) W:███░ 76%(5d3h) | Gemini 5h:████ 100% | Ctx:84% | ↻10:52:18

# Standard (~100-135 cols)
[Pro] Claude/GPT 5h:98%(4h12m) W:76%(5d3h) | Gemini 5h:100% | Ctx:84% | ↻10:52:18

# Compact (~70-100 cols)
[Pro] 3P 5h:98%(4h12m) W:76%(5d3h) | Gem 5h:100% | Ctx:84% | ↻10:52

# Ultra-compact (< ~70 cols, drops Ctx, falls back to ANSI-safe truncation)
[Pro] 3P 5h:98%(4h12m) W:76%(5d3h) | Gem 5h:100% | ↻10:52
```

When startup or an empty-quota payload is received, the plugin falls back to the last cached quota and marks the tier badge with `~` (e.g. `[Pro~]`).

## Features

- **Zero external dependencies**: Pure Python 3 standard library (`json`, `os`, `re`, `sys`, `time`, `datetime`, `pathlib`).
- **4-tier responsive layout**: Adapts smoothly from wide terminals (with 4-block mini bars `████`) down to narrow splits, with ANSI-safe `…` truncation as a final guard.
- **Color-coded quota thresholds**:
  - **Green** (`>= 50%`)
  - **Yellow** (`20% – 49.9%`)
  - **Bold Red** (`< 20%`)
- **Smart bucket grouping & ordering**: Groups quotas by model family (`Claude/GPT`, `Gemini`, `Claude`, `GPT`, etc.) and sorts windows (`5h`, `W`, `D`, `M`). Hides noisy `<1m` countdowns when a bucket is at `100%`.
- **Local atomic quota cache**: Stores last-seen quota in `~/.gemini/antigravity-cli/plugin_data/usage-statusline/quota_cache.json` via atomic file replacement so restarts stay informative.
- **Fail-safe execution**: Always exits `0` cleanly even on malformed input, preventing Antigravity CLI's auto-disable threshold.
- **Bundled Skill**: Includes `skills/usage-statusline/SKILL.md` so the agent knows how to manage and troubleshoot the status line.

## Requirements

- [Antigravity CLI](https://antigravity.google/) (`agy`)
- Python 3.9+

## Quick Install

### Option A — One-line installer (recommended)

**Windows (PowerShell):**

```powershell
irm https://raw.githubusercontent.com/trent112/antigravity-usage-statusline/main/scripts/install.ps1 | iex
```

**macOS / Linux / WSL (sh / bash / zsh):**

```bash
curl -fsSL https://raw.githubusercontent.com/trent112/antigravity-usage-statusline/main/scripts/install.sh | sh
```

The installer copies the plugin into `~/.gemini/config/plugins/usage-statusline/` and safely merges `"statusLine"` into `~/.gemini/antigravity-cli/settings.json` (creating a `.bak` backup first).

### Option B — Manual install

1. Clone this repository into your global Antigravity plugins directory:

   ```bash
   git clone https://github.com/trent112/antigravity-usage-statusline.git ~/.gemini/config/plugins/usage-statusline
   ```

   On Windows PowerShell:

   ```powershell
   git clone https://github.com/trent112/antigravity-usage-statusline.git "$env:USERPROFILE\.gemini\config\plugins\usage-statusline"
   ```

2. Run the local installer script (`./scripts/install.sh` or `.\scripts\install.ps1`), or add `"statusLine"` to `~/.gemini/antigravity-cli/settings.json` manually:

   ```json
   {
     "statusLine": {
       "type": "command",
       "command": "python3 ~/.gemini/config/plugins/usage-statusline/scripts/usage_statusline.py",
       "enabled": true,
       "stack_with_default": true
     }
   }
   ```

   > On Windows, replace `python3 ~/.gemini/...` with `python C:\\Users\\<you>\\.gemini\\config\\plugins\\usage-statusline\\scripts\\usage_statusline.py`.

3. Restart `agy` or run `/statusline on` inside an active session.

## TUI Commands

Inside Antigravity CLI:

| Command | Action |
| :--- | :--- |
| `/statusline` | Toggle status line visibility |
| `/statusline on` / `/statusline off` | Enable or disable the custom status line |
| `/usage` (or `/quota`) | Force a backend quota refresh |
| `/statusline delete` | Remove custom status line and revert to built-in default |

## Configuration

Edit `"statusLine"` in `~/.gemini/antigravity-cli/settings.json`:

- `"stack_with_default"` (`bool`, default `true`): Render below the built-in status line (`true`), or replace it entirely (`false`).
- `"padding"` (`int`, optional): Number of blank lines above the status line (e.g. `0`).
- `"enabled"` (`bool`): Toggle the custom status line without removing the config.

## How It Works

1. Whenever Antigravity CLI updates session state (throttled to at most every 300ms), it pipes a JSON payload on `stdin` containing `quota`, `plan_tier`, `context_window`, and `terminal_width`.
2. `scripts/usage_statusline.py` parses the payload, caches valid `quota` snapshots, formats grouped model buckets and countdowns, selects the widest tier fitting `terminal_width - 2`, and prints a single ANSI-colored line.

You can test the script locally with a sample payload:

```bash
echo '{"plan_tier":"Google AI Pro","terminal_width":140,"context_window":{"remaining_percentage":84},"quota":{"claude-5h":{"remaining_fraction":0.98,"reset_in_seconds":15120},"gemini-5h":{"remaining_fraction":1.0,"reset_in_seconds":10}}}' | python3 scripts/usage_statusline.py
```

## Uninstall

1. Run `/statusline delete` in Antigravity CLI (or remove `"statusLine"` from `~/.gemini/antigravity-cli/settings.json`).
2. Delete `~/.gemini/config/plugins/usage-statusline/` and `~/.gemini/antigravity-cli/plugin_data/usage-statusline/`.

## License

[MIT](LICENSE)
