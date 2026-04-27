from pydantic import BaseModel
from typing import Optional

class Product(BaseModel):
    product_id: str
    title: str
    description: Optional[str]
    price: Optional[float]
    currency: Optional[str]
    link: Optional[str]  # <-- Make optional
    image: Optional[str]
    seller: Optional[str]
    rating: Optional[float]
    reviews_count: Optional[int]
    source: str = "serpapi_google_shopping"

