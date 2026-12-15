"""Core logic for heartbeat-watchdog.

A long-running process (a chat bridge, a bot, a sync daemon) touches a
heartbeat file periodically. This module checks how old that file is and
reports state *transitions* only, so a cron job running every few minutes
does not spam the same "still down" alert over and over.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from pathlib import Path


@dataclass
class CheckResult:
    status: str  # "ok", "stale", "missing", or "disabled"
    age_seconds: float | None
    transition: str | None  # "went_stale", "recovered", or None
    message: str

    def to_dict(self) -> dict:
        return {
            "status": self.status,
            "age_seconds": self.age_seconds,
            "transition": self.transition,
            "message": self.message,
        }


def _read_state(state_path: Path) -> str | None:
    try:
        data = json.loads(state_path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    status = data.get("status")
    return status if isinstance(status, str) else None


def _write_state(state_path: Path, status: str) -> None:
    state_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = state_path.with_suffix(state_path.suffix + ".tmp")
    tmp.write_text(json.dumps({"status": status}), encoding="utf-8")
    os.replace(tmp, state_path)


def check_heartbeat(
    heartbeat_path: str | Path,
    *,
    max_age_seconds: float = 1800,
    state_path: str | Path | None = None,
    disable_path: str | Path | None = None,
    now: float | None = None,
) -> CheckResult:
    """Check one heartbeat file.

    ``state_path`` remembers the previous status so callers can notify only
    on transitions. ``disable_path`` silences checks while it exists, for
    intentional maintenance stops.
    """
    heartbeat = Path(heartbeat_path)
    current_time = time.time() if now is None else now

    if disable_path is not None and Path(disable_path).exists():
        return CheckResult("disabled", None, None, "watchdog disabled by flag file")

    try:
        mtime = heartbeat.stat().st_mtime
    except OSError:
        status, age = "missing", None
    else:
        age = max(0.0, current_time - mtime)
        status = "ok" if age <= max_age_seconds else "stale"

    transition = None
    if state_path is not None:
        state = Path(state_path)
        previous = _read_state(state)
        if previous == "ok" and status != "ok":
            transition = "went_stale"
        elif previous in {"stale", "missing"} and status == "ok":
            transition = "recovered"
        _write_state(state, status)

    if status == "ok":
        message = f"heartbeat fresh ({age:.0f}s old)"
    elif status == "stale":
        message = f"heartbeat stale ({age:.0f}s old, limit {max_age_seconds:.0f}s)"
    else:
        message = f"heartbeat file missing: {heartbeat}"
    return CheckResult(status, age, transition, message)
