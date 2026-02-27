from __future__ import annotations

import itertools
import logging
from pathlib import Path
from typing import Iterable, Optional

import numpy as np

try:
    import cv2
except Exception:  # pragma: no cover
    cv2 = None


class CameraCapture:
    def __init__(
        self,
        input_size: tuple[int, int],
        demo_images_dir: Optional[str] = None,
        camera_index: int = 0,
    ) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.input_size = input_size
        self.demo_images_dir = Path(demo_images_dir).resolve() if demo_images_dir else None
        self.camera_index = camera_index
        self._cap = None
        self._demo_cycle: Optional[Iterable[Path]] = None

        if self.demo_images_dir:
            image_files = sorted(
                [
                    *self.demo_images_dir.glob("*.jpg"),
                    *self.demo_images_dir.glob("*.jpeg"),
                    *self.demo_images_dir.glob("*.png"),
                ]
            )
            if not image_files:
                raise FileNotFoundError(f"No images found in {self.demo_images_dir}")
            self._demo_cycle = itertools.cycle(image_files)
            self.logger.info("Camera running in demo mode from: %s", self.demo_images_dir)
        else:
            if cv2 is None:
                raise RuntimeError("OpenCV is required for webcam mode")
            self._cap = cv2.VideoCapture(self.camera_index)
            if not self._cap.isOpened():
                raise RuntimeError(f"Could not open webcam index {self.camera_index}")
            self.logger.info("Camera running in webcam mode index=%s", self.camera_index)

    def capture_image(self) -> np.ndarray:
        if self._demo_cycle is not None:
            file_path = next(self._demo_cycle)
            frame = cv2.imread(str(file_path)) if cv2 is not None else None
            if frame is None:
                raise RuntimeError(f"Failed to load demo image: {file_path}")
        else:
            assert self._cap is not None
            ok, frame = self._cap.read()
            if not ok or frame is None:
                raise RuntimeError("Failed to capture frame from camera")

        resized = cv2.resize(frame, self.input_size) if cv2 is not None else frame
        rgb = cv2.cvtColor(resized, cv2.COLOR_BGR2RGB) if cv2 is not None else resized
        return np.asarray(rgb, dtype=np.uint8)

    def close(self) -> None:
        if self._cap is not None:
            self._cap.release()
