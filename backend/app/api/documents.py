"""
app/api/documents.py — Upload + indexation de PDFs
"""
import shutil
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import get_db, Document
from app.services.ingestion import ingest_pdf

router = APIRouter()


@router.post("/upload", summary="Uploader et indexer un PDF")
async def upload_pdf(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    if not file.filename.lower().endswith(".pdf"):
        raise HTTPException(400, "Seuls les fichiers PDF sont acceptés.")

    dest = Path(settings.upload_dir) / file.filename
    dest.parent.mkdir(parents=True, exist_ok=True)
    with dest.open("wb") as f:
        shutil.copyfileobj(file.file, f)

    # Indexation en arrière-plan (peut prendre plusieurs minutes)
    background_tasks.add_task(ingest_pdf, str(dest), file.filename, db)

    return {
        "message": f"Fichier '{file.filename}' reçu. Indexation en cours en arrière-plan.",
        "filename": file.filename,
    }


@router.get("/", summary="Lister les documents indexés")
async def list_documents(db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).order_by(Document.created_at.desc()))
    return [
        {"id": d.id, "filename": d.filename,
         "total_pages": d.total_pages, "created_at": str(d.created_at)}
        for d in result.scalars().all()
    ]


@router.delete("/{doc_id}", summary="Supprimer un document et ses vecteurs")
async def delete_document(doc_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(Document).where(Document.id == doc_id))
    doc = result.scalar_one_or_none()
    if not doc:
        raise HTTPException(404, "Document introuvable.")
    try:
        Path(doc.file_path).unlink(missing_ok=True)
    except Exception:
        pass
    await db.delete(doc)
    await db.commit()
    return {"message": f"Document {doc_id} supprimé."}
