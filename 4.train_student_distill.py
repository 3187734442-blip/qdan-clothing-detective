# -*- coding: utf-8 -*-
"""
4.train_student_distill.py
功能：以 ResNet18 教师模型做知识蒸馏，训练轻量 CNN 学生模型（20 个 epoch + 早停）。
输出：
    models/student_distill.pth    最优学生模型
    models/distill_history.json   蒸馏训练指标
运行：
    python 4.train_student_distill.py
    python 4.train_student_distill.py --epochs 20 --temperature 4 --alpha 0.5
损失：
    Loss = alpha * CE(学生, 硬标签) + (1 - alpha) * T^2 * KL(教师软标签 || 学生软标签)
"""

import argparse
import copy
import json
import sys
import time

# 先导入 common：其中包含 torch 导入前的环境兼容修复
from common import (DISTILL_HISTORY_JSON, IMG_SIZE, MEAN, MODEL_DIR, STD,
                    STUDENT_PATH, TEACHER_PATH, TRAIN_DIR, VAL_DIR,
                    build_student, build_transforms, check_dataset_classes,
                    get_device, load_class_mapping, load_model_from_checkpoint,
                    log, set_seed)

import torch
import torch.nn as nn
import torch.nn.functional as F
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets


def build_loaders(img_size, batch_size):
    mapping = load_class_mapping()
    train_ds = datasets.ImageFolder(
        str(TRAIN_DIR), transform=build_transforms(img_size, train=True, mild=True))
    val_ds = datasets.ImageFolder(str(VAL_DIR),
                                  transform=build_transforms(img_size, train=False))
    check_dataset_classes(train_ds.classes, mapping)
    check_dataset_classes(val_ds.classes, mapping)
    train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True,
                              num_workers=0)
    val_loader = DataLoader(val_ds, batch_size=batch_size, shuffle=False,
                            num_workers=0)
    return train_loader, val_loader, train_ds.classes


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    correct = total = 0
    per_correct = per_total = None
    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        outputs = model(images)
        _, preds = outputs.max(1)
        correct += (preds == labels).sum().item()
        total += labels.size(0)
        if per_correct is None:
            num_classes = outputs.size(1)
            per_correct, per_total = [0] * num_classes, [0] * num_classes
        for t, p in zip(labels.tolist(), preds.tolist()):
            per_total[t] += 1
            if t == p:
                per_correct[t] += 1
    return correct / max(total, 1), per_correct, per_total


@torch.no_grad()
def benchmark(model, loader, device, max_batches=8):
    """粗略测量 CPU 推理耗时（毫秒/张）。"""
    model.eval()
    total_imgs, total_time = 0, 0.0
    for i, (images, _) in enumerate(loader):
        if i >= max_batches:
            break
        images = images.to(device)
        start = time.time()
        _ = model(images)
        total_time += time.time() - start
        total_imgs += images.size(0)
    return total_time / max(total_imgs, 1) * 1000.0


