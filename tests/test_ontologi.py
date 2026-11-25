"""Tes TBox, basis pengetahuan awal, dan pemeriksa ABox.

    pytest
"""

import csv
from pathlib import Path

import owlrl
import pytest
from rdflib import Graph, Namespace
from rdflib.namespace import OWL, RDF, RDFS

from engine.cek_abox import BERKAS_KOSAKATA, katalog, muat_kosakata, periksa_abox

AKAR = Path(__file__).resolve().parent.parent
PADI = Namespace("http://example.org/padi#")
KASUS = Namespace("http://example.org/kasus#")

AWALAN = """
@prefix padi:  <http://example.org/padi#> .
@prefix kasus: <http://example.org/kasus#> .
"""


def baris_kosakata():
    with (AKAR / "rules" / "kosakata.csv").open(encoding="utf-8", newline="") as berkas:
        return list(csv.DictReader(berkas))


# ------------------------------------------------------------------ kosakata


@pytest.mark.parametrize("baris", baris_kosakata(), ids=lambda b: b["istilah"])
def test_istilah_rules_ada_di_ontologi(baris):
    """Setiap istilah yang dipakai tabel rules harus ada, dengan jenis yang sama."""
    k = muat_kosakata()
    istilah = PADI[baris["istilah"]]
    kumpulan = {"kelas": k.kelas, "properti": k.properti, "individu": k.individu}[baris["jenis"]]
    assert istilah in kumpulan


@pytest.mark.parametrize(
    "baris", [b for b in baris_kosakata() if b["jenis"] == "properti"], ids=lambda b: b["istilah"]
)
def test_asal_fakta_properti_sama_dengan_kosakata(baris):
    harapan = {"masukan pengguna": "masukan", "hasil rule": "turunan", "KB": "kb"}[baris["asal_fakta"]]
    assert muat_kosakata().asal(PADI[baris["istilah"]]) == harapan


def test_setiap_kelas_dan_properti_punya_label_indonesia_dan_asal():
    k = muat_kosakata()
    for istilah in k.kelas | k.properti:
        label = [teks for teks in k.graf.objects(istilah, RDFS.label) if teks.language == "id"]
        assert label, f"{istilah} tanpa rdfs:label @id"
    for properti in k.properti:
        assert k.asal(properti) in {"masukan", "turunan", "kb"}, f"{properti} tanpa asalFakta"
        assert k.graf.value(properti, RDFS.domain) is not None, f"{properti} tanpa domain"
        assert k.graf.value(properti, RDFS.range) is not None, f"{properti} tanpa range"


def test_katalog_hanya_memuat_properti_masukan():
    isi = katalog()
    nama = {p["properti"] for p in isi["properti_masukan"]}
    assert "padi:mencatatGejala" in nama
    assert "padi:didugaTerserang" not in nama
    assert "padi:disebabkanOleh" not in nama
    gejala = next(p for p in isi["properti_masukan"] if p["properti"] == "padi:mencatatGejala")
    assert len(gejala["pilihan"]) == 26


# ------------------------------------------------------------- pemeriksa ABox


def test_contoh_kasus_valid():
    laporan = periksa_abox((AKAR / "data" / "cases" / "contoh_hdb.ttl").read_text(encoding="utf-8"))
    assert laporan["valid"]
    assert laporan["jumlah_triple"] == 23


def test_properti_tak_dikenal_diberi_saran():
    laporan = periksa_abox(AWALAN + "kasus:o a padi:Pengamatan ; padi:faseTanam padi:Anakan .")
    assert not laporan["valid"]
    temuan = laporan["tidak_dikenal"][0]
    assert (temuan["istilah"], temuan["jenis"]) == ("padi:faseTanam", "properti")
    assert "padi:padaFase" in temuan["saran"]


def test_individu_tak_dikenal_diberi_saran_dari_sinonim():
    laporan = periksa_abox(AWALAN + "kasus:o a padi:Pengamatan ; padi:mencatatGejala padi:BercakBelahKetupat .")
    temuan = laporan["tidak_dikenal"][0]
    assert temuan["jenis"] == "individu"
    assert temuan["saran"][0] == "padi:BercakRuncingDuaUjung"


