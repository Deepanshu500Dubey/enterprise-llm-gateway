import asyncio
import redis
import json
from app.config import settings
from app.cache.semantic import SemanticCache

async def test_cache_save():
    print("=" * 60)
    print("🧪 Testing Cache Save")
    print("=" * 60)
    
    # 1. Test Redis connection
    print("\n1️⃣ Testing Redis connection...")
    try:
        r = redis.from_url(settings.redis_url)
        r.ping()
        print("   ✅ Redis connected")
    except Exception as e:
        print(f"   ❌ Redis connection failed: {e}")
        return
    
    # 2. Create cache instance
    print("\n2️⃣ Creating cache instance...")
    cache = SemanticCache()
    print(f"   Cache enabled: {cache.enabled}")
    
    if not cache.enabled:
        print("   ❌ Cache is disabled - check Redis connection")
        return
    
    # 3. Test saving
    print("\n3️⃣ Testing cache save...")
    test_messages = [{"role": "user", "content": "test message"}]
    test_response = {"id": "test123", "content": "test response"}
    
    try:
        await cache.set("test-model", test_messages, test_response)
        print("   ✅ Cache save successful")
    except Exception as e:
        print(f"   ❌ Cache save failed: {e}")
        return
    
    # 4. Check if saved
    print("\n4️⃣ Checking if saved...")
    keys = r.keys("cache:*")
    print(f"   Found {len(keys)} cache keys")
    for key in keys:
        value = r.get(key)
        print(f"   - {key}: {value[:100]}...")
    
    # 5. Test retrieving
    print("\n5️⃣ Testing cache retrieve...")
    try:
        result = await cache.get("test-model", test_messages)
        if result:
            print(f"   ✅ Retrieved: {result}")
        else:
            print("   ❌ Failed to retrieve")
    except Exception as e:
        print(f"   ❌ Retrieve failed: {e}")

if __name__ == "__main__":
    asyncio.run(test_cache_save())
