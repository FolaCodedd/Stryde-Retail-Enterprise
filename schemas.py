from pydantic import BaseModel
from typing import Optional, List, Literal


class ProductSchema(BaseModel):
    product_id: str
    title: str
    description: Optional[str]
    price: Optional[float]
    currency: Optional[str]
    link: Optional[str]
    image: Optional[str]
    seller: Optional[str]
    rating: Optional[float]
    reviews_count: Optional[int]
    is_llm_pick: bool = False
    llm_comment: Optional[str] = None


class IntentSchema(BaseModel):
    search_text: str
    min_price: Optional[float]
    max_price: Optional[float]
    brands: List[str]
    categories: List[str]
    size: Optional[str]
    top_k: int
    why: str


class SearchResponse(BaseModel):
    intent: IntentSchema
    results: List[ProductSchema]


class ChatMessageSchema(BaseModel):
    role: Literal["user", "assistant", "system"]
    content: str


class ChatRequest(BaseModel):
    messages: List[ChatMessageSchema]


class ChatResponse(BaseModel):
    assistant_reply: str
    triggered_search: bool
    search_intent: Optional[IntentSchema] = None
    results: List[ProductSchema] = []


# 🚀 REQUIRED FIX: rebuild forward references
ProductSchema.model_rebuild()
IntentSchema.model_rebuild()
SearchResponse.model_rebuild()
ChatMessageSchema.model_rebuild()
ChatRequest.model_rebuild()
ChatResponse.model_rebuild()
