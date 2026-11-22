# -*- coding: utf-8 -*-
"""
6.predict.py
功能：命令行预测 / 验证集评估 / 教师与学生模型对比。
运行：
    python 6.predict.py                          # 随机取一张验证集图片
    python 6.predict.py --image 图片.jpg --topk 3
    python 6.predict.py --eval                   # 验证集准确率
    python 6.predict.py --compare                # 教师 vs 学生
"""

import argparse
import random
import time
from pathlib import Path

# 先导入 common：其中包含 torch 导入前的环境兼容修复
from common import (CN_TO_EN, STUDENT_PATH, TEACHER_PATH, VAL_DIR,
                    build_transforms, get_device, load_model_from_checkpoint,
                    log)

import torch
from PIL import Image
from torchvision import datasets
from torch.utils.data import DataLoader


@torch.no_grad()
def evaluate(model, loader, device):
    model.eval()
    correct = total = 0
    for images, labels in loader:
        images, labels = images.to(device), labels.to(device)
        outputs = model(images)
        _, preds = outputs.max(1)
        correct += (preds == labels).sum().item()
        total += labels.size(0)
    return correct / max(total, 1)


def predict_image(model, class_names, cn_to_en, image, device, img_size, topk):
    tf = build_transforms(img_size, train=False)
    tensor = tf(image).unsqueeze(0).to(device)
    with torch.no_grad():
        probs = torch.softmax(model(tensor), dim=1)[0]
    ranked = sorted(zip(class_names, probs.tolist()), key=lambda kv: kv[1],
                    reverse=True)[:topk]
    for name, p in ranked:
        log(f"  {name} ({cn_to_en.get(name, name)}): {p * 100:.2f}%")


def main():
    parser = argparse.ArgumentParser(description="服装分类命令行预测")
    parser.add_argument("--image", type=str, default=None)
    parser.add_argument("--mode", choices=["teacher", "student"], default="teacher")
    parser.add_argument("--topk", type=int, default=3)
    parser.add_argument("--eval", action="store_true", help="评估验证集准确率")
    parser.add_argument("--compare", action="store_true", help="对比教师与学生")
    args = parser.parse_args()

    device = get_device()
    teacher, t_ckpt = load_model_from_checkpoint(TEACHER_PATH, device)
    student, s_ckpt = load_model_from_checkpoint(STUDENT_PATH, device, student=True)
    class_names = t_ckpt["class_names"]
    cn_to_en = t_ckpt.get("cn_to_en", CN_TO_EN)
    img_size = t_ckpt.get("img_size", 128)

    if args.eval or args.compare:
        val_ds = datasets.ImageFolder(str(VAL_DIR), transform=build_transforms(
            img_size, train=False))
        loader = DataLoader(val_ds, batch_size=32, shuffle=False, num_workers=0)
        t_acc = evaluate(teacher, loader, device)
        s_acc = evaluate(student, loader, device)
        if args.compare:
            n_t = sum(p.numel() for p in teacher.parameters())
            n_s = sum(p.numel() for p in student.parameters())
            log(f"教师 ResNet18  ：{t_acc * 100:.2f}% | 参数量 {n_t:,}")
            log(f"学生 MobileNetV3-Small：{s_acc * 100:.2f}% | 参数量 {n_s:,} "
                f"({n_s / n_t * 100:.1f}%)")
            log(f"准确率保持：{s_acc / max(t_acc, 1e-6) * 100:.1f}%")
        else:
            log(f"教师模型验证集准确率：{t_acc * 100:.2f}%")
            log(f"学生模型验证集准确率：{s_acc * 100:.2f}%")
        if not args.image:
            return

    if args.image:
        image_path = Path(args.image)
    else:
        candidates = [p for p in VAL_DIR.rglob("*")
                      if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}]
        if not candidates:
            log("验证集中没有图片，请用 --image 指定图片")
            return
        image_path = random.choice(candidates)

    log(f"预测图片：{image_path}")
    image = Image.open(image_path).convert("RGB")
    model = teacher if args.mode == "teacher" else student
    log(f"模型：{'教师 ResNet18' if args.mode == 'teacher' else '学生 StudentCNN'}")
    predict_image(model, class_names, cn_to_en, image, device, img_size, args.topk)

    start = time.time()
    predict_image(teacher if args.mode == "teacher" else student, class_names,
                  cn_to_en, image, device, img_size, 1)
    log(f"单张推理耗时：{(time.time() - start) * 1000:.2f} ms")


if __name__ == "__main__":
    main()
