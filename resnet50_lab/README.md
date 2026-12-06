# ResNet50 与 5 模型对比实验（课程设计实验子工程）

本目录是《Q弹衣衣小侦探》服装识别系统的深度学习实验子工程，用于完成
武昌理工学院《深度学习综合实践》报告中的 ResNet50 原理、5 个模型对比、
训练/预测截图与报告素材。**不修改 Web 系统后端、数据库和前端业务。**

## 1. 目录结构

```text
resnet50_lab/
├─ models/
│  ├─ ResNet50.py              # Keras 手写 ResNet50（报告关键代码，需 TensorFlow）
│  ├─ ResNet50_torch.py        # PyTorch 手写 ResNet50（本机实际运行）
│  ├─ AlexNet_torch.py         # AlexNet
│  ├─ VGG16_torch.py           # VGG16
│  ├─ MobileNetV2_torch.py     # MobileNetV2
│  └─ SimpleCNN_torch.py       # SimpleCNN 基线
├─ logs/                       # 训练历史 JSON、曲线图、控制台日志
├─ weights/                    # 训练权重 .pth / .weights.h5
├─ test/                       # 待测试图片（已放 5 类样例）
├─ ResNet50_train.py           # Keras 训练脚本（报告关键代码）
├─ ResNet50_test.py            # Keras 预测脚本（报告关键代码）
├─ ResNet50_test_torch.py      # PyTorch 预测脚本（实际运行，Top5）
├─ run_5models_torch.py        # 5 模型快速训练与指标统计（实际运行）
├─ cifar100_classes.py         # CIFAR100 100 个类别名
├─ comparison_results.md       # 训练后自动生成
├─ comparison_results.csv      # 训练后自动生成
└─ REPORT_MATERIALS.md         # 可直接粘贴进报告的文本素材
```

## 2. 环境说明

- Python 3.13
- PyTorch 2.15.0 + torchvision 0.29.2（CPU）
- matplotlib、numpy、Pillow
- 如需运行 `ResNet50.py`、`ResNet50_train.py`、`ResNet50_test.py`，需额外安装：
  `pip install tensorflow-cpu==2.22.0`

> 当前课程设计实际运行使用 PyTorch 版本，因为现有虚拟环境未安装 TensorFlow；
> Keras 版本已按实验指导书要求完整给出，安装 TensorFlow 后即可直接运行。

## 3. 数据集放置

### 3.1 服装数据集（默认）

沿用项目已有数据：

```text
data/
├─ train/
│  ├─ 包/
│  ├─ 棉服/
│  ├─ 短袖/
│  ├─ 衬衫/
│  └─ 鞋子/
└─ val/
   ├─ 包/
   ├─ 棉服/
   ├─ 短袖/
   ├─ 衬衫/
   └─ 鞋子/
```

### 3.2 CIFAR100（可选）

`run_5models_torch.py --dataset cifar100` 会自动下载到
`resnet50_lab/data/cifar100`，并按 `--train-limit`、`--test-limit`
抽取小规模子集，适合快速验证。

Keras 版本的 `dataset/` 目录要求：

```text
resnet50_lab/dataset/
├─ train/类别名/图片
├─ val/类别名/图片
└─ test/类别名/图片
```

## 4. 运行顺序

### 第一步：训练 5 个模型

```powershell
Set-Location c:\Users\家有龙宝\Desktop\clothing_recognition
.\clothing_recognition_web\backend\.venv\Scripts\python.exe resnet50_lab\run_5models_torch.py `
  --dataset clothing --epochs 2 --batch-size 32 --img-size 64
```

输出：

- `weights/SimpleCNN.pth`
- `weights/AlexNet.pth`
- `weights/VGG16.pth`
- `weights/MobileNetV2.pth`
- `weights/ResNet50.pth`
- `logs/*_history.json`
- `logs/training_curves.png`
- `comparison_results.md` / `comparison_results.csv`

### 第二步：运行 ResNet50 Top5 预测

```powershell
.\clothing_recognition_web\backend\.venv\Scripts\python.exe resnet50_lab\ResNet50_test_torch.py `
  --weights resnet50_lab\weights\ResNet50.pth `
  --image resnet50_lab\test
```

控制台会输出每张图片的 Top5 标签与概率。

### 第三步：查看训练曲线

直接打开：

```text
resnet50_lab/logs/training_curves.png
```

这是 TensorBoard 无法使用时的备选方案。

### 第四步（可选）：TensorBoard

安装 TensorFlow 后，Keras 训练脚本会写入 `logs/fit`：

```powershell
tensorboard --logdir=resnet50_lab/logs
```

浏览器打开 `http://localhost:6006`，在 Scalars 面板查看
`epoch_loss`、`epoch_accuracy`、`val_loss`、`val_accuracy`。

## 5. Keras 版本运行

先安装 TensorFlow：

```powershell
.\clothing_recognition_web\backend\.venv\Scripts\python.exe -m pip install tensorflow-cpu==2.22.0
```

再按实验指导书准备 `dataset/train、val、test`，运行：

```powershell
python resnet50_lab\ResNet50_train.py --epochs 20 --batch-size 16
python resnet50_lab\ResNet50_test.py --weights resnet50_lab\weights\resnet50_best.weights.h5 --image resnet50_lab\test
```

服装数据集使用 5 类时，需要让 `ResNet50_train.py` 读取 5 类目录，
并在预测时传入：

```powershell
python resnet50_lab\ResNet50_test.py --classes-file data\classes.json
```

## 6. 代码交付标记

| 类型 | 文件 |
| --- | --- |
| 【上交关键代码片段】Keras 手写 ResNet50 | `models/ResNet50.py` |
| 【上交关键代码片段】Keras 训练 | `ResNet50_train.py` |
| 【上交关键代码片段】Keras Top5 预测 | `ResNet50_test.py` |
| 【完整运行代码】PyTorch 手写 ResNet50 | `models/ResNet50_torch.py` |
| 【完整运行代码】5 模型训练与对比 | `run_5models_torch.py` |
| 【完整运行代码】PyTorch Top5 预测 | `ResNet50_test_torch.py` |

## 7. 注意事项

1. ResNet50 为手写 `identity_block`、`conv_block`、`ResNet50`，没有调用
   `tf.keras.applications.ResNet50`，也没有调用 `torchvision.models.resnet50`。
2. 训练阶段启用随机裁剪、随机水平翻转、色彩抖动；测试/预测阶段只做
   resize + 归一化，不做增强。
3. CIFAR100 输入在 Keras 脚本中统一 resize 到 224×224；PyTorch 快速实验
   为节省 CPU 时间统一使用 64×64。
4. `comparison_results.md` 中的准确率、耗时、参数量由脚本自动写入，
   可直接粘贴到报告表格。
