from pydantic_settings import BaseSettings
from pydantic import ConfigDict

class Settings(BaseSettings):
    serpapi_api_key: str
    openai_api_key: str
    serpapi_engine: str = "google_shopping"
    serpapi_location: str = "Canada"
    serpapi_gl: str = "ca"
    serpapi_hl: str = "en"

    model_config = ConfigDict(
        extra="allow",
        env_file=".env"
    )

settings = Settings()
