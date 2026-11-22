# -*- coding: utf-8 -*-
"""
common.py
服装分类项目公共模块：路径配置、类别映射、数据增强、模型结构、训练绘图。
所有脚本统一从这里读取路径与类别信息，避免标签顺序错乱。
"""

import json
import os
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 兼容性修复：
# 本机 Python 直接安装在盘符根目录（D:\python.exe），导致 sys.exec_prefix == "D:"，
# torch 在 Windows 上拼接 DLL 目录时会得到 "D:bin" 这样的非法路径并抛出 WinError 87。
# 这里在 import torch 之前把盘符形式的 prefix 补全为绝对路径（仅 Windows 生效）。
# ---------------------------------------------------------------------------
if sys.platform == "win32":
    if re.fullmatch(r"[A-Za-z]:", sys.exec_prefix or ""):
        sys.exec_prefix = sys.exec_prefix + os.sep
    if re.fullmatch(r"[A-Za-z]:", sys.prefix or ""):
        sys.prefix = sys.prefix + os.sep

import torch
import torch.nn as nn
from torchvision import models, transforms

# ---------------------------------------------------------------------------
# 路径：全部以本文件所在目录为基准，保证从任意目录启动都写入项目内部
# ---------------------------------------------------------------------------
BASE_DIR = Path(__file__).resolve().parent
DATA_ROOT = BASE_DIR / "data"
RAW_DIR = DATA_ROOT / "raw"
TRAIN_DIR = DATA_ROOT / "train"
VAL_DIR = DATA_ROOT / "val"
CLASSES_JSON = DATA_ROOT / "classes.json"

MODEL_DIR = BASE_DIR / "models"
TEACHER_PATH = MODEL_DIR / "teacher_resnet18.pth"
STUDENT_PATH = MODEL_DIR / "student_distill.pth"
TEACHER_HISTORY_JSON = MODEL_DIR / "teacher_history.json"
DISTILL_HISTORY_JSON = MODEL_DIR / "distill_history.json"
TRAINING_PLOT = BASE_DIR / "training_history.png"

# 统一超参数，训练 / 蒸馏 / 推理必须完全一致
IMG_SIZE = 128
MEAN = [0.5, 0.5, 0.5]
STD = [0.5, 0.5, 0.5]

# 5 个服装类别的中英文名称（键必须与训练集文件夹名完全一致）
CN_TO_EN = {
    "棉服": "Padded Coat",
    "短袖": "T-Shirt",
    "衬衫": "Shirt",
    "鞋子": "Shoes",
    "包": "Bag",
}


def log(msg):
    print(msg, flush=True)


def get_device():
    return torch.device("cuda" if torch.cuda.is_available() else "cpu")


def set_seed(seed=42):
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)


# ---------------------------------------------------------------------------
# 类别映射：由 ImageFolder 的排序规则生成，并固化到 data/classes.json
# ---------------------------------------------------------------------------
def save_class_mapping(class_names):
    """保存类别顺序与中文->英文映射，供后续所有脚本校验。"""
    payload = {
        "class_names": list(class_names),
        "class_to_idx": {name: i for i, name in enumerate(class_names)},
        "cn_to_en": {name: CN_TO_EN.get(name, name) for name in class_names},
    }
    CLASSES_JSON.parent.mkdir(parents=True, exist_ok=True)
    with open(CLASSES_JSON, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)
    return payload


def load_class_mapping():
    """读取 data/classes.json；文件缺失时给出明确提示。"""
    if not CLASSES_JSON.exists():
        raise FileNotFoundError(
            f"找不到类别映射文件 {CLASSES_JSON}，请先运行 python 2.split_dataset.py"
        )
    with open(CLASSES_JSON, encoding="utf-8") as f:
        return json.load(f)


def check_dataset_classes(dataset_classes, mapping):
    """
    强校验：ImageFolder 解析出的类别顺序必须与 classes.json 完全一致。
    一旦不一致立即报错，防止“标签错乱”导致训练结果无意义。
    """
    expected = list(mapping["class_names"])
    actual = list(dataset_classes)
    if actual != expected:
        raise RuntimeError(
            "类别映射不一致，已中止运行以防止标签错乱：\n"
            f"  data/classes.json : {expected}\n"
            f"  当前数据集        : {actual}\n"
            "请确认 data/train 与 data/val 下的类别文件夹没有改名或增删，"
            "或重新执行 python 2.split_dataset.py。"
        )


