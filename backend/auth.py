# Authentication: password hashing and cookie sessions.
import hashlib
import hmac
import secrets
import time
from typing import Annotated

from fastapi import Cookie, Depends, HTTPException, Response

from database import SessionDep
from models import User, UserSession

COOKIE = "hq_session"
SESSION_SECONDS = 7 * 24 * 60 * 60  # 7 days


def scrypt(password: str, salt: str) -> str:
    return hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()


def hash_password(password: str) -> str:
    """Passwords are never stored as plain text: random salt + scrypt hash."""
    salt = secrets.token_hex(16)
    return salt + ":" + scrypt(password, salt)


def check_password(password: str, stored: str) -> bool:
    salt, expected = stored.split(":")
    return hmac.compare_digest(scrypt(password, salt), expected)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def start_session(session: SessionDep, response: Response, user_id: int) -> None:
    token = secrets.token_hex(32)
    session.add(UserSession(token_hash=hash_token(token), user_id=user_id,
                            expires_at=time.time() + SESSION_SECONDS))
    session.commit()
    # httponly: JavaScript cannot read it. samesite: other sites cannot send it.
    response.set_cookie(COOKIE, token, max_age=SESSION_SECONDS, httponly=True, samesite="strict")


def end_session(session: SessionDep, response: Response, token: str | None) -> None:
    if token:
        row = session.get(UserSession, hash_token(token))
        if row:
            session.delete(row)
            session.commit()
    response.delete_cookie(COOKIE)


def get_current_user(session: SessionDep, hq_session: Annotated[str | None, Cookie()] = None) -> User:
    """Dependency that protects routes: only logged-in users may continue."""
    row = session.get(UserSession, hash_token(hq_session)) if hq_session else None
    if row is None or row.expires_at < time.time():
        raise HTTPException(status_code=401, detail="Please log in.")
    return session.get(User, row.user_id)


CurrentUser = Annotated[User, Depends(get_current_user)]
