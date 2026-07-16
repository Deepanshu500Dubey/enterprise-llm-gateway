import asyncio
import random
import logging
from typing import Callable, Any, Optional
from functools import wraps

logger = logging.getLogger(__name__)

class RetryConfig:
    """Configuration for retry logic"""
    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        backoff_multiplier: float = 2.0,
        retry_on_status_codes: list = [429, 500, 502, 503, 504],
        jitter: bool = True,
        retry_all_errors: bool = True  # NEW: Retry all errors by default
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.backoff_multiplier = backoff_multiplier
        self.retry_on_status_codes = retry_on_status_codes
        self.jitter = jitter
        self.retry_all_errors = retry_all_errors

class RetryManager:
    """Manages retry logic with exponential backoff"""
    
    def __init__(self, config: Optional[RetryConfig] = None):
        self.config = config or RetryConfig()
    
    async def execute_with_retry(
        self,
        func: Callable,
        *args,
        **kwargs
    ) -> Any:
        """
        Execute a function with exponential backoff retry.
        
        Args:
            func: Async function to execute
            *args: Positional arguments for func
            **kwargs: Keyword arguments for func
            
        Returns:
            Result of func
            
        Raises:
            Exception: If all retries fail
        """
        last_exception = None
        
        for attempt in range(self.config.max_retries):
            try:
                # Attempt the function
                result = await func(*args, **kwargs)
                
                # If we had retries, log success
                if attempt > 0:
                    logger.info(f"✅ Retry succeeded after {attempt} attempts")
                
                return result
                
            except Exception as e:
                last_exception = e
                
                # Check if we should retry
                if not self._should_retry(e):
                    logger.error(f"❌ Non-retryable error: {e}")
                    raise
                
                # Check if this was the last attempt
                if attempt == self.config.max_retries - 1:
                    logger.error(f"❌ All {self.config.max_retries} retries failed")
                    raise
                
                # Calculate backoff delay
                delay = self._calculate_delay(attempt)
                
                logger.warning(
                    f"⚠️ Attempt {attempt + 1}/{self.config.max_retries} failed: {e}. "
                    f"Retrying in {delay:.2f}s..."
                )
                
                await asyncio.sleep(delay)
        
        # Should never reach here
        raise last_exception or Exception("Unknown error in retry logic")
    
    def _should_retry(self, error: Exception) -> bool:
        """Determine if an error is retryable"""
        # If retry_all_errors is True, retry everything except specific exclusions
        if self.config.retry_all_errors:
            # Don't retry on ValueError, TypeError, etc. (these are usually programming errors)
            exclude_types = (ValueError, TypeError, AttributeError, KeyError, IndexError)
            if isinstance(error, exclude_types):
                return False
            return True
        
        # Check if it's an HTTP error with status code
        if hasattr(error, 'status_code'):
            status_code = error.status_code
            return status_code in self.config.retry_on_status_codes
        
        # Check if it's a connection/network error
        error_str = str(error).lower()
        retryable_keywords = [
            'timeout',
            'connection',
            'network',
            'unavailable',
            'rate limit',
            'too many requests',
            'temporary failure',
            'retryable'
        ]
        
        for keyword in retryable_keywords:
            if keyword in error_str:
                return True
        
        # Default: don't retry
        return False
    
    def _calculate_delay(self, attempt: int) -> float:
        """Calculate backoff delay with optional jitter"""
        delay = self.config.base_delay * (self.config.backoff_multiplier ** attempt)
        delay = min(delay, self.config.max_delay)
        
        if self.config.jitter:
            # Add random jitter (±20%)
            jitter_factor = 0.8 + (random.random() * 0.4)
            delay = delay * jitter_factor
        
        return delay

# Global retry manager instance
retry_manager = RetryManager()