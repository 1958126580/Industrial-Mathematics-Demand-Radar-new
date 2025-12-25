"""
IMDRS V2.0 Authentication Service

This module provides authentication utilities including:
- Password hashing and verification
- Token generation and validation
- Password reset token management
"""

from passlib.context import CryptContext
import structlog

logger = structlog.get_logger(__name__)

# Password hashing context using bcrypt
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


async def hash_password(password: str) -> str:
    """
    Hash a password using bcrypt.

    Args:
        password: Plain text password

    Returns:
        Hashed password string

    Example:
        hashed = await hash_password("MySecurePassword123!")
    """
    return pwd_context.hash(password)


async def verify_password(plain_password: str, hashed_password: str) -> bool:
    """
    Verify a password against its hash.

    Args:
        plain_password: Plain text password to verify
        hashed_password: Stored password hash

    Returns:
        True if password matches, False otherwise

    Example:
        if await verify_password(user_input, stored_hash):
            # Password is correct
    """
    try:
        return pwd_context.verify(plain_password, hashed_password)
    except Exception as e:
        logger.error("Password verification failed", error=str(e))
        return False


def check_password_strength(password: str) -> dict:
    """
    Check password strength and provide feedback.

    Args:
        password: Password to check

    Returns:
        Dict with strength score and issues

    Example:
        result = check_password_strength("weak")
        # {"score": 1, "issues": ["Too short", "No uppercase", ...]}
    """
    issues = []
    score = 0

    # Length check
    if len(password) >= 8:
        score += 1
    else:
        issues.append("Password must be at least 8 characters")

    if len(password) >= 12:
        score += 1

    # Character variety checks
    if any(c.isupper() for c in password):
        score += 1
    else:
        issues.append("Add uppercase letters")

    if any(c.islower() for c in password):
        score += 1
    else:
        issues.append("Add lowercase letters")

    if any(c.isdigit() for c in password):
        score += 1
    else:
        issues.append("Add numbers")

    if any(c in "!@#$%^&*()_+-=[]{}|;:,.<>?" for c in password):
        score += 1
    else:
        issues.append("Add special characters")

    # Strength classification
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
