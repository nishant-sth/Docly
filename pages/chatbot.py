"""Chat page: settings, streaming answers and chat history."""

import logging

import streamlit as st

from src.constants import OLLAMA_MODEL, RERANK_CANDIDATES
from src.embeddings import get_embedding_model
from src.ingestion import create_index
from src.llm import ensure_model_available, stream_answer
from src.opensearch import get_opensearch_client
from src.theme import render_page_header
from src.utils import setup_logging

setup_logging()
logger = logging.getLogger(__name__)


def init_state() -> None:
    if "use_rag" not in st.session_state:
        st.session_state["use_rag"] = True
    if "top_k" not in st.session_state:
        st.session_state["top_k"] = 5
    if "temperature" not in st.session_state:
        st.session_state["temperature"] = 0.7
    if "use_rerank" not in st.session_state:
        st.session_state["use_rerank"] = True
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []


def render_settings() -> None:
    with st.expander("⚙️ Settings", expanded=False):
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.session_state["use_rag"] = st.checkbox(
                "Enable RAG (Document Search)",
                value=st.session_state["use_rag"],
                help="Search your uploaded documents for relevant context",
            )
        with col2:
            st.session_state["top_k"] = st.number_input(
                "Context Results",
                min_value=1,
                max_value=10,
                value=st.session_state["top_k"],
                step=1,
                help="How many document chunks are sent to the model",
            )
        with col3:
            st.session_state["temperature"] = st.slider(
                "Temperature",
                min_value=0.0,
                max_value=1.0,
                value=st.session_state["temperature"],
                step=0.1,
                help="Higher = more creative, lower = more focused",
            )
        with col4:
            st.session_state["use_rerank"] = st.checkbox(
                "Rerank results",
                value=st.session_state["use_rerank"],
                help=f"Re-score the top {RERANK_CANDIDATES} candidates with a cross-encoder and keep the best matches",
            )

        if st.session_state["chat_history"] and st.button("Clear Conversation", use_container_width=True):
            st.session_state["chat_history"] = []
            st.rerun()


def render_chatbot_page() -> None:
    render_page_header(
        "Chat with your documents",
        "Ask anything about the PDFs in your knowledge base. Answers are grounded in "
        "the passages retrieved for each question, and nothing leaves this machine.",
        "Private · Local · Grounded",
    )

    init_state()
    render_settings()

    try:
        client = get_opensearch_client()
        create_index(client)
    except Exception as exc:
        logger.error("OpenSearch unavailable: %s", exc)
        st.error("Cannot connect to OpenSearch. Is it running on localhost:9200?")
        st.stop()

    if not st.session_state.get("models_ready"):
        with st.spinner("Loading models..."):
            get_embedding_model()
            ensure_model_available(OLLAMA_MODEL)
        st.session_state["models_ready"] = True

    if not st.session_state["chat_history"]:
        st.markdown(
            """
            <div class="empty-chat">
                <div class="empty-chat-mark">✦</div>
                <h3>Your documents are ready</h3>
                <p>Ask a question below — the answer will cite the pages it came from.</p>
            </div>
            """,
            unsafe_allow_html=True,
        )

    for message in st.session_state["chat_history"]:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    prompt = st.chat_input("Ask a question...")
    if not prompt:
        return

    with st.chat_message("user"):
        st.markdown(prompt)

    # History is captured before the new question is added: the question is
    # passed to the model separately as the final user turn.
    history = st.session_state["chat_history"][-10:]
    st.session_state["chat_history"].append({"role": "user", "content": prompt})
    logger.info("User question received")

    with st.chat_message("assistant"):
        placeholder = st.empty()
        answer = ""
        try:
            for token in stream_answer(
                prompt,
                use_rag=st.session_state["use_rag"],
                top_k=int(st.session_state["top_k"]),
                temperature=st.session_state["temperature"],
                history=history,
                use_rerank=st.session_state["use_rerank"],
            ):
                answer += token
                placeholder.markdown(answer + "▌")
            placeholder.markdown(answer)
        except Exception as exc:
            logger.error("Generation failed: %s", exc)
            answer = "Could not reach the language model. Check that Ollama is running and the model is available."
            placeholder.error(answer)

    st.session_state["chat_history"].append({"role": "assistant", "content": answer})
    logger.info("Answer displayed")


render_chatbot_page()
