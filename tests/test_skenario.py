"""Jalankan setiap skenario di tests/skenario/ lewat engine dan bandingkan dengan harapannya.

Format skenario (satu berkas YAML per kasus):

    id: S01
    deskripsi: "..."
    fakta:              # triple "s p o" yang menjadi ABox kasus
      - "kasus:o a padi:Pengamatan"
    harapan_ada:        # harus ada setelah inferensi
      - "kasus:o padi:didugaTerserang padi:BlasDaun"
      - "kasus:o padi:keparahanHDB 64.44"      # angka dibandingkan dengan toleransi 0,01
    harapan_tidak_ada:  # tidak boleh ada; "*" berarti nilai apa pun
      - "kasus:o padi:punyaAlert *"
    harapan_rule:       # rule yang harus terpicu
      - R-L2-01
"""

from pathlib import Path

import pytest
import yaml
from rdflib import Literal, Namespace, URIRef
from rdflib.namespace import RDF

from engine.reasoner import jalankan, muat_rules, rule_terpicu

AKAR = Path(__file__).resolve().parent.parent
BERKAS = sorted((AKAR / "tests" / "skenario").glob("S*.yaml"))
PREFIX = {"padi": "http://example.org/padi#", "kasus": "http://example.org/kasus#"}
AWALAN = "".join(f"@prefix {p}: <{iri}> .\n" for p, iri in PREFIX.items())
TOLERANSI = 0.01

_hasil = {}


def muat(berkas):
    return yaml.safe_load(berkas.read_text(encoding="utf-8"))


def jalankan_skenario(berkas):
    """Tiap skenario dijalankan sekali; hasilnya dipakai beberapa tes."""
    if berkas not in _hasil:
        skenario = muat(berkas)
        turtle = AWALAN + "".join(f"{fakta} .\n" for fakta in skenario["fakta"])
        _hasil[berkas] = (skenario, jalankan(turtle))
    return _hasil[berkas]


def simpul(teks):
    if teks == "a":
        return RDF.type
    prefix, _, lokal = teks.partition(":")
    return URIRef(PREFIX[prefix] + lokal)


def urai(harapan):
    s, p, o = harapan.split()
    try:
        return simpul(s), simpul(p), float(o)
    except ValueError:
        return simpul(s), simpul(p), None if o == "*" else simpul(o)


def ada(graf, harapan):
    s, p, o = urai(harapan)
    if isinstance(o, float):
        return any(
            isinstance(nilai, Literal) and abs(float(nilai) - o) <= TOLERANSI for nilai in graf.objects(s, p)
        )
    return (s, p, o) in graf


@pytest.mark.parametrize("berkas", BERKAS, ids=lambda b: b.stem)
def test_skenario(berkas):
    skenario, hasil = jalankan_skenario(berkas)
    kurang = [h for h in skenario["harapan_ada"] if not ada(hasil.graf, h)]
    berlebih = [h for h in skenario["harapan_tidak_ada"] if ada(hasil.graf, h)]
    terpicu = set(rule_terpicu(hasil))
    tidak_terpicu = [r for r in skenario["harapan_rule"] if r not in terpicu]
    assert not kurang, f"{skenario['deskripsi']}: fakta yang diharapkan tidak muncul"
    assert not berlebih, f"{skenario['deskripsi']}: fakta yang tidak diharapkan muncul"
    assert not tidak_terpicu, f"{skenario['deskripsi']}: rule tidak terpicu"


def test_ada_cukup_skenario():
    assert len(BERKAS) >= 20


def test_setiap_rule_terpicu_di_setidaknya_satu_skenario():
    terpicu = set()
    for berkas in BERKAS:
        terpicu |= set(rule_terpicu(jalankan_skenario(berkas)[1]))
    semua = {r.id for r in muat_rules()}
    assert semua - terpicu == set(), "rule tanpa skenario yang memicunya"


def test_harapan_skenario_memakai_istilah_yang_ada():
    """Salah ketik di harapan_tidak_ada akan lolos diam-diam, jadi istilahnya diperiksa."""
    from engine.cek_abox import muat_kosakata

    k = muat_kosakata()
    padi = Namespace(PREFIX["padi"])
    for berkas in BERKAS:
        skenario = muat(berkas)
        for harapan in skenario["harapan_ada"] + skenario["harapan_tidak_ada"]:
            for bagian in harapan.split():
                if bagian.startswith("padi:"):
                    assert padi[bagian[5:]] in k.semua, f"{berkas.name}: {bagian} tidak ada di kosakata"
