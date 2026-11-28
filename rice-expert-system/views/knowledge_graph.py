"""Halaman 3: Knowledge Graph (kartu entitas + tabel triplet + inspector)."""
import pandas as pd
import streamlit as st

from data.mock_data import KATEGORI_ENTITAS
from services import graphdb_service
from styles import badge, card, kv_rows

LABEL_BADGE = {"penyakit": "Penyakit", "hama": "Hama / Vektor", "gejala": "Gejala Visual", "tindakan": "Tindakan"}


def render() -> None:
    st.markdown(
        '<div class="rx-hero"><h2>🕸️ Knowledge Graph</h2>'
        '<p>Jelajahi entitas ontologi padi dan relasi semantik (subjek – predikat – objek).</p></div>',
        unsafe_allow_html=True,
    )
    kategori = st.radio("Filter Kategori Entitas", KATEGORI_ENTITAS, horizontal=True, key="kg_kategori")
    entitas = graphdb_service.daftar_entitas(kategori)

    st.markdown(f"### Kartu Entitas Ontologi ({len(entitas)})")
    for i in range(0, len(entitas), 3):
        cols = st.columns(3)
        for col, e in zip(cols, entitas[i:i + 3]):
            with col:
                card(
                    f'{badge(LABEL_BADGE[e["badge"]], e["badge"])}'
                    f'<h4 style="margin-top:8px">{e["nama"]}</h4>'
                    f'<p style="font-size:.88rem;color:#64748B;margin:0">{e["ringkas"]}</p>'
                )

    st.markdown("### Tabel Relasi Semantik (Knowledge Triplets)")
    triplets = graphdb_service.daftar_triplet(kategori)
    df = pd.DataFrame(
        [{"Subjek": s, "Predikat": f"── {p} ──>", "Objek": o} for s, p, o, _ in triplets]
    )
    if df.empty:
        st.info("Tidak ada relasi untuk kategori ini.")
    else:
        st.dataframe(df, hide_index=True, width="stretch")

    st.markdown("### Detail Inspector")
    if entitas:
        nama = st.selectbox("Pilih entitas untuk melihat detail", [e["nama"] for e in entitas], key="kg_pilih")
        e = next(x for x in entitas if x["nama"] == nama)
        with st.expander(f"🔎 Detail: {e['nama']}", expanded=True):
            card(
                f'{badge(LABEL_BADGE[e["badge"]], e["badge"])}<h4 style="margin-top:8px">{e["nama"]}</h4>'
                + kv_rows([
                    ("Definisi Ilmiah", e["definisi"]),
                    ("Taksonomi", e["taksonomi"]),
                    ("Pola Visual", e["pola_visual"]),
                    ("Rule Basis Data", f'<code>{e["rule"]}</code>'),
                    ("Referensi", e["referensi"]),
                ]),
                "rx-card-accent",
            )
            relasi = [(s, p, o) for s, p, o, _ in graphdb_service.daftar_triplet("Semua") if e["nama"] in (s, o)]
            if relasi:
                st.markdown("**Relasi terkait:**")
                for s, p, o in relasi:
                    st.markdown(f"- `{s}` ── *{p}* ──> `{o}`")
