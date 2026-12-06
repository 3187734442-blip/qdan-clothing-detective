# -*- coding: utf-8 -*-
import uuid

from fastapi import (APIRouter, Depends, File, Form, HTTPException, Query,
                     UploadFile, status)
from PIL import Image, UnidentifiedImageError
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..config import ALLOWED_CONTENT_TYPES, FIXED_CATEGORIES, MAX_FILE_SIZE, UPLOAD_DIR
from ..database import get_db
from ..deps import get_current_user
from ..models import RecognitionRecord, User, WardrobeItem
from ..schemas import (WardrobeItemResponse, WardrobeListResponse,
                       WardrobeUpdateRequest)
from ..seed_data import ROLE_ADMIN

router = APIRouter(prefix="/api/wardrobe", tags=["我的衣橱"])


def serialize_item(item: WardrobeItem) -> dict:
    return {
        "id": item.id,
        "record_id": item.record_id,
        "image_url": item.image_url,
        "category": item.category,
        "note": item.note,
        "is_favorite": item.is_favorite,
        "created_at": item.created_at,
        "updated_at": item.updated_at,
    }


def _get_owned_item(db: Session, item_id: int, current_user: User) -> WardrobeItem:
    item = db.get(WardrobeItem, item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="衣橱条目不存在")
    # 普通用户只能操作自己的数据；管理员同样按本人数据隔离。
    if item.user_id != current_user.id:
        raise HTTPException(status_code=403, detail="无权操作他人的衣橱")
    return item


def _save_upload_image(file: UploadFile) -> str:
    """保存直接上传的衣橱图片，返回文件名称。"""
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="仅支持 JPEG、PNG、WebP、BMP 图片")
    content = file.file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(status_code=413, detail="图片大小不能超过 5MB")
    if not content:
        raise HTTPException(status_code=400, detail="上传图片不能为空")

    filename = f"{uuid.uuid4().hex}{ALLOWED_CONTENT_TYPES[file.content_type]}"
    image_path = UPLOAD_DIR / filename
    image_path.write_bytes(content)
    try:
        with Image.open(image_path) as image:
            image.verify()
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError):
        image_path.unlink(missing_ok=True)
        raise HTTPException(status_code=400, detail="图片文件损坏或格式不合法")
    return filename


@router.post("/", response_model=WardrobeItemResponse, status_code=status.HTTP_201_CREATED,
             summary="加入我的衣橱")
def add_wardrobe_item(
    record_id: int | None = Form(None, description="识别记录 ID，可空"),
    category: str | None = Form(None, description="服装品类，直接上传图片时必填"),
    note: str | None = Form(None, max_length=255, description="用户备注"),
    is_favorite: bool = Form(False, description="是否收藏"),
    file: UploadFile | None = File(None, description="直接补充的衣物图片"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    record = None
    image_path = None

    if record_id is not None:
        record = db.get(RecognitionRecord, record_id)
        if record is None:
            raise HTTPException(status_code=404, detail="识别记录不存在")
        if record.user_id != current_user.id:
            raise HTTPException(status_code=403, detail="无权使用他人的识别记录")
        category = record.category
        image_path = record.image_path

        # 同一记录重复加入时返回已有条目，避免产生重复台账。
        existing = db.scalar(
            select(WardrobeItem).where(
                WardrobeItem.user_id == current_user.id,
                WardrobeItem.record_id == record.id,
            )
        )
        if existing is not None:
            # 重复加入时直接返回已有条目，不覆盖用户已设置的备注和收藏。
            return serialize_item(existing)
    elif file is not None:
        if not category or category not in FIXED_CATEGORIES:
            raise HTTPException(status_code=400, detail="请选择正确的服装品类")
        image_path = _save_upload_image(file)
    elif category:
        if category not in FIXED_CATEGORIES:
            raise HTTPException(status_code=400, detail="请选择正确的服装品类")
        # 图鉴页快捷加入：取该品类最近一次识别图片。
        record = db.scalar(
            select(RecognitionRecord)
            .where(
                RecognitionRecord.user_id == current_user.id,
                RecognitionRecord.category == category,
            )
            .order_by(RecognitionRecord.created_at.desc(), RecognitionRecord.id.desc())
        )
        if record is None:
            raise HTTPException(
                status_code=400,
                detail="这个品类还没有识别图片，请先识别一张或直接上传图片",
            )
        image_path = record.image_path
    else:
        raise HTTPException(
            status_code=400,
            detail="请提供 record_id、category，或直接上传图片",
        )

    item = WardrobeItem(
        user_id=current_user.id,
        record_id=record.id if record else None,
        image_path=image_path,
        category=category,
        note=(note.strip() or None) if note else None,
        is_favorite=bool(is_favorite),
    )
    db.add(item)
    db.commit()
    db.refresh(item)
    return serialize_item(item)


@router.get("/", response_model=WardrobeListResponse, summary="分页查看我的衣橱")
def list_wardrobe(
    page: int = Query(1, ge=1, description="页码"),
    page_size: int = Query(12, ge=1, le=50, description="每页数量"),
    category: str | None = Query(None, description="按品类筛选"),
    favorite: bool | None = Query(None, description="按收藏状态筛选"),
    user_id: int | None = Query(None, description="管理员可查看指定用户，普通用户只能看自己"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if user_id is not None and user_id != current_user.id and current_user.role != ROLE_ADMIN:
        raise HTTPException(status_code=403, detail="无权查看他人的衣橱")
    target_user_id = user_id if user_id is not None else current_user.id

    filters = [WardrobeItem.user_id == target_user_id]
    if category:
        filters.append(WardrobeItem.category == category)
    if favorite is not None:
        filters.append(WardrobeItem.is_favorite.is_(favorite))

    total = db.scalar(select(func.count(WardrobeItem.id)).where(*filters)) or 0
    items = db.scalars(
        select(WardrobeItem)
        .where(*filters)
        .order_by(WardrobeItem.created_at.desc(), WardrobeItem.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    favorite_count = db.scalar(
        select(func.count(WardrobeItem.id)).where(
            WardrobeItem.user_id == target_user_id,
            WardrobeItem.is_favorite.is_(True),
        )
    ) or 0
    return {
        "items": [serialize_item(item) for item in items],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, (total + page_size - 1) // page_size),
        "favorite_count": favorite_count,
    }


@router.put("/{item_id}", response_model=WardrobeItemResponse,
            summary="修改备注或收藏状态")
def update_wardrobe_item(
    item_id: int,
    payload: WardrobeUpdateRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = _get_owned_item(db, item_id, current_user)
    if payload.note is None and payload.is_favorite is None:
        raise HTTPException(status_code=400, detail="请提供要修改的备注或收藏状态")
    if payload.note is not None:
        item.note = payload.note.strip() or None
    if payload.is_favorite is not None:
        item.is_favorite = payload.is_favorite
    db.commit()
    db.refresh(item)
    return serialize_item(item)


@router.delete("/{item_id}", summary="从我的衣橱移除")
def delete_wardrobe_item(
    item_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    item = _get_owned_item(db, item_id, current_user)
    db.delete(item)
    db.commit()
    return {"message": "已从我的衣橱移除"}