def test_kelas_tak_dikenal():
    laporan = periksa_abox(AWALAN + "kasus:x a padi:Petak .")
    assert laporan["tidak_dikenal"][0]["jenis"] == "kelas"


def test_properti_turunan_ditolak():
    laporan = periksa_abox(AWALAN + "kasus:o a padi:Pengamatan ; padi:didugaTerserang padi:BlasDaun .")
    assert not laporan["valid"]
    assert laporan["pelanggaran"][0]["aturan"] == "asal fakta"


def test_range_objek_salah():
    laporan = periksa_abox(AWALAN + "kasus:o a padi:Pengamatan ; padi:padaFase padi:Tungro .")
    assert laporan["pelanggaran"][0]["aturan"] == "range"


def test_range_angka_salah():
    laporan = periksa_abox(AWALAN + 'kasus:o a padi:Pengamatan ; padi:suhuUdara "panas" .')
    assert laporan["pelanggaran"][0]["aturan"] == "range"


def test_domain_salah():
    laporan = periksa_abox(AWALAN + "kasus:s a padi:SampelRumpun ; padi:padaFase padi:Anakan .")
    assert laporan["pelanggaran"][0]["aturan"] == "domain"


def test_individu_referensi_tidak_boleh_ditambah():
    laporan = periksa_abox(AWALAN + "kasus:g a padi:GejalaDaun .")
    assert laporan["pelanggaran"][0]["aturan"] == "kelas kasus"


def test_istilah_kosakata_tidak_boleh_diubah():
    laporan = periksa_abox(AWALAN + "padi:Tungro padi:mencatatGejala padi:TanamanKerdil .")
    assert laporan["pelanggaran"][0]["aturan"] == "kosakata"


def test_turtle_rusak_dilaporkan_bukan_dilempar():
    laporan = periksa_abox("ini bukan turtle")
    assert not laporan["valid"]
    assert laporan["pelanggaran"][0]["aturan"] == "sintaks"


# ---------------------------------------------------------------- closure OWL


@pytest.fixture(scope="module")
def closure():
    """Kosakata + satu dugaan dan satu alert, lalu closure OWL RL."""
    graf = Graph()
    for berkas in BERKAS_KOSAKATA:
        graf.parse(berkas, format="turtle")
    graf.parse(
        data=AWALAN
        + """
        kasus:o a padi:Pengamatan ; padi:didugaTerserang padi:HawarDaunBakteri, padi:Tungro .
        kasus:a a padi:Alert ; padi:tentang kasus:o .
        """,
        format="turtle",
    )
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graf)
    return graf


def test_property_chain_menurunkan_patogen(closure):
    terinfeksi = set(closure.objects(KASUS.o, PADI.didugaTerinfeksi))
    assert terinfeksi == {
        PADI.XanthomonasOryzaePvOryzae,
        PADI.RiceTungroBacilliformVirus,
        PADI.RiceTungroSphericalVirus,
    }


def test_subkelas_menurunkan_kelas_induk(closure):
    assert (PADI.HawarDaunBakteri, RDF.type, PADI.Penyakit) in closure
    assert (PADI.FungisidaTembaga, RDF.type, PADI.Tindakan) in closure
    assert (PADI.Kresek, RDF.type, PADI.Gejala) in closure


def test_inverse_terisi(closure):
    assert (PADI.XanthomonasOryzaePvOryzae, PADI.menyebabkan, PADI.HawarDaunBakteri) in closure
    assert (KASUS.o, PADI.punyaAlert, KASUS.a) in closure


def test_closure_tidak_menyamakan_individu(closure):
    """Tidak boleh ada owl:sameAs antar-istilah berbeda; itu tanda aksioma yang keliru."""
    for s, o in closure.subject_objects(OWL.sameAs):
        assert s == o
