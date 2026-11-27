"""Halaman 4: Tentang Sistem (arsitektur & alur multimodal hybrid)."""
import streamlit as st

from config import config
from data.mock_data import ALUR_MULTIMODAL, DAFTAR_PUSTAKA
from styles import card, daftar_html


def render() -> None:
    st.markdown(
        '<div class="rx-hero"><h2>ℹ️ Tentang Sistem</h2>'
        '<p>Arsitektur sistem pakar multimodal hybrid: Vision AI + LLM + Knowledge Base berbasis aturan.</p></div>',
        unsafe_allow_html=True,
    )

    st.markdown("### Konsep Multimodal Hybrid")
    c1, c2, c3 = st.columns(3)
    with c1:
        card('<h4>👁️ Peran Vision AI</h4><p>Mengekstraksi fitur visual dari foto daun/tanaman padi '
             '(klasifikasi bercak dan diskolorisasi).</p>')
    with c2:
        card('<h4>💬 Peran LLM</h4><p>Bertindak sebagai <i>Natural Language Interface</i> yang mengolah teks '
             'percakapan dan menjembatani dialog ramah petani.</p>')
    with c3:
        card('<h4>⚖️ Peran Sistem Pakar</h4><p>Menjadi <i>Inference Engine</i> penentu keputusan berbasis aturan '
             'deterministik (<i>forward chaining</i>) dan ontologi, sehingga tidak ada halusinasi medis/pertanian.</p>',
             "rx-card-accent")

    st.markdown("### Diagram Alur Pemrosesan (Multimodal Flow)")
    html = '<div class="rx-flow">'
    for i, (ikon, teks) in enumerate(ALUR_MULTIMODAL):
        html += f'<div class="rx-flow-item"><span class="ico">{ikon}</span>{teks}</div>'
        if i < len(ALUR_MULTIMODAL) - 1:
            html += '<div class="rx-flow-arrow">➔</div>'
    html += "</div>"
    st.markdown(html, unsafe_allow_html=True)

    st.markdown("### Spesifikasi Metrik Evaluasi")
    card(daftar_html([
        "<b>Explainability</b>: setiap diagnosis disertai rantai penalaran (WHY) dan alasan penundaan (WHY NOT).",
        "<b>Keabsahan aturan</b>: setiap aturan memiliki Rule ID dan rujukan literatur resmi.",
        "<b>Transparansi sumber</b>: referensi BBPadi, Kementerian Pertanian RI, dan IRRI ditampilkan pada hasil.",
        "<b>Kehati-hatian</b>: seluruh hasil prototipe berlabel simulasi untuk keperluan demonstrasi akademis.",
    ]))

    st.markdown("### Status Konfigurasi")
    modus = "Simulasi (Mock)" if config.USE_MOCK_DATA else "Live (Produksi)"
    card(daftar_html([
        f"Mode: <b>{modus}</b> — lingkungan <code>{config.APP_ENV}</code>",
        f"Vision provider: <code>{config.VISION_MODEL_PROVIDER}</code>",
        f"Model LLM: <code>{config.LLM_MODEL_NAME}</code>",
        f"GraphDB endpoint: <code>{config.GRAPHDB_ENDPOINT}</code>",
    ]), "rx-card-muted")

    st.markdown("### Daftar Pustaka")
    card(daftar_html(DAFTAR_PUSTAKA))
