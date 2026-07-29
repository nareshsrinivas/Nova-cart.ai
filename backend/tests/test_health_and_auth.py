import pytest
from httpx import ASGITransport, AsyncClient

from app.core.security import create_access_token, decode_access_token, hash_password, verify_password
from app.main import app


def test_password_hash_roundtrip():
    hashed = hash_password("password123")
    assert verify_password("password123", hashed)
    assert not verify_password("wrong-password", hashed)


def test_jwt_roundtrip():
    token = create_access_token(subject="user-123")
    assert decode_access_token(token) == "user-123"


def test_jwt_invalid_token_returns_none():
    assert decode_access_token("not-a-real-token") is None


@pytest.mark.asyncio
async def test_health_endpoint():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        response = await client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
