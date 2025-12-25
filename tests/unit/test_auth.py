"""
IMDRS V2.0 认证测试

认证功能的单元测试，包括:
- JWT token 生成和验证
- 密码哈希
- 用户认证
"""

import pytest
from datetime import datetime, timedelta


class TestJWTTokens:
    """测试 JWT token 操作。"""

    def test_create_access_token(self):
        """测试访问 token 的创建。"""
        from server.api.middleware.auth import create_access_token

        token = create_access_token({"sub": "test@example.com"})

        assert token is not None
        assert isinstance(token, str)
        assert len(token) > 0

    def test_create_access_token_with_expiration(self):
        """测试带自定义过期时间的访问 token。"""
        from server.api.middleware.auth import create_access_token

        expires_delta = timedelta(hours=2)
        token = create_access_token({"sub": "test@example.com"}, expires_delta=expires_delta)

        assert token is not None

    def test_verify_valid_token(self):
        """测试有效 token 的验证。"""
        from server.api.middleware.auth import create_access_token, verify_token

        token = create_access_token({"sub": "test@example.com"})
        payload = verify_token(token)

        assert payload is not None
        assert payload.get("sub") == "test@example.com"

    def test_verify_invalid_token(self):
        """测试无效 token 的验证。"""
        from server.api.middleware.auth import verify_token

        payload = verify_token("invalid-token")

        assert payload is None


class TestPasswordHashing:
    """测试密码哈希操作。"""

    def test_hash_password(self):
        """测试密码哈希。"""
        from server.api.services.auth_service import hash_password

        password = "TestPassword123!"
        hashed = hash_password(password)

        assert hashed != password
        assert len(hashed) > 0

    def test_verify_password(self):
        """测试密码验证。"""
        from server.api.services.auth_service import hash_password, verify_password

        password = "TestPassword123!"
        hashed = hash_password(password)

        assert verify_password(password, hashed) is True
        assert verify_password("WrongPassword", hashed) is False

    def test_hash_uniqueness(self):
        """测试相同密码产生不同的哈希值。"""
        from server.api.services.auth_service import hash_password

        password = "TestPassword123!"
        hash1 = hash_password(password)
        hash2 = hash_password(password)

        # 由于 salt 的存在，哈希值应该不同
        assert hash1 != hash2
