"""
IMDRS V2.0 Configuration Module

This module provides centralized configuration management for the IMDRS backend.
All settings are loaded from environment variables with sensible defaults for
development environments.

Usage:
    from server.config import settings

    # Access configuration values
    database_url = settings.DATABASE_URL
    debug_mode = settings.DEBUG
"""

from server.config.settings import Settings, get_settings

# Create a singleton settings instance for application-wide use
settings = get_settings()

__all__ = ["Settings", "settings", "get_settings"]
