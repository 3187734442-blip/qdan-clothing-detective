# -*- coding: utf-8 -*-
"""
5.classifier_ui.py
功能：服装分类器（集成预测版）tkinter 界面，布局样式与原水果分类器一致。
      教师模型 models/teacher_resnet18.pth
      蒸馏学生模型 models/student_distill.pth
      支持 单模型·教师 / 单模型·学生 / 集成模型（两者概率平均）三种模式，
      支持本地选图与摄像头实时识别，结果中英文展示。
运行：
    python 5.classifier_ui.py
    python 5.classifier_ui.py --image 测试图片.jpg
    python 5.classifier_ui.py --selftest
"""

import argparse
import sys
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, font as tkfont, messagebox

# 先导入 common：其中包含 torch 导入前的环境兼容修复
from common import (CN_TO_EN, MEAN, STD, STUDENT_PATH, TEACHER_PATH, VAL_DIR,
                    get_device, load_model_from_checkpoint)

import torch
from PIL import Image, ImageTk
from torchvision import transforms

try:
    import cv2
except ImportError:  # 未安装 opencv 时仅摄像头功能不可用
    cv2 = None

BASE_DIR = Path(__file__).resolve().parent

MODE_NAMES = {
    "teacher": "单模型·教师",
    "student": "单模型·学生",
    "ensemble": "集成模型",
}


class ModelRunner:
    """加载单个模型，输出整张图片的类别概率。"""

    def __init__(self, model_path, student=False):
        if not Path(model_path).exists():
            raise FileNotFoundError(
                f"找不到模型文件：{model_path}\n请先完成训练与蒸馏步骤")
        self.device = get_device()
        self.model, ckpt = load_model_from_checkpoint(model_path, self.device,
                                                      student=student)
        self.class_names = ckpt["class_names"]
        self.val_acc = ckpt.get("val_acc", 0.0)
        self.img_size = ckpt.get("img_size", 128)
        self.cn_to_en = ckpt.get("cn_to_en", CN_TO_EN)
        self.transform = transforms.Compose([
            transforms.Resize((self.img_size, self.img_size)),
            transforms.ToTensor(),
            transforms.Normalize(ckpt.get("mean", MEAN), ckpt.get("std", STD)),
        ])

    @torch.no_grad()
    def probs(self, image):
        tensor = self.transform(image).unsqueeze(0).to(self.device)
        return torch.softmax(self.model(tensor), dim=1)[0]

    def probs_by_name(self, image):
        return {name: float(p) for name, p in zip(self.class_names, self.probs(image))}


class Predictor:
    """教师 / 学生 / 集成 三种模式统一入口。"""

    def __init__(self):
        self.teacher = ModelRunner(TEACHER_PATH, student=False)
        self.student = ModelRunner(STUDENT_PATH, student=True)
        if self.teacher.class_names != self.student.class_names:
            raise RuntimeError(
                f"教师与学生的类别顺序不一致："
                f"{self.teacher.class_names} vs {self.student.class_names}")
        self.class_names = self.teacher.class_names
        self.cn_to_en = self.teacher.cn_to_en

    def predict(self, image, mode="ensemble", topk=3):
        if mode == "teacher":
            probs = self.teacher.probs_by_name(image)
        elif mode == "student":
            probs = self.student.probs_by_name(image)
        else:
            t = self.teacher.probs_by_name(image)
            s = self.student.probs_by_name(image)
            probs = {name: (t.get(name, 0.0) + s.get(name, 0.0)) / 2.0
                     for name in self.class_names}
        ranked = sorted(probs.items(), key=lambda kv: kv[1], reverse=True)
        return ranked[:min(topk, len(ranked))]


