# VidGenius Social - Microservice Architecture

## 🏗️ System Overview

VidGenius Social is a dedicated microservice for automated social media posting with multilingual support, designed to work alongside the main VidGenius platform.

## Architecture Diagram

```
┌─────────────────┐    ┌──────────────────────┐    ┌─────────────────┐
│   VidGenius     │    │  VidGenius Social    │    │  Social Media   │
│   Core API      │    │  Microservice        │    │  Platforms      │
│                 │    │                      │    │                 │
│ • Video SEO     │◄──►│ • Content Generation │◄──►│ • Twitter/X     │
│ • Thumbnails    │    │ • Multi-language     │    │ • Instagram     │
│ • Analytics     │    │ • Hashtag Engine     │    │ • Facebook      │
│ • User Auth     │    │ • Post Scheduler     │    │ • LinkedIn      │
│ • Events        │    │ • OAuth Manager      │    │ • YouTube       │
└─────────────────┘    └──────────────────────┘    └─────────────────┘
         │                       │                         │
         │                       │                         │
         └───────────────────────┼─────────────────────────┘
                                 │
                    ┌──────────────────────┐
                    │   Shared Services    │
                    │                      │
                    │ • Redis Cache        │
                    │ • PostgreSQL DB      │
                    │ • Event Bus (Redis)  │
                    │ • AWS Secrets        │
                    └──────────────────────┘
```

## Core Components

### 1. **API Gateway Layer**
- **Authentication**: JWT token validation from VidGenius Core
- **Rate Limiting**: Protect against API abuse
- **Request Routing**: Route to appropriate service endpoints
- **CORS Handling**: Cross-origin request management

### 2. **Social Media Integration Layer**
- **OAuth Manager**: Handle platform authentication flows
- **Platform Adapters**: Abstract platform-specific APIs
- **Rate Limit Manager**: Respect platform API limits
- **Error Handling**: Graceful failure management

### 3. **Content Generation Engine**
- **AI Content Generator**: Create engaging post content
- **Translation Service**: Multi-language support
- **Hashtag Engine**: Trending hashtag suggestions
- **Template System**: Customizable post formats

### 4. **Scheduling & Queue System**
- **Post Scheduler**: Time-based posting
- **Message Queue**: Async processing with Celery
- **Retry Logic**: Handle failed posts
- **Analytics Tracking**: Post performance metrics

## Technology Stack

### **Backend Framework**
- **FastAPI**: High-performance async API framework
- **Python 3.11**: Latest stable Python version
- **SQLAlchemy**: Database ORM
- **Alembic**: Database migrations

### **Databases**
- **PostgreSQL**: Primary database for social accounts, posts, templates
- **Redis**: Caching, session storage, message queue
- **S3**: Media storage for images/videos

### **External Services**
- **OpenAI GPT-4**: Content generation and translation
- **Celery**: Async task processing
- **AWS Secrets Manager**: API keys and tokens
- **CloudWatch**: Logging and monitoring

### **Social Media APIs**
- **Twitter API v2**: Tweet posting and management
- **Instagram Basic Display API**: Photo and story posting
- **Facebook Graph API**: Page posting
- **LinkedIn API**: Professional content sharing
- **YouTube Data API v3**: Community posts

## Database Schema

### Core Tables

```sql
-- Social Media Accounts
CREATE TABLE social_accounts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    platform VARCHAR(50) NOT NULL,
    platform_user_id VARCHAR(255) NOT NULL,
    username VARCHAR(255) NOT NULL,
    access_token TEXT NOT NULL,
    refresh_token TEXT,
    token_expires_at TIMESTAMP,
    is_active BOOLEAN DEFAULT true,
    created_at TIMESTAMP DEFAULT NOW(),
    updated_at TIMESTAMP DEFAULT NOW()
);

-- Post Templates
CREATE TABLE post_templates (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    name VARCHAR(255) NOT NULL,
    template_text TEXT NOT NULL,
    platforms TEXT[], -- JSON array of platforms
    language VARCHAR(10) DEFAULT 'en',
    is_default BOOLEAN DEFAULT false,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Scheduled Posts
CREATE TABLE scheduled_posts (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL,
    video_id UUID NOT NULL,
    social_account_id UUID REFERENCES social_accounts(id),
    content TEXT NOT NULL,
    hashtags TEXT[],
    media_urls TEXT[],
    scheduled_at TIMESTAMP NOT NULL,
    posted_at TIMESTAMP,
    status VARCHAR(50) DEFAULT 'pending',
    platform_post_id VARCHAR(255),
    error_message TEXT,
    created_at TIMESTAMP DEFAULT NOW()
);

-- Analytics
CREATE TABLE post_analytics (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    scheduled_post_id UUID REFERENCES scheduled_posts(id),
    platform VARCHAR(50) NOT NULL,
    likes INTEGER DEFAULT 0,
    shares INTEGER DEFAULT 0,
    comments INTEGER DEFAULT 0,
    impressions INTEGER DEFAULT 0,
    clicks INTEGER DEFAULT 0,
    engagement_rate FLOAT DEFAULT 0,
    collected_at TIMESTAMP DEFAULT NOW()
);
```

