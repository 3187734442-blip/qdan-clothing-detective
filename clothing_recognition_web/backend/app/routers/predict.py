import uuid
from datetime import datetime
from typing import Literal

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import ALLOWED_CONTENT_TYPES, MAX_FILE_SIZE, UPLOAD_DIR
from ..database import get_db
from ..deps import get_current_user
from ..models import RecognitionRecord, User, UserCollection
from ..schemas import PredictResponse
from ..seed_data import get_category_introduce
from ..services.model_service import (MODEL_SPECS, ModelUnavailableError,
                                      model_service)

router = APIRouter(prefix="/api/predict", tags=["服装识别"])

INVALID_MODE_DETAIL = "不支持的推理模式，可选：resnet18、mobilenetv3_distill、alexnet、resnet34、ensemble"


@router.post("/", response_model=PredictResponse)
def predict(
    file: UploadFile = File(...),
    mode: Literal[
        "resnet18", "mobilenetv3_distill", "alexnet", "resnet34", "ensemble", "teacher", "student"
    ] = Query("ensemble"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 1. 检查所选模型是否就绪；单个模型缺失时返回 503
    requested_mode = model_service.normalize_mode(mode)
    if requested_mode not in {"resnet18", "mobilenetv3_distill", "alexnet", "resnet34", "ensemble"}:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=INVALID_MODE_DETAIL)
    if not model_service.is_mode_ready(requested_mode):
        if requested_mode == "ensemble":
            detail = "集成预测所需的 ResNet18 或蒸馏模型尚未就绪，请稍后重试"
        else:
            detail = f"{MODEL_SPECS[requested_mode]['label']} 权重尚未就绪，请先完成训练并重启服务"
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=detail,
        )

    # 2. 校验上传文件类型
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="仅支持 JPEG、PNG、WebP、BMP 图片",
        )

    # 3. 校验文件大小，最大 5MB
    content = file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail="图片大小不能超过 5MB",
        )
    if not content:
        raise HTTPException(status_code=400, detail="上传图片不能为空")

    # 4. 使用 UUID 重命名并保存图片
    extension = ALLOWED_CONTENT_TYPES[file.content_type]
    filename = f"{uuid.uuid4().hex}{extension}"
    image_path = UPLOAD_DIR / filename
    image_path.write_bytes(content)

    # 5. 使用 PIL.Image.open 校验图片是否合法
    try:
        with Image.open(image_path) as image:
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        image_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="图片文件损坏或格式不合法")

    # 6. 调用模型推理
    try:
        result = model_service.predict(image_path, requested_mode)
    except ModelUnavailableError as exc:
        image_path.unlink(missing_ok=True)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        )
    except Exception:
        image_path.unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="模型推理失败，请重试")

    # 7. 根据置信度生成提示文本
    if result["confidence"] < 0.8:
        message = "不太清晰，请再拍一张"
    else:
        message = f"这是【{result['category']}】"

    # 8. 将识别结果写入 recognition_records 数据表
    record = RecognitionRecord(
        user_id=current_user.id,
        image_path=filename,
        category=result["category"],
        category_en=result["category_en"],
        confidence=result["confidence"],
        message=message,
        mode=result["mode"],
        probabilities=result["probabilities"],
        created_at=datetime.now(),
    )
    db.add(record)
    db.flush()

    # 9. 写入品类图鉴；同一用户重复识别同一品类时跳过
    collected = db.scalar(
        select(UserCollection).where(
            UserCollection.user_id == current_user.id,
            UserCollection.category == result["category"],
        )
    )
    if collected is None:
        db.add(
            UserCollection(
                user_id=current_user.id,
                category=result["category"],
                category_en=result["category_en"],
                first_recognized_at=record.created_at,
                last_recognized_at=record.created_at,
            )
        )

    db.commit()
    db.refresh(record)

    # 10. 返回包含 record_id 与品类介绍的结果对象
    return {
        "record_id": record.id,
        "image_url": record.image_url,
        "category": record.category,
        "category_en": record.category_en,
        "confidence": record.confidence,
        "message": record.message,
        "introduce": get_category_introduce(record.category),
        "mode": record.mode,
        "probabilities": record.probabilities,
    }
