from __future__ import annotations

import argparse
from pathlib import Path

import tensorflow as tf
import yaml

from ai_training.dataset_loader import load_datasets


def build_model(num_classes: int, image_size: tuple[int, int]) -> tf.keras.Model:
    base_model = tf.keras.applications.MobileNetV2(
        input_shape=(*image_size, 3),
        include_top=False,
        weights="imagenet",
    )
    base_model.trainable = False

    data_augmentation = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal"),
            tf.keras.layers.RandomRotation(0.1),
            tf.keras.layers.RandomZoom(0.1),
        ]
    )

    model = tf.keras.Sequential(
        [
            tf.keras.layers.Input(shape=(*image_size, 3)),
            data_augmentation,
            tf.keras.applications.mobilenet_v2.preprocess_input,
            base_model,
            tf.keras.layers.GlobalAveragePooling2D(),
            tf.keras.layers.Dropout(0.2),
            tf.keras.layers.Dense(num_classes, activation="softmax"),
        ]
    )
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=1e-3),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    return model


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", default="ai_training/config.yaml")
    args = parser.parse_args()

    cfg = yaml.safe_load(Path(args.config).read_text(encoding="utf-8"))
    image_size = (cfg["image_height"], cfg["image_width"])
    train_ds, val_ds, class_names = load_datasets(
        dataset_dir=cfg["dataset_dir"],
        image_size=image_size,
        batch_size=cfg["batch_size"],
        validation_split=cfg["validation_split"],
    )

    model = build_model(num_classes=len(class_names), image_size=image_size)
    model.fit(train_ds, validation_data=val_ds, epochs=cfg["epochs"])

    output_dir = Path(cfg["output_dir"])
    output_dir.mkdir(parents=True, exist_ok=True)
    model_path = output_dir / "model.h5"
    labels_path = output_dir / "pest_labels.txt"
    model.save(model_path)
    labels_path.write_text("\n".join(class_names), encoding="utf-8")
    print(f"Saved model: {model_path}")
    print(f"Saved labels: {labels_path}")


if __name__ == "__main__":
    main()
