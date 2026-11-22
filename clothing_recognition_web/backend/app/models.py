from datetime import datetime

from sqlalchemy import DateTime, Float, ForeignKey, Index, JSON, String, UniqueConstraint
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
