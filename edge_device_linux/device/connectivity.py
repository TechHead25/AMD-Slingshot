from __future__ import annotations

import logging
import threading
from enum import Enum
from typing import Callable


class Mode(str, Enum):
    ONLINE = "ONLINE"
    OFFLINE = "OFFLINE"


class ConnectivityManager:
    def __init__(self, retry_interval: int, connection_check: Callable[[], bool]) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.retry_interval = retry_interval
        self._connection_check = connection_check
        self._mode = Mode.OFFLINE
        self._lock = threading.Lock()

    def check_server_alive(self) -> bool:
        try:
            return self._connection_check()
        except Exception:
            return False

    def set_mode_online(self) -> None:
        with self._lock:
            if self._mode != Mode.ONLINE:
                self.logger.info("Connectivity transition: OFFLINE -> ONLINE")
            self._mode = Mode.ONLINE

    def set_mode_offline(self) -> None:
        with self._lock:
            if self._mode != Mode.OFFLINE:
                self.logger.warning("Connectivity transition: ONLINE -> OFFLINE")
            self._mode = Mode.OFFLINE

    def get_mode(self) -> Mode:
        with self._lock:
            return self._mode

    def is_online(self) -> bool:
        return self.get_mode() == Mode.ONLINE
