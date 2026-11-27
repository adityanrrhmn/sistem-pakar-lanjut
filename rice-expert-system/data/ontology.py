"""Ontologi mock: entitas (kartu) dan triplet pengetahuan."""
from .refs import REFERENSI

KATEGORI_ENTITAS = ["Semua", "Penyakit", "Hama / Vektor", "Gejala Visual", "Tindakan Pengendalian"]

# badge -> kelas CSS: penyakit (maroon), hama (amber), gejala (kuning), tindakan (hijau)
ENTITAS = [
    {
        "nama": "Tungro", "kategori": "Penyakit", "badge": "penyakit",
        "ringkas": "Penyakit virus yang ditularkan wereng hijau.",
        "definisi": "Penyakit virus padi yang disebabkan kompleks Rice Tungro Spherical Virus (RTSV) dan Rice Tungro Bacilliform Virus (RTBV).",
        "taksonomi": "Virus > Secoviridae (RTSV) & Caulimoviridae (RTBV)",
        "pola_visual": "Daun menguning-oranye dari pucuk, anakan sedikit dan kerdil.",
        "rule": "R-L1-08, R-L2-03", "referensi": REFERENSI["bbpadi"],
    },
    {
        "nama": "Blas", "kategori": "Penyakit", "badge": "penyakit",
        "ringkas": "Penyakit jamur dengan bercak belah ketupat.",
        "definisi": "Penyakit jamur padi (Rice Blast) yang menyerang daun, buku, dan leher malai.",
        "taksonomi": "Fungi > Ascomycota > Magnaporthaceae > Pyricularia oryzae",
        "pola_visual": "Bercak belah ketupat, ujung meruncing, tepi cokelat, tengah abu-abu; busuk leher malai.",
        "rule": "R-L1-13, R-L1-14", "referensi": REFERENSI["bbpadi"],
    },
    {
        "nama": "Kresek", "kategori": "Penyakit", "badge": "penyakit",
        "ringkas": "Hawar daun bakteri, daun mengering dari tepi.",
        "definisi": "Hawar daun bakteri (bacterial leaf blight) yang membuat daun mengering dan tanaman muda layu.",
        "taksonomi": "Bakteri > Proteobacteria > Xanthomonadaceae > Xanthomonas oryzae pv. oryzae",
        "pola_visual": "Garis basah di tepi daun lalu mengering putih keabu-abuan dari pucuk.",
        "rule": "R-L1-21, R-L1-22", "referensi": REFERENSI["bbpadi"],
    },
    {
        "nama": "Wereng Hijau", "kategori": "Hama / Vektor", "badge": "hama",
        "ringkas": "Vektor utama virus Tungro.",
        "definisi": "Serangga penghisap cairan tanaman sekaligus vektor virus Tungro.",
        "taksonomi": "Animalia > Hemiptera > Cicadellidae > Nephotettix virescens",
        "pola_visual": "Serangga hijau 3-5 mm di pangkal rumpun, melompat saat disentuh.",
        "rule": "R-H1-04, R-H1-05", "referensi": REFERENSI["kementan"],
    },
    {
        "nama": "Wereng Coklat", "kategori": "Hama / Vektor", "badge": "hama",
        "ringkas": "Hama penyebab hopperburn.",
        "definisi": "Hama penghisap yang dapat menyebabkan hopperburn (tanaman mengering melingkar).",
        "taksonomi": "Animalia > Hemiptera > Delphacidae > Nilaparvata lugens",
        "pola_visual": "Serangga cokelat di pangkal batang; tanaman mengering berpola melingkar.",
        "rule": "R-H1-10", "referensi": REFERENSI["kementan"],
    },
    {
        "nama": "Penggerek Batang", "kategori": "Hama / Vektor", "badge": "hama",
        "ringkas": "Penyebab sundep dan beluk.",
        "definisi": "Larva penggerek yang merusak batang sehingga muncul gejala sundep (vegetatif) dan beluk (generatif).",
        "taksonomi": "Animalia > Lepidoptera > Crambidae > Scirpophaga incertulas",
        "pola_visual": "Pucuk mati mudah dicabut (sundep); malai putih hampa (beluk).",
        "rule": "R-H2-01", "referensi": REFERENSI["kementan"],
    },
    {
        "nama": "Daun Menguning", "kategori": "Gejala Visual", "badge": "gejala",
        "ringkas": "Diskolorisasi kuning-oranye dari pucuk daun.",
        "definisi": "Perubahan warna daun menjadi kuning hingga oranye, dimulai dari ujung daun.",
        "taksonomi": "Gejala > Diskolorisasi daun",
        "pola_visual": "Warna kuning-oranye terang dari pucuk menjalar ke pangkal.",
        "rule": "R-L1-08", "referensi": REFERENSI["bbpadi"],
    },
    {
        "nama": "Bercak Belah Ketupat", "kategori": "Gejala Visual", "badge": "gejala",
        "ringkas": "Bercak berbentuk belah ketupat pada daun.",
        "definisi": "Lesio khas berbentuk belah ketupat dengan ujung meruncing pada helaian daun.",
        "taksonomi": "Gejala > Lesio daun",
        "pola_visual": "Tepi cokelat, bagian tengah abu-abu keputihan.",
        "rule": "R-L1-13", "referensi": REFERENSI["bbpadi"],
    },
    {
        "nama": "Anakan Kerdil", "kategori": "Gejala Visual", "badge": "gejala",
        "ringkas": "Pertumbuhan terhambat, anakan sedikit.",
        "definisi": "Tanaman lebih pendek dari normal dengan jumlah anakan berkurang.",
        "taksonomi": "Gejala > Gangguan pertumbuhan",
        "pola_visual": "Rumpun tampak lebih rendah dan renggang dibanding tanaman sehat.",
        "rule": "R-L1-08", "referensi": REFERENSI["bbpadi"],
    },
    {
        "nama": "Varietas Tahan", "kategori": "Tindakan Pengendalian", "badge": "tindakan",
        "ringkas": "Inpari 36, Inpari 37, Lanrang.",
        "definisi": "Penanaman varietas unggul yang toleran/tahan terhadap penyakit atau vektor tertentu.",
        "taksonomi": "Tindakan > Kultur Teknis",
        "pola_visual": "-",
        "rule": "R-T1-01", "referensi": REFERENSI["kementan"],
    },
    {
        "nama": "Insektisida Nabati", "kategori": "Tindakan Pengendalian", "badge": "tindakan",
        "ringkas": "Ekstrak mimba/tumbuhan pengendali hama.",
        "definisi": "Pestisida berbahan tumbuhan yang ramah lingkungan, cocok untuk populasi hama rendah.",
        "taksonomi": "Tindakan > Pengendalian Hayati",
        "pola_visual": "-",
        "rule": "R-T1-03", "referensi": REFERENSI["kementan"],
    },
    {
        "nama": "Pengeringan Berkala", "kategori": "Tindakan Pengendalian", "badge": "tindakan",
        "ringkas": "Pengairan berselang untuk menekan bakteri.",
        "definisi": "Pengaturan air sawah berselang (basah-kering) untuk menekan penyakit bakteri dan memperkuat akar.",
        "taksonomi": "Tindakan > Kultur Teknis",
        "pola_visual": "-",
        "rule": "R-T1-05", "referensi": REFERENSI["bbpadi"],
    },
]

