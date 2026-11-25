"""Tulis ulang MANIFEST.csv: daftar semua berkas di folder ini beserta ukuran dan sha256.

Jalankan setiap kali isi `data/sumber/` berubah:
    python buat_manifest.py
"""

import csv
import hashlib
from pathlib import Path

DI_SINI = Path(__file__).resolve().parent
KELUARAN = DI_SINI / "MANIFEST.csv"


def sha256(jalur):
    h = hashlib.sha256()
    with jalur.open("rb") as berkas:
        for potongan in iter(lambda: berkas.read(1 << 20), b""):
            h.update(potongan)
    return h.hexdigest()


def main():
    baris = []
    for jalur in sorted(DI_SINI.rglob("*")):
        if not jalur.is_file() or jalur == KELUARAN or "__pycache__" in jalur.parts:
            continue
        relatif = jalur.relative_to(DI_SINI).as_posix()
        baris.append(
            {
                "berkas": relatif,
                "ukuran_byte": jalur.stat().st_size,
                "sha256": sha256(jalur),
                "ikut_git": "tidak" if relatif.startswith("dataset_gambar/") else "ya",
            }
        )
    with KELUARAN.open("w", newline="", encoding="utf-8") as berkas:
        penulis = csv.DictWriter(berkas, fieldnames=list(baris[0].keys()))
        penulis.writeheader()
        penulis.writerows(baris)
    total = sum(b["ukuran_byte"] for b in baris)
    print(f"{len(baris)} berkas, {total / 1e6:.1f} MB, ditulis ke {KELUARAN.name}")


if __name__ == "__main__":
    main()
