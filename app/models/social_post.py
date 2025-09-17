"""
VidGenius Social - Social Post Models
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4
from sqlalchemy import String, DateTime, Text, JSON, ForeignKey, Integer, Boolean, Float
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from enum import Enum

from ..core.database import Base


class PostStatus(str, Enum):
    """Social media post status"""
    DRAFT = "draft"
    SCHEDULED = "scheduled"
    PUBLISHING = "publishing"
    PUBLISHED = "published"
    FAILED = "failed"
    DELETED = "deleted"


class ContentType(str, Enum):
    """Content type for posts"""
    TEXT = "text"
    IMAGE = "image"
    VIDEO = "video"
    CAROUSEL = "carousel"
    STORY = "story"
    REEL = "reel"
    THREAD = "thread"


class SocialPost(Base):
    """Social media post model"""
    __tablename__ = "social_posts"
    
    # Primary fields
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    social_account_id: Mapped[str] = mapped_column(String(36), ForeignKey("social_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Content
    title: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    content_type: Mapped[ContentType] = mapped_column(String(20), default=ContentType.TEXT, nullable=False)
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    
    # Media attachments
    media_urls: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    media_metadata: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    thumbnail_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Hashtags and mentions
    hashtags: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    mentions: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    tags: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    
    # Platform-specific data
    platform_post_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True, index=True)
    platform_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    platform_data: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    
    # Status and control
    status: Mapped[PostStatus] = mapped_column(String(20), default=PostStatus.DRAFT, nullable=False)
    is_published: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_promoted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Scheduling
    scheduled_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True, index=True)
    published_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Engagement metrics
    likes_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    comments_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    shares_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    views_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    engagement_rate: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    
    # Error handling
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    retry_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # VidGenius integration
    vidgenius_content_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True, index=True)
    source_video_url: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    ai_generated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    generation_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # SEO and optimization
    seo_keywords: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    target_audience: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    content_category: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_sync_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="posts")
    social_account: Mapped["SocialAccount"] = relationship("SocialAccount", back_populates="posts")
    
    def __repr__(self):
        return f"<SocialPost(id='{self.id}', platform='{self.social_account.platform if self.social_account else 'Unknown'}', status='{self.status}')>"
    
    @property
    def character_count(self) -> int:
        """Get character count of content"""
        return len(self.content) if self.content else 0
    
    @property
    def hashtag_count(self) -> int:
        """Get number of hashtags"""
        return len(self.hashtags) if self.hashtags else 0
    
    @property
    def is_scheduled(self) -> bool:
        """Check if post is scheduled for future"""
        return self.scheduled_at is not None and self.scheduled_at > datetime.utcnow()
    
    @property
    def engagement_summary(self) -> Dict[str, int]:
        """Get engagement metrics summary"""
        return {
            "likes": self.likes_count,
            "comments": self.comments_count,
            "shares": self.shares_count,
            "views": self.views_count,
            "total": self.likes_count + self.comments_count + self.shares_count
        }
    
    def to_dict(self, include_content: bool = True) -> Dict[str, Any]:
        """Convert post to dictionary"""
        data = {
            "id": self.id,
            "user_id": self.user_id,
            "social_account_id": self.social_account_id,
            "title": self.title,
            "content_type": self.content_type.value,
            "language": self.language,
            "media_urls": self.media_urls or [],
            "media_metadata": self.media_metadata or {},
            "thumbnail_url": self.thumbnail_url,
            "hashtags": self.hashtags or [],
            "mentions": self.mentions or [],
            "tags": self.tags or [],
            "platform_post_id": self.platform_post_id,
            "platform_url": self.platform_url,
            "platform_data": self.platform_data or {},
            "status": self.status.value,
            "is_published": self.is_published,
            "is_promoted": self.is_promoted,
            "scheduled_at": self.scheduled_at.isoformat() if self.scheduled_at else None,
            "published_at": self.published_at.isoformat() if self.published_at else None,
            "likes_count": self.likes_count,
            "comments_count": self.comments_count,
            "shares_count": self.shares_count,
            "views_count": self.views_count,
            "engagement_rate": self.engagement_rate,
            "error_message": self.error_message,
            "retry_count": self.retry_count,
            "vidgenius_content_id": self.vidgenius_content_id,
            "source_video_url": self.source_video_url,
            "ai_generated": self.ai_generated,
            "generation_prompt": self.generation_prompt,
            "seo_keywords": self.seo_keywords or [],
            "target_audience": self.target_audience,
            "content_category": self.content_category,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_sync_at": self.last_sync_at.isoformat() if self.last_sync_at else None,
            "character_count": self.character_count,
            "hashtag_count": self.hashtag_count,
            "is_scheduled": self.is_scheduled,
            "engagement_summary": self.engagement_summary,
        }
        
        if include_content:
            data["content"] = self.content
            
        return data
    
    def update_engagement(self, likes: Optional[int] = None, comments: Optional[int] = None, 
                         shares: Optional[int] = None, views: Optional[int] = None):
        """Update engagement metrics"""
        if likes is not None:
            self.likes_count = likes
        if comments is not None:
            self.comments_count = comments
        if shares is not None:
            self.shares_count = shares
        if views is not None:
            self.views_count = views
        
        # Calculate engagement rate (likes + comments + shares) / views
        if self.views_count > 0:
            total_engagement = self.likes_count + self.comments_count + self.shares_count
            self.engagement_rate = (total_engagement / self.views_count) * 100
        
        self.last_sync_at = datetime.utcnow()
    
    def mark_published(self, platform_post_id: str, platform_url: Optional[str] = None):
        """Mark post as published"""
        self.status = PostStatus.PUBLISHED
        self.is_published = True
        self.published_at = datetime.utcnow()
        self.platform_post_id = platform_post_id
        if platform_url:
            self.platform_url = platform_url
        self.error_message = None
        self.retry_count = 0
    
    def mark_failed(self, error_message: str):
        """Mark post as failed"""
        self.status = PostStatus.FAILED
        self.error_message = error_message
        self.retry_count += 1
    
    def can_retry(self, max_retries: int = 3) -> bool:
        """Check if post can be retried"""
        return self.status == PostStatus.FAILED and self.retry_count < max_retries


class ScheduledPost(Base):
    """Scheduled post model for batch operations"""
    __tablename__ = "scheduled_posts"
    
    # Primary fields
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    social_account_id: Mapped[str] = mapped_column(String(36), ForeignKey("social_accounts.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Scheduling details
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    timezone: Mapped[str] = mapped_column(String(50), default="UTC", nullable=False)
    recurring: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    recurring_pattern: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    
    # Content template
    content_template: Mapped[str] = mapped_column(Text, nullable=False)
    content_variables: Mapped[Optional[Dict[str, Any]]] = mapped_column(JSON, nullable=True)
    
    # Status
    status: Mapped[PostStatus] = mapped_column(String(20), default=PostStatus.SCHEDULED, nullable=False)
    processed_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    social_post_id: Mapped[Optional[str]] = mapped_column(String(36), nullable=True)  # Reference to created post
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user: Mapped["User"] = relationship("User", back_populates="scheduled_posts")
    social_account: Mapped["SocialAccount"] = relationship("SocialAccount", back_populates="scheduled_posts")
    
    def __repr__(self):
        return f"<ScheduledPost(id='{self.id}', scheduled_at='{self.scheduled_at}', status='{self.status}')>"