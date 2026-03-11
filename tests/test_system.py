import pytest
from api.main import app 
import httpx



# Function to create an authenticated client
async def create_authenticated_client(client, is_admin: bool = False):
    email = f"system.test.{id(client)}@email.com"  

    user_data = {
        "name": "System Test User",
        "email": email,
        "password": "1234",
        "admin": is_admin
    }

    await client.post("/users/", json=user_data)

   
    login_resp = await client.post("/users/login", json={
        "email": email,
        "password": user_data["password"]
    })

    access_token = login_resp.json()["access_token"]
    client.headers["Authorization"] = f"Bearer {access_token}"

    return client


# 1. GET /system/
@pytest.mark.asyncio
async def test_system_status_success(client):
    auth_client = await create_authenticated_client(client, is_admin=False)

    response = await auth_client.get("/system/")
    assert response.status_code == 200

    data = response.json()
    assert "id" in data
    assert "name" in data
    assert "email" in data
    assert "admin" in data


@pytest.mark.asyncio
async def test_system_status_unauthenticated(client):
    response = await client.get("/system/")
    assert response.status_code == 401



# 2. GET /system/admin (only admin users)
@pytest.mark.asyncio
async def test_system_admin_access_success(client):
    auth_client = await create_authenticated_client(client, is_admin=True)

    response = await auth_client.get("/system/admin")
    assert response.status_code == 200

    data = response.json()
    assert data["admin"] is True
    assert "email" in data
    assert "id" in data


@pytest.mark.asyncio
async def test_system_admin_access_denied(client):
    auth_client = await create_authenticated_client(client, is_admin=False)

    response = await auth_client.get("/system/admin")
    assert response.status_code == 403
    assert "Admin privileges required" in response.json()["detail"]


@pytest.mark.asyncio
async def test_system_admin_unauthenticated(client):
    response = await client.get("/system/admin")
    assert response.status_code == 401


@pytest.mark.asyncio
async def test_system_admin_with_invalid_token(client):
    bad_client = httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test")
    bad_client.headers["Authorization"] = "Bearer invalid.token.here"

    response = await bad_client.get("/system/admin")
    assert response.status_code == 401