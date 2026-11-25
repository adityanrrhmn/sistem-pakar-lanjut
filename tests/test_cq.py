"""Setiap kueri competency question di queries/ harus berjalan dan memberi hasil."""

from pathlib import Path

import pytest

from engine.reasoner import jalankan

AKAR = Path(__file__).resolve().parent.parent
KUERI = sorted((AKAR / "queries").glob("cq*.rq"))

# Pengamatan kedua: blas pada fase anakan, supaya ada alert untuk CQ15.
BLAS_MUDA = """
kasus:obs2 a padi:Pengamatan ;
    padi:padaFase padi:Anakan ;
    padi:mencatatGejala padi:BercakRuncingDuaUjung, padi:PusatBercakAbuKeputihan .
"""


@pytest.fixture(scope="module")
def graf():
    """Graf hasil engine untuk dua pengamatan: contoh HDB dan blas pada tanaman muda."""
    contoh = (AKAR / "data" / "cases" / "contoh_hdb.ttl").read_text(encoding="utf-8")
    return jalankan(contoh + BLAS_MUDA).graf


@pytest.mark.parametrize("berkas", KUERI, ids=lambda b: b.stem)
def test_kueri_memberi_hasil(graf, berkas):
    hasil = list(graf.query(berkas.read_text(encoding="utf-8")))
    assert hasil, f"{berkas.name} tidak memberi hasil"


def test_cq01_jumlah_penyakit_per_golongan(graf):
    hasil = list(graf.query((AKAR / "queries" / "cq01_penyakit_per_golongan.rq").read_text(encoding="utf-8")))
    per_kelas = {}
    for baris in hasil:
        per_kelas[str(baris.kelas).split("#")[1]] = per_kelas.get(str(baris.kelas).split("#")[1], 0) + 1
    assert per_kelas == {"PenyakitJamur": 4, "PenyakitBakteri": 2, "PenyakitVirus": 3}


def test_cq03_penyakit_bakteri_lewat_inverse(graf):
    hasil = list(graf.query((AKAR / "queries" / "cq03_penyakit_per_golongan_patogen.rq").read_text(encoding="utf-8")))
    assert sorted(str(b.label) for b in hasil) == ["bakteri daun bergaris", "hawar daun bakteri"]


def jalankan_kueri(graf, nama):
    return list(graf.query((AKAR / "queries" / nama).read_text(encoding="utf-8")))


def lokal(simpul):
    return str(simpul).split("#")[1]


def test_cq08_setiap_penyakit_punya_gejala(graf):
    per_penyakit = {}
    for baris in jalankan_kueri(graf, "cq08_gejala_per_penyakit.rq"):
        per_penyakit.setdefault(str(baris.label_penyakit), set()).add(lokal(baris.gejala))
    assert len(per_penyakit) == 10
    assert per_penyakit["tungro"] == {
        "DaunKuningJinggaDariUjung", "TanamanKerdil", "AnakanBerkurang", "BintikKaratPadaDaun"
    }


def test_cq09_pasangan_yang_disebut_sumber_sering_tertukar(graf):
    pasangan = {(lokal(b.penyakit_a), lokal(b.penyakit_b)) for b in jalankan_kueri(graf, "cq09_penyakit_bergejala_sama.rq")}
    # Blas dan bercak coklat [I-BL]; hawar daun bakteri dan leaf scald [I-LS];
    # tungro dan kerdil rumput [I-TG].
    assert ("BercakCoklat", "BlasDaun") in pasangan
    assert ("HawarDaunBakteri", "LeafScald") in pasangan
    assert ("KerdilRumput", "Tungro") in pasangan
    assert ("BlasDaun", "Tungro") not in pasangan


def test_cq10_tindakan_kimia_ditandai(graf):
    hasil = jalankan_kueri(graf, "cq10_tindakan_per_penyakit.rq")
    kimia = {(str(b.label_penyakit), lokal(b.tindakan)) for b in hasil if b.kimia.toPython()}
    assert kimia == {
        ("blas daun", "FungisidaSistemikTriazolAtauStrobilurin"),
        ("bercak coklat sempit", "SemprotPropikonazol"),
        ("bakteri daun bergaris", "FungisidaTembaga"),
    }
    assert len({str(b.label_penyakit) for b in hasil}) == 10


def test_cq11_pemicu_n_tinggi(graf):
    dipicu_n = {
        str(b.label_penyakit) for b in jalankan_kueri(graf, "cq11_faktor_pemicu.rq") if lokal(b.faktor) == "PemupukanNTinggi"
    }
    assert dipicu_n == {"blas daun", "hawar daun bakteri", "leaf scald", "hawar daun jingga"}


def test_cq12_varietas_tahan(graf):
    per_penyakit = {}
    for baris in jalankan_kueri(graf, "cq12_varietas_tahan.rq"):
        per_penyakit.setdefault(str(baris.label_penyakit), set()).add(lokal(baris.varietas))
    assert per_penyakit == {
        "hawar daun bakteri": {"Cisantana", "Ketonggo", "Sintanur", "Wera", "LukUlo"},
        "tungro": {"TukadUnda", "TukadBalian", "TukadPetanu"},
    }


def test_setiap_gejala_dan_tindakan_terpakai(graf):
    """Tidak boleh ada gejala tanpa penyakit atau tindakan tanpa penyakit di basis pengetahuan."""
    from rdflib import Namespace
    from rdflib.namespace import RDF

    padi = Namespace("http://example.org/padi#")
    for gejala in graf.subjects(RDF.type, padi.Gejala):
        assert (gejala, padi.gejalaDari, None) in graf, f"{lokal(gejala)} tidak dimiliki penyakit mana pun"
    for tindakan in graf.subjects(RDF.type, padi.Tindakan):
        assert (tindakan, padi.mengendalikan, None) in graf, f"{lokal(tindakan)} tidak mengendalikan penyakit mana pun"


def test_cq07_patogen_dari_dugaan(graf):
    hasil = jalankan_kueri(graf, "cq07_dugaan_dan_patogen.rq")
    assert [(lokal(b.pengamatan), str(b.label_penyakit), str(b.nama_ilmiah)) for b in hasil] == [
        ("obs1", "hawar daun bakteri", "Xanthomonas oryzae pv. oryzae"),
        ("obs2", "blas daun", "Pyricularia oryzae"),
    ]


def test_cq13_ambang_kerusakan(graf):
    (baris,) = jalankan_kueri(graf, "cq13_ambang_kerusakan.rq")
    assert lokal(baris.pengamatan) == "obs1"
    assert round(float(baris.keparahan), 2) == 64.44
    assert (round(float(baris.tambahan_min), 2), round(float(baris.tambahan_max), 2)) == (22.22, 31.11)


def test_cq14_rekomendasi(graf):
    per_pengamatan = {}
    for baris in jalankan_kueri(graf, "cq14_rekomendasi.rq"):
        per_pengamatan.setdefault(lokal(baris.pengamatan), set()).add(lokal(baris.tindakan))
        assert not baris.kimia.toPython()
    assert per_pengamatan["obs2"] == {"GenangiSawah", "TanamVarietasTahan"}
    assert "PerbaikiDrainase" in per_pengamatan["obs1"]


def test_cq15_alert(graf):
    hasil = jalankan_kueri(graf, "cq15_alert.rq")
    assert [(lokal(b.pengamatan), lokal(b.jenis)) for b in hasil] == [("obs2", "RisikoKematianTanaman")]
