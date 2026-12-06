# -*- coding: utf-8 -*-
"""
ResNet50_torch.py
PyTorch 手写 ResNet50，用于本机实际训练与预测。
网络结构对应 ResNet50 理论 PPT：
- conv1：7×7/2 卷积 + 3×3/2 最大池化
- conv2.x：1 个 Conv Block + 2 个 Identity Block，通道 64/64/256
- conv3.x：1 个 Conv Block + 3 个 Identity Block，通道 128/128/512
- conv4.x：1 个 Conv Block + 5 个 Identity Block，通道 256/256/1024
- conv5.x：1 个 Conv Block + 2 个 Identity Block，通道 512/512/2048
- 分类头：全局平均池化 + 全连接
"""

import torch
import torch.nn as nn


class Bottleneck(nn.Module):
    """ResNet50 的 Bottleneck：1×1 降维 -> 3×3 卷积 -> 1×1 升维。"""

    expansion = 4

    def __init__(self, in_channels, filters, stride=1, downsample=None):
        super().__init__()
        self.conv1 = nn.Conv2d(in_channels, filters, kernel_size=1, bias=False)
        self.bn1 = nn.BatchNorm2d(filters)
        self.conv2 = nn.Conv2d(filters, filters, kernel_size=3, stride=stride,
                               padding=1, bias=False)
        self.bn2 = nn.BatchNorm2d(filters)
        self.conv3 = nn.Conv2d(filters, filters * self.expansion, kernel_size=1,
                               bias=False)
        self.bn3 = nn.BatchNorm2d(filters * self.expansion)
        self.relu = nn.ReLU(inplace=True)
        self.downsample = downsample

    def forward(self, x):
        identity = x
        out = self.relu(self.bn1(self.conv1(x)))
        out = self.relu(self.bn2(self.conv2(out)))
        out = self.bn3(self.conv3(out))
        if self.downsample is not None:
            identity = self.downsample(x)
        out = self.relu(out + identity)
        return out


def identity_block(in_channels, filters):
    """Identity Block：输入输出维度一致，可直接串联，对应 PPT conv2.x~conv5.x。"""
    return Bottleneck(in_channels, filters, stride=1, downsample=None)


def conv_block(in_channels, filters, stride=2):
    """Conv Block：shortcut 使用 1×1 卷积调整通道和尺寸，对应每个 stage 的第一块。"""
    downsample = nn.Sequential(
        nn.Conv2d(in_channels, filters * Bottleneck.expansion,
                  kernel_size=1, stride=stride, bias=False),
        nn.BatchNorm2d(filters * Bottleneck.expansion),
    )
    return Bottleneck(in_channels, filters, stride=stride, downsample=downsample)


def _make_stage(in_channels, filters, blocks, first_stride):
    layers = [conv_block(in_channels, filters, stride=first_stride)]
    current = filters * Bottleneck.expansion
    for _ in range(1, blocks):
        layers.append(identity_block(current, filters))
    return nn.Sequential(*layers), current


def ResNet50(num_classes=100, input_size=64):
    """手写 ResNet50 主网络函数，不调用 torchvision/tf.keras 内置 ResNet50。"""
    return nn.Sequential(
        # conv1：7×7/2 卷积 + BN + ReLU + 3×3/2 最大池化
        nn.Conv2d(3, 64, kernel_size=7, stride=2, padding=3, bias=False),
        nn.BatchNorm2d(64),
        nn.ReLU(inplace=True),
        nn.MaxPool2d(kernel_size=3, stride=2, padding=1),

        # conv2.x：3 个 Bottleneck
        _make_stage(64, 64, blocks=3, first_stride=1)[0],
        # conv3.x：4 个 Bottleneck
        _make_stage(256, 128, blocks=4, first_stride=2)[0],
        # conv4.x：6 个 Bottleneck
        _make_stage(512, 256, blocks=6, first_stride=2)[0],
        # conv5.x：3 个 Bottleneck
        _make_stage(1024, 512, blocks=3, first_stride=2)[0],

        # AveragePooling 分类头
        nn.AdaptiveAvgPool2d(1),
        nn.Flatten(),
        nn.Linear(2048, num_classes),
    )


if __name__ == "__main__":
    model = ResNet50(num_classes=100)
    x = torch.randn(2, 3, 64, 64)
    y = model(x)
    print("ResNet50 输出：", tuple(y.shape))
    print("参数量：", f"{sum(p.numel() for p in model.parameters()):,}")
