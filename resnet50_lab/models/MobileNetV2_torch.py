# -*- coding: utf-8 -*-
"""MobileNetV2 的 PyTorch 版本，替换分类头以适配服装 / CIFAR100 类别数。"""

import torch.nn as nn
from torchvision import models


class MobileNetV2(nn.Module):
    def __init__(self, num_classes=100):
        super().__init__()
        backbone = models.mobilenet_v2(weights=None)
        self.features = backbone.features
        in_features = backbone.classifier[-1].in_features
        self.classifier = nn.Sequential(
            nn.Dropout(0.2),
            nn.Linear(in_features, num_classes),
        )

    def forward(self, x):
        x = self.features(x)
        x = nn.functional.adaptive_avg_pool2d(x, 1)
        return self.classifier(x.flatten(1))
