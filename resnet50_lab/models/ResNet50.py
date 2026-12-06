# -*- coding: utf-8 -*-
"""
ResNet50.py
Keras / TensorFlow 手写 ResNet50（报告关键代码，需安装 TensorFlow 后运行）。
严格对应 ResNet50 理论 PPT：
- Bottleneck：1×1 降维、3×3 卷积、1×1 升维
- Identity Block：维度不变，可直接串联
- Conv Block：shortcut 加 1×1 卷积，调整通道与特征图尺寸
- conv1 ~ conv5.x 与 AveragePooling 分类头
不调用 tf.keras.applications.ResNet50。
"""

from tensorflow.keras import Input, Model, layers


def identity_block(X, f, filters, stage, block):
    """
    Identity Block：输入与输出维度一致。
    filters = [f1, f2, f3]，分别对应 1×1、3×3、1×1 卷积通道数。
    """
    f1, f2, f3 = filters
    conv_name = f"res{stage}_identity_{block}"
    bn_name = f"bn{stage}_identity_{block}"
    X_shortcut = X

    X = layers.Conv2D(f1, (1, 1), strides=(1, 1), padding="valid",
                      name=conv_name + "_a")(X)
    X = layers.BatchNormalization(name=bn_name + "_a")(X)
    X = layers.Activation("relu")(X)

    X = layers.Conv2D(f2, (f, f), strides=(1, 1), padding="same",
                      name=conv_name + "_b")(X)
    X = layers.BatchNormalization(name=bn_name + "_b")(X)
    X = layers.Activation("relu")(X)

    X = layers.Conv2D(f3, (1, 1), strides=(1, 1), padding="valid",
                      name=conv_name + "_c")(X)
    X = layers.BatchNormalization(name=bn_name + "_c")(X)

    X = layers.Add()([X, X_shortcut])
    X = layers.Activation("relu")(X)
    return X


def conv_block(X, f, filters, stage, block, s=2):
    """
    Conv Block：shortcut 使用 1×1 卷积调整维度。
    s 为步长，用于每个 stage 第一次下采样。
    """
    f1, f2, f3 = filters
    conv_name = f"res{stage}_conv_{block}"
    bn_name = f"bn{stage}_conv_{block}"
    X_shortcut = X

    X = layers.Conv2D(f1, (1, 1), strides=(s, s), padding="valid",
                      name=conv_name + "_a")(X)
    X = layers.BatchNormalization(name=bn_name + "_a")(X)
    X = layers.Activation("relu")(X)

    X = layers.Conv2D(f2, (f, f), strides=(1, 1), padding="same",
                      name=conv_name + "_b")(X)
    X = layers.BatchNormalization(name=bn_name + "_b")(X)
    X = layers.Activation("relu")(X)

    X = layers.Conv2D(f3, (1, 1), strides=(1, 1), padding="valid",
                      name=conv_name + "_c")(X)
    X = layers.BatchNormalization(name=bn_name + "_c")(X)

    X_shortcut = layers.Conv2D(f3, (1, 1), strides=(s, s), padding="valid",
                               name=conv_name + "_shortcut")(X_shortcut)
    X_shortcut = layers.BatchNormalization(name=bn_name + "_shortcut")(X_shortcut)

    X = layers.Add()([X, X_shortcut])
    X = layers.Activation("relu")(X)
    return X


def ResNet50(input_shape=(224, 224, 3), classes=100):
    """ResNet50 主网络函数：5 个 conv 阶段 + AveragePooling 分类头。"""
    X_input = Input(input_shape)

    # conv1：7×7/2 卷积 + BN + ReLU + 3×3/2 最大池化
    X = layers.Conv2D(64, (7, 7), strides=(2, 2), padding="same",
                      name="conv1")(X_input)
    X = layers.BatchNormalization(name="bn_conv1")(X)
    X = layers.Activation("relu")(X)
    X = layers.MaxPooling2D((3, 3), strides=(2, 2), padding="same")(X)

    # conv2.x：1 个 Conv Block + 2 个 Identity Block，通道 64/64/256
    X = conv_block(X, 3, [64, 64, 256], stage=2, block="a", s=1)
    X = identity_block(X, 3, [64, 64, 256], stage=2, block="b")
    X = identity_block(X, 3, [64, 64, 256], stage=2, block="c")

    # conv3.x：1 个 Conv Block + 3 个 Identity Block，通道 128/128/512
    X = conv_block(X, 3, [128, 128, 512], stage=3, block="a")
    X = identity_block(X, 3, [128, 128, 512], stage=3, block="b")
    X = identity_block(X, 3, [128, 128, 512], stage=3, block="c")
    X = identity_block(X, 3, [128, 128, 512], stage=3, block="d")

    # conv4.x：1 个 Conv Block + 5 个 Identity Block，通道 256/256/1024
    X = conv_block(X, 3, [256, 256, 1024], stage=4, block="a")
    X = identity_block(X, 3, [256, 256, 1024], stage=4, block="b")
    X = identity_block(X, 3, [256, 256, 1024], stage=4, block="c")
    X = identity_block(X, 3, [256, 256, 1024], stage=4, block="d")
    X = identity_block(X, 3, [256, 256, 1024], stage=4, block="e")
    X = identity_block(X, 3, [256, 256, 1024], stage=4, block="f")

    # conv5.x：1 个 Conv Block + 2 个 Identity Block，通道 512/512/2048
    X = conv_block(X, 3, [512, 512, 2048], stage=5, block="a")
    X = identity_block(X, 3, [512, 512, 2048], stage=5, block="b")
    X = identity_block(X, 3, [512, 512, 2048], stage=5, block="c")

    # AveragePooling 分类头：7×7 平均池化 + 全连接
    X = layers.AveragePooling2D((7, 7), name="avg_pool")(X)
    X = layers.Flatten()(X)
    X = layers.Dense(classes, activation="softmax", name="fc100")(X)

    return Model(inputs=X_input, outputs=X, name="ResNet50")


if __name__ == "__main__":
    model = ResNet50(input_shape=(224, 224, 3), classes=100)
    model.summary()
