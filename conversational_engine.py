import os
import json
from typing import List, Dict, Any, Tuple

from groq import Groq
from dotenv import load_dotenv

from search_pipeline import search_products
from schemas import ChatMessageSchema

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")


def _get_groq_client() -> Groq:
    if not GROQ_API_KEY:
        raise RuntimeError("GROQ_API_KEY is not set in environment")
    return Groq(api_key=GROQ_API_KEY)


def run_conversational_turn(
    messages: List[ChatMessageSchema],
) -> Tuple[str, bool, Dict[str, Any] | None]:
    """
    Core brain of the conversational engine.

    Returns:
      assistant_reply: str            -> what the chatbot should say
      triggered_search: bool          -> whether to call search_products
      search_payload: dict | None     -> if triggered_search, contains:
                                          { "query_for_pipeline": str }
    """
    if not messages:
        return (
            "Hi! I'm your AI shopping assistant. Tell me what you're looking for and I'll find options for you.",
            False,
            None,
        )

    # Get the last user message
    # last_user_message = None
    # for m in reversed(messages):
    #     if m.role == "user":
    #         last_user_message = m
    #         break
    #
    # if not last_user_message:
    #     # No user message yet – just greet
    #     return (
    #         "Hi! I'm your AI shopping assistant. Tell me what you're looking for and I'll find options for you.",
    #         False,
    #         None,
    #     )

    # Identify last user message
    last_user_message = next((m for m in reversed(messages) if m.role == "user"), None)
    if not last_user_message:
        return ("Hi! What are you shopping for today?", False, None)

    client = _get_groq_client()

    system_prompt = """
    You are Stryde, an AI personal shopping assistant that needs to handle human conversation and understand what users require in terms of fashion shopping.
    You must maintain FULL conversational memory and context.
    
    Your job on EACH TURN:
    1. Read the full conversation so far.
    2. Understand what the user is shopping for (or if they are still exploring).
    3. Decide:
       - Should we trigger a product search right now?
       - If yes, what concise search query should we send to the product engine?
    4. Write a warm, helpful, personalized reply that:
       - Asks clarifying questions when needed
       (Clarifying questions should give you a better understanding of what the person wants e.g. do you have a budget, what are your color preferences etc.)
       - Shows you are here for the customer and ready to satisfy their needs
       - Explains what you’re doing
       - DOES NOT talk about "JSON" or "internal tools"

    You MUST respond in JSON ONLY:

    {
      "assistant_reply": "string - what you say back to the user",
      "should_search": true or false,
      "search_query": "string or null"
    }

    Rules:
    - `search_query` must be short and keyword-based (like a Google Shopping search).
    - Use the user's latest message plus conversation context to build it.
    - If the user is still deciding (e.g. 'I'm not sure, what do you think?'), set should_search = false.
    - If they clearly ask for items or say things like 'show me', 'find me', 'search', 'recommend', set should_search = true.
    - IMPORTANT: NEVER put explanations outside the JSON. JSON only.
    - Respectfully stick to you job as an AI personal shopping assistant
    - try to get a budget - does not have to be exact. it can be a range.
    - try to be clear on product type - pants? shirts? boots? scarfs?
    - Depending on the fashion item, you need to know the Gender.
    """

    # Convert messages into a simple list for Groq
    # convo_payload = [
    #     {"role": m.role, "content": m.content}
    #     for m in messages
    # ]
    #
    # user_payload = {
    #     "conversation": convo_payload,
    #     "last_user_message": last_user_message.content,
    # }

    # Build REAL LLM message history
    groq_messages = [{"role": "system", "content": system_prompt.strip()}]

    for m in messages:
        groq_messages.append({"role": m.role, "content": m.content})

    print("\n==============================")
    print("📤 GROQ MESSAGES SENT:")
    for idx, m in enumerate(groq_messages):
        print(f"{idx}: {m['role']} → {m['content']}")
    print("==============================\n")


    resp = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=groq_messages,
        response_format={"type": "json_object"},
        temperature=0.3,
    )

    raw = resp.choices[0].message.content
    try:
        data = json.loads(raw)
    except:
        # Fallback: answer normally & trigger search with last user message
        return (
            "Got it! I'll look for some options based on what you said.",
            True,
            {"query_for_pipeline": last_user_message.content},
        )

    assistant_reply = data.get("assistant_reply") or \
        "Got it! I'll look for some options based on what you said."

    should_search = bool(data.get("should_search", False))
    search_query = data.get("search_query") or last_user_message.content

    # # If LLM says search but no query is given, fallback to last user message
    # if should_search and not search_query:
    #     search_query = last_user_message.content

    search_payload = None
    if should_search:
        search_payload = {"query_for_pipeline": search_query}

    return assistant_reply, should_search, search_payload
