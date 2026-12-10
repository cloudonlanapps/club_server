"""club_server_bootstrap: create or update the sudo super admin user.

    BOOTSTRAP_PASSWORD=... club_server_bootstrap    (or /run/secrets/bootstrap_password)

The deploy runs it on every start, after club_server_migrate, with no
arguments (server_hosting_scripts' server repo contract, #161). It creates
the 'sudo' super admin user if it doesn't exist, or updates the password if
it does, so the password in the deploy's secret store is always the one that
works. The password is read as the app reads its settings, never from the
command line, which every local user can read in the process list.
"""

import asyncio
import json
import os
import sys
from pathlib import Path

from sqlalchemy import select

from .db.engine import async_session_maker
from .db.models.user import User, UserStatus
from .services.auth import AuthService
from .utils import now_utc_ms


async def bootstrap_sudo_user(password: str) -> bool:
    """Create or update the sudo super admin user.

    Args:
        password: The password to set for the sudo user.

    Returns:
        True if user was created, False if updated.
    """
    async with async_session_maker() as session:
        result = await session.execute(
            select(User).where(User.username == "sudo", User.deleted_at.is_(None))
        )
        user = result.scalar_one_or_none()

        if user:
            user.password = AuthService.hash_password(password)
            user.password_changed_at = now_utc_ms()
            await session.commit()
            return False
        else:
            user = User(
                username="sudo",
                password=AuthService.hash_password(password),
                first_name="Super Admin",
                status=UserStatus.active.value,
                is_super_admin=1,
                roles=json.dumps({"roles": ["admin"]}),
                created_at=now_utc_ms(),
            )
            session.add(user)
            await session.commit()
            return True


MIN_PASSWORD_LENGTH = 6
SECRET_FILE = Path("/run/secrets/bootstrap_password")


def password_from_environment(secret_file: Path | None = None) -> str | None:
    """BOOTSTRAP_PASSWORD, else the secret file the deploy mounts, else None."""
    value = os.environ.get("BOOTSTRAP_PASSWORD")
    if value:
        return value
    secret_file = secret_file or SECRET_FILE
    if secret_file.is_file():
        return secret_file.read_text().strip() or None
    return None


def main() -> None:
    """CLI entry point for bootstrap utility."""
    if len(sys.argv) > 1:
        print(
            "club_server_bootstrap takes no arguments: the password is BOOTSTRAP_PASSWORD"
            " or /run/secrets/bootstrap_password",
            file=sys.stderr,
        )
        sys.exit(1)
    password = password_from_environment()
    if not password:
        print(
            "club_server_bootstrap: no password (BOOTSTRAP_PASSWORD or /run/secrets/bootstrap_password)",
            file=sys.stderr,
        )
        sys.exit(1)
    if len(password) < MIN_PASSWORD_LENGTH:
        print(
            f"Error: Password must be at least {MIN_PASSWORD_LENGTH} characters",
            file=sys.stderr,
        )
        sys.exit(1)

    created = asyncio.run(bootstrap_sudo_user(password))

    if created:
        print("Created sudo super admin user")
    else:
        print("Updated password for sudo super admin user")


if __name__ == "__main__":
    main()
