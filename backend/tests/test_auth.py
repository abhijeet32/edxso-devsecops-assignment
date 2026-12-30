import pytest
from fastapi import HTTPException
from app.auth import authenticate, DEMO_USER_ID, SECOND_DEMO_USER_ID
from app.config import settings

def test_demo_token_maps_to_server_side_identity():
    assert authenticate(f"Bearer {settings.demo_user_token}") == DEMO_USER_ID

def test_second_demo_token_maps_to_different_identity():
    assert authenticate(f"Bearer {settings.second_demo_user_token}") == SECOND_DEMO_USER_ID

def test_missing_or_invalid_token_is_rejected():
    with pytest.raises(HTTPException) as missing:
        authenticate(None)
    assert missing.value.status_code == 401
    with pytest.raises(HTTPException) as invalid:
        authenticate("Bearer definitely-not-valid")
    assert invalid.value.status_code == 401
