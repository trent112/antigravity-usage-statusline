#!/usr/bin/env python3
"""Antigravity CLI statusLine renderer for model usage quota and reset countdown."""

from __future__ import annotations

import json
import os
import re
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ANSI_RE = re.compile(r"\x1b\[[0-9;]*m")
RESET = "\x1b[0m"
DIM = "\x1b[90m"
CYAN = "\x1b[36m"
GREEN = "\x1b[32m"
YELLOW = "\x1b[33m"
BOLD_RED = "\x1b[1;31m"

CACHE_PATH = (
    Path.home()
    / ".gemini"
    / "antigravity-cli"
    / "plugin_data"
    / "usage-statusline"
    / "quota_cache.json"
)


def _configure_stdio() -> None:
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:
                pass


def _read_stdin_json() -> dict[str, Any]:
    try:
        raw = sys.stdin.read()
    except Exception:
        return {}
    if not raw or not raw.strip():
        return {}
    try:
        cleaned = raw.lstrip("\ufeff").strip()
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _load_cache() -> dict[str, Any]:
    try:
        if not CACHE_PATH.is_file():
            return {}
        data = json.loads(CACHE_PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except Exception:
        return {}


def _save_cache(quota: dict[str, Any], plan_tier: str | None) -> None:
    try:
        CACHE_PATH.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = CACHE_PATH.with_suffix(".tmp")
        payload = {
            "quota": quota,
            "plan_tier": plan_tier,
            "updated_at": time.time(),
        }
        tmp_path.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        os.replace(tmp_path, CACHE_PATH)
    except Exception:
        pass


_WINDOW_ORDER = {"5h": 0, "W": 1, "D": 2, "M": 3, "": 4}
_WINDOW_MAP = {"5h": "5h", "weekly": "W", "daily": "D", "monthly": "M"}
_FAMILY_NAMES_NORMAL = {
    "3p": "Claude/GPT",
    "gemini": "Gemini",
    "claude": "Claude",
    "gpt": "GPT",
}
_FAMILY_NAMES_COMPACT = {
    "3p": "3P",
    "gemini": "Gem",
    "claude": "Cld",
    "gpt": "GPT",
}


def _parse_bucket_id(bucket_id: str) -> tuple[str, str]:
    parts = [p for p in re.split(r"[-_]+", bucket_id.strip()) if p]
    if not parts:
        return ("quota", "")
    tail = parts[-1].lower()
    if tail in _WINDOW_MAP and len(parts) > 1:
        family_key = "-".join(p.lower() for p in parts[:-1])
        return (family_key, _WINDOW_MAP[tail])
    return ("-".join(p.lower() for p in parts), "")


def _format_family_name(family_key: str, compact: bool) -> str:
    table = _FAMILY_NAMES_COMPACT if compact else _FAMILY_NAMES_NORMAL
    if family_key in table:
        return table[family_key]
    return "-".join(p.upper() if p == "gpt" else p.capitalize() for p in family_key.split("-"))


def _format_plan_tier(plan_tier: str | None) -> str | None:
    if not plan_tier:
        return None
    cleaned = re.sub(r"^google\s+ai\s+", "", plan_tier.strip(), flags=re.IGNORECASE).strip()
    return cleaned or plan_tier.strip()


def _format_countdown(reset_time: Any, reset_in_seconds: Any) -> str:
    seconds: int | None = None
    if isinstance(reset_time, str) and reset_time.strip():
        try:
            iso = reset_time.strip()
            if iso.endswith("Z"):
                iso = iso[:-1] + "+00:00"
            dt = datetime.fromisoformat(iso)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
            seconds = max(0, int((dt - datetime.now(timezone.utc)).total_seconds()))
        except Exception:
            seconds = None

    if seconds is None and isinstance(reset_in_seconds, (int, float)):
        seconds = max(0, int(reset_in_seconds))

    if seconds is None:
        return ""
    if seconds >= 86400:
        days = seconds // 86400
        hours = (seconds % 86400) // 3600
        return f"{days}d{hours}h"
    if seconds >= 3600:
        hours = seconds // 3600
        mins = (seconds % 3600) // 60
        return f"{hours}h{mins}m"
    if seconds >= 60:
        mins = seconds // 60
        return f"{mins}m"
    return "<1m"


def _color_for_pct(pct: float) -> str:
    if pct >= 50.0:
        return GREEN
    if pct >= 20.0:
        return YELLOW
    return BOLD_RED


def _mini_bar(pct: float, width: int = 4) -> str:
    filled = max(0, min(width, round((pct / 100.0) * width)))
    return "█" * filled + "░" * (width - filled)


def _format_bucket_value(info: dict[str, Any], show_bar: bool) -> str | None:
    if info.get("disabled"):
        return None

    countdown = _format_countdown(info.get("reset_time"), info.get("reset_in_seconds"))
    suffix = f"{DIM}({countdown}){RESET}" if countdown else ""

    frac = info.get("remaining_fraction")
    if isinstance(frac, (int, float)):
        pct = max(0.0, min(100.0, float(frac) * 100.0))
        color = _color_for_pct(pct)
        pct_text = f"{pct:.0f}%" if pct >= 10.0 or pct == 0.0 else f"{pct:.1f}%"
        bar = f"{_mini_bar(pct)} " if show_bar else ""
        # Hide trivial (<1m) timer when quota is completely full (idle 5h window).
        effective_suffix = "" if (pct >= 99.95 and countdown == "<1m") else suffix
        return f"{color}{bar}{pct_text}{RESET}{effective_suffix}"

    amount = info.get("remaining_amount")
    if isinstance(amount, (int, float)):
        amt_text = str(int(amount)) if float(amount).is_integer() else f"{float(amount):.1f}"
        return f"{GREEN}{amt_text}{RESET}{suffix}"

    return None


def _group_buckets(quota: dict[str, Any]) -> list[tuple[str, list[tuple[str, dict[str, Any]]]]]:
    grouped: dict[str, list[tuple[str, dict[str, Any]]]] = {}
    for key in sorted(quota.keys()):
        val = quota.get(key)
        if not isinstance(val, dict) or val.get("disabled"):
            continue
        if not isinstance(val.get("remaining_fraction"), (int, float)) and not isinstance(
            val.get("remaining_amount"), (int, float)
        ):
            continue
        family_key, window_label = _parse_bucket_id(key)
        grouped.setdefault(family_key, []).append((window_label, val))

    result: list[tuple[str, list[tuple[str, dict[str, Any]]]]] = []
    for family_key in sorted(grouped.keys()):
        items = sorted(grouped[family_key], key=lambda item: _WINDOW_ORDER.get(item[0], 99))
        result.append((family_key, items))
    return result


def _format_family_group(
    family_key: str,
    items: list[tuple[str, dict[str, Any]]],
    compact_names: bool,
    show_bar: bool,
) -> str | None:
    family_label = _format_family_name(family_key, compact=compact_names)
    if len(items) == 1 and items[0][0] == "":
        val_text = _format_bucket_value(items[0][1], show_bar=show_bar)
        return f"{family_label}: {val_text}" if val_text else None

    entries: list[str] = []
    for window_label, info in items:
        val_text = _format_bucket_value(info, show_bar=show_bar)
        if not val_text:
            continue
        if window_label:
            entries.append(f"{window_label}:{val_text}")
        else:
            entries.append(val_text)
    if not entries:
        return None
    return f"{family_label} {' '.join(entries)}"


def _visible_len(text: str) -> int:
    return len(ANSI_RE.sub("", text))


def _truncate_ansi(text: str, max_visible: int) -> str:
    if max_visible <= 0:
        return ""
    if _visible_len(text) <= max_visible:
        return text

    target = max(1, max_visible - 1)
    out: list[str] = []
    visible = 0
    i = 0
    has_ansi = False

    while i < len(text) and visible < target:
        match = ANSI_RE.match(text, i)
        if match:
            out.append(match.group(0))
            has_ansi = True
            i = match.end()
            continue
        out.append(text[i])
        visible += 1
        i += 1

    if has_ansi:
        out.append(RESET)
    out.append("…")
    return "".join(out)


def _build_line(
    tier_prefix: str,
    groups: list[tuple[str, list[tuple[str, dict[str, Any]]]]],
    ctx_pct: float | None,
    compact_names: bool,
    show_bar: bool,
    show_ctx: bool,
    time_fmt: str,
) -> str:
    group_texts: list[str] = []
    for family_key, items in groups:
        formatted = _format_family_group(
            family_key, items, compact_names=compact_names, show_bar=show_bar
        )
        if formatted:
            group_texts.append(formatted)

    if not group_texts:
        group_texts.append(f"{DIM}Quota: waiting...{RESET}")

    head = f"{tier_prefix} {group_texts[0]}"
    tail_parts: list[str] = group_texts[1:]

    if show_ctx and ctx_pct is not None:
        tail_parts.append(f"{DIM}Ctx:{ctx_pct:.0f}%{RESET}")

    now_str = datetime.now().strftime(time_fmt)
    tail_parts.append(f"{DIM}↻{now_str}{RESET}")

    return " | ".join([head, *tail_parts])


def _render_statusline(payload: dict[str, Any]) -> str:
    raw_width = payload.get("terminal_width")
    term_width = raw_width if isinstance(raw_width, int) and raw_width > 0 else 100
    max_width = max(20, term_width - 2)

    plan_tier = payload.get("plan_tier")
    if not isinstance(plan_tier, str) or not plan_tier.strip():
        plan_tier = None
    else:
        plan_tier = _format_plan_tier(plan_tier)

    quota = payload.get("quota")
    is_cached = False
    if isinstance(quota, dict) and quota:
        _save_cache(quota, plan_tier)
    else:
        cached = _load_cache()
        cached_quota = cached.get("quota")
        if isinstance(cached_quota, dict) and cached_quota:
            quota = cached_quota
            is_cached = True
            if plan_tier is None and isinstance(cached.get("plan_tier"), str):
                plan_tier = _format_plan_tier(cached["plan_tier"])
        else:
            quota = {}

    tier_label = plan_tier or "Quota"
    tier_tag = f"[{tier_label}~]" if is_cached else f"[{tier_label}]"
    tier_prefix = f"{CYAN}{tier_tag}{RESET}"

    ctx_pct: float | None = None
    ctx = payload.get("context_window")
    if isinstance(ctx, dict):
        rem = ctx.get("remaining_percentage")
        if not isinstance(rem, (int, float)) and isinstance(ctx.get("used_percentage"), (int, float)):
            rem = max(0.0, min(100.0, 100.0 - float(ctx["used_percentage"])))
        if isinstance(rem, (int, float)):
            ctx_pct = max(0.0, min(100.0, float(rem)))

    groups = _group_buckets(quota)
    tiers = [
        (False, True, True, "%H:%M:%S"),   # Wide
        (False, False, True, "%H:%M:%S"),  # Standard (default ~100-135 cols)
        (True, False, True, "%H:%M"),      # Compact
        (True, False, False, "%H:%M"),     # Ultra-compact
    ]

    line = ""
    for compact_names, show_bar, show_ctx, time_fmt in tiers:
        line = _build_line(
            tier_prefix=tier_prefix,
            groups=groups,
            ctx_pct=ctx_pct,
            compact_names=compact_names,
            show_bar=show_bar,
            show_ctx=show_ctx,
            time_fmt=time_fmt,
        )
        if _visible_len(line) <= max_width:
            return line

    return _truncate_ansi(line, max_width)


def main() -> int:
    _configure_stdio()
    payload = _read_stdin_json()
    print(_render_statusline(payload))
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:
        try:
            print("Quota: unavailable")
        except Exception:
            pass
        sys.exit(0)
