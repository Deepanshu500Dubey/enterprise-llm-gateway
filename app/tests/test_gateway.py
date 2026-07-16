# test_gateway.py
import asyncio
import httpx
import json

async def test_providers():
    """Test all providers through the gateway"""
    
    base_url = "http://localhost:8000"
    headers = {"X-API-Key": "test-key-123", "Content-Type": "application/json"}
    
    test_messages = [
        {"role": "user", "content": "Explain quantum computing in 2 sentences"}
    ]
    
    # Test cases
    tests = [
        {"name": "Groq (Fastest)", "model": "mixtral-8x7b-32768", "min_cost": False},
        {"name": "Ollama (Local)", "model": "llama2", "min_cost": False},
        {"name": "Auto-select (Cheapest)", "min_cost": True},
    ]
    
    async with httpx.AsyncClient() as client:
        for test in tests:
            print(f"\n🚀 Testing: {test['name']}")
            print("-" * 40)
            
            payload = {
                "messages": test_messages,
                "model": test.get("model"),
                "min_cost": test.get("min_cost", False),
                "temperature": 0.7
            }
            
            try:
                response = await client.post(
                    f"{base_url}/v1/chat/completions",
                    headers=headers,
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code == 200:
                    data = response.json()
                    print(f"✅ Provider: {data.get('provider')}")
                    print(f"📊 Model: {data.get('model')}")
                    print(f"💲 Cost: ${data.get('cost', 0):.6f}")
                    print(f"📝 Response: {data['choices'][0]['message']['content'][:100]}...")
                else:
                    print(f"❌ Error: {response.status_code} - {response.text}")
            except Exception as e:
                print(f"❌ Failed: {str(e)}")

if __name__ == "__main__":
    asyncio.run(test_providers())