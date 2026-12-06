# -*- coding: utf-8 -*-
"""
run_5models_torch.py
在 PyTorch 环境下快速跑通 5 个图像分类模型，并自动输出：
- 测试集准确率
- 训练耗时（秒）
- 参数量
- 训练历史 JSON
- 对比表格 CSV / Markdown
- 训练曲线 PNG（TensorBoard 无法使用时的备选方案）

默认使用服装数据集 data/train、data/val；也可用 --dataset cifar100 验证 CIFAR100。
"""

import argparse
import csv
import json
import random
import time
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, transforms

from models.AlexNet_torch import AlexNet
from models.MobileNetV2_torch import MobileNetV2
from models.ResNet50_torch import ResNet50
from models.SimpleCNN_torch import SimpleCNN
from models.VGG16_torch import VGG16

LAB_ROOT = Path(__file__).resolve().parent
PROJECT_ROOT = LAB_ROOT.parent
DATA_ROOT = PROJECT_ROOT / "data"
WEIGHTS_DIR = LAB_ROOT / "weights"
LOGS_DIR = LAB_ROOT / "logs"
MEAN = [0.5, 0.5, 0.5]
STD = [0.5, 0.5, 0.5]

MODEL_BUILDERS = {
    "SimpleCNN": SimpleCNN,
    "AlexNet": AlexNet,
    "VGG16": VGG16,
    "MobileNetV2": MobileNetV2,
    "ResNet50": ResNet50,
}


def set_seed(seed=42):
    random.seed(seed)
    torch.manual_seed(seed)
    torch.cuda.manual_seed_all(seed)


def build_transforms(img_size):
    train_tf = transforms.Compose([
        transforms.RandomResizedCrop(img_size, scale=(0.75, 1.0)),
        transforms.RandomHorizontalFlip(),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.15),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])
    test_tf = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.CenterCrop(img_size),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])
    return train_tf, test_tf


def load_classes_json():
    path = DATA_ROOT / "classes.json"
    if path.exists():
        data = json.loads(path.read_text(encoding="utf-8"))
        return data.get("class_names", []), data.get("cn_to_en", {})
    return [], {}


def build_clothing_data(img_size, batch_size):
    train_dir = DATA_ROOT / "train"
    val_dir = DATA_ROOT / "val"
    if not train_dir.exists() or not val_dir.exists():
        raise FileNotFoundError("找不到 data/train 或 data/val，请先运行爬虫与数据划分脚本。")
    train_tf, test_tf = build_transforms(img_size)
    train_ds = datasets.ImageFolder(train_dir, transform=train_tf)
    test_ds = datasets.ImageFolder(val_dir, transform=test_tf)
    class_names = train_ds.classes
    _, cn_to_en = load_classes_json()
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True, num_workers=0)
    test_loader = DataLoader(test_ds, batch_size=batch_size, shuffle=False, num_workers=0)
    return train_loader, test_loader, class_names, cn_to_en, "服装数据集"


def build_cifar100_data(img_size, batch_size, train_limit, test_limit):
    from cifar100_classes import CIFAR100_CLASSES
    root = LAB_ROOT / "data" / "cifar100"
    train_tf, test_tf = build_transforms(img_size)
    full_train = datasets.CIFAR100(root, train=True, download=True, transform=train_tf)
    full_test = datasets.CIFAR100(root, train=False, download=True, transform=test_tf)
    if train_limit and train_limit < len(full_train):
        indices = list(range(len(full_train)))
        random.Random(42).shuffle(indices)
        full_train = Subset(full_train, indices[:train_limit])
    if test_limit and test_limit < len(full_test):
        indices = list(range(len(full_test)))
        random.Random(43).shuffle(indices)
        full_test = Subset(full_test, indices[:test_limit])
    train_loader = DataLoader(full_train, batch_size=batch_size, shuffle=True, num_workers=0)
    test_loader = DataLoader(full_test, batch_size=batch_size, shuffle=False, num_workers=0)
    return train_loader, test_loader, list(CIFAR100_CLASSES), {}, "CIFAR100 子集"


