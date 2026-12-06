from datetime import datetime

from sqlalchemy import (Boolean, DateTime, Float, ForeignKey, Index, JSON, String,
                       UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    display_name: Mapped[str] = mapped_column(String(50), default="系统管理员")
    role: Mapped[str] = mapped_column(String(20), default="admin")
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    records: Mapped[list["RecognitionRecord"]] = relationship(back_populates="user")
    collections: Mapped[list["UserCollection"]] = relationship(back_populates="user")
    wardrobe_items: Mapped[list["WardrobeItem"]] = relationship(back_populates="user")


class RecognitionRecord(Base):
    __tablename__ = "recognition_records"
    __table_args__ = (Index("ix_records_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    image_path: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(20), index=True)
    category_en: Mapped[str] = mapped_column(String(50))
    confidence: Mapped[float] = mapped_column(Float)
    message: Mapped[str] = mapped_column(String(255))
    mode: Mapped[str] = mapped_column(String(20))
    probabilities: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now, index=True)

    user: Mapped[User] = relationship(back_populates="records")

    @property
    def image_url(self) -> str:
        return f"/media/upload/{self.image_path}"


class UserCollection(Base):
    __tablename__ = "user_collection"
    __table_args__ = (
        UniqueConstraint("user_id", "category", name="uq_user_collection_category"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    category: Mapped[str] = mapped_column(String(20))
    category_en: Mapped[str] = mapped_column(String(50))
    first_recognized_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    last_recognized_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)

    user: Mapped[User] = relationship(back_populates="collections")


class WardrobeItem(Base):
    """用户主动收纳的个人衣橱台账，与自动产生的识别记录相互独立。"""

    __tablename__ = "wardrobe_items"
    __table_args__ = (Index("ix_wardrobe_user_created", "user_id", "created_at"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True)
    # record_id 可为空：允许用户手动补充未识别过的衣物。
    record_id: Mapped[int | None] = mapped_column(
        ForeignKey("recognition_records.id"), nullable=True, index=True
    )
    image_path: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(20), index=True)
    note: Mapped[str | None] = mapped_column(String(255), nullable=True)
    is_favorite: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.now)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, default=datetime.now, onupdate=datetime.now
    )

    user: Mapped[User] = relationship(back_populates="wardrobe_items")
    record: Mapped[RecognitionRecord | None] = relationship()

    @property
    def image_url(self) -> str:
        return f"/media/upload/{self.image_path}"
