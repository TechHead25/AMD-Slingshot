from __future__ import annotations

import logging
import threading
import time
from datetime import datetime, timezone

from edge_device_linux.comms.api_client import ApiClient
from edge_device_linux.device.connectivity import ConnectivityManager


class HeartbeatWorker:
    def __init__(
        self,
        api_client: ApiClient,
        connectivity: ConnectivityManager,
        device_id: str,
        location: str,
        interval_sec: int = 15,
    ) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.api_client = api_client
        self.connectivity = connectivity
        self.device_id = device_id
        self.location = location
        self.interval_sec = interval_sec
        self.stop_event = threading.Event()

    def run(self) -> None:
        while not self.stop_event.is_set():
            if self.connectivity.is_online():
                payload = {
                    "device_id": self.device_id,
                    "location": self.location,
                    "timestamp": datetime.now(timezone.utc).isoformat(),
                }
                try:
                    self.api_client.send_heartbeat(payload)
                except ConnectionError as exc:
                    self.logger.warning("Heartbeat failed: %s", exc)
                    self.connectivity.set_mode_offline()
            time.sleep(self.interval_sec)

    def stop(self) -> None:
        self.stop_event.set()
