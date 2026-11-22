from collections import Counter
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import require_admin
from ..models import RecognitionRecord, User, UserCollection
from ..schemas import RecordResponse
from ..seed_data import CATEGORY_DATA

router = APIRouter(prefix="/api/records", tags=["识别记录"])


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
