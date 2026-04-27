# schemas.py
from pydantic import BaseModel, HttpUrl
from typing import Optional, List


# ------------ PRODUCT SCHEMA (response only) ------------
class Product(BaseModel):
    product_id: str
    title: str
    description: Optional[str] = None
    price: Optional[float] = None
    currency: Optional[str] = None
    link: str
    image: Optional[str] = None
    seller: Optional[str] = None
    rating: Optional[float] = None
    reviews_count: Optional[int] = None
    is_llm_pick: bool = False
    llm_comment: Optional[str] = None


# ------------ INTENT SCHEMA (from LLM) ------------
class IntentSchema(BaseModel):
    search_text: str
    min_price: Optional[float]
    max_price: Optional[float]
    brands: List[str]
    categories: List[str]
    size: Optional[str]
    top_k: int
    why: str


# ------------ SEARCH RESPONSE SCHEMA ------------
class SearchResponse(BaseModel):
    intent: IntentSchema
    results: List[Product]


# ------------ CONVERSATION SCHEMAS ------------

class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str


class ChatRequest(BaseModel):
    session_id: str
    user_message: str
    history: List[ChatMessage] = []


class ChatResponse(BaseModel):
    session_id: str
    ai_message: str
    intent: IntentSchema
    products: List[Product]


# ------------ REBUILD MODELS (pydantic v2 requirement) ------------
Product.model_rebuild()
IntentSchema.model_rebuild()
SearchResponse.model_rebuild()
ChatMessage.model_rebuild()
ChatRequest.model_rebuild()
ChatResponse.model_rebuild()
