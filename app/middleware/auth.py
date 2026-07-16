from fastapi import Request, HTTPException
from fastapi.responses import JSONResponse
from app.config import get_api_keys
import logging

logger = logging.getLogger(__name__)

# Try to import rate limiter
try:
    from app.middleware.rate_limit import RateLimiter
    rate_limiter = RateLimiter()
    RATE_LIMIT_ENABLED = True
    logger.info("✅ Rate limiter enabled")
except Exception as e:
    RATE_LIMIT_ENABLED = False
    logger.warning(f"⚠️ Rate limiter disabled: {e}")

async def verify_api_key(request: Request):
    """Verify API key and check rate limits"""
    
    api_key = request.headers.get("X-API-Key") or request.headers.get("Authorization")
    
    if not api_key:
        raise HTTPException(status_code=401, detail="API key required")
    
    if api_key.startswith("Bearer "):
        api_key = api_key[7:]
    
    # Check API key
    valid_keys = get_api_keys()
    if api_key not in valid_keys:
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    # Check rate limits (only if enabled)
    if RATE_LIMIT_ENABLED:
        try:
            rate_info = await rate_limiter.check_rate_limit(api_key)
            request.state.rate_limit = rate_info
            
            # Add rate limit info to request for middleware
            request.state.rate_limit_headers = {
                "X-RateLimit-Limit": str(rate_info["limit"]),
                "X-RateLimit-Remaining": str(rate_info["remaining"]),
                "X-RateLimit-Reset": str(rate_info["reset"])
            }
            
        except HTTPException:
            raise
        except Exception as e:
            logger.error(f"Rate limit error: {e}")
    
    return api_key