import pytest
import httpx
from httpx import ASGITransport
from api.main import app




# Functions to extract refresh_token from response cookie
def get_access_token_from_response(response):
    data = response.json()
    return data.get("access_token")


def get_refresh_token_from_response(response):
    return response.cookies.get("refresh_token")





# 1. Create User (POST /users/)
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
        "email": "duplicate@email.com",
        "password": "pass123",
        "admin": False
    }
    await client.post("/users/", json=payload)

    # Try to create the same user again
    response = await client.post("/users/", json=payload)
    assert response.status_code == 400
    assert response.json()["detail"] == "This email is already used."




# 2. Login (POST /users/login)
@pytest.mark.asyncio
async def test_login_success(client):
    user_data = {
        "name": "Test Login",
        "email": "test.login@email.com",
        "password": "1234",
        "admin": True
    }
    await client.post("/users/", json=user_data)

    login_payload = {
        "email": user_data["email"],
        "password": user_data["password"]
    }

    response = await client.post("/users/login", json=login_payload)
    assert response.status_code == 200

    data = response.json()
    assert "access_token" in data
    assert data["token_type"] == "Bearer"
    assert "user" in data
    assert data["user"]["email"] == user_data["email"]
    assert data["user"]["admin"] is True


    refresh_token = get_refresh_token_from_response(response)
    assert refresh_token is not None


@pytest.mark.asyncio
async def test_login_invalid_credentials(client):
    payload = {
        "email": "userinexistent@email.com",
        "password": "wrong"
    }
    response = await client.post("/users/login", json=payload)
    assert response.status_code == 400
    assert "User not registred or invalid credentials" in response.json()["detail"]



