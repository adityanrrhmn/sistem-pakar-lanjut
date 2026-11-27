"""Tes integrasi GraphDB. Dilewati otomatis bila GraphDB tidak berjalan atau
repositorinya belum disiapkan (python engine/graphdb.py siapkan).

Intinya: jawaban GraphDB (dengan inferensi OWL 2 RL miliknya sendiri) harus sama
dengan jawaban RDFLib + owlrl untuk competency questions yang hanya bergantung
pada TBox dan basis pengetahuan.
"""

import json
from pathlib import Path

import pytest

from engine import graphdb
from engine.reasoner import _kb_tertutup

AKAR = Path(__file__).resolve().parent.parent
# CQ07 dan CQ13-15 butuh fakta kasus dan hasil rule, yang tidak dimuat ke GraphDB.
KUERI_KB = [
    berkas
    for berkas in sorted((AKAR / "queries").glob("cq*.rq"))
    if berkas.name[:4] not in {"cq07", "cq13", "cq14", "cq15"}
]


def _siap():
    try:
        return graphdb.hidup() and graphdb.REPO in graphdb.daftar_repositori()
    except graphdb.GalatGraphDB:
        return False


pytestmark = pytest.mark.skipif(not _siap(), reason="GraphDB tidak berjalan atau repositori 'padi' belum disiapkan")


@pytest.mark.parametrize("nama,ask", graphdb.UJI, ids=[nama for nama, _ in graphdb.UJI])
def test_akses_dan_inferensi(nama, ask):
    assert graphdb.tanya(graphdb.P + ask), nama


def test_data_termuat_di_dua_named_graph():
    hasil = graphdb.baris(
        graphdb.kueri("SELECT ?g (COUNT(*) AS ?n) WHERE { GRAPH ?g { ?s ?p ?o } } GROUP BY ?g", turunan=False)
    )
    jumlah = {b["g"]: int(b["n"]) for b in hasil}
    assert set(jumlah) == set(graphdb.GRAF)
    assert all(n > 100 for n in jumlah.values())


def test_kosakata_dari_graphdb_sama_dengan_dari_berkas(monkeypatch):
    """Pemeriksa ABox boleh membaca kosakata dari GraphDB; isinya harus identik."""
    from engine import cek_abox

    dari_berkas = cek_abox.muat_kosakata()
    monkeypatch.setenv("PADI_KOSAKATA", "graphdb")
    cek_abox.muat_kosakata.cache_clear()
    try:
        dari_graphdb = cek_abox.muat_kosakata()
        assert dari_graphdb.kelas == dari_berkas.kelas
        assert dari_graphdb.properti == dari_berkas.properti
        assert dari_graphdb.individu == dari_berkas.individu
        contoh = (AKAR / "data" / "cases" / "contoh_hdb.ttl").read_text(encoding="utf-8")
        assert cek_abox.periksa_abox(contoh)["valid"]
        salah = cek_abox.periksa_abox(contoh.replace("padi:padaFase", "padi:faseTanam"))
        assert salah["tidak_dikenal"][0]["saran"] == ["padi:padaFase"]
    finally:
        cek_abox.muat_kosakata.cache_clear()


def test_agen_db_dari_graphdb_sama_dengan_dari_berkas():
    """Agen yang membaca GraphDB harus tahu persis hal yang sama dengan yang membaca berkas."""
    from app.agen_db import BasisData

    dari_graphdb, dari_berkas = BasisData("graphdb"), BasisData("berkas")
    skema_graphdb, skema_berkas = dari_graphdb.skema(), dari_berkas.skema()
    assert skema_graphdb.pop("sumber") == "graphdb" and skema_berkas.pop("sumber") == "berkas"
    assert skema_graphdb == skema_berkas
    assert dari_graphdb.teks_skema() == dari_berkas.teks_skema()

    kueri = (AKAR / "queries" / "cq10_tindakan_per_penyakit.rq").read_text(encoding="utf-8")
    assert dari_graphdb.kueri(kueri) == dari_berkas.kueri(kueri)
    assert BasisData().sumber == "graphdb"


def test_alur_konsultasi_sama_dari_graphdb_dan_dari_berkas(tmp_path, monkeypatch):
    """Kueri rule di alur harus memberi baris yang sama dari kedua sumber.

    Menjaga dari perbedaan perilaku antarmesin, misalnya cara membandingkan literal.
    """
    from app import alur
    from app.agen_db import BasisData

    monkeypatch.setattr(alur, "FOLDER_SESI", tmp_path)

    def jalankan(sumber):
        sesi = alur.Sesi(db=BasisData(sumber), pakai_llm=False)
        sesi.proses("Daunnya menghawar dari tepi daun")
        giliran = sesi.proses("ya")
        kueri = next(l for l in giliran["langkah"] if l["kunci"] == "kueri")["data"]["kueri"]
        return {q["nama"]: sorted(json.dumps(b, sort_keys=True) for b in q["baris"]) for q in kueri}, giliran["jawaban"]

    kueri_graphdb, jawaban_graphdb = jalankan("graphdb")
    kueri_berkas, jawaban_berkas = jalankan("berkas")
    assert set(kueri_graphdb) == {"rule_terkait", "syarat_rule", "kandidat_penyakit", "keterangan_tindakan"}
    assert kueri_graphdb == kueri_berkas
    assert jawaban_graphdb == jawaban_berkas


@pytest.mark.parametrize("berkas", KUERI_KB, ids=lambda b: b.stem)
def test_jawaban_graphdb_sama_dengan_rdflib(berkas):
    sparql = berkas.read_text(encoding="utf-8")

    dari_graphdb = graphdb.kueri(sparql)
    kolom = dari_graphdb["head"]["vars"]
    hasil_graphdb = sorted(tuple(b.get(k, "") for k in kolom) for b in graphdb.baris(dari_graphdb))

    hasil_rdflib = sorted(
        tuple("" if baris[k] is None else str(baris[k]) for k in kolom) for baris in _kb_tertutup().query(sparql)
    )

    assert hasil_graphdb, "GraphDB tidak memberi hasil"
    assert hasil_graphdb == hasil_rdflib