class ClassifierApp:
    """服装分类器界面（复刻水果分类器布局）。"""

    def __init__(self, root, predictor, auto_image=None):
        self.root = root
        self.p = predictor
        self.current_image = None
        self.cap = None
        self.after_id = None

        root.title("服装分类器（集成预测版）")
        root.geometry("960x700")
        root.configure(bg="#eef1f6")
        root.resizable(False, False)

        self.font_title = tkfont.Font(family="Microsoft YaHei", size=19, weight="bold")
        self.font_sub = tkfont.Font(family="Microsoft YaHei", size=10)
        self.font_card = tkfont.Font(family="Microsoft YaHei", size=12, weight="bold")
        self.font_normal = tkfont.Font(family="Microsoft YaHei", size=11)
        self.font_small = tkfont.Font(family="Microsoft YaHei", size=9)
        self.font_result = tkfont.Font(family="Microsoft YaHei", size=26, weight="bold")
        self.font_result_en = tkfont.Font(family="Microsoft YaHei", size=17, weight="bold")

        # ---------- 顶部标题 ----------
        header = tk.Frame(root, bg="white", height=72)
        header.pack(side="top", fill="x")
        header.pack_propagate(False)
        tk.Label(header, text="服装分类器（集成预测版）", bg="white", fg="#1a1a1a",
                 font=self.font_title).pack(side="left", padx=(22, 12), pady=20)
        tk.Label(header, text="ResNet18 教师模型 + 蒸馏学生模型 + 集成预测", bg="white",
                 fg="#999999", font=self.font_sub).pack(side="left", pady=(30, 0), anchor="n")
        tk.Frame(root, bg="#e3e6ec", height=1).pack(side="top", fill="x")

        # ---------- 底部状态栏 ----------
        self.status = tk.Label(root, text="等待操作…", bg="#f2f4f8", fg="#666666",
                               font=self.font_small, anchor="w", padx=18, pady=5)
        self.status.pack(side="bottom", fill="x")

        # ---------- 主体 ----------
        body = tk.Frame(root, bg="#eef1f6")
        body.pack(side="top", fill="both", expand=True, padx=16, pady=12)

        # 左：图片预览
        left = tk.Frame(body, bg="white", bd=1, relief="solid")
        left.pack(side="left", fill="both", expand=True, padx=(0, 12))
        tk.Label(left, text="图片预览", bg="white", fg="#222222",
                 font=self.font_card, anchor="w").pack(fill="x", padx=16, pady=(12, 8))

        self.canvas = tk.Canvas(left, width=530, height=390, bg="#f2f4f8",
                                highlightthickness=0, cursor="hand2")
        self.canvas.pack(padx=16)
        self.canvas.create_text(265, 195, text="点击选择本地图片",
                                fill="#a0a8b5", font=self.font_normal)
        self.canvas.bind("<Button-1>", lambda _e: self.choose_image())

        self.source_label = tk.Label(left, text="当前来源：—", bg="white", fg="#777777",
                                     font=self.font_small, anchor="w")
        self.source_label.pack(fill="x", padx=16, pady=(10, 12))

        # 右：模式 / 操作 / 结果
        right = tk.Frame(body, bg="#eef1f6", width=308)
        right.pack(side="right", fill="y")
        right.pack_propagate(False)

        # 预测模式
        card_mode = tk.Frame(right, bg="white", bd=1, relief="solid")
        card_mode.pack(fill="x", pady=(0, 10))
        tk.Label(card_mode, text="预测模式", bg="white", fg="#222222",
                 font=self.font_card, anchor="w").pack(fill="x", padx=14, pady=(10, 4))
        self.mode_var = tk.StringVar(value="ensemble")
        for value, text in (("teacher", "单模型 · 教师"),
                            ("student", "单模型 · 学生"),
                            ("ensemble", "集成模型")):
            tk.Radiobutton(card_mode, text=text, variable=self.mode_var, value=value,
                           bg="white", fg="#333333", activebackground="white",
                           selectcolor="white", font=self.font_normal,
                           anchor="w", padx=10).pack(fill="x", padx=8)
        tk.Label(card_mode, text=f"当前共 {len(self.p.class_names)} 个服装类别",
                 bg="white", fg="#999999", font=self.font_small,
                 anchor="w").pack(fill="x", padx=14, pady=(2, 10))

        # 操作
        card_op = tk.Frame(right, bg="white", bd=1, relief="solid")
        card_op.pack(fill="x", pady=(0, 10))
        tk.Label(card_op, text="操作", bg="white", fg="#222222",
                 font=self.font_card, anchor="w").pack(fill="x", padx=14, pady=(10, 6))
        tk.Button(card_op, text="选择本地图片", command=self.choose_image,
                  bg="white", fg="#333333", font=self.font_normal, relief="solid",
                  bd=1, pady=6, cursor="hand2").pack(fill="x", padx=14, pady=4)
        self.camera_btn = tk.Button(card_op, text="打开摄像头", command=self.toggle_camera,
                                    bg="white", fg="#333333", font=self.font_normal,
                                    relief="solid", bd=1, pady=6, cursor="hand2")
        self.camera_btn.pack(fill="x", padx=14, pady=4)
        tk.Button(card_op, text="执行预测", command=self.run_predict,
                  bg="#219653", fg="white", activebackground="#1e874b",
                  activeforeground="white", font=self.font_normal, relief="flat",
                  pady=8, cursor="hand2").pack(fill="x", padx=14, pady=(6, 12))

        # 预测结果
        card_res = tk.Frame(right, bg="white", bd=1, relief="solid")
        card_res.pack(fill="x")
        tk.Label(card_res, text="预测结果", bg="white", fg="#222222",
                 font=self.font_card, anchor="w").pack(fill="x", padx=14, pady=(10, 2))
        self.result_cn = tk.Label(card_res, text="—", bg="white", fg="#219653",
                                  font=self.font_result, anchor="w")
        self.result_cn.pack(fill="x", padx=14)
        self.result_en = tk.Label(card_res, text="", bg="white", fg="#219653",
                                  font=self.font_result_en, anchor="w")
        self.result_en.pack(fill="x", padx=14, pady=(0, 12))

        root.protocol("WM_DELETE_WINDOW", self.on_close)

        if auto_image:
            root.after(300, lambda: self.load_image(auto_image))

    # ---------- 图片 ----------
    def choose_image(self):
        initial = VAL_DIR if VAL_DIR.exists() else BASE_DIR
        path = filedialog.askopenfilename(
            parent=self.root,
            title="选择服装图片",
            initialdir=str(initial),
            filetypes=[("图片文件", "*.jpg *.jpeg *.png *.bmp *.webp"),
                       ("所有文件", "*.*")],
        )
        if path:
            self.load_image(path)

    def load_image(self, path):
        try:
            image = Image.open(path).convert("RGB")
        except Exception as e:
            messagebox.showerror("加载失败", f"无法打开图片：\n{e}")
            return
        self.close_camera()
        self.current_image = image
        self.source_label.config(text=f"当前来源：{Path(path).name}")
        self.show_image(image)
        self.status.config(text="已加载图片，点击「执行预测」开始识别")

    def show_image(self, image):
        preview = image.copy()
        preview.thumbnail((500, 360))
        self.photo = ImageTk.PhotoImage(preview)
        self.canvas.delete("all")
        self.canvas.create_image(265, 195, image=self.photo)

    # ---------- 预测 ----------
    def run_predict(self):
        if self.current_image is None:
            messagebox.showinfo("提示", "请先选择本地图片或打开摄像头。")
            return
        mode = self.mode_var.get()
        results = self.p.predict(self.current_image, mode)
        name, prob = results[0]
        self.result_cn.config(text=name)
        self.result_en.config(text=self.p.cn_to_en.get(name, name))
        self.status.config(
            text=f"预测完成 · 模式: {MODE_NAMES[mode]} · 类别: "
                 f"{self.p.cn_to_en.get(name, name)} · 置信度: {prob * 100:.2f}%")

    # ---------- 摄像头 ----------
    def toggle_camera(self):
        if self.cap is not None:
            self.close_camera()
            return
        if cv2 is None:
            messagebox.showwarning("缺少依赖", "未安装 opencv-python，无法使用摄像头。")
            return
        cap = None
        for backend in (cv2.CAP_DSHOW, cv2.CAP_MSMF, cv2.CAP_ANY):
            c = cv2.VideoCapture(0, backend)
            if c.isOpened():
                ok, _ = c.read()
                if ok:
                    cap = c
                    break
            c.release()
        if cap is None:
            messagebox.showwarning("摄像头不可用",
                                   "未检测到可用摄像头（或被其他程序占用）。")
            return
        self.cap = cap
        self.camera_btn.config(text="关闭摄像头")
        self.status.config(text="摄像头已打开，点击「执行预测」识别当前画面")
        self.update_frame()

    def update_frame(self):
        if self.cap is None:
            return
        ok, frame = self.cap.read()
        if ok:
            image = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            self.current_image = image
            self.source_label.config(text="当前来源：摄像头画面")
            self.show_image(image)
        self.after_id = self.root.after(33, self.update_frame)

    def close_camera(self):
        if self.after_id is not None:
            self.root.after_cancel(self.after_id)
            self.after_id = None
        if self.cap is not None:
            self.cap.release()
            self.cap = None
            self.camera_btn.config(text="打开摄像头")

    def on_close(self):
        self.close_camera()
        self.root.destroy()


