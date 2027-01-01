from datetime import datetime, timedelta, timezone

import jwt
from pwdlib import PasswordHash

from app.config import settings


ALGORITHM = "HS256"

password_hash = PasswordHash.recommended()


# Password Hashing
def hash_password(password: str) -> str:
    return password_hash.hash(password)


# Password Verification
def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    return password_hash.verify(
        plain_password,
        hashed_password
    )


# JWT Token Generation
def create_access_token(
    user_id: int,
    token_version: int
) -> str:

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=settings.ACCESS_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expire,
        "token_version": token_version
    }

    return jwt.encode(
        payload,
        settings.JWT_SECRET,
        algorithm=ALGORITHM
    )


# JWT Token Validation
def decode_access_token(token: str) -> dict | None:
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SECRET,
            algorithms=[ALGORITHM],
            options={
                "require": ["sub", "exp", "token_version"]
            }
        )

        user_id = payload["sub"]
        token_version = payload["token_version"]

        if not isinstance(user_id, str):
            return None

        if not user_id.isdecimal():
            return None

        if type(token_version) is not int or token_version < 1:
            return None

        return payload

    except jwt.InvalidTokenError:
        return None