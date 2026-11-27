"""Rice Expert System (Sistem Pakar Padi) - entrypoint aplikasi.

Jalankan dengan:  streamlit run app.py
"""
import streamlit as st

st.set_page_config(page_title="Rice Expert System", page_icon="🌾", layout="wide")

from data.mock_data import STATUS_BADGES  # noqa: E402
from styles import inject_css  # noqa: E402
from views import gejala, knowledge_graph, konsultasi, tentang  # noqa: E402

MENU = {
    "💬 Konsultasi Mandiri": konsultasi.render,
    "📋 Pemeriksaan Gejala": gejala.render,
    "🕸️ Knowledge Graph": knowledge_graph.render,
    "ℹ️ Tentang Sistem": tentang.render,
}


def _konsultasi_baru() -> None:
    """Mereset seluruh sesi konsultasi (chat, foto, tahap)."""
    for k in ("konsul", "konsul_upload", "konsul_camera"):
        st.session_state.pop(k, None)
    st.session_state["menu"] = "💬 Konsultasi Mandiri"


def main() -> None:
    inject_css()
    with st.sidebar:
        st.markdown(
            '<div class="rx-brand"><span style="font-size:1.8rem">🌾</span>'
            '<span class="rx-brand-title">Rice Expert System</span></div>'
            '<div class="rx-brand-sub">Sistem Pakar Padi Cerdas</div>',
            unsafe_allow_html=True,
        )
        halaman = st.radio("Navigasi", list(MENU), key="menu", label_visibility="collapsed")
        st.button("+ Konsultasi Baru", on_click=_konsultasi_baru, width="stretch", type="primary")
        st.divider()
        html = "".join(
            f'<div class="rx-status"><span>{nama}</span><span>🟢 {status}</span></div>'
            for nama, status in STATUS_BADGES
        )
        st.markdown(html, unsafe_allow_html=True)
    MENU[halaman]()


main()
