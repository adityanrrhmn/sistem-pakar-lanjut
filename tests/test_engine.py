"""Tes engine: kelengkapan rules, fixpoint, closure, penolakan ABox, dan penjelasan."""

import csv
from pathlib import Path

import pytest
from rdflib import Namespace
from rdflib.namespace import RDF

from engine.reasoner import (
    AboxTidakValid,
    _terapkan,
    jalankan,
    jelaskan,
    muat_rules,
    pohon_teks,
    ringkasan,
    rule_terpicu,
)

AKAR = Path(__file__).resolve().parent.parent
PADI = Namespace("http://example.org/padi#")
KASUS = Namespace("http://example.org/kasus#")
CONTOH = (AKAR / "data" / "cases" / "contoh_hdb.ttl").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def hasil():
    return jalankan(CONTOH)


def test_setiap_rule_di_tabel_punya_sparql_dan_sebaliknya():
    with (AKAR / "rules" / "tabel_rules.csv").open(encoding="utf-8", newline="") as berkas:
        di_tabel = [baris["id"] for baris in csv.DictReader(berkas)]
    di_sparql = [r.id for r in muat_rules()]
    assert sorted(di_tabel) == sorted(di_sparql)
    assert len(di_sparql) == len(set(di_sparql)) == 40


def test_rules_terurut_per_strata():
    """Urutan di berkas dipertahankan; L3 bergantung padanya."""
    urutan = [r.id for r in muat_rules()]
    assert urutan == sorted(urutan)


def test_fixpoint_tercapai(hasil):
    """Menjalankan semua rule sekali lagi tidak boleh menambah fakta."""
    assert sum(_terapkan(r, hasil, 99) for r in muat_rules()) == 0


def test_closure_ringkas_setara_closure_penuh(hasil):
    """Jalur cepat harus memberi fakta yang sama tentang kasus seperti closure graf penuh."""
    penuh = jalankan(CONTOH, closure_penuh=True)

    def tentang_kasus(graf):
        return {t for t in graf if str(t[0]).startswith(str(KASUS)) or str(t[2]).startswith(str(KASUS))}

    assert tentang_kasus(hasil.graf) == tentang_kasus(penuh.graf)
    assert rule_terpicu(hasil) == rule_terpicu(penuh)


def test_closure_setelah_rules_menurunkan_patogen_dan_tipe(hasil):
    assert (KASUS.obs1, PADI.didugaTerinfeksi, PADI.XanthomonasOryzaePvOryzae) in hasil.graf
    assert (KASUS["obs1-s1"], RDF.type, PADI.SampelRumpun) in hasil.graf


def test_abox_tidak_valid_ditolak_sebelum_inferensi():
    salah = CONTOH.replace("padi:padaFase", "padi:faseTanam")
    with pytest.raises(AboxTidakValid) as galat:
        jalankan(salah)
    assert galat.value.laporan["tidak_dikenal"][0]["istilah"] == "padi:faseTanam"


def test_abox_berisi_kesimpulan_ditolak():
    with pytest.raises(AboxTidakValid):
        jalankan(CONTOH + "\nkasus:obs1 padi:didugaTerserang padi:BlasDaun .\n")


def test_ringkasan(hasil):
    (r,) = ringkasan(hasil)
    assert [b["istilah"] for b in r["dugaan"]] == ["HawarDaunBakteri"]
    assert r["keparahan_hdb"] == 64.44
    assert r["tambahan_kehilangan_hasil"] == [22.22, 31.11]
    assert [b["istilah"] for b in r["status"]] == ["MencapaiAmbangKerusakan"]
    assert {b["istilah"] for b in r["rekomendasi"]} == {
        "TanamVarietasTahan", "PupukNSesuaiKebutuhanDanDipecah", "SanitasiLahan",
        "PerbaikiDrainase", "KeringkanLahanSaatBera",
    }
    assert r["alert"] == []


def daun(simpul):
    if simpul["asal"] != "rule":
        yield simpul
    for alasan in simpul.get("alasan", []):
        for premis in alasan["premis"]:
            yield from daun(premis)


def test_pohon_alasan_berakhir_di_fakta_kasus_atau_kb(hasil):
    """WHY: setiap cabang harus sampai ke fakta masukan atau basis pengetahuan."""
    for triple in hasil.derivasi:
        pohon = jelaskan(hasil, triple)
        assert pohon["asal"] == "rule" and pohon["alasan"]
        for d in daun(pohon):
            assert d["asal"] in {"fakta kasus", "basis pengetahuan"}, d["fakta"]


def test_alasan_status_melewati_tiga_strata(hasil):
    pohon = jelaskan(hasil, (KASUS.obs1, PADI.status, PADI.MencapaiAmbangKerusakan))
    teks = pohon_teks(pohon)
    for rule in ("R-L3-03", "R-L3-02", "R-L3-01", "R-L2-05", "R-L1-04"):
        assert rule in teks
    assert "hasil uji lendir keruh  [fakta kasus]" in teks


def test_fakta_dengan_dua_jalur_mencatat_keduanya():
    """HDB bisa diduga lewat hawar (R-L2-05) dan lewat kresek (R-L2-06) sekaligus."""
    turtle = """
    @prefix padi:  <http://example.org/padi#> .
    @prefix kasus: <http://example.org/kasus#> .
    kasus:o a padi:Pengamatan ; padi:padaFase padi:Bibit ;
        padi:mencatatGejala padi:HawarDariUjungAtauTepi, padi:TepiLesiBergelombang,
            padi:DaunMenggulungHijauKeabuan, padi:BibitLayuMengering, padi:LendirKuningSaatPangkalDipencet .
    """
    hasil = jalankan(turtle)
    derivasi = hasil.derivasi[(KASUS.o, PADI.didugaTerserang, PADI.HawarDaunBakteri)]
    assert {d.rule for d in derivasi} == {"R-L2-05", "R-L2-06"}
