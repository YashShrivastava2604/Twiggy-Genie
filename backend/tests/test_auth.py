from uuid import uuid4

import pytest
from fastapi import HTTPException
from pydantic import ValidationError

from app.auth.security import decode_token, issue_token, password_hasher
from app.schemas.auth import Preferences


def test_token_roundtrip():
    user_id = uuid4()
    assert decode_token(issue_token(user_id)) == user_id


def test_invalid_token():
    with pytest.raises(HTTPException) as exc:
        decode_token('invalid')
    assert exc.value.status_code == 401


def test_password():
    hashed = password_hasher.hash('test-password')
    assert password_hasher.verify('test-password', hashed)
    assert not password_hasher.verify('wrong-password', hashed)


def test_preferences_validation():
    with pytest.raises(ValidationError):
        Preferences(city='Pune', allergens=['unknown'])
    assert Preferences(city='Pune', allergens=['egg', 'egg']).allergens == ['egg']