# (subjek, predikat, objek, kategori subjek)
TRIPLETS = [
    ("Tungro", "memilikiGejalaVisual", "Daun Menguning Oranye", "Penyakit"),
    ("Tungro", "memilikiGejalaVisual", "Anakan Kerdil", "Penyakit"),
    ("Tungro", "ditularkanOleh", "Wereng Hijau", "Penyakit"),
    ("Tungro", "dikendalikanDengan", "Varietas Tahan", "Penyakit"),
    ("Wereng Hijau", "dimangsaOleh", "Laba-laba Pemburu", "Hama / Vektor"),
    ("Wereng Hijau", "dikendalikanDengan", "Insektisida Nabati", "Hama / Vektor"),
    ("Blas", "memilikiGejalaVisual", "Bercak Belah Ketupat", "Penyakit"),
    ("Blas", "disebabkanOleh", "Jamur Pyricularia oryzae", "Penyakit"),
    ("Kresek", "disebabkanOleh", "Bakteri Xanthomonas oryzae", "Penyakit"),
    ("Kresek", "dikendalikanDengan", "Bakterisida Tembaga / Agrept", "Penyakit"),
    ("Kresek", "dikendalikanDengan", "Pengeringan Berkala", "Penyakit"),
    ("Wereng Coklat", "menyebabkan", "Hopperburn", "Hama / Vektor"),
    ("Penggerek Batang", "menyebabkan", "Sundep dan Beluk", "Hama / Vektor"),
]
