"""Unduh ulang dataset gambar ke `dataset_gambar/`.

Folder itu tidak ikut Git karena dua arsipnya melebihi batas 100 MB per berkas
di GitHub. Anggota lain cukup menjalankan skrip ini sekali:
    python unduh_dataset_gambar.py

Berkas yang sudah ada dan checksum-nya cocok dilewati.
"""

import hashlib
import urllib.request
from pathlib import Path

TUJUAN = Path(__file__).resolve().parent / "dataset_gambar"
AGEN = "rice-leaf-disease-kb-research/0.1 (course project)"

# (subfolder, nama berkas, URL, sha256)
BERKAS = [
    (
        "uci_rice_leaf_diseases",
        "rice_leaf_diseases.zip",
        "https://archive.ics.uci.edu/static/public/486/rice+leaf+diseases.zip",
        "39b572e6fcef37c2c6ac6be22b09e337c996ebbc86fa9ef7d5bfe3c314c69d5d",
    ),
    (
        "mendeley_dwtn3c6w6p",
        "rice_leaf_diseases_dataset.zip",
        "https://data.mendeley.com/public-files/datasets/dwtn3c6w6p/files/11a1c54e-2d82-4920-b442-cb0317b88325/file_downloaded",
        "70de867e4c4dce2ce992c92458ffff707193c2e8794de36a880246fe52d632bb",
    ),
    (
        "mendeley_fwcj7stb8r",
        "Rice_Leaf_Disease_Images.7z",
        "https://data.mendeley.com/public-files/datasets/fwcj7stb8r/files/fd8717c4-0d65-4c80-a76c-3b61cb68e80d/file_downloaded",
        "b2d5fbef5a8ef6adefa04a83be7ee5150091f412d40162ecdf9fd2b1b5e24aaf",
    ),
    (
        "mendeley_sjkptpgv79",
        "RiceLeafDisease-BD5.rar",
        "https://data.mendeley.com/public-files/datasets/sjkptpgv79/files/4f00535b-3d8e-47a0-b9ec-ad5ed263e6ab/file_downloaded",
        "ea5da4b300af32998d4d2c396f5033b3d82843f5e9629a15bfc1131f744c9d2b",
    ),
]


def sha256(jalur):
    h = hashlib.sha256()
    with jalur.open("rb") as berkas:
        for potongan in iter(lambda: berkas.read(1 << 20), b""):
            h.update(potongan)
    return h.hexdigest()


def main():
    gagal = False
    for subfolder, nama, url, harapan in BERKAS:
        jalur = TUJUAN / subfolder / nama
        if jalur.exists() and sha256(jalur) == harapan:
            print(f"sudah ada   {subfolder}/{nama}")
            continue
        jalur.parent.mkdir(parents=True, exist_ok=True)
        print(f"mengunduh   {subfolder}/{nama}")
        permintaan = urllib.request.Request(url, headers={"User-Agent": AGEN})
        with urllib.request.urlopen(permintaan, timeout=120) as jawaban, jalur.open("wb") as keluar:
            for potongan in iter(lambda: jawaban.read(1 << 20), b""):
                keluar.write(potongan)
        if sha256(jalur) != harapan:
            print(f"CHECKSUM BEDA {subfolder}/{nama}: berkas di sumber mungkin sudah berubah")
            gagal = True
    raise SystemExit(1 if gagal else 0)


if __name__ == "__main__":
    main()
