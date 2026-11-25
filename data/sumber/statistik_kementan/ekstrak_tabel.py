"""Ekstrak tabel luas serangan blas, hawar daun/kresek, dan tungro per provinsi
dari buku "Statistik Iklim, OPT dan DPI" (Pusdatin Kementan) menjadi satu CSV.

Butuh `pdftotext` versi xpdf (4.x) di PATH, karena skrip memakai opsi `-table`.
Git for Windows sudah membawanya. `pdftotext` versi poppler tidak punya opsi itu.

Cara kerja: halaman dibaca dengan `pdftotext -table`, yang menjaga posisi
kolom sebagai posisi karakter. Tiap angka dipasangkan ke kolom yang titik
tengahnya paling dekat. Baris total "Indonesia" dipakai sebagai patokan posisi
sembilan kolom. Cara ini dipakai karena sebagian baris punya sel kosong,
sehingga urutan kata saja tidak cukup untuk tahu angka itu milik kolom mana.

Dua pengaman: skrip berhenti dengan pesan bila dua angka di satu baris jatuh ke
kolom yang sama, dan jumlah tiap kolom dicocokkan dengan baris total di buku.

Jalankan dari folder ini:
    python ekstrak_tabel.py
"""

import csv
import re
import subprocess
import sys
from pathlib import Path

DI_SINI = Path(__file__).resolve().parent
FOLDER_PDF = DI_SINI / "pdf"
KELUARAN = DI_SINI / "luas_serangan_penyakit_daun_padi.csv"

TABEL = {
    "4": "Blas",
    "5": "Hawar daun bakteri (kresek)",
    "6": "Tungro",
}
# Sebagian tabel menulis ribuan tanpa titik (mis. "1743"), sebagian dengan titik.
POLA_ANGKA = re.compile(r"-|\d+(?:\.\d{3})*(?:,\d+)?")
# Selisih jumlah provinsi terhadap total buku sampai sebesar ini dianggap
# akibat pembulatan di buku, bukan salah baca.
TOLERANSI_PEMBULATAN = 5


def ke_angka(teks):
    """'-' berarti tidak ada data di sumber; dikembalikan sebagai None."""
    if teks == "-":
        return None
    nilai = float(teks.replace(".", "").replace(",", "."))
    return int(nilai) if nilai.is_integer() and "," not in teks else nilai


def jalankan(*argumen):
    hasil = subprocess.run(["pdftotext", *argumen], capture_output=True, check=True)
    return hasil.stdout.decode("utf-8", errors="replace")


def halaman_tabel(pdf):
    """Cari halaman yang memuat tabel 2.1.1.4 sampai 2.1.1.6."""
    ketemu = []
    for nomor, teks in enumerate(jalankan("-enc", "UTF-8", "-raw", str(pdf), "-").split("\f"), 1):
        kode = re.search(r"Tabel\s+2\.1\.1\.([456])\.", teks)
        tahun = re.search(r"(20\d{2})\s*-\s*(20\d{2})", teks)
        if not kode or not tahun or "Provinsi" not in teks or "Aceh" not in teks:
            continue
        if int(tahun.group(2)) - int(tahun.group(1)) != 2:
            continue
        catatan = re.search(r"\*\)?\s*(Data sampai dengan[^\n]*)", teks)
        ketemu.append(
            (nomor, kode.group(1), int(tahun.group(1)), catatan.group(1).strip() if catatan else "")
        )
    return ketemu


