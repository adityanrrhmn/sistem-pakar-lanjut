"""Gabungan skenario diagnosis + pemetaan kata kunci."""
from .sc_tungro import TUNGRO
from .sc_blas import BLAS
from .sc_kresek import KRESEK
from .sc_wereng import WERENG_HIJAU, ALTERNATIF_DEFISIENSI, PANDUAN_PERIKSA_RUMPUN

SCENARIOS = {
    "tungro": TUNGRO,
    "blas": BLAS,
    "kresek": KRESEK,
    "wereng_hijau": WERENG_HIJAU,
}

STARTER_PROMPTS = [
    ("Mengapa daun padi saya menguning?", "tungro"),
    ("Bagaimana mengenali penyakit blas pada daun?", "blas"),
    ("Daun padi saya tampak kering seperti terbakar di pinggirnya", "kresek"),
    ("Bagaimana cara mengendalikan wereng hijau?", "wereng_hijau"),
]

# Urutan penting: yang lebih spesifik dicek lebih dulu
KEYWORD_MAP = [
    ("wereng_hijau", ["wereng", "hama", "serangga", "insektisida"]),
    ("blas", ["blas", "blast", "belah ketupat", "bercak", "leher malai", "jamur"]),
    ("kresek", ["kresek", "hawar", "terbakar", "kering", "pinggir", "garis basah", "bakteri"]),
    ("tungro", ["tungro", "menguning", "kuning", "oranye", "kerdil"]),
]
