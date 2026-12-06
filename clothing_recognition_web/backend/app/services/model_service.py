import json
import os
import re
import sys
import threading
from pathlib import Path

# 保留原项目对盘符根目录 Python 的 Windows DLL 兼容修复，且必须先于 torch 导入。
if sys.platform == "win32":
    if re.fullmatch(r"[A-Za-z]:", sys.exec_prefix or ""):
        sys.exec_prefix = sys.exec_prefix + os.sep
    if re.fullmatch(r"[A-Za-z]:", sys.prefix or ""):
        sys.prefix = sys.prefix + os.sep

import torch
import torch.nn as nn
from PIL import Image
from torchvision import models, transforms

from ..config import (ALEXNET_HISTORY_PATH, ALEXNET_PATH, DISTILL_HISTORY_PATH,
                      FIXED_CATEGORIES, RESNET34_HISTORY_PATH, RESNET34_PATH,
                      STUDENT_PATH, TEACHER_HISTORY_PATH, TEACHER_PATH)

ALEXNET_IMG_SIZE = 227
LEGACY_MODES = {"teacher": "resnet18", "student": "mobilenetv3_distill"}

MODEL_SPECS = {
    "resnet18": {
        "label": "基础卷积神经网络",
        "model_name": "ResNet18",
        "description": "原有 ResNet18 教师模型，稳健精准的基础 CNN。",
        "path": TEACHER_PATH,
        "history_path": TEACHER_HISTORY_PATH,
        "default_img_size": 128,
        "arch": "resnet18",
    },
    "mobilenetv3_distill": {
        "label": "蒸馏模型",
        "model_name": "MobileNetV3-Small",
        "description": "由 ResNet18 知识蒸馏得到的轻量学生模型，速度快、体积小。",
        "path": STUDENT_PATH,
        "history_path": DISTILL_HISTORY_PATH,
        "default_img_size": 128,
        "arch": "student",
    },
    "alexnet": {
        "label": "AlexNet",
        "model_name": "AlexNet",
        "description": "5 层卷积 + 3 层全连接的经典 CNN，输入尺寸 227×227。",
        "path": ALEXNET_PATH,
        "history_path": ALEXNET_HISTORY_PATH,
        "default_img_size": ALEXNET_IMG_SIZE,
        "arch": "alexnet",
    },
    "resnet34": {
        "label": "ResNet34",
        "model_name": "ResNet34",
        "description": "更深层的特征侦探，擅长捕捉服装细节。",
        "path": RESNET34_PATH,
        "history_path": RESNET34_HISTORY_PATH,
        "default_img_size": 128,
        "arch": "resnet34",
    },
}


class ModelUnavailableError(RuntimeError):
    """指定模型权重缺失或未成功加载时抛出，由接口转换为 503。"""


