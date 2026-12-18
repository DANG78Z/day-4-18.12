import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from uuid import UUID

import jwt
from fastapi import HTTPException, status
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import Settings, get_settings
from app.modules.users.repository import UserRepository
from app.modules.users.schemas import LoginRequest, UserCreate, UserRead


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    digest = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
    return f"scrypt${salt.hex()}${digest.hex()}"


def verify_password(password: str, encoded: str) -> bool:
    try:
        algorithm, salt_hex, digest_hex = encoded.split("$", 2)
        if algorithm != "scrypt":
            return False
        salt = bytes.fromhex(salt_hex)
        expected = bytes.fromhex(digest_hex)
        actual = hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1)
        return hmac.compare_digest(actual, expected)
    except (ValueError, TypeError):
        return False


class UserService:
    def __init__(
        self, session: AsyncSession, settings: Settings | None = None
    ) -> None:
        self.repository = UserRepository(session)
        self.settings = settings or get_settings()

    async def register(self, data: UserCreate) -> UserRead:
        if await self.repository.get_by_email(str(data.email)):
            raise HTTPException(status_code=409, detail="Email is already registered")
        try:
            user = await self.repository.create(
                email=str(data.email).lower(),
                hashed_password=hash_password(data.password),
                full_name=data.full_name,
                role="client",
                is_active=True,
            )
        except IntegrityError as exc:
            await self.repository.session.rollback()
            raise HTTPException(
                status_code=409, detail="Email is already registered"
            ) from exc
        return UserRead.model_validate(user)

    async def authenticate(self, data: LoginRequest) -> str:
        user = await self.repository.get_by_email(str(data.email).lower())
        if user is None or not user.is_active or not verify_password(
            data.password, user.hashed_password
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=self.settings.access_token_expire_minutes
        )
        return jwt.encode(
            {"sub": str(user.id), "exp": expires_at},
            self.settings.jwt_secret_key,
            algorithm=self.settings.jwt_algorithm,
        )

    async def get_user_by_id(self, user_id: UUID) -> UserRead | None:
        user = await self.repository.get_by_id(user_id)
        return UserRead.model_validate(user) if user else None

    async def get_user_by_email(self, email: str) -> UserRead | None:
        user = await self.repository.get_by_email(email.lower())
        return UserRead.model_validate(user) if user else None
