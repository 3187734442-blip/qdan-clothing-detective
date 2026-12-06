import os
from pathlib import Path

from dotenv import load_dotenv

BACKEND_DIR = Path(__file__).resolve().parents[1]
WEB_ROOT = BACKEND_DIR.parent
ORIGINAL_PROJECT_ROOT = WEB_ROOT.parent

load_dotenv(BACKEND_DIR / ".env")

APP_NAME = os.getenv("APP_NAME", "Q弹衣衣小侦探")
DATABASE_URL = os.getenv(
    "DATABASE_URL", f"sqlite:///{(BACKEND_DIR / 'clothing_recognition.db').as_posix()}"
)
SESSION_SECRET_KEY = os.getenv("SESSION_SECRET_KEY", "change-this-secret-before-production")
SESSION_MAX_AGE = int(os.getenv("SESSION_MAX_AGE", "604800"))
CORS_ORIGINS = [
    origin.strip()
    for origin in os.getenv(
        "CORS_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
    ).split(",")
    if origin.strip()
]

MEDIA_DIR = WEB_ROOT / "media"
UPLOAD_DIR = MEDIA_DIR / "upload"
TEACHER_PATH = ORIGINAL_PROJECT_ROOT / "models" / "teacher_resnet18.pth"
STUDENT_PATH = ORIGINAL_PROJECT_ROOT / "models" / "student_distill.pth"
ALEXNET_PATH = ORIGINAL_PROJECT_ROOT / "models" / "alexnet.pth"
RESNET34_PATH = ORIGINAL_PROJECT_ROOT / "models" / "resnet34.pth"
TEACHER_HISTORY_PATH = ORIGINAL_PROJECT_ROOT / "models" / "teacher_history.json"
DISTILL_HISTORY_PATH = ORIGINAL_PROJECT_ROOT / "models" / "distill_history.json"
ALEXNET_HISTORY_PATH = ORIGINAL_PROJECT_ROOT / "models" / "alexnet_history.json"
RESNET34_HISTORY_PATH = ORIGINAL_PROJECT_ROOT / "models" / "resnet34_history.json"

MAX_FILE_SIZE = 5 * 1024 * 1024
ALLOWED_CONTENT_TYPES = {
    "image/jpeg": ".jpg",
    "image/png": ".png",
    "image/webp": ".webp",
    "image/bmp": ".bmp",
}
FIXED_CATEGORIES = {"棉服", "短袖", "衬衫", "鞋子", "包"}
