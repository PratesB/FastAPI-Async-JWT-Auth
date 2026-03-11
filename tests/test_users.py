import pytest
import httpx
from httpx import ASGITransport
from api.main import app


@pytest.mark.asyncio
async def test_create_user(client):
    response = await client.post(
        "/users/",  
        json={
            "name": "test",
            "email": "test@email.com",
            "password": "1234",
            "admin": False
        }
    )
    assert response.status_code == 201
    data = response.json()
    assert data["name"] == "test"
    assert data["email"] == "test@email.com"
    assert data["admin"] == False



@pytest.mark.asyncio
async def test_register_email_already_exists(client):
    # First user
    payload = {
        "name": "duplicate",
        "email": "duplicate@example.com",
        "password": "pass123",
        "admin": False
    }
    await client.post("/users/", json=payload)

    # Try to create the same user again
    response = await client.post("/users/", json=payload)
    assert response.status_code == 400
    assert response.json()["detail"] == "This email is already used."