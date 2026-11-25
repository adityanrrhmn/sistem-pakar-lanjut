"""Bangun data/kb.ttl dari data/kb/*.csv.

    python data/bangun_kb.py

CSV adalah sumber kebenaran; kb.ttl jangan diedit tangan. Nilai jamak dalam
satu sel dipisah dengan " | ".
"""

import csv
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, RDF, RDFS, SKOS, XSD

DI_SINI = Path(__file__).resolve().parent
FOLDER_CSV = DI_SINI / "kb"
KELUARAN = DI_SINI / "kb.ttl"

PADI = Namespace("http://example.org/padi#")
AGROVOC = Namespace("http://aims.fao.org/aos/agrovoc/")
WD = Namespace("http://www.wikidata.org/entity/")


def baca(nama):
    with (FOLDER_CSV / nama).open(encoding="utf-8", newline="") as berkas:
        return list(csv.DictReader(berkas))


def pecah(sel):
    return [bagian.strip() for bagian in (sel or "").split("|") if bagian.strip()]


def tambah_umum(g, subjek, baris):
    """Label, sinonim, definisi, sumber, dan tautan keluar yang kolomnya ada di baris."""
    g.add((subjek, RDFS.label, Literal(baris["label_id"], lang="id")))
    for sinonim in pecah(baris.get("alt_label")):
        g.add((subjek, SKOS.altLabel, Literal(sinonim)))
    if baris.get("definisi"):
        g.add((subjek, RDFS.comment, Literal(baris["definisi"], lang="id")))
    if baris.get("sumber"):
        g.add((subjek, DCTERMS.source, Literal(baris["sumber"])))
    for kode in pecah(baris.get("agrovoc_exact")):
        g.add((subjek, SKOS.exactMatch, AGROVOC[kode]))
    for kode in pecah(baris.get("agrovoc_close")):
        g.add((subjek, SKOS.closeMatch, AGROVOC[kode]))
    for qid in pecah(baris.get("wikidata")):
        g.add((subjek, SKOS.exactMatch, WD[qid]))


def main():
    g = Graph()
    g.bind("padi", PADI)
    g.bind("agrovoc", AGROVOC)
    g.bind("wd", WD)
    g.bind("skos", SKOS)
    g.bind("dcterms", DCTERMS)

    for baris in baca("patogen.csv"):
        subjek = PADI[baris["istilah"]]
        g.add((subjek, RDF.type, PADI.Patogen))
        g.add((subjek, PADI.golonganPatogen, PADI[baris["golongan"]]))
        g.add((subjek, PADI.namaIlmiah, Literal(baris["nama_ilmiah"], datatype=XSD.string)))
        baris = dict(baris, label_id=baris["nama_ilmiah"])
        tambah_umum(g, subjek, baris)

    for baris in baca("penyakit.csv"):
        subjek = PADI[baris["istilah"]]
        g.add((subjek, RDF.type, PADI[baris["kelas"]]))
        for patogen in pecah(baris["disebabkan_oleh"]):
            g.add((subjek, PADI.disebabkanOleh, PADI[patogen]))
        tambah_umum(g, subjek, baris)

    for nama in ("gejala.csv", "tindakan.csv"):
        for baris in baca(nama):
            subjek = PADI[baris["istilah"]]
            g.add((subjek, RDF.type, PADI[baris["kelas"]]))
            tambah_umum(g, subjek, baris)

    for baris in baca("faktor_pemicu.csv"):
        subjek = PADI[baris["istilah"]]
        g.add((subjek, RDF.type, PADI.FaktorPemicu))
        tambah_umum(g, subjek, baris)

    for baris in baca("varietas.csv"):
        subjek = PADI[baris["istilah"]]
        g.add((subjek, RDF.type, PADI.Varietas))
        for penyakit in pecah(baris["tahan_terhadap"]):
            g.add((subjek, PADI.tahanTerhadap, PADI[penyakit]))
        tambah_umum(g, subjek, dict(baris, definisi=baris["catatan"]))

    # Fakta relasi. Setiap fakta dicatat sumbernya lewat reifikasi ringan di
    # kolom CSV; di graf cukup triple-nya, supaya closure OWL tetap sederhana.
    relasi = [
        ("penyakit_gejala.csv", "penyakit", PADI.menimbulkanGejala, "gejala"),
        ("tindakan_penyakit.csv", "tindakan", PADI.mengendalikan, "penyakit"),
        ("penyakit_pemicu.csv", "penyakit", PADI.dipicuOleh, "faktor"),
    ]
    for nama, kolom_subjek, predikat, kolom_objek in relasi:
        for baris in baca(nama):
            g.add((PADI[baris[kolom_subjek]], predikat, PADI[baris[kolom_objek]]))

    periksa_rujukan(g)
    g.serialize(destination=str(KELUARAN), format="turtle")
    print(f"{len(g)} triple ditulis ke {KELUARAN.name}")


def periksa_rujukan(g):
    """Hentikan bila ada istilah yang dirujuk tetapi tidak didefinisikan,
    atau objek relasi yang kelasnya tidak sesuai range di TBox."""
    tbox = Graph()
    tbox.parse(DI_SINI.parent / "ontology" / "padi.ttl", format="turtle")
    gabung = tbox + g

    def kelas_dari(simpul):
        semua = set()
        for kelas in gabung.objects(simpul, RDF.type):
            semua |= set(tbox.transitive_objects(kelas, RDFS.subClassOf))
        return semua

    masalah = []
    for s, p, o in g:
        if not str(p).startswith(str(PADI)) or not isinstance(o, URIRef):
            continue
        for simpul, peran in ((s, RDFS.domain), (o, RDFS.range)):
            harapan = tbox.value(p, peran)
            tipe = kelas_dari(simpul)
            if not tipe:
                masalah.append(f"{simpul.split('#')[1]} dirujuk tetapi tidak didefinisikan")
            elif harapan is not None and harapan not in tipe:
                masalah.append(
                    f"{simpul.split('#')[1]} bukan {harapan.split('#')[1]} (dipakai di {p.split('#')[1]})"
                )
    if masalah:
        raise SystemExit("Rujukan bermasalah:\n  " + "\n  ".join(sorted(set(masalah))))


if __name__ == "__main__":
    main()
