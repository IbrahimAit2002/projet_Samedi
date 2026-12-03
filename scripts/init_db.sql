-- ════════════════════════════════════════════════
--  MaintiDoc — Initialisation PostgreSQL + pgvector
-- ════════════════════════════════════════════════

CREATE EXTENSION IF NOT EXISTS vector;

-- Documents indexés
CREATE TABLE IF NOT EXISTS documents (
    id          SERIAL PRIMARY KEY,
    filename    TEXT        NOT NULL,
    file_path   TEXT        NOT NULL,
    total_pages INTEGER,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Chunks texte avec vecteurs (nomic-embed-text → 768 dim)
CREATE TABLE IF NOT EXISTS chunks (
    id          SERIAL  PRIMARY KEY,
    doc_id      INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    page_num    INTEGER,
    chunk_index INTEGER,
    content     TEXT    NOT NULL,
    embedding   VECTOR(768),
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Images extraites avec description CLIP/LLM
CREATE TABLE IF NOT EXISTS images (
    id          SERIAL  PRIMARY KEY,
    doc_id      INTEGER REFERENCES documents(id) ON DELETE CASCADE,
    page_num    INTEGER,
    image_index INTEGER,
    image_path  TEXT,
    description TEXT,
    embedding   VECTOR(768),
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Tickets de maintenance (soumis à validation humaine)
CREATE TABLE IF NOT EXISTS tickets (
    id             SERIAL PRIMARY KEY,
    title          TEXT   NOT NULL,
    description    TEXT   NOT NULL,
    priority       TEXT   DEFAULT 'medium',
    status         TEXT   DEFAULT 'pending',
    source_query   TEXT,
    source_context TEXT,
    created_at     TIMESTAMPTZ DEFAULT NOW()
);

-- Historique des interventions
CREATE TABLE IF NOT EXISTS interventions (
    id          SERIAL PRIMARY KEY,
    equipment   TEXT,
    description TEXT NOT NULL,
    technician  TEXT,
    date        TIMESTAMPTZ DEFAULT NOW(),
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

-- Index IVFFLAT pour la recherche vectorielle rapide
CREATE INDEX IF NOT EXISTS idx_chunks_emb
    ON chunks USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);

CREATE INDEX IF NOT EXISTS idx_images_emb
    ON images USING ivfflat (embedding vector_cosine_ops) WITH (lists = 50);
