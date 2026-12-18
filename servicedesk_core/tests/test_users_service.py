from types import SimpleNamespace
from unittest.mock import MagicMock
from uuid import uuid4

import jwt
import pytest

from app.core.config import Settings
from app.modules.users.schemas import LoginRequest, UserCreate
from app.modules.users.service import UserService, hash_password, verify_password


@pytest.mark.asyncio
async def test_register_hashes_password_and_assigns_client_role():
    service = UserService(
        MagicMock(),
        Settings(jwt_secret_key="test-secret-key-with-at-least-32-chars"),
    )
    service.repository.get_by_email = _async_result(None)
    created = SimpleNamespace(
        id=uuid4(),
        email="client@example.com",
        full_name="Test Client",
        role="client",
        is_active=True,
        hashed_password="",
    )

    async def create_user(**values):
        created.hashed_password = values["hashed_password"]
        return created

    service.repository.create = create_user
    result = await service.register(
        UserCreate(
            email="client@example.com",
            password="secure-password",
            full_name="Test Client",
        )
    )

    assert result.role == "client"
    assert created.hashed_password != "secure-password"
    assert verify_password("secure-password", created.hashed_password)


@pytest.mark.asyncio
async def test_authenticate_returns_signed_token():
    secret = "test-secret-key-with-at-least-32-chars"
    service = UserService(MagicMock(), Settings(jwt_secret_key=secret))
    user_id = uuid4()
    user = SimpleNamespace(
        id=user_id,
        hashed_password=hash_password("secure-password"),
        is_active=True,
    )
    service.repository.get_by_email = _async_result(user)

    token = await service.authenticate(
        LoginRequest(email="client@example.com", password="secure-password")
    )

    assert jwt.decode(token, secret, algorithms=["HS256"])["sub"] == str(user_id)


def _async_result(value):
    async def result(*args, **kwargs):
        return value

    return result
