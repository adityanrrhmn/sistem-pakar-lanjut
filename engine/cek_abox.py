"""Pemeriksa ABox kasus terhadap kosakata ontologi.

Ini alat deterministik untuk "agen DB": agen tidak menebak apakah sebuah kelas,
properti, atau individu ada, tetapi memanggil fungsi di sini dan meneruskan
jawabannya.

    from engine.cek_abox import periksa_abox, katalog

    katalog()              -> kosakata yang boleh dipakai LLM saat menyusun ABox
    periksa_abox(turtle)   -> laporan: istilah tak dikenal, pelanggaran, peringatan

Dari baris perintah:
    python engine/cek_abox.py kasus.ttl
    python engine/cek_abox.py --katalog

Pemeriksaan ini harus dijalankan SEBELUM closure OWL. rdfs:domain dan rdfs:range
adalah aturan inferensi, bukan validasi: kalau ABox yang salah langsung masuk
reasoner, objek yang keliru justru diberi tipe sesuai range.
"""

import difflib
import json
import os
import re
import sys
from functools import lru_cache
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import OWL, RDF, RDFS, SKOS, XSD

AKAR = Path(__file__).resolve().parent.parent
BERKAS_KOSAKATA = (AKAR / "ontology" / "padi.ttl", AKAR / "data" / "kb.ttl", AKAR / "data" / "rules.ttl")

NS = "http://example.org/padi#"
PADI = Namespace(NS)

# Kelas yang individunya boleh dibuat di ABox kasus. Individu kelas lain
# (penyakit, gejala, fase, dan seterusnya) hanya boleh dirujuk, tidak ditambah.
KELAS_KASUS = {PADI.Pengamatan, PADI.SampelRumpun, PADI.Lesi, PADI.Varietas}
TIPE_ANGKA = {XSD.decimal, XSD.integer, XSD.double, XSD.float}


def _nama(istilah):
    teks = str(istilah)
    return "padi:" + teks[len(NS):] if teks.startswith(NS) else teks


def _lokal(istilah):
    return str(istilah)[len(NS):]


def _normal(teks):
    return re.sub(r"[^a-z0-9]", "", teks.lower())


KATA_UMUM = {"atau", "dan", "yang", "dari", "pada", "di", "ke", "oleh", "saat", "untuk", "dengan"}


def _kata(teks):
    """Pecah nama camelCase atau kalimat menjadi himpunan kata bermakna."""
    teks = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", teks)
    return {k for k in re.findall(r"[a-z0-9]+", teks.lower()) if len(k) > 2 and k not in KATA_UMUM}


class Kosakata:
    """Isi ontologi dan basis pengetahuan dalam bentuk yang cepat ditanya."""

    def __init__(self, graf):
        self.graf = graf
        self.kelas = {s for s in graf.subjects(RDF.type, OWL.Class) if str(s).startswith(NS)}
        self.properti_objek = set(graf.subjects(RDF.type, OWL.ObjectProperty))
        self.properti_data = set(graf.subjects(RDF.type, OWL.DatatypeProperty))
        self.properti = self.properti_objek | self.properti_data
        self.individu = {
            s for s, _, kelas in graf.triples((None, RDF.type, None))
            if kelas in self.kelas and str(s).startswith(NS)
        }
        self.semua = self.kelas | self.properti | self.individu

    def tipe(self, individu, graf_lain=None):
        """Semua kelas individu, termasuk kelas induknya."""
        langsung = set(self.graf.objects(individu, RDF.type))
        if graf_lain is not None:
            langsung |= set(graf_lain.objects(individu, RDF.type))
        semua = set()
        for kelas in langsung:
            semua |= set(self.graf.transitive_objects(kelas, RDFS.subClassOf))
        return semua

    def individu_kelas(self, kelas):
        return sorted(i for i in self.individu if kelas in self.tipe(i))

    def asal(self, properti):
        return str(self.graf.value(properti, PADI.asalFakta) or "")

    def teks(self, istilah, predikat):
        nilai = self.graf.value(istilah, predikat)
        return str(nilai) if nilai is not None else ""

    def saran(self, istilah, calon, jumlah=3):
        """Istilah terdekat: kemiripan ejaan nama, label, dan sinonim, ditambah
        jumlah kata yang sama dengan nama, label, sinonim, dan keterangan."""
        dicari = _lokal(istilah)
        kata_dicari = _kata(dicari)
        nilai = []
        for c in calon:
            sebutan = [_lokal(c)] + [
                str(teks) for predikat in (RDFS.label, SKOS.altLabel) for teks in self.graf.objects(c, predikat)
            ]
            ejaan = max(difflib.SequenceMatcher(None, _normal(dicari), _normal(s)).ratio() for s in sebutan)
            kata_calon = set()
            for teks in sebutan + [self.teks(c, RDFS.comment)]:
                kata_calon |= _kata(teks)
            sama = len(kata_dicari & kata_calon)
            if sama or ejaan >= 0.6:
                nilai.append((sama, ejaan, _nama(c)))
        nilai.sort(key=lambda n: (-n[0], -n[1], n[2]))
        return [nama for _, _, nama in nilai[:jumlah]]


