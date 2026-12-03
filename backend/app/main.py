"""
app/main.py — Point d'entrée FastAPI MaintiDoc (Étape 1)
"""
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.database import engine, Base
from app.api import documents, query, tickets, interventions

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s — %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="MaintiDoc API",
    description=(
        "Assistant IA documentaire pour techniciens de maintenance.\n"
        "Étape 1 : RAG Agentique Multi Modal\n\n"
        "- Upload PDF → indexation LlamaIndex + pgvector\n"
        "- Extraction & description d'images (CLIP/LLM multimodal)\n"
        "- Pipeline RAG agentique (LangChain + Qwen via Ollama)\n"
        "- Interface Streamlit\n"
        "- Tickets de maintenance + historique"
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(documents.router,     prefix="/documents",     tags=["📄 Documents"])
app.include_router(query.router,         prefix="/query",         tags=["🔍 Query RAG"])
app.include_router(tickets.router,       prefix="/tickets",       tags=["🎫 Tickets"])
app.include_router(interventions.router, prefix="/interventions", tags=["🔧 Interventions"])


@app.on_event("startup")
async def _startup():
    logger.info("MaintiDoc démarrage …")
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    logger.info("Tables vérifiées.")


@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "service": "MaintiDoc Backend v1.0 — Étape 1"}
