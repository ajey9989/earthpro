"""Admin helper:  python -m app.cli set-role user@example.org admin"""
import sys

from sqlalchemy import select

from .db import SessionLocal
from .models import ROLES, User


def main(argv: list[str]) -> int:
    if len(argv) != 3 or argv[0] != "set-role" or argv[2] not in ROLES:
        print(f"usage: python -m app.cli set-role <email> <{'|'.join(ROLES)}>")
        return 2
    with SessionLocal() as db:
        user = db.scalar(select(User).where(User.email == argv[1].lower()))
        if not user:
            print("user not found")
            return 1
        user.role = argv[2]
        db.commit()
    print("updated")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