@lru_cache(maxsize=1)
def muat_kosakata():
    """Kosakata dari berkas TTL, atau dari GraphDB bila PADI_KOSAKATA=graphdb.

    Isinya sama; pilihan GraphDB membuat pemeriksa benar-benar bertanya ke
    database yang sama dengan yang dipakai agen DB.
    """
    if os.environ.get("PADI_KOSAKATA", "").lower() == "graphdb":
        try:
            from engine.graphdb import graf_eksplisit
        except ImportError:  # dijalankan sebagai skrip
            from graphdb import graf_eksplisit
        return Kosakata(graf_eksplisit())
    graf = Graph()
    for berkas in BERKAS_KOSAKATA:
        graf.parse(berkas, format="turtle")
    return Kosakata(graf)


def katalog(kosakata=None):
    """Kosakata yang boleh dipakai saat menyusun ABox kasus, untuk prompt LLM."""
    k = kosakata or muat_kosakata()
    properti = []
    for p in sorted(k.properti):
        if k.asal(p) != "masukan":
            continue
        rentang = k.graf.value(p, RDFS.range)
        butir = {
            "properti": _nama(p),
            "label": k.teks(p, RDFS.label),
            "keterangan": k.teks(p, RDFS.comment),
            "subjek": _nama(k.graf.value(p, RDFS.domain)),
            "nilai": _nama(rentang),
            "jenis": "objek" if p in k.properti_objek else "data",
        }
        if p in k.properti_objek:
            pilihan = [
                {"istilah": _nama(i), "label": k.teks(i, RDFS.label), "keterangan": k.teks(i, RDFS.comment)}
                for i in k.individu_kelas(rentang)
            ]
            if pilihan:
                butir["pilihan"] = pilihan
            # Untuk kelas kasus, LLM boleh membuat individu baru di luar pilihan
            # (misalnya varietas yang belum ada di basis pengetahuan).
            butir["boleh_individu_baru"] = rentang in KELAS_KASUS
        properti.append(butir)
    return {
        "prefix": {"padi": NS},
        "kelas_kasus": [
            {"kelas": _nama(c), "label": k.teks(c, RDFS.label), "keterangan": k.teks(c, RDFS.comment)}
            for c in sorted(KELAS_KASUS)
        ],
        "properti_masukan": properti,
    }


