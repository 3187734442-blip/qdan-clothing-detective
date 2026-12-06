# Q弹衣衣小侦探 · 服装图像识别与衣橱台账系统

> 一个面向儿童的 Q 版动漫涂鸦风服装识别系统：陪小朋友一起认识衣服、学习穿搭、整理自己的小衣橱。

Q弹衣衣小侦探采用马卡龙配色、手绘涂鸦边框、动漫背景与页面/卡片/上传/结果动效，把服装识别做成一场轻松可爱的小侦探游戏。项目包含两部分：

1. **原始训练工程**：服装图片采集、数据集划分、ResNet18 教师模型训练、MobileNetV3-Small 知识蒸馏、AlexNet / ResNet34 / ResNet50 训练与对比、命令行预测与桌面 GUI 识别。
2. **Web 识别系统**：基于 FastAPI + Vue 3 的登录、图片识别、穿搭建议、我的衣橱、衣橱总览、品类图鉴、识别记录、CSV 导出与模型管理。

Web 端直接复用已经训练好的模型权重，不会在运行识别时重新训练模型。

---

## 一、项目介绍

用户上传一张服装图片后，系统可调用 ResNet18、MobileNetV3-Small 蒸馏模型、AlexNet、ResNet34 或集成预测，输出服装类别、置信度与各类别概率，并自动写入识别记录与品类图鉴；识别结果下方会根据品类给出适合儿童的短句穿搭建议。

系统同时提供「我的衣橱」个人台账：用户可以把识别过的衣服收进衣橱，补充备注、标记收藏、随时编辑或移除；图鉴与衣橱是两套独立数据，互不影响。

管理员还可以按品类、日期筛选并导出识别记录 CSV（UTF-8 带 BOM，Excel 打开中文不乱码）。

系统采用双角色设计：管理员可使用完整功能，普通用户可使用图片识别、穿搭建议与本人衣橱。

---

## 二、模型列表（共 5 个）

| 模型 | 类型 | 说明 | Web 识别页 |
| --- | --- | --- | --- |
| AlexNet | 经典 CNN | 5 层卷积 + 3 层全连接，输入 227×227 | 可选 |
| ResNet18 | 基础 CNN | 教师模型，输入 128×128 | 可选 |
| ResNet34 | 残差网络 | 34 层残差网络，输入 128×128 | 可选 |
| ResNet50 | 深层残差网络 | 深层残差结构，用于 `resnet50_lab` 实验与模型对比 | 实验工程 |
| 蒸馏模型 | MobileNetV3-Small | 由 ResNet18 教师模型蒸馏得到，轻量快速 | 可选 |

另外，Web 识别页提供「集成预测」：将 ResNet18 与蒸馏模型的类别概率取平均，得到更稳定的结果。

> 说明：Web 识别页提供 4 个基础模型 + 集成预测；ResNet50 在 `resnet50_lab/` 实验工程中完成训练、指标统计与 5 模型对比。

---

## 三、角色说明

| 角色 | 账号 | 密码 | 权限范围 |
| --- | --- | --- | --- |
| 管理员 | `admin` | `123456` | 图片识别、穿搭建议、我的衣橱、衣橱总览、识别记录、识别记录导出、识别详情、模型管理、模型状态查看 |
| 普通用户 | `user01` | `111111` | 图片识别、穿搭建议、我的衣橱（仅本人数据）、导出本人识别记录 |

权限控制同时作用于前端与后端：

- 前端按登录角色过滤侧边栏与路由；普通用户直接访问 `/`、`/records`、`/models` 会被重定向到图片识别页。
- 后端记录统计、记录列表、记录详情、模型明细与训练历史接口使用管理员权限依赖，普通用户请求返回 `403`。
- 衣橱接口按用户隔离：普通用户访问他人衣橱、修改或删除他人条目返回 `403`；管理员可查看全量。
- 图片识别接口、穿搭建议接口、模型状态接口对两种角色均开放。

系统未开放注册，账号在数据库初始化时自动写入。

---

## 四、功能说明

