# 🏢 Enterprise LLM Gateway

**A production-grade API gateway for Large Language Models — multi-provider routing, semantic caching, rate limiting, and exponential-backoff retry, containerized with Docker.**

---

![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104-009688?style=flat-square&logo=fastapi&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-7.0-DC382D?style=flat-square&logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?style=flat-square&logo=docker&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-API-F55036?style=flat-square&logo=groq&logoColor=white)

---

## Overview

Enterprise LLM Gateway is a FastAPI-based middleware service that abstracts and standardizes access to multiple LLM providers behind a single, OpenAI-compatible HTTP endpoint. It adds production-essential capabilities — semantic caching with Redis, API-key-based authentication, per-key rate limiting, and retry with exponential backoff — that individual provider SDKs don't provide.

**The problem it solves:** Production AI applications need more than raw LLM API access. They need caching to reduce costs, rate limiting to control spend, automatic failover when a provider goes down, and consistent request/response schemas regardless of the underlying model. This gateway provides all of that in a single deployable service.

**Who it is for:** Backend engineers building AI-powered products, platform teams managing LLM access across multiple services, and ML engineers who need cost control and resilience in their inference pipeline.

---

## Why This Project?

Every production LLM deployment eventually faces the same problems:

- **Cost** — Identical prompts hit the API repeatedly, each time paying for generation
- **Reliability** — A single provider outage takes down the entire product
- **Control** — No central place to enforce rate limits, audit usage, or rotate API keys
- **Consistency** — Each provider has a different SDK and response schema

This gateway solves all four at the infrastructure layer, so application code only speaks to a single local endpoint.

---

## Features

- 🌐 **Multi-Provider Routing** — Groq (cloud) and Ollama (local) providers, with automatic fallback when one fails
- 🧠 **Semantic Caching** — Redis-backed cache using sentence-transformer embeddings; similar (not just identical) queries return cached results (cosine similarity threshold: 0.85)
- 🔑 **API Key Authentication** — `X-API-Key` header validation; configurable key list via environment variable
- ⏱️ **Rate Limiting** — Per-key request counting with configurable limits; rate limit headers returned in every response
- 🔄 **Retry with Exponential Backoff** — Automatic retry with jitter on transient failures; configurable max attempts
- 💰 **Cost Tracking** — Per-request cost calculated from token usage
- 📋 **OpenAI-Compatible Schema** — `POST /v1/chat/completions` endpoint compatible with existing OpenAI client code
- 🐳 **Docker Compose** — Redis + FastAPI gateway + optional Ollama, all in one `docker-compose up`
- 📄 **Auto-generated API docs** — Swagger UI at `/docs`, ReDoc at `/redoc`

---

## Tech Stack

| Layer | Technology |
|---|---|
| API Framework | FastAPI 0.104, Uvicorn |
| Semantic Cache | Redis 7, sentence-transformers (all-MiniLM-L6-v2) |
| LLM Providers | Groq API, Ollama (local) |
| Auth / Security | API key middleware, passlib, python-jose |
| Retry Logic | Custom exponential backoff with jitter |
| Containerization | Docker, Docker Compose |
| Data Validation | Pydantic v2 |

---

## Architecture

```
Client (curl / SDK / app)
         │
         │  POST /v1/chat/completions
         │  X-API-Key: your-key
         ▼
┌─────────────────────────────┐
│        FastAPI Gateway       │
│                              │
│  ┌──────────────────────┐   │
│  │  Auth Middleware      │   │
│  │  (API key check)      │   │
│  └──────────┬───────────┘   │
│             │                │
│  ┌──────────▼───────────┐   │
│  │  Rate Limit Middleware│   │
│  └──────────┬───────────┘   │
│             │                │
│  ┌──────────▼───────────┐   │
│  │     LLMRouter         │   │
│  │  1. Check SemanticCache│  │
│  │  2. Select provider    │  │
│  │  3. Retry w/ backoff   │  │
│  │  4. Cache response     │  │
│  └──────────┬───────────┘   │
└─────────────┼───────────────┘
              │
    ┌─────────┴──────────┐
    │                    │
    ▼                    ▼
 Groq API            Ollama
 (cloud)           (localhost)
    │                    │
    └─────────┬──────────┘
              │
    ┌─────────▼──────────┐
    │     Redis Cache     │
    │  (embeddings + TTL) │
    └────────────────────┘
```

---

## Project Structure

