from difflib import SequenceMatcher
from typing import List
from product_model import Product


def text_similarity(a: str, b: str) -> float:
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()


def score_product(query: str, product: Product, max_price=None) -> float:
    score = 0.0

    # 1. Title relevance (weighted)
    score += text_similarity(query, product.title) * 2

    # 2. Description relevance
    if product.description:
        score += text_similarity(query, product.description)

    # 3. Price preference
    if max_price and product.price:
        if product.price <= max_price:
            score += 0.3
        else:
            score -= 0.3

    # 4. Rating boost
    if product.rating:
        if product.rating >= 4.7:
            score += 0.3
        elif product.rating >= 4.5:
            score += 0.2
        elif product.rating >= 4.0:
            score += 0.1

    return score


def rank_products(query: str, products: List[Product], max_price=None) -> List[Product]:
    scored = []

    for p in products:
        s = score_product(query, p, max_price=max_price)
        scored.append((s, p))

    scored.sort(key=lambda x: x[0], reverse=True)

    return [p for s, p in scored]
