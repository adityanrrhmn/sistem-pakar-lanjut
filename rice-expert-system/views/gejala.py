"""Halaman 2: Pemeriksaan Gejala (form terstruktur + foto)."""
import hashlib
import time

import pandas as pd
import streamlit as st

from data.mock_data import (
    AUTO_DETEKSI_FORM, BAGIAN_TANAMAN, DISCLAIMER, FASE_PERTUMBUHAN,
    GEJALA_SPESIFIK, HAMA_OPSI,
)
from services import inference_engine as engine
from services import vision_service
from styles import badge, card

DEFAULT = {
    "g_hst": 30, "g_fase": FASE_PERTUMBUHAN[0], "g_bagian": [], "g_gejala": [], "g_hama": "Tidak Terlihat",
}


def _init() -> None:
    for k, v in DEFAULT.items():
        st.session_state.setdefault(k, v)
    st.session_state.setdefault("g_hasil", None)
    st.session_state.setdefault("g_foto", None)


def _reset() -> None:
    """Callback tombol Reset (dijalankan sebelum widget dibuat ulang)."""
    for k, v in DEFAULT.items():
        st.session_state[k] = v
    st.session_state["g_hasil"] = None
    st.session_state["g_foto"] = None
    for k in ("gejala_upload", "gejala_camera", "g_deteksi_info"):
        st.session_state.pop(k, None)


def _modul_foto() -> None:
    with st.expander("📷 Foto Tanaman (opsional)", expanded=True):
        tab_up, tab_cam = st.tabs(["Unggah Foto", "Ambil Foto"])
        with tab_up:
            f = st.file_uploader("Pilih foto daun/tanaman dari galeri", type=["jpg", "jpeg", "png"], key="gejala_upload")
        with tab_cam:
            c = st.camera_input("Ambil foto langsung melalui kamera HP / Laptop", key="gejala_camera")
        sumber = f or c
        if sumber is not None:
            st.session_state["g_foto"] = {"bytes": sumber.getvalue(), "nama": getattr(sumber, "name", "kamera.jpg")}
        foto = st.session_state["g_foto"]
        if foto:
            c1, c2 = st.columns([1, 2])
            c1.image(foto["bytes"], caption=foto["nama"], width="stretch")
            with c2:
                if st.button("🤖 Deteksi Otomatis dari Foto", type="primary", key="btn_auto"):
                    with st.spinner("🔍 Menganalisis pola visual daun padi dengan model Computer Vision..."):
                        time.sleep(1.0)
                        hasil = vision_service.analisis_gambar(foto["bytes"], foto["nama"])
                    isi = AUTO_DETEKSI_FORM[hasil["kunci"]]
                    st.session_state["g_gejala"] = list(isi["gejala"])
                    st.session_state["g_bagian"] = list(isi["bagian"])
                    st.session_state["g_fase"] = isi["fase"]
                    st.session_state["g_hst"] = isi["hst"]
                    st.session_state["g_deteksi_info"] = vision_service.teks_deteksi(hasil)
                    st.rerun()
                if st.session_state.get("g_deteksi_info"):
                    st.success(st.session_state["g_deteksi_info"] + " — formulir telah terisi otomatis, silakan periksa kembali.")


def render() -> None:
    _init()
    st.markdown(
        '<div class="rx-hero"><h2>📋 Pemeriksaan Gejala</h2>'
        '<p>Isi formulir terstruktur di bawah, atau unggah foto agar gejala terisi otomatis.</p></div>',
        unsafe_allow_html=True,
    )
    _modul_foto()

    st.markdown("### Data Tanaman & Gejala")
    c1, c2 = st.columns(2)
    c1.number_input("Umur Tanaman (HST - Hari Setelah Tanam)", min_value=15, max_value=100, step=1, key="g_hst")
    c2.selectbox("Fase Pertumbuhan", FASE_PERTUMBUHAN, key="g_fase")
    st.multiselect("Bagian Tanaman Terdampak", BAGIAN_TANAMAN, key="g_bagian")
    st.multiselect("Gejala Spesifik", GEJALA_SPESIFIK, key="g_gejala")
    st.radio("Keberadaan Hama/Organisme", HAMA_OPSI, key="g_hama", horizontal=True)

    b1, b2, _ = st.columns([1.5, 1.2, 3])
    if b1.button("🔍 Analisis Gejala Lengkap", type="primary"):
        if not st.session_state["g_gejala"] and st.session_state["g_hama"] == "Tidak Terlihat":
            st.warning("Pilih minimal satu gejala atau hama agar analisis dapat dilakukan.")
        else:
            st.session_state["g_hasil"] = engine.skor_gejala(
                st.session_state["g_gejala"], st.session_state["g_bagian"], st.session_state["g_hama"]
            )
    b2.button("🔄 Reset Formulir", on_click=_reset)

    hasil = st.session_state["g_hasil"]
    if hasil:
        st.markdown("### Hasil Analisis")
        atas = hasil[0]
        card(
            f'<div class="rx-disclaimer">{DISCLAIMER}</div>'
            f'<h4>Kecocokan tertinggi: {atas["penyakit"]} — {atas["persen"]}%</h4>'
            f'{badge(engine.label_kecocokan(atas["persen"]), "hijau" if atas["persen"] >= 70 else "kuning")} '
            f'<p style="margin-top:10px"><b>Aksi segera:</b> {atas["aksi"]}</p>',
            "rx-card-accent",
        )
        df = pd.DataFrame([
            {"Penyakit / Hama": r["penyakit"], "Rule ID": r["rule_id"], "Kecocokan Aturan (%)": r["persen"],
             "Tingkat": engine.label_kecocokan(r["persen"]), "Gejala Cocok": r["gejala_cocok"]}
            for r in hasil
        ])
        st.dataframe(
            df, hide_index=True, width="stretch",
            column_config={"Kecocokan Aturan (%)": st.column_config.ProgressColumn(
                "Kecocokan Aturan (%)", min_value=0, max_value=100, format="%d%%")},
        )
        st.markdown("**Rekomendasi aksi per kandidat:**")
        for r in hasil[:3]:
            if r["persen"] > 0:
                st.markdown(f"- **{r['penyakit']}** ({r['persen']}%): {r['aksi']}")
