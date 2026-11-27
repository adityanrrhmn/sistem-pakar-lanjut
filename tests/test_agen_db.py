"""Tes agen basis data.

Lapis deterministik (BasisData) diuji penuh. Lapis LLM (AgenDB) diuji dengan
klien palsu: yang diperiksa adalah permintaan yang dikirim dan cara jawaban
diolah, bukan mutu jawaban model. Satu tes memanggil model sungguhan dan hanya
jalan bila PADI_UJI_LLM=1, karena memakai kuota API.
"""

import json
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

from app import agen_db
from app.agen_db import AgenDB, BasisData, GalatAgen

AKAR = Path(__file__).resolve().parent.parent
CONTOH = (AKAR / "data" / "cases" / "contoh_hdb.ttl").read_text(encoding="utf-8")
SALAH = """
@prefix padi:  <http://example.org/padi#> .
@prefix kasus: <http://example.org/kasus#> .
kasus:o a padi:Pengamatan ;
    padi:faseTanam padi:Anakan ;
    padi:mencatatGejala padi:BercakBelahKetupat ;
    padi:didugaTerserang padi:BlasDaun .
"""
PERBAIKAN = """
@prefix padi:  <http://example.org/padi#> .
@prefix kasus: <http://example.org/kasus#> .
kasus:o a padi:Pengamatan ;
    padi:padaFase padi:Anakan ;
    padi:mencatatGejala padi:BercakRuncingDuaUjung .
"""


@pytest.fixture(scope="module")
def db():
    return BasisData("berkas")


# ================================================================ BasisData


def test_agen_tahu_semua_kelas_properti_dan_individu(db):
    """Inti permintaan: tidak ada kelas, properti, atau individu yang luput."""
    k = db.kosakata
    skema = db.skema()
    assert {c["istilah"] for c in skema["kelas"]} == {agen_db._nama(c) for c in k.kelas}
    assert {p["istilah"] for p in skema["properti"]} == {agen_db._nama(p) for p in k.properti}
    assert (len(skema["kelas"]), len(skema["properti"]), skema["jumlah_individu"]) == (32, 54, 159)

    teks = db.teks_skema()
    for istilah in k.kelas | k.properti:
        assert agen_db._nama(istilah) in teks, f"{istilah} tidak ada di prompt"
    for individu in k.individu:
        assert agen_db._nama(individu)[5:] in teks, f"{individu} tidak ada di prompt"


def test_setiap_properti_punya_subjek_nilai_dan_asal(db):
    for p in db.skema()["properti"]:
        assert p["subjek"].startswith("padi:")
        assert p["nilai"].startswith(("padi:", "http://www.w3.org/2001/XMLSchema#")) or p["nilai"] in {
            "http://www.w3.org/2002/07/owl#Thing",
            "http://www.w3.org/1999/02/22-rdf-syntax-ns#Property",
        }
        assert p["asal_fakta"] in {"masukan", "turunan", "kb"}


@pytest.mark.parametrize(
    "nama,jenis",
    [
        ("padi:Pengamatan", "kelas"),
        ("Pengamatan", "kelas"),
        ("http://example.org/padi#padaFase", "properti"),
        ("padi:Tungro", "individu"),
        ("padi:faseTanam", None),
        ("padi:Hama", None),
    ],
)
def test_ada_atau_tidak(db, nama, jenis):
    assert db.jenis(nama) == jenis
    assert db.ada(nama) is (jenis is not None)


def test_rincian_kelas(db):
    r = db.rincian("padi:Penyakit")
    assert r["jenis"] == "kelas"
    assert set(r["subkelas"]) == {"padi:PenyakitJamur", "padi:PenyakitBakteri", "padi:PenyakitVirus"}
    assert len(r["individu"]) == 10
    assert "padi:disebabkanOleh" in r["properti_dengan_subjek_ini"]
    assert "padi:didugaTerserang" in r["properti_dengan_nilai_ini"]


