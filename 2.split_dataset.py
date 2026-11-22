# -*- coding: utf-8 -*-
"""
2.split_dataset.py
功能：把 ./data/raw 下的原始图片按 7:3 划分为训练集与验证集，输出到：
    data/train/<类别>/*.jpg
    data/val/<类别>/*.jpg
    并生成 data/classes.json（类别顺序 + 中英文映射，用于防止标签错乱）。
运行：
    python 2.split_dataset.py
    python 2.split_dataset.py --val-ratio 0.3 --seed 42
"""

import argparse
import random
import shutil
import sys
from pathlib import Path

from PIL import Image

from common import (CN_TO_EN, CLASSES_JSON, RAW_DIR, TRAIN_DIR, VAL_DIR,
                    save_class_mapping)

IMG_EXTS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}


def log(msg):
    print(msg, flush=True)


def check_image(path):
    try:
        with Image.open(path) as img:
            img.load()
            w, h = img.size
            if w < 32 or h < 32:
                return False
        return True
    except Exception:
        return False


def collect_images(class_dir):
    return [p for p in sorted(class_dir.iterdir())
            if p.is_file() and p.suffix.lower() in IMG_EXTS and check_image(p)]


def main():
    parser = argparse.ArgumentParser(description="划分服装训练集/验证集（7:3）")
    parser.add_argument("--val-ratio", type=float, default=0.3)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if not RAW_DIR.exists():
        log(f"错误：找不到原始图片目录 {RAW_DIR}")
        log("请先运行 python 1.download_data.py")
        sys.exit(1)

    expected_classes = sorted(CN_TO_EN.keys())     # 与 ImageFolder 排序规则一致
    missing = [c for c in expected_classes if not (RAW_DIR / c).is_dir()]
    if missing:
        log(f"错误：data/raw 中缺少类别文件夹：{missing}")
        log("请先运行 python 1.download_data.py 补齐数据")
        sys.exit(1)

    # 清理旧划分，保证结果干净可复现
    for d in (TRAIN_DIR, VAL_DIR):
        if d.exists():
            log(f"清理旧目录：{d}")
            shutil.rmtree(d)
    TRAIN_DIR.mkdir(parents=True, exist_ok=True)
    VAL_DIR.mkdir(parents=True, exist_ok=True)

    random.seed(args.seed)
    log("=" * 60)
    log("服装数据集划分开始（7:3）")
    log(f"源目录：{RAW_DIR}")
    log(f"输出目录：{TRAIN_DIR.parent}")
    log(f"验证集比例：{args.val_ratio}，随机种子：{args.seed}")
    log("=" * 60)

    total_train = total_val = total_bad = 0
    for class_name in expected_classes:
        class_dir = RAW_DIR / class_name
        all_files = [p for p in class_dir.iterdir()
                     if p.is_file() and p.suffix.lower() in IMG_EXTS]
        good_files = collect_images(class_dir)
        total_bad += max(len(all_files) - len(good_files), 0)

        if len(good_files) < 10:
            log(f"错误：{class_name} 有效图片仅 {len(good_files)} 张，至少需要 10 张")
            sys.exit(2)

        random.shuffle(good_files)
        val_count = max(1, int(round(len(good_files) * args.val_ratio)))
        val_count = min(val_count, len(good_files) - 3)
        val_files = good_files[:val_count]
        train_files = good_files[val_count:]

        (TRAIN_DIR / class_name).mkdir(parents=True, exist_ok=True)
        (VAL_DIR / class_name).mkdir(parents=True, exist_ok=True)
        for p in train_files:
            shutil.copy2(p, TRAIN_DIR / class_name / p.name)
        for p in val_files:
            shutil.copy2(p, VAL_DIR / class_name / p.name)

        total_train += len(train_files)
        total_val += len(val_files)
        log(f"  {class_name}: 有效 {len(good_files)}，训练 {len(train_files)}，"
            f"验证 {len(val_files)}")

    # 固化类别映射：顺序 = ImageFolder 的 sorted(文件夹名) 顺序
    mapping = save_class_mapping(expected_classes)

    log("-" * 60)
    log(f"类别顺序（索引 -> 类别）：")
    for i, name in enumerate(mapping["class_names"]):
        log(f"  {i} -> {name} ({CN_TO_EN[name]})")
    log(f"训练集：{total_train} 张")
    log(f"验证集：{total_val} 张")
    log(f"跳过坏图：{total_bad} 张")
    log(f"类别映射：{CLASSES_JSON}")
    log("=" * 60)
    log("划分完成，下一步：python 3.train_teacher.py")


if __name__ == "__main__":
    main()
