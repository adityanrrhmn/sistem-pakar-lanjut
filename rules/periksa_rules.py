"""Periksa konsistensi tabel_rules.csv terhadap kosakata.csv.

Jalankan setiap kali salah satu berkas diubah:
    python periksa_rules.py

Yang diperiksa:
- setiap istilah di kolom `jika` dan `maka` terdaftar di kosakata.csv
- tidak ada ID rule atau istilah yang ganda
- kurung seimbang
- rule yang dirujuk di kolom `catatan` benar-benar ada
"""

import csv
import re
import sys
from collections import Counter
from pathlib import Path

DI_SINI = Path(__file__).resolve().parent
KATA_KUNCI = {"ATAU", "TIDAK", "ADA", "FILTER", "IN", "AVG", "SUM", "COUNT", "BIND", "IF", "a"}


def baca(nama):
    with (DI_SINI / nama).open(encoding="utf-8", newline="") as berkas:
        return list(csv.DictReader(berkas))


def main():
    rules, kosakata = baca("tabel_rules.csv"), baca("kosakata.csv")
    terdaftar = [k["istilah"] for k in kosakata]
    id_rule = [r["id"] for r in rules]
    masalah = []

    for nama, jumlah in Counter(terdaftar).items():
        if jumlah > 1:
            masalah.append(f"istilah ganda di kosakata: {nama}")
    for nama, jumlah in Counter(id_rule).items():
        if jumlah > 1:
            masalah.append(f"ID rule ganda: {nama}")

    for r in rules:
        if r["strata"] != r["id"].split("-")[1]:
            masalah.append(f"{r['id']}: kolom strata tidak cocok dengan ID")
        for kolom in ("jika", "maka"):
            teks = r[kolom]
            if teks.count("(") != teks.count(")") or teks.count("{") != teks.count("}"):
                masalah.append(f"{r['id']} {kolom}: kurung tidak seimbang")
            tanpa_variabel = re.sub(r"\?[A-Za-z]+", " ", teks)
            for kata in re.findall(r"[A-Za-z][A-Za-z0-9]*", tanpa_variabel):
                if kata not in KATA_KUNCI and kata not in terdaftar:
                    masalah.append(f"{r['id']} {kolom}: istilah '{kata}' tidak ada di kosakata")
        for rujukan in re.findall(r"R-L\d-\d\d", r["catatan"]):
            if rujukan not in id_rule:
                masalah.append(f"{r['id']} catatan: merujuk {rujukan} yang tidak ada")

    per_strata = Counter(r["strata"] for r in rules)
    print(f"{len(rules)} rules: " + ", ".join(f"{s} {n}" for s, n in sorted(per_strata.items())))
    print(f"{len(kosakata)} istilah di kosakata")
    if masalah:
        print("MASALAH:")
        for m in masalah:
            print("  " + m)
        sys.exit(1)
    print("Lolos.")


if __name__ == "__main__":
    main()
