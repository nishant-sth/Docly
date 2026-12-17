import streamlit as st

from src.ingestion import list_documents
from src.theme import apply_theme, render_sidebar
from src.utils import setup_logging

setup_logging()

st.set_page_config(
    page_title="Docly - Your Private Local AI Document Assistant",
    page_icon="images/docly_logo.png",
    layout="wide",
    initial_sidebar_state="expanded",
)

apply_theme()

# The sidebar shows the live document count, so it is read once per rerun.
try:
    st.session_state["doc_count"] = len(list_documents())
except Exception:
    if "doc_count" not in st.session_state:
        st.session_state["doc_count"] = 0

render_sidebar()

chat_page = st.Page("pages/chatbot.py", title="Chat", icon="💬")
upload_page = st.Page("pages/upload_document.py", title="Upload Documents", icon="📤")

st.navigation([chat_page, upload_page]).run()