class AlexNet(nn.Module):
    """与 train_alexnet.py 完全一致的 AlexNet 推理结构。"""

    def __init__(self, num_classes=5, dropout=0.5):
        super().__init__()
        self.features = nn.Sequential(
            nn.Conv2d(3, 96, kernel_size=11, stride=4, padding=2),
            nn.ReLU(inplace=True),
            nn.BatchNorm2d(96),
            nn.MaxPool2d(kernel_size=3, stride=2),
            nn.Conv2d(96, 256, kernel_size=5, padding=2),
            nn.ReLU(inplace=True),
            nn.BatchNorm2d(256),
            nn.MaxPool2d(kernel_size=3, stride=2),
            nn.Conv2d(256, 384, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(384, 384, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.Conv2d(384, 256, kernel_size=3, padding=1),
            nn.ReLU(inplace=True),
            nn.MaxPool2d(kernel_size=3, stride=2),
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

    def forward(self, x):
        return self.classifier(self.features(x).flatten(1))


class ModelRunner:
    def __init__(self, model_path: Path, arch: str):
        checkpoint = torch.load(model_path, map_location="cpu")
        class_names = checkpoint["class_names"]
        if arch == "student":
            model = models.mobilenet_v3_small(weights=None)
            model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, len(class_names))
        elif arch == "alexnet":
            model = AlexNet(len(class_names))
        elif arch == "resnet34":
            model = models.resnet34(weights=None)
            model.fc = nn.Linear(model.fc.in_features, len(class_names))
        else:
            model = models.resnet18(weights=None)
            model.fc = nn.Linear(model.fc.in_features, len(class_names))
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()

        self.model = model
        self.checkpoint = checkpoint
        self.class_names = class_names
        self.img_size = int(checkpoint.get(
            "img_size", ALEXNET_IMG_SIZE if arch == "alexnet" else 128))
        self.cn_to_en = checkpoint.get("cn_to_en", {})
        self.transform = transforms.Compose([
            # 推理阶段只做 resize + 归一化，不使用任何数据增强。
            transforms.Resize((self.img_size, self.img_size)),
            transforms.ToTensor(),
            transforms.Normalize(
                checkpoint.get("mean", [0.5, 0.5, 0.5]),
                checkpoint.get("std", [0.5, 0.5, 0.5]),
            ),
        ])

    @torch.no_grad()
    def probabilities(self, image: Image.Image) -> dict[str, float]:
        tensor = self.transform(image).unsqueeze(0)
        probabilities = torch.softmax(self.model(tensor), dim=1)[0]
        return {
            name: float(probability)
            for name, probability in zip(self.class_names, probabilities.tolist())
        }


class ModelService:
    def __init__(self):
        self.teacher = None
        self.student = None
        self.alexnet = None
        self.resnet34 = None
        self.class_names = []
        self.cn_to_en = {}
        self.load_error = None
        self.alexnet_error = None
        self.resnet34_error = None
        self._load_lock = threading.Lock()
        self._inference_lock = threading.Lock()
        self._initialized = False

    @property
    def ready(self) -> bool:
        return any((self.teacher, self.student, self.alexnet, self.resnet34))

    def _runner(self, mode: str):
        return {
            "resnet18": self.teacher,
            "mobilenetv3_distill": self.student,
            "alexnet": self.alexnet,
            "resnet34": self.resnet34,
        }.get(mode)

    @staticmethod
    def normalize_mode(mode: str) -> str:
        return LEGACY_MODES.get(mode, mode)

    def is_mode_ready(self, mode: str) -> bool:
        mode = self.normalize_mode(mode)
        if mode == "ensemble":
            return self.teacher is not None and self.student is not None
        return self._runner(mode) is not None

    def initialize(self) -> None:
        with self._load_lock:
            if self._initialized:
                return
            self._initialized = True

            # 教师 / 学生模型保持原有成对加载与校验逻辑。
            try:
                teacher = ModelRunner(TEACHER_PATH, "resnet18")
                student = ModelRunner(STUDENT_PATH, "student")
                if teacher.class_names != student.class_names:
                    raise RuntimeError("教师模型与学生模型的类别顺序不一致")
                if len(teacher.class_names) != 5 or set(teacher.class_names) != FIXED_CATEGORIES:
                    raise RuntimeError("模型类别与固定的五个服装类别不一致")
                self.teacher = teacher
                self.student = student
                self.class_names = teacher.class_names
                self.cn_to_en = teacher.cn_to_en
                self.load_error = None
            except Exception as exc:
                self.teacher = None
                self.student = None
                self.class_names = []
                self.cn_to_en = {}
                self.load_error = str(exc)

            # AlexNet 独立加载，缺失或损坏不影响原有模型使用。
            try:
                alexnet = ModelRunner(ALEXNET_PATH, "alexnet")
                if len(alexnet.class_names) != 5 or set(alexnet.class_names) != FIXED_CATEGORIES:
                    raise RuntimeError("AlexNet 类别与固定的五个服装类别不一致")
                if self.class_names and alexnet.class_names != self.class_names:
                    raise RuntimeError("AlexNet 与教师模型的类别顺序不一致")
                self.alexnet = alexnet
                self.alexnet_error = None
                if not self.class_names:
                    self.class_names = alexnet.class_names
                    self.cn_to_en = alexnet.cn_to_en
            except Exception as exc:
                self.alexnet = None
                self.alexnet_error = str(exc)

            # ResNet34 独立加载，缺失或损坏不影响其他模型。
            try:
                resnet34 = ModelRunner(RESNET34_PATH, "resnet34")
                if len(resnet34.class_names) != 5 or set(resnet34.class_names) != FIXED_CATEGORIES:
                    raise RuntimeError("ResNet34 类别与固定的五个服装类别不一致")
                if self.class_names and resnet34.class_names != self.class_names:
                    raise RuntimeError("ResNet34 与教师模型的类别顺序不一致")
                self.resnet34 = resnet34
                self.resnet34_error = None
                if not self.class_names:
                    self.class_names = resnet34.class_names
                    self.cn_to_en = resnet34.cn_to_en
            except Exception as exc:
                self.resnet34 = None
                self.resnet34_error = str(exc)

    def _model_summaries(self) -> list[dict]:
        summaries = []
        for key, spec in MODEL_SPECS.items():
            runner = self._runner(key)
            weight_path = spec["path"]
            weight_exists = weight_path.exists()
            weight_size = weight_path.stat().st_size if weight_exists else 0
            history_count = self._history_count(spec["history_path"])
            if runner is not None:
                parameters = sum(p.numel() for p in runner.model.parameters())
                val_acc = runner.checkpoint.get("val_acc")
                img_size = runner.img_size
                error = None
            else:
                parameters = None
                val_acc = None
                img_size = spec["default_img_size"]
                error = {
                    "alexnet": self.alexnet_error,
                    "resnet34": self.resnet34_error,
                }.get(key, self.load_error)
            summaries.append({
                "key": key,
                "label": spec["label"],
                "model_name": spec["model_name"],
                "description": spec["description"],
                "weight_file": weight_path.name,
                "weight_exists": weight_exists,
                "weight_size": weight_size,
                "loaded": runner is not None,
                "parameters": parameters,
                "val_acc": val_acc,
                "input_size": [img_size, img_size],
                "history_available": history_count > 0,
                "history_epochs": history_count,
                "error": error,
            })
        return summaries

    @staticmethod
    def _history_count(path: Path) -> int:
        data = ModelService._read_history(path)
        return len(data) if data else 0

    @staticmethod
    def _read_history(path: Path):
        if not path.exists():
            return None
        try:
            with open(path, encoding="utf-8") as file:
                data = json.load(file)
            return data if isinstance(data, list) else None
        except (OSError, json.JSONDecodeError):
            return None

    def status(self) -> dict:
        return {
            "ready": self.ready,
            "categories": self.class_names,
            "models": self._model_summaries(),
            "error": self.load_error,
        }

    def management_models(self) -> list[dict]:
        return self._model_summaries()

    def history(self, key: str):
        spec = MODEL_SPECS.get(key)
        if spec is None:
            return None
        return self._read_history(spec["history_path"])

    def predict(self, image_path: Path, mode: str = "ensemble") -> dict:
        mode = self.normalize_mode(mode)
        if mode not in {"resnet18", "mobilenetv3_distill", "alexnet", "resnet34", "ensemble"}:
            raise ValueError("不支持的推理模式")

        if mode == "ensemble":
            if self.teacher is None or self.student is None:
                raise ModelUnavailableError("集成预测所需的 ResNet18 或蒸馏模型尚未就绪")
        elif self._runner(mode) is None:
            label = MODEL_SPECS[mode]["label"]
            raise ModelUnavailableError(f"{label} 权重尚未就绪")

        with Image.open(image_path) as source:
            image = source.convert("RGB")

        with self._inference_lock, torch.no_grad():
            if mode == "resnet18":
                probabilities = self.teacher.probabilities(image)
            elif mode == "mobilenetv3_distill":
                probabilities = self.student.probabilities(image)
            elif mode == "alexnet":
                probabilities = self.alexnet.probabilities(image)
            elif mode == "resnet34":
                probabilities = self.resnet34.probabilities(image)
            else:
                teacher_probabilities = self.teacher.probabilities(image)
                student_probabilities = self.student.probabilities(image)
                probabilities = {
                    name: (
                        teacher_probabilities.get(name, 0.0)
                        + student_probabilities.get(name, 0.0)
                    ) / 2.0
                    for name in self.class_names
                }

        ranked = sorted(probabilities.items(), key=lambda item: item[1], reverse=True)
        category, confidence = ranked[0]
        return {
            "category": category,
            "category_en": self.cn_to_en.get(category, category),
            "confidence": confidence,
            "mode": mode,
            "probabilities": [
                {"category": name, "confidence": probability}
                for name, probability in ranked
            ],
        }


model_service = ModelService()
