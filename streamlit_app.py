"""Streamlit host for the CellScope AI defense presentation.

The presentation itself is a self-contained HTML page with real-time WebGL visuals.
This app gives it a home on Streamlit Cloud: a full-screen link, an inline viewer and
a download, so a reviewer can open it from any browser without cloning the repository.
"""

from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

ROOT = Path(__file__).parent
STATIC_NAME = "CellScope-AI-Presentation.html"
STATIC_FILE = ROOT / "static" / STATIC_NAME
FALLBACK_FILE = ROOT / "presentation" / "CellScope-AI-Presentation-Offline.html"
STATIC_URL = f"app/static/{STATIC_NAME}"

PLATFORM_URL = "https://cellscope-ai-gilt.vercel.app"
WORKSPACE_URL = "https://cellscope-ai-gilt.vercel.app/workspace"
REPO_URL = "https://github.com/rewanebrahembadr-cmyk/CellScope-AI"

st.set_page_config(
    page_title="CellScope AI — Final Presentation",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="collapsed",
)


@st.cache_data(show_spinner=False)
def load_presentation() -> str:
    """Read the standalone presentation, preferring the copy under static/."""
    for candidate in (STATIC_FILE, FALLBACK_FILE):
        if candidate.is_file():
            return candidate.read_text(encoding="utf-8")
    return ""


st.markdown(
    """
    <style>
      .block-container { padding-top: 2.2rem; padding-bottom: 2rem; max-width: 1500px; }
      #MainMenu, footer { visibility: hidden; }
      .cs-title { font-size: 2.6rem; font-weight: 600; letter-spacing: -0.02em; margin-bottom: .2rem; }
      .cs-sub { font-size: 1.1rem; color: #4a4f58; margin-bottom: .2rem; }
      .cs-note { font-size: .92rem; color: #6b7079; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.markdown('<div class="cs-title">CellScope AI</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="cs-sub">Intelligent Drug Discovery &amp; Target Prioritization</div>',
    unsafe_allow_html=True,
)
st.markdown(
    '<div class="cs-note">Helping researchers prioritize potential drug targets '
    "using cellular and molecular data · Digital Egypt Pioneers Initiative · "
    "final research project</div>",
    unsafe_allow_html=True,
)

st.write("")

deck = load_presentation()

col_open, col_download, col_platform, col_repo = st.columns([1.5, 1.3, 1.2, 1])

with col_open:
    st.link_button(
        "▶  Open the presentation full screen",
        STATIC_URL,
        type="primary",
        use_container_width=True,
    )
with col_download:
    st.download_button(
        "⤓  Download (works offline)",
        data=deck,
        file_name=STATIC_NAME,
        mime="text/html",
        use_container_width=True,
        disabled=not deck,
    )
with col_platform:
    st.link_button("Live platform  ↗", PLATFORM_URL, use_container_width=True)
with col_repo:
    st.link_button("GitHub  ↗", REPO_URL, use_container_width=True)

st.caption(
    "Use the full-screen link for the defense — keyboard navigation and the F key for "
    "full screen work best in their own tab. Navigate with → and ← (also Space, PageUp "
    "and PageDown); Home and End jump to the first and last scene."
)

st.divider()

if deck:
    components.html(deck, height=780, scrolling=False)
    st.caption(
        "Inline preview. Click inside it once before using the arrow keys. "
        "23 scenes with real-time WebGL visuals — a browser with WebGL enabled is required."
    )
else:
    st.error(
        "The presentation file was not found. Expected it at "
        f"`static/{STATIC_NAME}` or `presentation/CellScope-AI-Presentation-Offline.html`."
    )

st.divider()

left, right = st.columns(2)

with left:
    st.subheader("What the presentation covers")
    st.markdown(
        """
23 scenes, in order: the problem and what we built · inside the cell · the research
workflow · data collection, understanding and preprocessing · feature engineering ·
hyperparameter tuning · the three models (Chemical KNN, Molecular GNN, Adaptive Gated
Fusion) · evaluation · error analysis · explainable AI · experiment tracking · the
platform and its architecture · the live demo · a recorded walkthrough · limitations
and future work · achievements · the team.
        """
    )
    st.markdown(f"Research workspace: [{WORKSPACE_URL}]({WORKSPACE_URL})")

with right:
    st.subheader("How the results are reported")
    st.markdown(
        """
- Every number comes from the final master notebook, the final scientific report or the
  deployed platform.
- Macro AP is reported as **ranking quality**, not as accuracy.
- Reconstruction cosine is a **separate feature-recovery experiment** — not prediction
  accuracy and not target ranking.
- OpenPhenom is a pretrained feature extractor released by Recursion, used here as input
  and **not trained by this team**; its cosine retrieval appears only as a reference
  baseline.
- Illustrative 3D scenes and diagrams carry an on-screen marker.
- CellScope AI is a research prioritization tool, not an approved medical system.
        """
    )
