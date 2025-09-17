"""
VidGenius Social - Content Template Models
"""
from datetime import datetime
from typing import Optional, List, Dict, Any
from uuid import uuid4
from sqlalchemy import String, DateTime, Text, JSON, ForeignKey, Boolean, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func
from enum import Enum

from ..core.database import Base


class TemplateType(str, Enum):
    """Template types"""
    POST = "post"
    STORY = "story"
    CAMPAIGN = "campaign"
    THREAD = "thread"


class TemplateCategory(str, Enum):
    """Template categories"""
    PROMOTIONAL = "promotional"
    EDUCATIONAL = "educational"
    ENTERTAINMENT = "entertainment"
    NEWS = "news"
    PERSONAL = "personal"
    BUSINESS = "business"
    SEASONAL = "seasonal"
    TRENDING = "trending"


class ContentTemplate(Base):
    """Content template for automated posting"""
    __tablename__ = "content_templates"
    
    # Primary fields
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[str] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Template info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    template_type: Mapped[TemplateType] = mapped_column(String(20), nullable=False)
    category: Mapped[TemplateCategory] = mapped_column(String(20), nullable=False)
    
    # Content structure
    content_template: Mapped[str] = mapped_column(Text, nullable=False)  # Template with variables
    variables: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)  # Available variables
    default_values: Mapped[Optional[Dict[str, str]]] = mapped_column(JSON, nullable=True)  # Default variable values
    
    # Multi-language support
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    translations: Mapped[Optional[Dict[str, str]]] = mapped_column(JSON, nullable=True)  # Translation by language
    
    # Platform targeting
    supported_platforms: Mapped[List[str]] = mapped_column(JSON, nullable=False)  # Platforms this template supports
    platform_variations: Mapped[Optional[Dict[str, str]]] = mapped_column(JSON, nullable=True)  # Platform-specific content
    
    # Hashtags and SEO
    suggested_hashtags: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    keywords: Mapped[Optional[List[str]]] = mapped_column(JSON, nullable=True)
    target_audience: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    
    # Settings
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)  # Can be shared with other users
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # AI enhancement
    ai_enhanced: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    ai_prompt: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    last_used_at: Mapped[Optional[datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    user: Mapped["User"] = relationship("User")
    
    def __repr__(self):
        return f"<ContentTemplate(id='{self.id}', name='{self.name}', type='{self.template_type}')>"
    
    def render_content(self, variables: Dict[str, str] = None, platform: str = "general") -> str:
        """Render template with given variables"""
        content = self.content_template
        
        # Use platform-specific variation if available
        if platform in (self.platform_variations or {}):
            content = self.platform_variations[platform]
        
        # Merge default values with provided variables
        all_variables = self.default_values or {}
        if variables:
            all_variables.update(variables)
        
        # Replace variables in content
        for var_name, var_value in all_variables.items():
            placeholder = f"{{{{{var_name}}}}}"
            content = content.replace(placeholder, str(var_value))
        
        return content
    
    def get_hashtags_for_platform(self, platform: str) -> List[str]:
        """Get hashtags suitable for specific platform"""
        hashtags = self.suggested_hashtags or []
        
        # Platform-specific hashtag limits
        limits = {
            "twitter": 2,
            "instagram": 30,
            "facebook": 10,
            "linkedin": 3,
            "youtube": 15
        }
        
        limit = limits.get(platform, len(hashtags))
        return hashtags[:limit]
    
    def increment_usage(self):
        """Increment usage counter"""
        self.usage_count += 1
        self.last_used_at = datetime.utcnow()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert template to dictionary"""
        return {
            "id": self.id,
            "user_id": self.user_id,
            "name": self.name,
            "description": self.description,
            "template_type": self.template_type.value,
            "category": self.category.value,
            "content_template": self.content_template,
            "variables": self.variables or [],
            "default_values": self.default_values or {},
            "language": self.language,
            "translations": self.translations or {},
            "supported_platforms": self.supported_platforms,
            "platform_variations": self.platform_variations or {},
            "suggested_hashtags": self.suggested_hashtags or [],
            "keywords": self.keywords or [],
            "target_audience": self.target_audience,
            "is_active": self.is_active,
            "is_public": self.is_public,
            "usage_count": self.usage_count,
            "ai_enhanced": self.ai_enhanced,
            "ai_prompt": self.ai_prompt,
            "created_at": self.created_at.isoformat() if self.created_at else None,
            "updated_at": self.updated_at.isoformat() if self.updated_at else None,
            "last_used_at": self.last_used_at.isoformat() if self.last_used_at else None,
        }


class HashtagSet(Base):
    """Predefined hashtag sets for different topics"""
    __tablename__ = "hashtag_sets"
    
    # Primary fields
    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=lambda: str(uuid4()))
    user_id: Mapped[Optional[str]] = mapped_column(String(36), ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    
    # Hashtag set info
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category: Mapped[str] = mapped_column(String(100), nullable=False, index=True)
    
    # Hashtags
    hashtags: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    
    # Platform compatibility
    platforms: Mapped[List[str]] = mapped_column(JSON, nullable=False)
    platform_limits: Mapped[Optional[Dict[str, int]]] = mapped_column(JSON, nullable=True)
    
    # Metadata
    language: Mapped[str] = mapped_column(String(10), default="en", nullable=False)
    popularity_score: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)  # 1-100
    trending: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    
    # Settings
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    is_public: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    usage_count: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    
    # Timestamps
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False)
    
    # Relationships
    user: Mapped[Optional["User"]] = relationship("User")
    
    def __repr__(self):
        return f"<HashtagSet(id='{self.id}', name='{self.name}', category='{self.category}')>"
    
    def get_hashtags_for_platform(self, platform: str, limit: Optional[int] = None) -> List[str]:
        """Get hashtags for specific platform with limits"""
        if platform not in self.platforms:
            return []
        
        # Use platform-specific limit or provided limit
        if limit is None and self.platform_limits:
            limit = self.platform_limits.get(platform)
        
        hashtags = self.hashtags
        if limit:
            hashtags = hashtags[:limit]
        
        return hashtags
    
    def increment_usage(self):
        """Increment usage counter"""
        self.usage_count += 1