# 3. Refresh token (POST /users/refresh)
@pytest.mark.asyncio
async def test_refresh_token_success(client):
    user_data = {
        "name": "Refresh User",
        "email": "refresh@email.com",
        "password": "refresh1234"
    }
    await client.post("/users/", json=user_data)

    login_resp = await client.post("/users/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    assert login_resp.status_code == 200

    access_token = get_access_token_from_response(login_resp)
    assert access_token is not None

    old_refresh = get_refresh_token_from_response(login_resp)
    assert old_refresh is not None

  
    refresh_resp = await client.post("/users/refresh")
    assert refresh_resp.status_code == 200

    data = refresh_resp.json()
    assert "access_token" in data
    assert data["token_type"] == "Bearer"

    new_refresh = get_refresh_token_from_response(refresh_resp)
    assert new_refresh is not None
    assert new_refresh != old_refresh 


@pytest.mark.asyncio
async def test_refresh_no_cookie(client):
    response = await client.post("/users/refresh")
    assert response.status_code in (401, 422, 400)



pytest.mark.asyncio
async def test_refresh_old_token_invalid_after_rotation(client):
    user_data = {
        "name": "Old Token Test", 
        "email": "oldtoken@email.com", 
        "password": "oldtoken123"
    }
    await client.post("/users/", json=user_data)

    login_resp = await client.post("/users/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    assert login_resp.status_code == 200


    old_refresh = get_refresh_token_from_response(login_resp)
    assert old_refresh is not None


    refresh_resp = await client.post("/users/refresh")
    assert refresh_resp.status_code == 200
    

    bad_client = httpx.AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    )
    bad_client.cookies.set("refresh_token", old_refresh)


    bad_resp = await bad_client.post("/users/refresh")
    assert bad_resp.status_code == 401
    assert "Refresh token revoked or expired" in bad_resp.json()["detail"]



# 4. Update user (PUT /users/)
pytest.mark.asyncio
async def test_update_user_success(client):
    user_data = {
        "name": "Update User",
        "email": "update@email.com",
        "password": "oldpass1234",
        "admin": False
    }
    await client.post("/users/", json=user_data)

    login_resp = await client.post("/users/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    assert login_resp.status_code == 200


    data_login = login_resp.json()
    access_token = data_login.get("access_token")
    assert access_token is not None, "Access token not found in login response"


    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    update_payload = {
        "name": "Updated User Name",
        "password": "Newpass1234"
    }

    response = await client.put("/users/", json=update_payload, headers=headers)
    assert response.status_code == 200, f"Update failed: {response.text}"

    data = response.json()
    assert data["name"] == "Updated User Name"

    new_refresh = get_refresh_token_from_response(response)
    assert new_refresh is not None

@pytest.mark.asyncio
async def test_update_email_already_used(client):

    await client.post("/users/", json={
        "name": "User One",
        "email": "user1@email.com",
        "password": "user1",
        "admin": False
    })


    user_two_data = {
        "name": "User Two",
        "email": "user2@email.com",
        "password": "user2",
        "admin": False
    }
    await client.post("/users/", json=user_two_data)

    login_resp = await client.post("/users/login", json={
        "email": user_two_data["email"],
        "password": user_two_data["password"]
    })
    access_token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    response = await client.put(
        "/users/",
        json={"email": "user1@email.com"},
        headers=headers
    )
    assert response.status_code == 400
    assert "This email is already in use" in response.json()["detail"]


@pytest.mark.asyncio
async def test_update_email_same_as_current(client):
    user_data = {
        "name": "Self Update",
        "email": "self@email.com",
        "password": "123456789"
    }
    await client.post("/users/", json=user_data)

    login_resp = await client.post("/users/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    access_token = login_resp.json()["access_token"]
    headers = {"Authorization": f"Bearer {access_token}"}

    response = await client.put(
        "/users/",
        json={"email": user_data["email"]}, 
        headers=headers
    )
    assert response.status_code == 200


async def test_update_admin(client):
    user_data = {
        "name": "Admin",
        "email": "admin@email.com",
        "password": "admin1234",
        "admin": False
    }
    await client.post("/users/", json=user_data)

    login_resp = await client.post("/users/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    assert login_resp.status_code == 200

 
    data_login = login_resp.json()
    access_token = data_login.get("access_token")
    assert access_token is not None, "Access token not found in login response"


    headers = {
        "Authorization": f"Bearer {access_token}"
    }

  
    update_payload = {"admin": True}

    response = await client.put("/users/", json=update_payload, headers=headers)
    if response.status_code != 200:
        print(f"Update fail with status {response.status_code}: {response.text}")
        assert False, "Update not returned 200"

    assert response.status_code == 200, f"Update failed: {response.text}"

    data = response.json()
    assert data["admin"] is True, f"Admin not updated: {data.get('admin')}"
  
    new_refresh = get_refresh_token_from_response(response)
    assert new_refresh is not None


# 5. Logout (POST /users/logout)
@pytest.mark.asyncio
async def test_logout_success(client):
    user_data = {
        "name": "Logout User",
        "email": "logout@email.com",
        "password": "logout123"
    }
    await client.post("/users/", json=user_data)

    login_resp = await client.post("/users/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    assert login_resp.status_code == 200

    data_login = login_resp.json()
    access_token = data_login.get("access_token")
    assert access_token is not None

    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    assert get_refresh_token_from_response(login_resp) is not None

    response = await client.post("/users/logout", headers=headers)
    assert response.status_code == 204, f"Logout failed: {response.text}"

    assert response.cookies.get("refresh_token") is None


@pytest.mark.asyncio
async def test_logout_no_access_token(client):
    response = await client.post("/users/logout")
    assert response.status_code == 401
    assert response.json()["detail"] == "Missing Authorization header" 


@pytest.mark.asyncio
async def test_logout_invalid_access_token(client):
    headers = {"Authorization": "Bearer invalid.token"}
    response = await client.post("/users/logout", headers=headers)
    assert response.status_code == 401




# 6. Delete user (DELETE /users/)
@pytest.mark.asyncio
async def test_delete_user_success(client):
    user_data = {
        "name": "To Delete",
        "email": "deleteuser@email.com",
        "password": "deletepass"
    }
    await client.post("/users/", json=user_data)

    
    login_resp = await client.post("/users/login", json={
        "email": user_data["email"],
        "password": user_data["password"]
    })
    assert login_resp.status_code == 200


    data_login = login_resp.json()
    access_token = data_login.get("access_token")
    assert access_token is not None, "Access token not found in login response"

    headers = {
        "Authorization": f"Bearer {access_token}"
    }

    
    response = await client.delete("/users/", headers=headers)
    assert response.status_code == 204, f"Expected 204 No Content, but got: {response.text}"


@pytest.mark.asyncio
async def test_delete_user_unauthenticated(client):
    response = await client.delete("/users/")
    assert response.status_code == 401, f"Expected 401 Unauthorized, but got {response.status_code}"


@pytest.mark.asyncio
async def test_delete_user_invalid_token(client):
    headers = {"Authorization": "Bearer invalid_token"}
    response = await client.delete("/users/", headers=headers)
    assert response.status_code == 401, f"Expected 401 Unauthorized, but got {response.status_code}"


