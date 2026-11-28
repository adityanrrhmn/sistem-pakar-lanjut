"""Gaya kustom (CSS) bertema SaaS pertanian modern: forest green & sage."""
import streamlit as st

CSS = """
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', 'Segoe UI', sans-serif; line-height: 1.6; color: #26332C; }
.stApp { background: #F8FAF7; }
.block-container { padding-top: 2rem; max-width: 1100px; }
h1, h2, h3, h4 { color: #245C45; font-weight: 700; letter-spacing: -0.01em; }

/* Sidebar */
section[data-testid="stSidebar"] { background: #FFFFFF; border-right: 1px solid #E2E8F0; }
.rx-brand { display:flex; align-items:center; gap:10px; padding: 4px 0 2px 0; }
.rx-brand-title { font-size: 1.15rem; font-weight: 700; color: #245C45; }
.rx-brand-sub { font-size: .82rem; color: #64748B; margin-bottom: 8px; }
.rx-status { display:flex; justify-content:space-between; align-items:center; font-size:.78rem; padding:5px 0; border-bottom:1px dashed #E2E8F0; }
.rx-status span:first-child { color:#64748B; }

/* Kartu */
.rx-card { background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; padding:18px 20px; margin:10px 0;
           box-shadow:0 1px 3px rgba(0,0,0,0.05); }
.rx-card h4 { margin:0 0 8px 0; }
.rx-card-accent { border-left:5px solid #245C45; }
.rx-card-warn { border-left:5px solid #E9B949; background:#FFFBEF; }
.rx-card-muted { background:#F1F5EF; }
.rx-hero { background:linear-gradient(135deg,#245C45 0%,#3B7A5E 100%); color:#fff; border-radius:14px; padding:22px 26px; margin-bottom:14px; }
.rx-hero h2, .rx-hero p { color:#fff; margin:0; }
.rx-hero p { opacity:.92; margin-top:6px; }
.rx-disclaimer { font-size:.78rem; color:#7A5B00; background:#FFF4CC; border-radius:8px; padding:4px 10px; display:inline-block; margin-bottom:8px; font-weight:600; }
.rx-kv { display:flex; gap:12px; padding:7px 0; border-bottom:1px solid #EEF2EC; font-size:.92rem; }
.rx-kv:last-child { border-bottom:none; }
.rx-kv .k { flex:0 0 190px; color:#64748B; font-weight:500; }
.rx-kv .v { flex:1; color:#26332C; }

/* Badge */
.rx-badge { display:inline-block; padding:2px 10px; border-radius:999px; font-size:.74rem; font-weight:600; }
.rx-penyakit { background:#F3DADA; color:#7A1F1F; }
.rx-hama { background:#FDE9C8; color:#92560A; }
.rx-gejala { background:#FBF0BF; color:#6B5300; }
.rx-tindakan { background:#DCEFD9; color:#245C45; }
.rx-hijau { background:#DCEFD9; color:#245C45; }
.rx-kuning { background:#FBF0BF; color:#6B5300; }
.rx-abu { background:#E8EDF2; color:#475569; }

/* Langkah WHY */
.rx-step { display:flex; gap:12px; padding:10px 12px; margin:8px 0; background:#F1F5EF; border-radius:10px; border-left:4px solid #A8C5A0; }
.rx-step-num { flex:0 0 28px; height:28px; border-radius:50%; background:#245C45; color:#fff; font-weight:700; display:flex; align-items:center; justify-content:center; font-size:.85rem; }
.rx-step code { background:#fff; border:1px solid #E2E8F0; border-radius:6px; padding:2px 6px; font-size:.85rem; color:#245C45; }
.rx-step-final { border-left-color:#245C45; background:#E4F0E6; font-weight:600; }

/* Alur sistem */
.rx-flow { display:flex; flex-wrap:wrap; gap:8px; align-items:stretch; margin:10px 0; }
.rx-flow-item { flex:1 1 150px; background:#fff; border:1px solid #E2E8F0; border-radius:12px; padding:12px; text-align:center; font-size:.85rem; box-shadow:0 1px 3px rgba(0,0,0,.05); }
.rx-flow-item .ico { font-size:1.5rem; display:block; margin-bottom:4px; }
.rx-flow-arrow { align-self:center; color:#A8C5A0; font-size:1.3rem; font-weight:700; }

.rx-pillar-title { color:#245C45; font-weight:700; margin-bottom:6px; }
.rx-ul { margin:0; padding-left:18px; font-size:.9rem; }
.rx-ul li { margin-bottom:4px; }

/* Responsif: kolom turun baris bila ruang sempit */
[data-testid="stHorizontalBlock"] { flex-wrap: wrap; row-gap: .5rem; }
[data-testid="stColumn"] { min-width: 230px; }
.rx-ul, .rx-card p { overflow-wrap: break-word; word-break: normal; }

/* Tombol */
.stButton > button { border-radius:10px; border:1px solid #A8C5A0; font-weight:500; }
.stButton > button[kind="primary"] { background:#245C45; border-color:#245C45; color:#fff; }
.stButton > button:hover { border-color:#245C45; color:#245C45; }
.stButton > button[kind="primary"]:hover { color:#fff; background:#1d4b39; }
"""


def inject_css() -> None:
    """Menyuntikkan CSS global ke halaman Streamlit."""
    st.markdown(f"<style>{CSS}</style>", unsafe_allow_html=True)


def badge(teks: str, jenis: str = "hijau") -> str:
    """HTML chip status. jenis: penyakit|hama|gejala|tindakan|hijau|kuning|abu."""
    return f'<span class="rx-badge rx-{jenis}">{teks}</span>'


def card(isi_html: str, varian: str = "") -> None:
    """Menampilkan kartu putih berisi HTML (tanpa baris kosong di dalam isi)."""
    st.markdown(f'<div class="rx-card {varian}">{isi_html}</div>', unsafe_allow_html=True)


def kv_rows(pasangan) -> str:
    """Membuat baris key-value (HTML) dari daftar (kunci, nilai)."""
    return "".join(
        f'<div class="rx-kv"><div class="k">{k}</div><div class="v">{v}</div></div>' for k, v in pasangan
    )


def daftar_html(items) -> str:
    return '<ul class="rx-ul">' + "".join(f"<li>{i}</li>" for i in items) + "</ul>"
