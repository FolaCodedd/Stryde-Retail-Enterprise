import requests
from typing import List
from config import settings
from models import Product

# Custom errors
from errors import (
    SerpApiError,
    RateLimitError,
    EmptyResultsError
)

SERPAPI_URL = "https://serpapi.com/search.json"


def fetch_products_from_serpapi(
    query: str,
    max_results: int = 40
) -> List[Product]:

    params = {
        "api_key": settings.serpapi_api_key,
        "engine": settings.serpapi_engine,
        "q": query,
        "location": settings.serpapi_location,
        "hl": settings.serpapi_hl,
        "gl": settings.serpapi_gl,
    }

    # ---------------------------------------------------------
    # Network-level protection
    # ---------------------------------------------------------
    try:
        resp = requests.get(SERPAPI_URL, params=params, timeout=15)
    except requests.Timeout:
        raise SerpApiError("SerpAPI request timed out. Please try again.")
    except Exception as e:
        raise SerpApiError(f"Connection error contacting SerpAPI: {e}")

    # ---------------------------------------------------------
    # HTTP error handling
    # ---------------------------------------------------------
    if resp.status_code == 429:
        raise RateLimitError("SerpAPI rate limit exceeded. Slow down or upgrade plan.")

    if resp.status_code >= 500:
        raise SerpApiError("SerpAPI server error. Try again later.")

    if resp.status_code != 200:
        raise SerpApiError(
            f"SerpAPI returned HTTP {resp.status_code}: {resp.text}"
        )

    data = resp.json()

    # ---------------------------------------------------------
    # JSON-level error handling
    # ---------------------------------------------------------
    api_error = data.get("error")
    if api_error:
        if "Rate limit" in api_error:
            raise RateLimitError(api_error)
        raise SerpApiError(api_error)

    raw_items = data.get("shopping_results") or []

    if len(raw_items) == 0:
        raise EmptyResultsError("No products found for this query.")

    # ---------------------------------------------------------
    # Convert SerpAPI result → Product model
    # ---------------------------------------------------------
    products: List[Product] = []

    for item in raw_items[:max_results]:

        product_id = item.get("product_id") or item.get("position")
        if not product_id:
            continue

        link = item.get("product_link") or item.get("link")
        if not link:
            continue

        title = item.get("title") or ""

        # -------------------------
        # Parse price consistently
        # -------------------------
        price_str = item.get("price") or item.get("extracted_price")
        price_val = None
        currency = None

        if isinstance(price_str, (int, float)):
            price_val = float(price_str)

        elif isinstance(price_str, str):
            digits = "".join(
                ch if ch.isdigit() or ch in (".", ",") else " "
                for ch in price_str
            )
            try:
                price_val = float(digits.replace(",", "").split()[0])
            except:
                price_val = None

            if "CA$" in price_str or "C$" in price_str:
                currency = "CAD"
            elif "$" in price_str and not currency:
                currency = "USD"

        if not currency:
            currency = item.get("currency") or "USD"

        product = Product(
            product_id=str(product_id),
            title=title,
            description=item.get("snippet"),
            price=price_val,
            currency=currency,
            link=link,
            image=item.get("thumbnail"),
            seller=item.get("source"),
            rating=item.get("rating"),
            reviews_count=item.get("reviews"),
        )

        products.append(product)

    if not products:
        raise EmptyResultsError("SerpAPI returned no valid items.")

    return products
