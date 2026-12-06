# -*- coding: utf-8 -*-
"""规则版穿搭建议服务：只做场景与品类提示，不生成上下装完整搭配方案。"""

from sqlalchemy import select
from sqlalchemy.orm import Session

from ..models import RecognitionRecord, WardrobeItem

# 固定五类的场景与搭配提示，面向儿童使用短句。
OUTFIT_RULES = {
    "短袖": {
        "scene": "夏天出门玩",
        "tips": ["配一双舒服的鞋子", "背上小包就能出发", "天热的时候穿最凉快"],
        "partners": ["鞋子", "包"],
        "note": "太阳大大的时候，短袖最舒服啦。",
    },
    "衬衫": {
        "scene": "上学、做客或和爸爸妈妈出门",
        "tips": ["可以套一件薄外套", "配鞋子会更精神", "把下摆整理好更整齐"],
        "partners": ["鞋子", "棉服"],
        "note": "衬衫单穿和内搭都可以，很百搭。",
    },
    "棉服": {
        "scene": "冬天保暖",
        "tips": ["里面穿短袖或衬衫", "配好鞋子再出门", "围上围巾更暖和"],
        "partners": ["短袖", "衬衫", "鞋子"],
        "note": "冬天风大时，棉服能把暖空气锁住。",
    },
    "鞋子": {
        "scene": "走路、上学和出去玩",
        "tips": ["配短袖或衬衫", "和包包一起出门", "选合脚的鞋子最舒服"],
        "partners": ["短袖", "衬衫", "包"],
        "note": "鞋子要合脚，走路才不容易累。",
    },
    "包": {
        "scene": "装小水壶和随身小物",
        "tips": ["配短袖或衬衫", "和鞋子一起出门", "太重的东西不要装太多"],
        "partners": ["短袖", "衬衫", "鞋子"],
        "note": "包包既是收纳小帮手，也是搭配小装饰。",
    },
}

DEFAULT_RULE = {
    "scene": "还没见过这个品类",
    "tips": ["先把它收进我的衣橱吧"],
    "partners": [],
    "note": "暂无该品类建议。",
}


def get_outfit_advice(category: str, db: Session | None = None,
                      user_id: int | None = None) -> dict:
    """返回场景、搭配提示和一句小提醒；可结合最近识别与收藏做轻量提示。"""
    rule = OUTFIT_RULES.get(category, DEFAULT_RULE)
    tips = list(rule["tips"])
    note = rule["note"]

    if db is not None and user_id is not None:
        recent_categories = db.scalars(
            select(RecognitionRecord.category)
            .where(RecognitionRecord.user_id == user_id)
            .order_by(RecognitionRecord.created_at.desc(), RecognitionRecord.id.desc())
            .limit(8)
        ).all()
        wardrobe_categories = set(
            db.scalars(
                select(WardrobeItem.category).where(WardrobeItem.user_id == user_id)
            ).all()
        )
        for partner in rule["partners"]:
            if partner in wardrobe_categories or partner in recent_categories:
                tips.append(f"你的衣橱里已经有{partner}，可以一起出门啦")
                break
        if category in recent_categories:
            note = f"{note} 你最近经常看到这个品类。"

    return {
        "category": category,
        "scene": rule["scene"],
        "tips": tips,
        "note": note,
    }
