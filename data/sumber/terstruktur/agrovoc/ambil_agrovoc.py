"""Ambil konsep AGROVOC untuk penyakit daun padi, patogen, dan vektor virusnya.

Langkah 1: cari konsep lewat REST API Skosmos (cepat).
Langkah 2: ambil label, sinonim, dan induk tiap konsep lewat SPARQL.

Pencarian regex langsung di endpoint SPARQL terlalu berat dan kena timeout,
jadi pencarian dipisah ke REST API.

Jalankan dari folder ini:
    python ambil_agrovoc.py
"""

import csv
import json
import urllib.parse
import urllib.request
from pathlib import Path

DI_SINI = Path(__file__).resolve().parent
KELUARAN = DI_SINI / "konsep_penyakit_daun_padi.csv"
REST = "https://agrovoc.fao.org/browse/rest/v1/search"
SPARQL = "https://agrovoc.fao.org/sparql"
AGEN = "rice-leaf-disease-kb-research/0.1 (course project)"

ISTILAH = [
    "tungro*", "rice blast*", "blast disease*", "Pyricularia*", "Magnaporthe*",
    "Xanthomonas oryzae*", "bacterial blight*", "bacterial leaf*", "*leaf streak*",
    "brown spot*", "Cochliobolus miyabeanus", "Bipolaris*", "Helminthosporium oryzae",
    "Cercospora*", "leaf scald*", "Microdochium*", "Monographella*",
    "sheath blight*", "Rhizoctonia solani", "Thanatephorus*",
    "leaf smut*", "Entyloma*", "*grassy stunt*", "*ragged stunt*",
    "Nephotettix*", "Nilaparvata*", "rice", "Oryza sativa", "rice diseases",
    "leaf spots", "blight", "plant diseases", "fungal diseases",
    "bacterial diseases", "bacterioses", "viroses", "plant viruses",
]


def ambil_json(url, parameter):
    alamat = url + "?" + urllib.parse.urlencode(parameter)
    permintaan = urllib.request.Request(
        alamat, headers={"User-Agent": AGEN, "Accept": "application/json"}
    )
    with urllib.request.urlopen(permintaan, timeout=90) as jawaban:
        return json.loads(jawaban.read().decode("utf-8"))


def cari(istilah):
    hasil = ambil_json(REST, {"query": istilah, "lang": "en", "vocab": "agrovoc", "maxhits": 40})
    return [(h["uri"], h.get("prefLabel", "")) for h in hasil.get("results", [])]


def rincian(daftar_uri):
    nilai = " ".join(f"<{u}>" for u in daftar_uri)
    kueri = f"""
PREFIX skos: <http://www.w3.org/2004/02/skos/core#>
SELECT ?konsep ?label_en
       (GROUP_CONCAT(DISTINCT ?alt; separator=" | ") AS ?alt_en)
       (GROUP_CONCAT(DISTINCT ?label_induk; separator=" | ") AS ?induk_en)
WHERE {{
  VALUES ?konsep {{ {nilai} }}
  ?konsep skos:prefLabel ?label_en . FILTER(lang(?label_en) = "en")
  OPTIONAL {{ ?konsep skos:altLabel ?alt . FILTER(lang(?alt) = "en") }}
  OPTIONAL {{ ?konsep skos:broader ?induk .
             ?induk skos:prefLabel ?label_induk . FILTER(lang(?label_induk) = "en") }}
}}
GROUP BY ?konsep ?label_en
"""
    # AGROVOC tidak punya label bahasa Indonesia (kode "id" tidak ada di daftar
    # bahasanya), jadi label Indonesia harus kita isi sendiri di ontologi.
    hasil = ambil_json(SPARQL, {"query": kueri, "format": "application/sparql-results+json"})
    baris = []
    for b in hasil["results"]["bindings"]:
        baris.append({k: b.get(k, {}).get("value", "") for k in
                      ("konsep", "label_en", "alt_en", "induk_en")})
    return baris


def main():
    ditemukan = {}
    for istilah in ISTILAH:
        for uri, label in cari(istilah):
            ditemukan.setdefault(uri, {"label": label, "istilah": set()})["istilah"].add(istilah)
    print(f"{len(ditemukan)} konsep ditemukan dari {len(ISTILAH)} istilah pencarian")

    uri_semua = sorted(ditemukan)
    baris = []
    for awal in range(0, len(uri_semua), 40):
        baris.extend(rincian(uri_semua[awal:awal + 40]))
    for b in baris:
        b["istilah_pencarian"] = " | ".join(sorted(ditemukan[b["konsep"]]["istilah"]))
    baris.sort(key=lambda b: b["label_en"].lower())

    with KELUARAN.open("w", newline="", encoding="utf-8") as berkas:
        penulis = csv.DictWriter(
            berkas,
            fieldnames=["konsep", "label_en", "alt_en", "induk_en", "istilah_pencarian"],
        )
        penulis.writeheader()
        penulis.writerows(baris)
    print(f"{len(baris)} baris ditulis ke {KELUARAN.name}")


if __name__ == "__main__":
    main()
