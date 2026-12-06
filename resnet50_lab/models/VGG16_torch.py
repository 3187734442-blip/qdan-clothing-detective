# -*- coding: utf-8 -*-
"""VGG16 的 PyTorch 版本，使用自适应池化适配 64×64 小输入。"""

import torch.nn as nn
from torchvision import models


class VGG16(nn.Module):
    def __init__(self, num_classes=100):
        super().__init__()
        backbone = models.vgg16(weights=None)
        self.features = backbone.features
        self.avgpool = nn.AdaptiveAvgPool2d((7, 7))
        self.classifier = nn.Sequential(
            nn.Linear(512 * 7 * 7, 4096), nn.ReLU(inplace=True), nn.Dropout(0.5),
            nn.Linear(4096, 4096), nn.ReLU(inplace=True), nn.Dropout(0.5),
            nn.Linear(4096, num_classes),
        )

    def forward(self, x):
        x = self.avgpool(self.features(x))
        return self.classifier(x.flatten(1))
