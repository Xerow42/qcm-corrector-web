"""Minimal signed-session authentication for the QCM backend.

Tokens use HMAC-SHA256 with a deployment secret from AUTH_SECRET.
This is not a substitute for TLS, scoped authorization for all routes,
or a full security review before handling student data.
"""
import base64
import hashlib
import hmac
import json
import os
import secrets
import time
from contextvars import ContextVar
from fastapi import HTTPException

current_identity: ContextVar[dict | None] = ContextVar("current_identity", default=None)
ALGORITHM = "pbkdf2_sha256"
ITERATIONS = 310_000


def hash_password(password: str) -> str:
    if len(password) < 8:
        raise ValueError("Password must contain at least 8 characters")
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return f"{ALGORITHM}${ITERATIONS}${salt.hex()}${digest.hex()}"


def verify_password(password: str, stored: str | None) -> bool:
    if not stored or not stored.startswith(f"{ALGORITHM}$"):
        return False  # no automatic plaintext fallback: rotate legacy passwords
    try:
        _, count, salt, expected = stored.split("$", 3)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt), int(count))
        return hmac.compare_digest(actual, bytes.fromhex(expected))
    except (TypeError, ValueError):
        return False


def _secret() -> bytes:
    value = os.environ.get("AUTH_SECRET", "")
    if len(value) < 32:
        raise RuntimeError("AUTH_SECRET must contain at least 32 characters")
    return value.encode()


def _enc(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode()


def _dec(data: str) -> bytes:
    return base64.urlsafe_b64decode(data + "=" * (-len(data) % 4))


def issue_token(user_id: int, role: str) -> str:
    payload = _enc(json.dumps({"sub": int(user_id), "role": role, "exp": int(time.time()) + 8 * 3600}, separators=(",", ":")).encode())
    signature = _enc(hmac.new(_secret(), payload.encode(), hashlib.sha256).digest())
    return f"{payload}.{signature}"


def verify_token(token: str) -> dict:
    try:
        payload, signature = token.split(".", 1)
        expected = hmac.new(_secret(), payload.encode(), hashlib.sha256).digest()
        if not hmac.compare_digest(expected, _dec(signature)):
            raise ValueError("bad signature")
        claims = json.loads(_dec(payload))
        if int(claims["exp"]) <= int(time.time()) or claims.get("role") not in {"admin", "enseignant"}:
            raise ValueError("expired or invalid")
        claims["sub"] = int(claims["sub"])
        return claims
    except (ValueError, TypeError, KeyError, UnicodeError) as exc:
        raise HTTPException(status_code=401, detail="Invalid or expired authentication token") from exc
