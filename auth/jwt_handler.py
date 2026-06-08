"""JWT token creation and verification."""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

import jwt

from config.settings import settings


@dataclass
class TokenPayload:
    user_id: str
    exp: float
    iat: float


def create_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user_id,
        "iat": now,
        "exp": now + timedelta(days=settings.jwt_expire_days),
    }
    return jwt.encode(payload, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def verify_token(token: str) -> TokenPayload | None:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return TokenPayload(
            user_id=payload["sub"],
            exp=payload["exp"],
            iat=payload["iat"],
        )
    except (jwt.ExpiredSignatureError, jwt.InvalidTokenError):
        return None
