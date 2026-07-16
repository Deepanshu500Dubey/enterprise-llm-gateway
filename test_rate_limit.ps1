Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "🧪 Testing Rate Limiting" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan

for ($i=1; $i -le 110; $i++) {
    Write-Host -NoNewline "Request $i`: "
    
    $response = Invoke-WebRequest -Uri "http://localhost:8000/v1/chat/completions" `
        -Method Post `
        -Headers @{"X-API-Key" = "test-key-123"; "Content-Type" = "application/json"} `
        -Body '{"messages": [{"role": "user", "content": "Hello"}], "model": "llama-3.1-8b-instant"}' `
        -ErrorAction SilentlyContinue
    
    if ($response.StatusCode -eq 429) {
        Write-Host "❌ Rate limited! (429)" -ForegroundColor Red
        break
    } else {
        $data = $response.Content | ConvertFrom-Json
        Write-Host "✅ 200 - cache_hit: $($data.cache_hit)" -ForegroundColor Green
    }
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "📊 Check Redis Rate Limit Keys" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
docker exec -it redis redis-cli keys "rate_limit:*"
