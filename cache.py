# cache.py
# ----------------------------------------------------
# Simple in-memory cache for MVP
# (Later, we replace with Redis or Supabase KV)
# ----------------------------------------------------

import time
import json
import hashlib

CACHE = {}   # key → (timestamp, data)
EXPIRY_SECONDS = 60 * 60 * 24   # 24 hours


def make_cache_key(intent: dict) -> str:
    """
    Create a stable cache key based ONLY on fields that matter for SerpAPI.
    (search_text, min_price, max_price, brands, categories, size)
    """
    key_data = {
        "search_text": intent.get("search_text"),
        "min_price": intent.get("min_price"),
        "max_price": intent.get("max_price"),
        "brands": intent.get("brands"),
        "categories": intent.get("categories"),
        "size": intent.get("size"),
    }

    # Convert dict → string → md5
    raw = json.dumps(key_data, sort_keys=True)
    hashed = hashlib.md5(raw.encode()).hexdigest()
    return hashed


def cache_get(key: str):
    """
    Return cached value if still valid.
    """
    entry = CACHE.get(key)
    if not entry:
        return None

    timestamp, data = entry
    if time.time() - timestamp > EXPIRY_SECONDS:
        del CACHE[key]
        return None

    return data


def cache_set(key: str, value):
    """
    Store fresh data in cache.
    """
    CACHE[key] = (time.time(), value)