def main():
    parser = argparse.ArgumentParser(description="ResNet18 知识蒸馏训练轻量学生模型")
    parser.add_argument("--epochs", type=int, default=20)
    parser.add_argument("--batch-size", type=int, default=32)
    parser.add_argument("--lr", type=float, default=5e-4)
    parser.add_argument("--temperature", type=float, default=4.0)
    parser.add_argument("--alpha", type=float, default=0.8,
                        help="硬标签损失权重，1-alpha 为蒸馏损失权重")
    parser.add_argument("--patience", type=int, default=2, help="早停耐心值")
    parser.add_argument("--min-delta", type=float, default=1e-4)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()

    set_seed(args.seed)
    torch.set_num_threads(max(1, min(8, torch.get_num_threads())))
    device = get_device()

    if not TEACHER_PATH.exists():
        log(f"错误：找不到教师模型 {TEACHER_PATH}")
        log("请先运行 python 3.train_teacher.py")
        sys.exit(1)

    mapping = load_class_mapping()
    teacher, teacher_ckpt = load_model_from_checkpoint(TEACHER_PATH, device)
    for p in teacher.parameters():
        p.requires_grad = False
    class_names = teacher_ckpt["class_names"]
    if class_names != mapping["class_names"]:
        log(f"错误：教师模型类别 {class_names} 与 {mapping['class_names']} 不一致")
        sys.exit(1)

    img_size = teacher_ckpt.get("img_size", IMG_SIZE)
    train_loader, val_loader, ds_classes = build_loaders(img_size, args.batch_size)
    if ds_classes != class_names:
        log(f"警告：数据集类别 {ds_classes} 与模型类别 {class_names} 不一致")

    student = build_student(len(class_names), pretrained=True).to(device)
    n_teacher = sum(p.numel() for p in teacher.parameters())
    n_student = sum(p.numel() for p in student.parameters())
    teacher_acc, _, _ = evaluate(teacher, val_loader, device)

    log("=" * 60)
    log("知识蒸馏开始")
    log(f"设备：{device}")
    log(f"教师 ResNet18 参数量：{n_teacher:,}，验证准确率：{teacher_acc:.4f}")
    log(f"学生 MobileNetV3-Small 参数量：{n_student:,}"
        f"（约为教师的 {n_student / n_teacher * 100:.1f}%）")
    log(f"温度 T={args.temperature}，alpha={args.alpha}，"
        f"epochs={args.epochs}，早停耐心：{args.patience}")
    log("=" * 60)

    criterion = nn.CrossEntropyLoss()
    optimizer = optim.AdamW(student.parameters(), lr=args.lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=args.epochs)

    MODEL_DIR.mkdir(parents=True, exist_ok=True)
    best_acc, best_epoch, best_state = 0.0, 0, None
    bad_epochs = 0
    history = []

    for epoch in range(1, args.epochs + 1):
        student.train()
        running_loss = running_ce = running_kd = 0.0
        correct = total = 0
        start = time.time()
        T = args.temperature

        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            optimizer.zero_grad()

            student_logits = student(images)
            with torch.no_grad():
                teacher_logits = teacher(images)

            ce_loss = criterion(student_logits, labels)
            kd_loss = F.kl_div(
                F.log_softmax(student_logits / T, dim=1),
                F.softmax(teacher_logits / T, dim=1),
                reduction="batchmean",
            ) * (T * T)
            loss = args.alpha * ce_loss + (1.0 - args.alpha) * kd_loss

            loss.backward()
            optimizer.step()

            n = images.size(0)
            running_loss += loss.item() * n
            running_ce += ce_loss.item() * n
            running_kd += kd_loss.item() * n
            _, preds = student_logits.max(1)
            correct += (preds == labels).sum().item()
            total += n

        scheduler.step()
        val_acc, _, _ = evaluate(student, val_loader, device)
        elapsed = time.time() - start

        log(f"Epoch [{epoch:02d}/{args.epochs}] "
            f"loss={running_loss / total:.4f} "
            f"(ce={running_ce / total:.4f}, kd={running_kd / total:.4f}) | "
            f"train_acc={correct / total:.4f} val_acc={val_acc:.4f} | {elapsed:.1f}s")

        history.append({
            "epoch": epoch,
            "loss": round(running_loss / total, 4),
            "ce": round(running_ce / total, 4),
            "kd": round(running_kd / total, 4),
            "train_acc": round(correct / total, 4),
            "val_acc": round(val_acc, 4),
            "elapsed": round(elapsed, 1),
        })

        improved = val_acc > best_acc + args.min_delta
        if improved or best_state is None:
            best_acc, best_epoch = val_acc, epoch
            best_state = copy.deepcopy(student.state_dict())
            bad_epochs = 0
            torch.save({
                "state_dict": best_state,
                "class_names": class_names,
                "class_to_idx": teacher_ckpt.get("class_to_idx", mapping["class_to_idx"]),
                "cn_to_en": teacher_ckpt.get("cn_to_en", mapping["cn_to_en"]),
                "img_size": img_size,
                "mean": MEAN,
                "std": STD,
                "val_acc": best_acc,
                "teacher_acc": teacher_acc,
                "temperature": args.temperature,
                "alpha": args.alpha,
                "epoch": epoch,
                "model_name": "MobileNetV3-Small",
                "model_type": "distilled",
                "num_params": n_student,
            }, STUDENT_PATH)
            log(f"  -> 已保存最优学生模型（val_acc={best_acc:.4f}）到 {STUDENT_PATH}")
        else:
            bad_epochs += 1
            log(f"  验证准确率未提升，早停计数 {bad_epochs}/{args.patience}")
            if bad_epochs >= args.patience:
                log(f"  触发早停，提前结束训练（最优 Epoch {best_epoch}）")
                break

    # ---- 最终对比 ----
    student.load_state_dict(best_state)
    student_acc, per_correct, per_total = evaluate(student, val_loader, device)
    teacher_acc, _, _ = evaluate(teacher, val_loader, device)
    teacher_ms = benchmark(teacher, val_loader, device)
    student_ms = benchmark(student, val_loader, device)

    log("=" * 60)
    log("知识蒸馏完成，模型对比：")
    log(f"  教师 ResNet18   ：{teacher_acc * 100:.2f}% | "
        f"参数量 {n_teacher:,} | {teacher_ms:.2f} ms/张")
    log(f"  学生 MobileNetV3-Small：{student_acc * 100:.2f}% | "
        f"参数量 {n_student:,} | {student_ms:.2f} ms/张")
    log(f"  准确率保持：{student_acc / max(teacher_acc, 1e-6) * 100:.1f}%")
    log("各类别学生模型准确率：")
    for i, name in enumerate(class_names):
        log(f"  {name}: {per_correct[i] / max(per_total[i], 1):.4f} "
            f"({per_correct[i]}/{per_total[i]})")
    log(f"学生模型文件：{STUDENT_PATH}")

    with open(DISTILL_HISTORY_JSON, "w", encoding="utf-8") as f:
        json.dump(history, f, ensure_ascii=False, indent=2)
    log("下一步：python 5.classifier_ui.py")
    log("=" * 60)


if __name__ == "__main__":
    main()