def find_selftest_image():
    if VAL_DIR.exists():
        for p in sorted(VAL_DIR.rglob("*")):
            if p.is_file() and p.suffix.lower() in {".jpg", ".jpeg", ".png"}:
                return p
    return None


def main():
    parser = argparse.ArgumentParser(description="服装分类器（集成预测版）")
    parser.add_argument("--image", type=str, default=None, help="启动后自动识别的图片")
    parser.add_argument("--selftest", action="store_true", help="无界面自检模式")
    args = parser.parse_args()

    try:
        predictor = Predictor()
    except Exception as e:
        print(f"模型加载失败：{e}")
        print("请先运行：python 3.train_teacher.py 和 python 4.train_student_distill.py")
        sys.exit(1)

    if args.selftest:
        img_path = args.image or find_selftest_image()
        if img_path is None:
            print("自检失败：验证集中没有图片，请传入 --image 指定图片")
            sys.exit(2)
        image = Image.open(img_path).convert("RGB")
        print(f"自检图片：{img_path}")
        print(f"教师模型验证准确率：{predictor.teacher.val_acc * 100:.2f}%")
        print(f"学生模型验证准确率：{predictor.student.val_acc * 100:.2f}%")
        for mode in ("teacher", "student", "ensemble"):
            name, prob = predictor.predict(image, mode)[0]
            print(f"  {MODE_NAMES[mode]}: {name} "
                  f"({predictor.cn_to_en.get(name, '')}) {prob * 100:.2f}%")
        print("集成预测界面自检通过（三种模式推理正常）")
        return

    root = tk.Tk()
    ClassifierApp(root, predictor, auto_image=args.image)
    root.mainloop()


if __name__ == "__main__":
    main()
