"""Penjelasan terstruktur untuk antarmuka web: graf alasan, kartu rule, mengapa-tidak, diferensial,
basis pengetahuan, kasus uji, SPARQL, dan evaluasi.

Engine (engine/reasoner.py) mencatat setiap fakta turunan bersama rule pembuat dan premisnya.
Modul ini mengubah catatan itu menjadi bentuk yang bisa digambar:

    graf_alasan(hasil)      simpul fakta kasus -> rule -> fakta turunan -> kesimpulan, dengan kolom
    kartu_kesimpulan(hasil) tiap kesimpulan: rule yang menyimpulkannya, JIKA/MAKA, premis yang cocok, sumber
    kenapa_tidak(hasil)     tiap penyakit yang tidak diduga: rule yang menyimpulkannya dan syarat yang kurang
    diferensial(hasil)      semua penyakit diurutkan dari yang paling didukung fakta
    tingkat_tindakan(r)     tingkat urgensi dan tanda bahaya dari ringkasan

Tidak ada angka yang dikarang: setiap skor dihitung dari syarat rule di data/rules.ttl
dan relasi penyakit-gejala di data/kb.ttl.
"""

import csv
import re
import threading
import time
from functools import lru_cache
from pathlib import Path

import yaml
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, SKOS

from engine import reasoner
from engine.cek_abox import BERKAS_KOSAKATA

AKAR = Path(__file__).resolve().parent.parent
NS = "http://example.org/padi#"
PADI = Namespace(NS)
KASUS = Namespace("http://example.org/kasus#")
DCT = Namespace("http://purl.org/dc/terms/")
FOLDER_SKENARIO = AKAR / "tests" / "skenario"
FOLDER_KUERI = AKAR / "queries"
AWALAN_TTL = "@prefix padi: <http://example.org/padi#> .\n@prefix kasus: <http://example.org/kasus#> .\n"
AWALAN_SPARQL = (
    f"PREFIX padi: <{NS}>\n"
    "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
    "PREFIX owl: <http://www.w3.org/2002/07/owl#>\n"
    "PREFIX dcterms: <http://purl.org/dc/terms/>\n"
)
KATA_UBAH = re.compile(r"\b(INSERT|DELETE|LOAD|CLEAR|DROP|CREATE|COPY|MOVE|ADD|SERVICE)\b", re.IGNORECASE)
BATAS_BARIS = 1000

# Predikat yang dianggap kesimpulan, urut menurut tampilannya.
KESIMPULAN = {
    PADI.didugaTerserang: "dugaan",
    PADI.didugaTerinfeksi: "patogen",
    PADI.status: "status",
    PADI.tingkatSerangan: "tingkat",
    PADI.reaksiLapanganHDB: "reaksi",
    PADI.berisikoBerkembangCepat: "risiko",
    PADI.punyaRekomendasi: "rekomendasi",
    PADI.jenisAlert: "alert",
}
NAMA_STRATA = {
    "L1": "Abstraksi",
    "L2": "Dugaan",
    "L3": "Status",
    "L4": "Rekomendasi",
    "L5": "Alert",
}


class GalatKueri(ValueError):
    pass


# ------------------------------------------------------------------- bantuan


def _graf():
    return reasoner._kb_tertutup()


def nama(simpul):
    teks = str(simpul)
    if teks.startswith(NS):
        return "padi:" + teks[len(NS):]
    if teks.startswith(str(KASUS)):
        return "kasus:" + teks[len(str(KASUS)):]
    if teks.startswith("http://www.w3.org/2000/01/rdf-schema#"):
        return "rdfs:" + teks.split("#")[1]
    if teks.startswith("http://www.w3.org/1999/02/22-rdf-syntax-ns#"):
        return "rdf:" + teks.split("#")[1]
    if teks.startswith("http://www.w3.org/2002/07/owl#"):
        return "owl:" + teks.split("#")[1]
    return teks


def label(simpul, graf=None):
    graf = graf if graf is not None else _graf()
    if isinstance(simpul, Literal):
        nilai = simpul.toPython()
        if isinstance(nilai, bool):
            return "ya" if nilai else "tidak"
        if isinstance(nilai, (int, float)) or hasattr(nilai, "quantize"):
            return f"{float(nilai):.4g}".replace(".", ",")
        return str(nilai)
    teks = [t for t in graf.objects(simpul, RDFS.label) if getattr(t, "language", None) == "id"]
    if not teks:
        teks = list(graf.objects(simpul, RDFS.label))
    if teks:
        return str(teks[0])
    n = nama(simpul)
    return n.split(":", 1)[1] if ":" in n and not n.startswith("http") else n


def _pecah_sumber(teks):
    """'[I-BL]; [B21] hlm. 8' -> ['I-BL', 'B21']."""
    return sorted(set(re.findall(r"\[([A-Z][A-Za-z0-9]*(?:-[A-Za-z0-9]+)?)\]", teks or "")))


# ----------------------------------------------------------- syarat rule (KB)


@lru_cache(maxsize=1)
def syarat_rules():
    """id rule -> {semua, salah_satu, menolak, simpulan} dari data/rules.ttl."""
    graf = _graf()
    hasil = {}
    for rule in graf.subjects(RDF.type, PADI.Rule):
        id_rule = str(graf.value(rule, PADI.idRule) or "")
        if not id_rule:
            continue
        hasil[id_rule] = {
            "semua": sorted(nama(b) for b in graf.objects(rule, PADI.membutuhkanSemua)),
            "salah_satu": sorted(nama(b) for b in graf.objects(rule, PADI.membutuhkanSalahSatu)),
            "menolak": sorted(nama(b) for b in graf.objects(rule, PADI.menolak)),
            "simpulan": sorted(nama(b) for b in graf.objects(rule, PADI.menyimpulkan)),
        }
    return hasil


def _label_istilah(istilah):
    if istilah.startswith("padi:"):
        return label(PADI[istilah[5:]])
    return istilah


