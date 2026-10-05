"""Create a user from the command line.

Usage (from apps/backend/domain-api):

    .venv/bin/python -m app.scripts.create_user --email user@example.com --org-id <uuid> [--full-name "Name"]

The password is prompted interactively (twice). For automation, pass
``--password-stdin`` and pipe the password through standard input.
"""

import argparse
import asyncio
import getpass
import sys
import uuid

from pydantic import ValidationError

from app.core import database
from app.models import *  # noqa: F403  (register every model in the SQLAlchemy registry)
from app.modules.users.exceptions import EmailAlreadyRegistered, OrganizationNotFound
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a domain-api user.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--org-id", required=True, type=uuid.UUID, help="organization_id")
    parser.add_argument("--full-name", default=None)
    parser.add_argument(
        "--password-stdin",
        action="store_true",
        help="read the password from stdin instead of prompting",
    )
    return parser.parse_args()


def read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\n")

    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        sys.exit("Error: passwords do not match")
    return password


async def create_user(data: UserCreate) -> None:
    try:
        async with database.AsyncSessionLocal() as session:
            user = await UserService(session).create_user(data)
    finally:
        await database.engine.dispose()
    print(f"User created: {user.email} (user_id={user.user_id})")


def main() -> None:
    args = parse_args()
    password = read_password(args.password_stdin)

    try:
        data = UserCreate(
            email=args.email,
            password=password,
            organization_id=args.org_id,
            full_name=args.full_name,
        )
    except ValidationError as exc:
        sys.exit(f"Error: invalid data\n{exc}")

    try:
        asyncio.run(create_user(data))
    except (EmailAlreadyRegistered, OrganizationNotFound) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