def test_rincian_properti_dan_individu(db):
    p = db.rincian("padi:disebabkanOleh")
    assert (p["subjek"], p["nilai"], p["asal_fakta"], p["kebalikan"]) == (
        "padi:Penyakit", "padi:Patogen", "kb", "padi:menyebabkan",
    )
    i = db.rincian("padi:HawarDaunBakteri")
    assert i["kelas"] == ["padi:PenyakitBakteri"]
    assert "kresek" in i["sinonim"]
    assert "padi:HawarDaunBakteri padi:disebabkanOleh padi:XanthomonasOryzaePvOryzae" in i["fakta"]
    assert db.rincian("padi:tidakAda") is None


def test_cari_menemukan_lewat_nama_sinonim_dan_keterangan(db):
    assert "padi:padaFase" in [h["istilah"] for h in db.cari("faseTanam")]
    assert db.cari("belah ketupat")[0]["istilah"] == "padi:BercakRuncingDuaUjung"
    kresek = [h["istilah"] for h in db.cari("kresek")]
    assert {"padi:Kresek", "padi:HawarDaunBakteri"} <= set(kresek)


def test_cari_frasa_berspasi_tidak_memicu_peringatan(db, caplog):
    """Regresi: frasa berspasi pernah dijadikan IRI tidak sah dan memicu peringatan rdflib."""
    with caplog.at_level("WARNING"):
        hasil = db.cari("fase tanam")
    assert "padi:padaFase" in [h["istilah"] for h in hasil]
    assert not [r for r in caplog.records if "valid URI" in r.getMessage()]


def test_individu_termasuk_subkelas(db):
    assert len(db.individu("padi:Gejala")) == 26
    assert len(db.individu("padi:TandaPatogen")) == 2
    assert db.individu("padi:Hama") is None


def test_periksa_abox(db):
    assert db.periksa_abox(CONTOH)["valid"]
    laporan = db.periksa_abox(SALAH)
    assert not laporan["valid"]
    assert {t["istilah"] for t in laporan["tidak_dikenal"]} == {"padi:faseTanam", "padi:BercakBelahKetupat"}
    assert laporan["pelanggaran"][0]["aturan"] == "asal fakta"


def test_kueri_select_dan_ask(db):
    hasil = db.kueri((AKAR / "queries" / "cq03_penyakit_per_golongan_patogen.rq").read_text(encoding="utf-8"))
    assert [b["penyakit"] for b in hasil["baris"]] == ["padi:BakteriDaunBergaris", "padi:HawarDaunBakteri"]
    ask = "PREFIX padi: <http://example.org/padi#> ASK { padi:Tungro a padi:Penyakit }"
    assert db.kueri(ask) == {"boolean": True}


@pytest.mark.parametrize(
    "sparql",
    [
        "PREFIX padi: <http://example.org/padi#> INSERT DATA { padi:x a padi:Penyakit }",
        "DELETE WHERE { ?s ?p ?o }",
        "DROP ALL",
        "CLEAR GRAPH <http://example.org/padi/graf/kb>",
        "bukan sparql",
    ],
)
def test_kueri_yang_mengubah_ditolak(db, sparql):
    with pytest.raises(GalatAgen):
        db.kueri(sparql)


def test_kueri_boleh_menyebut_kata_terlarang_di_iri_literal_dan_komentar(db):
    """Kata seperti DELETE di dalam IRI, literal, atau komentar bukan perintah ubah."""
    assert db.kueri("SELECT ?s WHERE { ?s ?p <http://example.org/DELETE> }")["baris"] == []
    assert db.kueri('SELECT ?s WHERE { ?s ?p "DROP semua" }')["baris"] == []
    berkomentar = """
    PREFIX padi: <http://example.org/padi#>   # bukan INSERT
    SELECT ?p WHERE { ?p a padi:PenyakitBakteri }  # CLEAR
    """
    assert len(db.kueri(berkomentar)["baris"]) == 2


