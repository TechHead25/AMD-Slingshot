from __future__ import annotations

import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

from edge_device_linux.capture.camera import CameraCapture
from edge_device_linux.comms.api_client import ApiClient
from edge_device_linux.device.connectivity import ConnectivityManager
from edge_device_linux.device.fallback_storage import FallbackStorage
from edge_device_linux.device.local_display import LocalDisplay
from edge_device_linux.device.pest_counter import PestCounter
from edge_device_linux.infer.tflite_infer import TFLitePestInferencer


class Scheduler:
    def __init__(
        self,
        device_id: str,
        location: str,
        capture_interval_sec: int,
        camera: CameraCapture,
        inferencer: TFLitePestInferencer,
        counter: PestCounter,
        api_client: ApiClient,
        connectivity: ConnectivityManager,
        fallback_storage: FallbackStorage,
        local_display: LocalDisplay,
        local_log_path: str,
    ) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.device_id = device_id
        self.location = location
        self.capture_interval_sec = capture_interval_sec
        self.camera = camera
        self.inferencer = inferencer
        self.counter = counter
        self.api_client = api_client
        self.connectivity = connectivity
        self.fallback_storage = fallback_storage
        self.local_display = local_display
        self.local_log_path = Path(local_log_path)
        self.local_log_path.parent.mkdir(parents=True, exist_ok=True)

    def _build_record(self, source: str) -> dict:
        return {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "device_id": self.device_id,
            "location": self.location,
            "pest_counts": self.counter.get_counts(),
            "source": source,
        }

    def _append_local_log(self, record: dict) -> None:
        with self.local_log_path.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(record) + "\n")

    def run_cycle(self) -> None:
        image = self.camera.capture_image()
        pest_class, confidence = self.inferencer.infer(image)
        self.counter.add_detection(pest_class)
        self.counter.maybe_reset()
        self.logger.info("Detection: class=%s confidence=%.4f", pest_class, confidence)

        if self.connectivity.is_online():
            record = self._build_record(source="realtime")
            try:
                self.api_client.send_telemetry(record)
                self.local_display.show_online_mode()
            except ConnectionError as exc:
                self.logger.warning("Realtime send failed; switching offline: %s", exc)
                self.connectivity.set_mode_offline()
                record["source"] = "synced"
                self.fallback_storage.save_local_record(record)
                self.local_display.show_offline_mode()
        else:
            record = self._build_record(source="synced")
            self.fallback_storage.save_local_record(record)
            self.local_display.show_offline_mode()

        self._append_local_log(record)
        self.local_display.print_status(
            mode=self.connectivity.get_mode().value,
            location=self.location,
            pending=self.fallback_storage.pending_count(),
        )
        self.local_display.print_counts(self.counter.get_counts())

    def run_forever(self) -> None:
        while True:
            try:
                self.run_cycle()
            except Exception as exc:
                self.logger.exception("Error in scheduler cycle: %s", exc)
            time.sleep(self.capture_interval_sec)
