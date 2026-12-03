"""
app/api/tickets.py — Gestion des tickets de maintenance
"""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, Ticket

router = APIRouter()


class TicketCreate(BaseModel):
    title: str
    description: str
    priority: Optional[str] = "medium"
    source_query: Optional[str] = None
    source_context: Optional[str] = None


class TicketUpdate(BaseModel):
    status: Optional[str] = None
    priority: Optional[str] = None


@router.post("/", summary="Créer un ticket de maintenance")
async def create_ticket(req: TicketCreate, db: AsyncSession = Depends(get_db)):
    ticket = Ticket(**req.model_dump())
    db.add(ticket)
    await db.commit()
    await db.refresh(ticket)
    return {"id": ticket.id, "title": ticket.title, "status": ticket.status}


@router.get("/", summary="Lister tous les tickets")
async def list_tickets(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Ticket).order_by(Ticket.created_at.desc()))
    return [
        {"id": t.id, "title": t.title, "description": t.description,
         "priority": t.priority, "status": t.status, "created_at": str(t.created_at)}
        for t in result.scalars().all()
    ]


@router.patch("/{ticket_id}", summary="Mettre à jour un ticket")
async def update_ticket(
    ticket_id: int, req: TicketUpdate, db: AsyncSession = Depends(get_db)
):
    result = await db.execute(select(Ticket).where(Ticket.id == ticket_id))
    ticket = result.scalar_one_or_none()
    if not ticket:
        raise HTTPException(404, "Ticket introuvable.")
    if req.status:
        ticket.status = req.status
    if req.priority:
        ticket.priority = req.priority
    await db.commit()
    return {"id": ticket.id, "status": ticket.status, "priority": ticket.priority}
