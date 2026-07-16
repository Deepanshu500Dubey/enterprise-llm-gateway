Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "🧪 Testing Rate Limiting" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host ""

$url = "http://localhost:8000/v1/chat/completions"
$headers = @{
    "X-API-Key" = "test-key-123"
    "Content-Type" = "application/json"
}
$body = '{"messages": [{"role": "user", "content": "Hello"}], "model": "llama-3.1-8b-instant"}'

for ($i = 1; $i -le 110; $i++) {
    Write-Host -NoNewline "Request $i`: "
    
    try {
        $response = Invoke-WebRequest -Uri $url -Method Post -Headers $headers -Body $body -UseBasicParsing -ErrorAction Stop
        $data = $response.Content | ConvertFrom-Json
        Write-Host "✅ 200 - cache_hit: $($data.cache_hit)" -ForegroundColor Green
    }
    catch {
        if ($_.Exception.Response.StatusCode -eq 429) {
            Write-Host "❌ Rate limited! (429)" -ForegroundColor Red
            # Read error response
            $reader = New-Object System.IO.StreamReader($_.Exception.Response.GetResponseStream())
            $reader.BaseStream.Position = 0
            $reader.DiscardBufferedData()
            $errorBody = $reader.ReadToEnd() | ConvertFrom-Json
            Write-Host "   Limit: $($errorBody.detail.limit) requests/minute"
            Write-Host "   Reset at: $(Get-Date -UnixTimeSeconds $($errorBody.detail.reset))"
            break
        }
        else {
            Write-Host "❌ Error: $($_.Exception.Message)" -ForegroundColor Red
        }
    }
}

Write-Host ""
Write-Host "=========================================" -ForegroundColor Cyan
Write-Host "📊 Rate Limit Keys in Redis" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
docker exec -it redis redis-cli keys "rate_limit:*"

Write-Host ""
Write-Host "📊 Current Rate Limit Count" -ForegroundColor Cyan
Write-Host "=========================================" -ForegroundColor Cyan
docker exec -it redis redis-cli get "rate_limit:test-key-123:29728470"
