"""
VidGenius Social - Social Account Models
"""
from datetime import datetime
from typing import Optional, Dict, Any
from uuid import uuid4
from sqlalchemy import String, DateTime, Boolean, Text, JSON, ForeignKey, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from enum import Enum

from ..core.database import Base


class PlatformType(str, Enum):
    """Supported social media platforms"""
    TWITTER = "twitter"
    FACEBOOK = "facebook"
    INSTAGRAM = "instagram"
    LINKEDIN = "linkedin"
    YOUTUBE = "youtube"
    TIKTOK = "tiktok"
    PINTEREST = "pinterest"


class AccountStatus(str, Enum):
    """Social account status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    EXPIRED = "expired"
    SUSPENDED = "suspended"
    ERROR = "error"


class SocialAccount(Base):
    """Social media account model"""
    __tablename__ = "social_accounts"
    
    # Primary fields
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Platform information
    platform: Mapped[PlatformType] = mapped_column(String(20), nullable=False, index=True)
    platform_user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    platform_username: Mapped[str] = mapped_column(String(255), nullable=False)
    
    # Profile information
    display_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    profile_picture: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    profile_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    bio: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Account metrics
    followers_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=0)
    following_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=0)
    posts_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True, default=0)
    
    # OAuth and authentication
    access_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    refresh_token: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    token_expires_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    scope: Mapped[Optional[str]] = mapped_column(Text, nullable=True)  # OAuth scopes granted
    
    # Platform-specific settings and data
    platform_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    posting_settings: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    
    # Status and control
    status: Mapped[AccountStatus] = mapped_column(String(20), default=AccountStatus.ACTIVE, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    auto_post_enabled: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    
    # Error tracking
    last_error: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    error_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    last_post_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="social_accounts")
    posts: Mapped[list["SocialPost"]] = relationship("SocialPost", back_populates="social_account", cascade="all, delete-orphan")
    scheduled_posts: Mapped[list["ScheduledPost"]] = relationship("ScheduledPost", back_populates="social_account", cascade="all, delete-orphan")
    
    # Unique constraint on user_id + platform + platform_user_id
    __table_args__ = (
        {'sqlite_autoincrement': True}
    )
    
    def __repr__(self):
        return f"<SocialAccount(id='{self.id}', platform='{self.platform}', username='{self.platform_username}')>"
    
    @property
    def is_token_valid(self) -> bool:
        """Check if the access token is still valid"""
        if not self.access_token:
            return False
        if not self.token_expires_at:
            return True  # Token doesn't expire
        return datetime.utcnow() < self.token_expires_at
    
    @property
    def platform_config(self) -> Dict[str, Any]:
        """Get platform-specific configuration"""
        from ..core.config import PLATFORM_CONFIGS
        return PLATFORM_CONFIGS.get(self.platform.value, {})
    
    def to_dict(self, include_tokens: bool = False) -> Dict[str, Any]:
        """Convert social account to dictionary"""
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "platform": self.platform.value,
            "platform_user_id": self.platform_user_id,
            "platform_username": self.platform_username,
            "display_name": self.display_name,
            "profile_picture": self.profile_picture,
            "profile_url": self.profile_url,
            "bio": self.bio,
            "followers_count": self.followers_count,
            "following_count": self.following_count,
            "posts_count": self.posts_count,
            "scope": self.scope,
            "platform_data": self.platform_data or {},
            "posting_settings": self.posting_settings or {},
            "status": self.status.value,
            "is_active": self.is_active,
            "auto_post_enabled": self.auto_post_enabled,
            "last_error": self.last_error,
            "error_count": self.error_count,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_sync_at": self.last_sync_at.isoformat() if self.last_sync_at else None,
            "last_post_at": self.last_post_at.isoformat() if self.last_post_at else None,
            "is_token_valid": self.is_token_valid,
            "platform_config": self.platform_config,
        }
        
        if include_tokens:
            data.update({
                "access_token": self.access_token,
                "refresh_token": self.refresh_token,
                "token_expires_at": self.token_expires_at.isoformat() if self.token_expires_at else None,
            })
            
        return data
    
    def update_metrics(self, followers: Optional[int] = None, following: Optional[int] = None, posts: Optional[int] = None):
        """Update account metrics"""
        if followers is not None:
            self.followers_count = followers
        if following is not None:
            self.following_count = following
        if posts is not None:
            self.posts_count = posts
        self.last_sync_at = datetime.utcnow()
    
    def record_error(self, error_message: str):
        """Record an error for this account"""
        self.last_error = error_message
        self.error_count += 1
        if self.error_count >= 5:  # Too many errors
            self.status = AccountStatus.ERROR
            self.is_active = False
    
    def clear_error(self):
        """Clear error status"""
        self.last_error = None
        self.error_count = 0
        if self.status == AccountStatus.ERROR:
            self.status = AccountStatus.ACTIVE
            self.is_active = True