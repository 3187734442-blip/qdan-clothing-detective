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

from ..config import FIXED_CATEGORIES, STUDENT_PATH, TEACHER_PATH


class ModelRunner:
    def __init__(self, model_path: Path, student: bool = False):
        checkpoint = torch.load(model_path, map_location="cpu")
        class_names = checkpoint["class_names"]
        if student:
            model = models.mobilenet_v3_small(weights=None)
            model.classifier[-1] = nn.Linear(model.classifier[-1].in_features, len(class_names))
        else:
            model = models.resnet18(weights=None)
            model.fc = nn.Linear(model.fc.in_features, len(class_names))
        model.load_state_dict(checkpoint["state_dict"])
        model.eval()

        self.model = model
        self.checkpoint = checkpoint
        self.class_names = class_names
        self.img_size = checkpoint.get("img_size", 128)
        self.cn_to_en = checkpoint.get("cn_to_en", {})
        self.transform = transforms.Compose([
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
        self.class_names = []
        self.cn_to_en = {}
        self.load_error = None
        self._load_lock = threading.Lock()
        self._inference_lock = threading.Lock()

    @property
    def ready(self) -> bool:
        return self.teacher is not None and self.student is not None

    def initialize(self) -> None:
        with self._load_lock:
            if self.ready:
                return
            try:
                teacher = ModelRunner(TEACHER_PATH, student=False)
                student = ModelRunner(STUDENT_PATH, student=True)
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
                self.load_error = str(exc)

    def status(self) -> dict:
        model_info = []
        for key, label, runner in (
            ("teacher", "教师模型 ResNet18", self.teacher),
            ("student", "学生模型 MobileNetV3-Small", self.student),
        ):
            model_info.append({
                "key": key,
                "label": label,
                "loaded": runner is not None,
                "parameters": sum(p.numel() for p in runner.model.parameters()) if runner else 0,
                "val_acc": runner.checkpoint.get("val_acc", 0.0) if runner else 0.0,
            })
        return {
            "ready": self.ready,
            "categories": self.class_names,
            "models": model_info,
            "error": self.load_error,
        }

    def predict(self, image_path: Path, mode: str = "ensemble") -> dict:
        if not self.ready:
            raise RuntimeError("模型尚未就绪")
        if mode not in {"teacher", "student", "ensemble"}:
            raise ValueError("不支持的推理模式")

        with Image.open(image_path) as source:
            image = source.convert("RGB")

        with self._inference_lock, torch.no_grad():
            if mode == "teacher":
                probabilities = self.teacher.probabilities(image)
            elif mode == "student":
                probabilities = self.student.probabilities(image)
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
