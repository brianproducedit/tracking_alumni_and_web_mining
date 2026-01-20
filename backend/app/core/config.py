from pydantic_settings import BaseSettings
from typing import Optional
import os

class Settings(BaseSettings):
    # API Configuration
    PROJECT_NAME: str = "Alumni Tracking System"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Database Configuration
    # Default to PostgreSQL, fallback to SQLite for development
    DATABASE_URL: str = os.getenv(
        "DATABASE_URL", 
        "postgresql://postgres:password@localhost:5432/alumni_tracking"
    )
    
    # For testing, you can set DATABASE_URL to SQLite
    # DATABASE_URL: str = "sqlite:///./alumni_tracking.db"
    
    # Security
    SECRET_KEY: str = "your-secret-key-here-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Debug / Instrumentation Toggles
    DEBUG_REQUEST_LOGS: bool = True  # Print per-request logs
    DEBUG_STARTUP_ROUTE_DUMP: bool = True  # Dump routes at startup
    
    # Redis Configuration
    REDIS_URL: str = "redis://localhost:6379"
    
    # Email Configuration
    MAIL_USERNAME: Optional[str] = None
    MAIL_PASSWORD: Optional[str] = None
    MAIL_FROM: Optional[str] = None
    MAIL_PORT: int = 587
    MAIL_SERVER: Optional[str] = None
    MAIL_TLS: bool = True
    MAIL_SSL: bool = False
    
    # Web Mining Configuration
    SCRAPING_DELAY: int = 2  # Delay between requests in seconds
    MAX_CONCURRENT_REQUESTS: int = 5
    
    # Fleet Management
    MQTT_BROKER_HOST: str = "localhost"
    MQTT_BROKER_PORT: int = 1883
    
    class Config:
        env_file = ".env"

settings = Settings()