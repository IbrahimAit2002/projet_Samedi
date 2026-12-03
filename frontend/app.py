"""
frontend/app.py — Interface Streamlit MaintiDoc (Étape 1)
══════════════════════════════════════════════════════════
Pages :
  🏠  Accueil
  📄  Upload PDF
  🔍  Interrogation RAG
  🎫  Tickets
  🔧  Interventions
"""
import os
import httpx
import streamlit as st

BACKEND = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(
    page_title="MaintiDoc",
    page_icon="🔧",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── CSS personnalisé ─────────────────────────────────────────────────────────
st.markdown("""
<style>
    .main-title  { font-size:2.4rem; font-weight:700; color:#1a73e8; }
    .sub-title   { font-size:1.1rem; color:#555; margin-bottom:1.5rem; }
    .answer-box  { background:#f0f7ff; border-left:4px solid #1a73e8;
                   padding:1rem 1.2rem; border-radius:6px; }
    .source-card { background:#fafafa; border:1px solid #e0e0e0;
                   border-radius:6px; padding:.7rem 1rem; margin-bottom:.5rem; }
    .priority-high     { color:#d32f2f; font-weight:bold; }
    .priority-medium   { color:#f57c00; font-weight:bold; }
    .priority-low      { color:#388e3c; font-weight:bold; }
    .priority-critical { color:#880e4f; font-weight:bold; }
</style>
""", unsafe_allow_html=True)


# ── Sidebar ──────────────────────────────────────────────────────────────────
with st.sidebar:
    st.image("https://img.icons8.com/fluency/96/maintenance.png", width=64)
    st.markdown("## 🔧 MaintiDoc")
    st.caption("Assistant IA pour techniciens de maintenance")
    st.divider()
    page = st.radio(
        "Navigation",
        ["🏠 Accueil", "📄 Upload PDF", "🔍 Interrogation", "🎫 Tickets", "🔧 Interventions"],
        label_visibility="collapsed",
    )
    st.divider()

    # Statut backend
    try:
        r = httpx.get(f"{BACKEND}/health", timeout=3)
        if r.status_code == 200:
            st.success("✅ Backend connecté")
        else:
            st.error("❌ Backend KO")
    except Exception:
        st.warning("⚠️ Backend injoignable")


# ── Helpers API ──────────────────────────────────────────────────────────────

def api_get(path: str):
    r = httpx.get(f"{BACKEND}{path}", timeout=10)
    r.raise_for_status()
    return r.json()


def api_post(path: str, **kwargs):
    r = httpx.post(f"{BACKEND}{path}", timeout=300, **kwargs)
    r.raise_for_status()
    return r.json()


def priority_badge(p: str) -> str:
    colors = {"low": "🟢", "medium": "🟡", "high": "🔴", "critical": "🚨"}
    return colors.get(p, "⚪") + f" {p.upper()}"


# ════════════════════════════════════════════════════════════════════════════
# PAGE : ACCUEIL
# ════════════════════════════════════════════════════════════════════════════
if page == "🏠 Accueil":
    st.markdown('<div class="main-title">🔧 MaintiDoc</div>', unsafe_allow_html=True)
    st.markdown(
        '<div class="sub-title">Assistant IA documentaire pour techniciens de maintenance industrielle</div>',
        unsafe_allow_html=True,
    )

    col1, col2, col3 = st.columns(3)
    with col1:
        st.info("📄 **Upload PDF**\n\nChargez vos manuels techniques et procédures de maintenance.")
    with col2:
        st.info("🔍 **RAG Multimodal**\n\nInterrogez le document en langage naturel. Réponses sourcées avec numéro de page.")
    with col3:
        st.info("🎫 **Tickets**\n\nGénérez automatiquement des tickets de maintenance soumis à validation humaine.")

    st.divider()
    st.markdown("### 🏗️ Architecture — Étape 1 : RAG Agentique Multi Modal")
    st.code("""
  PDF  →  PyMuPDF (texte + images)
       →  LlamaIndex (chunking)
       →  nomic-embed-text (embeddings 768-dim)
       →  PostgreSQL + pgvector (stockage vectoriel)

  Question  →  Embedding de la requête
            →  Recherche cosinus (texte + images)
            →  Historique interventions
            →  Qwen 2.5:7b (Ollama) → Réponse sourcée
            →  Streamlit (UI)
    """, language="text")

    st.divider()
    # Stats rapides
    try:
        docs = api_get("/documents/")
        tickets = api_get("/tickets/")
        interventions = api_get("/interventions/")
        c1, c2, c3 = st.columns(3)
        c1.metric("📄 Documents indexés", len(docs))
        c2.metric("🎫 Tickets", len(tickets))
        c3.metric("🔧 Interventions", len(interventions))
    except Exception:
        st.warning("Impossible de récupérer les statistiques (backend indisponible).")


# ════════════════════════════════════════════════════════════════════════════
# PAGE : UPLOAD PDF
# ════════════════════════════════════════════════════════════════════════════
elif page == "📄 Upload PDF":
    st.header("📄 Upload & Indexation de PDF")
    st.markdown(
        "Chargez un PDF technique (manuel de maintenance, procédures, schémas). "
        "Le système va extraire le texte, les images et les tableaux, générer les "
        "embeddings et stocker tout dans pgvector."
    )

    # Documents existants
    st.subheader("Documents indexés")
    try:
        docs = api_get("/documents/")
        if docs:
            for d in docs:
                col_a, col_b, col_c = st.columns([4, 2, 1])
                with col_a:
                    st.write(f"📄 **{d['filename']}**")
                with col_b:
                    st.caption(f"{d.get('total_pages', '?')} pages | {d['created_at'][:10]}")
                with col_c:
                    if st.button("🗑️", key=f"del_{d['id']}", help="Supprimer"):
                        try:
                            httpx.delete(f"{BACKEND}/documents/{d['id']}", timeout=10)
                            st.rerun()
                        except Exception as exc:
                            st.error(str(exc))
        else:
            st.info("Aucun document indexé pour l'instant.")
    except Exception as exc:
        st.error(f"Erreur : {exc}")

    st.divider()
    st.subheader("📤 Uploader un nouveau PDF")
    uploaded = st.file_uploader("Choisir un fichier PDF", type=["pdf"])

    if uploaded:
        st.info(f"Fichier sélectionné : **{uploaded.name}** ({uploaded.size // 1024} Ko)")
        if st.button("🚀 Lancer l'indexation", type="primary"):
            with st.spinner("Upload en cours…"):
                try:
                    result = api_post(
                        "/documents/upload",
                        files={"file": (uploaded.name, uploaded.getvalue(), "application/pdf")},
                    )
                    st.success(result["message"])
                    st.info(
                        "⏳ L'indexation tourne en arrière-plan. "
                        "Revenez dans quelques minutes selon la taille du PDF."
                    )
                except Exception as exc:
                    st.error(f"Erreur lors de l'upload : {exc}")


# ════════════════════════════════════════════════════════════════════════════
# PAGE : INTERROGATION RAG
# ════════════════════════════════════════════════════════════════════════════
elif page == "🔍 Interrogation":
    st.header("🔍 Interrogation RAG Agentique")
    st.markdown(
        "Posez votre question en langage naturel. MaintiDoc consulte le manuel, "
        "les images et l'historique des interventions pour vous donner une réponse sourcée."
    )

    # Sélection du document
    try:
        docs = api_get("/documents/")
        doc_options = {f"{d['filename']} (id={d['id']})": d["id"] for d in docs}
    except Exception:
        doc_options = {}

    selected_doc = None
    if doc_options:
        choice = st.selectbox(
            "Document à interroger (optionnel — tous les docs si vide)",
            ["Tous les documents"] + list(doc_options.keys()),
        )
        if choice != "Tous les documents":
            selected_doc = doc_options[choice]
    else:
        st.warning("Aucun document indexé. Uploadez un PDF d'abord.")

    # Question
    question = st.text_area(
        "Votre question",
        placeholder="Ex: Que signifie le voyant orange sur le panneau de commande ? "
                    "Quelles sont les dernières interventions sur cet équipement ?",
        height=100,
    )

    if st.button("🔍 Interroger", type="primary", disabled=not question.strip()):
        with st.spinner("Recherche en cours… (peut prendre 20-60 s selon la taille du modèle)"):
            try:
                result = api_post(
                    "/query/",
                    json={"question": question, "doc_id": selected_doc},
                )

                # ── Réponse ──────────────────────────────────────────────
                st.markdown("### 💬 Réponse de MaintiDoc")
                st.markdown(
                    f'<div class="answer-box">{result["answer"]}</div>',
                    unsafe_allow_html=True,
                )

                # ── Sources ──────────────────────────────────────────────
                sources = result.get("sources", {})

                with st.expander("📚 Sources textuelles", expanded=False):
                    chunks = sources.get("text_chunks", [])
                    if chunks:
                        for c in chunks:
                            st.markdown(
                                f'<div class="source-card">'
                                f'<b>Page {c["page"]}</b> (pertinence: {c["score"]})<br>'
                                f'{c["content"][:300]}…</div>',
                                unsafe_allow_html=True,
                            )
                    else:
                        st.info("Aucune source textuelle trouvée.")

                with st.expander("🖼️ Sources images", expanded=False):
                    images = sources.get("images", [])
                    if images:
                        for img in images:
                            st.markdown(
                                f'<div class="source-card">'
                                f'<b>Page {img["page"]}</b> (pertinence: {img["score"]})<br>'
                                f'{img["description"]}</div>',
                                unsafe_allow_html=True,
                            )
                    else:
                        st.info("Aucune image pertinente trouvée.")

                with st.expander("🔧 Historique des interventions", expanded=False):
                    history = sources.get("history", [])
                    if history:
                        for h in history:
                            st.markdown(
                                f'<div class="source-card">'
                                f'<b>{h.get("date","")[:10]}</b> | '
                                f'Équipement : {h.get("equipment","N/A")} | '
                                f'{h.get("description","")} '
                                f'(Technicien : {h.get("technician","N/A")})</div>',
                                unsafe_allow_html=True,
                            )
                    else:
                        st.info("Aucune intervention enregistrée.")

                # ── Brouillon de ticket ──────────────────────────────────
                st.divider()
                st.markdown("### 🎫 Préparer un ticket de maintenance")
                if st.button("📝 Générer un brouillon de ticket"):
                    with st.spinner("Génération du ticket…"):
                        ctx_text = " ".join(
                            c["content"] for c in sources.get("text_chunks", [])[:2]
                        )
                        draft = api_post(
                            "/query/ticket-draft",
                            json={"question": question, "context": ctx_text},
                        )
                        st.session_state["draft_ticket"] = draft
                        st.session_state["draft_question"] = question

                if "draft_ticket" in st.session_state:
                    draft = st.session_state["draft_ticket"]
                    with st.form("ticket_form"):
                        st.subheader("Brouillon de ticket (vérification humaine requise)")
                        title   = st.text_input("Titre", value=draft.get("title", ""))
                        desc    = st.text_area("Description", value=draft.get("description", ""), height=120)
                        prio    = st.selectbox(
                            "Priorité",
                            ["low", "medium", "high", "critical"],
                            index=["low","medium","high","critical"].index(
                                draft.get("priority","medium")
                            ),
                        )
                        equip   = st.text_input("Équipement", value=draft.get("equipment",""))
                        submit  = st.form_submit_button("✅ Valider et créer le ticket", type="primary")

                        if submit:
                            payload = {
                                "title": title,
                                "description": desc,
                                "priority": prio,
                                "source_query": st.session_state.get("draft_question", ""),
                            }
                            try:
                                resp = api_post("/tickets/", json=payload)
                                st.success(f"Ticket #{resp['id']} créé avec succès !")
                                del st.session_state["draft_ticket"]
                            except Exception as exc:
                                st.error(str(exc))

            except Exception as exc:
                st.error(f"Erreur lors de la requête : {exc}")


# ════════════════════════════════════════════════════════════════════════════
# PAGE : TICKETS
# ════════════════════════════════════════════════════════════════════════════
elif page == "🎫 Tickets":
    st.header("🎫 Tickets de Maintenance")
    st.markdown("Tickets générés par l'IA et soumis à **validation humaine** avant traitement.")

    try:
        tickets = api_get("/tickets/")
        if not tickets:
            st.info("Aucun ticket pour l'instant.")
        else:
            # Filtres
            statuses = ["Tous"] + sorted({t["status"] for t in tickets})
            filt = st.selectbox("Filtrer par statut", statuses)
            filtered = tickets if filt == "Tous" else [t for t in tickets if t["status"] == filt]

            for t in filtered:
                with st.expander(
                    f"{priority_badge(t['priority'])}  #{t['id']} — {t['title']}", expanded=False
                ):
                    st.write(t["description"])
                    st.caption(f"Créé le {t['created_at'][:16]} | Statut : **{t['status']}**")
                    col1, col2 = st.columns(2)
                    with col1:
                        new_status = st.selectbox(
                            "Changer le statut",
                            ["pending", "in_progress", "resolved", "closed"],
                            index=["pending","in_progress","resolved","closed"].index(t["status"]),
                            key=f"status_{t['id']}",
                        )
                    with col2:
                        if st.button("💾 Mettre à jour", key=f"upd_{t['id']}"):
                            try:
                                httpx.patch(
                                    f"{BACKEND}/tickets/{t['id']}",
                                    json={"status": new_status},
                                    timeout=10,
                                )
                                st.rerun()
                            except Exception as exc:
                                st.error(str(exc))
    except Exception as exc:
        st.error(f"Erreur : {exc}")


# ════════════════════════════════════════════════════════════════════════════
# PAGE : INTERVENTIONS
# ════════════════════════════════════════════════════════════════════════════
elif page == "🔧 Interventions":
    st.header("🔧 Historique des Interventions")

    # Formulaire d'ajout
    with st.expander("➕ Ajouter une intervention", expanded=False):
        with st.form("intv_form"):
            equip = st.text_input("Équipement")
            desc  = st.text_area("Description de l'intervention")
            tech  = st.text_input("Technicien")
            if st.form_submit_button("✅ Enregistrer"):
                if desc.strip():
                    try:
                        api_post("/interventions/", json={
                            "equipment": equip, "description": desc, "technician": tech
                        })
                        st.success("Intervention enregistrée.")
                        st.rerun()
                    except Exception as exc:
                        st.error(str(exc))
                else:
                    st.warning("La description est obligatoire.")

    # Liste
    try:
        interventions = api_get("/interventions/")
        if not interventions:
            st.info("Aucune intervention enregistrée.")
        else:
            for i in interventions:
                st.markdown(
                    f'<div class="source-card">'
                    f'<b>{i.get("date","")[:10]}</b> | '
                    f'🔩 <b>{i.get("equipment","N/A")}</b><br>'
                    f'{i.get("description","")} '
                    f'<span style="color:#888">— Technicien : {i.get("technician","N/A")}</span>'
                    f'</div>',
                    unsafe_allow_html=True,
                )
    except Exception as exc:
        st.error(f"Erreur : {exc}")
