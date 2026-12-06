# -*- coding: utf-8 -*-
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import OutfitAdviceResponse
from ..services.outfit_service import get_outfit_advice

router = APIRouter(prefix="/api/outfit", tags=["穿搭建议"])


@router.get("/advice", response_model=OutfitAdviceResponse,
            summary="获取品类穿搭建议")
def outfit_advice(
    category: str = Query(..., min_length=1, max_length=20,
                          description="服装品类，例如：短袖、衬衫、棉服、鞋子、包"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # 规则版建议，结合当前用户最近识别与衣橱收藏做轻量提示。
    return get_outfit_advice(category, db=db, user_id=current_user.id)
