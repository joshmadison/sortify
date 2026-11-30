from __future__ import annotations

import os
import time

from cryptography.fernet import Fernet, InvalidToken

from .config import SECRET_PATH


def _key() -> bytes:
    try:
        # O_EXCL: if two requests create the key at the same time, only one
        # wins and the other reads it, so no secret is encrypted with a lost key.
        fd = os.open(SECRET_PATH, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        for _ in range(50):  # the creator may still be writing the key
            key = SECRET_PATH.read_bytes().strip()
            if key:
                return key
            time.sleep(0.01)
        raise RuntimeError(f"Encryption key file is empty: {SECRET_PATH}") from None
    key = Fernet.generate_key()
    with os.fdopen(fd, "wb") as handle:
        handle.write(key)
    return key


def encrypt(value: str) -> str:
    if not value:
        return ""
    return Fernet(_key()).encrypt(value.encode("utf-8")).decode("ascii")


def decrypt(token: str) -> str:
    if not token:
        return ""
    try:
        return Fernet(_key()).decrypt(token.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        return ""
