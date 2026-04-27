from product_model import Product

from product_model import Product

def normalize_serpapi_item(item: dict):
    # Skip items without link (They are useless)
    real_link = item.get("product_link") or item.get("link")
    if not real_link:
        return None

    # Extract ID
    product_id = (
        item.get("product_id")
        or item.get("sku")
        or item.get("position")
        or "unknown"
    )

    # Price parsing
    raw_price = item.get("price") or item.get("extracted_price")
    price_val, currency = None, None

    if isinstance(raw_price, str):
        digits = "".join(
            ch if (ch.isdigit() or ch in [".", ","]) else " "
            for ch in raw_price
        )
        try:
            price_val = float(digits.replace(",", "").split()[0])
        except:
            price_val = None

        if "CA$" in raw_price or "C$" in raw_price:
            currency = "CAD"
        elif "$" in raw_price:
            currency = "USD"

    elif isinstance(raw_price, (int, float)):
        price_val = float(raw_price)

    return Product(
        product_id=str(product_id),
        title=item.get("title", ""),
        description=item.get("snippet"),
        price=price_val,
        currency=currency,
        link=item.get("product_link"),
        image=item.get("thumbnail"),
        seller=item.get("source"),
        rating=item.get("rating"),
        reviews_count=item.get("reviews"),
    )
