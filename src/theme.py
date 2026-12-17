"""Visual shell: global styling, page headers and the sidebar."""

import streamlit as st

CSS = """
<style>
:root {
    --ink: #0f172a;
    --muted: #64748b;
    --soft: #94a3b8;
    --primary: #4f46e5;
    --primary-2: #7c3aed;
    --accent: #06b6d4;
    --success: #16a34a;
    --danger: #e11d48;
    --warning: #d97706;
    --bg: #f4f6fc;
    --surface: #ffffff;
    --border: #e6e9f4;
    --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05), 0 2px 8px rgba(15, 23, 42, 0.04);
    --shadow-md: 0 10px 30px rgba(15, 23, 42, 0.08);
    --radius: 18px;
    --radius-sm: 12px;

    /* Aliases kept for the markup the pages already use. */
    --text: var(--ink);
    --text-muted: var(--muted);
    --primary-light: #eef2ff;
    --card: var(--surface);
}

html, body, .stApp, [data-testid="stAppViewContainer"] {
    font-family: "Inter", -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto,
        Helvetica, Arial, sans-serif;
    -webkit-font-smoothing: antialiased;
}

.stApp, [data-testid="stAppViewContainer"] {
    background:
        radial-gradient(900px 420px at 10% -10%, rgba(199, 210, 254, 0.55), transparent 65%),
        radial-gradient(820px 420px at 100% 0%, rgba(221, 214, 254, 0.50), transparent 60%),
        var(--bg);
    color: var(--ink);
}

[data-testid="stHeader"], [data-testid="stMain"] { background: transparent; }
[data-testid="stDecoration"] {
    background: linear-gradient(90deg, var(--primary), var(--primary-2), var(--accent));
    height: 3px;
}

.main .block-container {
    max-width: 980px;
    padding-top: 1.75rem;
    padding-bottom: 2rem;
}

h1, h2, h3, h4 { color: var(--ink); font-weight: 700; letter-spacing: -0.01em; }
h1 { font-size: 1.75rem; }
h2 { font-size: 1.35rem; }
h3 { font-size: 1.1rem; }

/* --- Hero ---------------------------------------------------------------- */
.hero { padding: 0.25rem 0 1.35rem; }
.hero-eyebrow {
    display: inline-flex;
    align-items: center;
    gap: 0.45rem;
    padding: 0.28rem 0.65rem;
    border-radius: 999px;
    background: rgba(79, 70, 229, 0.08);
    border: 1px solid rgba(79, 70, 229, 0.16);
    color: var(--primary);
    font-size: 0.7rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
}
.hero-dot {
    width: 6px;
    height: 6px;
    border-radius: 50%;
    background: #22c55e;
    box-shadow: 0 0 0 3px rgba(34, 197, 94, 0.18);
}
.hero-title {
    margin: 0.7rem 0 0.45rem;
    font-size: 2.1rem;
    line-height: 1.15;
    font-weight: 800;
    letter-spacing: -0.025em;
    background: linear-gradient(115deg, #0f172a 25%, var(--primary) 70%, var(--primary-2));
    -webkit-background-clip: text;
    background-clip: text;
    color: transparent;
}
.hero-sub { margin: 0; max-width: 62ch; color: var(--muted); font-size: 0.95rem; }

/* --- Cards / containers -------------------------------------------------- */
/* Only the keyed card containers are styled: every Streamlit block shares the
   border-wrapper test id, so styling it globally would box the whole page. */
.st-key-upload_card, .st-key-documents_card, .st-key-empty_card {
    background: var(--surface);
    border-radius: var(--radius) !important;
    border-color: var(--border) !important;
    box-shadow: var(--shadow-sm);
    padding: 1.1rem 1.25rem;
}

.card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1.35rem;
    box-shadow: var(--shadow-sm);
    margin-bottom: 1rem;
}
.card-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 0.75rem;
    margin-bottom: 0.9rem;
}
.card-title { font-size: 0.98rem; font-weight: 700; color: var(--ink); }
.stat-badge {
    display: inline-flex;
    align-items: center;
    gap: 0.35rem;
    padding: 0.25rem 0.65rem;
    border-radius: 999px;
    background: var(--primary-light);
    border: 1px solid #e0e7ff;
    color: var(--primary);
    font-size: 0.72rem;
    font-weight: 700;
}
.divider { height: 1px; background: var(--border); margin: 1.25rem 0; }

/* --- Buttons ------------------------------------------------------------- */
.stButton > button, .stDownloadButton > button, .stFormSubmitButton > button {
    border-radius: var(--radius-sm);
    border: 1px solid var(--border);
    background: var(--surface);
    color: var(--ink);
    font-weight: 600;
    padding: 0.55rem 1rem;
    box-shadow: var(--shadow-sm);
    transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease,
        color 0.15s ease, background 0.15s ease;
}
.stButton > button:hover, .stDownloadButton > button:hover {
    border-color: #c7d2fe;
    background: #f8faff;
    color: var(--primary);
    transform: translateY(-1px);
}
.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, var(--primary), var(--primary-2));
    border-color: transparent;
    color: #ffffff;
    box-shadow: 0 8px 20px rgba(79, 70, 229, 0.28);
}
.stButton > button[kind="primary"]:hover {
    color: #ffffff;
    box-shadow: 0 12px 26px rgba(79, 70, 229, 0.36);
}
.stButton > button:focus-visible { outline: 3px solid rgba(79, 70, 229, 0.25); outline-offset: 2px; }

/* --- Inputs -------------------------------------------------------------- */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stNumberInput > div > div > input {
    border-radius: var(--radius-sm) !important;
    background: var(--surface) !important;
    color: var(--ink) !important;
}
[data-baseweb="input"], [data-baseweb="textarea"], [data-baseweb="select"] > div {
    border-radius: var(--radius-sm) !important;
    border-color: var(--border) !important;
    background: var(--surface) !important;
}
[data-baseweb="input"]:focus-within, [data-baseweb="textarea"]:focus-within,
[data-baseweb="select"] > div:focus-within {
    border-color: #a5b4fc !important;
    box-shadow: 0 0 0 4px rgba(79, 70, 229, 0.12) !important;
}
input[type="checkbox"] { accent-color: var(--primary); }
[data-testid="stSlider"] [role="slider"] { background: var(--primary) !important; }
[data-testid="stWidgetLabel"] p { font-weight: 600; color: var(--ink); }

/* --- File uploader ------------------------------------------------------- */
[data-testid="stFileUploaderDropzone"], [data-testid="stFileUploadDropzone"] {
    border: 1.5px dashed #c7d2fe !important;
    border-radius: 16px !important;
    background: linear-gradient(180deg, #fbfcff, #f4f6ff) !important;
    padding: 1.6rem !important;
    transition: border-color 0.15s ease, background 0.15s ease;
}
[data-testid="stFileUploaderDropzone"]:hover, [data-testid="stFileUploadDropzone"]:hover {
    border-color: var(--primary) !important;
    background: #eef2ff !important;
}
[data-testid="stFileUploaderDropzoneInstructions"] span { color: var(--muted); }

/* --- Chat ---------------------------------------------------------------- */
[data-testid="stChatMessage"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: var(--radius);
    padding: 1rem 1.15rem;
    box-shadow: var(--shadow-sm);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"]) {
    background: linear-gradient(135deg, var(--primary), var(--primary-2));
    border-color: transparent;
    box-shadow: 0 12px 28px rgba(79, 70, 229, 0.22);
}
[data-testid="stChatMessage"]:has([data-testid="stChatMessageAvatarUser"])
    [data-testid="stMarkdownContainer"] :is(p, li, strong, em, a, span) {
    color: #ffffff;
}
[data-testid="stChatMessageAvatarUser"], [data-testid="stChatMessageAvatarAssistant"] {
    border-radius: 12px;
}

[data-testid="stBottom"], [data-testid="stBottom"] > div { background: transparent; }
[data-testid="stChatInput"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 16px;
    box-shadow: var(--shadow-md);
}
[data-testid="stChatInput"]:focus-within {
    border-color: #c7d2fe;
    box-shadow: 0 0 0 4px rgba(79, 70, 229, 0.12), var(--shadow-md);
}
[data-testid="stChatInput"] textarea { color: var(--ink); }
[data-testid="stChatInputSubmitButton"] {
    background: linear-gradient(135deg, var(--primary), var(--primary-2));
    color: #ffffff;
    border-radius: 10px;
}

.empty-chat {
    margin: 1.25rem 0;
    padding: 2.25rem 1.5rem;
    text-align: center;
    background: linear-gradient(180deg, rgba(255, 255, 255, 0.9), rgba(248, 250, 255, 0.9));
    border: 1px dashed #dbe1f2;
    border-radius: var(--radius);
}
.empty-chat-mark {
    width: 52px;
    height: 52px;
    margin: 0 auto 0.9rem;
    border-radius: 16px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, #eef2ff, #f5f3ff);
    border: 1px solid #e0e7ff;
    color: var(--primary);
    font-size: 1.4rem;
}
.empty-chat h3 { margin: 0 0 0.35rem; font-size: 1.05rem; }
.empty-chat p { margin: 0; color: var(--muted); font-size: 0.9rem; }

/* --- Expander ------------------------------------------------------------ */
[data-testid="stExpander"] {
    background: var(--surface);
    border: 1px solid var(--border) !important;
    border-radius: 16px;
    box-shadow: var(--shadow-sm);
    overflow: hidden;
}
[data-testid="stExpander"] summary { font-weight: 600; color: var(--ink); }
[data-testid="stExpander"] summary:hover { color: var(--primary); }

/* --- Sidebar ------------------------------------------------------------- */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #ffffff 0%, #f7f8fe 100%);
    border-right: 1px solid var(--border);
}
[data-testid="stSidebarUserContent"] { padding-top: 0.5rem; }
[data-testid="stSidebarNav"] { padding: 0 0.75rem 0.5rem; }
[data-testid="stSidebarNav"] ul { display: flex; flex-direction: column; gap: 0.3rem; }
[data-testid="stSidebarNav"] a, [data-testid="stSidebarNavLink"] {
    border-radius: var(--radius-sm);
    padding: 0.55rem 0.7rem !important;
    color: var(--muted);
    font-weight: 600;
    font-size: 0.9rem;
    transition: background 0.15s ease, color 0.15s ease, box-shadow 0.15s ease;
}
[data-testid="stSidebarNav"] a:hover, [data-testid="stSidebarNavLink"]:hover {
    background: #eef2ff;
    color: var(--primary);
}
[data-testid="stSidebarNav"] a[aria-current="page"],
[data-testid="stSidebarNavLink"][aria-current="page"] {
    background: linear-gradient(90deg, #eef2ff, #f5f3ff);
    color: var(--primary);
    box-shadow: inset 0 0 0 1px #e0e7ff;
}

.brand { display: flex; align-items: center; gap: 0.75rem; padding: 0.35rem 0.25rem 0.85rem; }
.brand-name { font-size: 1.08rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1.1; }
.brand-tag { margin-top: 0.15rem; font-size: 0.72rem; color: var(--muted); }
.brand-fallback {
    width: 44px; height: 44px; border-radius: 14px;
    display: flex; align-items: center; justify-content: center;
    background: linear-gradient(135deg, #eef2ff, #f5f3ff);
    border: 1px solid #e0e7ff; font-size: 1.2rem;
}

.sidebar-section { padding: 0.9rem 0; border-bottom: 1px solid var(--border); }
.sidebar-section:last-child { border-bottom: none; }
.sidebar-label {
    display: block;
    margin-bottom: 0.5rem;
    font-size: 0.68rem;
    font-weight: 700;
    letter-spacing: 0.09em;
    text-transform: uppercase;
    color: var(--muted);
}
.sidebar-chips { display: flex; flex-wrap: wrap; gap: 0.35rem; }
.sidebar-chip {
    padding: 0.22rem 0.55rem;
    border-radius: 999px;
    background: var(--surface);
    border: 1px solid var(--border);
    color: var(--muted);
    font-size: 0.68rem;
    font-weight: 600;
}

[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-radius: 14px;
    padding: 0.6rem 0.7rem;
    box-shadow: var(--shadow-sm);
}
[data-testid="stMetricValue"] { font-size: 1.35rem; font-weight: 800; line-height: 1.1; }
[data-testid="stMetricLabel"] {
    font-size: 0.66rem;
    font-weight: 700;
    letter-spacing: 0.08em;
    text-transform: uppercase;
    color: var(--muted);
}

.sidebar-footer { margin-top: 1.5rem; text-align: center; color: var(--soft); font-size: 0.72rem; }

/* --- Feedback ------------------------------------------------------------ */
.toast-success, .toast-error, .toast-warning {
    border-radius: var(--radius-sm);
    padding: 0.75rem 1rem;
    margin-bottom: 1rem;
    font-size: 0.88rem;
    font-weight: 500;
    box-shadow: var(--shadow-sm);
}
.toast-success { background: #f0fdf4; color: #166534; border: 1px solid #bbf7d0; border-left: 3px solid var(--success); }
.toast-error { background: #fff1f2; color: #9f1239; border: 1px solid #fecdd3; border-left: 3px solid var(--danger); }
.toast-warning { background: #fffbeb; color: #92400e; border: 1px solid #fde68a; border-left: 3px solid var(--warning); }

.empty-state { text-align: center; padding: 2.5rem 1.5rem; color: var(--muted); }
.empty-state-icon { font-size: 2.6rem; margin-bottom: 0.9rem; opacity: 0.6; }

.doc-row { display: flex; align-items: center; gap: 0.75rem; padding: 0.7rem 0; }
.doc-icon {
    width: 40px;
    height: 40px;
    flex: 0 0 40px;
    border-radius: 12px;
    display: flex;
    align-items: center;
    justify-content: center;
    background: linear-gradient(135deg, #eef2ff, #f5f3ff);
    border: 1px solid #e0e7ff;
    font-size: 1.05rem;
}
.doc-name { font-weight: 600; color: var(--ink); font-size: 0.92rem; word-break: break-word; }
.doc-sub { font-size: 0.76rem; color: var(--muted); margin-top: 0.1rem; }

.danger-zone { border-color: var(--danger) !important; background: #fff1f2 !important; }
.danger-zone .stButton > button { color: var(--danger); border-color: #fecdd3; }

/* --- Scrollbars & motion ------------------------------------------------- */
::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-thumb { background: #d6dbea; border-radius: 999px; border: 3px solid transparent; background-clip: content-box; }
::-webkit-scrollbar-thumb:hover { background: #c3cbe0; background-clip: content-box; }

@media (prefers-reduced-motion: no-preference) {
    .hero, .empty-chat { animation: rise 0.4s ease both; }
    @keyframes rise {
        from { opacity: 0; transform: translateY(6px); }
        to { opacity: 1; transform: translateY(0); }
    }
}

@media (max-width: 640px) {
    .main .block-container { padding-left: 1rem; padding-right: 1rem; padding-top: 1.25rem; }
    .hero-title { font-size: 1.65rem; }
    .card { padding: 1rem; }
    [data-testid="stChatMessage"] { padding: 0.85rem 0.95rem; }
}
</style>
"""


