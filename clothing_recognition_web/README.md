# 衣品台账——服装图像识别 Web 系统

衣品台账基于现有 `clothing_recognition` 项目开发，直接复用已经训练好的 ResNet18 教师模型、MobileNetV3-Small 蒸馏学生模型及“两者概率平均”的集成预测逻辑。**本 Web 项目不会重新训练模型，也不会修改原有训练脚本、tkinter GUI 和 models 权重。**

## 一、技术栈与功能

- 后端：FastAPI、SQLAlchemy、SQLite、PyTorch、Pillow
- 前端：Vue 3、Vite、Vue Router、Axios、ECharts
- 鉴权：签名 session Cookie，未登录不能访问识别页面及受保护接口
- 预置账号：`admin`，密码：`123456`
- 注册功能关闭，系统仅初始化上述一个账号
- 功能：登录、首页统计、近 7 天柱状图、类别饼图、图片识别、品类图鉴、识别记录

可识别类别固定为：棉服、短袖、衬衫、鞋子、包。

## 二、项目目录

```text
clothing_recognition_web/
├─ backend/
│  ├─ .env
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
│     │  └─ admin.py
│     └─ services/
│        └─ model_service.py
├─ frontend/                 Vue 前端项目
└─ media/upload/             UUID 命名后的上传图片
```

模型从 Web 项目上一级目录读取：

```text
clothing_recognition/models/teacher_resnet18.pth
clothing_recognition/models/student_distill.pth
```

请保持两个项目的相对位置不变。

## 三、后端环境安装（PowerShell）

### 1. 进入后端目录

在 `clothing_recognition_web` 目录打开 PowerShell：

```powershell
Set-Location backend
```

### 2. 创建虚拟环境

```powershell
python -m venv .venv
```

### 3. 激活虚拟环境

```powershell
.\.venv\Scripts\Activate.ps1
```

如果 PowerShell 禁止执行激活脚本，可在当前窗口执行：

```powershell
Set-ExecutionPolicy -Scope Process Bypass
.\.venv\Scripts\Activate.ps1
```

### 4. 安装后端依赖

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

依赖使用 SQLite，不需要 MySQL，也不包含 `pymysql`。`torch` 与 `torchvision` 请保持相互匹配；已有合适的 CPU 版本时，pip 会直接复用。

## 四、初始化数据库并启动后端

### 1. 初始化 SQLite 和管理员账号

```powershell
python init_db.py
```

数据库文件默认生成在 `backend/clothing_recognition.db`。重复执行初始化不会重复创建 admin。

### 2. 启动 FastAPI

```powershell
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload
```

后端地址：`http://127.0.0.1:8000`

接口文档：`http://127.0.0.1:8000/docs`

启动时会加载教师和学生模型；模型文件缺失或加载失败时，识别接口返回 503，其他服务仍可使用。

## 五、安装并启动 Vue 前端（PowerShell）

另开一个 PowerShell 窗口，进入 `clothing_recognition_web/frontend`：

```powershell
Set-Location frontend
npm install
npm run dev
```

前端地址：`http://localhost:5173`

Vite 已将 `/api` 和 `/media` 代理到 `http://127.0.0.1:8000`。打开前端地址，使用 `admin / 123456` 登录。

前端生产构建命令：

```powershell
npm run build
```

## 六、图片识别流程

识别接口：`POST /api/predict/?mode=ensemble`，表单字段名为 `file`。

支持的 `mode`：

| 参数 | 推理方式 |
| --- | --- |
| `teacher` | 教师模型 ResNet18 |
| `student` | 蒸馏学生模型 MobileNetV3-Small |
| `ensemble` | 教师与学生类别概率取平均 |

接口严格依次执行：

1. 检查模型是否就绪，未就绪返回 503。
2. 校验 MIME 类型，仅允许 `image/jpeg`、`image/png`、`image/webp`、`image/bmp`。
3. 校验图片大小，最大 5MB。
4. 使用 UUID 重命名图片并保存到 `media/upload`。
5. 使用 `PIL.Image.open` 校验图片合法性。
6. 在 CPU 上执行模型推理，推理过程使用 `torch.no_grad()`。
7. 根据置信度生成提示：低于 0.8 提示“不太清晰，请再拍一张”，否则提示“这是【类别】”。
8. 写入 `recognition_records` 表。
9. 写入 `user_collection` 图鉴表，重复品类跳过。
10. 返回包含 `record_id` 的识别结果。

所有模型权重均通过 `torch.load(..., map_location="cpu")` 加载，无 GPU 的电脑也可运行。

## 七、主要数据表

| 数据表 | 用途 |
| --- | --- |
| `users` | 登录用户，仅预置 admin |
| `recognition_records` | 图片、类别、置信度、推理模式、概率及识别时间 |
| `user_collection` | 用户已解锁的服装品类，用户与品类联合唯一 |

## 八、常见问题

### 1. 识别接口返回 503

确认上一级原项目的 `models` 目录中存在教师、学生权重，然后重启后端，访问 `/api/admin/model-status` 查看加载详情。

### 2. 登录后刷新页面又退出

开发时请通过 Vite 地址访问前端，并保证后端 8000 端口已启动。请求必须携带 session Cookie，前端 Axios 已设置 `withCredentials`。

### 3. 上传失败

确认图片 MIME 类型属于四种允许格式、大小不超过 5MB，并且文件能被图片查看器正常打开。仅修改扩展名不能通过 PIL 校验。
