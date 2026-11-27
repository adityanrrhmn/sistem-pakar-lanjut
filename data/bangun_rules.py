"""Bangun data/rules.ttl: tiap rule sebagai individu padi:Rule yang bisa ditanyakan lewat SPARQL.

    python data/bangun_rules.py

Sumbernya rules/tabel_rules.csv (nama, penjelasan, sumber) dan rules/L*.ru
(syarat dan kesimpulan). Jalankan ulang setiap kali salah satunya berubah.

Struktur syarat dibaca dari aljabar SPARQL tiap rule:
  membutuhkanSemua      butir di pola wajib
  membutuhkanSalahSatu  butir di cabang UNION dan di daftar FILTER ... IN (...)
  menolak               butir di dalam FILTER NOT EXISTS
Ini ringkasan untuk keperluan bertanya, bukan pengganti rule. Syarat angka
(misalnya suhu 25 sampai 34) tidak ikut; yang tercatat hanya propertinya.
"""

import sys
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, OWL, RDF, RDFS
from rdflib.plugins.sparql.parserutils import CompValue

AKAR = Path(__file__).resolve().parent.parent
if str(AKAR) not in sys.path:
    sys.path.insert(0, str(AKAR))

from engine.reasoner import metadata_rules, muat_rules  # noqa: E402

KELUARAN = AKAR / "data" / "rules.ttl"
NS = "http://example.org/padi#"
PADI = Namespace(NS)


def iri_padi(simpul):
    """Semua IRI padi: di dalam sebuah potongan aljabar, apa pun bentuknya."""
    if isinstance(simpul, URIRef):
        if str(simpul).startswith(NS):
            yield simpul
    elif isinstance(simpul, CompValue):
        for nilai in simpul.values():
            yield from iri_padi(nilai)
    elif isinstance(simpul, (list, tuple, set)):
        for anak in simpul:
            yield from iri_padi(anak)


def urai_ekspresi(ekspresi, hasil):
    """Cari NOT EXISTS dan IN di dalam ekspresi FILTER."""
    if isinstance(ekspresi, CompValue):
        if ekspresi.name == "Builtin_NOTEXISTS":
            hasil["menolak"].update(iri_padi(ekspresi))
            return
        if ekspresi.name == "RelationalExpression" and ekspresi.get("op") == "IN":
            hasil["salah_satu"].update(iri_padi(ekspresi.get("other")))
            return
        for nilai in ekspresi.values():
            urai_ekspresi(nilai, hasil)
    elif isinstance(ekspresi, (list, tuple)):
        for anak in ekspresi:
            urai_ekspresi(anak, hasil)


def urai_pola(simpul, dalam_union, hasil):
    if isinstance(simpul, CompValue):
        if simpul.name == "BGP":
            hasil["salah_satu" if dalam_union else "semua"].update(iri_padi(simpul.get("triples")))
            return
        if simpul.name == "Union":
            urai_pola(simpul.get("p1"), True, hasil)
            urai_pola(simpul.get("p2"), True, hasil)
            return
        for kunci, nilai in simpul.items():
            if kunci == "expr":
                urai_ekspresi(nilai, hasil)
            else:
                urai_pola(nilai, dalam_union, hasil)
    elif isinstance(simpul, (list, tuple)):
        for anak in simpul:
            urai_pola(anak, dalam_union, hasil)


def main():
    tbox = Graph()
    tbox.parse(AKAR / "ontology" / "padi.ttl", format="turtle")
    properti = set(tbox.subjects(RDF.type, OWL.ObjectProperty)) | set(tbox.subjects(RDF.type, OWL.DatatypeProperty))

    g = Graph()
    g.bind("padi", PADI)
    g.bind("dcterms", DCTERMS)
    meta = metadata_rules()

    for rule in muat_rules():
        syarat = {"semua": set(), "salah_satu": set(), "menolak": set()}
        urai_pola(rule.kueri.algebra, False, syarat)
        # Butir yang wajib tidak perlu diulang sebagai alternatif.
        syarat["salah_satu"] -= syarat["semua"]

        kepala = set(iri_padi(list(rule.kepala)))
        kelas_di_kepala = {o for s, p, o in rule.kepala if p == RDF.type}

        subjek = PADI[rule.id]
        info = meta[rule.id]
        g.add((subjek, RDF.type, PADI.Rule))
        # Literal polos, bukan bertipe xsd:string: RDFLib tidak menyamakan keduanya di
        # FILTER ... IN ("L1", "L2"), sedangkan GraphDB menyamakan.
        g.add((subjek, PADI.idRule, Literal(rule.id)))
        g.add((subjek, PADI.strataRule, Literal(rule.strata)))
        g.add((subjek, PADI.statusSumber, Literal(info["status_sumber"])))
        g.add((subjek, RDFS.label, Literal(info["nama"], lang="id")))
        g.add((subjek, RDFS.comment, Literal(info["penjelasan"], lang="id")))
        g.add((subjek, DCTERMS.source, Literal(info["sumber"])))

        for kunci, predikat in (
            ("semua", PADI.membutuhkanSemua),
            ("salah_satu", PADI.membutuhkanSalahSatu),
            ("menolak", PADI.menolak),
        ):
            for iri in syarat[kunci]:
                if iri in properti:
                    g.add((subjek, PADI.memakaiProperti, iri))
                else:
                    g.add((subjek, predikat, iri))
        for iri in kepala - kelas_di_kepala:
            g.add((subjek, PADI.menghasilkanProperti if iri in properti else PADI.menyimpulkan, iri))

    g.serialize(destination=str(KELUARAN), format="turtle")
    print(f"{len(set(g.subjects(RDF.type, PADI.Rule)))} rule, {len(g)} triple ditulis ke {KELUARAN.name}")


if __name__ == "__main__":
    main()