def apply_theme() -> None:
    st.markdown(CSS, unsafe_allow_html=True)


def render_page_header(title: str, subtitle: str, eyebrow: str = "Docly") -> None:
    st.markdown(
        f"""
        <div class="hero">
            <span class="hero-eyebrow"><span class="hero-dot"></span>{eyebrow}</span>
            <h1 class="hero-title">{title}</h1>
            <p class="hero-sub">{subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_sidebar() -> None:
    with st.sidebar:
        logo_col, name_col = st.columns([1, 3], gap="small")
        with logo_col:
            try:
                st.image("images/docly_logo.png", width=44)
            except Exception:
                st.markdown('<div class="brand-fallback">📄</div>', unsafe_allow_html=True)
        with name_col:
            st.markdown(
                """
                <div class="brand-name">Docly</div>
                <div class="brand-tag">Private document AI</div>
                """,
                unsafe_allow_html=True,
            )

        st.markdown('<div class="divider" style="margin: 0.25rem 0 0.75rem;"></div>', unsafe_allow_html=True)

        st.markdown('<div class="sidebar-section">', unsafe_allow_html=True)
        st.markdown('<span class="sidebar-label">Knowledge base</span>', unsafe_allow_html=True)

        col1, col2 = st.columns(2)
        with col1:
            st.metric("Documents", st.session_state.get("doc_count", 0))
        with col2:
            st.metric("Messages", len(st.session_state.get("chat_history", [])))

        st.markdown(
            """
            <div class="sidebar-chips" style="margin-top: 0.6rem;">
                <span class="sidebar-chip">Hybrid search</span>
                <span class="sidebar-chip">Local LLM</span>
                <span class="sidebar-chip">No cloud</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown(
            '<div class="sidebar-footer">© 2025 Docly · runs entirely on this machine</div>',
            unsafe_allow_html=True,
        )


def show_toast(message, type="success"):
    st.markdown(f'<div class="toast-{type}">{message}</div>', unsafe_allow_html=True)


def render_empty_state(icon, title, description, action_label=None, action_callback=None):
    st.markdown(
        f"""
        <div class="empty-state">
            <div class="empty-state-icon">{icon}</div>
            <h3 style="margin: 0 0 0.5rem; color: var(--ink);">{title}</h3>
            <p style="margin: 0; color: var(--muted);">{description}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )
    if action_label and action_callback:
        if st.button(action_label, use_container_width=True):
            action_callback()
