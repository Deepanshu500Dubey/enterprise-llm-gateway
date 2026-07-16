from app.config import settings, get_api_keys

print("Settings loaded:")
print(f"  GROQ_API_KEY: {settings.groq_api_key[:10]}..." if settings.groq_api_key else "  GROQ_API_KEY: NOT SET")
print(f"  GATEWAY_API_KEYS: {settings.gateway_api_keys}")
print(f"  PARSED KEYS: {get_api_keys()}")
print(f"  DEFAULT_MODEL: {settings.default_model}")