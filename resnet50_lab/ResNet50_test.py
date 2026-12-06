# -*- coding: utf-8 -*-
"""
ResNet50_test.py
Keras / TensorFlow 版 ResNet50 预测脚本（报告关键代码）。
功能：图片预处理、加载权重、predict、输出 Top5 标签与概率。
兼容 CIFAR100，也可通过 --classes-file 适配服装识别数据集。
"""

import argparse
import json
from pathlib import Path

import numpy as np
from PIL import Image
from tensorflow.keras.preprocessing.image import img_to_array

from cifar100_classes import CIFAR100_CLASSES
from models.ResNet50 import ResNet50

LAB_ROOT = Path(__file__).resolve().parent
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def load_class_names(data_dir, classes_file):
    if classes_file:
        data = json.loads(Path(classes_file).read_text(encoding="utf-8"))
        if isinstance(data, dict):
            return data.get("class_names", [])
        return list(data)
    train_dir = Path(data_dir) / "train"
    if train_dir.exists():
        names = sorted([p.name for p in train_dir.iterdir() if p.is_dir()])
        if names:
            return names
    return list(CIFAR100_CLASSES)


def collect_images(path):
    path = Path(path)
    if path.is_file():
        return [path]
    return sorted(p for p in path.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)


def main():
    parser = argparse.ArgumentParser(description="Keras ResNet50 Top5 预测")
    parser.add_argument("--weights", default=str(LAB_ROOT / "weights" / "resnet50_best.weights.h5"))
    parser.add_argument("--image", default=str(LAB_ROOT / "test"))
    parser.add_argument("--data-dir", default=str(LAB_ROOT / "dataset"))
    parser.add_argument("--classes-file", default="")
    parser.add_argument("--img-size", type=int, default=224)
    parser.add_argument("--topk", type=int, default=5)
    args = parser.parse_args()

    class_names = load_class_names(args.data_dir, args.classes_file)
    model = ResNet50(input_shape=(args.img_size, args.img_size, 3),
                     classes=len(class_names))
    model.load_weights(args.weights)
    print(f"已加载权重：{args.weights}")
    print(f"类别数：{len(class_names)}")

    for image_path in collect_images(args.image):
        image = Image.open(image_path).convert("RGB")
        image = image.resize((args.img_size, args.img_size))
        array = img_to_array(image) / 255.0
        array = np.expand_dims(array, axis=0)
        probabilities = model.predict(array, verbose=0)[0]
        top_indices = np.argsort(probabilities)[::-1][: args.topk]

        print(f"\n图片：{image_path.name}")
        for rank, index in enumerate(top_indices, 1):
            name = class_names[index] if index < len(class_names) else str(index)
            print(f"  Top{rank}: {name:<32} {probabilities[index] * 100:6.2f}%")


if __name__ == "__main__":
    main()
