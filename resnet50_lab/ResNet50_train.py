# -*- coding: utf-8 -*-
"""
ResNet50_train.py
Keras / TensorFlow 版 ResNet50 训练脚本（报告关键代码）。
包含：ImageDataGenerator 数据增强、compile、fit、ModelCheckpoint、TensorBoard、
测试集 evaluate、权重保存、训练历史保存与 matplotlib 曲线备选方案。

目录要求：
    dataset/train/类别名/图片
    dataset/val/类别名/图片
    dataset/test/类别名/图片
"""

import argparse
import json
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from tensorflow.keras.callbacks import (EarlyStopping, ModelCheckpoint,
                                        ReduceLROnPlateau, TensorBoard)
from tensorflow.keras.optimizers import SGD
from tensorflow.keras.preprocessing.image import ImageDataGenerator

from models.ResNet50 import ResNet50

LAB_ROOT = Path(__file__).resolve().parent


def plot_history(history, path):
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    axes[0].plot(history.history["accuracy"], label="train_acc")
    axes[0].plot(history.history["val_accuracy"], label="val_acc")
    axes[0].set_title("Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].legend()
    axes[0].grid(alpha=0.25)
    axes[1].plot(history.history["loss"], label="train_loss")
    axes[1].plot(history.history["val_loss"], label="val_loss")
    axes[1].set_title("Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Loss")
    axes[1].legend()
    axes[1].grid(alpha=0.25)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def main():
    parser = argparse.ArgumentParser(description="Keras ResNet50 训练")
    parser.add_argument("--data-dir", default=str(LAB_ROOT / "dataset"))
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--img-size", type=int, default=224)
    parser.add_argument("--lr", type=float, default=0.01)
    args = parser.parse_args()

    data_dir = Path(args.data_dir)
    train_dir = data_dir / "train"
    val_dir = data_dir / "val"
    test_dir = data_dir / "test"
    if not train_dir.exists() or not val_dir.exists():
        raise FileNotFoundError("请准备 dataset/train 和 dataset/val 目录。")

    weights_dir = LAB_ROOT / "weights"
    logs_dir = LAB_ROOT / "logs"
    weights_dir.mkdir(parents=True, exist_ok=True)
    logs_dir.mkdir(parents=True, exist_ok=True)

    # 训练阶段启用数据增强；验证/测试阶段仅缩放。
    train_datagen = ImageDataGenerator(
        rescale=1.0 / 255,
        rotation_range=15,
        width_shift_range=0.1,
        height_shift_range=0.1,
        zoom_range=0.1,
        horizontal_flip=True,
        fill_mode="nearest",
    )
    val_datagen = ImageDataGenerator(rescale=1.0 / 255)

    train_generator = train_datagen.flow_from_directory(
        train_dir, target_size=(args.img_size, args.img_size),
        batch_size=args.batch_size, class_mode="categorical", shuffle=True)
    val_generator = val_datagen.flow_from_directory(
        val_dir, target_size=(args.img_size, args.img_size),
        batch_size=args.batch_size, class_mode="categorical", shuffle=False)
    test_generator = val_datagen.flow_from_directory(
        test_dir if test_dir.exists() else val_dir,
        target_size=(args.img_size, args.img_size),
        batch_size=args.batch_size, class_mode="categorical", shuffle=False)

    classes = train_generator.num_classes
    print(f"类别数：{classes}")
    print(f"训练样本：{train_generator.samples}，验证样本：{val_generator.samples}，"
          f"测试样本：{test_generator.samples}")

    model = ResNet50(input_shape=(args.img_size, args.img_size, 3), classes=classes)
    model.compile(
        optimizer=SGD(learning_rate=args.lr, momentum=0.9),
        loss="categorical_crossentropy",
        metrics=["accuracy"],
    )
    model.summary()

    checkpoint_path = str(weights_dir / "resnet50_best.weights.h5")
    callbacks = [
        ModelCheckpoint(checkpoint_path, monitor="val_accuracy",
                        save_best_only=True, save_weights_only=True, verbose=1),
        TensorBoard(log_dir=str(logs_dir / "fit"), histogram_freq=1),
        EarlyStopping(monitor="val_loss", patience=5, restore_best_weights=True),
        ReduceLROnPlateau(monitor="val_loss", factor=0.5, patience=2, min_lr=1e-6),
    ]

    start = time.perf_counter()
    history = model.fit(
        train_generator,
        validation_data=val_generator,
        epochs=args.epochs,
        callbacks=callbacks,
    )
    elapsed = time.perf_counter() - start

    test_loss, test_acc = model.evaluate(test_generator, verbose=1)
    print("=" * 60)
    print(f"测试集 loss：{test_loss:.4f}")
    print(f"测试集 accuracy：{test_acc:.4f}")
    print(f"总训练耗时：{elapsed:.2f} 秒")

    final_path = weights_dir / "resnet50_final.weights.h5"
    model.save_weights(str(final_path))
    print(f"权重已保存：{final_path}")

    history_path = logs_dir / "resnet50_history.json"
    history_path.write_text(json.dumps(history.history, ensure_ascii=False, indent=2),
                            encoding="utf-8")
    plot_history(history, logs_dir / "resnet50_curves.png")
    print(f"训练历史：{history_path}")
    print(f"曲线备选图：{logs_dir / 'resnet50_curves.png'}")
    print("=" * 60)


if __name__ == "__main__":
    main()
