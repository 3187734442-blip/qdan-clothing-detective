# -*- coding: utf-8 -*-
"""
train_alexnet.py
功能：使用爬虫采集的 5 类服装数据集训练 PyTorch 版 AlexNet，并保存权重与训练历史。
网络：5 层卷积 + 3 层全连接，Conv1(11x11, stride4)、Conv2(5x5)、Conv3~Conv5(3x3)，
      含 BatchNorm、ReLU、MaxPool 与 Dropout，输入尺寸 227x227。
数据：data/train、data/val，类别映射读取 data/classes.json。
增强：训练阶段随机裁剪、随机水平翻转、色彩抖动；验证阶段仅 resize + 归一化。
输出：
    models/alexnet.pth           最优 AlexNet 权重（含类别映射与训练元信息）
    models/alexnet_history.json  每轮 loss / acc / val_loss / val_acc
    training_alexnet.png         AlexNet 训练曲线
运行：
    python train_alexnet.py --epochs 3 --batch-size 16
"""

import argparse
import copy
import json
import sys
import time

# 先导入 common：其中包含 torch 导入前的 Windows DLL 兼容修复
from common import (BASE_DIR, MEAN, MODEL_DIR, STD, TRAIN_DIR, VAL_DIR,
                    check_dataset_classes, get_device, load_class_mapping, log,
                    plot_training_history, set_seed)

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

ALEXNET_IMG_SIZE = 227
ALEXNET_PATH = MODEL_DIR / "alexnet.pth"
ALEXNET_HISTORY_JSON = MODEL_DIR / "alexnet_history.json"
ALEXNET_PLOT = BASE_DIR / "training_alexnet.png"


class AlexNet(nn.Module):
    """PyTorch 版 AlexNet：5 层卷积 + 3 层全连接。"""

    def __init__(self, num_classes=5, dropout=0.5):
        super().__init__()
        self.features = nn.Sequential(
            # Conv1: 96 x 11x11, stride 4 + ReLU + BN + MaxPool
            nn.Conv2d(3, 96, kernel_size=11, stride=4, padding=2),
            nn.ReLU(inplace=True),
            nn.BatchNorm2d(96),
            nn.MaxPool2d(kernel_size=3, stride=2),
            # Conv2: 256 x 5x5, stride 1 + ReLU + BN + MaxPool
            nn.Conv2d(96, 256, kernel_size=5, padding=2),
            nn.ReLU(inplace=True),
            nn.BatchNorm2d(256),
            nn.MaxPool2d(kernel_size=3, stride=2),
            # Conv3 ~ Conv5: 3x3 卷积 + ReLU
            nn.Conv2d(256, 384, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(384, 384, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(384, 256, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=3, stride=2),
            # 227 输入经 5 次下采样后为 6x6，这里固定为 6x6 以匹配全连接层
            nn.AdaptiveAvgPool2d((6, 6)),
        )
        self.classifier = nn.Sequential(
            nn.Dropout(dropout),
            nn.Linear(256 * 6 * 6, 4096),
            nn.ReLU(inplace=True),
            nn.Dropout(dropout),
            nn.Linear(4096, 4096),
            nn.ReLU(inplace=True),
            nn.Linear(4096, num_classes),
        )
        self._initialize_weights()

    def _initialize_weights(self):
        for layer in self.modules():
            if isinstance(layer, nn.Conv2d):
                nn.init.kaiming_normal_(layer.weight, mode="fan_out", nonlinearity="relu")
                if layer.bias is not None:
                    nn.init.zeros_(layer.bias)
            elif isinstance(layer, nn.BatchNorm2d):
                nn.init.ones_(layer.weight)
                nn.init.zeros_(layer.bias)
            elif isinstance(layer, nn.Linear):
                nn.init.normal_(layer.weight, 0, 0.01)
                nn.init.zeros_(layer.bias)

    def forward(self, x):
        return self.classifier(self.features(x).flatten(1))


def build_transforms(img_size=ALEXNET_IMG_SIZE, train=True):
    """训练阶段启用完整数据增强；验证/推理阶段只做 resize + 归一化。"""
    if train:
        return transforms.Compose([
            transforms.RandomResizedCrop(img_size, scale=(0.7, 1.0)),
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.05),
            transforms.ToTensor(),
            transforms.Normalize(MEAN, STD),
        ])
    return transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])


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
            num_classes = outputs.size(1)
            per_correct, per_total = [0] * num_classes, [0] * num_classes
        for target, pred in zip(labels.tolist(), preds.tolist()):
            per_total[target] += 1
            if target == pred:
                per_correct[target] += 1
    return total_loss / max(total, 1), correct / max(total, 1), per_correct, per_total


