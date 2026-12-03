"""
app/api/interventions.py — Historique des interventions
"""
from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db, Intervention

router = APIRouter()


class InterventionCreate(BaseModel):
    equipment: Optional[str] = None
    description: str
    technician: Optional[str] = None


@router.post("/", summary="Enregistrer une intervention")
async def log_intervention(req: InterventionCreate, db: AsyncSession = Depends(get_db)):
    intv = Intervention(**req.model_dump())
    db.add(intv)
    await db.commit()
    await db.refresh(intv)
    return {"id": intv.id, "description": intv.description}


@router.get("/", summary="Lister l'historique des interventions")
async def list_interventions(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Intervention).order_by(Intervention.date.desc())
    )
    return [
        {"id": i.id, "equipment": i.equipment, "description": i.description,
         "technician": i.technician, "date": str(i.date)}
        for i in result.scalars().all()
    ]
