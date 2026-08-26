import pytest

@pytest.mark.asyncio
async def test_register_and_login(client):
    # 1. Register User
    reg_payload = {
        "email": "testuser@finwise.ai",
        "password": "Password123!",
        "full_name": "Test User",
        "phone_number": "+91 9999999999"
    }
    res_reg = await client.post("/api/v1/auth/register", json=reg_payload)
    assert res_reg.status_code == 201
    data_reg = res_reg.json()
    assert data_reg["success"] is True
    assert data_reg["data"]["email"] == "testuser@finwise.ai"

    # 2. Login User
    login_payload = {
        "email": "testuser@finwise.ai",
        "password": "Password123!"
    }
    res_login = await client.post("/api/v1/auth/login", json=login_payload)
    assert res_login.status_code == 200
    data_login = res_login.json()
    assert data_login["success"] is True
    assert "access_token" in data_login["data"]
    assert "refresh_token" in data_login["data"]
