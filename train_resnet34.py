# -*- coding: utf-8 -*-
"""
train_resnet34.py
功能：使用爬虫采集的 5 类服装数据集训练 ResNet34，并保存权重与训练历史。
数据：data/train、data/val，类别映射读取 data/classes.json。
预处理：复用 common.build_transforms，训练阶段启用随机裁剪、随机水平翻转、色彩抖动；
        验证/推理阶段仅 resize + 归一化，输入尺寸 128×128。
输出：
    models/resnet34.pth
    models/resnet34_history.json
    training_resnet34.png
运行：
    python train_resnet34.py --epochs 3 --batch-size 32
"""

import argparse
import copy
import json
import sys
import time

# 先导入 common：其中包含 torch 导入前的 Windows DLL 兼容修复
from common import (BASE_DIR, IMG_SIZE, MEAN, MODEL_DIR, STD, TRAIN_DIR, VAL_DIR,
                    build_transforms, check_dataset_classes, get_device,
                    load_class_mapping, log, plot_training_history, set_seed)

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, models

RESNET34_PATH = MODEL_DIR / "resnet34.pth"
RESNET34_HISTORY_JSON = MODEL_DIR / "resnet34_history.json"
RESNET34_PLOT = BASE_DIR / "training_resnet34.png"


def build_resnet34(num_classes):
    model = models.resnet34(weights=None)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model


def build_loaders(img_size, batch_size):
    if not TRAIN_DIR.exists() or not VAL_DIR.exists():
        log(f"错误：找不到数据目录 {TRAIN_DIR} 或 {VAL_DIR}")
        log("请先运行 python 1.download_data.py 与 python 2.split_dataset.py")
        sys.exit(1)

    train_ds = datasets.ImageFolder(str(TRAIN_DIR),
                                    transform=build_transforms(img_size, train=True))
    val_ds = datasets.ImageFolder(str(VAL_DIR),
                                  transform=build_transforms(img_size, train=False))
    if train_ds.classes != val_ds.classes:
        log(f"错误：训练集类别 {train_ds.classes} 与验证集类别 {val_ds.classes} 不一致")
        sys.exit(1)

    mapping = load_class_mapping()
    check_dataset_classes(train_ds.classes, mapping)
    check_dataset_classes(val_ds.classes, mapping)

    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True,
                              num_workers=0, pin_memory=False)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False,
                            num_workers=0, pin_memory=False)
    return train_loader, val_loader, train_ds.classes, mapping


@torch.no_grad()
def evaluate(model, loader, criterion, device):
    model.eval()
    total_loss = correct = total = 0
    per_correct = per_total = None
    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        outputs = model(images)
        total_loss += criterion(outputs, labels).item() * images.size(0)
        _, preds = outputs.max(1)
        correct += (preds == labels).sum().item()
        total += labels.size(0)
        if per_correct is None:
            per_correct, per_total = [0] * outputs.size(1), [0] * outputs.size(1)
        for target, pred in zip(labels.tolist(), preds.tolist()):
            per_total[target] += 1
            if target == pred:
                per_correct[target] += 1
    return total_loss / max(total, 1), correct / max(total, 1), per_correct, per_total


def main():
    parser = argparse.ArgumentParser(description="训练服装分类 ResNet34 模型")
    parser.add_argument("--epochs", type=int, default=10)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=3e-4)
    parser.add_argument("--img-size", type=int, default=IMG_SIZE)
    parser.add_argument("--patience", type=int, default=3, help="早停耐心值")
    parser.add_argument("--min-delta", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    set_seed(args.seed)
    torch.set_num_threads(max(1, min(8, torch.get_num_threads())))
    device = get_device()

    train_loader, val_loader, class_names, mapping = build_loaders(
        args.img_size, args.batch_size)

    log("=" * 64)
    log("ResNet34 训练开始")
    log(f"设备：{device}")
    log(f"类别顺序：{list(enumerate(class_names))}")
    log(f"训练样本：{len(train_loader.dataset)}，验证样本：{len(val_loader.dataset)}")
    log(f"输入尺寸：{args.img_size}，batch：{args.batch_size}，"
        f"epochs：{args.epochs}，早停耐心：{args.patience}")
    log("训练增强：随机裁剪 + 随机水平翻转 + 色彩抖动")
    log("验证/推理：仅 Resize + Normalize（无增强）")
    log("=" * 64)

    model = build_resnet34(len(class_names)).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    log(f"模型参数量：{n_params:,}")

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    best_acc, best_epoch, best_state = 0.0, 0, None
    bad_epochs = 0
    history = []

    for epoch in range(1, args.epochs + 1):
        model.train()
        running_loss = correct = total = 0
        start = time.time()

        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()

            running_loss += loss.item() * images.size(0)
            _, preds = outputs.max(1)
            correct += (preds == labels).sum().item()
            total += labels.size(0)

        train_loss = running_loss / max(total, 1)
        train_acc = correct / max(total, 1)
        val_loss, val_acc, _, _ = evaluate(model, val_loader, criterion, device)
        scheduler.step()
        elapsed = time.time() - start

        log(f"Epoch [{epoch:02d}/{args.epochs}] "
            f"train_loss={train_loss:.4f} train_acc={train_acc:.4f} | "
            f"val_loss={val_loss:.4f} val_acc={val_acc:.4f} | {elapsed:.1f}s")

        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "train_acc": round(train_acc, 4),
            "val_loss": round(val_loss, 4),
            "val_acc": round(val_acc, 4),
            "elapsed": round(elapsed, 1),
        })

        improved = val_acc > best_acc + args.min_delta
        if improved or best_state is None:
            best_acc, best_epoch = val_acc, epoch
            best_state = copy.deepcopy(model.state_dict())
            bad_epochs = 0
            torch.save({
                "state_dict": best_state,
                "class_names": class_names,
                "class_to_idx": mapping["class_to_idx"],
                "cn_to_en": mapping["cn_to_en"],
                "img_size": args.img_size,
                "mean": MEAN,
                "std": STD,
                "val_acc": best_acc,
                "epoch": epoch,
                "model_name": "ResNet34",
                "model_type": "resnet34",
                "arch": "resnet34",
                "num_params": n_params,
            }, RESNET34_PATH)
            log(f"  -> 已保存最优模型（val_acc={best_acc:.4f}）到 {RESNET34_PATH}")
        else:
            bad_epochs += 1
            log(f"  验证准确率未提升，早停计数 {bad_epochs}/{args.patience}")
            if bad_epochs >= args.patience:
                log(f"  触发早停，提前结束训练（最优 Epoch {best_epoch}）")
                break

    model.load_state_dict(best_state)
    val_loss, val_acc, per_correct, per_total = evaluate(
        model, val_loader, criterion, device)

    log("=" * 64)
    log("ResNet34 训练完成")
    log(f"最优验证准确率：{best_acc:.4f}（Epoch {best_epoch}）")
    log(f"模型文件：{RESNET34_PATH}")
    log("各类别验证准确率：")
    for i, name in enumerate(class_names):
        log(f"  {name} ({mapping['cn_to_en'][name]}): "
            f"{per_correct[i] / max(per_total[i], 1):.4f} "
            f"({per_correct[i]}/{per_total[i]})")

    with open(RESNET34_HISTORY_JSON, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    log(f"训练历史：{RESNET34_HISTORY_JSON}")

    plot_path = plot_training_history(history, RESNET34_PLOT)
    log(f"训练曲线已保存：{plot_path}")
    log("下一步：重启后端服务，在图片识别页选择 ResNet34")
    log("=" * 64)


if __name__ == "__main__":
    main()