def periksa_abox(turtle, kosakata=None):
    """Periksa ABox kasus (teks Turtle). Kembalikan laporan berbentuk dict.

    kosakata: objek Kosakata yang dipakai sebagai acuan; bawaannya muat_kosakata().
    """
    k = kosakata or muat_kosakata()
    laporan = {"valid": False, "jumlah_triple": 0, "tidak_dikenal": [], "pelanggaran": [], "peringatan": []}

    abox = Graph()
    try:
        abox.parse(data=turtle, format="turtle")
    except Exception as galat:  # rdflib melempar beberapa jenis galat sintaks
        laporan["pelanggaran"].append({"aturan": "sintaks", "pesan": f"Turtle tidak bisa dibaca: {galat}"})
        return laporan
    laporan["jumlah_triple"] = len(abox)

    def tidak_dikenal(istilah, jenis, calon, triple):
        laporan["tidak_dikenal"].append(
            {"istilah": _nama(istilah), "jenis": jenis, "saran": k.saran(istilah, calon), "triple": triple}
        )

    def langgar(aturan, pesan, triple):
        laporan["pelanggaran"].append({"aturan": aturan, "pesan": pesan, "triple": triple})

    def ringkas(simpul):
        """Tulis IRI dengan prefix yang dipakai ABox, supaya laporan mudah dibaca."""
        if simpul == RDF.type:
            return "a"
        if not isinstance(simpul, URIRef):
            return repr(str(simpul))
        try:
            return abox.namespace_manager.qname(simpul)
        except Exception:
            return _nama(simpul)

    for s, p, o in sorted(abox):
        triple = f"{ringkas(s)} {ringkas(p)} {ringkas(o)}"

        if s in k.semua:
            langgar("kosakata", f"{_nama(s)} adalah istilah kosakata dan tidak boleh diubah di ABox kasus.", triple)
            continue

        if p == RDF.type:
            if not str(o).startswith(NS):
                continue
            if o not in k.kelas:
                tidak_dikenal(o, "kelas", k.kelas, triple)
            elif o not in KELAS_KASUS:
                langgar(
                    "kelas kasus",
                    f"Individu baru {_nama(o)} tidak boleh dibuat di ABox kasus; rujuk individu yang sudah ada.",
                    triple,
                )
            continue

        if not str(p).startswith(NS):
            continue
        if p not in k.properti:
            tidak_dikenal(p, "properti", k.properti, triple)
            continue

        asal = k.asal(p)
        if asal != "masukan":
            langgar(
                "asal fakta",
                f"{_nama(p)} adalah properti {asal}; nilainya hanya boleh berasal dari "
                + ("rule atau closure OWL." if asal == "turunan" else "basis pengetahuan."),
                triple,
            )
            continue

        domain, rentang = k.graf.value(p, RDFS.domain), k.graf.value(p, RDFS.range)
        tipe_subjek = k.tipe(s, abox)
        if not tipe_subjek:
            laporan["peringatan"].append({"pesan": f"{_nama(s)} belum diberi rdf:type.", "triple": triple})
        elif domain not in tipe_subjek:
            langgar("domain", f"{_nama(p)} hanya untuk {_nama(domain)}, tetapi {_nama(s)} bukan {_nama(domain)}.", triple)

        if p in k.properti_data:
            if not isinstance(o, Literal):
                langgar("range", f"{_nama(p)} butuh nilai literal, bukan IRI.", triple)
            elif rentang in TIPE_ANGKA:
                try:
                    float(o)
                except (TypeError, ValueError):
                    langgar("range", f"{_nama(p)} butuh angka, tetapi nilainya {str(o)!r}.", triple)
            continue

        if not isinstance(o, URIRef):
            langgar("range", f"{_nama(p)} butuh individu {_nama(rentang)}, bukan literal.", triple)
            continue
        tipe_objek = k.tipe(o, abox)
        if not tipe_objek:
            if str(o).startswith(NS):
                tidak_dikenal(o, "individu", k.individu_kelas(rentang), triple)
            else:
                laporan["peringatan"].append({"pesan": f"{_nama(o)} belum diberi rdf:type.", "triple": triple})
        elif rentang not in tipe_objek:
            langgar("range", f"{_nama(p)} butuh {_nama(rentang)}, tetapi {_nama(o)} bukan {_nama(rentang)}.", triple)

    laporan["valid"] = not laporan["tidak_dikenal"] and not laporan["pelanggaran"]
    return laporan


def main(argumen):
    if argumen == ["--katalog"]:
        print(json.dumps(katalog(), ensure_ascii=False, indent=2))
        return 0
    if len(argumen) != 1:
        print(__doc__)
        return 2
    laporan = periksa_abox(Path(argumen[0]).read_text(encoding="utf-8"))
    print(json.dumps(laporan, ensure_ascii=False, indent=2))
    return 0 if laporan["valid"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
