# app/core/database.py
import os
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession
from sqlalchemy.orm import sessionmaker, DeclarativeBase
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector

POSTGRES_HOST     = os.getenv("POSTGRES_HOST",     "localhost")
POSTGRES_PORT     = os.getenv("POSTGRES_PORT",     "5432")
POSTGRES_USER     = os.getenv("POSTGRES_USER",     "maintidoc")
POSTGRES_PASSWORD = os.getenv("POSTGRES_PASSWORD", "maintidoc123")
POSTGRES_DB       = os.getenv("POSTGRES_DB",       "maintidoc")

DATABASE_URL = (
    f"postgresql+asyncpg://{POSTGRES_USER}:{POSTGRES_PASSWORD}"
    f"@{POSTGRES_HOST}:{POSTGRES_PORT}/{POSTGRES_DB}"
)

engine = create_async_engine(DATABASE_URL, echo=False, pool_pre_ping=True)
AsyncSessionLocal = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


class Base(DeclarativeBase):
    pass


# ── Modèles SQLAlchemy ───────────────────────────────────────────────────────

class Document(Base):
    __tablename__ = "documents"
    id          = Column(Integer, primary_key=True)
    filename    = Column(String,  nullable=False)
    file_path   = Column(String,  nullable=False)
    total_pages = Column(Integer)
    created_at  = Column(DateTime(timezone=True), server_default=func.now())


class Chunk(Base):
    __tablename__ = "chunks"
    id          = Column(Integer, primary_key=True)
    doc_id      = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"))
    page_num    = Column(Integer)
    chunk_index = Column(Integer)
    content     = Column(Text, nullable=False)
    embedding   = Column(Vector(768))
    created_at  = Column(DateTime(timezone=True), server_default=func.now())


class ImageRecord(Base):
    __tablename__ = "images"
    id          = Column(Integer, primary_key=True)
    doc_id      = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"))
    page_num    = Column(Integer)
    image_index = Column(Integer)
    image_path  = Column(String)
    description = Column(Text)
    embedding   = Column(Vector(768))
    created_at  = Column(DateTime(timezone=True), server_default=func.now())


class Ticket(Base):
    __tablename__ = "tickets"
    id             = Column(Integer, primary_key=True)
    title          = Column(String, nullable=False)
    description    = Column(Text,   nullable=False)
    priority       = Column(String, default="medium")
    status         = Column(String, default="pending")
    source_query   = Column(Text)
    source_context = Column(Text)
    created_at     = Column(DateTime(timezone=True), server_default=func.now())


class Intervention(Base):
    __tablename__ = "interventions"
    id          = Column(Integer, primary_key=True)
    equipment   = Column(String)
    description = Column(Text, nullable=False)
    technician  = Column(String)
    date        = Column(DateTime(timezone=True), server_default=func.now())
    created_at  = Column(DateTime(timezone=True), server_default=func.now())


# ── Dépendance FastAPI ────────────────────────────────────────────────────────

async def get_db():
    async with AsyncSessionLocal() as session:
        yield session