- **账号登录 / 退出**：共享登录入口，登录后按角色自动分流。
- **衣橱总览（管理员）**：总识别数、近 7 天识别数、平均置信度、品类图鉴数量、近 7 天趋势柱状图、类别分布饼图、品类图鉴卡片；已点亮图鉴可一键加入我的衣橱。
- **图片识别（全部角色）**：上传 JPG / PNG / WebP / BMP 图片（不超过 5MB），选择基础 CNN（ResNet18）、蒸馏模型（MobileNetV3-Small）、AlexNet、ResNet34 或集成预测，查看识别类别、置信度、各类别概率与服装介绍。
- **穿搭建议（全部角色）**：识别成功后，结果卡片下方按品类展示适用场景、搭配提示与小提醒，文案为儿童化短句；规则版实现，不引入新模型。
- **我的衣橱（全部角色）**：展示衣物图片、品类、备注、收藏标记与加入时间；支持编辑备注、收藏 / 取消收藏、删除、分页，以及按品类、收藏状态筛选，数据按本人隔离。
- **识别记录（管理员）**：分页查看历史识别记录、缩略图、类别、识别模式、置信度与识别时间；每条记录可一键加入衣橱。
- **识别记录导出**：支持按品类、开始日期、结束日期筛选并导出 CSV，字段为时间、品类、置信度、使用模型、图片路径、备注。
- **识别详情（管理员）**：查看原图、完整概率分布、模型反馈与归档时间。
- **品类图鉴**：首次识别某个品类后自动点亮对应图鉴，图鉴与衣橱台账为两套数据。
- **模型管理（管理员）**：查看基础模型的权重是否存在、是否加载、参数量、验证准确率、输入尺寸，并查看训练准确率与损失曲线。
- **原始训练与桌面工具**：图片采集、数据划分、教师训练、知识蒸馏、AlexNet / ResNet34 / ResNet50 训练与对比、命令行预测、tkinter GUI 识别。

---

## 五、界面截图

截图统一存放在 `docs/screenshots/` 下，均为当前 Q 版动漫涂鸦风界面。

### 登录页

![登录页](docs/screenshots/login.jpg)

### 衣橱总览

![衣橱总览](docs/screenshots/dashboard.jpg)

### 图片识别与穿搭建议

![识别结果与穿搭建议](docs/screenshots/predict-advice.jpg)

### 我的衣橱

![我的衣橱](docs/screenshots/wardrobe.jpg)

### 识别记录与导出

![识别记录与 CSV 导出](docs/screenshots/records-export.jpg)

### 模型管理

![模型管理](docs/screenshots/models.jpg)

---

## 六、技术栈与环境依赖

### 后端

- Python 3.10+（实测 3.13）
- FastAPI、Uvicorn、SQLAlchemy、SQLite
- PyTorch、Torchvision（CPU 即可）
- Pillow、python-multipart、python-dotenv、itsdangerous、Pydantic

依赖清单见 `clothing_recognition_web/backend/requirements.txt`。

### 前端

- Node.js 18+、npm
- Vue 3、Vite 6、Vue Router、Axios、ECharts、lucide-vue-next

依赖清单见 `clothing_recognition_web/frontend/package.json`。

### 模型文件

Web 识别依赖以下权重文件，**因体积较大不随仓库上传**，需要在本地放置：

```text
models/teacher_resnet18.pth     # 基础 CNN（ResNet18）
models/student_distill.pth      # 蒸馏模型（MobileNetV3-Small）
models/alexnet.pth              # AlexNet
models/resnet34.pth             # ResNet34
```

对应的训练历史文件为 `teacher_history.json`、`distill_history.json`、`alexnet_history.json`、`resnet34_history.json`，模型管理页会读取这些文件绘制训练曲线。ResNet50 实验权重与记录位于 `resnet50_lab/`。

模型路径由 `clothing_recognition_web/backend/app/config.py` 指向项目根目录的 `models/`。单个模型权重缺失时后端仍可启动，但选择该模型识别会返回 `503`，其余模型不受影响。

---

## 七、主要数据表

| 数据表 | 用途 |
| --- | --- |
| `users` | 登录用户，预置管理员与普通用户 |
| `recognition_records` | 自动产生的识别历史：图片、类别、置信度、推理模式、概率及时间 |
| `user_collection` | 用户已点亮的服装品类，用户与品类联合唯一 |
| `wardrobe_items` | 用户主动收纳的个人衣物台账：图片、品类、备注、收藏状态与时间 |

`wardrobe_items` 通过 SQLAlchemy ORM 在启动时自动建表，不影响已有数据。图鉴与衣橱台账是两套独立数据。

---

## 八、启动步骤

### 0. 准备数据集并训练模型（首次使用）

