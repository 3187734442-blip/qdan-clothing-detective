# -*- coding: utf-8 -*-
"""
ResNet50_test_torch.py
加载 ResNet50 权重，对 test 文件夹中的图片输出 Top5 标签与概率。
兼容服装数据集（5 类）和 CIFAR100（100 类）。
"""

import argparse
from pathlib import Path

import torch
from PIL import Image
from torchvision import transforms

from models.ResNet50_torch import ResNet50

LAB_ROOT = Path(__file__).resolve().parent
MEAN = [0.5, 0.5, 0.5]
STD = [0.5, 0.5, 0.5]
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def load_model(weights_path):
    checkpoint = torch.load(weights_path, map_location="cpu")
    class_names = checkpoint.get("class_names", [])
    model = ResNet50(num_classes=len(class_names))
    model.load_state_dict(checkpoint["state_dict"])
    model.eval()
    return model, checkpoint, class_names


def collect_images(path):
    path = Path(path)
    if path.is_file():
        return [path]
    return sorted([p for p in path.iterdir() if p.suffix.lower() in IMAGE_SUFFIXES])


def main():
    parser = argparse.ArgumentParser(description="ResNet50 Top5 预测")
    parser.add_argument("--weights", default=str(LAB_ROOT / "weights" / "ResNet50.pth"))
    parser.add_argument("--image", default=str(LAB_ROOT / "test"))
    parser.add_argument("--topk", type=int, default=5)
    parser.add_argument("--limit", type=int, default=5)
    args = parser.parse_args()

    weights_path = Path(args.weights)
    if not weights_path.exists():
        raise FileNotFoundError(f"找不到权重：{weights_path}，请先运行 run_5models_torch.py")

    model, checkpoint, class_names = load_model(weights_path)
    img_size = int(checkpoint.get("img_size", 64))
    cn_to_en = checkpoint.get("cn_to_en", {})
    metrics = checkpoint.get("metrics", {})
    preprocess = transforms.Compose([
        transforms.Resize((img_size, img_size)),
        transforms.CenterCrop(img_size),
        transforms.ToTensor(),
        transforms.Normalize(MEAN, STD),
    ])

    images = collect_images(args.image)[: args.limit]
    if not images:
        raise FileNotFoundError(f"测试目录中没有图片：{args.image}")

    print("=" * 72)
    print(f"模型：{checkpoint.get('model_name', 'ResNet50')}")
    print(f"权重：{weights_path}")
    print(f"输入尺寸：{img_size}×{img_size}")
    print(f"类别数：{len(class_names)}")
    print(f"测试准确率：{metrics.get('test_acc', '-')}")
    print(f"参数量：{metrics.get('params', '-')}")
    print("=" * 72)

    with torch.no_grad():
        for image_path in images:
            image = Image.open(image_path).convert("RGB")
            tensor = preprocess(image).unsqueeze(0)
            probabilities = torch.softmax(model(tensor), dim=1)[0]
            top_probs, top_indices = probabilities.topk(min(args.topk, len(class_names)))
            print(f"\n图片：{image_path.name}")
            for rank, (prob, index) in enumerate(zip(top_probs.tolist(), top_indices.tolist()), 1):
                name = class_names[index] if index < len(class_names) else str(index)
                english = cn_to_en.get(name, "")
                label = f"{name} ({english})" if english else name
                print(f"  Top{rank}: {label:<34} {prob * 100:6.2f}%")


if __name__ == "__main__":
    main()