## API Endpoints

### **Authentication & Accounts**
- `POST /auth/verify` - Verify JWT from VidGenius Core
- `GET /accounts` - List connected social media accounts
- `POST /accounts/connect/{platform}` - Initiate OAuth flow
- `POST /accounts/callback/{platform}` - Handle OAuth callback
- `DELETE /accounts/{account_id}` - Disconnect account

### **Content Generation**
- `POST /content/generate` - Generate post content from video data
- `POST /content/translate` - Translate content to multiple languages
- `GET /hashtags/trending/{platform}` - Get trending hashtags
- `POST /hashtags/generate` - Generate relevant hashtags

### **Post Management**
- `POST /posts/schedule` - Schedule a post
- `GET /posts/scheduled` - List scheduled posts
- `PUT /posts/{post_id}` - Update scheduled post
- `DELETE /posts/{post_id}` - Cancel scheduled post
- `POST /posts/publish-now` - Publish immediately

### **Templates**
- `GET /templates` - List post templates
- `POST /templates` - Create new template
- `PUT /templates/{template_id}` - Update template
- `DELETE /templates/{template_id}` - Delete template

### **Analytics**
- `GET /analytics/posts/{post_id}` - Get post performance
- `GET /analytics/overview` - Dashboard metrics
- `GET /analytics/platforms` - Platform comparison

## Event Integration

### **Incoming Events from VidGenius Core**
```json
{
  "event_type": "video.published",
  "user_id": "uuid",
  "video_id": "uuid",
  "video_data": {
    "title": "Amazing Video Title",
    "description": "Video description...",
    "tags": ["tag1", "tag2"],
    "thumbnail_url": "https://...",
    "video_url": "https://...",
    "category": "education",
    "language": "en"
  },
  "timestamp": "2024-01-01T12:00:00Z"
}
```

### **Outgoing Events to VidGenius Core**
```json
{
  "event_type": "social.post.published",
  "user_id": "uuid",
  "video_id": "uuid",
  "post_data": {
    "platform": "twitter",
    "post_id": "platform_post_id",
    "post_url": "https://...",
    "content": "Post content...",
    "hashtags": ["#hashtag1", "#hashtag2"]
  },
  "timestamp": "2024-01-01T12:05:00Z"
}
```

## Security Considerations

### **Authentication**
- JWT token validation for all requests
- OAuth 2.0 for social media platform authentication
- Token refresh automation
- Secure token storage in AWS Secrets Manager

### **Data Protection**
- Encryption at rest for sensitive data
- HTTPS enforcement for all communications
- Input validation and sanitization
- SQL injection protection

### **Rate Limiting**
- Per-user rate limits
- Platform-specific API rate limits
- Graceful degradation on limit exceeded
- Queue-based retry mechanisms

## Deployment Strategy

### **Container Architecture**
```dockerfile
# Multi-stage build for optimization
FROM python:3.11-slim as builder
# ... build dependencies

FROM python:3.11-slim as runtime
# ... runtime setup
```

### **AWS Infrastructure**
- **ECS Fargate**: Containerized service deployment
- **Application Load Balancer**: Traffic distribution
- **RDS PostgreSQL**: Managed database
- **ElastiCache Redis**: Managed cache and message broker
- **CloudWatch**: Monitoring and logging
- **AWS Secrets Manager**: Secure credential storage

### **Environment Configuration**
- **Development**: Local Docker Compose
- **Staging**: Single ECS service
- **Production**: Auto-scaling ECS service with multiple availability zones

## Monitoring & Observability

### **Metrics**
- API response times and error rates
- Social media API rate limit usage
- Post success/failure rates
- Queue depth and processing times
- Database connection pool usage

### **Logging**
- Structured JSON logging
- Request/response logging
- Error tracking with stack traces
- Social media API interaction logs

### **Alerts**
- High error rates
- API rate limit approaching
- Failed post publications
- Database connection issues
- Queue backup

## Scalability Considerations

### **Horizontal Scaling**
- Stateless service design
- Load balancer distribution
- Auto-scaling based on CPU/memory
- Queue-based async processing

### **Performance Optimization**
- Redis caching for frequently accessed data
- Database connection pooling
- Async I/O for external API calls
- Batch processing for analytics

### **Cost Optimization**
- Efficient container resource allocation
- Spot instances for non-critical workloads
- Intelligent caching strategies
- Rate limit optimization

## Future Enhancements

### **Phase 2 Features**
- Advanced analytics and insights
- A/B testing for post content
- Influencer collaboration tools
- Brand mention monitoring

### **Phase 3 Features**
- AI-powered optimal posting times
- Cross-platform campaign management
- Advanced template builder with visual editor
- Integration with additional platforms (TikTok, Pinterest, etc.)

### **Platform Roadmap**
- Mobile app for content creators
- White-label solution for agencies
- Advanced automation workflows
- Enterprise features and compliance