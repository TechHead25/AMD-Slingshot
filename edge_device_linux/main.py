from __future__ import annotations

import argparse
import logging
import threading
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml

from edge_device_linux.capture.camera import CameraCapture
from edge_device_linux.comms.api_client import ApiClient
from edge_device_linux.device.connectivity import ConnectivityManager
from edge_device_linux.device.fallback_storage import FallbackStorage
from edge_device_linux.device.heartbeat import HeartbeatWorker
from edge_device_linux.device.local_display import LocalDisplay
from edge_device_linux.device.pest_counter import PestCounter
from edge_device_linux.device.scheduler import Scheduler
from edge_device_linux.infer.tflite_infer import TFLitePestInferencer, load_labels


@dataclass
class EdgeConfig:
    device_id: str
    location: str
    server_url: str
    capture_interval_sec: int
    retry_interval_sec: int
    model_path: str
    labels_path: str
    local_storage_path: str
    local_log_path: str
    heartbeat_interval_sec: int
    model_input_width: int
    model_input_height: int
    reset_interval_sec: int
    request_timeout_sec: int


def load_config(path: str) -> EdgeConfig:
    data: dict[str, Any] = yaml.safe_load(Path(path).read_text(encoding="utf-8"))
    return EdgeConfig(**data)


def setup_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )


def start_connectivity_monitor(
    connectivity: ConnectivityManager,
    stop_event: threading.Event,
) -> threading.Thread:
    logger = logging.getLogger("ConnectivityMonitor")

    def _worker() -> None:
        while not stop_event.is_set():
            alive = connectivity.check_server_alive()
            if alive:
                connectivity.set_mode_online()
            else:
                connectivity.set_mode_offline()
            logger.debug("Connection check complete; mode=%s", connectivity.get_mode().value)
            time.sleep(connectivity.retry_interval)

    thread = threading.Thread(target=_worker, name="connectivity-monitor", daemon=True)
    thread.start()
    return thread


def start_sync_worker(
    api_client: ApiClient,
    connectivity: ConnectivityManager,
    storage: FallbackStorage,
    stop_event: threading.Event,
) -> threading.Thread:
    logger = logging.getLogger("SyncWorker")

    def _worker() -> None:
        while not stop_event.is_set():
            if connectivity.is_online():
                records = storage.load_unsynced(limit=100)
                for record in records:
                    try:
                        payload = {
                            "timestamp": record["timestamp"],
                            "device_id": record["device_id"],
                            "location": record.get("location"),
                            "pest_counts": record["pest_counts"],
                            "source": "synced",
                        }
                        api_client.send_telemetry(payload)
                        storage.mark_synced(record["id"])
                    except ConnectionError as exc:
                        logger.warning("Sync interrupted (server unreachable): %s", exc)
                        connectivity.set_mode_offline()
                        break
            time.sleep(max(2, connectivity.retry_interval))

    thread = threading.Thread(target=_worker, name="sync-worker", daemon=True)
    thread.start()
    return thread


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Smart Pest Edge Trap device runtime")
    parser.add_argument("--config", default="edge_device_linux/config.yaml")
    parser.add_argument("--demo-images", default=None, help="Path to demo images directory")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging()
    logger = logging.getLogger("edge-main")

    config = load_config(args.config)
    labels = load_labels(config.labels_path)

    camera = CameraCapture(
        input_size=(config.model_input_width, config.model_input_height),
        demo_images_dir=args.demo_images,
    )
    inferencer = TFLitePestInferencer(model_path=config.model_path, labels=labels)
    counter = PestCounter(reset_interval_sec=config.reset_interval_sec)
    api_client = ApiClient(server_url=config.server_url, timeout_sec=config.request_timeout_sec)
    connectivity = ConnectivityManager(
        retry_interval=config.retry_interval_sec,
        connection_check=api_client.check_connection,
    )
    storage = FallbackStorage(db_path=config.local_storage_path)
    display = LocalDisplay()

    if connectivity.check_server_alive():
        connectivity.set_mode_online()
    else:
        connectivity.set_mode_offline()

    stop_event = threading.Event()
    start_connectivity_monitor(connectivity, stop_event)
    start_sync_worker(api_client, connectivity, storage, stop_event)

    heartbeat_worker = HeartbeatWorker(
        api_client=api_client,
        connectivity=connectivity,
        device_id=config.device_id,
        location=config.location,
        interval_sec=config.heartbeat_interval_sec,
    )
    heartbeat_thread = threading.Thread(target=heartbeat_worker.run, name="heartbeat", daemon=True)
    heartbeat_thread.start()

    scheduler = Scheduler(
        device_id=config.device_id,
        location=config.location,
        capture_interval_sec=config.capture_interval_sec,
        camera=camera,
        inferencer=inferencer,
        counter=counter,
        api_client=api_client,
        connectivity=connectivity,
        fallback_storage=storage,
        local_display=display,
        local_log_path=config.local_log_path,
    )

    logger.info("Edge runtime started. mode=%s", connectivity.get_mode().value)
    try:
        scheduler.run_forever()
    except KeyboardInterrupt:
        logger.info("Shutting down edge runtime")
    finally:
        stop_event.set()
        heartbeat_worker.stop()
        camera.close()


if __name__ == "__main__":
    main()
