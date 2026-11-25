"""Tabel rules dan basis pengetahuan harus bercerita sama.

- Gejala yang dipakai rule L2 untuk menduga penyakit P harus tercatat sebagai
  gejala P di basis pengetahuan (menimbulkanGejala).
- Tindakan yang dianjurkan rule L4 untuk penyakit P harus tercatat mengendalikan P.

Kalau tes ini gagal, salah satu dari rules/tabel_rules.csv atau data/kb/*.csv
berubah tanpa yang lain ikut diperbarui.
"""

import csv
import re
from pathlib import Path

import pytest
from rdflib import Namespace
from rdflib.namespace import RDF

from engine.cek_abox import muat_kosakata

AKAR = Path(__file__).resolve().parent.parent
PADI = Namespace("http://example.org/padi#")


def rules(strata):
    with (AKAR / "rules" / "tabel_rules.csv").open(encoding="utf-8", newline="") as berkas:
        return [r for r in csv.DictReader(berkas) if r["strata"] == strata]


def individu_di(teks, kelas):
    """Individu kelas tertentu yang disebut di teks rule, di luar blok TIDAK ADA."""
    k = muat_kosakata()
    tanpa_negasi = re.sub(r"TIDAK ADA \{[^}]*\}", " ", teks)
    kata = set(re.findall(r"[A-Za-z][A-Za-z0-9]*", re.sub(r"\?[A-Za-z]+", " ", tanpa_negasi)))
    return {PADI[w] for w in kata if PADI[w] in k.individu and kelas in k.tipe(PADI[w])}


@pytest.mark.parametrize("rule", rules("L2"), ids=lambda r: r["id"])
def test_gejala_rule_l2_tercatat_di_kb(rule):
    graf = muat_kosakata().graf
    penyakit = individu_di(rule["maka"], PADI.Penyakit)
    gejala = individu_di(rule["jika"], PADI.Gejala)
    assert len(penyakit) == 1 and gejala
    for g in gejala:
        assert (next(iter(penyakit)), PADI.menimbulkanGejala, g) in graf, f"{g} belum jadi gejala {penyakit}"


@pytest.mark.parametrize("rule", rules("L4"), ids=lambda r: r["id"])
def test_tindakan_rule_l4_tercatat_di_kb(rule):
    graf = muat_kosakata().graf
    tindakan = individu_di(rule["maka"], PADI.Tindakan)
    penyakit = individu_di(rule["jika"], PADI.Penyakit)
    assert tindakan
    if not penyakit:
        pytest.skip("rule generik: penyakitnya variabel atau kelas, bukan individu")
    for t in tindakan:
        for p in penyakit:
            assert (t, PADI.mengendalikan, p) in graf, f"{t} belum tercatat mengendalikan {p}"


def test_semua_penyakit_virus_dikendalikan_tanam_serempak():
    """R-L4-08 menganjurkan TanamSerempak untuk semua PenyakitVirus."""
    graf = muat_kosakata().graf
    for penyakit in graf.subjects(RDF.type, PADI.PenyakitVirus):
        assert (PADI.TanamSerempak, PADI.mengendalikan, penyakit) in graf
