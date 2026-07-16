import redis
import time
from fastapi import Request, HTTPException
from typing import Dict
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class RateLimiter:
    """Token bucket rate limiter with Redis"""
    
    def __init__(self):
        self.redis_client = redis.from_url(settings.redis_url, decode_responses=True)
        self.default_limit = 100  # requests per minute
        self.default_window = 60  # seconds
    
    async def check_rate_limit(self, api_key: str, limit: int = None, window: int = None):
        """Check if request exceeds rate limit"""
        
        limit = limit or self.default_limit
        window = window or self.default_window
        
        # Create key for this API key
        key = f"rate_limit:{api_key}"
        current_time = int(time.time())
        window_key = f"{key}:{current_time // window}"
        
        try:
            # Increment counter
            count = self.redis_client.incr(window_key)
            
            # Set expiry if first request
            if count == 1:
                self.redis_client.expire(window_key, window)
            
            # Check if over limit
            if count > limit:
                remaining = limit - count
                reset_time = (current_time // window + 1) * window
                
                raise HTTPException(
                    status_code=429,
                    detail={
                        "error": "Rate limit exceeded",
                        "limit": limit,
                        "remaining": 0,
                        "reset": reset_time,
                        "window": window
                    }
                )
            
            # Add headers to response (handled by middleware)
            return {
                "limit": limit,
                "remaining": limit - count,
                "reset": (current_time // window + 1) * window
            }
            
        except redis.RedisError as e:
            logger.error(f"Rate limit error: {e}")
            # Fail open if Redis is down
            return {"limit": limit, "remaining": limit, "reset": 0}