@lru_cache(maxsize=1)
def penyakit_kb():
    """Semua penyakit di basis pengetahuan beserta patogen, gejala khas, dan golongannya."""
    graf = _graf()
    daftar = []
    for p in sorted(set(graf.subjects(RDF.type, PADI.Penyakit))):
        if not str(p).startswith(NS):
            continue
        kelas = sorted(
            label(k) for k in graf.objects(p, RDF.type)
            if str(k).startswith(NS) and k != PADI.Penyakit and (k, RDFS.subClassOf, PADI.Penyakit) in graf
        )
        patogen = sorted(graf.objects(p, PADI.disebabkanOleh))
        daftar.append({
            "istilah": nama(p),
            "label": label(p),
            "golongan": kelas,
            "patogen": [{"istilah": nama(x), "label": label(x)} for x in patogen],
            "gejala": sorted(nama(g) for g in graf.objects(p, PADI.menimbulkanGejala)),
        })
    return tuple(daftar)


# ------------------------------------------------------------- teks fakta


def _pengamatan(hasil):
    return set(hasil.kasus.subjects(RDF.type, PADI.Pengamatan))


def teks_fakta(hasil, triple):
    s, p, o = triple
    graf = hasil.graf
    pengamatan = _pengamatan(hasil)
    if p == RDF.type:
        return f"{nama(s)} adalah {label(o, graf)}"
    if p == PADI.punyaSampel:
        return f"sampel rumpun {nama(o).split(':', 1)[-1]}"
    if p == PADI.mencatatLesi:
        return f"lesi {nama(o).split(':', 1)[-1]}"
    if p == PADI.mencatatGejala:
        isi = f"gejala: {label(o, graf)}"
    elif p == PADI.jenisAlert:
        return f"perhatian: {label(o, graf)}"
    else:
        isi = f"{label(p, graf)}: {label(o, graf)}"
    if s in pengamatan:
        return isi
    lokal = nama(s).split(":", 1)[-1]
    jenis = "sampel" if (s, RDF.type, PADI.SampelRumpun) in graf or (s, PADI.persenLuasDaunSakit, None) in graf else (
        "lesi" if (s, RDF.type, PADI.Lesi) in graf else "")
    return f"{jenis} {lokal}, {isi}".strip()


def _asal(hasil, triple):
    if triple in hasil.derivasi:
        return "rule"
    if triple in hasil.kasus:
        return "fakta kasus"
    if triple in _graf():
        return "basis pengetahuan"
    return "closure OWL"


# ------------------------------------------------------------- graf alasan


def _target(hasil):
    """Triple turunan yang menjadi kesimpulan, urut menurut jenis kesimpulan."""
    urutan = list(KESIMPULAN)
    daftar = [t for t in hasil.derivasi if t[1] in KESIMPULAN]
    return sorted(daftar, key=lambda t: (urutan.index(t[1]), label(t[2], hasil.graf)))


def graf_alasan(hasil):
    """Simpul dan sisi untuk digambar sebagai graf berlapis dari kiri (fakta) ke kanan (kesimpulan).

    Simpul fakta dari basis pengetahuan tidak digambar (misalnya "blas daun adalah penyakit jamur");
    jumlahnya dicatat pada simpul rule sebagai premis_kb.
    """
    meta = reasoner.metadata_rules()
    simpul, sisi = {}, []
    target = set(_target(hasil))

    def kunci(t):
        return "f:" + "|".join(str(x) for x in t)

    def fakta(t):
        k = kunci(t)
        if k in simpul:
            return k
        asal = _asal(hasil, t)
        jenis = "kesimpulan" if t in target else ("turunan" if asal == "rule" else "fakta")
        simpul[k] = {"id": k, "jenis": jenis, "teks": teks_fakta(hasil, t), "asal": asal,
                     "kategori": KESIMPULAN.get(t[1], "")}
        if asal == "rule":
            for i, d in enumerate(hasil.derivasi[t]):
                kr = f"r:{d.rule}:{k}:{i}"
                m = meta.get(d.rule, {})
                premis_kasus, premis_kb = [], 0
                for p in d.premis:
                    if p == t:
                        continue
                    asal_p = _asal(hasil, p)
                    if asal_p in ("fakta kasus", "rule"):
                        premis_kasus.append(p)
                    else:
                        premis_kb += 1
                simpul[kr] = {
                    "id": kr, "jenis": "rule", "rule": d.rule, "strata": d.strata, "putaran": d.putaran,
                    "teks": m.get("nama", ""), "sumber": m.get("sumber", ""),
                    "status_sumber": m.get("status_sumber", ""), "premis_kb": premis_kb,
                    "jika": m.get("jika", ""), "maka": m.get("maka", ""), "penjelasan": m.get("penjelasan", ""),
                    "catatan": m.get("catatan", ""), "menghasilkan": teks_fakta(hasil, t),
                    "cocok": [{"teks": teks_fakta(hasil, p), "asal": _asal(hasil, p)} for p in premis_kasus],
                }
                sisi.append({"dari": kr, "ke": k})
                for p in premis_kasus:
                    sisi.append({"dari": fakta(p), "ke": kr})
        return k

    for t in sorted(target, key=lambda t: list(KESIMPULAN).index(t[1])):
        fakta(t)

    # Kolom: fakta kasus 0, rule = 1 + kolom premis terjauh, fakta turunan = kolom rule pembuatnya.
    masuk = {}
    for s in sisi:
        masuk.setdefault(s["ke"], []).append(s["dari"])
    kolom = {}

    def hitung(k, jalur=()):
        if k in kolom:
            return kolom[k]
        if k in jalur:
            return 0
        sumber = masuk.get(k, [])
        if not sumber:
            nilai = 0 if simpul[k]["jenis"] != "rule" else 1
        else:
            jauh = max(hitung(x, jalur + (k,)) for x in sumber)
            nilai = jauh + 1
        kolom[k] = nilai
        return nilai

    for k in simpul:
        hitung(k)
    # Kesimpulan didorong ke kolom paling kanan supaya terbaca sebagai ujung.
    terjauh = max(kolom.values(), default=0)
    for k, s in simpul.items():
        if s["jenis"] == "kesimpulan" and not any(x["dari"] == k for x in sisi):
            kolom[k] = terjauh
        s["kolom"] = kolom[k]
    return {"simpul": list(simpul.values()), "sisi": sisi}


