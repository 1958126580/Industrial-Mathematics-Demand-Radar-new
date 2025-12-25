"""
IMDRS V2.0 Authentication Tests

Unit tests for authentication functionality including:
- JWT token generation and validation
- Password hashing
- User authentication
"""

import pytest
from datetime import datetime, timedelta


class TestJWTTokens:
    """Test JWT token operations."""

    def test_create_access_token(self):
        """Test access token creation."""
        from server.api.middleware.auth import create_access_token

        token = create_access_token({"sub": "test@example.com"})

        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_access_token_with_expiration(self):
        """Test access token with custom expiration."""
        from server.api.middleware.auth import create_access_token

        expires_delta = timedelta(hours=2)
        token = create_access_token({"sub": "test@example.com"}, expires_delta=expires_delta)

        assert token is not None

    def test_verify_valid_token(self):
        """Test verification of valid token."""
        from server.api.middleware.auth import create_access_token, verify_token

        token = create_access_token({"sub": "test@example.com"})
        payload = verify_token(token)

        assert payload is not None
        assert payload.get("sub") == "test@example.com"

    def test_verify_invalid_token(self):
        """Test verification of invalid token."""
        from server.api.middleware.auth import verify_token

        payload = verify_token("invalid-token")

        assert payload is None


class TestPasswordHashing:
    """Test password hashing operations."""

    def test_hash_password(self):
        """Test password hashing."""
        from server.api.services.auth_service import hash_password

        password = "TestPassword123!"
        hashed = hash_password(password)

        assert hashed != password
        assert len(hashed) > 0

    def test_verify_password(self):
        """Test password verification."""
        from server.api.services.auth_service import hash_password, verify_password

        password = "TestPassword123!"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True
        assert verify_password("WrongPassword", hashed) is False

    def test_hash_uniqueness(self):
        """Test that same password produces different hashes."""
        from server.api.services.auth_service import hash_password

        password = "TestPassword123!"
        hash1 = hash_password(password)
        hash2 = hash_password(password)

        # Hashes should be different due to salt
        assert hash1 != hash2
