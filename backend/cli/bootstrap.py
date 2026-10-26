"""Create the first superuser credential.

The command reads the password from ``TFEM_BOOTSTRAP_PASSWORD``, standard input,
or an interactive prompt. It never accepts the password as a command-line
argument, where it would be visible in the process list.
"""

from __future__ import annotations

import argparse
import getpass
import os
import sys

from backend.config import settings
from backend.modules.identity.bootstrap import BootstrapError, bootstrap_superuser
from backend.modules.identity.passwords import PasswordPolicyViolation
from backend.platform.db import Database
from backend.platform.logging import configure_logging
from backend.platform.schema import require_current_schema


def _read_password(*, from_stdin: bool) -> str:
    environment_password = os.environ.get("TFEM_BOOTSTRAP_PASSWORD")
    if environment_password:
        return environment_password
    if from_stdin:
        return sys.stdin.readline().rstrip("\n")
    first = getpass.getpass("Superuser password: ")
    second = getpass.getpass("Repeat password: ")
    if first != second:
        raise BootstrapError("passwords do not match")
    return first


def main() -> None:
    parser = argparse.ArgumentParser(description="Create the first TFEMngr superuser.")
    parser.add_argument("--email", required=True, help="Superuser email address.")
    parser.add_argument("--name", required=True, help="Display name.")
    parser.add_argument(
        "--password-stdin",
        action="store_true",
        help="Read one password line from standard input instead of prompting.",
    )
    arguments = parser.parse_args()

    configure_logging(settings.log_level)
    database = Database(settings.database_url)
    try:
        require_current_schema(database)
        password = _read_password(from_stdin=arguments.password_stdin)
        user = bootstrap_superuser(
            database,
            settings,
            email=arguments.email,
            display_name=arguments.name,
            password=password,
        )
    except (BootstrapError, PasswordPolicyViolation) as exc:
        if isinstance(exc, PasswordPolicyViolation):
            for issue in exc.issues:
                print(f"Password policy: {issue.message}", file=sys.stderr)
        else:
            print(f"Bootstrap failed: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
    finally:
        database.dispose()

    print(f"Created superuser {user.email} ({user.id}).")
    print("Sign in to change the temporary password and enrol TOTP multi-factor authentication.")


if __name__ == "__main__":
    main()
