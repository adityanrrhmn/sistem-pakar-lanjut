"""Skenario Blas."""
from .refs import REFERENSI

BLAS = {
    "kunci": "blas",
    "jenis": "penyakit",
    "nama": "Penyakit Blas",
    "nama_lengkap": "Penyakit Blas (Rice Blast)",
    "penyebab": "Jamur Pyricularia oryzae",
    "vektor": "Tidak ada (spora disebarkan angin & percikan air)",
    "rule_id": "R-L1-14",
    "status": "Dugaan Kuat (Sesuai Aturan Inferensi & Bukti Visual)",
    "referensi": REFERENSI["bbpadi"],
    "fitur_visual": "Bercak belah ketupat, ujung meruncing, tepi cokelat tengah abu-abu, busuk leher malai",
    "deteksi_visual": ("bercak belah ketupat khas Blas", 0.89),
    "entitas": {
        "sumber": "Teks & Analisis Visual Gambar (Kamera/Upload)",
        "jenis_permintaan": "Diagnosa Penyakit Tanaman",
        "gejala": "Bercak belah ketupat bertepi cokelat berpusat abu-abu",
        "kondisi": "Fase anakan maksimum (~45 HST)",
        "objek": "Tidak ditemukan serangga vektor",
    },
    "penjelasan_petani": (
        "Bercak berbentuk belah ketupat dengan tepi cokelat dan tengah keabu-abuan "
        "adalah ciri khas **penyakit Blas** akibat jamur. Penyakit ini mudah menyebar "
        "saat lembap dan pemupukan Urea berlebihan."
    ),
    "why": [
        ("Langkah 1 (Fakta Pengguna & Visual)", "Bercak belah ketupat pada helaian daun, tepi cokelat, pusat abu-abu"),
        ("Langkah 2 (Aturan R-L1-13)", "IF bercak_belah_ketupat AND ujung_meruncing THEN suspek_blas"),
        ("Langkah 3 (Verifikasi R-L1-14)", "IF suspek_blas AND kelembapan_tinggi AND pupuk_N_berlebih THEN diagnosa_blas"),
    ],
    "kesimpulan": "Penyakit Blas terverifikasi",
    "why_not_pertanyaan": "Apakah bercak juga ditemukan pada leher malai atau pangkal bulir padi?",
    "pht": {
        "kultur_teknis": [
            "Kurangi pupuk Urea berlebih; terapkan pemupukan berimbang N-P-K.",
            "Gunakan varietas toleran blas dan benih sehat bersertifikat.",
            "Atur jarak tanam (jajar legowo) agar sirkulasi udara baik.",
        ],
        "hayati": [
            "Aplikasi agens hayati Trichoderma sp. atau Bacillus subtilis.",
            "Gunakan kompos matang untuk memperkuat ketahanan tanaman.",
        ],
        "kuratif": [
            "Semprot fungisida berbahan aktif trisiklazol atau difenokonazol saat gejala awal.",
            "Ulangi sesuai interval label, terutama pada fase anakan dan keluar malai.",
        ],
    },
}
