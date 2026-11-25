"""Dataset mock deterministik untuk prototipe Rice Expert System.

Berisi 3 skenario penyakit utama (Tungro, Blas, Kresek), skenario hama
(wereng hijau), aturan inferensi, entitas ontologi, dan triplet pengetahuan.
Seluruh data bersifat contoh demonstrasi akademis.
"""

DISCLAIMER = "[Simulasi Sistem Pakar - Contoh Demonstrasi Akademis]"

WELCOME_MESSAGE = (
    "Halo! Selamat datang di Rice Expert System. Saya siap membantu Anda "
    "mengidentifikasi gejala penyakit atau hama pada tanaman padi via obrolan "
    "teks maupun foto daun/tanaman langsung."
)

# Tombol prompt awal -> kunci skenario
STARTER_PROMPTS = [
    ("Mengapa daun padi saya menguning?", "tungro"),
    ("Bagaimana mengenali penyakit blas pada daun?", "blas"),
    ("Daun padi saya tampak kering seperti terbakar di pinggirnya", "kresek"),
    ("Bagaimana cara mengendalikan wereng hijau?", "wereng_hijau"),
]

# Kata kunci sederhana untuk memetakan teks bebas ke skenario
KEYWORD_MAP = {
    "tungro": ["tungro", "menguning", "kuning", "oranye", "kerdil", "kerdil"],
    "blas": ["blas", "blast", "belah ketupat", "bercak", "leher malai", "patah leher", "jamur"],
    "kresek": ["kresek", "hawar", "terbakar", "kering", "pinggir", "garis basah", "bakteri"],
    "wereng_hijau": ["wereng", "hama", "serangga", "insektisida"],
}

# Referensi literatur
REFERENSI = {
    "bbpadi": "Pedoman Pengendalian Hama & Penyakit Padi, Balai Besar Penelitian Tanaman Padi (BBPadi)",
    "kementan": "Pedoman Pengendalian Hama Terpadu (PHT) Padi, Direktorat Perlindungan Tanaman Pangan, Kementerian Pertanian RI",
    "irri": "IRRI Rice Knowledge Bank - Diseases and Pests of Rice",
}

# ---------------------------------------------------------------------------
# SKENARIO DIAGNOSIS
# ---------------------------------------------------------------------------
SCENARIOS = {
    "tungro": {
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
            "Dari gambaran Bapak/Ibu, daun padi yang menguning-oranye dari ujung dan anakan yang "
            "kerdil mengarah ke **penyakit Tungro**. Penyakit ini ditularkan oleh wereng hijau, "
            "jadi pemeriksaan serangga di rumpun sangat penting."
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
                "Sanitasi gulma inang dan eradikasi tanaman terinfeksi (rogging).",
            ],
            "hayati": [
                "Lestarikan musuh alami, misalnya laba-laba pemburu (Lycosa pseudoannulata).",
                "Hindari penyemprotan pestisida berspektrum luas yang membunuh predator.",
            ],
            "kuratif": [
                "Kendalikan vektor sejak persemaian; aplikasikan insektisida sistemik hanya bila melewati ambang ekonomi.",
                "Gunakan dosis sesuai label (bahan aktif imidakloprid/buprofezin) dan rotasi bahan aktif.",
            ],
        },
    },
    "blas": {
        "kunci": "blas",
        "jenis": "penyakit",
        "nama": "Penyakit Blas",
        "nama_lengkap": "Penyakit Blas (Rice Blast)",
        "penyebab": "Jamur Pyricularia oryzae",
        "vektor": "Tidak ada (disebarkan spora lewat angin & percikan air)",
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
            "Bercak berbentuk belah ketupat dengan tepi cokelat dan tengah keabu-abuan adalah ciri khas "
            "**penyakit Blas** yang disebabkan jamur. Penyakit ini mudah menyebar saat lembap dan "
            "pemupukan Urea berlebihan."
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
                "Aplikasi agens hayati Trichoderma sp. atau Bacillus subtilis pada benih dan tanaman.",
                "Gunakan pupuk organik/kompos matang untuk memperkuat ketahanan tanaman.",
            ],
            "kuratif": [
                "Semprot fungisida berbahan aktif trisiklazol atau difenokonazol saat gejala awal muncul.",
                "Ulangi sesuai interval label; lakukan terutama pada fase anakan dan keluar malai.",
            ],
        },
    },
    "kresek": {
        "kunci": "kresek",
        "jenis": "penyakit",
        "nama": "Hawar Daun Bakteri (Kresek)",
        "nama_lengkap": "Hawar Daun Bakteri / Kresek (Xanthomonas oryzae pv. oryzae)",
        "penyebab": "Bakteri Xanthomonas oryzae pv. oryzae",
        "vektor": "Tidak ada (menyebar lewat air irigasi, percikan hujan, dan luka daun)",
        "rule_id": "R-L1-22",
        "status": "Dugaan Kuat (Sesuai Aturan Inferensi & Bukti Visual)",
        "referensi": REFERENSI["bbpadi"],
        "fitur_visual": "Garis basah di pinggiran daun, daun mengering putih keabu-abuan dari pucuk ke bawah",
        "deteksi_visual": ("garis basah & pengeringan tepi daun khas Kresek", 0.87),
        "entitas": {
            "sumber": "Teks & Analisis Visual Gambar (Kamera/Upload)",
            "jenis_permintaan": "Diagnosa Penyakit Tanaman",
            "gejala": "Garis basah di tepi daun, daun mengering keabu-ab
