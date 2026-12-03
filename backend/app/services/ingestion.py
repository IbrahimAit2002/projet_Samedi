"""
app/services/ingestion.py
─────────────────────────
Pipeline d'ingestion d'un PDF (Étape 1) :
  1. Extraction du texte page par page (PyMuPDF)
  2. Découpage en chunks (sliding-window)
  3. Extraction des images (PyMuPDF → PNG)
  4. Description des images via le LLM multimodal (Qwen)
  5. Génération des embeddings (nomic-embed-text via Ollama)
  6. Stockage dans PostgreSQL + pgvector
"""
import base64
import logging
from pathlib import Path
from typing import List

import fitz          # PyMuPDF
import httpx
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.database import Document, Chunk, ImageRecord

logger = logging.getLogger(__name__)

EMBED_DIM = 768      # nomic-embed-text


# ── Helpers Ollama ────────────────────────────────────────────────────────────

async def _embed(text: str) -> List[float]:
    """Appelle l'API embeddings d'Ollama."""
    async with httpx.AsyncClient(timeout=120) as client:
        r = await client.post(
            f"{settings.ollama_base_url}/api/embeddings",
            json={"model": settings.embed_model, "prompt": text},
        )
        r.raise_for_status()
        return r.json()["embedding"]


async def _describe_image(image_bytes: bytes) -> str:
    """Génère une description textuelle d'une image via le LLM vision."""
    b64 = base64.b64encode(image_bytes).decode()
    prompt = (
        "Tu es un expert en maintenance industrielle. "
        "Décris précisément cette image technique : composants visibles, "
        "voyants, indicateurs, schémas ou tout élément pertinent pour un technicien. "
        "Réponds en français, de façon concise et factuelle."
    )
    try:
        async with httpx.AsyncClient(timeout=180) as client:
            r = await client.post(
                f"{settings.ollama_base_url}/api/generate",
                json={
                    "model": settings.llm_model,
                    "prompt": prompt,
                    "images": [b64],
                    "stream": False,
                },
            )
            if r.status_code == 200:
                return r.json().get("response", "").strip() or _fallback_desc()
    except Exception as exc:
        logger.warning("Vision LLM indisponible : %s", exc)
    return _fallback_desc()


def _fallback_desc() -> str:
    return "Image technique extraite du document de maintenance."


# ── Chunker ───────────────────────────────────────────────────────────────────

def _chunk_text(text: str, size: int, overlap: int) -> List[str]:
    """Découpage par mots avec fenêtre glissante."""
    words = text.split()
    chunks, start = [], 0
    while start < len(words):
        chunk = " ".join(words[start: start + size])
        if chunk.strip():
            chunks.append(chunk)
        start += size - overlap
    return chunks


# ── Pipeline principal ────────────────────────────────────────────────────────

async def ingest_pdf(file_path: str, filename: str, db: AsyncSession) -> Document:
    """
    Ingestion complète d'un PDF.
    Retourne l'objet Document créé en base.
    """
    logger.info("Début ingestion : %s", filename)
    img_dir = Path(settings.upload_dir) / "images"
    img_dir.mkdir(parents=True, exist_ok=True)

    pdf = fitz.open(file_path)
    total_pages = len(pdf)

    # ── Enregistrement du document ────────────────────────────────
    doc = Document(filename=filename, file_path=file_path, total_pages=total_pages)
    db.add(doc)
    await db.flush()   # obtenir doc.id
    doc_id = doc.id
    logger.info("Document enregistré (id=%d, pages=%d)", doc_id, total_pages)

    # ── Traitement page par page ──────────────────────────────────
    for page_idx in range(total_pages):
        page = pdf[page_idx]
        page_num = page_idx + 1
        logger.info("  Page %d/%d", page_num, total_pages)

        # 1. Texte → chunks → embeddings
        raw_text = page.get_text("text").strip()
        if raw_text:
            chunks = _chunk_text(raw_text, settings.chunk_size, settings.chunk_overlap)
            for idx, chunk_text in enumerate(chunks):
                try:
                    emb = await _embed(chunk_text)
                except Exception as exc:
                    logger.warning("Embedding chunk échoué : %s", exc)
                    emb = None
                db.add(Chunk(
                    doc_id=doc_id,
                    page_num=page_num,
                    chunk_index=idx,
                    content=chunk_text,
                    embedding=emb,
                ))

        # 2. Images → description → embedding
        for img_idx, img_info in enumerate(page.get_images(full=True)):
            xref = img_info[0]
            try:
                base_img  = pdf.extract_image(xref)
                img_bytes = base_img["image"]
                ext       = base_img.get("ext", "png")

                # Sauvegarde fichier image
                img_path = img_dir / f"doc{doc_id}_p{page_num}_i{img_idx}.{ext}"
                img_path.write_bytes(img_bytes)

                # Description LLM
                description = await _describe_image(img_bytes)

                # Embedding de la description
                try:
                    emb = await _embed(description)
                except Exception as exc:
                    logger.warning("Embedding image échoué : %s", exc)
                    emb = None

                db.add(ImageRecord(
                    doc_id=doc_id,
                    page_num=page_num,
                    image_index=img_idx,
                    image_path=str(img_path),
                    description=description,
                    embedding=emb,
                ))
            except Exception as exc:
                logger.warning("Extraction image échouée (p%d i%d) : %s",
                               page_num, img_idx, exc)

    await db.commit()
    await db.refresh(doc)
    logger.info("Ingestion terminée : doc_id=%d", doc_id)
    return doc