def urai_tabel(pdf, nomor):
    """Kembalikan (baris_provinsi, baris_total, tabrakan).

    Nilai None berarti sel kosong atau '-' di buku.
    """
    teks = jalankan("-enc", "UTF-8", "-table", "-f", str(nomor), "-l", str(nomor), str(pdf), "-")
    semua = []
    for baris in teks.splitlines():
        token = [(m.group(), (m.start() + m.end()) / 2) for m in re.finditer(r"\S+", baris)]
        if token:
            semua.append(token)

    patokan, total = None, None
    for token in semua:
        if token[0][0] == "Indonesia" and len(token) == 10:
            if all(POLA_ANGKA.fullmatch(t) for t, _ in token[1:]):
                patokan = [tengah for _, tengah in token[1:]]
                total = [ke_angka(t) for t, _ in token[1:]]
    if patokan is None:
        return None, None, []

    provinsi, tabrakan = [], []
    for token in semua:
        if not re.fullmatch(r"\d{1,2}", token[0][0]) or len(token) < 3:
            continue
        # Nama provinsi: token setelah nomor urut sampai angka pertama.
        awal_angka = next(
            (i for i in range(1, len(token)) if POLA_ANGKA.fullmatch(token[i][0])), None
        )
        if awal_angka is None or awal_angka == 1:
            continue
        if not all(POLA_ANGKA.fullmatch(t) for t, _ in token[awal_angka:]):
            continue
        nama = " ".join(t for t, _ in token[1:awal_angka])
        nilai, terisi = [None] * 9, set()
        for isi, tengah in token[awal_angka:]:
            kolom = min(range(9), key=lambda i: abs(patokan[i] - tengah))
            if kolom in terisi:
                tabrakan.append(nama)
            terisi.add(kolom)
            nilai[kolom] = ke_angka(isi)
        provinsi.append((nama, nilai))
    return provinsi, total, tabrakan


def main():
    baris_csv, selisih_bulat, masalah = [], [], []
    for pdf in sorted(FOLDER_PDF.glob("*.pdf")):
        for nomor, kode, tahun_awal, catatan in halaman_tabel(pdf):
            provinsi, total, tabrakan = urai_tabel(pdf, nomor)
            if not provinsi or len(provinsi) < 30:
                masalah.append(f"{pdf.name} hlm {nomor}: tabel {TABEL[kode]} tidak terbaca")
                continue
            for nama in tabrakan:
                masalah.append(
                    f"{pdf.name} hlm {nomor} {TABEL[kode]}: dua angka jatuh ke kolom yang sama di baris {nama}"
                )

            for kolom in range(9):
                jumlah = sum(nilai[kolom] or 0 for _, nilai in provinsi)
                selisih = abs(jumlah - (total[kolom] or 0))
                pesan = (
                    f"{pdf.name} hlm {nomor} {TABEL[kode]} kolom {kolom + 1}: "
                    f"jumlah provinsi {jumlah:g}, total buku {total[kolom] or 0:g}"
                )
                if selisih > TOLERANSI_PEMBULATAN:
                    masalah.append(pesan)
                elif selisih > 0.05:
                    selisih_bulat.append(pesan)

            for nama, nilai in provinsi + [("INDONESIA", total)]:
                for i in range(3):
                    terkena, puso, pengendalian = nilai[i * 3 : i * 3 + 3]
                    sementara = bool(catatan) and i == 2
                    baris_csv.append(
                        {
                            "penyakit": TABEL[kode],
                            "provinsi": nama,
                            "tahun": tahun_awal + i,
                            "terkena_ha": "" if terkena is None else terkena,
                            "puso_ha": "" if puso is None else puso,
                            "luas_pengendalian_ha": "" if pengendalian is None else pengendalian,
                            "angka_sementara": "ya" if sementara else "tidak",
                            "catatan": catatan if sementara else "",
                            "berkas_sumber": pdf.name,
                            "halaman_pdf": nomor,
                        }
                    )

    with KELUARAN.open("w", newline="", encoding="utf-8") as berkas:
        penulis = csv.DictWriter(berkas, fieldnames=list(baris_csv[0].keys()))
        penulis.writeheader()
        penulis.writerows(baris_csv)

    print(f"{len(baris_csv)} baris ditulis ke {KELUARAN.name}")
    ringkas = {}
    for b in baris_csv:
        kunci = (b["berkas_sumber"], b["halaman_pdf"], b["penyakit"])
        ringkas.setdefault(kunci, set()).add(b["provinsi"])
    for (berkas_sumber, halaman, penyakit), nama in sorted(ringkas.items()):
        print(f"  {berkas_sumber} hlm {halaman}: {penyakit}, {len(nama) - 1} provinsi")
    print(f"Kolom dengan selisih pembulatan (<= {TOLERANSI_PEMBULATAN}): {len(selisih_bulat)}")
    if masalah:
        print("PERIKSA:")
        for m in masalah:
            print("  " + m)
        sys.exit(1)
    print("Tidak ada kolom yang selisihnya melebihi toleransi.")


if __name__ == "__main__":
    main()
