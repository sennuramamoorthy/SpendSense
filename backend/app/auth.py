"""Banker authentication: bcrypt password hashing + JWT bearer tokens.

For v0 we sign tokens with HS256 and a shared secret from env. In production
this would be replaced by SSO/OIDC against the bank's identity provider.
"""
from __future__ import annotations
import os
from datetime import datetime, timedelta, timezone
from typing import Optional
import bcrypt
import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from . import db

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


def authenticate(email: str, password: str) -> Optional[dict]:
    """Look up the banker by email, verify password, return safe profile dict."""
    row = db.fetch_one(
        "SELECT banker_id, email, name, title, location, avatar_color, password_hash "
        "FROM bankers WHERE email = %s",
        (email,),
    )
    if not row or not verify_password(password, row["password_hash"]):
        return None
    return {
        "banker_id": row["banker_id"],
        "email": row["email"],
        "name": row["name"],
        "title": row["title"],
        "location": row["location"],
        "avatar_color": row["avatar_color"],
    }


def get_banker_by_id(banker_id: str) -> Optional[dict]:
    row = db.fetch_one(
        "SELECT banker_id, email, name, title, location, avatar_color "
        "FROM bankers WHERE banker_id = %s",
        (banker_id,),
    )
    return dict(row) if row else None


def current_banker(
    request: Request,
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer),
) -> dict:
    """FastAPI dependency: validate Bearer token and return banker profile.

    Raises 401 on missing/invalid/expired token.
    """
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
