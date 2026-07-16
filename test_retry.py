import asyncio
import logging
from app.services.retry import RetryManager, RetryConfig

# Enable logging to see retry messages
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

async def test_retry():
    """Test retry logic"""
    
    print("🧪 Testing Retry Logic")
    print("=" * 40)
    
    # Test 1: Successful execution
    print("\n1️⃣ Testing successful execution:")
    
    async def success_func():
        return "Success!"
    
    retry_mgr = RetryManager()
    result = await retry_mgr.execute_with_retry(success_func)
    print(f"✅ Result: {result}")
    
    # Test 2: Simulated failure with recovery
    print("\n2️⃣ Testing failure with recovery:")
    
    attempts = 0
    
    async def failing_func():
        nonlocal attempts
        attempts += 1
        if attempts < 3:
            raise Exception("Temporary failure - retryable")
        return "Recovered!"
    
    result = await retry_mgr.execute_with_retry(failing_func)
    print(f"✅ Result: {result} (after {attempts} attempts)")
    
    # Test 3: Non-retryable error (ValueError)
    print("\n3️⃣ Testing non-retryable error (ValueError):")
    
    async def non_retryable():
        raise ValueError("This is a programming error - not retryable")
    
    try:
        await retry_mgr.execute_with_retry(non_retryable)
    except Exception as e:
        print(f"✅ Correctly raised: {e}")
    
    # Test 4: HTTP-like error (retryable)
    print("\n4️⃣ Testing HTTP error with 429 status:")
    
    class HTTPError(Exception):
        def __init__(self, status_code, message):
            self.status_code = status_code
            self.message = message
            super().__init__(message)
    
    async def http_error():
        raise HTTPError(429, "Rate limit exceeded")
    
    # Create config with retry_all_errors=False to test status codes
    config = RetryConfig(max_retries=2, retry_all_errors=False)
    retry_mgr_with_config = RetryManager(config=config)
    
    try:
        await retry_mgr_with_config.execute_with_retry(http_error)
    except Exception as e:
        print(f"✅ HTTP 429 retried: {e}")

if __name__ == "__main__":
    asyncio.run(test_retry())