# ------------------------------------------------------- kartu kesimpulan


def kartu_kesimpulan(hasil):
    """Tiap kesimpulan dengan rule yang menyimpulkannya, seperti 'Rules that concluded X'."""
    meta = reasoner.metadata_rules()
    kartu = []
    for t in _target(hasil):
        rules = []
        for d in hasil.derivasi[t]:
            m = meta.get(d.rule, {})
            rules.append({
                "id": d.rule, "strata": d.strata, "putaran": d.putaran,
                "nama": m.get("nama", ""), "jika": m.get("jika", ""), "maka": m.get("maka", ""),
                "penjelasan": m.get("penjelasan", ""), "sumber": m.get("sumber", ""),
                "status_sumber": m.get("status_sumber", ""), "catatan": m.get("catatan", ""),
                "cocok": [
                    {"teks": teks_fakta(hasil, p), "asal": _asal(hasil, p)}
                    for p in d.premis if p != t and _asal(hasil, p) in ("fakta kasus", "rule")
                ],
                "premis_kb": sum(1 for p in d.premis if p != t and _asal(hasil, p) not in ("fakta kasus", "rule")),
            })
        kartu.append({
            "kategori": KESIMPULAN[t[1]], "istilah": nama(t[2]), "label": label(t[2], hasil.graf),
            "teks": teks_fakta(hasil, t), "keterangan": str(hasil.graf.value(t[2], RDFS.comment) or ""),
            "rules": rules,
        })
    return kartu


# -------------------------------------------------- diketahui dan mengapa tidak


def diketahui(hasil):
    """Butir padi: yang sudah diketahui tentang pengamatan (gejala, fase, hasil uji, dan turunannya)."""
    butir = set()
    for obs in _pengamatan(hasil):
        for _, p, o in hasil.graf.triples((obs, None, None)):
            if isinstance(o, URIRef) and str(p).startswith(NS) and str(o).startswith(NS):
                butir.add(nama(o))
    return butir


def _nilai_rule(id_rule, tahu):
    s = syarat_rules().get(id_rule, {"semua": [], "salah_satu": [], "menolak": [], "simpulan": []})
    syarat = []
    for jenis in ("semua", "salah_satu", "menolak"):
        for b in s[jenis]:
            syarat.append({"butir": b, "label": _label_istilah(b), "jenis": jenis, "ada": b in tahu})
    wajib = s["semua"]
    alt = s["salah_satu"]
    terpenuhi = sum(1 for b in wajib if b in tahu) + (1 if alt and any(b in tahu for b in alt) else 0)
    perlu = len(wajib) + (1 if alt else 0)
    skor = terpenuhi / perlu if perlu else 0.0
    batal = [b for b in s["menolak"] if b in tahu]
    kurang = [b for b in wajib if b not in tahu]
    if alt and not any(b in tahu for b in alt):
        kurang.append("salah satu dari: " + ", ".join(_label_istilah(b) for b in alt))
    return {"skor": round(skor, 2), "syarat": syarat, "batal": batal,
            "kurang": [k if k.startswith("salah satu") else _label_istilah(k) for k in kurang]}


def diferensial(hasil):
    """Semua penyakit di basis pengetahuan, diurutkan dari yang paling didukung fakta kasus.

    Kolom-kolomnya:
      diduga       rule L2 menyimpulkan penyakit ini
      skor_rule    bagian syarat rule L2 terdekat yang terpenuhi (0 sampai 1)
      menjelaskan  berapa gejala tercatat yang memang ditimbulkan penyakit ini menurut KB
      gejala_khas  berapa gejala khas penyakit ini yang terlihat
    """
    meta = reasoner.metadata_rules()
    tahu = diketahui(hasil)
    gejala_tercatat = {nama(o) for obs in _pengamatan(hasil) for o in hasil.graf.objects(obs, PADI.mencatatGejala)}
    diduga = {nama(o) for obs in _pengamatan(hasil) for o in hasil.graf.objects(obs, PADI.didugaTerserang)}
    rule_per_penyakit = {}
    for id_rule, s in syarat_rules().items():
        for p in s["simpulan"]:
            rule_per_penyakit.setdefault(p, []).append(id_rule)

    baris = []
    for p in penyakit_kb():
        rules = sorted(r for r in rule_per_penyakit.get(p["istilah"], []) if r.startswith("R-L2"))
        nilai = [dict(_nilai_rule(r, tahu), id=r, nama=meta.get(r, {}).get("nama", "")) for r in rules]
        terbaik = max(nilai, key=lambda n: (not n["batal"], n["skor"]), default=None)
        cocok = sorted(g for g in p["gejala"] if g in gejala_tercatat)
        baris.append({
            "istilah": p["istilah"], "label": p["label"], "golongan": p["golongan"], "patogen": p["patogen"],
            "diduga": p["istilah"] in diduga,
            "skor_rule": terbaik["skor"] if terbaik and not terbaik["batal"] else 0.0,
            "rule_terdekat": terbaik["id"] if terbaik else None,
            "dibatalkan": bool(terbaik and terbaik["batal"]),
            "menjelaskan": [len(cocok), len(gejala_tercatat)],
            "gejala_khas": [len(cocok), len(p["gejala"])],
            "gejala_cocok": [_label_istilah(g) for g in cocok],
            "rules": [r for r in rules if p["istilah"] in diduga and any(
                d.rule == r for t, ds in hasil.derivasi.items() if t[1] == PADI.didugaTerserang
                and nama(t[2]) == p["istilah"] for d in ds)],
        })
    baris.sort(key=lambda b: (not b["diduga"], -b["skor_rule"], -b["menjelaskan"][0], b["label"]))
    for i, b in enumerate(baris, 1):
        b["peringkat"] = i
    return baris


