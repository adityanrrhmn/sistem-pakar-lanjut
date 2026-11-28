"""Skenario Kresek (Hawar Daun Bakteri)."""
from .refs import REFERENSI

KRESEK = {
    "kunci": "kresek",
    "jenis": "penyakit",
    "nama": "Hawar Daun Bakteri (Kresek)",
    "nama_lengkap": "Hawar Daun Bakteri / Kresek (Xanthomonas oryzae pv. oryzae)",
    "penyebab": "Bakteri Xanthomonas oryzae pv. oryzae",
    "vektor": "Tidak ada (menyebar lewat air irigasi, percikan hujan, luka daun)",
    "rule_id": "R-L1-22",
    "status": "Dugaan Kuat (Sesuai Aturan Inferensi & Bukti Visual)",
    "referensi": REFERENSI["bbpadi"],
    "fitur_visual": "Garis basah di pinggiran daun, daun mengering putih keabu-abuan dari pucuk ke bawah",
    "deteksi_visual": ("garis basah & pengeringan tepi daun khas Kresek", 0.87),
    "entitas": {
        "sumber": "Teks & Analisis Visual Gambar (Kamera/Upload)",
        "jenis_permintaan": "Diagnosa Penyakit Tanaman",
        "gejala": "Garis basah di tepi daun, daun mengering keabu-abuan",
        "kondisi": "Fase anakan maksimum (~40 HST)",
        "objek": "Tidak ditemukan serangga vektor",
    },
    "penjelasan_petani": (
        "Daun kering seperti terbakar dari pinggir, diawali garis basah, sangat mirip "
        "**hawar daun bakteri (Kresek)**. Penyakit ini sering muncul setelah hujan lebat atau banjir."
    ),
    "why": [
        ("Langkah 1 (Fakta Pengguna & Visual)", "Garis basah di tepi daun, pengeringan putih keabu-abuan dari pucuk"),
        ("Langkah 2 (Aturan R-L1-21)", "IF garis_basah_tepi_daun AND daun_mengering_dari_pucuk THEN suspek_hawar_bakteri"),
        ("Langkah 3 (Verifikasi R-L1-22)", "IF suspek_hawar_bakteri AND musim_hujan THEN diagnosa_kresek"),
    ],
    "kesimpulan": "Hawar Daun Bakteri (Kresek) terverifikasi",
    "why_not_pertanyaan": "Apakah gejala muncul setelah hujan deras atau sawah tergenang terus-menerus?",
    "pht": {
        "kultur_teknis": [
            "Lakukan pengeringan sawah berkala (pengairan berselang).",
            "Hindari Nitrogen berlebih dan gunakan varietas tahan (mis. Inpari 32).",
            "Jaga sanitasi pematang dan hindari luka mekanis pada tanaman.",
        ],
        "hayati": [
            "Aplikasi agens antagonis Pseudomonas fluorescens / Bacillus sp.",
            "Gunakan pupuk kandang matang untuk menambah mikroba bermanfaat.",
        ],
        "kuratif": [
            "Aplikasi bakterisida tembaga hidroksida atau Agrept pada gejala awal.",
            "Jangan menyemprot saat hujan; ulangi sesuai anjuran label.",
        ],
    },
}
