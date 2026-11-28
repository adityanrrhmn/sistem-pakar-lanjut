"""Data untuk halaman Pemeriksaan Gejala (form terstruktur)."""

FASE_PERTUMBUHAN = ["Vegetatif Awal", "Anakan Maksimum", "Primordia/Bunting", "Pemasakan Bulir"]
BAGIAN_TANAMAN = ["Ujung Daun", "Helaian Daun", "Pangkal Batang", "Malai / Bulir", "Akar"]
GEJALA_SPESIFIK = [
    "Daun menguning dari pucuk",
    "Bercak belah ketupat",
    "Garis basah keabuan",
    "Tanaman kerdil",
    "Batang patah / busuk",
    "Bulir hampa",
]
HAMA_OPSI = ["Wereng Hijau", "Wereng Coklat", "Penggerek Batang", "Ulat Grayak", "Tidak Terlihat"]

# Bobot (poin) per penyakit untuk menghitung persentase kecocokan aturan.
RULE_PROFILES = {
    "tungro": {
        "rule_id": "R-L2-03",
        "gejala": {"Daun menguning dari pucuk": 35, "Tanaman kerdil": 30},
        "hama": {"Wereng Hijau": 25},
        "bagian": {"Ujung Daun": 5, "Helaian Daun": 5},
        "aksi": "Periksa & kendalikan wereng hijau, cabut rumpun terinfeksi, tanam varietas tahan (Inpari 36/37).",
    },
    "blas": {
        "rule_id": "R-L1-14",
        "gejala": {"Bercak belah ketupat": 55, "Bulir hampa": 15},
        "hama": {},
        "bagian": {"Helaian Daun": 10, "Malai / Bulir": 15, "Ujung Daun": 5},
        "aksi": "Kurangi Urea berlebih, semprot fungisida trisiklazol/difenokonazol pada gejala awal.",
    },
    "kresek": {
        "rule_id": "R-L1-22",
        "gejala": {"Garis basah keabuan": 55, "Daun menguning dari pucuk": 10},
        "hama": {},
        "bagian": {"Ujung Daun": 15, "Helaian Daun": 15},
        "aksi": "Keringkan sawah berkala dan aplikasikan bakterisida tembaga hidroksida.",
    },
    "penggerek": {
        "rule_id": "R-H2-01",
        "gejala": {"Batang patah / busuk": 55, "Bulir hampa": 20},
        "hama": {"Penggerek Batang": 20},
        "bagian": {"Pangkal Batang": 5},
        "aksi": "Pasang perangkap feromon, kumpulkan kelompok telur, insektisida granul bila perlu.",
    },
}

PROFIL_NAMA = {
    "tungro": "Penyakit Tungro",
    "blas": "Penyakit Blas",
    "kresek": "Hawar Daun Bakteri (Kresek)",
    "penggerek": "Serangan Penggerek Batang (Sundep/Beluk)",
}

# Hasil simulasi "Deteksi Otomatis dari Foto" pada form
AUTO_DETEKSI_FORM = {
    "tungro": {
        "gejala": ["Daun menguning dari pucuk", "Tanaman kerdil"],
        "bagian": ["Ujung Daun", "Helaian Daun"],
        "fase": "Anakan Maksimum",
        "hst": 30,
    },
    "blas": {
        "gejala": ["Bercak belah ketupat"],
        "bagian": ["Helaian Daun"],
        "fase": "Anakan Maksimum",
        "hst": 45,
    },
    "kresek": {
        "gejala": ["Garis basah keabuan"],
        "bagian": ["Ujung Daun", "Helaian Daun"],
        "fase": "Anakan Maksimum",
        "hst": 40,
    },
}