# ---------------------------------------------------------------------------
# 数据增强：随机裁剪 + 随机水平翻转 + 色彩抖动
# ---------------------------------------------------------------------------
def build_transforms(img_size=IMG_SIZE, train=True, mild=False):
    if train:
        # mild=True 用于轻量学生模型：4 轮训练下适当减弱增强强度
        scale = (0.85, 1.0) if mild else (0.7, 1.0)
        jitter = 0.1 if mild else 0.2
        return transforms.Compose([
            transforms.RandomResizedCrop(img_size, scale=scale),        # 随机裁剪
            transforms.RandomHorizontalFlip(p=0.5),                    # 随机水平翻转
            transforms.ColorJitter(brightness=jitter, contrast=jitter,
                                   saturation=jitter),                 # 色彩抖动
            transforms.ToTensor(),
            transforms.Normalize(MEAN, STD),
        ])
    return transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])


# ---------------------------------------------------------------------------
# 模型结构
# ---------------------------------------------------------------------------
def build_teacher(num_classes, pretrained=False):
    """教师模型：ResNet18。"""
    if pretrained:
        try:
            weights = models.ResNet18_Weights.DEFAULT
            model = models.resnet18(weights=weights)
        except Exception as e:
            log(f"预训练权重加载失败（{e}），改为从零训练 ResNet18")
            model = models.resnet18(weights=None)
    else:
        model = models.resnet18(weights=None)
    model.fc = nn.Linear(model.fc.in_features, num_classes)
    return model


def build_student(num_classes, pretrained=False):
    """
    学生模型：MobileNetV3-Small，轻量 CNN（深度可分离卷积），
    参数量约为 ResNet18 教师的 1/7。
    """
    if pretrained:
        try:
            model = models.mobilenet_v3_small(
                weights=models.MobileNet_V3_Small_Weights.DEFAULT)
        except Exception as e:
            log(f"学生预训练权重加载失败（{e}），改为从零训练 MobileNetV3-Small")
            model = models.mobilenet_v3_small(weights=None)
    else:
        model = models.mobilenet_v3_small(weights=None)
    model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, num_classes)
    return model


def load_model_from_checkpoint(path, device, student=False):
    """按 checkpoint 中记录的类别顺序构建模型并加载权重。"""
    ckpt = torch.load(path, map_location=device)
    class_names = ckpt["class_names"]
    model = (build_student(len(class_names), pretrained=False) if student
             else build_teacher(len(class_names), pretrained=False))
    model.load_state_dict(ckpt["state_dict"])
    model.to(device).eval()
    return model, ckpt


# ---------------------------------------------------------------------------
# 训练曲线：左右两个子图（准确率 / 损失）
# ---------------------------------------------------------------------------
def plot_training_history(history, out_path=TRAINING_PLOT):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.rcParams["font.sans-serif"] = ["Microsoft YaHei", "SimHei",
                                       "Arial Unicode MS", "DejaVu Sans"]
    plt.rcParams["axes.unicode_minus"] = False

    epochs = [h["epoch"] for h in history]
    fig, (ax_acc, ax_loss) = plt.subplots(1, 2, figsize=(12, 4.8))

    # 左图：准确率
    ax_acc.plot(epochs, [h["train_acc"] for h in history],
                color="#1f77b4", marker="o", linewidth=2, label="训练准确率")
    ax_acc.plot(epochs, [h["val_acc"] for h in history],
                color="#8e44ad", marker="o", linewidth=2, label="验证准确率")
    ax_acc.set_title("模型准确率", fontsize=14)
    ax_acc.set_xlabel("Epoch")
    ax_acc.set_ylabel("Accuracy")
    ax_acc.set_xticks(epochs)
    ax_acc.grid(True, linestyle="--", alpha=0.5)
    ax_acc.legend()

    # 右图：损失
    ax_loss.plot(epochs, [h["train_loss"] for h in history],
                 color="#f39c12", marker="o", linewidth=2, label="训练损失")
    ax_loss.plot(epochs, [h["val_loss"] for h in history],
                 color="#e74c3c", marker="o", linewidth=2, label="验证损失")
    ax_loss.set_title("模型损失", fontsize=14)
    ax_loss.set_xlabel("Epoch")
    ax_loss.set_ylabel("Loss")
    ax_loss.set_xticks(epochs)
    ax_loss.grid(True, linestyle="--", alpha=0.5)
    ax_loss.legend()

    fig.tight_layout()
    fig.savefig(out_path, dpi=150, bbox_inches="tight")
    plt.close(fig)
    return out_path
