"""Per-user local secret store.

Secrets are encrypted at rest with a local symmetric key. If
FASTJOBCRAWLER_SECRET_KEY is not set, a random development key is created under
var/secrets/local_secret_key. This protects the SQLite rows from plaintext
exposure but is not an enterprise KMS: anyone with both the DB and local key can
decrypt the values.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets as secrets_module
import sqlite3
from dataclasses import dataclass
from pathlib import Path


SECRET_ALGORITHM = "local-xor-hmac-sha256-v1"
DEFAULT_KEY_ENV_VAR = "FASTJOBCRAWLER_SECRET_KEY"


@dataclass(frozen=True)
class SecretMetadata:
    user_id: int
    secret_name: str
    configured: bool
    algorithm: str | None
    updated_at: str | None
    masked_value: str | None


def _decode_key(raw: str) -> bytes:
    raw = raw.strip()
    if not raw:
        raise ValueError("secret key must not be empty")
    try:
        decoded = base64.urlsafe_b64decode(raw + "=" * (-len(raw) % 4))
        if len(decoded) >= 32:
            return decoded
    except Exception:
        pass
    return hashlib.sha256(raw.encode("utf-8")).digest()


def load_or_create_local_secret_key(root_dir: Path) -> bytes:
    env_value = os.environ.get(DEFAULT_KEY_ENV_VAR)
    if env_value:
        return _decode_key(env_value)
    key_path = root_dir.resolve() / "var" / "secrets" / "local_secret_key"
    if key_path.is_file():
        return _decode_key(key_path.read_text(encoding="utf-8"))
    key_path.parent.mkdir(parents=True, exist_ok=True)
    encoded = base64.urlsafe_b64encode(secrets_module.token_bytes(32)).decode("ascii")
    key_path.write_text(encoded, encoding="utf-8")
    return _decode_key(encoded)


def _keystream(key: bytes, nonce: bytes, length: int) -> bytes:
    chunks: list[bytes] = []
    counter = 0
    while sum(len(chunk) for chunk in chunks) < length:
        counter_bytes = counter.to_bytes(8, "big")
        chunks.append(hmac.new(key, nonce + counter_bytes, hashlib.sha256).digest())
        counter += 1
    return b"".join(chunks)[:length]


def encrypt_secret(plaintext: str, key: bytes) -> str:
    nonce = secrets_module.token_bytes(16)
    payload = plaintext.encode("utf-8")
    stream = _keystream(key, nonce, len(payload))
    ciphertext = bytes(a ^ b for a, b in zip(payload, stream, strict=True))
    tag = hmac.new(key, nonce + ciphertext, hashlib.sha256).digest()
    blob = nonce + tag + ciphertext
    return base64.urlsafe_b64encode(blob).decode("ascii")


def decrypt_secret(encrypted_value: str, key: bytes) -> str:
    blob = base64.urlsafe_b64decode(encrypted_value.encode("ascii"))
    if len(blob) < 48:
        raise ValueError("encrypted secret payload is invalid")
    nonce = blob[:16]
    tag = blob[16:48]
    ciphertext = blob[48:]
    expected = hmac.new(key, nonce + ciphertext, hashlib.sha256).digest()
    if not hmac.compare_digest(tag, expected):
        raise ValueError("encrypted secret payload failed integrity check")
    stream = _keystream(key, nonce, len(ciphertext))
    plaintext = bytes(a ^ b for a, b in zip(ciphertext, stream, strict=True))
    return plaintext.decode("utf-8")


def mask_secret(value: str | None) -> str | None:
    if not value:
        return None
    if len(value) <= 8:
        return "****"
    return f"{value[:4]}...{value[-4:]}"


def store_user_secret(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    secret_name: str,
    secret_value: str,
    key: bytes,
) -> SecretMetadata:
    encrypted_value = encrypt_secret(secret_value, key)
    masked_value = mask_secret(secret_value)
    connection.execute(
        """
        INSERT INTO user_secrets (
            user_id, secret_name, encrypted_value, algorithm, masked_value,
            updated_at
        ) VALUES (?, ?, ?, ?, ?, CURRENT_TIMESTAMP)
        ON CONFLICT(user_id, secret_name) DO UPDATE SET
            encrypted_value = excluded.encrypted_value,
            algorithm = excluded.algorithm,
            masked_value = excluded.masked_value,
            updated_at = CURRENT_TIMESTAMP;
        """,
        (user_id, secret_name, encrypted_value, SECRET_ALGORITHM, masked_value),
    )
    connection.commit()
    return get_user_secret_metadata(connection, user_id=user_id, secret_name=secret_name)


def get_user_secret(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    secret_name: str,
    key: bytes,
) -> str | None:
    row = connection.execute(
        """
        SELECT encrypted_value
        FROM user_secrets
        WHERE user_id = ? AND secret_name = ?;
        """,
        (user_id, secret_name),
    ).fetchone()
    if row is None:
        return None
    return decrypt_secret(str(row[0]), key)


def get_user_secret_metadata(
    connection: sqlite3.Connection,
    *,
    user_id: int,
    secret_name: str,
) -> SecretMetadata:
    row = connection.execute(
        """
        SELECT algorithm, masked_value, updated_at
        FROM user_secrets
        WHERE user_id = ? AND secret_name = ?;
        """,
        (user_id, secret_name),
    ).fetchone()
    if row is None:
        return SecretMetadata(
            user_id=user_id,
            secret_name=secret_name,
            configured=False,
            algorithm=None,
            updated_at=None,
            masked_value=None,
        )
    return SecretMetadata(
        user_id=user_id,
        secret_name=secret_name,
        configured=True,
        algorithm=str(row[0]),
        masked_value=str(row[1]) if row[1] is not None else None,
        updated_at=str(row[2]) if row[2] is not None else None,
    )

