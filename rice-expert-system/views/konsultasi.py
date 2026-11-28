"""Halaman 1: Konsultasi Mandiri (chat multimodal + WHY / WHY NOT + PHT)."""
import hashlib
import time

import streamlit as st

from data.mock_data import (
    ALTERNATIF_DEFISIENSI, DISCLAIMER, PANDUAN_PERIKSA_RUMPUN, SCENARIOS,
    STARTER_PROMPTS, WELCOME_MESSAGE,
)
from services import inference_engine as engine
from services import llm_service, vision_service
from styles import badge, card, daftar_html, kv_rows


def _state() -> dict:
    if "konsul" not in st.session_state:
        st.session_state.konsul = {
            "riwayat": [],       # [(role, teks)]
            "skenario": None,    # kunci skenario aktif
            "tahap": "awal",     # awal | konfirmasi | hasil
            "ada_gambar": False,
            "gambar": None,      # {"bytes", "nama", "hash", "deteksi"}
            "why_not": None,     # None | ya | tidak | belum
        }
    return st.session_state.konsul


def _mulai(kunci: str, teks_user: str, ada_gambar: bool = False) -> None:
    s = _state()
    s["riwayat"].append(("user", teks_user))
    s["skenario"] = kunci
    s["ada_gambar"] = ada_gambar
    s["why_not"] = None
    s["tahap"] = "konfirmasi"
    s["riwayat"].append(("assistant", SCENARIOS[kunci]["penjelasan_petani"]))


def _tambah_riwayat(role: str, teks: str) -> None:
    _state()["riwayat"].append((role, teks))


# ---------------------------------------------------------------- input media
def _panel_media() -> None:
    s = _state()
    with st.expander("📷 Tambahkan foto daun/tanaman (opsional)", expanded=s["gambar"] is None and not s["riwayat"]):
        tab_up, tab_cam = st.tabs(["Unggah Foto", "Ambil Foto"])
        with tab_up:
            f = st.file_uploader("Pilih foto daun/tanaman dari galeri", type=["jpg", "jpeg", "png"], key="konsul_upload")
        with tab_cam:
            c = st.camera_input("Ambil foto langsung melalui kamera HP / Laptop", key="konsul_camera")
        sumber = f or c
        if sumber is not None:
            data = sumber.getvalue()
            h = hashlib.md5(data).hexdigest()
            if s["gambar"] is None or s["gambar"]["hash"] != h:
                with st.spinner("🔍 Menganalisis pola visual daun padi dengan model Computer Vision..."):
                    time.sleep(1.0)
                    hasil = vision_service.analisis_gambar(data, getattr(sumber, "name", ""))
                s["gambar"] = {"bytes": data, "nama": getattr(sumber, "name", "kamera.jpg"), "hash": h, "deteksi": hasil}

    g = s["gambar"]
    if g:
        col1, col2 = st.columns([1, 2])
        with col1:
            st.image(g["bytes"], caption=g["nama"], width="stretch")
        with col2:
            d = g["deteksi"]
            card(
                f'<h4>Hasil Analisis Visual</h4>{badge(vision_service.teks_deteksi(d), "hijau")}'
                f'<p style="margin-top:10px;font-size:.88rem;color:#64748B">Provider: {d["provider"]} '
                f'(simulasi). Hasil ini akan mengisi entitas terdeteksi pada langkah konfirmasi.</p>',
                "rx-card-accent",
            )
            b1, b2 = st.columns(2)
            if b1.button("🔍 Diagnosa dari Foto Ini", type="primary", key="btn_diag_foto"):
                _mulai(d["kunci"], "📷 [Foto dikirim] " + vision_service.teks_deteksi(d), ada_gambar=True)
                st.rerun()
            if b2.button("🗑️ Hapus Foto", key="btn_hapus_foto"):
                s["gambar"] = None
                st.session_state.pop("konsul_upload", None)
                st.session_state.pop("konsul_camera", None)
                st.rerun()


