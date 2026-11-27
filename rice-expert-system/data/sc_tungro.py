"""Skenario Tungro."""
from .refs import REFERENSI

TUNGRO = {
    "kunci": "tungro",
    "jenis": "penyakit",
    "nama": "Penyakit Tungro",
    "nama_lengkap": "Penyakit Tungro (Rice Tungro Spherical & Bacilliform Virus)",
    "penyebab": "Virus RTSV & RTBV",
    "vektor": "Wereng Batang Hijau (Nephotettix virescens)",
    "rule_id": "R-L2-03",
    "status": "Dugaan Kuat (Sesuai Aturan Inferensi & Bukti Visual)",
    "referensi": REFERENSI["bbpadi"],
    "fitur_visual": "Daun menguning-oranye dari pucuk, anakan kerdil, pertumbuhan terhambat",
    "deteksi_visual": ("diskolorisasi oranye khas Tungro", 0.92),
    "entitas": {
        "sumber": "Teks & Analisis Visual Gambar (Kamera/Upload)",
        "jenis_permintaan": "Diagnosa Penyakit Tanaman",
        "gejala": "Daun menguning-oranye & pertumbuhan kerdil",
        "kondisi": "Fase vegetatif (~30 HST)",
        "objek": "Vektor serangga wereng hijau teramati",
    },
    "penjelasan_petani": (
        "Daun padi yang menguning-oranye dari ujung dan anakan yang kerdil "
        "mengarah ke **penyakit Tungro**. Penyakit ini ditularkan wereng hijau, "
        "jadi memeriksa serangga di rumpun sangat penting."
    ),
    "why": [
        ("Langkah 1 (Fakta Pengguna & Visual)", "Pola visual daun menguning + anakan kerdil pada 30 HST"),
        ("Langkah 2 (Aturan R-L1-08)", "IF daun_menguning AND tanaman_kerdil THEN suspek_tungro"),
        ("Langkah 3 (Verifikasi Vektor R-L2-03)", "IF suspek_tungro AND vektor_wereng_hijau THEN diagnosa_pasti_tungro"),
    ],
    "kesimpulan": "Penyakit Tungro terverifikasi",
    "why_not_pertanyaan": "Apakah Anda menemukan keberadaan serangga wereng hijau di sekitar rumpun padi?",
    "pht": {
        "kultur_teknis": [
            "Tanam serempak dalam satu hamparan untuk memutus siklus vektor.",
            "Rotasi/gunakan varietas tahan seperti Inpari 36, Inpari 37, dan Lanrang.",
            "Sanitasi gulma inang dan cabut rumpun yang terinfeksi.",
        ],
        "hayati": [
            "Lestarikan musuh alami, misalnya laba-laba pemburu (Lycosa pseudoannulata).",
            "Hindari pestisida berspektrum luas yang ikut membunuh predator.",
        ],
        "kuratif": [
            "Kendalikan vektor sejak persemaian; insektisida sistemik hanya bila melewati ambang ekonomi.",
            "Gunakan dosis sesuai label (mis. imidakloprid/buprofezin) dan rotasi bahan aktif.",
        ],
    },
}