def evaluate(model, loader, criterion, device):
    model.eval()
    total_loss = correct = total = 0
    with torch.no_grad():
        for images, labels in loader:
            images, labels = images.to(device), labels.to(device)
            outputs = model(images)
            total_loss += criterion(outputs, labels).item() * images.size(0)
            correct += (outputs.argmax(1) == labels).sum().item()
            total += labels.size(0)
    return total_loss / max(total, 1), correct / max(total, 1)


def train_one_model(name, model, train_loader, test_loader, args, device):
    model = model.to(device)
    criterion = nn.CrossEntropyLoss()
    optimizer = torch.optim.AdamW(model.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)
    params = sum(p.numel() for p in model.parameters())
    history = []
    start = time.perf_counter()

    for epoch in range(1, args.epochs + 1):
        model.train()
        running_loss = correct = total = 0
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            running_loss += loss.item() * images.size(0)
            correct += (outputs.argmax(1) == labels).sum().item()
            total += labels.size(0)
        train_loss = running_loss / max(total, 1)
        train_acc = correct / max(total, 1)
        val_loss, val_acc = evaluate(model, test_loader, criterion, device)
        scheduler.step()
        history.append({
            "epoch": epoch,
            "train_loss": round(train_loss, 4),
            "train_acc": round(train_acc, 4),
            "val_loss": round(val_loss, 4),
            "val_acc": round(val_acc, 4),
        })
        print(f"  Epoch [{epoch:02d}/{args.epochs}] "
              f"train_loss={train_loss:.4f} train_acc={train_acc:.4f} | "
              f"val_loss={val_loss:.4f} val_acc={val_acc:.4f}", flush=True)

    elapsed = time.perf_counter() - start
    test_loss, test_acc = evaluate(model, test_loader, criterion, device)
    print(f"  >>> 测试集准确率: {test_acc:.4f} | 训练耗时: {elapsed:.2f}s | "
          f"参数量: {params:,}", flush=True)

    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)
    torch.save({
        "state_dict": model.state_dict(),
        "model_name": name,
        "class_names": args.class_names,
        "cn_to_en": args.cn_to_en,
        "img_size": args.img_size,
        "dataset": args.dataset_name,
        "metrics": {
            "test_acc": round(test_acc, 4),
            "train_time_sec": round(elapsed, 2),
            "params": params,
        },
    }, WEIGHTS_DIR / f"{name}.pth")
    (LOGS_DIR / f"{name}_history.json").write_text(
        json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "model": name,
        "test_acc": round(test_acc, 4),
        "train_time_sec": round(elapsed, 2),
        "params": params,
        "history": history,
    }


def plot_history(results, path):
    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    colors = ["#ff8fb8", "#c9b8ff", "#9fe3c8", "#ffd98e", "#ffb98a", "#8fb8ff"]
    for i, result in enumerate(results):
        epochs = [h["epoch"] for h in result["history"]]
        axes[0].plot(epochs, [h["train_acc"] for h in result["history"]],
                     marker="o", linewidth=1.8, color=colors[i % len(colors)],
                     label=f"{result['model']} train")
        axes[0].plot(epochs, [h["val_acc"] for h in result["history"]],
                     marker="s", linestyle="--", linewidth=1.5,
                     color=colors[i % len(colors)], alpha=0.75,
                     label=f"{result['model']} val")
        axes[1].plot(epochs, [h["train_loss"] for h in result["history"]],
                     marker="o", linewidth=1.8, color=colors[i % len(colors)],
                     label=f"{result['model']} train")
        axes[1].plot(epochs, [h["val_loss"] for h in result["history"]],
                     marker="s", linestyle="--", linewidth=1.5,
                     color=colors[i % len(colors)], alpha=0.75,
                     label=f"{result['model']} val")
    axes[0].set_title("Accuracy")
    axes[0].set_xlabel("Epoch")
    axes[0].set_ylabel("Accuracy")
    axes[0].grid(alpha=0.25)
    axes[0].legend(fontsize=7, ncol=2)
    axes[1].set_title("Loss")
    axes[1].set_xlabel("Epoch")
    axes[1].set_ylabel("Loss")
    axes[1].grid(alpha=0.25)
    axes[1].legend(fontsize=7, ncol=2)
    fig.tight_layout()
    fig.savefig(path, dpi=160)
    plt.close(fig)


