# Stryde — AI Personal Shopper API

Stryde is a conversational AI shopping assistant that combines LLM-powered intent understanding with real-time Google Shopping results. Users can chat naturally about what they're looking for, and Stryde finds, ranks, and annotates relevant products — styled like a personal shopper.

---

## Features

- **Conversational interface** — multi-turn chat that maintains context and asks smart clarifying questions
- **LLM intent parsing** — converts messy natural-language queries into structured search parameters
- **Real-time product search** — fetches live results from Google Shopping via SerpAPI
- **Intelligent ranking** — scores products by relevance, price fit, and rating
- **LLM-powered curation** — a second LLM pass filters and annotates final picks with personalized stylist comments
- **In-memory caching** — avoids redundant SerpAPI calls for identical searches (24-hour TTL)
- **Structured error handling** — distinct errors for rate limits, empty results, and upstream failures

---

## Tech Stack

| Layer | Technology |
|---|---|
| API Framework | FastAPI |
| Conversational LLM | Groq (`llama-3.3-70b-versatile`) |
| Intent Parsing LLM | Groq (`llama-3.1-8b-instant`) |
| Product Curation LLM | OpenAI (`gpt-4o-mini`) |
| Product Search | SerpAPI (Google Shopping) |
| Data Validation | Pydantic v2 |
| Config Management | pydantic-settings |

---

## Project Structure

```
├── main.py                  # FastAPI app, routes, error handlers
├── conversational_engine.py # Multi-turn chat logic (Groq LLM)
├── search_pipeline.py       # Orchestrates the full search flow
├── user_query_analyzer.py   # Parses user query → structured intent (Groq)
├── serpapi_client.py        # Fetches products from SerpAPI
├── serpapi_ranking.py       # Scores and ranks products locally
├── llm_final_selector.py    # LLM-based product filtering + stylist comments (OpenAI)
├── normalize.py             # Normalizes raw SerpAPI items → Product model
├── cache.py                 # In-memory cache with TTL
├── models.py                # Internal Pydantic models (Product, etc.)
├── product_model.py         # Core Product model used by ranking/normalization
├── schemas.py               # API request/response schemas
├── config.py                # Settings loaded from .env
├── errors.py                # Custom exception classes
├── test_serpapi.py          # Manual SerpAPI connectivity test
├── test_normalized.py       # Test intent parsing output
└── test_search_pipeline.py  # End-to-end search pipeline test
```

---

## Setup

### 1. Clone the repository

```bash
git clone https://github.com/your-org/stryde.git
cd stryde
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file in the project root:

```env
SERPAPI_API_KEY=your_serpapi_key
OPENAI_API_KEY=your_openai_key
GROQ_API_KEY=your_groq_key
```

### 4. Run the server

```bash
uvicorn main:app --reload
```

The API will be available at `http://localhost:8000`.

---

## API Endpoints

### `GET /`
Health check.

```json
{ "message": "Stryde AI Personal Shopper API is running." }
```

---

### `POST /search`
Direct product search from a raw query string.

**Request:**
```json
{ "query": "black chelsea boots suede men size 43 under 100 dollars" }
```

**Response:**
```json
{
  "intent": {
    "search_text": "black suede chelsea boots men",
    "min_price": null,
    "max_price": 100,
    "brands": [],
    "categories": ["chelsea boots"],
    "size": "43",
    "top_k": 20,
    "why": "Query is specific, so a moderate result set is sufficient."
  },
  "results": [
    {
      "product_id": "...",
      "title": "...",
      "price": 89.99,
      "currency": "CAD",
      "link": "...",
      "image": "...",
      "seller": "...",
      "rating": 4.6,
      "reviews_count": 312,
      "is_llm_pick": true,
      "llm_comment": "These suede Chelsea boots nail the minimal, sleek look you're after — and they come in well under budget."
    }
  ]
}
```

---

### `POST /chat`
Conversational shopping endpoint. Accepts full message history and returns an assistant reply plus optional product results.

**Request:**
```json
{
  "messages": [
    { "role": "user", "content": "I need something to wear to a rooftop party this weekend" },
    { "role": "assistant", "content": "That sounds fun! Are you thinking more casual or dressed up? And do you have a budget in mind?" },
    { "role": "user", "content": "Casual, maybe around $80. I'm a guy." }
  ]
}
```

**Response:**
```json
{
  "assistant_reply": "Got it — casual and under $80 for a rooftop vibe. Let me pull some options for you!",
  "triggered_search": true,
  "search_intent": { "...": "..." },
  "results": [ { "...": "..." } ]
}
```

---

## Search Pipeline

Each search goes through the following steps:

```
User Query
    │
    ▼
[1] Intent Parsing        — Groq LLM extracts search_text, price range, brands, size, top_k
    │
    ▼
[2] Cache Check           — Return cached results if available (24-hour TTL)
    │
    ▼
[3] SerpAPI Fetch         — Live Google Shopping results (if cache miss)
    │
    ▼
[4] Local Ranking         — Score by title relevance, price fit, and rating
    │
    ▼
[5] LLM Curation          — OpenAI filters irrelevant results and writes stylist comments
    │
    ▼
[6] Merged Final List     — LLM picks appear first, followed by remaining ranked results
```

---

## Error Handling

| Error Class | HTTP Status | Trigger |
|---|---|---|
| `RateLimitError` | 429 | SerpAPI rate limit hit |
| `EmptyResultsError` | 404 | No products found for query |
| `SerpApiError` | 502 | SerpAPI server or connection error |
| `SearchError` | 400 | General search failure |
| `Exception` | 500 | Unexpected server error |

---

## Running Tests

```bash
# Test SerpAPI connectivity
python test_serpapi.py

# Test intent parsing
python test_normalized.py

# Test full search pipeline
python test_search_pipeline.py
```

---

## Caching

Stryde uses a simple in-memory cache keyed on search intent fields (`search_text`, `min_price`, `max_price`, `brands`, `categories`, `size`). Cache entries expire after **24 hours**.

> For production, replace the in-memory `CACHE` dict in `cache.py` with Redis or a Supabase KV store.

---

## Configuration

All settings are managed via `config.py` using `pydantic-settings`. Defaults:

| Setting | Default | Description |
|---|---|---|
| `serpapi_engine` | `google_shopping` | SerpAPI engine to use |
| `serpapi_location` | `Canada` | Search location |
| `serpapi_gl` | `ca` | Country code |
| `serpapi_hl` | `en` | Language |

---

## Roadmap

- [ ] Replace in-memory cache with Redis
- [ ] Add user session persistence
- [ ] Qdrant vector search integration for semantic product matching
- [ ] Wishlist and comparison features
- [ ] Frontend (React/Next.js) client
- [ ] Restrict CORS to production domain
