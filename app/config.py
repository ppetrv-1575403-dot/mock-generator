from pydantic_settings import BaseSettings
from typing import Optional

class Settings(BaseSettings):
    PROJECT_NAME: str = "MockAPI Lab"
    VERSION: str = "1.0.0"
    API_V1_STR: str = "/api/v1"
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Database
    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/mockapi"
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Subscription limits
    FREE_PROJECTS: int = 1
    FREE_ENDPOINTS: int = 3
    FREE_REQUESTS_PER_DAY: int = 1000
    PRO_PROJECTS: int = 10
    PRO_ENDPOINTS: int = 50
    PRO_REQUESTS_PER_MONTH: int = 50000
    
    # Mock settings
    MAX_DELAY_SECONDS: int = 10
    DEFAULT_DELAY: float = 0.1
    
    class Config:
        env_file = ".env"

settings = Settings()