```powershell
Set-Location clothing_recognition

# 爬取 5 类服装图片并划分数据集
python 1.download_data.py --per-class 180
python 2.split_dataset.py

# 训练 AlexNet（训练阶段启用随机裁剪、翻转、色彩抖动）
python train_alexnet.py --epochs 3 --batch-size 16

# 训练 ResNet34（128×128，训练增强，验证/推理仅 resize + 归一化）
python train_resnet34.py --epochs 3 --batch-size 32

# 输出：
# models/alexnet.pth
# models/resnet34.pth
# models/alexnet_history.json
# training_alexnet.png
```

训练完成后需重启后端，模型服务才会加载新的 ResNet34 / AlexNet 权重。ResNet50 实验可参考 `resnet50_lab/README.md`。

### 1. 启动后端

```powershell
Set-Location clothing_recognition_web\backend

# 创建并激活虚拟环境
python -m venv .venv
.\.venv\Scripts\Activate.ps1

# 安装依赖
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

# 准备环境变量（可按需修改密钥与数据库地址）
Copy-Item .env.example .env

# 初始化数据库与预置账号
python init_db.py

# 启动服务（务必在 backend 目录执行）
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

后端地址：`http://127.0.0.1:8000`，接口文档：`http://127.0.0.1:8000/docs`。

启动时会自动补全旧数据库缺失的 `users.role` 字段，写入 `admin` 与 `user01` 两个账号，并自动创建 `wardrobe_items` 表。

### 2. 启动前端

另开一个终端：

```powershell
Set-Location clothing_recognition_web\frontend
npm install
npm run dev
```

前端地址：`http://localhost:5173`。Vite 已将 `/api` 与 `/media` 代理到 `http://127.0.0.1:8000`。

生产构建：

```powershell
npm run build
```

### 3. 登录体验

- 管理员：`admin / 123456`
- 普通用户：`user01 / 111111`

---

## 九、识别类别与主要接口

可识别类别固定为以下 5 类。识别成功后，后端在识别响应中返回 `introduce` 字段，前端展示在类别、置信度下方。

| 类别 | 英文 | 服装介绍 |
| --- | --- | --- |
| 棉服 | Padded Coat | 保暖型外套，填充物多为羽绒或者棉花，适合低温冬季穿着，防风锁温。 |
| 短袖 | T-Shirt | 短款上衣，面料轻薄透气，适合炎热天气日常穿搭。 |
| 衬衫 | Shirt | 翻领正装/休闲上衣，版型挺括，可单穿也可内搭，适用场景丰富。 |
| 鞋子 | Shoes | 足部穿戴单品，起到保护脚部、防滑以及穿搭装饰作用。 |
| 包 | Bag | 收纳配饰，可存放随身物品，兼具实用性与搭配装饰效果。 |

主要接口：

- `POST /api/predict/?mode=ensemble`：图片识别，`mode` 可选 `resnet18` / `mobilenetv3_distill` / `alexnet` / `resnet34` / `ensemble`。
- `GET /api/outfit/advice?category=短袖`：获取品类穿搭建议。
- `POST /api/wardrobe/`：加入我的衣橱（`record_id`、`category` 或直接上传图片）。
- `GET /api/wardrobe/`：分页查看衣橱，支持 `category`、`favorite`、`user_id` 筛选。
- `PUT /api/wardrobe/{id}`：修改备注或收藏状态。
- `DELETE /api/wardrobe/{id}`：移除衣橱条目。
- `GET /api/records/export`：按 `category`、`start`、`end` 导出 CSV。
- `GET /api/admin/models`：模型状态与训练历史概况（管理员）。
- `GET /api/admin/model-status`：识别页使用的模型加载状态。

---

## 十、目录结构

