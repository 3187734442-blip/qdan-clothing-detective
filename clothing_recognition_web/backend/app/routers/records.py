import csv
import io
from collections import Counter
from datetime import date, datetime, time, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, require_admin
from ..models import RecognitionRecord, User, UserCollection, WardrobeItem
from ..schemas import RecordResponse
from ..seed_data import CATEGORY_DATA, ROLE_ADMIN

router = APIRouter(prefix="/api/records", tags=["识别记录"])

MODE_LABELS = {
    "resnet18": "基础 CNN",
    "mobilenetv3_distill": "蒸馏模型",
    "alexnet": "AlexNet",
    "resnet34": "ResNet34",
    "ensemble": "集成预测",
    "teacher": "基础 CNN",
    "student": "蒸馏模型",
}


def serialize_record(record: RecognitionRecord) -> dict:
    return {
        "id": record.id,
        "image_url": record.image_url,
        "category": record.category,
        "category_en": record.category_en,
        "confidence": record.confidence,
        "message": record.message,
        "mode": record.mode,
        "probabilities": record.probabilities or [],
        "created_at": record.created_at,
    }


@router.get("/stats")
def get_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    owner = RecognitionRecord.user_id == current_user.id
    total = db.scalar(select(func.count(RecognitionRecord.id)).where(owner)) or 0
    today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    seven_days_ago = today - timedelta(days=6)
    recent7 = db.scalar(
        select(func.count(RecognitionRecord.id)).where(
            owner, RecognitionRecord.created_at >= seven_days_ago
        )
    ) or 0
    average_confidence = db.scalar(select(func.avg(RecognitionRecord.confidence)).where(owner)) or 0.0

    recent_records = db.scalars(
        select(RecognitionRecord).where(owner, RecognitionRecord.created_at >= seven_days_ago)
    ).all()
    daily_counter = Counter(record.created_at.date() for record in recent_records)
    daily = [
        {
            "date": (seven_days_ago + timedelta(days=offset)).strftime("%m-%d"),
            "count": daily_counter[(seven_days_ago + timedelta(days=offset)).date()],
        }
        for offset in range(7)
    ]

    all_records = db.scalars(select(RecognitionRecord).where(owner)).all()
    category_counter = Counter(record.category for record in all_records)
    distribution = [
        {"category": item["category"], "count": category_counter[item["category"]]}
        for item in CATEGORY_DATA
    ]

    collections = db.scalars(
        select(UserCollection).where(UserCollection.user_id == current_user.id)
    ).all()
    collection_map = {item.category: item for item in collections}
    collection = [
        {
            **item,
            "unlocked": item["category"] in collection_map,
            "last_recognized_at": (
                collection_map[item["category"]].last_recognized_at
                if item["category"] in collection_map
                else None
            ),
        }
        for item in CATEGORY_DATA
    ]

    return {
        "total": total,
        "recent7": recent7,
        "average_confidence": round(float(average_confidence), 4),
        "collection_count": len(collections),
        "categories_total": len(CATEGORY_DATA),
        "daily": daily,
        "distribution": distribution,
        "collection": collection,
    }


@router.get("/")
def list_records(
    page: int = Query(1, ge=1),
    page_size: int = Query(10, ge=1, le=50),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    owner = RecognitionRecord.user_id == current_user.id
    total = db.scalar(select(func.count(RecognitionRecord.id)).where(owner)) or 0
    records = db.scalars(
        select(RecognitionRecord)
        .where(owner)
        .order_by(RecognitionRecord.created_at.desc(), RecognitionRecord.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return {
        "items": [serialize_record(record) for record in records],
        "total": total,
        "page": page,
        "page_size": page_size,
        "pages": max(1, (total + page_size - 1) // page_size),
    }


@router.get("/export", summary="导出识别记录 CSV")
def export_records(
    category: str | None = Query(None, description="按品类筛选"),
    start: date | None = Query(None, description="开始日期 YYYY-MM-DD"),
    end: date | None = Query(None, description="结束日期 YYYY-MM-DD"),
    user_id: int | None = Query(None, description="管理员可指定用户；普通用户只能导出本人"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """普通用户导出本人记录，管理员可导出全量；CSV 使用 UTF-8 BOM。"""
    if user_id is not None and user_id != current_user.id and current_user.role != ROLE_ADMIN:
        raise HTTPException(status_code=403, detail="无权导出他人的识别记录")

    filters = []
    if current_user.role != ROLE_ADMIN:
        filters.append(RecognitionRecord.user_id == current_user.id)
    elif user_id is not None:
        filters.append(RecognitionRecord.user_id == user_id)
    if category:
        filters.append(RecognitionRecord.category == category)
    if start is not None:
        filters.append(RecognitionRecord.created_at >= datetime.combine(start, time.min))
    if end is not None:
        filters.append(RecognitionRecord.created_at <= datetime.combine(end, time.max))

    records = db.scalars(
        select(RecognitionRecord)
        .where(*filters)
        .order_by(RecognitionRecord.created_at.desc(), RecognitionRecord.id.desc())
    ).all()

    # 若该识别记录已加入衣橱，优先使用用户备注作为“备注”列。
    record_ids = [record.id for record in records]
    note_map = {}
    if record_ids:
        for item in db.scalars(
            select(WardrobeItem).where(WardrobeItem.record_id.in_(record_ids))
        ).all():
            if item.note:
                note_map[item.record_id] = item.note

    buffer = io.StringIO()
    buffer.write("\ufeff")  # UTF-8 BOM，保证 Excel 打开中文不乱码
    writer = csv.writer(buffer)
    writer.writerow(["时间", "品类", "置信度", "使用模型", "图片路径", "备注"])
    for record in records:
        writer.writerow([
            record.created_at.strftime("%Y-%m-%d %H:%M:%S"),
            record.category,
            f"{record.confidence:.4f}",
            MODE_LABELS.get(record.mode, record.mode),
            record.image_url,
            note_map.get(record.id) or record.message or "",
        ])

    filename = f"recognition_records_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    return StreamingResponse(
        iter([buffer.getvalue()]),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/{record_id}", response_model=RecordResponse)
def get_record(
    record_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_admin),
):
    record = db.get(RecognitionRecord, record_id)
    if record is None or record.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="识别记录不存在")
    return serialize_record(record)
