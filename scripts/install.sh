#!/usr/bin/env sh
set -eu

REPO_BASE="https://raw.githubusercontent.com/trent112/antigravity-usage-statusline/main"
PLUGIN_DIR="$HOME/.gemini/config/plugins/usage-statusline"
SETTINGS_DIR="$HOME/.gemini/antigravity-cli"
SETTINGS_PATH="$SETTINGS_DIR/settings.json"

FILES="
plugin.json
assets/logo.svg
scripts/usage_statusline.py
skills/usage-statusline/SKILL.md
LICENSE
README.md
README.zh-CN.md
"

if command -v python3 >/dev/null 2>&1; then
  PYTHON_CMD="python3"
elif command -v python >/dev/null 2>&1 && python -c "import sys; raise SystemExit(0 if sys.version_info[0] == 3 else 1)" >/dev/null 2>&1; then
  PYTHON_CMD="python"
else
  echo "Error: Python 3 is required but was not found on PATH." >&2
  exit 1
fi

SCRIPT_DIR=""
if [ -n "${0:-}" ] && [ -f "$0" ]; then
  SCRIPT_DIR=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)
fi

LOCAL_ROOT=""
if [ -n "$SCRIPT_DIR" ]; then
  CANDIDATE_ROOT=$(dirname -- "$SCRIPT_DIR")
  if [ -f "$CANDIDATE_ROOT/plugin.json" ] && [ -f "$CANDIDATE_ROOT/scripts/usage_statusline.py" ]; then
    LOCAL_ROOT="$CANDIDATE_ROOT"
  fi
fi

download_file() {
  url="$1"
  dest="$2"
  if command -v curl >/dev/null 2>&1; then
    curl -fsSL "$url" -o "$dest"
  elif command -v wget >/dev/null 2>&1; then
    wget -qO "$dest" "$url"
  else
    echo "Error: curl or wget is required for remote installation." >&2
    exit 1
  fi
}

mkdir -p "$PLUGIN_DIR"
TARGET_ABS=$(CDPATH= cd -- "$PLUGIN_DIR" && pwd)

if [ "$LOCAL_ROOT" != "$TARGET_ABS" ]; then
  for rel in $FILES; do
    dest="$PLUGIN_DIR/$rel"
    mkdir -p "$(dirname -- "$dest")"
    if [ -n "$LOCAL_ROOT" ] && [ -f "$LOCAL_ROOT/$rel" ]; then
      cp "$LOCAL_ROOT/$rel" "$dest"
    else
      download_file "$REPO_BASE/$rel" "$dest"
    fi
  done
fi

chmod +x "$PLUGIN_DIR/scripts/usage_statusline.py"
mkdir -p "$SETTINGS_DIR"

if [ -f "$SETTINGS_PATH" ]; then
  cp "$SETTINGS_PATH" "$SETTINGS_PATH.bak"
fi

STATUS_CMD="$PYTHON_CMD $PLUGIN_DIR/scripts/usage_statusline.py"

"$PYTHON_CMD" - "$SETTINGS_PATH" "$STATUS_CMD" <<'PY'
import json
import sys
from pathlib import Path

settings_path = Path(sys.argv[1])
status_cmd = sys.argv[2]

data = {}
if settings_path.exists():
    raw = settings_path.read_text(encoding="utf-8-sig").strip()
    if raw:
        loaded = json.loads(raw)
        if not isinstance(loaded, dict):
            raise SystemExit("settings.json root must be a JSON object")
        data = loaded

existing_sl = data.get("statusLine")
padding = existing_sl.get("padding") if isinstance(existing_sl, dict) and "padding" in existing_sl else None
stack_with_default = (
    existing_sl.get("stack_with_default")
    if isinstance(existing_sl, dict) and isinstance(existing_sl.get("stack_with_default"), bool)
    else True
)

sl = {
    "type": "command",
    "command": status_cmd,
    "enabled": True,
    "stack_with_default": stack_with_default,
}
if padding is not None:
    sl["padding"] = padding

data["statusLine"] = sl
settings_path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
PY

echo "[usage-statusline] Installed to: $PLUGIN_DIR"
echo "[usage-statusline] Updated settings: $SETTINGS_PATH"
echo "[usage-statusline] Restart Antigravity CLI (or run /statusline on) to activate."