```text
clothing_recognition/
├─ 1.download_data.py                爬取 5 类服装图片
├─ 2.split_dataset.py                 按 7:3 划分训练集 / 验证集
├─ 3.train_teacher.py                 ResNet18 教师训练
├─ 4.train_student_distill.py         MobileNetV3-Small 知识蒸馏
├─ train_alexnet.py                   AlexNet 训练（5 卷积 + 3 全连接，227×227）
├─ train_resnet34.py                  ResNet34 训练（128×128）
├─ 5.classifier_ui.py                 桌面 GUI 识别
├─ 6.predict.py                       命令行预测 / 评估 / 模型对比
├─ common.py                          公共路径、类别映射、数据增强、模型结构
├─ training_alexnet.png               AlexNet 训练曲线（训练后生成）
├─ training_resnet34.png              ResNet34 训练曲线（训练后生成）
├─ data/                              数据集（raw/train/val 不上传，保留 classes.json）
├─ models/                            模型权重（.pth 不上传）与训练历史 JSON
├─ docs/screenshots/                  项目截图
├─ resnet50_lab/                      ResNet50 与 5 模型对比实验
└─ clothing_recognition_web/
   ├─ backend/
   │  ├─ app/
   │  │  ├─ main.py                   应用入口与启动初始化
   │  │  ├─ config.py                 环境变量、媒体与模型路径
   │  │  ├─ database.py               数据库会话与旧库字段迁移
   │  │  ├─ models.py                 users / recognition_records / user_collection / wardrobe_items
   │  │  ├─ schemas.py                请求与响应模型
   │  │  ├─ security.py               密码哈希与校验
   │  │  ├─ deps.py                   登录用户与管理员权限依赖
   │  │  ├─ seed.py / seed_data.py    预置账号、类别与服装介绍
   │  │  ├─ routers/                  auth / predict / records / outfit / wardrobe / admin
   │  │  └─ services/                 model_service.py / outfit_service.py
   │  ├─ init_db.py
   │  ├─ requirements.txt
   │  └─ .env.example
   ├─ frontend/                       Vue 3 + Vite 前端
   │  └─ src/views/                   登录 / 总览 / 识别 / 衣橱 / 记录 / 模型管理
   └─ media/upload/                   运行时上传图片（不上传，保留 .gitkeep）
```

---

## 十一、原始训练流程（可选）

如需从零复现模型：

```powershell
python 1.download_data.py --per-class 180
python 2.split_dataset.py
python 3.train_teacher.py --epochs 4
python 4.train_student_distill.py --epochs 4
python train_alexnet.py --epochs 3 --batch-size 16
python train_resnet34.py --epochs 3 --batch-size 32
python 5.classifier_ui.py
python 6.predict.py --compare
```

- 教师模型：ResNet18，输入 128×128，AdamW + 余弦退火，带早停。
- 学生模型：MobileNetV3-Small，蒸馏损失 `alpha * CE + (1-alpha) * T² * KL`。
- AlexNet：5 层卷积 + 3 层全连接，输入 227×227；训练阶段启用随机裁剪、随机水平翻转与色彩抖动，验证/推理仅 resize + 归一化；SGD + 余弦退火，带早停。
- ResNet34：34 层残差网络，输入 128×128；训练阶段启用随机裁剪、随机水平翻转与色彩抖动，验证/推理仅 resize + 归一化；AdamW + 余弦退火，带早停。
- ResNet50：深层残差网络，实验代码与 5 模型对比见 `resnet50_lab/`。
- 集成预测：教师与学生各类别概率取平均。
- 训练结束后会生成 `training_history.png`（ResNet18 / 蒸馏）、`training_alexnet.png`（AlexNet）与 `training_resnet34.png`（ResNet34）。

---

## 十二、常见问题

### 1. 识别接口返回 503

确认所选模型的权重存在且可正常加载，然后重启后端：

- 基础 CNN：`models/teacher_resnet18.pth`
- 蒸馏模型：`models/student_distill.pth`
- AlexNet：`models/alexnet.pth`
- ResNet34：`models/resnet34.pth`

可访问 `/api/admin/model-status` 查看基础模型的加载详情，管理员还可在「模型管理」页查看权重状态。

### 2. 登录后刷新又退出

请通过 Vite 地址 `http://localhost:5173` 访问前端，并确认后端 `8000` 端口已启动。前端 Axios 已开启 `withCredentials`，后端使用签名 Session Cookie。

### 3. 普通用户看不到记录与模型管理入口

这是预期行为。普通用户保留图片识别、穿搭建议与本人衣橱；记录与模型管理接口在后端同样限制为管理员访问（`403`）。

### 4. 上传图片失败

仅支持 `image/jpeg`、`image/png`、`image/webp`、`image/bmp`，单张不超过 5MB，且文件必须能被 Pillow 正常打开。

### 5. 克隆仓库后缺少数据与模型

数据集、模型权重、数据库、上传图片与 `.env` 均按设计不纳入版本控制。请自行准备 `data/`、`models/` 权重，并从 `.env.example` 复制生成本地 `.env`。
