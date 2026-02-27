from __future__ import annotations

import threading
from collections import defaultdict
from datetime import datetime, timedelta, timezone


class PestCounter:
    def __init__(self, reset_interval_sec: int = 300) -> None:
        self._lock = threading.Lock()
        self._counts: dict[str, int] = defaultdict(int)
        self._reset_interval = timedelta(seconds=reset_interval_sec)
        self._window_started = datetime.now(timezone.utc)

    def add_detection(self, pest_class: str) -> None:
        with self._lock:
            self._counts[pest_class] += 1

    def get_counts(self) -> dict[str, int]:
        with self._lock:
            return dict(self._counts)

    def maybe_reset(self) -> bool:
        now = datetime.now(timezone.utc)
        with self._lock:
            if now - self._window_started >= self._reset_interval:
                self._counts.clear()
                self._window_started = now
                return True
            return False

