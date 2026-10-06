"""Create a user from the command line, optionally adding them to an organization.

Usage (from apps/backend/domain-api):

    .venv/bin/python -m app.scripts.create_user --email user@example.com \
        [--full-name "Name"] [--org-id <uuid> [--role owner|admin|member|guest]]

User and membership are created in a single transaction: if the membership
fails, the user is not created either.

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
from app.modules.memberships.exceptions import AlreadyMember, OrganizationNotFound
from app.modules.memberships.models import MembershipRole
from app.modules.memberships.service import MembershipService
from app.modules.users.exceptions import EmailAlreadyRegistered
from app.modules.users.schemas import UserCreate
from app.modules.users.service import UserService


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Create a domain-api user.")
    parser.add_argument("--email", required=True)
    parser.add_argument("--full-name", default=None)
    parser.add_argument("--org-id", type=uuid.UUID, default=None, help="organization to join")
    parser.add_argument(
        "--role",
        type=MembershipRole,
        choices=list(MembershipRole),
        default=None,
        help="role in --org-id (default: member)",
    )
    parser.add_argument(
        "--password-stdin",
        action="store_true",
        help="read the password from stdin instead of prompting",
    )
    args = parser.parse_args()
    if args.role is not None and args.org_id is None:
        parser.error("--role requires --org-id")
    return args


def read_password(from_stdin: bool) -> str:
    if from_stdin:
        return sys.stdin.readline().rstrip("\n")

    password = getpass.getpass("Password: ")
    if password != getpass.getpass("Repeat password: "):
        sys.exit("Error: passwords do not match")
    return password


async def create_user(
    data: UserCreate,
    organization_id: uuid.UUID | None,
    role: MembershipRole,
) -> None:
    try:
        async with database.AsyncSessionLocal() as session:
            user = await UserService(session).create_user(data)
            if organization_id is not None:
                await MembershipService(session).add_member(user.user_id, organization_id, role)
            # Single commit: user + membership are atomic (closing the session rolls back on error)
            await session.commit()
    finally:
        await database.engine.dispose()

    print(f"User created: {user.email} (user_id={user.user_id})")
    if organization_id is not None:
        print(f"Membership: {role} of organization {organization_id}")


def main() -> None:
    args = parse_args()
    password = read_password(args.password_stdin)

    try:
        data = UserCreate(email=args.email, password=password, full_name=args.full_name)
    except ValidationError as exc:
        sys.exit(f"Error: invalid data\n{exc}")

    try:
        asyncio.run(create_user(data, args.org_id, args.role or MembershipRole.MEMBER))
    except (EmailAlreadyRegistered, OrganizationNotFound, AlreadyMember) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
