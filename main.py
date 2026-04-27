# main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from typing import List
from search_pipeline import search_products
from schemas import SearchResponse, ProductSchema, IntentSchema ,ChatRequest,ChatResponse,ChatMessageSchema
from pydantic import BaseModel
from conversational_engine import run_conversational_turn

# Custom errors
from errors import (
    SearchError,
    SerpApiError,
    RateLimitError,
    EmptyResultsError
)


class SearchRequest(BaseModel):
    query: str


app = FastAPI(title="Stryde - AI Personal Shopper API")

# CORS (open for now — restrict later)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # change to specific frontend domain later
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ------------------------------------------------------------
# 🔥 ERROR HANDLERS
# ------------------------------------------------------------

@app.exception_handler(RateLimitError)
async def rate_limit_handler(request, exc: RateLimitError):
    return JSONResponse(
        status_code=429,
        content={"error": "RATE_LIMIT", "message": str(exc)}
    )


@app.exception_handler(EmptyResultsError)
async def no_results_handler(request, exc: EmptyResultsError):
    return JSONResponse(
        status_code=404,
        content={"error": "NO_RESULTS", "message": str(exc)}
    )


@app.exception_handler(SerpApiError)
async def serpapi_error_handler(request, exc: SerpApiError):
    return JSONResponse(
        status_code=502,
        content={"error": "SERPAPI_ERROR", "message": str(exc)}
    )


@app.exception_handler(SearchError)
async def general_search_error(request, exc: SearchError):
    return JSONResponse(
        status_code=400,
        content={"error": "SEARCH_ERROR", "message": str(exc)}
    )


@app.exception_handler(Exception)
async def unexpected_error(request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": "SERVER_ERROR", "message": "Unexpected server error."}
    )


# ------------------------------------------------------------
# 🔥 SEARCH ENDPOINT
# ------------------------------------------------------------

@app.post("/search", response_model=SearchResponse)
async def search(request: SearchRequest):
    try:
        pipeline_output = search_products(request.query)

        intent = IntentSchema(**pipeline_output["intent"])

        products = []
        for p in pipeline_output["results"]:
            data = p.model_dump()

            # Convert HttpUrl → str
            if data.get("link"):
                data["link"] = str(data["link"])
            if data.get("image"):
                data["image"] = str(data["image"])

            products.append(ProductSchema(**data))

        return SearchResponse(intent=intent, results=products)

    except SearchError as e:
        # Automatically routed to appropriate handler
        raise e

    except Exception as e:
        raise e  # Caught by fallback 500 handler

@app.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """
    Conversational shopping endpoint.

    - Takes full conversation history (req.messages)
    - Uses Groq LLM to decide:
        * assistant_reply
        * should_search
        * search_query
    - If should_search = True, calls existing search_products() pipeline.
    - Returns reply + products (if any).
    """
    # 1) Run conversational brain
    assistant_reply, should_search, search_payload = run_conversational_turn(req.messages)

    final_products: List[ProductSchema] = []
    search_intent = None

    # 2) If LLM wants a search, call our existing pipeline
    if should_search and search_payload:
        query_for_pipeline = search_payload["query_for_pipeline"]
        pipeline_output = search_products(query_for_pipeline)

        # Intent
        search_intent = IntentSchema(**pipeline_output["intent"])

        # Products
        for p in pipeline_output["results"]:
            data = p.model_dump()
            if data.get("link"):
                data["link"] = str(data["link"])
            if data.get("image"):
                data["image"] = str(data["image"])
            final_products.append(ProductSchema(**data))

    return ChatResponse(
        assistant_reply=assistant_reply,
        triggered_search=should_search,
        search_intent=search_intent,
        results=final_products,
    )



# ------------------------------------------------------------
@app.get("/")
async def root():
    return {"message": "Stryde AI Personal Shopper API is running."}