def test_tanda_pagar_di_iri_bukan_komentar(db):
    """Regresi: '#' di <http://example.org/padi#> pernah dianggap awal komentar."""
    satu_baris = "PREFIX padi: <http://example.org/padi#> SELECT ?p WHERE { ?p a padi:PenyakitVirus }"
    assert len(db.kueri(satu_baris)["baris"]) == 3


# =============================================================== AgenDB: alat


def test_alat_agen(db):
    agen = AgenDB(db, klien=object())
    alat = {a.name: a for a in agen.alat()}
    assert set(alat) == {"rincian_istilah", "cari_istilah", "daftar_individu", "periksa_abox", "kueri_sparql"}
    for a in alat.values():
        definisi = a.to_dict()
        assert len(definisi["description"]) > 80
        assert definisi["input_schema"]["required"]

    assert json.loads(alat["rincian_istilah"].call({"nama": "padi:padaFase"}))["nilai"] == "padi:FasePertumbuhan"
    assert json.loads(alat["rincian_istilah"].call({"nama": "padi:tidakAda"})) is None
    assert len(json.loads(alat["daftar_individu"].call({"kelas": "padi:FasePertumbuhan"}))) == 8
    assert not json.loads(alat["periksa_abox"].call({"turtle": SALAH}))["valid"]
    assert "galat" in json.loads(alat["kueri_sparql"].call({"sparql": "DROP ALL"}))
    assert [j["alat"] for j in agen.jejak] == [
        "rincian_istilah", "rincian_istilah", "daftar_individu", "periksa_abox", "kueri_sparql",
    ]


# ========================================================= AgenDB: percakapan


class KlienPalsu:
    """Pengganti klien Anthropic: merekam argumen tool_runner dan memberi jawaban tetap."""

    def __init__(self, teks="Jawaban.", stop_reason="end_turn", galat=None):
        self.teks, self.stop_reason, self.galat, self.argumen = teks, stop_reason, galat, None
        self.beta = SimpleNamespace(messages=SimpleNamespace(tool_runner=self._tool_runner))

    def _tool_runner(self, **argumen):
        self.argumen = argumen
        if self.galat:
            raise self.galat
        pesan = SimpleNamespace(
            stop_reason=self.stop_reason,
            content=[SimpleNamespace(type="thinking", thinking=""), SimpleNamespace(type="text", text=self.teks)],
        )
        return SimpleNamespace(until_done=lambda: pesan)


def test_tanya_mengirim_skema_lengkap_dan_lima_alat(db):
    klien = KlienPalsu("Ada 45 properti.")
    balasan = AgenDB(db, klien=klien).tanya("Berapa properti yang ada?")
    a = klien.argumen

    assert a["model"] == "claude-opus-5-5"
    assert a["thinking"] == {"type": "adaptive"}
    assert a["output_config"] == {"effort": "medium"}
    assert a["fallbacks"] == "default" and a["betas"] == ["server-side-fallback-2026-07-01"]
    assert len(a["tools"]) == 5
    assert a["messages"] == [{"role": "user", "content": "Berapa properti yang ada?"}]
    sistem = a["system"][0]
    assert sistem["cache_control"] == {"type": "ephemeral"}
    assert "padi:mencatatGejala [masukan] padi:Pengamatan -> padi:Gejala" in sistem["text"]

    assert balasan["jawaban"] == "Ada 45 properti."
    assert balasan["riwayat"][-1] == {"role": "assistant", "content": "Ada 45 properti."}


def test_prompt_sistem_stabil_antar_permintaan(db):
    """Prompt harus sama persis tiap kali, kalau tidak cache prompt tidak pernah terpakai."""
    agen = AgenDB(db, klien=object())
    assert agen.prompt_sistem() == agen.prompt_sistem()
    assert AgenDB(BasisData("berkas"), klien=object()).prompt_sistem() == agen.prompt_sistem()


