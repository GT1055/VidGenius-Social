"""
VidGenius Social - OAuth Integration Service
"""
import httpx
import secrets
import hashlib
import base64
from typing import Dict, Optional, Tuple, Any
from urllib.parse import urlencode, parse_qs
from datetime import datetime, timedelta
import structlog

from ..core.config import settings
from ..models.social_account import SocialAccount, PlatformType, AccountStatus

logger = structlog.get_logger(__name__)


class OAuthService:
    """Service for handling OAuth flows with social media platforms"""
    
    def __init__(self):
        self.client = httpx.AsyncClient()
        self.oauth_configs = self._get_oauth_configs()
    
    def _get_oauth_configs(self) -> Dict[str, Dict[str, Any]]:
        """Get OAuth configuration for each platform"""
        return {
            "twitter": {
                "client_id": settings.TWITTER_API_KEY,
                "client_secret": settings.TWITTER_API_SECRET,
                "authorize_url": "https://twitter.com/i/oauth2/authorize",
                "token_url": "https://api.twitter.com/2/oauth2/token",
                "scopes": ["tweet.read", "tweet.write", "users.read", "offline.access"],
                "redirect_uri": f"{settings.VIDGENIUS_CORE_URL}/oauth/twitter/callback",
                "code_challenge_method": "S256"
            },
            "facebook": {
                "client_id": settings.FACEBOOK_APP_ID,
                "client_secret": settings.FACEBOOK_APP_SECRET,
                "authorize_url": "https://www.facebook.com/v18.0/dialog/oauth",
                "token_url": "https://graph.facebook.com/v18.0/oauth/access_token",
                "scopes": ["pages_manage_posts", "pages_read_engagement", "pages_show_list"],
                "redirect_uri": f"{settings.VIDGENIUS_CORE_URL}/oauth/facebook/callback"
            },
            "instagram": {
                "client_id": settings.INSTAGRAM_CLIENT_ID,
                "client_secret": settings.INSTAGRAM_CLIENT_SECRET,
                "authorize_url": "https://api.instagram.com/oauth/authorize",
                "token_url": "https://api.instagram.com/oauth/access_token",
                "scopes": ["user_profile", "user_media"],
                "redirect_uri": f"{settings.VIDGENIUS_CORE_URL}/oauth/instagram/callback"
            },
            "linkedin": {
                "client_id": settings.LINKEDIN_CLIENT_ID,
                "client_secret": settings.LINKEDIN_CLIENT_SECRET,
                "authorize_url": "https://www.linkedin.com/oauth/v2/authorization",
                "token_url": "https://www.linkedin.com/oauth/v2/accessToken",
                "scopes": ["w_member_social", "r_liteprofile", "r_emailaddress"],
                "redirect_uri": f"{settings.VIDGENIUS_CORE_URL}/oauth/linkedin/callback"
            },
            "youtube": {
                "client_id": settings.YOUTUBE_CLIENT_ID,
                "client_secret": settings.YOUTUBE_CLIENT_SECRET,
                "authorize_url": "https://accounts.google.com/o/oauth2/v2/auth",
                "token_url": "https://oauth2.googleapis.com/token",
                "scopes": ["https://www.googleapis.com/auth/youtube.force-ssl"],
                "redirect_uri": f"{settings.VIDGENIUS_CORE_URL}/oauth/youtube/callback"
            }
        }
    
    def _generate_state(self) -> str:
        """Generate a secure state parameter for OAuth"""
        return secrets.token_urlsafe(32)
    
    def _generate_code_challenge(self) -> Tuple[str, str]:
        """Generate PKCE code verifier and challenge for OAuth 2.1"""
        code_verifier = base64.urlsafe_b64encode(secrets.token_bytes(32)).decode('utf-8').rstrip('=')
        code_challenge = base64.urlsafe_b64encode(
            hashlib.sha256(code_verifier.encode('utf-8')).digest()
        ).decode('utf-8').rstrip('=')
        return code_verifier, code_challenge
    
    async def get_authorization_url(self, platform: str, user_id: str) -> Dict[str, str]:
        """Generate OAuth authorization URL for a platform"""
        try:
            if platform not in self.oauth_configs:
                raise ValueError(f"Platform {platform} not supported")
            
            config = self.oauth_configs[platform]
            state = self._generate_state()
            
            # Store state in cache/database for validation
            # In production, you'd store this in Redis or database
            
            params = {
                "client_id": config["client_id"],
                "response_type": "code",
                "redirect_uri": config["redirect_uri"],
                "scope": " ".join(config["scopes"]),
                "state": f"{user_id}:{state}",
            }
            
            # Add PKCE for Twitter (OAuth 2.1)
            code_verifier = None
            if platform == "twitter":
                code_verifier, code_challenge = self._generate_code_challenge()
                params.update({
                    "code_challenge": code_challenge,
                    "code_challenge_method": config["code_challenge_method"]
                })
            
            authorization_url = f"{config['authorize_url']}?{urlencode(params)}"
            
            logger.info(f"Generated OAuth URL for {platform}", user_id=user_id, platform=platform)
            
            return {
                "authorization_url": authorization_url,
                "state": state,
                "code_verifier": code_verifier  # Store this securely for token exchange
            }
            
        except Exception as e:
            logger.error(f"Error generating OAuth URL for {platform}", error=str(e), user_id=user_id)
            raise
    
    async def exchange_code_for_token(self, platform: str, code: str, state: str, 
                                    code_verifier: Optional[str] = None) -> Dict[str, Any]:
        """Exchange authorization code for access token"""
        try:
            if platform not in self.oauth_configs:
                raise ValueError(f"Platform {platform} not supported")
            
            config = self.oauth_configs[platform]
            
            # Validate state parameter
            user_id = self._validate_state(state)
            if not user_id:
                raise ValueError("Invalid state parameter")
            
            # Prepare token request
            data = {
                "client_id": config["client_id"],
                "client_secret": config["client_secret"],
                "code": code,
                "grant_type": "authorization_code",
                "redirect_uri": config["redirect_uri"],
            }
            
            # Add PKCE for Twitter
            if platform == "twitter" and code_verifier:
                data["code_verifier"] = code_verifier
            
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            }
            
            # Exchange code for token
            response = await self.client.post(
                config["token_url"],
                data=data,
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Token exchange failed for {platform}", 
                           status_code=response.status_code, 
                           response=response.text)
                raise Exception(f"Token exchange failed: {response.text}")
            
            token_data = response.json()
            
            # Calculate token expiration
            expires_in = token_data.get("expires_in")
            expires_at = None
            if expires_in:
                expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in))
            
            logger.info(f"Successfully exchanged code for token", platform=platform, user_id=user_id)
            
            return {
                "access_token": token_data.get("access_token"),
                "refresh_token": token_data.get("refresh_token"),
                "expires_at": expires_at,
                "token_type": token_data.get("token_type", "Bearer"),
                "scope": token_data.get("scope", " ".join(config["scopes"])),
                "user_id": user_id,
                "platform": platform
            }
            
        except Exception as e:
            logger.error(f"Error exchanging code for token", platform=platform, error=str(e))
            raise
    
    async def refresh_access_token(self, social_account: SocialAccount) -> Dict[str, Any]:
        """Refresh an expired access token"""
        try:
            platform = social_account.platform.value
            
            if not social_account.refresh_token:
                raise ValueError("No refresh token available")
            
            if platform not in self.oauth_configs:
                raise ValueError(f"Platform {platform} not supported")
            
            config = self.oauth_configs[platform]
            
            data = {
                "client_id": config["client_id"],
                "client_secret": config["client_secret"],
                "refresh_token": social_account.refresh_token,
                "grant_type": "refresh_token",
            }
            
            headers = {
                "Accept": "application/json",
                "Content-Type": "application/x-www-form-urlencoded",
            }
            
            response = await self.client.post(
                config["token_url"],
                data=data,
                headers=headers
            )
            
            if response.status_code != 200:
                logger.error(f"Token refresh failed for {platform}",
                           account_id=social_account.id,
                           status_code=response.status_code,
                           response=response.text)
                raise Exception(f"Token refresh failed: {response.text}")
            
            token_data = response.json()
            
            # Calculate new expiration
            expires_in = token_data.get("expires_in")
            expires_at = None
            if expires_in:
                expires_at = datetime.utcnow() + timedelta(seconds=int(expires_in))
            
            logger.info(f"Successfully refreshed token", platform=platform, account_id=social_account.id)
            
            return {
                "access_token": token_data.get("access_token"),
                "refresh_token": token_data.get("refresh_token", social_account.refresh_token),
                "expires_at": expires_at,
                "token_type": token_data.get("token_type", "Bearer"),
                "scope": token_data.get("scope"),
            }
            
        except Exception as e:
            logger.error(f"Error refreshing token", account_id=social_account.id, error=str(e))
            # Mark account as having token issues
            social_account.record_error(f"Token refresh failed: {str(e)}")
            raise
    
    async def get_user_profile(self, platform: str, access_token: str) -> Dict[str, Any]:
        """Get user profile information from the platform"""
        try:
            headers = {"Authorization": f"Bearer {access_token}"}
            
            if platform == "twitter":
                response = await self.client.get(
                    "https://api.twitter.com/2/users/me?user.fields=id,name,username,profile_image_url,description,public_metrics",
                    headers=headers
                )
                if response.status_code == 200:
                    data = response.json()["data"]
                    return {
                        "platform_user_id": data["id"],
                        "platform_username": data["username"],
                        "display_name": data["name"],
                        "profile_picture": data.get("profile_image_url"),
                        "bio": data.get("description"),
                        "followers_count": data.get("public_metrics", {}).get("followers_count", 0),
                        "following_count": data.get("public_metrics", {}).get("following_count", 0),
                        "posts_count": data.get("public_metrics", {}).get("tweet_count", 0),
                        "profile_url": f"https://twitter.com/{data['username']}"
                    }
            
            elif platform == "facebook":
                response = await self.client.get(
                    "https://graph.facebook.com/v18.0/me?fields=id,name,picture.width(200),link",
                    headers=headers
                )
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "platform_user_id": data["id"],
                        "platform_username": data["name"],
                        "display_name": data["name"],
                        "profile_picture": data.get("picture", {}).get("data", {}).get("url"),
                        "profile_url": data.get("link")
                    }
            
            elif platform == "instagram":
                response = await self.client.get(
                    "https://graph.instagram.com/me?fields=id,username,media_count,followers_count,follows_count",
                    headers=headers
                )
                if response.status_code == 200:
                    data = response.json()
                    return {
                        "platform_user_id": data["id"],
                        "platform_username": data["username"],
                        "display_name": data["username"],
                        "followers_count": data.get("followers_count", 0),
                        "following_count": data.get("follows_count", 0),
                        "posts_count": data.get("media_count", 0),
                        "profile_url": f"https://instagram.com/{data['username']}"
                    }
            
            elif platform == "linkedin":
                response = await self.client.get(
                    "https://api.linkedin.com/v2/people/~:(id,firstName,lastName,profilePicture(displayImage~:playableStreams))",
                    headers=headers
                )
                if response.status_code == 200:
                    data = response.json()
                    first_name = data.get("firstName", {}).get("localized", {}).get("en_US", "")
                    last_name = data.get("lastName", {}).get("localized", {}).get("en_US", "")
                    return {
                        "platform_user_id": data["id"],
                        "platform_username": f"{first_name} {last_name}".strip(),
                        "display_name": f"{first_name} {last_name}".strip(),
                        "profile_picture": self._extract_linkedin_profile_image(data.get("profilePicture")),
                        "profile_url": f"https://linkedin.com/in/{data['id']}"
                    }
            
            elif platform == "youtube":
                response = await self.client.get(
                    "https://www.googleapis.com/youtube/v3/channels?part=snippet,statistics&mine=true",
                    headers=headers
                )
                if response.status_code == 200:
                    data = response.json()
                    if data.get("items"):
                        channel = data["items"][0]
                        snippet = channel["snippet"]
                        stats = channel.get("statistics", {})
                        return {
                            "platform_user_id": channel["id"],
                            "platform_username": snippet["title"],
                            "display_name": snippet["title"],
                            "profile_picture": snippet.get("thumbnails", {}).get("high", {}).get("url"),
                            "bio": snippet.get("description"),
                            "followers_count": int(stats.get("subscriberCount", 0)),
                            "posts_count": int(stats.get("videoCount", 0)),
                            "profile_url": f"https://youtube.com/channel/{channel['id']}"
                        }
            
            raise Exception(f"Failed to get profile for {platform}")
            
        except Exception as e:
            logger.error(f"Error getting user profile", platform=platform, error=str(e))
            raise
    
    def _validate_state(self, state: str) -> Optional[str]:
        """Validate state parameter and extract user ID"""
        try:
            parts = state.split(":", 1)
            if len(parts) == 2:
                user_id, state_token = parts
                # In production, validate state_token against stored value
                return user_id
        except Exception:
            pass
        return None
    
    def _extract_linkedin_profile_image(self, profile_picture_data: Dict) -> Optional[str]:
        """Extract profile image URL from LinkedIn response"""
        try:
            if profile_picture_data and "displayImage~" in profile_picture_data:
                streams = profile_picture_data["displayImage~"].get("elements", [])
                if streams:
                    # Get the largest image
                    largest = max(streams, key=lambda x: x.get("data", {}).get("com.linkedin.digitalmedia.mediaartifact.StillImage", {}).get("displaySize", {}).get("width", 0))
                    return largest.get("identifiers", [{}])[0].get("identifier")
        except Exception:
            pass
        return None
    
    async def revoke_token(self, social_account: SocialAccount) -> bool:
        """Revoke access token for a social account"""
        try:
            platform = social_account.platform.value
            
            if platform == "twitter":
                response = await self.client.post(
                    "https://api.twitter.com/2/oauth2/revoke",
                    data={
                        "token": social_account.access_token,
                        "client_id": self.oauth_configs[platform]["client_id"]
                    },
                    headers={"Content-Type": "application/x-www-form-urlencoded"}
                )
                return response.status_code == 200
            
            # Add revocation for other platforms as needed
            logger.warning(f"Token revocation not implemented for {platform}")
            return True
            
        except Exception as e:
            logger.error(f"Error revoking token", account_id=social_account.id, error=str(e))
            return False
    
    async def __aenter__(self):
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()