def main():
    parser = argparse.ArgumentParser(description="训练服装分类 AlexNet 模型")
    parser.add_argument("--epochs", type=int, default=15)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--lr", type=float, default=5e-3)
    parser.add_argument("--momentum", type=float, default=0.9)
    parser.add_argument("--weight-decay", type=float, default=5e-4)
    parser.add_argument("--img-size", type=int, default=ALEXNET_IMG_SIZE)
    parser.add_argument("--patience", type=int, default=3, help="早停耐心值")
    parser.add_argument("--min-delta", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    if args.img_size != ALEXNET_IMG_SIZE:
        log(f"错误：AlexNet 全连接层按输入 {ALEXNET_IMG_SIZE} 构建，"
            f"请勿修改 --img-size（当前 {args.img_size}）")
        sys.exit(1)

    set_seed(args.seed)
    torch.set_num_threads(max(1, min(8, torch.get_num_threads())))
    device = get_device()

    train_loader, val_loader, class_names, mapping = build_loaders(
        args.img_size, args.batch_size)

    log("=" * 64)
    log("AlexNet 训练开始")
    log(f"设备：{device}")
    log(f"类别顺序：{list(enumerate(class_names))}")
    log(f"训练样本：{len(train_loader.dataset)}，验证样本：{len(val_loader.dataset)}")
    log(f"输入尺寸：{args.img_size}，batch：{args.batch_size}，"
        f"epochs：{args.epochs}，早停耐心：{args.patience}")
    log("训练增强：随机裁剪 + 随机水平翻转 + 色彩抖动")
    log("验证/推理：仅 Resize + Normalize（无增强）")
    log("=" * 64)

    model = AlexNet(len(class_names)).to(device)
    n_params = sum(p.numel() for p in model.parameters())
    log(f"模型参数量：{n_params:,}")

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.SGD(model.parameters(), lr=args.lr,
                          momentum=args.momentum, weight_decay=args.weight_decay)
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
                "model_name": "AlexNet",
                "model_type": "alexnet",
                "arch": "alexnet",
                "num_params": n_params,
            }, ALEXNET_PATH)
            log(f"  -> 已保存最优模型（val_acc={best_acc:.4f}）到 {ALEXNET_PATH}")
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
    log("AlexNet 训练完成")
    log(f"最优验证准确率：{best_acc:.4f}（Epoch {best_epoch}）")
    log(f"模型文件：{ALEXNET_PATH}")
    log("各类别验证准确率：")
    for i, name in enumerate(class_names):
        log(f"  {name} ({mapping['cn_to_en'][name]}): "
            f"{per_correct[i] / max(per_total[i], 1):.4f} "
            f"({per_correct[i]}/{per_total[i]})")

    with open(ALEXNET_HISTORY_JSON, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    log(f"训练历史：{ALEXNET_HISTORY_JSON}")

    plot_path = plot_training_history(history, ALEXNET_PLOT)
    log(f"训练曲线已保存：{plot_path}")
    log("下一步：重启后端服务，在图片识别页选择 AlexNet 进行识别")
    log("=" * 64)


if __name__ == "__main__":
    main()
