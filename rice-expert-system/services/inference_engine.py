"""Mesin inferensi berbasis aturan (forward chaining sederhana, deterministik).

Dalam prototipe ini aturan diambil dari data mock. Pada mode Live, aturan dapat
dimuat dari GraphDB melalui ``graphdb_service``.
"""
from data.mock_data import SCENARIOS, RULE_PROFILES, PROFIL_NAMA


def ambil_skenario(kunci: str) -> dict:
    return SCENARIOS[kunci]


def bangun_entitas(kunci: str, ada_gambar: bool) -> dict:
    """Entitas hasil ekstraksi; sumber input disesuaikan dengan kondisi sebenarnya."""
    ent = dict(SCENARIOS[kunci]["entitas"])
    if kunci != "wereng_hijau":
        ent["sumber"] = (
            "Teks & Analisis Visual Gambar (Kamera/Upload)" if ada_gambar else "Teks Percakapan"
        )
    return ent


def skor_gejala(gejala, bagian, hama) -> list:
    """Menghitung persentase kecocokan aturan. Mengembalikan daftar urut menurun."""
    hasil = []
    for kunci, p in RULE_PROFILES.items():
        total = sum(p["gejala"].values()) + sum(p["hama"].values()) + sum(p["bagian"].values())
        cocok_g = [g for g in gejala if g in p["gejala"]]
        skor = sum(p["gejala"][g] for g in cocok_g)
        skor += p["hama"].get(hama, 0)
        skor += sum(p["bagian"].get(b, 0) for b in bagian)
        persen = round(min(100, skor / total * 100))
        hasil.append({
            "kunci": kunci,
            "penyakit": PROFIL_NAMA[kunci],
            "rule_id": p["rule_id"],
            "persen": persen,
            "gejala_cocok": ", ".join(cocok_g) if cocok_g else "-",
            "aksi": p["aksi"],
        })
    return sorted(hasil, key=lambda r: r["persen"], reverse=True)


def label_kecocokan(persen: int) -> str:
    if persen >= 70:
        return "Dugaan Kuat"
    if persen >= 40:
        return "Dugaan Sedang"
    if persen > 0:
        return "Kemungkinan Kecil"
    return "Tidak Cocok"