def kenapa_tidak(hasil):
    """Untuk tiap penyakit yang tidak diduga: rule yang bisa menyimpulkannya dan apa yang kurang."""
    meta = reasoner.metadata_rules()
    tahu = diketahui(hasil)
    diduga = {nama(o) for obs in _pengamatan(hasil) for o in hasil.graf.objects(obs, PADI.didugaTerserang)}
    hasil_akhir = []
    for p in penyakit_kb():
        if p["istilah"] in diduga:
            continue
        rules = [r for r, s in syarat_rules().items() if p["istilah"] in s["simpulan"] and r.startswith("R-L2")]
        penilaian = []
        for r in sorted(rules):
            n = _nilai_rule(r, tahu)
            m = meta.get(r, {})
            if n["batal"]:
                sebab = "dibatalkan oleh " + ", ".join(_label_istilah(b) for b in n["batal"])
            elif n["kurang"]:
                sebab = "belum ada: " + "; ".join(n["kurang"])
            else:
                sebab = ("butir syaratnya ada, tetapi kombinasi lengkap pada JIKA (pasangan gejala, fase, atau batas angka) belum cocok")
            penilaian.append({"id": r, "nama": m.get("nama", ""), "jika": m.get("jika", ""),
                              "sumber": m.get("sumber", ""), "skor": n["skor"], "syarat": n["syarat"],
                              "sebab": sebab})
        penilaian.sort(key=lambda x: -x["skor"])
        hasil_akhir.append({
            "istilah": p["istilah"], "label": p["label"],
            "skor": max((x["skor"] for x in penilaian), default=0.0),
            "rules": penilaian,
        })
    hasil_akhir.sort(key=lambda x: (-x["skor"], x["label"]))
    return hasil_akhir


def jejak_rule(hasil):
    """Semua penembakan rule, urut menurut strata dan putaran, seperti 'rule trace'."""
    meta = reasoner.metadata_rules()
    baris = []
    for t, ds in hasil.derivasi.items():
        for d in ds:
            baris.append({
                "rule": d.rule, "strata": d.strata, "putaran": d.putaran,
                "nama": meta.get(d.rule, {}).get("nama", ""),
                "fakta": teks_fakta(hasil, t),
                "premis": len(d.premis),
            })
    baris.sort(key=lambda b: (b["strata"], b["putaran"], b["rule"], b["fakta"]))
    return baris


def tingkat_tindakan(ringkas):
    """Tingkat urgensi dari ringkasan engine, dengan alasannya. Analog triase."""
    alasan = []
    status = {b["istilah"] for b in ringkas.get("status", [])}
    tingkat = {b["istilah"] for b in ringkas.get("tingkat_serangan", [])}
    risiko = ringkas.get("berisiko_berkembang_cepat", [])
    if "MencapaiAmbangKerusakan" in status:
        alasan.append("Keparahan hawar daun bakteri mencapai ambang kerusakan (R-L3-03).")
    if "Berat" in tingkat:
        alasan.append("Tingkat serangan tergolong berat (R-L3-06).")
    if risiko:
        alasan.append("Kondisi lingkungan membuat penyakit berisiko berkembang cepat (R-L3-05).")
    if any(a["istilah"] == "RisikoKematianTanaman" for a in ringkas.get("alert", [])):
        alasan.append("Ada risiko kematian tanaman muda (R-L5-06).")
    if alasan:
        return {"tingkat": "segera", "judul": "Kendalikan segera",
                "keterangan": "Lakukan anjuran pengendalian sekarang dan pantau ulang dalam beberapa hari.",
                "alasan": alasan}
    if ringkas.get("rekomendasi"):
        return {"tingkat": "kendalikan", "judul": "Kendalikan",
                "keterangan": "Terapkan anjuran pengendalian sesuai budidaya.",
                "alasan": ["Ada dugaan penyakit dan anjuran pengendaliannya, tanpa tanda serangan berat."]}
    if ringkas.get("dugaan"):
        return {"tingkat": "pantau", "judul": "Pantau",
                "keterangan": "Dugaan sudah ada tetapi belum ada anjuran yang terpicu.",
                "alasan": ["Rule dugaan terpicu, rule rekomendasi belum."]}
    return {"tingkat": "belum", "judul": "Belum bisa disimpulkan",
            "keterangan": "Tambahkan gejala atau hasil uji supaya rule bisa terpicu.",
            "alasan": ["Belum ada rule dugaan yang terpicu."]}


def penjelasan_lengkap(hasil):
    """Semua bagian penjelasan untuk satu hasil inferensi."""
    ringkas = reasoner.ringkasan(hasil)
    r = ringkas[0] if ringkas else {}
    return {
        "ringkasan": r,
        "tingkat": tingkat_tindakan(r),
        "graf": graf_alasan(hasil),
        "kartu": kartu_kesimpulan(hasil),
        "diferensial": diferensial(hasil),
        "kenapa_tidak": kenapa_tidak(hasil),
        "jejak": jejak_rule(hasil),
        "jumlah_rule_terpicu": len(reasoner.rule_terpicu(hasil)),
        "jumlah_fakta_turunan": len(hasil.derivasi),
    }


# ------------------------------------------------------------------ sumber


