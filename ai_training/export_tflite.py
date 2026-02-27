from __future__ import annotations

import argparse
from pathlib import Path

import numpy as np
import tensorflow as tf
import yaml


def representative_dataset_gen(image_size: tuple[int, int]):
    for _ in range(100):
        sample = np.random.randint(
            0,
            255,
            size=(1, image_size[0], image_size[1], 3),
            dtype=np.uint8,
        )
        yield [sample.astype(np.float32)]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="ai_training/config.yaml")
    args = parser.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    output_dir = Path(cfg["output_dir"])
    model_h5 = output_dir / "model.h5"
    model_tflite = output_dir / "model.tflite"
    image_size = (cfg["image_height"], cfg["image_width"])

    model = tf.keras.models.load_model(model_h5)
    converter = tf.lite.TFLiteConverter.from_keras_model(model)
    converter.optimizations = [tf.lite.Optimize.DEFAULT]
    converter.representative_dataset = lambda: representative_dataset_gen(image_size)
    converter.target_spec.supported_ops = [tf.lite.OpsSet.TFLITE_BUILTINS_INT8]
    converter.inference_input_type = tf.float32
    converter.inference_output_type = tf.float32

    tflite_bytes = converter.convert()
    model_tflite.write_bytes(tflite_bytes)
    print(f"Exported TFLite model: {model_tflite}")


if __name__ == "__main__":
    main()
