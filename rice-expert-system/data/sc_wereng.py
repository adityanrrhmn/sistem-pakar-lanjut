"""Skenario hama Wereng Hijau + hasil alternatif untuk alur WHY NOT."""
from .refs import REFERENSI

WERENG_HIJAU = {
    "kunci": "wereng_hijau",
    "jenis": "hama",
    "nama": "Hama Wereng Hijau",
    "nama_lengkap": "Wereng Batang Hijau (Nephotettix virescens)",
    "penyebab": "Serangga hama sekaligus vektor virus Tungro",
    "vektor": "-",
    "rule_id": "R-H1-05",
    "status": "Rekomendasi Pengendalian Hama (Berdasarkan Pertanyaan Pengguna)",
    "referensi": REFERENSI["kementan"],
    "fitur_visual": "Serangga hijau kecil (3-5 mm) di pangkal rumpun, melompat saat disentuh",
    "deteksi_visual": ("serangga wereng hijau pada pangkal rumpun", 0.90),
    "entitas": {
        "sumber": "Teks Percakapan",
        "jenis_permintaan": "Pengendalian Hama (PHT)",
        "gejala": "Serangan wereng hijau pada rumpun padi",
        "kondisi": "Fase vegetatif",
        "objek": "Wereng hijau (Nephotettix virescens)",
    },
    "penjelasan_petani": (
        "Wereng hijau bukan hanya menghisap cairan tanaman, tetapi juga **menularkan virus Tungro**. "
        "Pengendalian paling efektif dilakukan terpadu, bukan hanya semprot insektisida."
    ),
    "why": [
        ("Langkah 1 (Fakta Pengguna)", "Pertanyaan pengendalian wereng hijau"),
        ("Langkah 2 (Aturan R-H1-04)", "IF hama = wereng_hijau THEN kategori_vektor_tungro"),
        ("Langkah 3 (Rekomendasi R-H1-05)", "IF kategori_vektor_tungro THEN terapkan_PHT_3_pilar"),
    ],
    "kesimpulan": "Rekomendasi PHT untuk wereng hijau diterbitkan",
    "why_not_pertanyaan": "Berapa rata-rata wereng per rumpun? (Ambang tindakan: > 5 ekor/rumpun)",
    "pht": {
        "kultur_teknis": [
            "Tanam serempak dan atur pola tanam agar tidak ada tanaman muda sepanjang tahun.",
            "Gunakan varietas tahan (Inpari 36, Inpari 37, Lanrang).",
            "Bersihkan gulma inang di pematang dan saluran.",
        ],
        "hayati": [
            "Lindungi musuh alami: laba-laba pemburu (Lycosa pseudoannulata), kumbang Paederus, parasitoid telur.",
            "Gunakan insektisida nabati (mis. ekstrak mimba) bila populasi masih rendah.",
        ],
        "kuratif": [
            "Tindakan kimia hanya bila populasi > 5 ekor/rumpun (ambang ekonomi).",
            "Gunakan insektisida sistemik dengan dosis tepat dan rotasi bahan aktif.",
        ],
    },
}

# Hasil bila pengguna menjawab "Tidak ada sama sekali" pada WHY NOT Tungro
ALTERNATIF_DEFISIENSI = {
    "nama": "Kemungkinan Defisiensi Hara (Nitrogen / Seng)",
    "rule_id": "R-N1-02",
    "penjelasan": (
        "Karena tidak ditemukan wereng hijau sebagai vektor, dugaan Tungro menurun. Gejala menguning "
        "dan kerdil lebih mungkin akibat <b>kekurangan hara Nitrogen atau Seng (Zn)</b>."
    ),
    "ciri": [
        "Nitrogen: menguning merata dimulai dari daun tua bagian bawah.",
        "Seng (Zn): bercak cokelat karat pada daun tua, anakan sedikit dan kerdil.",
    ],
    "tindakan": [
        "Pemupukan N berimbang (urea/ZA) berdasarkan Bagan Warna Daun (BWD).",
        "Bila dicurigai defisiensi Seng, aplikasikan ZnSO4 sekitar 10-25 kg/ha.",
        "Perbaiki drainase dan lakukan pengeringan berkala bila tanah terlalu tergenang.",
    ],
}

PANDUAN_PERIKSA_RUMPUN = [
    "Pilih 10 rumpun secara diagonal di hamparan sawah.",
    "Sibakkan rumpun padi dan perhatikan **pangkal batang** serta permukaan air.",
    "Ketuk rumpun di atas nampan/kertas putih lalu hitung serangga hijau yang jatuh.",
    "Periksa pagi atau sore hari saat wereng aktif di bagian bawah tanaman.",
    "Bila rata-rata > 5 ekor/rumpun, segera ambil tindakan dan kembali ke konsultasi.",
]
