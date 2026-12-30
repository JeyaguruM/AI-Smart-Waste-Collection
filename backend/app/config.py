import logging
import os
import secrets
from pydantic import BaseModel

logger = logging.getLogger("uvicorn.error")

def load_secret_key() -> str:
    key = os.getenv("SECRET_KEY", "").strip()
    if key:
        return key
    # Never fall back to a fixed key: anyone who can read the code could forge logins with it
    logger.warning(
        "SECRET_KEY is not set. Using a random key, so users must log in again after each restart. "
        "Set SECRET_KEY to keep sessions, and always when running several workers."
    )
    return secrets.token_urlsafe(48)

# We can keep a simple configuration class without pydantic-settings if we don't want to install extra packages.
class Settings:
    PROJECT_NAME: str = "AI Smart Waste Collection Platform"
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./smart_waste.db")
    
    # Security
    SECRET_KEY: str = load_secret_key()
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours for demo purposes
    
    # Driver Accountability Policy Settings (Configurable by admin)
    WARNING_THRESHOLD: int = 3
    PENALTY_DURATION_HOURS: int = 1

settings = Settings()