```
enterprise-llm-gateway/
├── app/
│   ├── main.py              # FastAPI app, CORS, router registration
│   ├── config.py            # Pydantic settings (env-driven)
│   ├── api/v1/
│   │   ├── chat.py          # POST /v1/chat/completions endpoint
│   │   └── health.py        # GET /v1/health endpoint
│   ├── services/
│   │   ├── router.py        # LLMRouter: caching + provider selection + fallback
│   │   └── retry.py         # Exponential backoff retry manager
│   ├── cache/
│   │   └── semantic.py      # Redis-backed semantic cache (embeddings)
│   ├── providers/
│   │   ├── base.py          # BaseProvider interface
│   │   ├── groq.py          # Groq provider implementation
│   │   └── ollama.py        # Ollama provider implementation
│   ├── middleware/
│   │   ├── auth.py          # API key verification dependency
│   │   └── headers.py       # Rate limit header middleware
│   └── models/
│       ├── request.py       # ChatRequest Pydantic model
│       └── response.py      # ChatResponse Pydantic model
├── streamlit/               # Optional monitoring UI
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── .env
```

---

## How It Works

1. **Request arrives** with an `X-API-Key` header at `POST /v1/chat/completions`
2. **Auth middleware** validates the key against `GATEWAY_API_KEYS`
3. **Rate limit middleware** checks per-key request count; adds `X-RateLimit-*` headers
4. **LLMRouter** checks the **Redis semantic cache** — it embeds the last user message and scans for entries with cosine similarity ≥ 0.85 for the same model; on a hit, the cached response is returned immediately
5. **Provider selection** — If a specific provider is requested it is used directly; otherwise all providers supporting the requested model are tried in order
6. **Retry logic** — Each provider call is wrapped with exponential backoff; on exhausted retries, the next provider is tried (fallback)
7. **Response caching** — The successful response is stored in Redis with the message embedding and a 1-hour TTL
8. **Response returned** in a consistent `ChatResponse` schema regardless of which provider served the request

---

## Installation

### Docker Compose (Recommended)

```bash
git clone https://github.com/your-username/enterprise-llm-gateway.git
cd enterprise-llm-gateway

# Configure environment
cp .env .env.local
# Edit .env.local and set GROQ_API_KEY

# Start Redis + Gateway
docker-compose up -d

# (Optional) Start with local Ollama
docker-compose --profile with-ollama up -d
```

### Local Development

```bash
# Install dependencies
pip install -r requirements.txt

# Start Redis separately (Docker or local install)
docker run -d -p 6379:6379 redis:alpine

# Run the gateway
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

---

## Usage

### Chat Completion

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "X-API-Key: test-key-123" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "What is the capital of France?"}],
    "model": "llama-3.1-8b-instant"
  }'
```

### Health Check

```bash
curl http://localhost:8000/v1/health
```

### Force a Specific Provider

```bash
curl -X POST http://localhost:8000/v1/chat/completions \
  -H "X-API-Key: test-key-123" \
  -H "Content-Type: application/json" \
  -d '{
    "messages": [{"role": "user", "content": "Hello!"}],
    "provider": "ollama",
    "model": "llama3.2"
  }'
```

---

## Example Workflow

```
Request 1: "What is quantum computing?"  → Cache MISS → Groq API → cached in Redis
Request 2: "Explain quantum computing"   → Cache HIT (similarity 0.92) → ~50ms response, $0 cost
Request 3: "Groq is down"               → Groq fails → fallback to Ollama → response returned
```

---

## Skills Demonstrated

- **FastAPI** — Async REST API with dependency injection, middleware stack, and Pydantic validation
- **Redis** — TTL-based caching with embedding storage for semantic retrieval
- **Semantic Caching** — sentence-transformers embeddings used to match semantically similar requests
- **Retry & Resilience Patterns** — Exponential backoff with jitter, provider fallback chain
- **Docker** — Multi-service Docker Compose with health checks and volume persistence
- **Authentication** — API key middleware with per-key tracking
- **REST API Design** — OpenAI-compatible schema, versioned endpoints, structured error handling

---

## Engineering Challenges

- **Semantic cache scan efficiency** — The implementation scans up to 20 Redis keys for similarity; a production system would use a vector database (e.g., Qdrant) for O(log n) retrieval
- **Async provider calls** — Provider HTTP calls are async; retry logic must correctly await and propagate exceptions without blocking the event loop
- **Embedding model loading** — sentence-transformers loads at gateway startup; failure is handled gracefully by disabling the cache rather than crashing
- **Provider abstraction** — A `BaseProvider` interface with `supports_model()` and `calculate_cost()` methods allows new providers to be added without changing routing logic

---

## Future Improvements

> The following are potential enhancements, not currently implemented:

- Vector database (Qdrant / Pinecone) for scalable semantic cache lookup
- Streaming response support (`stream: true`)
- Per-key usage analytics and cost dashboards
- JWT-based authentication for finer-grained access control
- Anthropic and OpenAI provider implementations (stubs present in requirements)
- Prometheus metrics endpoint

---

## License

No license has been specified for this repository.