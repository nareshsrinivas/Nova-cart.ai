from pydantic_settings import BaseSettings, SettingsConfigDict
from pathlib import Path
# BASE_DIR = Path(__file__).resolve().parents[3]
BASE_DIR = Path(__file__).resolve().parents[3]

class Settings(BaseSettings):
    """
    Central application configuration.
    All values are read from environment variables / .env — never hardcoded.
    """
    model_config = SettingsConfigDict(env_file=BASE_DIR / ".env", 
                                      env_file_encoding="utf-8",
                                      extra="ignore")

    # Database
    database_url: str = ""

    # Qdrant
    qdrant_url: str = "http://qdrant:6333"
    qdrant_api_key: str = ""
    qdrant_collection: str = "novacart_documents"

    # Gemini
    gemini_api_key: str = ""
    embedding_model: str = "models/text-embedding-004"
    llm_model: str = "gemini-2.5-flash"

    # Auth
    jwt_secret: str = "change-me-in-env"
    jwt_algorithm: str = "HS256"
    jwt_expire_minutes: int = 60

    # Chunking
    chunk_size: int = 1000
    chunk_overlap: int = 200

    # Retrieval
    top_k: int = 6

    # CORS
    frontend_origin: str = "http://localhost:5173"


settings = Settings()