@lru_cache(maxsize=1)
def daftar_sumber():
    """Kode sumber dari docs/pengetahuan_penyakit_daun_padi.md bagian 2, beserta pemakaiannya."""
    teks = (AKAR / "docs" / "pengetahuan_penyakit_daun_padi.md").read_text(encoding="utf-8")
    sumber = {}
    bagian = teks.split("## 2. Sumber", 1)[1].split("\n## ", 1)[0]
    for baris in bagian.splitlines():
        m = re.match(r"\|\s*`\[([A-Z0-9]+)\]`\s*\|\s*(.+?)\s*\|\s*(.+?)\s*\|$", baris)
        if m:
            sumber[m.group(1)] = {"kode": m.group(1), "judul": m.group(2), "guna": m.group(3), "url": ""}
    for m in re.finditer(r"-\s*`\[([A-Z0-9]+)\]`\s*(https?://\S+)", bagian):
        if m.group(1) in sumber:
            sumber[m.group(1)]["url"] = m.group(2)
    slug = re.search(r"Slug IRRI yang dibaca:(.*?)Rice Doctor", bagian, re.DOTALL)
    induk = sumber.get("I", {}).get("judul", "IRRI Rice Knowledge Bank")
    if slug:
        for m in re.finditer(r"`([a-z-]+)`\s*`\[(I-[A-Za-z]+)\]`", slug.group(1)):
            sumber[m.group(2)] = {
                "kode": m.group(2), "judul": f"IRRI Rice Knowledge Bank, lembar fakta {m.group(1)}",
                "guna": "Gejala, kondisi pemicu, pembeda, pengendalian",
                "url": f"http://www.knowledgebank.irri.org/training/fact-sheets/pest-management/diseases/item/{m.group(1)}",
            }
    sumber.pop("I", None)
    sumber.pop("RD", None)
    _ = induk

    # Pemakaian: di rule dan di baris basis pengetahuan.
    for s in sumber.values():
        s.update(rules=[], baris_kb=0)
    for id_rule, m in reasoner.metadata_rules().items():
        for kode in _pecah_sumber(m.get("sumber", "")):
            if kode in sumber:
                sumber[kode]["rules"].append(id_rule)
    for berkas in sorted((AKAR / "data" / "kb").glob("*.csv")):
        with berkas.open(encoding="utf-8", newline="") as f:
            for baris in csv.DictReader(f):
                for kode in _pecah_sumber(baris.get("sumber", "")):
                    if kode in sumber:
                        sumber[kode]["baris_kb"] += 1
    return sorted(sumber.values(), key=lambda s: (-len(s["rules"]) - s["baris_kb"], s["kode"]))


# ----------------------------------------------------------------- skenario


@lru_cache(maxsize=1)
def daftar_skenario():
    daftar = []
    for berkas in sorted(FOLDER_SKENARIO.glob("S*.yaml")):
        s = yaml.safe_load(berkas.read_text(encoding="utf-8"))
        harapan = [h.split()[2] for h in s.get("harapan_ada", []) if h.split()[1] == "padi:didugaTerserang"]
        daftar.append({
            "id": s["id"], "deskripsi": s["deskripsi"], "fakta": s["fakta"],
            "harapan_ada": s.get("harapan_ada", []), "harapan_tidak_ada": s.get("harapan_tidak_ada", []),
            "harapan_rule": [str(r) for r in s.get("harapan_rule", [])],
            "penyakit_harapan": [_label_istilah(h) for h in harapan],
            "penyakit_harapan_istilah": harapan,
            # True: skenario menuntut tidak ada dugaan sama sekali. False dengan daftar kosong:
            # skenario tidak menilai dugaan penyakit (misalnya hanya menguji anjuran atau alert).
            "tanpa_dugaan": any(h.split()[1] == "padi:didugaTerserang" and h.split()[2] == "*"
                                for h in s.get("harapan_tidak_ada", [])),
        })
    return tuple(daftar)


def _simpul(teks):
    if teks == "a":
        return RDF.type
    awalan, _, lokal = teks.partition(":")
    return URIRef({"padi": NS, "kasus": str(KASUS)}[awalan] + lokal)


def _cek_harapan(graf, harapan):
    s, p, o = harapan.split()
    s, p = _simpul(s), _simpul(p)
    if o == "*":
        return any(True for _ in graf.objects(s, p))
    try:
        angka = float(o)
        return any(isinstance(v, Literal) and abs(float(v) - angka) <= 0.01 for v in graf.objects(s, p))
    except ValueError:
        return (s, p, _simpul(o)) in graf


def _teks_harapan(harapan):
    s, p, o = harapan.split()
    pl = _label_istilah(p) if p != "a" else "adalah"
    ol = "apa pun" if o == "*" else (_label_istilah(o) if ":" in o else o.replace(".", ","))
    return f"{pl}: {ol}"


def turtle_skenario(s):
    return AWALAN_TTL + "".join(f"{f} .\n" for f in s["fakta"])


def jalankan_skenario(s, strata=None):
    mulai = time.perf_counter()
    hasil = reasoner.jalankan(turtle_skenario(s), strata=strata)
    durasi = (time.perf_counter() - mulai) * 1000
    ada = [{"harapan": h, "teks": _teks_harapan(h), "terpenuhi": _cek_harapan(hasil.graf, h)} for h in s["harapan_ada"]]
    tidak = [{"harapan": h, "teks": _teks_harapan(h), "terpenuhi": not _cek_harapan(hasil.graf, h)}
             for h in s["harapan_tidak_ada"]]
    terpicu = set(reasoner.rule_terpicu(hasil))
    rule = [{"id": r, "terpenuhi": r in terpicu} for r in s["harapan_rule"]]
    lulus = all(x["terpenuhi"] for x in ada + tidak + rule)
    return hasil, {"harapan_ada": ada, "harapan_tidak_ada": tidak, "harapan_rule": rule,
                   "lulus": lulus, "durasi_ms": round(durasi, 1), "rule_terpicu": sorted(terpicu)}


def analisis_skenario(id_skenario):
    s = next((x for x in daftar_skenario() if x["id"] == id_skenario), None)
    if s is None:
        return None
    hasil, cek = jalankan_skenario(s)
    fakta = []
    for f in s["fakta"]:
        sb, p, o = f.split()
        if p in ("a", "padi:punyaSampel", "padi:mencatatLesi"):
            continue
        objek = _simpul(o) if re.match(r"^[a-z]+:", o) else Literal(o.replace(".", ","))
        fakta.append({"triple": f, "teks": teks_fakta(hasil, (_simpul(sb), _simpul(p), objek))})
    diduga = [b["label"] for b in (reasoner.ringkasan(hasil) or [{}])[0].get("dugaan", [])]
    return {
        "skenario": {k: v for k, v in s.items() if k != "penyakit_harapan_istilah"},
        "fakta": fakta,
        "cek": cek,
        "dugaan_sistem": diduga,
        "turtle": turtle_skenario(s),
        "turtle_turunan": _turtle_turunan(hasil),
        **penjelasan_lengkap(hasil),
    }


