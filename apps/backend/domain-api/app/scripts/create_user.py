"""Create a user from the command line, optionally adding them to an organization.

Usage (from apps/backend/domain-api):

    .venv/bin/python -m app.scripts.create_user --email user@example.com \
        [--full-name "Name"] [--org-id <uuid> [--role admin|member]] [--superadmin]

User and membership are created in a single transaction: if the membership
fails, the user is not created either.

``--superadmin`` grants the platform role (full control over every
organization). The API also creates superadmin accounts, but only for a superadmin
(``POST /members`` with ``is_superadmin``); this script, together with
``app.scripts.set_superadmin``, is how the first one is made and how an existing
account is promoted or demoted: the API never changes the role of an existing user.

The password is prompted interactively (twice). For automation, pass
``--password-stdin`` and pipe the password through standard input.

Development: with ``DEBUG=true`` an empty password means the default
development password (``dev``). It is shorter than the 8 characters the API
requires, so it is accepted only here and only in debug mode.
"""

import argparse
import asyncio
import getpass
import sys
import uuid

from pydantic import ValidationError

from app.core import database
from app.core.config import settings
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
        "--superadmin",
        action="store_true",
        help="grant the platform superadmin role (full control over every organization)",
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


# Default password of every development user (see scripts/database/sample_data*.sql)
DEV_PASSWORD = "dev"


def read_password(from_stdin: bool) -> str:
    """The password typed/piped by the user. Empty string means "use the default"."""
    if from_stdin:
        return sys.stdin.readline().rstrip("\n")

    prompt = f"Password (empty = '{DEV_PASSWORD}'): " if settings.debug else "Password: "
    password = getpass.getpass(prompt)
    if not password and settings.debug:
        return ""
    if password != getpass.getpass("Repeat password: "):
        sys.exit("Error: passwords do not match")
    return password


async def create_user(
    data: UserCreate,
    organization_id: uuid.UUID | None,
    role: MembershipRole,
    superadmin: bool,
) -> None:
    try:
        async with database.AsyncSessionLocal() as session:
            users = UserService(session)
            user = await users.create_user(data)
            if superadmin:
                await users.set_superadmin(user, True)
            if organization_id is not None:
                await MembershipService(session).add_member(user.user_id, organization_id, role)
            # Single commit: user + membership are atomic (closing the session rolls back on error)
            await session.commit()
    finally:
        await database.engine.dispose()

    print(f"User created: {user.email} (user_id={user.user_id})")
    if superadmin:
        print("Platform role: superadmin")
    if organization_id is not None:
        print(f"Membership: {role} of organization {organization_id}")


def main() -> None:
    args = parse_args()
    password = read_password(args.password_stdin)
    use_dev_password = not password and settings.debug
    if not password and not use_dev_password:
        sys.exit(f"Error: empty password (the '{DEV_PASSWORD}' default only applies with DEBUG=true)")

    try:
        data = UserCreate(
            email=args.email,
            # Placeholder that passes validation; replaced by the dev password below
            password="x" * 8 if use_dev_password else password,
            full_name=args.full_name,
        )
    except ValidationError as exc:
        sys.exit(f"Error: invalid data\n{exc}")
    if use_dev_password:
        # Deliberately skips the minimum length: development only
        data = data.model_copy(update={"password": DEV_PASSWORD})

    try:
        asyncio.run(
            create_user(data, args.org_id, args.role or MembershipRole.MEMBER, args.superadmin)
        )
    except (EmailAlreadyRegistered, OrganizationNotFound, AlreadyMember) as exc:
        sys.exit(f"Error: {exc}")


if __name__ == "__main__":
    main()
