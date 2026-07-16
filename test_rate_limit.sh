#!/bin/bash

echo "========================================="
echo "🧪 Testing Rate Limiting"
echo "========================================="

# Make 110 requests quickly
for i in {1..110}; do
  echo -n "Request $i: "
  
  response=$(curl -s -X POST http://localhost:8000/v1/chat/completions \
    -H "X-API-Key: test-key-123" \
    -H "Content-Type: application/json" \
    -d '{"messages": [{"role": "user", "content": "Hello"}], "model": "llama-3.1-8b-instant"}' \
    -w "\n%{http_code}")
  
  # Extract status code (last line)
  status=$(echo "$response" | tail -n1)
  body=$(echo "$response" | head -n -1)
  
  if [ "$status" -eq 429 ]; then
    echo "❌ Rate limited! (429)"
    echo "   Response: $body" | jq -r '.detail.error // .'
    break
  else
    # Check cache status
    cache_hit=$(echo "$body" | jq -r '.cache_hit // "unknown"')
    echo "✅ $status - cache_hit: $cache_hit"
  fi
done

echo ""
echo "========================================="
echo "📊 Check Redis Rate Limit Keys"
echo "========================================="
docker exec -it redis redis-cli keys "rate_limit:*"
