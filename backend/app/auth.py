"""Banker authentication: bcrypt password hashing + JWT bearer tokens."""
from __future__ import annotations
import os
from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials


JWT_SECRET = os.getenv("JWT_SECRET", "dev-secret-change-me")
JWT_ALGO = "HS256"
JWT_EXP_HOURS = int(os.getenv("JWT_EXP_HOURS", "12"))

bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode(), bcrypt.gensalt()).decode()


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode(), hashed.encode())
    except (ValueError, TypeError):
        return False


def create_token(banker_id: str, email: str, name: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": banker_id,
        "email": email,
        "name": name,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(hours=JWT_EXP_HOURS)).timestamp()),
    }
    return jwt.encode(payload, JWT_SECRET, algorithm=JWT_ALGO)


def decode_token(token: str) -> dict:
    return jwt.decode(token, JWT_SECRET, algorithms=[JWT_ALGO])


def _safe_profile(b: dict) -> dict:
    return {
        "banker_id":    b["banker_id"],
        "email":        b["email"],
        "name":         b["name"],
        "title":        b.get("title"),
        "location":     b.get("location"),
        "avatar_color": b.get("avatar_color"),
    }


def authenticate(email: str, password: str) -> Optional[dict]:
    from .store import store
    b = store.get_banker_by_email(email)
    if not b or not verify_password(password, b["password_hash"]):
        return None
    return _safe_profile(b)


def get_banker_by_id(banker_id: str) -> Optional[dict]:
    from .store import store
    b = store.get_banker_by_id(banker_id)
    return _safe_profile(b) if b else None


def current_banker(
    request: Request,
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> dict:
    if not creds or creds.scheme.lower() != "bearer":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing bearer token")
    try:
        payload = decode_token(creds.credentials)
    except jwt.ExpiredSignatureError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "token expired")
    except jwt.InvalidTokenError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid token")

    banker = get_banker_by_id(payload.get("sub"))
    if not banker:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "banker not found")
    return banker
