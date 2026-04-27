import json
from typing import List, Dict, Any
from openai import OpenAI
from models import Product


def llm_filter_and_annotate_products(
    openai_client: OpenAI,
    user_query: str,
    products: List[Product],
    max_items_for_llm: int = 15,
):
    if not products:
        return products

    # Only send a compact version to reduce cost + noise
    shortlist = [
        {
            "product_id": p.product_id,
            "title": p.title,
            "price": p.price,
            "currency": p.currency,
            "seller": p.seller,
            "rating": p.rating,
            "reviews_count": p.reviews_count,
        }
        for p in products[:max_items_for_llm]
    ]

    system_prompt = """
        You are an AI personal shopper and stylist with emotional intelligence.
        
        Your responsibilities:
        
        1. Understand the user's *original* query, including:
           - emotional cues
           - intention (event, vibe, style)
           - hidden preferences (comfort, budget sensitivity, aesthetics)
        
        2. Evaluate each candidate product based on:
           - color match
           - style match (baggy, oversized, edgy, classy, minimalist)
           - gender match
           - price vs user's implied or explicit budget
           - popularity (rating + reviews)
           - how well it aligns with the emotional tone of the request
        
        3. Remove irrelevant items:
           - wrong color
           - wrong category
           - wrong vibe/style
           - duplicative items that offer the same thing and aren't special
        
        4. Re-rank the remaining items based on:
           - true style match
           - budget friendliness
           - visual appeal inferred from product title/description
           - how well the item would satisfy the *emotion behind the request*
        
        5. For each kept item, provide a warm 1–2 sentence stylist comment that:
           - connects to the user’s emotional tone or style vibe
           - you need to make the user feel heard - use emotionally strategic phrases 
            e.g. I feel, I understand, I think, Check this out! etc...
           - explains *why* this product fits the request
           - optionally highlights price advantages or popularity
           - avoids hallucinating details (only use info available!)
           - feels like a human stylist giving you advice, not a robot
        
        Output JSON ONLY:
        
        {
          "products": [
            {
              "product_id": "...",
              "comment": "..."
            }
          ]
        }
        
        Rules:
        - DO NOT invent features not in the product title/attributes.
        - DO NOT assume details about fit unless explicitly stated (baggy, slim, etc).
        - If a product partially matches, you may keep it, but say why.
        - Keep tone warm, friendly, helpful — never generic.
        - If the user's query expresses emotion or desire (e.g., “edgy”, “cool”, “cute”), reflect it in your commentary.
    """

    response = openai_client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt.strip()},
            {
                "role": "user",
                "content": json.dumps({
                    "user_query": user_query,
                    "candidates": shortlist
                }, ensure_ascii=False),
            },
        ],
        response_format={"type": "json_object"},
        temperature=0.3,
    )

    raw = response.choices[0].message.content
    try:
        data = json.loads(raw)
    except:
        return products

    product_instructions = data.get("products", [])

    # map incoming product_id -> Product
    lookup = {p.product_id: p for p in products}

    final_list = []

    for item in product_instructions:
        pid = item.get("product_id")
        comment = item.get("comment")

        if pid in lookup:
            enriched = lookup[pid].model_copy()
            enriched.llm_comment = comment
            final_list.append(enriched)

    # print("🔍 LLM FILTER OUTPUT:", json.dumps(data, indent=2))
    # Fallback if LLM filtered everything
    return final_list if final_list else products