# ----------------------------------------------------------------- komponen hasil
def _kartu_konfirmasi(kunci: str) -> None:
    s = _state()
    ent = engine.bangun_entitas(kunci, s["ada_gambar"])
    if s["ada_gambar"] and s["gambar"]:
        ent["gejala"] = f'{ent["gejala"]} ({vision_service.teks_deteksi(s["gambar"]["deteksi"])})'
    st.markdown("**Berikut informasi yang berhasil dipahami sistem:**")
    card(
        kv_rows([
            ("Sumber Input", ent["sumber"]),
            ("Jenis Permintaan", ent["jenis_permintaan"]),
            ("Gejala Terdeteksi", ent["gejala"]),
            ("Kondisi Tanaman", ent["kondisi"]),
            ("Objek Terindikasi", ent["objek"]),
        ]),
        "rx-card-accent",
    )
    c1, c2, _ = st.columns([1.6, 1.3, 2])
    if c1.button("✅ Konfirmasi & Lanjutkan Diagnosa", type="primary", key="btn_konfirmasi"):
        s["tahap"] = "hasil"
        _tambah_riwayat("assistant", "Terima kasih, informasi sudah dikonfirmasi. Berikut hasil diagnosa sistem.")
        st.rerun()
    if c2.button("✏️ Koreksi Informasi", key="btn_koreksi"):
        s["tahap"] = "awal"
        s["skenario"] = None
        _tambah_riwayat("assistant", "Baik, silakan ceritakan ulang gejalanya atau pilih salah satu contoh di bawah.")
        st.rerun()


def _kartu_diagnosis(kunci: str) -> None:
    sc = SCENARIOS[kunci]
    s = _state()
    if sc["jenis"] == "penyakit":
        status = sc["status"] if s["why_not"] != "ya" else "Terverifikasi (Vektor/Faktor Pendukung Dikonfirmasi Lapangan)"
        if s["why_not"] == "tidak" and kunci == "tungro":
            status = "Dugaan Melemah (Vektor Tidak Ditemukan)"
        baris = [
            ("Penyakit", sc["nama_lengkap"]),
            ("Penyebab", sc["penyebab"]),
            ("Vektor Penyebab", sc["vektor"]),
            ("Status", badge(status, "hijau" if s["why_not"] != "tidak" else "kuning")),
            ("Kode Aturan (Rule ID)", f"<code>{sc['rule_id']}</code>"),
            ("Sumber Referensi", sc["referensi"]),
        ]
    else:
        baris = [
            ("Hama", sc["nama_lengkap"]),
            ("Peran", sc["penyebab"]),
            ("Status", badge(sc["status"], "hijau")),
            ("Kode Aturan (Rule ID)", f"<code>{sc['rule_id']}</code>"),
            ("Sumber Referensi", sc["referensi"]),
        ]
    card(f'<div class="rx-disclaimer">{DISCLAIMER}</div><h4>Hasil Diagnosis</h4>' + kv_rows(baris), "rx-card-accent")


def _panel_why(kunci: str) -> None:
    sc = SCENARIOS[kunci]
    with st.expander("🔍 Mengapa sistem memberikan hasil ini? (Explainability / WHY)"):
        html = ""
        for i, (judul, isi) in enumerate(sc["why"], 1):
            html += (
                f'<div class="rx-step"><div class="rx-step-num">{i}</div>'
                f'<div><b>{judul}</b><br><code>{isi}</code></div></div>'
            )
        html += (
            f'<div class="rx-step rx-step-final"><div class="rx-step-num">✔</div>'
            f'<div>Kesimpulan Akhir: {sc["kesimpulan"]}</div></div>'
        )
        st.markdown(html, unsafe_allow_html=True)
        st.caption(f"Referensi: {sc['referensi']}")


