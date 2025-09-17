"""
VidGenius Social - Configuration Management
"""
import os
from typing import List, Optional
from pydantic import BaseSettings, validator
from decouple import config


class Settings(BaseSettings):
    """Application settings"""
    
    # Basic App Configuration
    APP_NAME: str = "VidGenius Social"
    VERSION: str = "1.0.0"
    DEBUG: bool = config("DEBUG", default=False, cast=bool)
    PORT: int = config("PORT", default=8001, cast=int)
    
    # Database Configuration
    DATABASE_URL: str = config(
        "DATABASE_URL", 
        default="postgresql://vidgenius:VidGenius2024!@vidgenius-db.crumc6264if2.ap-south-1.rds.amazonaws.com:5432/vidgenius_social"
    )
    
    # Redis Configuration
    REDIS_URL: str = config(
        "REDIS_URL",
        default="redis://vidgenius-cache.hvudng.ng.0001.aps1.cache.amazonaws.com:6379/1"
    )
    
    # Security
    SECRET_KEY: str = config("SECRET_KEY", default="your-secret-key-here-change-in-production")
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # CORS
    ALLOWED_ORIGINS: List[str] = [
        "http://localhost:3000",
        "https://localhost:3000", 
        "https://vidgenius.ai",
        "https://www.vidgenius.ai",
        "https://app.vidgenius.ai"
    ]
    
    # VidGenius Core Service
    VIDGENIUS_CORE_URL: str = config(
        "VIDGENIUS_CORE_URL",
        default="https://vidgenius.ai"
    )
    
    # OpenAI Configuration
    OPENAI_API_KEY: str = config("OPENAI_API_KEY", default="")
    OPENAI_MODEL: str = "gpt-4"
    OPENAI_MAX_TOKENS: int = 1000
    
    # Social Media API Keys (from AWS Secrets Manager)
    TWITTER_API_KEY: str = config("TWITTER_API_KEY", default="")
    TWITTER_API_SECRET: str = config("TWITTER_API_SECRET", default="")
    TWITTER_BEARER_TOKEN: str = config("TWITTER_BEARER_TOKEN", default="")
    
    FACEBOOK_APP_ID: str = config("FACEBOOK_APP_ID", default="")
    FACEBOOK_APP_SECRET: str = config("FACEBOOK_APP_SECRET", default="")
    
    INSTAGRAM_CLIENT_ID: str = config("INSTAGRAM_CLIENT_ID", default="")
    INSTAGRAM_CLIENT_SECRET: str = config("INSTAGRAM_CLIENT_SECRET", default="")
    
    LINKEDIN_CLIENT_ID: str = config("LINKEDIN_CLIENT_ID", default="")
    LINKEDIN_CLIENT_SECRET: str = config("LINKEDIN_CLIENT_SECRET", default="")
    
    YOUTUBE_CLIENT_ID: str = config("YOUTUBE_CLIENT_ID", default="")
    YOUTUBE_CLIENT_SECRET: str = config("YOUTUBE_CLIENT_SECRET", default="")
    
    # AWS Configuration
    AWS_REGION: str = config("AWS_REGION", default="ap-south-1")
    AWS_ACCESS_KEY_ID: str = config("AWS_ACCESS_KEY_ID", default="")
    AWS_SECRET_ACCESS_KEY: str = config("AWS_SECRET_ACCESS_KEY", default="")
    
    # S3 Configuration
    S3_BUCKET: str = config("S3_BUCKET", default="vidgenius-social-media")
    S3_REGION: str = config("S3_REGION", default="ap-south-1")
    
    # Celery Configuration
    CELERY_BROKER_URL: str = config(
        "CELERY_BROKER_URL",
        default="redis://vidgenius-cache.hvudng.ng.0001.aps1.cache.amazonaws.com:6379/2"
    )
    CELERY_RESULT_BACKEND: str = config(
        "CELERY_RESULT_BACKEND", 
        default="redis://vidgenius-cache.hvudng.ng.0001.aps1.cache.amazonaws.com:6379/3"
    )
    
    # Rate Limiting Configuration
    RATE_LIMIT_PER_MINUTE: int = config("RATE_LIMIT_PER_MINUTE", default=100, cast=int)
    
    # Content Generation Settings
    MAX_HASHTAGS: int = 30
    MAX_POST_LENGTH: int = 2200  # Instagram limit
    SUPPORTED_LANGUAGES: List[str] = [
        "en", "es", "fr", "de", "it", "pt", "ru", "ja", "ko", "zh", "ar", "hi"
    ]
    
    # Platform-specific settings
    TWITTER_MAX_LENGTH: int = 280
    INSTAGRAM_MAX_LENGTH: int = 2200
    FACEBOOK_MAX_LENGTH: int = 63206
    LINKEDIN_MAX_LENGTH: int = 3000
    
    # Scheduling settings
    MAX_SCHEDULED_POSTS_PER_USER: int = 100
    MAX_POSTS_PER_DAY: int = 10
    
    @validator("ALLOWED_ORIGINS", pre=True)
    def assemble_cors_origins(cls, v):
        if isinstance(v, str):
            return [i.strip() for i in v.split(",")]
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = True


# Create settings instance
settings = Settings()


# Platform configuration mapping
PLATFORM_CONFIGS = {
    "twitter": {
        "max_length": settings.TWITTER_MAX_LENGTH,
        "supports_images": True,
        "supports_videos": True,
        "max_images": 4,
        "oauth_scope": ["tweet.read", "tweet.write", "users.read"],
    },
    "instagram": {
        "max_length": settings.INSTAGRAM_MAX_LENGTH,
        "supports_images": True,
        "supports_videos": True,
        "max_images": 10,
        "oauth_scope": ["user_profile", "user_media"],
    },
    "facebook": {
        "max_length": settings.FACEBOOK_MAX_LENGTH,
        "supports_images": True,
        "supports_videos": True,
        "max_images": 10,
        "oauth_scope": ["pages_manage_posts", "pages_read_engagement"],
    },
    "linkedin": {
        "max_length": settings.LINKEDIN_MAX_LENGTH,
        "supports_images": True,
        "supports_videos": True,
        "max_images": 9,
        "oauth_scope": ["w_member_social", "r_liteprofile"],
    },
    "youtube": {
        "max_length": 5000,  # Community post limit
        "supports_images": True,
        "supports_videos": False,  # Community posts don't support video uploads
        "max_images": 1,
        "oauth_scope": ["youtube.force-ssl"],
    }
}