def _turtle_turunan(hasil):
    g = Graph()
    g.bind("padi", PADI)
    g.bind("kasus", KASUS)
    for t in hasil.derivasi:
        g.add(t)
    return g.serialize(format="turtle")


# ----------------------------------------------------------------- evaluasi


ABLASI = (
    ("Lengkap (L1 sampai L5)", None),
    ("Tanpa abstraksi (L1)", {"L2", "L3", "L4", "L5"}),
    ("Tanpa status (L3)", {"L1", "L2", "L4", "L5"}),
    ("Tanpa alert (L5)", {"L1", "L2", "L3", "L4"}),
    ("Hanya dugaan (L1 dan L2)", {"L1", "L2"}),
)


_kunci_evaluasi = threading.Lock()


def evaluasi():
    """Hasil evaluasi, dihitung sekali. Permintaan yang datang selagi dihitung menunggu hasil yang sama."""
    with _kunci_evaluasi:
        return _evaluasi()


@lru_cache(maxsize=1)
def _evaluasi():
    """Jalankan semua skenario uji, hitung metrik, matriks kebingungan dugaan, dan ablasi strata."""
    mulai = time.perf_counter()
    skenario = daftar_skenario()
    per = []
    terpicu_total = {}
    matriks = {}
    benar_dugaan = total_dugaan = 0
    fp_dugaan = 0
    for s in skenario:
        hasil, cek = jalankan_skenario(s)
        diduga = sorted(nama(o) for obs in _pengamatan(hasil) for o in hasil.graf.objects(obs, PADI.didugaTerserang))
        harapan = s["penyakit_harapan_istilah"]
        dilarang_semua = any(h.split()[1] == "padi:didugaTerserang" and h.split()[2] == "*"
                             for h in s["harapan_tidak_ada"])
        for r in cek["rule_terpicu"]:
            terpicu_total.setdefault(r, []).append(s["id"])
        # Matriks: baris = penyakit harapan (atau "tanpa dugaan"), kolom = dugaan sistem.
        # Dugaan yang juga diharapkan (kasus dua penyakit sekaligus) tidak dihitung sebagai salah.
        baris_m = harapan or (["(tanpa dugaan)"] if dilarang_semua else [])
        lain = [d for d in diduga if d not in harapan] or ["(tanpa dugaan)"]
        for h in baris_m:
            for k in ([h] if h in diduga else lain):
                matriks.setdefault(h, {}).setdefault(k, 0)
                matriks[h][k] += 1
        if harapan:
            total_dugaan += len(harapan)
            benar_dugaan += sum(1 for h in harapan if h in diduga)
        fp_dugaan += sum(1 for d in diduga if d not in harapan) if (harapan or dilarang_semua) else 0
        per.append({
            "id": s["id"], "deskripsi": s["deskripsi"], "lulus": cek["lulus"], "durasi_ms": cek["durasi_ms"],
            "harapan_ada": [sum(x["terpenuhi"] for x in cek["harapan_ada"]), len(cek["harapan_ada"])],
            "harapan_tidak_ada": [sum(x["terpenuhi"] for x in cek["harapan_tidak_ada"]), len(cek["harapan_tidak_ada"])],
            "harapan_rule": [sum(x["terpenuhi"] for x in cek["harapan_rule"]), len(cek["harapan_rule"])],
            "penyakit_harapan": [_label_istilah(h) for h in harapan],
            "dugaan_sistem": [_label_istilah(d) for d in diduga],
            "rule_terpicu": len(cek["rule_terpicu"]),
        })

    def jumlah(kunci):
        return sum(p[kunci][0] for p in per), sum(p[kunci][1] for p in per)

    ada, tidak, rul = jumlah("harapan_ada"), jumlah("harapan_tidak_ada"), jumlah("harapan_rule")
    semua_rule = sorted(syarat_rules())
    meta = reasoner.metadata_rules()

    ablasi = []
    for judul, strata in ABLASI:
        lulus = terpenuhi = total = benar = 0
        for s in skenario:
            hasil, cek = jalankan_skenario(s, strata=strata)
            lulus += cek["lulus"]
            terpenuhi += sum(x["terpenuhi"] for x in cek["harapan_ada"])
            total += len(cek["harapan_ada"])
            diduga = {nama(o) for obs in _pengamatan(hasil) for o in hasil.graf.objects(obs, PADI.didugaTerserang)}
            benar += sum(1 for h in s["penyakit_harapan_istilah"] if h in diduga)
        ablasi.append({
            "judul": judul, "strata": sorted(strata) if strata else ["L1", "L2", "L3", "L4", "L5"],
            "lulus": [lulus, len(skenario)], "harapan_ada": [terpenuhi, total],
            "dugaan_benar": [benar, total_dugaan],
        })

    label_m = sorted({*matriks, *(k for v in matriks.values() for k in v)},
                     key=lambda x: (x == "(tanpa dugaan)", _label_istilah(x)))
    return {
        "jumlah_skenario": len(skenario),
        "lulus": [sum(p["lulus"] for p in per), len(per)],
        "harapan_ada": list(ada), "harapan_tidak_ada": list(tidak), "harapan_rule": list(rul),
        "dugaan": {"benar": benar_dugaan, "total": total_dugaan, "salah_tambah": fp_dugaan},
        "cakupan_rule": {
            "terpicu": len([r for r in semua_rule if r in terpicu_total]), "total": len(semua_rule),
            "per_rule": [{"id": r, "nama": meta.get(r, {}).get("nama", ""), "skenario": terpicu_total.get(r, [])}
                         for r in semua_rule],
        },
        "per_strata": [
            {"strata": st, "nama": NAMA_STRATA[st],
             "rule": len([r for r in semua_rule if r.split("-")[1] == st]),
             "terpicu": len([r for r in semua_rule if r.split("-")[1] == st and r in terpicu_total])}
            for st in sorted(NAMA_STRATA)
        ],
        "matriks": {
            "label": [{"istilah": x, "label": x if x.startswith("(") else _label_istilah(x)} for x in label_m],
            "isi": matriks,
        },
        "ablasi": ablasi,
        "rerata_ms": round(sum(p["durasi_ms"] for p in per) / max(len(per), 1), 1),
        "per_skenario": per,
        "durasi_total_s": round(time.perf_counter() - mulai, 1),
    }


