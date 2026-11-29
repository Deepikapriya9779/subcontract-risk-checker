"""Cost and abuse limits for the screen. No Streamlit import, so it can be unit tested.

Two limits, both checked (and counted) BEFORE the AI is called, so a click
that is interrupted or fails still counts:

  - per browser session: MAX_CHECKS_PER_SESSION checks (default 10). A page
    reload starts a new session, so this alone does not protect the key.
  - per server process and calendar day (UTC): MAX_CHECKS_PER_DAY checks
    (default 100), shared by everyone using the app. This is the real cap.

The Anthropic Console spending limit is the last line of defence; see
DEPLOY_CHECKLIST.md.

Contract size limits (pages and characters) live in src/report.py, next to
the code that reads the PDF.
"""

from __future__ import annotations

import threading
from datetime import datetime, timezone

DEFAULT_MAX_CHECKS_PER_SESSION = 10
DEFAULT_MAX_CHECKS_PER_DAY = 100


def parse_limit(value: str | None, default: int) -> int:
    """A positive whole number from a setting, else `default` (bad values are ignored)."""
    try:
        n = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    return n if n > 0 else default


class DailyCounter:
    """Thread-safe count of checks per UTC day, shared by every session in this process."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._day: str | None = None
        self._count = 0

    @staticmethod
    def _today() -> str:
        return datetime.now(timezone.utc).strftime("%Y-%m-%d")

    def try_take(self, limit: int, today: str | None = None) -> bool:
        """Count one check if under `limit` today; False (and nothing counted) if the limit is reached."""
        day = today or self._today()
        with self._lock:
            if day != self._day:
                self._day, self._count = day, 0
            if self._count >= limit:
                return False
            self._count += 1
            return True

    def used(self, today: str | None = None) -> int:
        with self._lock:
            return self._count if (today or self._today()) == self._day else 0

    def reset(self) -> None:
        with self._lock:
            self._day, self._count = None, 0


# One per server process (Streamlit keeps imported modules between reruns and sessions).
DAILY = DailyCounter()
