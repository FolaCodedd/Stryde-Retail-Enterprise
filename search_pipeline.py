from dotenv import load_dotenv
load_dotenv()

from serpapi_client import fetch_products_from_serpapi
from serpapi_ranking import rank_products
from user_query_analyzer import analyze_user_query
from llm_final_selector import llm_filter_and_annotate_products

from openai import OpenAI
from groq import Groq
import os

# 🔥 import our new caching layer
from cache import make_cache_key, cache_get, cache_set

OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

def search_products(user_query: str):
    # -----------------------------------------
    # STEP 0 — LLM INTENT PARSING
    # -----------------------------------------
    # client = OpenAI(api_key=OPENAI_API_KEY)
    groq_client = Groq(api_key=GROQ_API_KEY)

    intent = analyze_user_query(groq_client, user_query)

    clean_query = intent["search_text"]
    max_price = intent.get("max_price")
    max_results = intent.get("top_k", 30)

    # -----------------------------------------
    # STEP 1 — CACHING LAYER (BEFORE SERPAPI)
    # -----------------------------------------
    cache_key = make_cache_key(intent)

    cached_products = cache_get(cache_key)
    if cached_products is not None:
        print("⚡ CACHE HIT — using cached products")
        products = cached_products
    else:
        print("🛜 CACHE MISS — calling SerpAPI…")
        products = fetch_products_from_serpapi(clean_query, max_results=max_results)

        # Save raw products in cache
        cache_set(cache_key, products)
        print("🟢 Cached fresh SerpAPI results")

    # -----------------------------------------
    # STEP 2 — RANK PRODUCTS
    # -----------------------------------------
    ranked = rank_products(user_query, products, max_price=max_price)
    print(f"🏆 Ranked {len(ranked)} products")

    # 3 — LLM final decision + personalization
    openai_client = OpenAI(api_key=OPENAI_API_KEY)
    llm_selected  = llm_filter_and_annotate_products(
        openai_client=openai_client,
        user_query=user_query,
        products=ranked,
        max_items_for_llm=15,
    )

    # llm_selected contains enriched Product objects with:
    #    - llm_comment
    #    - product_id
    # We merge them back with the full ranked list.

    llm_ids = {p.product_id for p in llm_selected}

    final_list = []

    # ---- A) Add LLM-picked items first
    for p in ranked:
        if p.product_id in llm_ids:
            p.is_llm_pick = True
            # Attach comment
            enriched = next((x for x in llm_selected if x.product_id == p.product_id), None)
            if enriched and getattr(enriched, "llm_comment", None):
                p.llm_comment = enriched.llm_comment
            final_list.append(p)

    # ---- B) Add the rest of the ranked items
    for p in ranked:
        if p.product_id not in llm_ids:
            p.is_llm_pick = False
            p.llm_comment = None
            final_list.append(p)

    print(f"✨ Final merged list prepared: {len(final_list)} products")
    print(f"⭐ LLM-selected items: {len(llm_selected)}")

    return {
        "intent": intent,
        "results": final_list
    }
