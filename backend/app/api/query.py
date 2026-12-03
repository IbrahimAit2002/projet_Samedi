"""
app/api/query.py — Endpoint RAG agentique
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.services.rag import agentic_rag_query, draft_ticket

router = APIRouter()


class QueryRequest(BaseModel):
    question: str
    doc_id: Optional[int] = None


class TicketDraftRequest(BaseModel):
    question: str
    context: str


@router.post("/", summary="Poser une question au RAG agentique")
async def query(req: QueryRequest, db: AsyncSession = Depends(get_db)):
    if not req.question.strip():
        raise HTTPException(400, "La question ne peut pas être vide.")
    return await agentic_rag_query(req.question, db, req.doc_id)


@router.post("/ticket-draft", summary="Générer un brouillon de ticket")
async def ticket_draft(req: TicketDraftRequest):
    return await draft_ticket(req.question, req.context)
