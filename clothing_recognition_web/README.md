# Q弹衣衣小侦探——服装图像识别 Web 系统

Q弹衣衣小侦探基于现有 `clothing_recognition` 项目开发，复用已经训练好的 ResNet18 教师模型、MobileNetV3-Small 蒸馏学生模型、AlexNet、ResNet34 及“教师与学生概率平均”的集成预测逻辑。**本 Web 项目不会重新训练模型，也不会修改原有训练脚本、tkinter GUI 和 models 权重。**

## 一、技术栈与功能

- 后端：FastAPI、SQLAlchemy、SQLite、PyTorch、Pillow
- 前端：Vue 3、Vite、Vue Router、Axios、ECharts
- 视觉风格：Q 版动漫涂鸦、马卡龙配色、动漫背景与页面/卡片/上传/结果动效
- 鉴权：签名 session Cookie，未登录不能访问识别页面及受保护接口
- 预置账号：管理员 `admin / 123456`；普通用户 `user01 / 111111`
- 注册功能关闭，系统仅初始化上述两个账号
- 功能：登录、衣橱总览、图片识别、穿搭建议、我的衣橱、品类图鉴、识别记录、CSV 导出、模型管理

可识别类别固定为：棉服、短袖、衬衫、鞋子、包。

相关模型共 5 个：AlexNet、ResNet18、ResNet34、ResNet50、蒸馏模型（MobileNetV3-Small）。Web 识别页提供 ResNet18、蒸馏模型、AlexNet、ResNet34 与集成预测；ResNet50 在 `resnet50_lab/` 实验工程中训练与对比。

## 二、角色与权限

| 角色 | 账号 | 权限 |
| --- | --- | --- |
| 管理员 | `admin / 123456` | 图片识别、穿搭建议、我的衣橱、衣橱总览、识别记录、导出、识别详情、模型管理 |
| 普通用户 | `user01 / 111111` | 图片识别、穿搭建议、我的衣橱（本人数据）、导出本人识别记录 |

普通用户直接访问 `/`、`/records`、`/models` 会被重定向到图片识别页；记录、模型管理接口返回 `403`，衣橱接口按用户隔离。

## 三、项目目录

```text
clothing_recognition_web/
├─ backend/
│  ├─ .env.example
│  ├─ init_db.py
│  ├─ requirements.txt
│  └─ app/
│     ├─ main.py
│     ├─ config.py
│     ├─ database.py
│     ├─ models.py
│     ├─ schemas.py
│     ├─ security.py
│     ├─ deps.py
│     ├─ seed.py
│     ├─ seed_data.py
│     ├─ routers/
│     │  ├─ auth.py
│     │  ├─ predict.py
│     │  ├─ records.py
│     │  ├─ outfit.py
│     │  ├─ wardrobe.py
│     │  └─ admin.py
│     └─ services/
│        ├─ model_service.py
│        └─ outfit_service.py
├─ frontend/                 Vue 前端项目
└─ media/upload/             UUID 命名后的上传图片
```

模型从 Web 项目上一级目录读取：

```text
clothing_recognition/models/teacher_resnet18.pth
clothing_recognition/models/student_distill.pth
clothing_recognition/models/alexnet.pth
clothing_recognition/models/resnet34.pth
```

请保持两个项目的相对位置不变。

## 四、后端环境安装（PowerShell）

```powershell
Set-Location backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

如果 PowerShell 禁止执行激活脚本，可先执行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
```

依赖使用 SQLite，不需要 MySQL，也不包含 `pymysql`。`torch` 与 `torchvision` 请保持相互匹配。

## 五、初始化数据库并启动后端

```powershell
python init_db.py
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

- 后端地址：`http://127.0.0.1:8000`
- 接口文档：`http://127.0.0.1:8000/docs`

数据库文件默认生成在 `backend/clothing_recognition.db`。启动时会自动创建 `wardrobe_items` 表，并补全旧数据库缺失字段。

## 六、安装并启动 Vue 前端（PowerShell）

另开一个 PowerShell 窗口，进入 `clothing_recognition_web/frontend`：

```powershell
Set-Location frontend
npm install
npm run dev
```

前端地址：`http://localhost:5173`。Vite 已将 `/api` 和 `/media` 代理到 `http://127.0.0.1:8000`。

生产构建：

```powershell
npm run build
```

## 七、主要接口

| 接口 | 说明 |
| --- | --- |
| `POST /api/predict/?mode=ensemble` | 图片识别，`mode` 支持 `resnet18` / `mobilenetv3_distill` / `alexnet` / `resnet34` / `ensemble` |
| `GET /api/outfit/advice?category=短袖` | 获取品类穿搭建议 |
| `POST /api/wardrobe/` | 加入我的衣橱 |
| `GET /api/wardrobe/` | 分页查看衣橱，支持品类、收藏、用户筛选 |
| `PUT /api/wardrobe/{id}` | 修改备注或收藏状态 |
| `DELETE /api/wardrobe/{id}` | 移除衣橱条目 |
| `GET /api/records/export` | 按品类、日期导出 CSV |
| `GET /api/admin/model-status` | 模型加载状态 |

所有模型权重均通过 `torch.load(..., map_location="cpu")` 加载，无 GPU 的电脑也可运行。

## 八、主要数据表

| 数据表 | 用途 |
| --- | --- |
| `users` | 登录用户，预置管理员与普通用户 |
| `recognition_records` | 自动产生的识别历史 |
| `user_collection` | 用户已点亮的服装品类，用户与品类联合唯一 |
| `wardrobe_items` | 用户主动收纳的个人衣物台账 |

## 九、常见问题

### 1. 识别接口返回 503

确认上一级原项目的 `models` 目录中存在对应权重，然后重启后端，访问 `/api/admin/model-status` 查看加载详情。

### 2. 登录后刷新页面又退出

开发时请通过 Vite 地址访问前端，并保证后端 8000 端口已启动。请求必须携带 session Cookie，前端 Axios 已设置 `withCredentials`。

### 3. 上传失败

确认图片 MIME 类型属于四种允许格式、大小不超过 5MB，并且文件能被图片查看器正常打开。仅修改扩展名不能通过 PIL 校验。
