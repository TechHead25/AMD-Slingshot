from __future__ import annotations

import logging
from typing import Any

import requests


class ApiClient:
    def __init__(self, server_url: str, timeout_sec: int = 5) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.server_url = server_url.rstrip("/")
        self.timeout_sec = timeout_sec
        self.session = requests.Session()

    def check_connection(self) -> bool:
        try:
            response = self.session.get(f"{self.server_url}/health", timeout=self.timeout_sec)
            return response.status_code == 200
        except requests.RequestException:
            return False

    def send_telemetry(self, payload: dict[str, Any]) -> None:
        try:
            response = self.session.post(
                f"{self.server_url}/telemetry", json=payload, timeout=self.timeout_sec
            )
        except requests.RequestException as exc:
            raise ConnectionError(f"Telemetry send failed: {exc}") from exc

        if response.status_code >= 400:
            raise ConnectionError(f"Telemetry send failed: {response.status_code} {response.text}")

    def send_heartbeat(self, payload: dict[str, Any]) -> None:
        try:
            response = self.session.post(
                f"{self.server_url}/heartbeat", json=payload, timeout=self.timeout_sec
            )
        except requests.RequestException as exc:
            raise ConnectionError(f"Heartbeat failed: {exc}") from exc

        if response.status_code >= 400:
            raise ConnectionError(f"Heartbeat failed: {response.status_code} {response.text}")
