from app.config import UPLOAD_DIR
from app.database import Base, SessionLocal, engine, ensure_schema
from app import models  # noqa: F401
from app.seed import seed_users


def init_database() -> None:
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    Base.metadata.create_all(bind=engine)
    ensure_schema()
    with SessionLocal() as db:
        seed_users(db)
    print("数据库初始化完成，预置账号：admin / 123456（管理员）、user01 / 111111（普通用户）")


if __name__ == "__main__":
    init_database()
