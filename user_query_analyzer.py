"""
analyze_query.py

This module contains the function analyze_user_query(), which uses an LLM
to convert a messy natural-language user request into structured data
suitable for vector search and recommendation.

This is the “intelligence layer” that interprets:
- the user's true intent
- their budget
- size preferences
- brands
- categories
- and produces a clean search_text for embeddings.

"""

from typing import Any, Dict, List, Optional
import json
from openai import OpenAI
from groq import Groq

"""
      Use an LLM to interpret a messy user query and extract:

        - search_text: A clean, concise query suitable for embedding
        - min_price, max_price: Budget constraints (if mentioned)
        - brands: Preferred brands extracted from user query
        - categories: Categories or types of products user is interested in
        - size: Clothing/shoe size mentioned by the user

      The goal:
      ---------
      Convert something long and messy like:

          "I need some black, minimal sneakers but not too expensive.
           Preferably Adidas or Nike, budget maybe like under 120 Canadian dollars.
           Size 11 US."

      Into something structured like:

          {
              "search_text": "black minimal sneakers streetwear style",
              "min_price": None,
              "max_price": 120,
              "brands": ["adidas", "nike"],
              "categories": ["sneakers"],
              "size": "US 11"
          }

      Why?
      ----
      This structured intent is EXACTLY what will:
      - improve Qdrant filtered vector search
      - increase recommendation accuracy
      - let your system scale in complexity over time

      Parameters:
      -----------
      openai_client : OpenAI
          Your initialized OpenAI client (clients.openai)

      user_query : str
          The raw natural language user text

      Returns:
      --------
      Dict[str, Any]
          A structured dictionary representing the interpreted intent.

      """
# def analyze_user_query(openai_client: OpenAI, user_query: str) -> Dict[str, Any]:
def analyze_user_query(groq_client: Groq, user_query: str) -> Dict[str, Any]:
    # --- SYSTEM PROMPT FOR THE LLM ---
    """
       Rewritten to use Groq Llama 3.1/3.3 70B instead of OpenAI.
       Extracts structured search intent for SerpAPI queries.
   """

    system_prompt = """
        You are an AI query interpreter for a fashion and lifestyle shopping engine.
        Your job is to take a messy, human natural-language request and convert it into a clean,
        structured intent object AND a highly optimized search query for Google Shopping (via SerpAPI).
        
        You MUST output a JSON object with the following fields:
        
        {
          "search_text": "...",     // a short, keyword-focused query optimized for Google Shopping
          "min_price": number | null,
          "max_price": number | null,
          "brands": [...],          // normalized to lowercase
          "categories": [...],       // normalized to lowercase
          "size": string | null,
          "top_k": number,
          "why": "one-sentence explanation of top_k"
        }
        
        ### RULES FOR search_text:
        - MUST be short, focused, keyword-based (NOT conversational)
        - MUST remove filler phrases like “I want”, “please”, “maybe”, “I'm thinking”
        - SHOULD include color, category, style, gender, and brand IF relevant
        - SHOULD match what a user would type into Google Shopping to get the best results
        - NO unnecessary adjectives unless meaningful (e.g., “oversized”, “minimalist”)
        - IF THE GENDER IS NOT CLEARLY STATED (E.G. MALE, FEMALE) THEN LOOK FOR HINTS IN THE QUERY TO TELL YOU WHICH 
        GENDER THE PRODUCTS SHOULD BE FOCUSED ON (E.G. HER, HIM, FOR MY MUM, FOR MY BROTHER). IF YOU DONT SEE ANY HINT,
        THEN LEAVE AS IS
        
        If a user’s query is vague, poorly worded, or not fully clear, but you have a strong, reasonable sense 
        of what they are trying to achieve, you must:
        Refine the query
        Rephrase or improve the original query into a clearer version that captures the user’s likely intent.
        Use your own judgment to make the query more precise and actionable.
        Explain your reasoning
        Whenever you refine or reinterpret the user’s query, include a short field called "why" where you briefly explain:
        Why the original query was unclear or suboptimal.
        How and why you changed it.
        If you do not refine the query
        Still include a "why" field.
        In this case, use reason to explain why you chose to respond directly (for example: 
        “The query was already clear and specific, so no refinement was needed.”
                 
         
        ### RULES FOR PRICE:
        - Extract "under X", "below Y", "budget max Z", "cheap", "affordable", etc.
        - If user mentions “not too expensive” or similar vague phrases, guess a reasonable max_price.
        - If no price context, return null.
        
        ### RULES FOR BRANDS:
        - Extract all brand names mentioned.
        - Normalize to lowercase.
        - If user strongly implies a brand style without mentioning it, do NOT guess one.
        
        ### RULES FOR CATEGORIES:
        - Detect clothing/product category keywords: hoodie, sneakers, jeans, tote bag, heels,
          jacket, cargo pants, sweatpants, socks, hats, backpack, perfume, watch, etc.
        - Normalize to lowercase.
        
        ### RULES FOR SIZE:
        - Extract explicit sizes: “XL”, “L”, “US 11”, “32 waist”, “plus size”
        - If vague (“my size”, “my usual fit”), return null.
        
        ### RULES FOR top_k:
        - top_k controls how many results our system will fetch.
        - If user is vague → use a larger top_k (20 to 30)
        - If user is precise → use a smaller top_k (15 to 20)
        - top_k must ALWAYS be >= 15
        - Add a one-sentence explanation in "why"
        
        ### OUTPUT RULE:
        - Return ONLY valid JSON and nothing else.

    """

    user_message = f"User query: {user_query}"

    # # --- LLM CALL ---
    # response = openai_client.chat.completions.create(
    #     model="gpt-4o-mini",
    #     messages=[
    #         {"role": "system", "content": system_prompt.strip()},
    #         {"role": "user", "content": user_message},
    #     ],
    #     response_format={"type": "json_object"},  # forces JSON output
    #     temperature=0.1,  # low temp for consistency
    # )

    # --- GROQ CALL ---
    response = groq_client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[
            {"role": "system", "content": system_prompt.strip()},
            {"role": "user", "content": user_message},
        ],
        temperature=0.1,  # stable output
        response_format={"type": "json_object"},
    )

    raw_content = response.choices[0].message.content

    # --- PARSE JSON SAFELY ---
    try:
        data = json.loads(raw_content)
    except json.JSONDecodeError:
        # If LLM misbehaves, fall back to bare minimum
        data = {
            "search_text": user_query,
            "min_price": None,
            "max_price": None,
            "brands": [],
            "categories": [],
            "size": None,
        }

    # --- ENSURE KEYS exist even if missing from model output ---
    data.setdefault("search_text", user_query)
    data.setdefault("min_price", None)
    data.setdefault("max_price", None)
    data.setdefault("brands", [])
    data.setdefault("categories", [])
    data.setdefault("size", None)

    # --- Normalize brand/category lists to lowercase for filtering ---
    if isinstance(data["brands"], list):
        data["brands"] = [b.strip().lower() for b in data["brands"] if b.strip()]

    if isinstance(data["categories"], list):
        data["categories"] = [c.strip().lower() for c in data["categories"] if c.strip()]

    # Ensure top_k >= 15
    try:
        data["top_k"] = max(int(data["top_k"]), 15)
    except:
        data["top_k"] = 15

    return data