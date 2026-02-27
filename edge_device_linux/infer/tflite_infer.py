from __future__ import annotations

import logging
import random
from pathlib import Path
from typing import Sequence

import numpy as np

try:
    from tflite_runtime.interpreter import Interpreter
except Exception:  # pragma: no cover
    try:
        from tensorflow.lite.python.interpreter import Interpreter  # type: ignore
    except Exception:  # pragma: no cover
        Interpreter = None  # type: ignore


class TFLitePestInferencer:
    def __init__(self, model_path: str, labels: Sequence[str]) -> None:
        self.logger = logging.getLogger(self.__class__.__name__)
        self.labels = list(labels)
        self.model_path = Path(model_path)
        self.interpreter = None
        self.input_index: int | None = None
        self.output_index: int | None = None
        self.input_shape = (224, 224)

        if Interpreter and self.model_path.exists():
            self.interpreter = Interpreter(model_path=str(self.model_path))
            self.interpreter.allocate_tensors()
            input_details = self.interpreter.get_input_details()[0]
            output_details = self.interpreter.get_output_details()[0]
            self.input_index = int(input_details["index"])
            self.output_index = int(output_details["index"])
            shape = input_details.get("shape", [1, 224, 224, 3])
            self.input_shape = (int(shape[2]), int(shape[1]))
            self.logger.info("Loaded TFLite model: %s", self.model_path)
        else:
            self.logger.warning(
                "TFLite model not loaded. Falling back to simulated predictions. model=%s",
                self.model_path,
            )

    def infer(self, image_rgb: np.ndarray) -> tuple[str, float]:
        if self.interpreter is None:
            label = random.choice(self.labels)
            confidence = round(random.uniform(0.55, 0.95), 4)
            return label, confidence

        image = image_rgb.astype(np.float32) / 255.0
        image = np.expand_dims(image, axis=0)
        assert self.input_index is not None
        assert self.output_index is not None
        self.interpreter.set_tensor(self.input_index, image)
        self.interpreter.invoke()
        output = self.interpreter.get_tensor(self.output_index)
        probs = output[0]
        idx = int(np.argmax(probs))
        confidence = float(probs[idx])
        label = self.labels[idx] if idx < len(self.labels) else f"class_{idx}"
        return label, confidence


def load_labels(labels_path: str) -> list[str]:
    path = Path(labels_path)
    if not path.exists():
        return ["aphid", "armyworm", "beetle", "cutworm", "locust"]
    return [line.strip() for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]
