import os
from pydantic import BaseModel

# We can keep a simple configuration class without pydantic-settings if we don't want to install extra packages.
class Settings:
    PROJECT_NAME: str = "AI Smart Waste Collection Platform"
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./smart_waste.db")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "smart_waste_super_secret_key_for_hackathon_2026")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24  # 24 hours for demo purposes
    
    # Driver Accountability Policy Settings (Configurable by admin)
    WARNING_THRESHOLD: int = 3
    PENALTY_DURATION_HOURS: int = 1

settings = Settings()
