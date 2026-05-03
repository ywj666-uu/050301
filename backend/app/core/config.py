from pydantic_settings import BaseSettings
from typing import List


class Settings(BaseSettings):
    PROJECT_NAME: str = "校园二手书智能流转平台"
    API_V1_STR: str = "/api/v1"
    
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7
    
    DATABASE_URL: str = "sqlite:///./campus_book.db"
    
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:8080",
        "http://localhost:3000",
    ]
    
    OCR_API_KEY: str = "your-ocr-api-key"
    OCR_API_SECRET: str = "your-ocr-api-secret"
    
    WECHAT_APP_ID: str = "your-wechat-app-id"
    WECHAT_APP_SECRET: str = "your-wechat-app-secret"
    
    LOCKER_API_BASE_URL: str = "http://localhost:8001"
    
    class Config:
        case_sensitive = True
        env_file = ".env"


settings = Settings()
