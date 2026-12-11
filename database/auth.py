"""Local password hashing and credential storage for MiBank."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from pathlib import Path
import secrets
import tempfile
import threading

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CREDENTIALS_PATH = PROJECT_ROOT / "data" / "mibank_credentials.json"
PASSWORD_MIN_LENGTH = 8
PASSWORD_MAX_LENGTH = 128
PBKDF2_ITERATIONS = 310_000
_CREDENTIALS_LOCK = threading.Lock()


def validate_password(password: str) -> str:
    if not isinstance(password, str):
        raise ValueError("Kata sandi harus berupa teks.")
    if len(password) < PASSWORD_MIN_LENGTH:
        raise ValueError(f"Kata sandi minimal {PASSWORD_MIN_LENGTH} karakter.")
    if len(password) > PASSWORD_MAX_LENGTH:
        raise ValueError(f"Kata sandi maksimal {PASSWORD_MAX_LENGTH} karakter.")
    return password


def _normalized_account_id(account_id: str) -> str:
    if not isinstance(account_id, str) or not account_id.strip():
        raise ValueError("ID nasabah tidak boleh kosong.")
    return account_id.strip().upper()


def _hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
    )
    return "$".join(
        (
            "pbkdf2_sha256",
            str(PBKDF2_ITERATIONS),
            base64.urlsafe_b64encode(salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )
    )


def _load_credentials(path: str | Path) -> dict[str, str]:
    target = Path(path)
    if not target.exists():
        return {}
    with target.open("r", encoding="utf-8") as handle:
        data = json.load(handle)
    if not isinstance(data, dict) or any(
        not isinstance(account_id, str) or not isinstance(value, str)
        for account_id, value in data.items()
    ):
        raise ValueError("Format berkas kredensial tidak valid.")
    return data


def _write_credentials(path: str | Path, credentials: dict[str, str]) -> None:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    file_descriptor, temporary_name = tempfile.mkstemp(
        prefix=f".{target.stem}_",
        suffix=".tmp",
        dir=str(target.parent),
    )
    try:
        with os.fdopen(file_descriptor, "w", encoding="utf-8") as handle:
            json.dump(credentials, handle, ensure_ascii=False, indent=2)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary_name, target)
    except Exception:
        if os.path.exists(temporary_name):
            os.unlink(temporary_name)
        raise


def has_password(
    account_id: str,
    credentials_path: str | Path = DEFAULT_CREDENTIALS_PATH,
) -> bool:
    normalized_id = _normalized_account_id(account_id)
    with _CREDENTIALS_LOCK:
        return normalized_id in _load_credentials(credentials_path)


def set_password(
    account_id: str,
    password: str,
    credentials_path: str | Path = DEFAULT_CREDENTIALS_PATH,
) -> None:
    normalized_id = _normalized_account_id(account_id)
    validated_password = validate_password(password)
    with _CREDENTIALS_LOCK:
        credentials = _load_credentials(credentials_path)
        credentials[normalized_id] = _hash_password(validated_password)
        _write_credentials(credentials_path, credentials)


def verify_password(
    account_id: str,
    password: str,
    credentials_path: str | Path = DEFAULT_CREDENTIALS_PATH,
) -> bool:
    normalized_id = _normalized_account_id(account_id)
    if not isinstance(password, str) or not 1 <= len(password) <= PASSWORD_MAX_LENGTH:
        return False
    with _CREDENTIALS_LOCK:
        stored_hash = _load_credentials(credentials_path).get(normalized_id)
    if stored_hash is None:
        return False
    try:
        algorithm, iterations_text, salt_text, digest_text = stored_hash.split("$")
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_text)
        if not 1 <= iterations <= 2_000_000:
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected_digest = base64.urlsafe_b64decode(digest_text.encode("ascii"))
    except (ValueError, UnicodeEncodeError):
        return False
    try:
        password_bytes = password.encode("utf-8")
    except UnicodeEncodeError:
        return False
    actual_digest = hashlib.pbkdf2_hmac("sha256", password_bytes, salt, iterations)
    return hmac.compare_digest(actual_digest, expected_digest)
