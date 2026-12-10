"""club_server_migrate: bring the database to the latest schema. No arguments.

The deploy runs it on every start, before club_server_bootstrap
(server_hosting_scripts' server repo contract, #161). It does what
`alembic upgrade head` does in the repo: alembic.ini sits beside the package,
and alembic/env.py reads DATABASE_URL (or the secrets directory) and, for the
data migrations, UPLOAD_DIR.
"""

import sys
from pathlib import Path

from alembic import command
from alembic.config import Config

ALEMBIC_INI = Path(__file__).resolve().parent.parent / "alembic.ini"


def main() -> None:
    """CLI entry point: upgrade to head."""
    if len(sys.argv) > 1:
        print("club_server_migrate takes no arguments", file=sys.stderr)
        sys.exit(1)
    if not ALEMBIC_INI.is_file():
        print(f"club_server_migrate: no alembic.ini at {ALEMBIC_INI}", file=sys.stderr)
        sys.exit(1)
    command.upgrade(Config(str(ALEMBIC_INI)), "head")
    print("Database at head")


if __name__ == "__main__":
    main()