def test_tanya_melanjutkan_riwayat(db):
    klien = KlienPalsu("Kedua.")
    agen = AgenDB(db, klien=klien)
    pertama = agen.tanya("Pertama?")
    agen.tanya("Lalu?", riwayat=pertama["riwayat"])
    assert [m["role"] for m in klien.argumen["messages"]] == ["user", "assistant", "user"]


def test_tanya_tanpa_kredensial_memberi_pesan_jelas(db):
    galat = TypeError('"Could not resolve authentication method. Expected one of api_key..."')
    with pytest.raises(GalatAgen, match="ANTHROPIC_API_KEY"):
        AgenDB(db, klien=KlienPalsu(galat=galat)).tanya("x")


def test_typeerror_lain_tidak_ditelan(db):
    with pytest.raises(TypeError):
        AgenDB(db, klien=KlienPalsu(galat=TypeError("salah argumen"))).tanya("x")


def test_penolakan_model_dilaporkan(db):
    with pytest.raises(GalatAgen, match="menolak"):
        AgenDB(db, klien=KlienPalsu(stop_reason="refusal")).tanya("x")


def test_jawaban_terpotong_diberi_tanda(db):
    balasan = AgenDB(db, klien=KlienPalsu("Separuh", stop_reason="max_tokens")).tanya("x")
    assert "terpotong" in balasan["jawaban"]


# ============================================================ AgenDB: tinjau


def test_tinjau_abox_valid_tidak_memanggil_llm(db):
    klien = KlienPalsu()
    hasil = AgenDB(db, klien=klien).tinjau_abox(CONTOH)
    assert hasil["valid"] and klien.argumen is None
    assert "penjelasan" not in hasil


def test_tinjau_tanpa_llm_tetap_memberi_laporan(db):
    hasil = AgenDB(db, klien=KlienPalsu()).tinjau_abox(SALAH, dengan_llm=False)
    assert not hasil["valid"]
    assert len(hasil["laporan"]["tidak_dikenal"]) == 2
    assert "usulan_turtle" not in hasil


def test_tinjau_memeriksa_ulang_usulan_model(db):
    """Usulan model tidak dipercaya begitu saja: usulan_valid berasal dari pemeriksa."""
    baik = KlienPalsu(f"Dua istilah salah.\n```turtle\n{PERBAIKAN}\n```")
    hasil = AgenDB(db, klien=baik).tinjau_abox(SALAH)
    assert not hasil["valid"]
    assert hasil["usulan_valid"] is True
    assert "padi:padaFase" in hasil["usulan_turtle"]
    assert "laporan pemeriksa" in baik.argumen["messages"][0]["content"].lower()

    buruk = KlienPalsu(f"Sudah saya perbaiki.\n```turtle\n{SALAH}\n```")
    hasil = AgenDB(db, klien=buruk).tinjau_abox(SALAH)
    assert hasil["usulan_valid"] is False
    assert hasil["laporan_usulan"]["tidak_dikenal"]


def test_tinjau_tetap_berguna_saat_llm_gagal(db):
    galat = TypeError("Could not resolve authentication method")
    hasil = AgenDB(db, klien=KlienPalsu(galat=galat)).tinjau_abox(SALAH)
    assert not hasil["valid"] and hasil["laporan"]["tidak_dikenal"]
    assert "tidak tersedia" in hasil["catatan"]


# ================================================================ model nyata


@pytest.mark.skipif(os.environ.get("PADI_UJI_LLM") != "1", reason="set PADI_UJI_LLM=1 untuk memanggil model sungguhan")
def test_model_sungguhan_menolak_istilah_karangan(db):
    balasan = AgenDB(db).tanya("Apakah properti padi:faseTanam ada di basis data? Kalau tidak, apa yang benar?")
    assert "padi:padaFase" in balasan["jawaban"]
