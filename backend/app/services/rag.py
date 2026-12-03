"""
app/services/rag.py
───────────────────
Orchestration agentique RAG (Étape 1) :
  - Outil 1 : search_manual   → recherche vectorielle dans les chunks texte
  - Outil 2 : search_images   → recherche dans les descriptions d'images
  - Outil 3 : get_history     → historique des interventions
  - Outil 4 : draft_ticket    → génère un brouillon de ticket structuré
  
  Le LLM (Qwen via Ollama) décide quels outils utiliser,
  agrège le contexte et génère la réponse finale en français.
"""
import json
import logging
from typing import Any, Dict, List, Optional

import httpx
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text

from app.core.config import settings

logger = logging.getLogger(__name__)


# ── Embedding ─────────────────────────────────────────────────────────────────

async def _embed(query: str) -> List[float]:
    async with httpx.AsyncClient(timeout=60) as client:
        r = await client.post(
            f"{settings.ollama_base_url}/api/embeddings",
            json={"model": settings.embed_model, "prompt": query},
        )
        r.raise_for_status()
        return r.json()["embedding"]


def _vec_str(emb: List[float]) -> str:
    return "[" + ",".join(f"{v:.8f}" for v in emb) + "]"


# ── Outils (Tools) ────────────────────────────────────────────────────────────

async def tool_search_manual(query: str, db: AsyncSession) -> List[Dict]:
    """Recherche sémantique dans les chunks texte du manuel."""
    emb = await _embed(query)
    vec = _vec_str(emb)
    rows = (await db.execute(
        text(f"""
            SELECT c.id, c.page_num, c.content,
                   ROUND((1 - (c.embedding <=> '{vec}'::vector))::numeric, 4) AS score
            FROM chunks c
            WHERE c.embedding IS NOT NULL
            ORDER BY c.embedding <=> '{vec}'::vector
            LIMIT :k
        """),
        {"k": settings.top_k},
    )).fetchall()
    return [{"page": r.page_num, "content": r.content, "score": float(r.score)} for r in rows]


async def tool_search_images(query: str, db: AsyncSession) -> List[Dict]:
    """Recherche sémantique dans les descriptions d'images."""
    emb = await _embed(query)
    vec = _vec_str(emb)
    rows = (await db.execute(
        text(f"""
            SELECT i.page_num, i.description, i.image_path,
                   ROUND((1 - (i.embedding <=> '{vec}'::vector))::numeric, 4) AS score
            FROM images i
            WHERE i.embedding IS NOT NULL
            ORDER BY i.embedding <=> '{vec}'::vector
            LIMIT 3
        """),
        {},
    )).fetchall()
    return [
        {"page": r.page_num, "description": r.description,
         "image_path": r.image_path, "score": float(r.score)}
        for r in rows
    ]


async def tool_get_history(db: AsyncSession, limit: int = 5) -> List[Dict]:
    """Récupère l'historique des interventions."""
    rows = (await db.execute(
        text("SELECT equipment, description, technician, date "
             "FROM interventions ORDER BY date DESC LIMIT :lim"),
        {"lim": limit},
    )).fetchall()
    return [
        {"equipment": r.equipment, "description": r.description,
         "technician": r.technician, "date": str(r.date)}
        for r in rows
    ]


# ── Appel LLM Ollama ──────────────────────────────────────────────────────────

async def _llm_chat(system: str, user: str) -> str:
    async with httpx.AsyncClient(timeout=300) as client:
        r = await client.post(
            f"{settings.ollama_base_url}/api/chat",
            json={
                "model": settings.llm_model,
                "messages": [
                    {"role": "system", "content": system},
                    {"role": "user",   "content": user},
                ],
                "stream": False,
            },
        )
        r.raise_for_status()
        return r.json()["message"]["content"]


# ── RAG agentique principal ───────────────────────────────────────────────────

async def agentic_rag_query(
    question: str,
    db: AsyncSession,
    doc_id: Optional[int] = None,
) -> Dict[str, Any]:
    """
    Pipeline RAG agentique :
      1. Exécute les 3 outils de recherche en séquence
      2. Construit le contexte enrichi
      3. Génère la réponse finale avec Qwen
    """
    # ── Appel des outils ─────────────────────────────────────────
    text_results  = await tool_search_manual(question, db)
    image_results = await tool_search_images(question, db)
    history       = await tool_get_history(db)

    # ── Construction du contexte ─────────────────────────────────
    ctx_parts: List[str] = []

    if text_results:
        ctx_parts.append("### Passages du manuel (texte)")
        for i, r in enumerate(text_results, 1):
            ctx_parts.append(f"[{i}] Page {r['page']} (pertinence={r['score']}) :\n{r['content']}")

    if image_results:
        ctx_parts.append("\n### Descriptions d'images")
        for r in image_results:
            ctx_parts.append(f"Page {r['page']} (pertinence={r['score']}) : {r['description']}")

    if history:
        ctx_parts.append("\n### Historique des interventions")
        for h in history:
            ctx_parts.append(
                f"- {h['date']} | Équipement : {h['equipment']} | "
                f"{h['description']} (Technicien : {h['technician']})"
            )

    context = "\n\n".join(ctx_parts) if ctx_parts else "Aucun contexte disponible."

    # ── Génération de la réponse ──────────────────────────────────
    system_prompt = (
        "Tu es MaintiDoc, un assistant expert destiné aux techniciens de maintenance industrielle. "
        "Tu réponds en français, de manière précise et technique. "
        "Tu bases tes réponses UNIQUEMENT sur le contexte fourni. "
        "Si l'information n'est pas dans le contexte, dis-le clairement. "
        "Cite toujours la page source lorsque tu mentionnes une information du manuel."
    )
    user_prompt = (
        f"Contexte disponible :\n{context}\n\n"
        f"Question du technicien :\n{question}\n\n"
        "Réponse :"
    )

    answer = await _llm_chat(system_prompt, user_prompt)

    return {
        "answer": answer,
        "sources": {
            "text_chunks": text_results[:3],
            "images": image_results,
            "history": history,
        },
    }


# ── Brouillon de ticket ───────────────────────────────────────────────────────

async def draft_ticket(question: str, context: str) -> Dict[str, Any]:
    """Génère un brouillon de ticket de maintenance structuré (JSON)."""
    prompt = f"""À partir de cette question et du contexte, génère un ticket de maintenance structuré.

Question : {question}
Contexte (extrait) : {context[:800]}

Réponds UNIQUEMENT avec un objet JSON valide, sans texte autour :
{{
  "title": "titre court du ticket",
  "description": "description détaillée du problème et des actions recommandées",
  "priority": "low | medium | high | critical",
  "equipment": "équipement concerné"
}}"""

    raw = await _llm_chat(
        "Tu es un assistant de maintenance industrielle. Génère du JSON valide uniquement.",
        prompt,
    )
    try:
        s, e = raw.find("{"), raw.rfind("}") + 1
        return json.loads(raw[s:e])
    except Exception:
        return {
            "title": f"Intervention : {question[:60]}",
            "description": raw.strip(),
            "priority": "medium",
            "equipment": "Non spécifié",
        }
