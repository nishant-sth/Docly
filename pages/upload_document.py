"""Upload page: index PDFs into OpenSearch and manage what is indexed."""

import logging
import os

import streamlit as st

from src.chunking import chunk_pages
from src.constants import UPLOAD_DIR
from src.embeddings import embed_texts, get_embedding_model
from src.ingestion import (
    bulk_index_documents,
    create_index,
    delete_document,
    find_document_by_sha256,
    list_documents,
)
from src.ocr import extract_pages
from src.opensearch import get_opensearch_client
from src.theme import render_page_header
from src.utils import setup_logging, sha256_bytes

setup_logging()
logger = logging.getLogger(__name__)


def save_uploaded_file(uploaded_file) -> str:
    os.makedirs(UPLOAD_DIR, exist_ok=True)
    path = os.path.join(UPLOAD_DIR, uploaded_file.name)
    with open(path, "wb") as file_handle:
        file_handle.write(uploaded_file.getbuffer())
    return path


def index_uploaded_file(uploaded_file, client) -> int:
    """Save, extract, chunk, embed and index one PDF. Returns the chunk count."""
    data = uploaded_file.getvalue()
    path = save_uploaded_file(uploaded_file)
    pages = extract_pages(path)
    if not any(page.strip() for page in pages):
        raise ValueError("no text could be extracted from this PDF")
    chunks = chunk_pages(pages, get_embedding_model().tokenizer)
    embeddings = embed_texts([chunk.text for chunk in chunks])
    return bulk_index_documents(
        chunks, embeddings, uploaded_file.name, sha256_bytes(data), client=client
    )


def render_flash() -> None:
    message = st.session_state.pop("flash", None)
    if message:
        st.markdown(f'<div class="toast-success">{message}</div>', unsafe_allow_html=True)


def render_upload_page() -> None:
    render_page_header(
        "Your knowledge base",
        "Upload PDFs to index them for hybrid search. Each chunk keeps its page, "
        "so every answer can be traced back to the source.",
        "Documents",
    )
    render_flash()

    try:
        client = get_opensearch_client()
        create_index(client)
    except Exception as exc:
        logger.error("OpenSearch unavailable: %s", exc)
        st.error("Cannot connect to OpenSearch. Is it running on localhost:9200?")
        st.stop()

    if not st.session_state.get("models_ready"):
        with st.spinner("Loading embedding model..."):
            get_embedding_model()
        st.session_state["models_ready"] = True

    documents = list_documents(client)

    # --- Add new documents -------------------------------------------------
    with st.container(border=True, key="upload_card"):
        st.markdown(
            '<div class="card-header"><span class="card-title">Add new documents</span>'
            '<span class="stat-badge">PDF</span></div>',
            unsafe_allow_html=True,
        )
        uploaded_files = st.file_uploader(
            "Drag and drop PDF files here, or click to browse",
            type="pdf",
            accept_multiple_files=True,
            label_visibility="collapsed",
        )

    if uploaded_files:
        existing = {document["name"] for document in documents}
        indexed = 0
        for uploaded_file in uploaded_files:
            if uploaded_file.name in existing:
                st.warning(f"{uploaded_file.name} is already indexed. Delete it first to replace it.")
                continue
            duplicate_of = find_document_by_sha256(sha256_bytes(uploaded_file.getvalue()), client)
            if duplicate_of:
                st.warning(
                    f"{uploaded_file.name} has the same content as {duplicate_of}, "
                    "which is already indexed."
                )
                continue
            with st.spinner(f"Indexing {uploaded_file.name}..."):
                try:
                    index_uploaded_file(uploaded_file, client)
                except Exception as exc:
                    logger.error("Indexing %s failed: %s", uploaded_file.name, exc)
                    st.error(f"Could not index {uploaded_file.name}: {exc}")
                    continue
            indexed += 1
            logger.info("Indexed %s", uploaded_file.name)

        if indexed:
            st.session_state["flash"] = f"Indexed {indexed} document(s)."
            st.rerun()

    # --- Documents already in the index -----------------------------------
    if not documents:
        with st.container(border=True, key="empty_card"):
            st.markdown(
                """
                <div class="empty-state">
                    <div class="empty-state-icon">📄</div>
                    <h3 style="margin: 0 0 0.5rem; color: var(--ink);">No documents yet</h3>
                    <p style="margin: 0; color: var(--muted);">Upload your first PDF to start building your knowledge base</p>
                </div>
                """,
                unsafe_allow_html=True,
            )
        return

    with st.container(border=True, key="documents_card"):
        st.markdown(
            '<div class="card-header"><span class="card-title">Your documents</span>'
            f'<span class="stat-badge">{len(documents)} indexed</span></div>',
            unsafe_allow_html=True,
        )

        for position, document in enumerate(documents):
            name = document["name"]
            col1, col2 = st.columns([5, 1])
            with col1:
                st.markdown(
                    f"""
                    <div class="doc-row">
                        <div class="doc-icon">📄</div>
                        <div>
                            <div class="doc-name">{name}</div>
                            <div class="doc-sub">{document['chunks']:,} chunks · page-aware</div>
                        </div>
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            with col2:
                if st.button("Delete", key=f"delete_{position}_{name}", type="secondary", use_container_width=True):
                    delete_document(name, client=client)
                    path = os.path.join(UPLOAD_DIR, name)
                    if os.path.exists(path):
                        os.remove(path)
                    st.session_state["flash"] = f"Deleted {name}."
                    st.rerun()

            if position < len(documents) - 1:
                st.markdown('<div class="divider" style="margin: 0;"></div>', unsafe_allow_html=True)


render_upload_page()