# ------------------------------------------------------- basis pengetahuan


@lru_cache(maxsize=1)
def basis_pengetahuan():
    meta = reasoner.metadata_rules()
    syarat = syarat_rules()
    skenario = daftar_skenario()
    diharapkan = {}
    for s in skenario:
        for r in s["harapan_rule"]:
            diharapkan.setdefault(r, []).append(s["id"])

    rules = []
    for id_rule, m in meta.items():
        s = syarat.get(id_rule, {})
        rules.append({
            "id": id_rule, "strata": m["strata"], "jenis": NAMA_STRATA.get(m["strata"], m["strata"]),
            "lingkup": m.get("lingkup", ""), "nama": m["nama"], "jika": m["jika"], "maka": m["maka"],
            "penjelasan": m["penjelasan"], "sumber": m["sumber"], "kode_sumber": _pecah_sumber(m["sumber"]),
            "status_sumber": m["status_sumber"], "mekanisme": m.get("mekanisme_sparql", ""),
            "catatan": m.get("catatan", ""), "contoh": m.get("contoh_kasus", ""),
            "catatan_pakar": m.get("catatan_pakar", ""),
            "syarat": {k: [{"istilah": b, "label": _label_istilah(b)} for b in s.get(k, [])]
                       for k in ("semua", "salah_satu", "menolak", "simpulan")},
            "diharapkan_di": diharapkan.get(id_rule, []),
        })

    # Penyakit, dengan relasinya.
    graf = _graf()
    penyakit = []
    for p in penyakit_kb():
        iri = PADI[p["istilah"][5:]]
        penyakit.append({
            **p,
            "gejala": [{"istilah": g, "label": _label_istilah(g)} for g in p["gejala"]],
            "alt_label": sorted(str(x) for x in graf.objects(iri, SKOS.altLabel)),
            "pemicu": sorted(label(x) for x in graf.objects(iri, PADI.dipicuOleh)),
            "tindakan": sorted({label(x) for x in graf.subjects(PADI.mengendalikan, iri)}
                               | {label(x) for x in graf.objects(iri, PADI.dikendalikanOleh)}),
            "varietas_tahan": sorted(label(x) for x in graf.subjects(PADI.tahanTerhadap, iri)),
            "rules": sorted(r for r, s in syarat.items() if p["istilah"] in s["simpulan"]),
            "sumber": str(graf.value(iri, DCT.source) or ""),
        })

    # Ukuran graf.
    mentah = Graph()
    for berkas in BERKAS_KOSAKATA:
        mentah.parse(berkas, format="turtle")
    tertutup = len(graf)
    per_strata = {}
    for r in rules:
        per_strata[r["strata"]] = per_strata.get(r["strata"], 0) + 1
    return {
        "ringkas": {
            "penyakit": len(penyakit),
            "gejala": len(set(graf.subjects(RDF.type, PADI.Gejala))) or len(
                {g for p in penyakit for g in (x["istilah"] for x in p["gejala"])}),
            "rule": len(rules),
            "sumber": len(daftar_sumber()),
            "triple": len(mentah),
            "triple_turunan": tertutup - len(mentah),
            "per_strata": [{"strata": k, "nama": NAMA_STRATA.get(k, k), "jumlah": v} for k, v in sorted(per_strata.items())],
        },
        "rules": rules,
        "penyakit": penyakit,
        "sumber": daftar_sumber(),
    }


# -------------------------------------------------------------------- SPARQL


@lru_cache(maxsize=1)
def contoh_kueri():
    daftar = []
    for berkas in sorted(FOLDER_KUERI.glob("*.rq")):
        teks = berkas.read_text(encoding="utf-8")
        judul = next((b.lstrip("# ").strip() for b in teks.splitlines() if b.startswith("#")), berkas.stem)
        daftar.append({"nama": berkas.stem, "judul": judul, "sparql": teks})
    daftar.extend(TAMBAHAN_KUERI)
    return tuple(daftar)


