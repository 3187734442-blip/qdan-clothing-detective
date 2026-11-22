from sqlalchemy import select
from sqlalchemy.orm import Session

from .models import User
from .security import hash_password
from .seed_data import DEFAULT_USERS


def seed_users(db: Session) -> None:
    for item in DEFAULT_USERS:
        user = db.scalar(select(User).where(User.username == item["username"]))
        if user is None:
            db.add(
                User(
                    username=item["username"],
                    password_hash=hash_password(item["password"]),
                    display_name=item["display_name"],
                    role=item["role"],
                )
            )
        elif user.role != item["role"]:
            user.role = item["role"]
    db.commit()
