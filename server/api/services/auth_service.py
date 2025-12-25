"""
IMDRS V2.0 Authentication Service

本模块提供身份验证工具，包括：
- 密码哈希和验证
- Token 生成和验证
- 密码重置 token 管理
"""

from passlib.context import CryptContext
import structlog

logger = structlog.get_logger(__name__)

# 使用 bcrypt 的密码哈希上下文
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def hash_password(password: str) -> str:
    """
    使用 bcrypt 哈希密码。

    参数：
        password: 明文密码

    返回：
        哈希后的密码字符串

    示例：
        hashed = await hash_password("MySecurePassword123!")
    """
    return pwd_context.hash(password)


async def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    验证密码与其哈希值是否匹配。

    参数：
        plain_password: 要验证的明文密码
        hashed_password: 存储的密码哈希值

    返回：
        如果密码匹配返回 True，否则返回 False

    示例：
        if await verify_password(user_input, stored_hash):
            # 密码正确
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        logger.error("Password verification failed", error=str(e))
        return False


def check_password_strength(password: str) -> dict:
    """
    检查密码强度并提供反馈。

    参数：
        password: 要检查的密码

    返回：
        包含强度分数和问题的字典

    示例：
        result = check_password_strength("weak")
        # {"score": 1, "issues": ["太短", "没有大写字母", ...]}
    """
    issues = []
    score = 0

    # 长度检查
    if len(password) >= 8:
        score += 1
    else:
        issues.append("密码长度至少需要8个字符")

    if len(password) >= 12:
        score += 1

    # 字符多样性检查
    if any(c.isupper() for c in password):
        score += 1
    else:
        issues.append("添加大写字母")

    if any(c.islower() for c in password):
        score += 1
    else:
        issues.append("添加小写字母")

    if any(c.isdigit() for c in password):
        score += 1
    else:
        issues.append("添加数字")

    if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
        score += 1
    else:
        issues.append("添加特殊字符")

    # 强度分类
    if score <= 2:
        strength = "weak"
    elif score <= 4:
        strength = "moderate"
    else:
        strength = "strong"

    return {
        "score": score,
        "max_score": 6,
        "strength": strength,
        "issues": issues,
        "is_valid": len(issues) == 0 and len(password) >= 8,
    }