def write_tables(results, dataset_name):
    csv_path = LAB_ROOT / "comparison_results.csv"
    md_path = LAB_ROOT / "comparison_results.md"
    with csv_path.open("w", newline="", encoding="utf-8-sig") as f:
        writer = csv.writer(f)
        writer.writerow(["模型", "测试集准确率", "训练耗时(秒)", "参数量", "数据集"])
        for r in results:
            writer.writerow([r["model"], f"{r['test_acc']:.4f}",
                             f"{r['train_time_sec']:.2f}", r["params"], dataset_name])
    lines = [
        "# 5 个模型对比实验结果",
        "",
        f"数据集：{dataset_name}",
        "",
        "| 模型 | 测试集准确率 | 训练耗时（秒） | 参数量 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for r in results:
        lines.append(f"| {r['model']} | {r['test_acc']:.2%} | "
                     f"{r['train_time_sec']:.2f} | {r['params']:,} |")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="快速跑通 5 个图像分类模型")
    parser.add_argument("--dataset", choices=["clothing", "cifar100"], default="clothing")
    parser.add_argument("--img-size", type=int, default=64)
    parser.add_argument("--epochs", type=int, default=2)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=1e-3)
    parser.add_argument("--train-limit", type=int, default=1000)
    parser.add_argument("--test-limit", type=int, default=500)
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--models", default="SimpleCNN,AlexNet,VGG16,MobileNetV2,ResNet50")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    set_seed(args.seed)
    torch.set_num_threads(max(1, args.threads))
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    WEIGHTS_DIR.mkdir(parents=True, exist_ok=True)

    if args.dataset == "clothing":
        train_loader, test_loader, class_names, cn_to_en, dataset_name = \
            build_clothing_data(args.img_size, args.batch_size)
    else:
        train_loader, test_loader, class_names, cn_to_en, dataset_name = \
            build_cifar100_data(args.img_size, args.batch_size,
                                args.train_limit, args.test_limit)

    args.class_names = class_names
    args.cn_to_en = cn_to_en
    args.dataset_name = dataset_name
    num_classes = len(class_names)

    print("=" * 78)
    print(f"5 模型对比实验 | 数据集：{dataset_name} | 类别数：{num_classes}")
    print(f"设备：{device} | 输入：{args.img_size}×{args.img_size} | "
          f"epochs：{args.epochs} | batch：{args.batch_size}")
    print(f"训练样本：{len(train_loader.dataset)} | 测试样本：{len(test_loader.dataset)}")
    print("训练增强：随机裁剪 + 随机水平翻转 + 色彩抖动；测试：仅 resize + 归一化")
    print("=" * 78)

    selected = [name.strip() for name in args.models.split(",") if name.strip()]
    results = []
    for name in selected:
        if name not in MODEL_BUILDERS:
            print(f"跳过未知模型：{name}")
            continue
        print(f"\n--- 开始训练 {name} ---", flush=True)
        model = MODEL_BUILDERS[name](num_classes=num_classes)
        result = train_one_model(name, model, train_loader, test_loader, args, device)
        results.append(result)

    plot_history(results, LOGS_DIR / "training_curves.png")
    write_tables(results, dataset_name)

    print("\n" + "=" * 78)
    print("5 模型对比结果")
    print(f"{'模型':<14}{'测试准确率':>12}{'训练耗时(s)':>15}{'参数量':>16}")
    for r in results:
        print(f"{r['model']:<14}{r['test_acc']:>12.4f}"
              f"{r['train_time_sec']:>15.2f}{r['params']:>16,}")
    print("=" * 78)
    print(f"权重目录：{WEIGHTS_DIR}")
    print(f"日志目录：{LOGS_DIR}")
    print(f"对比表格：{LAB_ROOT / 'comparison_results.md'}")
    print(f"训练曲线：{LOGS_DIR / 'training_curves.png'}")


if __name__ == "__main__":
    main()
