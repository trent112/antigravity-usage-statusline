#Requires -Version 5.1
Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

$RepoBase = 'https://raw.githubusercontent.com/trent112/antigravity-usage-statusline/main'
$PluginDir = Join-Path $env:USERPROFILE '.gemini\config\plugins\usage-statusline'
$SettingsDir = Join-Path $env:USERPROFILE '.gemini\antigravity-cli'
$SettingsPath = Join-Path $SettingsDir 'settings.json'

$Files = @(
    'plugin.json',
    'assets/logo.svg',
    'scripts/usage_statusline.py',
    'skills/usage-statusline/SKILL.md',
    'LICENSE',
    'README.md',
    'README.zh-CN.md'
)

function Resolve-PythonCommand {
    foreach ($candidate in @('python', 'python3')) {
        $cmd = Get-Command $candidate -ErrorAction SilentlyContinue
        if ($cmd) {
            try {
                $ver = & $cmd.Source -c "import sys; print(sys.version_info[0])" 2>$null
                if ($LASTEXITCODE -eq 0 -and $ver -eq '3') {
                    return $candidate
                }
            } catch {}
        }
    }
    $pyCmd = Get-Command 'py' -ErrorAction SilentlyContinue
    if ($pyCmd) {
        try {
            $ver = & $pyCmd.Source -3 -c "import sys; print(sys.version_info[0])" 2>$null
            if ($LASTEXITCODE -eq 0 -and $ver -eq '3') {
                return 'py -3'
            }
        } catch {}
    }
    throw 'Python 3 is required but was not found on PATH (tried python, python3, py -3).'
}

$LocalRoot = $null
if ($PSScriptRoot) {
    $CandidateRoot = Split-Path -Parent $PSScriptRoot
    if ((Test-Path (Join-Path $CandidateRoot 'plugin.json')) -and (Test-Path (Join-Path $CandidateRoot 'scripts\usage_statusline.py'))) {
        $LocalRoot = (Resolve-Path $CandidateRoot).Path
    }
}

$TargetNorm = [System.IO.Path]::GetFullPath($PluginDir).TrimEnd('\')
$IsInPlace = $LocalRoot -and ([System.IO.Path]::GetFullPath($LocalRoot).TrimEnd('\') -ieq $TargetNorm)

if (-not $IsInPlace) {
    foreach ($rel in $Files) {
        $dest = Join-Path $PluginDir ($rel -replace '/', '\')
        $destParent = Split-Path -Parent $dest
        if (-not (Test-Path $destParent)) {
            New-Item -ItemType Directory -Path $destParent -Force | Out-Null
        }
        if ($LocalRoot -and (Test-Path (Join-Path $LocalRoot ($rel -replace '/', '\')))) {
            Copy-Item -Path (Join-Path $LocalRoot ($rel -replace '/', '\')) -Destination $dest -Force
        } else {
            $url = "$RepoBase/$rel"
            Invoke-WebRequest -Uri $url -OutFile $dest -UseBasicParsing
        }
    }
}

$PythonCmd = Resolve-PythonCommand
$ScriptPath = Join-Path $PluginDir 'scripts\usage_statusline.py'

if (-not (Test-Path $SettingsDir)) {
    New-Item -ItemType Directory -Path $SettingsDir -Force | Out-Null
}

if (Test-Path $SettingsPath) {
    Copy-Item -Path $SettingsPath -Destination "$SettingsPath.bak" -Force
}

$StatusCommand = "$PythonCmd $ScriptPath"
$PyMergeCode = @'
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
'@

if ($PythonCmd -eq 'py -3') {
    & py -3 -c $PyMergeCode $SettingsPath $StatusCommand
} else {
    & $PythonCmd -c $PyMergeCode $SettingsPath $StatusCommand
}
if ($LASTEXITCODE -ne 0) {
    throw "Failed to update $SettingsPath"
}

Write-Host "[usage-statusline] Installed to: $PluginDir" -ForegroundColor Green
Write-Host "[usage-statusline] Updated settings: $SettingsPath" -ForegroundColor Green
Write-Host "[usage-statusline] Restart Antigravity CLI (or run /statusline on) to activate." -ForegroundColor Cyan
