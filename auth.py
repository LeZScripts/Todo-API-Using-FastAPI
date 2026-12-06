import hashlib
import os
import secrets
import time

from fastapi import HTTPException, Request, Response
from pydantic import BaseModel, Field, field_validator

SESSION_COOKIE = "todo_session"
SESSION_SECONDS = 7 * 24 * 60 * 60


class Credentials(BaseModel):
    username: str = Field(min_length=3, max_length=32, pattern=r"^[a-zA-Z0-9_]+$")
    password: str = Field(min_length=8, max_length=128, repr=False)

    @field_validator("username")
    @classmethod
    def normalize_username(cls, value: str) -> str:
        return value.lower()


def password_hash(password: str, salt: bytes) -> bytes:
    return hashlib.scrypt(
        password.encode(), salt=salt, n=2**15, r=8, p=3, maxmem=64 * 1024**2
    )


def token_hash(token: str) -> bytes:
    return hashlib.sha256(token.encode()).digest()


def register_user(conn, credentials: Credentials) -> int:
    salt = secrets.token_bytes(16)
    digest = password_hash(credentials.password, salt)
    result = conn.execute(
        "INSERT INTO users (username, salt, password_hash) VALUES (?, ?, ?) "
        "ON CONFLICT(username) DO NOTHING",
        (credentials.username, salt, digest),
    )
    if result.rowcount == 0:
        raise HTTPException(409, "Username already taken")
    return result.lastrowid


def authenticate(conn, credentials: Credentials) -> int:
    user = conn.execute(
        "SELECT id, salt, password_hash FROM users WHERE username = ?",
        (credentials.username,),
    ).fetchone()
    digest = password_hash(credentials.password, user["salt"] if user else bytes(16))
    expected = user["password_hash"] if user else bytes(len(digest))
    matches = secrets.compare_digest(digest, expected)
    if not user or not matches:
        raise HTTPException(401, "Invalid username or password")
    return user["id"]


def set_session(conn, user_id: int, request: Request, response: Response) -> None:
    token = secrets.token_urlsafe(32)
    now = int(time.time())
    old_token = request.cookies.get(SESSION_COOKIE)
    if old_token:
        conn.execute("DELETE FROM sessions WHERE token_hash = ?", (token_hash(old_token),))
    conn.execute("DELETE FROM sessions WHERE expires_at <= ?", (now,))
    conn.execute(
        "INSERT INTO sessions (token_hash, user_id, expires_at) VALUES (?, ?, ?)",
        (token_hash(token), user_id, now + SESSION_SECONDS),
    )
    response.set_cookie(
        SESSION_COOKIE, token, max_age=SESSION_SECONDS, httponly=True,
        secure=request.url.scheme == "https" or os.getenv("RENDER") == "true",
        samesite="strict",
    )
