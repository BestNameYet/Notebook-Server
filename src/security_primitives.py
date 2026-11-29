"""Foundation Security Primitives & POSIX Storage Utility

Purpose:
    Provides CSPRNG token generation functions (128-bit integer tokens and URL-safe base64 keys),
    integer token format validation, and local key-value persistence enforcing POSIX 0600 file permissions.

Architectural Tier & Dependencies:
    - Tier: Tier 1 (Foundation Security & Storage Primitives)
    - Single Source of Truth: Reads/writes local .env credential store
    - Primary External Dependencies: None (Standard Library: os, secrets, pathlib)

Security & Boundary Invariants:
    - File Permissions: Enforces owner-only read/write permissions (POSIX 0600) on persistent storage
    - Cryptographic Randomness: Uses CSPRNG (secrets module) for all auto-generated keys

CLI Execution / Verification Command:
    $ pytest -v tests/test_security_primitives.py
"""

import os
from pathlib import Path
import secrets
from typing import Final

_DEFAULT_ENV_PATH: Final[Path] = Path(".env")
_MIN_INT_SECRET_VALUE: Final[int] = 10**12


def generate_secure_token(is_integer: bool = True) -> str:
    """Generates a cryptographically secure token using CSPRNG.

    Implementation Blueprint:
        1. If is_integer is True, call secrets.randbits(128) and offset by _MIN_INT_SECRET_VALUE.
        2. Convert integer to string and return.
        3. If is_integer is False, return formatted string with secrets.token_urlsafe(32).

    Args:
        is_integer: If True, returns a positive integer string. Otherwise returns URL-safe string.

    Returns:
        str: Cryptographically secure secret string.

    Raises:
        None

    Security & Side-Effect Invariants:
        - Uses CSPRNG secrets module for entropy guarantee.
    """
    if is_integer:
        random_int: int = secrets.randbits(128) + _MIN_INT_SECRET_VALUE
        return str(random_int)
    return f"mcp_{secrets.token_urlsafe(32)}"


def validate_integer_token(raw_secret: str) -> int:
    """Validates that a secret string represents a positive integer token.

    Implementation Blueprint:
        1. Convert raw_secret string to integer using int().
        2. Verify that resulting integer is strictly greater than 0.
        3. Return parsed integer value or raise ValueError on invalid input.

    Args:
        raw_secret: Raw string representation of the secret token.

    Returns:
        int: Parsed positive integer token value.

    Raises:
        ValueError: If raw_secret cannot be parsed as an integer or is <= 0.

    Security & Side-Effect Invariants:
        - Prevents unauthenticated or malformed integer credentials from starting server.
    """
    try:
        val: int = int(raw_secret)
        if val <= 0:
            raise ValueError(f"Integer token must be positive, got {val}")
        return val
    except ValueError as error:
        raise ValueError(
            f"Secret validation failed: '{raw_secret}' is not a valid integer."
        ) from error


def persist_secret_securely(
    key: str,
    value: str,
    env_file_path: Path = _DEFAULT_ENV_PATH,
) -> None:
    """Persists a key-value pair to disk with restricted POSIX 0600 permissions.

    Implementation Blueprint:
        1. Parse existing key-value pairs from env_file_path if file exists.
        2. Update or insert the key-value pair.
        3. Write formatted key-value pairs back to env_file_path.
        4. Apply POSIX 0600 (owner read/write only) permissions using os.chmod().

    Args:
        key: Environment variable identifier name.
        value: Secret credential value to persist.
        env_file_path: Target path for the environment file.

    Returns:
        None

    Raises:
        OSError: If file permissions cannot be modified.

    Security & Side-Effect Invariants:
        - Enforces strict POSIX 0600 permissions on disk storage.
    """
    env_records: dict[str, str] = {}
    if env_file_path.exists():
        with open(env_file_path, "r", encoding="utf-8") as env_file:
            for line in env_file:
                line_str = line.strip()
                if "=" in line_str and not line_str.startswith("#"):
                    k, v = line_str.split("=", 1)
                    env_records[k.strip()] = v.strip("'\"")

    env_records[key] = value

    with open(env_file_path, "w", encoding="utf-8") as env_file:
        for k, v in env_records.items():
            env_file.write(f"{k}='{v}'\n")

    try:
        os.chmod(env_file_path, 0o600)
    except OSError as error:
        raise OSError(f"Could not enforce POSIX 0600 permissions on {env_file_path}: {error}") from error