TAMBAHAN_KUERI = [
    {"nama": "x01_inventaris", "judul": "Inventaris knowledge graph: jumlah individu per kelas (termasuk hasil inferensi OWL)",
     "sparql": AWALAN_SPARQL + """SELECT ?kelas (COUNT(DISTINCT ?x) AS ?jumlah) WHERE {
  VALUES ?kelas { padi:Penyakit padi:PenyakitJamur padi:PenyakitBakteri padi:PenyakitVirus padi:Patogen
                  padi:Gejala padi:GejalaDaun padi:GejalaTanaman padi:Tindakan padi:TindakanKimia
                  padi:TindakanKulturTeknis padi:FaktorPemicu padi:Varietas padi:Rule padi:JenisAlert }
  ?x a ?kelas .
} GROUP BY ?kelas ORDER BY DESC(?jumlah)
"""},
    {"nama": "x02_rule_per_sumber", "judul": "Asal rule: jumlah rule per strata dan status sumber",
     "sparql": AWALAN_SPARQL + """SELECT ?strata ?status (COUNT(?rule) AS ?jumlah) WHERE {
  ?rule a padi:Rule ; padi:strataRule ?strata ; padi:statusSumber ?status .
} GROUP BY ?strata ?status ORDER BY ?strata ?status
"""},
    {"nama": "x03_rule_membaca_gejala", "judul": "Rule mana yang membaca gejala 'bercak runcing dua ujung', dan apa simpulannya?",
     "sparql": AWALAN_SPARQL + """SELECT ?id ?nama ?jenis ?simpulan WHERE {
  ?rule padi:idRule ?id ; rdfs:label ?nama ; padi:menyimpulkan ?s .
  ?s rdfs:label ?simpulan .
  { ?rule padi:membutuhkanSemua padi:BercakRuncingDuaUjung . BIND("wajib" AS ?jenis) }
  UNION
  { ?rule padi:membutuhkanSalahSatu padi:BercakRuncingDuaUjung . BIND("salah satu" AS ?jenis) }
} ORDER BY ?id
"""},
    {"nama": "x04_profil_penyakit", "judul": "Profil pakar hawar daun bakteri: patogen, gejala, pemicu, dan rule yang menyimpulkannya",
     "sparql": AWALAN_SPARQL + """SELECT ?bagian ?isi WHERE {
  { padi:HawarDaunBakteri padi:disebabkanOleh ?x . ?x rdfs:label ?isi . BIND("patogen" AS ?bagian) }
  UNION { padi:HawarDaunBakteri padi:menimbulkanGejala ?x . ?x rdfs:label ?isi . BIND("gejala" AS ?bagian) }
  UNION { padi:HawarDaunBakteri padi:dipicuOleh ?x . ?x rdfs:label ?isi . BIND("pemicu" AS ?bagian) }
  UNION { ?r padi:menyimpulkan padi:HawarDaunBakteri ; padi:idRule ?id ; rdfs:label ?n .
          BIND(CONCAT(?id, " ", ?n) AS ?isi) BIND("rule" AS ?bagian) }
} ORDER BY ?bagian ?isi
"""},
    {"nama": "x05_kelengkapan", "judul": "Cek kelengkapan (FILTER NOT EXISTS): penyakit yang belum punya rule dugaan",
     "sparql": AWALAN_SPARQL + """SELECT ?penyakit ?label WHERE {
  ?penyakit a padi:Penyakit ; rdfs:label ?label .
  FILTER NOT EXISTS { ?r a padi:Rule ; padi:strataRule "L2" ; padi:menyimpulkan ?penyakit }
} ORDER BY ?label
"""},
    {"nama": "x06_gejala_bersama", "judul": "Gejala yang ditimbulkan lebih dari satu penyakit (sumber kebingungan diagnosis)",
     "sparql": AWALAN_SPARQL + """SELECT ?gejala (COUNT(DISTINCT ?p) AS ?jumlah_penyakit)
       (GROUP_CONCAT(DISTINCT ?lp; separator=", ") AS ?penyakit) WHERE {
  ?p padi:menimbulkanGejala ?g ; rdfs:label ?lp .
  ?g rdfs:label ?gejala .
} GROUP BY ?gejala HAVING (COUNT(DISTINCT ?p) > 1) ORDER BY DESC(?jumlah_penyakit)
"""},
    {"nama": "x07_dugaan_kasus", "judul": "Hasil konsultasi: dugaan, rekomendasi, dan alert untuk kasus yang disertakan (centang 'sertakan kasus')",
     "sparql": AWALAN_SPARQL + """SELECT ?pengamatan ?jenis ?label WHERE {
  ?pengamatan a padi:Pengamatan .
  { ?pengamatan padi:didugaTerserang ?x . BIND("dugaan" AS ?jenis) }
  UNION { ?pengamatan padi:punyaRekomendasi ?x . BIND("rekomendasi" AS ?jenis) }
  UNION { ?pengamatan padi:punyaAlert ?a . ?a padi:jenisAlert ?x . BIND("alert" AS ?jenis) }
  ?x rdfs:label ?label .
} ORDER BY ?jenis ?label
"""},
    {"nama": "x08_ask_rule_bersumber", "judul": "ASK: apakah semua rule dugaan (L2) punya sumber tertulis?",
     "sparql": AWALAN_SPARQL + """ASK {
  FILTER NOT EXISTS { ?r a padi:Rule ; padi:strataRule "L2" . FILTER NOT EXISTS { ?r dcterms:source ?s } }
}
"""},
]


def jalankan_sparql(sparql, id_skenario=None):
    """SELECT atau ASK hanya-baca atas KB tertutup, opsional ditambah ABox dan hasil inferensi satu skenario."""
    inti = re.sub(r"<[^>\s]*>", " ", sparql)
    inti = re.sub(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'', " ", inti)
    inti = re.sub(r"#[^\n]*", " ", inti)
    if KATA_UBAH.search(inti) or not re.search(r"\b(SELECT|ASK)\b", inti, re.IGNORECASE):
        raise GalatKueri("Hanya kueri SELECT dan ASK yang diizinkan; knowledge graph ini hanya-baca.")
    if not re.search(r"^\s*PREFIX\s+padi:", sparql, re.IGNORECASE | re.MULTILINE):
        sparql = AWALAN_SPARQL + sparql
    graf = _graf()
    if id_skenario:
        s = next((x for x in daftar_skenario() if x["id"] == id_skenario), None)
        if s is None:
            raise GalatKueri(f"Skenario {id_skenario} tidak ada.")
        graf = reasoner.jalankan(turtle_skenario(s)).graf
    mulai = time.perf_counter()
    try:
        hasil = graf.query(sparql)
    except Exception as galat:
        raise GalatKueri(f"Kueri tidak bisa dijalankan: {galat}") from galat
    if hasil.type == "ASK":
        return {"jenis": "ASK", "boolean": bool(hasil.askAnswer),
                "durasi_ms": round((time.perf_counter() - mulai) * 1000, 1)}
    kolom = [str(v) for v in hasil.vars]
    baris = []
    for b in hasil:
        baris.append({k: (label(b[k]) if isinstance(b[k], Literal) else nama(b[k])) for k in kolom if b[k] is not None})
        if len(baris) > BATAS_BARIS:
            break
    return {"jenis": "SELECT", "kolom": kolom, "baris": baris[:BATAS_BARIS], "dipotong": len(baris) > BATAS_BARIS,
            "durasi_ms": round((time.perf_counter() - mulai) * 1000, 1), "jumlah_triple": len(graf)}
