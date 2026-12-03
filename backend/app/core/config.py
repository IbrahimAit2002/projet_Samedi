# app/core/config.py
import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Ollama
    ollama_base_url: str = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
    llm_model: str       = os.getenv("LLM_MODEL",        "qwen2.5:7b")
    embed_model: str     = os.getenv("EMBED_MODEL",       "nomic-embed-text")

    # RAG
    chunk_size: int    = int(os.getenv("CHUNK_SIZE",    "512"))
    chunk_overlap: int = int(os.getenv("CHUNK_OVERLAP", "64"))
    top_k: int         = int(os.getenv("TOP_K",         "5"))

    # Stockage
    upload_dir: str = os.getenv("UPLOAD_DIR", "/app/data/uploads")

    class Config:
        env_file = ".env"


settings = Settings()
