"""Grant or revoke the platform superadmin role of an existing user.

Usage (from apps/backend/domain-api):

    .venv/bin/python -m app.scripts.set_superadmin --email user@example.com [--revoke]

A superadmin has full control over every organization, without needing a
membership. The API only creates new superadmin accounts, and only for a superadmin:
promoting or demoting an existing account is done with this script.
"""

import argparse
import asyncio
import sys

from app.core import database
from app.models import *  # noqa: F403  (register every model in the SQLAlchemy registry)
from app.modules.users.service import UserService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Grant or revoke the superadmin role.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--revoke", action="store_true", help="remove the role instead of granting it")
    return parser.parse_args()


async def set_superadmin(email: str, value: bool) -> None:
    try:
        async with database.AsyncSessionLocal() as session:
            users = UserService(session)
            user = await users.get_by_email(email)
            if user is None:
                sys.exit(f"Error: no user registered with email {email}")
            if user.is_superadmin == value:
                print(f"Nothing to do: {user.email} {'is' if value else 'is not'} superadmin")
                return
            await users.set_superadmin(user, value)
            await session.commit()
    finally:
        await database.engine.dispose()

    print(f"{user.email}: superadmin {'granted' if value else 'revoked'}")


def main() -> None:
    args = parse_args()
    asyncio.run(set_superadmin(args.email, not args.revoke))


if __name__ == "__main__":
    main()