def _panel_why_not(kunci: str) -> None:
    sc = SCENARIOS[kunci]
    s = _state()
    if sc["jenis"] != "penyakit":
        return
    jawab = s["why_not"]
    if jawab in (None, "belum"):
        card(
            f'<h4>⚠️ Informasi belum lengkap (WHY NOT)</h4>'
            f'<p>Diagnosis belum dapat disimpulkan secara pasti karena sistem membutuhkan konfirmasi fisik lapangan:</p>'
            f'<p><b>{sc["why_not_pertanyaan"]}</b></p>',
            "rx-card-warn",
        )
        pilihan = {
            "ya": "🔘 Ya, ada banyak wereng hijau" if kunci == "tungro" else "🔘 Ya, sesuai kondisi tersebut",
            "tidak": "🔘 Tidak ada sama sekali",
            "belum": "🔘 Belum memeriksa rumpun",
        }
        cols = st.columns(3)
        for col, (k, label) in zip(cols, pilihan.items()):
            if col.button(label, key=f"wn_{k}"):
                s["why_not"] = k
                st.rerun()
    if jawab == "belum":
        st.info("**Panduan memeriksa pangkal rumpun padi:**\n\n" + "\n".join(f"{i}. {t}" for i, t in enumerate(PANDUAN_PERIKSA_RUMPUN, 1)))
    elif jawab == "ya":
        st.success(f"Terima kasih. Dengan konfirmasi ini, aturan **{sc['rule_id']}** terpenuhi dan diagnosis menjadi **{sc['kesimpulan']}**.")
    elif jawab == "tidak":
        if kunci == "tungro":
            alt = ALTERNATIF_DEFISIENSI
            card(
                f'<h4>🌿 {alt["nama"]} <code>{alt["rule_id"]}</code></h4><p>{alt["penjelasan"]}</p>'
                f'<b>Ciri membedakan</b>{daftar_html(alt["ciri"])}<b style="display:block;margin-top:8px">Tindakan</b>{daftar_html(alt["tindakan"])}',
                "rx-card-muted",
            )
        else:
            st.warning("Faktor pendukung tidak ditemukan, sehingga diagnosis tetap bersifat dugaan. Disarankan konsultasi dengan penyuluh pertanian setempat.")


def _panel_pht(kunci: str) -> None:
    pht = SCENARIOS[kunci]["pht"]
    st.markdown("### 🌱 Rekomendasi Pengendalian Hama Terpadu (PHT)")
    c1, c2, c3 = st.columns(3)
    for col, judul, ikon, kunci_p in [
        (c1, "Kultur Teknis", "🚜", "kultur_teknis"),
        (c2, "Pengendalian Hayati", "🕷️", "hayati"),
        (c3, "Tindakan Kuratif", "💊", "kuratif"),
    ]:
        with col:
            card(f'<div class="rx-pillar-title">{ikon} {judul}</div>{daftar_html(pht[kunci_p])}')


def _selamat_datang() -> None:
    card(f'<h4>👋 {WELCOME_MESSAGE}</h4>', "rx-card-accent")
    st.markdown("**Mulai cepat — pilih salah satu pertanyaan:**")
    cols = st.columns(2)
    for i, (teks, kunci) in enumerate(STARTER_PROMPTS):
        if cols[i % 2].button(teks, key=f"starter_{i}", width="stretch"):
            _mulai(kunci, teks)
            st.rerun()


# ------------------------------------------------------------------ halaman utama
def render() -> None:
    s = _state()
    st.markdown(
        '<div class="rx-hero"><h2>💬 Konsultasi Mandiri</h2>'
        '<p>Ceritakan gejala tanaman padi Anda lewat teks atau foto. Sistem akan membantu mendiagnosis dan memberi rekomendasi.</p></div>',
        unsafe_allow_html=True,
    )

    if not s["riwayat"]:
        _selamat_datang()

    for role, teks in s["riwayat"]:
        with st.chat_message(role, avatar="🧑‍🌾" if role == "user" else "🌾"):
            st.markdown(teks)

    kunci = s["skenario"]
    if s["tahap"] == "konfirmasi" and kunci:
        _kartu_konfirmasi(kunci)
    elif s["tahap"] == "hasil" and kunci:
        _kartu_diagnosis(kunci)
        _panel_why(kunci)
        _panel_why_not(kunci)
        _panel_pht(kunci)

    _panel_media()

    teks = st.chat_input("Tulis gejala atau pertanyaan Anda di sini...")
    if teks:
        kunci_baru = llm_service.deteksi_skenario(teks)
        if kunci_baru is None and s["gambar"]:
            kunci_baru = s["gambar"]["deteksi"]["kunci"]
        if kunci_baru is None:
            _tambah_riwayat("user", teks)
            _tambah_riwayat("assistant", llm_service.PESAN_TIDAK_PAHAM)
        else:
            _mulai(kunci_baru, teks, ada_gambar=bool(s["gambar"]) and kunci_baru != "wereng_hijau")
        st.rerun()
