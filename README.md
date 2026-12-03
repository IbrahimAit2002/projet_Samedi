# MaintiDoc — Étape 1 : RAG Agentique Multi Modal 🔧

Assistant IA documentaire pour techniciens de maintenance industrielle.  
Exploite des **manuels PDF** (texte + images + tableaux) pour répondre à des questions techniques avec des références vérifiables.

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    docker-compose.yml                   │
│                                                         │
│  ┌──────────────┐   ┌────────────────┐                  │
│  │  PostgreSQL  │   │    Ollama      │                  │
│  │  + pgvector  │   │  Qwen 2.5:7b   │                  │
│  │  port: 5432  │   │  nomic-embed   │                  │
│  └──────┬───────┘   └───────┬────────┘                  │
│         │                   │                           │
│  ┌──────▼───────────────────▼────────┐                  │
│  │       FastAPI Backend (:8000)     │                  │
│  │  • Ingestion PDF (PyMuPDF)        │                  │
│  │  • Embeddings → pgvector          │                  │
│  │  • RAG agentique (LangChain)      │                  │
│  │  • API REST (documents/query/     │                  │
│  │    tickets/interventions)         │                  │
│  └──────────────────┬────────────────┘                  │
│                     │                                   │
│  ┌──────────────────▼────────────────┐                  │
│  │    Streamlit Frontend (:8501)     │                  │
│  │  • Upload PDF                     │                  │
│  │  • Interrogation RAG              │                  │
│  │  • Tickets + Interventions        │                  │
│  └───────────────────────────────────┘                  │
└─────────────────────────────────────────────────────────┘
```

---

## 📁 Structure du projet

```
Projet_samedi/
├── docker-compose.yml          # Orchestration de tous les services
├── .env                        # Variables d'environnement
├── .gitignore
├── scripts/
│   └── init_db.sql             # Création des tables + extensions pgvector
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/
│       ├── main.py             # Point d'entrée FastAPI
│       ├── core/
│       │   ├── config.py       # Settings (pydantic-settings)
│       │   └── database.py     # Modèles SQLAlchemy + connexion async
│       ├── services/
│       │   ├── ingestion.py    # Pipeline PDF → pgvector
│       │   └── rag.py          # RAG agentique (outils + LLM)
│       └── api/
│           ├── documents.py    # POST/GET/DELETE /documents
│           ├── query.py        # POST /query  POST /query/ticket-draft
│           ├── tickets.py      # CRUD tickets
│           └── interventions.py# CRUD interventions
└── frontend/
    ├── Dockerfile
    ├── requirements.txt
    └── app.py                  # Interface Streamlit multi-pages
```

---

## 🚀 Lancement rapide

### Prérequis
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installé et démarré
- 16 Go RAM minimum (Qwen 7B)
- 20 Go d'espace disque

### 1. Démarrer tous les services

```bash
cd Projet_samedi
docker compose up --build
```

> **Première exécution** : le service `ollama-pull` télécharge automatiquement  
> `qwen2.5:7b` (~4 Go) et `nomic-embed-text` (~270 Mo). Cela peut prendre 10-20 min.

### 2. Accéder aux interfaces

| Service | URL | Description |
|---------|-----|-------------|
| 🌐 Streamlit UI | http://localhost:8501 | Interface principale |
| 📡 FastAPI Docs | http://localhost:8000/docs | API Swagger interactive |
| 🐘 PostgreSQL | localhost:5432 | Base de données |
| 🤖 Ollama | http://localhost:11434 | Serveur LLM |

### 3. Utilisation

1. **Uploader un PDF** → page "📄 Upload PDF" → choisir le fichier → "Lancer l'indexation"
2. **Poser une question** → page "🔍 Interrogation" → taper la question → "Interroger"
3. **Créer un ticket** → depuis la réponse RAG → "Générer un brouillon de ticket" → valider
4. **Historique** → page "🔧 Interventions" → ajouter les interventions passées

---

## 🔧 Services Docker

| Service | Image | Rôle |
|---------|-------|------|
| `postgres` | pgvector/pgvector:pg16 | Stockage vectoriel + métadonnées |
| `ollama` | ollama/ollama:latest | Serveur LLM (Qwen) + embeddings |
| `ollama-pull` | ollama/ollama:latest | Télécharge les modèles (1 seule fois) |
| `backend` | build local | API FastAPI (ingestion + RAG) |
| `frontend` | build local | Interface Streamlit |

---

## 🛑 Arrêt et nettoyage

```bash
# Arrêter les services (données conservées)
docker compose down

# Arrêter ET supprimer les volumes (données perdues !)
docker compose down -v

# Reconstruire après modification du code
docker compose up --build
```

---

## ⚙️ Configuration (.env)

| Variable | Défaut | Description |
|----------|--------|-------------|
| `POSTGRES_USER` | maintidoc | Utilisateur PostgreSQL |
| `POSTGRES_PASSWORD` | maintidoc123 | Mot de passe PostgreSQL |
| `POSTGRES_DB` | maintidoc | Base de données |
| `LLM_MODEL` | qwen2.5:7b | Modèle LLM Ollama |
| `EMBED_MODEL` | nomic-embed-text | Modèle d'embedding |
| `CHUNK_SIZE` | 512 | Taille des chunks (mots) |
| `CHUNK_OVERLAP` | 64 | Chevauchement des chunks |
| `TOP_K` | 5 | Nombre de chunks retournés |

---

## 🎓 Fonctionnalités (Étape 1)

| Point | Implémentation |
|-------|---------------|
| 1. Sélection du document | Upload PDF via Streamlit + API FastAPI |
| 2. Extraction & indexation | PyMuPDF + LlamaIndex + nomic-embed-text + pgvector |
| 3. Traitement des images | PyMuPDF → PNG + description LLM multimodal (Qwen vision) + embedding |
| 4. Question-réponse | Pipeline RAG → Qwen 2.5:7b via Ollama |
| 5. Interface utilisateur | Streamlit 5-pages (accueil, upload, RAG, tickets, interventions) |
| 6. Orchestration agentique | 3 outils (texte, images, historique) + LangChain + Qwen |

---

## 🐛 Dépannage

**Le modèle Ollama ne se télécharge pas**
```bash
docker compose logs ollama-pull
# Si timeout, relancer manuellement :
docker compose run --rm ollama-pull
```

**Le backend ne démarre pas**
```bash
docker compose logs backend
# Vérifier que postgres est healthy :
docker compose ps
```

**Réponse lente**
- Normal sans GPU : Qwen 7B prend 30-120s sur CPU
- Activer le GPU NVIDIA en décommentant la section `deploy` dans `docker-compose.yml`
