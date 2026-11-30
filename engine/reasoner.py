"""Engine inferensi: closure OWL RL, lalu rules SPARQL per strata sampai fixpoint.

    from engine.reasoner import jalankan, ringkasan, jelaskan

    hasil = jalankan(turtle_abox)        # periksa ABox, closure, rules L1..L5, closure
    ringkasan(hasil)                     # dugaan, status, rekomendasi, alert per pengamatan
    jelaskan(hasil, (s, p, o))           # pohon alasan sampai fakta masukan

Dari baris perintah:
    python engine/reasoner.py data/cases/contoh_hdb.ttl

Cara kerja rules: setiap rule di rules/L*.ru berbentuk INSERT { kepala } WHERE { badan }.
Engine tidak mengeksekusinya sebagai UPDATE, tetapi menjalankan badannya sebagai
SELECT dan mengisi kepala untuk tiap solusi. Dengan begitu setiap triple baru
bisa dicatat bersama rule pembuatnya, premis yang cocok, dan nomor putarannya.
Graf dibangun ulang dari data asli di setiap pemanggilan, jadi tidak ada
kesimpulan basi dari kasus sebelumnya.
"""

import csv
import re
import sys
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

import owlrl
from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS
from rdflib.plugins.sparql import prepareQuery
from rdflib.plugins.sparql.parserutils import CompValue
from rdflib.term import Variable

try:
    from engine.cek_abox import BERKAS_KOSAKATA, periksa_abox
except ImportError:  # dijalankan sebagai skrip: python engine/reasoner.py
    from cek_abox import BERKAS_KOSAKATA, periksa_abox

AKAR = Path(__file__).resolve().parent.parent
FOLDER_RULES = AKAR / "rules"
NS = "http://example.org/padi#"
PADI = Namespace(NS)
AWALAN = f"PREFIX padi: <{NS}>\n"
BATAS_PUTARAN = 20


class AboxTidakValid(ValueError):
    """ABox kasus ditolak pemeriksa kosakata. Laporannya ada di .laporan."""

    def __init__(self, laporan):
        super().__init__("ABox kasus tidak valid; lihat laporan pemeriksa.")
        self.laporan = laporan


@dataclass(frozen=True)
class Rule:
    id: str
    strata: str
    kepala: tuple  # templat triple, boleh berisi Variable
    kueri: object  # badan sebagai SELECT *, sudah di-prepare
    pola_positif: tuple  # tiap unsur: daftar pola triple satu BGP, tanpa bagian NOT EXISTS


@dataclass(frozen=True)
class Derivasi:
    triple: tuple
    rule: str
    strata: str
    putaran: int
    premis: tuple


@dataclass
class Hasil:
    graf: Graph
    kasus: Graph
    derivasi: dict = field(default_factory=dict)  # triple -> [Derivasi, ...]
    laporan_abox: dict = field(default_factory=dict)


# ---------------------------------------------------------------------- rules


def _kumpulkan_bgp(simpul, hasil):
    """Kumpulkan pola triple positif dari aljabar SPARQL.

    Ekspresi FILTER dan BIND tidak dimasuki, sehingga pola di dalam NOT EXISTS
    tidak ikut: ketiadaan fakta bukan premis yang bisa ditunjuk.
    """
    if isinstance(simpul, CompValue):
        if simpul.name == "BGP":
            if simpul.triples:
                hasil.append(list(simpul.triples))
            return
        for kunci, nilai in simpul.items():
            if kunci != "expr":
                _kumpulkan_bgp(nilai, hasil)
    elif isinstance(simpul, (list, tuple)):
        for anak in simpul:
            _kumpulkan_bgp(anak, hasil)


@lru_cache(maxsize=1)
def muat_rules():
    """Baca semua rules/L*.ru. Urutan berkas dan urutan rule di dalamnya dipertahankan."""
    rules = []
    for berkas in sorted(FOLDER_RULES.glob("L[0-9]_*.ru")):
        potongan = re.split(r"^# @rule\s+(\S+).*$", berkas.read_text(encoding="utf-8"), flags=re.MULTILINE)
        for id_rule, teks in zip(potongan[1::2], potongan[2::2]):
            cocok = re.search(r"INSERT\s*\{(.*?)\}\s*WHERE\s*\{(.*)\}", teks, flags=re.DOTALL)
            if not cocok:
                raise ValueError(f"{berkas.name}: rule {id_rule} tidak berbentuk INSERT {{...}} WHERE {{...}}")
            kepala, badan = cocok.group(1), cocok.group(2)
            templat = prepareQuery(f"{AWALAN}CONSTRUCT {{ {kepala} }} WHERE {{ {badan} }}").algebra.template
            kueri = prepareQuery(f"{AWALAN}SELECT * WHERE {{ {badan} }}")
            pola = []
            _kumpulkan_bgp(kueri.algebra, pola)
            rules.append(
                Rule(
                    id=id_rule,
                    strata=id_rule.split("-")[1],
                    kepala=tuple(templat),
                    kueri=kueri,
                    pola_positif=tuple(tuple(p) for p in pola),
                )
            )
    return tuple(rules)


@lru_cache(maxsize=1)
def metadata_rules():
    """Nama, penjelasan, dan sumber tiap rule dari rules/tabel_rules.csv."""
    with (FOLDER_RULES / "tabel_rules.csv").open(encoding="utf-8", newline="") as berkas:
        return {baris["id"]: baris for baris in csv.DictReader(berkas)}


def _isi(pola, ikatan):
    return tuple(ikatan.get(t, t) if isinstance(t, Variable) else t for t in pola)


def _premis(graf, rule, ikatan):
    """Fakta di graf yang cocok dengan pola positif rule untuk satu solusi."""
    premis = set()
    for bgp in rule.pola_positif:
        terisi = [_isi(pola, ikatan) for pola in bgp]
        if all(not isinstance(t, Variable) for pola in terisi for t in pola):
            if all(pola in graf for pola in terisi):
                premis.update(terisi)
            continue
        # Masih ada variabel (misalnya rumpun sampel di dalam agregat): cari
        # semua pencocokan yang konsisten dengan ikatan solusi.
        teks = " . ".join(" ".join(t.n3() for t in pola) for pola in terisi)
        for baris in graf.query(f"SELECT * WHERE {{ {teks} }}"):
            lokal = {Variable(k): v for k, v in baris.asdict().items()}
            premis.update(_isi(pola, lokal) for pola in terisi)
    return tuple(sorted(premis))


def _terapkan(rule, hasil, putaran):
    """Jalankan satu rule sekali. Kembalikan jumlah triple baru."""
    graf = hasil.graf
    calon = []
    for baris in graf.query(rule.kueri):
        ikatan = {Variable(k): v for k, v in baris.asdict().items()}
        triple_kepala = [_isi(pola, ikatan) for pola in rule.kepala]
        if any(isinstance(t, Variable) for triple in triple_kepala for t in triple):
            continue
        calon.append((triple_kepala, ikatan))

    baru = 0
    for triple_kepala, ikatan in calon:
        premis = None
        for triple in triple_kepala:
            sudah_ada = triple in graf
            tercatat = hasil.derivasi.get(triple, [])
            if sudah_ada and (not tercatat or any(d.rule == rule.id for d in tercatat)):
                # Fakta masukan atau KB, atau derivasi rule ini sudah dicatat.
                continue
            if premis is None:
                premis = _premis(graf, rule, ikatan)
            hasil.derivasi.setdefault(triple, []).append(
                Derivasi(triple=triple, rule=rule.id, strata=rule.strata, putaran=putaran, premis=premis)
            )
            if not sudah_ada:
                graf.add(triple)
                baru += 1
    return baru


# --------------------------------------------------------------------- engine


@lru_cache(maxsize=1)
def _kb_tertutup():
    """Ontologi dan basis pengetahuan, sudah diberi closure OWL RL. Dihitung sekali."""
    graf = Graph()
    for berkas in BERKAS_KOSAKATA:
        graf.parse(berkas, format="turtle")
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graf)
    return graf


@lru_cache(maxsize=1)
def _kb_mentah():
    """(TBox, basis pengetahuan) tanpa closure, untuk closure ringkas per kasus.

    Berkas pertama adalah TBox; sisanya (fakta KB dan rule) digabung jadi satu graf.
    """
    def tanpa_literal(berkas_berkas):
        # Label, keterangan, dan anotasi lain tidak memengaruhi inferensi, tetapi
        # owlrl tetap memproses tiap literal sebagai simpul. Membuangnya memangkas
        # waktu closure per kasus lebih dari separuh.
        lengkap, inti = Graph(), Graph()
        for berkas in berkas_berkas:
            lengkap.parse(berkas, format="turtle")
        for triple in lengkap:
            if not isinstance(triple[2], Literal):
                inti.add(triple)
        return inti

    return tanpa_literal(BERKAS_KOSAKATA[:1]), tanpa_literal(BERKAS_KOSAKATA[1:])


def _closure_ringkas(hasil):
    """Closure OWL RL untuk fakta kasus dan hasil rule, tanpa mengulang seluruh KB.

    Closure KB sendiri sudah dihitung sekali (_kb_tertutup). Yang masih perlu
    diturunkan hanyalah kesimpulan yang melibatkan fakta kasus: tipe dari domain
    dan range, properti kebalikan, dan property chain. Untuk itu cukup TBox,
    fakta kasus, hasil rule, dan fakta KB milik simpul yang dirujuk (satu
    langkah, cukup untuk chain dua properti). Sekitar empat kali lebih cepat
    daripada closure graf penuh; kesetaraannya diuji di tests/test_engine.py.
    """
    tbox, kb = _kb_mentah()
    inti = set(hasil.kasus) | set(hasil.derivasi)
    kecil = Graph()
    for triple in tbox:
        kecil.add(triple)
    for triple in inti:
        kecil.add(triple)
    for simpul in {t for triple in inti for t in triple if isinstance(t, URIRef)}:
        for triple in kb.triples((simpul, None, None)):
            kecil.add(triple)
    owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(kecil)
    for triple in kecil:
        hasil.graf.add(triple)


def jalankan(turtle, periksa=True, closure_penuh=False, strata=None):
    """Jalankan seluruh inferensi untuk satu ABox kasus (teks Turtle).

    closure_penuh=True menjalankan closure OWL RL atas seluruh graf sebelum dan
    sesudah rules. Hasilnya sama, hanya lebih lambat; dipakai sebagai pembanding.
    strata: kumpulan strata yang dijalankan (misalnya {"L2", "L4"}); bawaan semua.
    Dipakai untuk uji ablasi di halaman evaluasi.
    """
    laporan = periksa_abox(turtle) if periksa else {}
    if periksa and not laporan["valid"]:
        raise AboxTidakValid(laporan)

    kasus = Graph()
    kasus.parse(data=turtle, format="turtle")

    graf = Graph()
    for prefix, ruang in kasus.namespaces():
        graf.bind(prefix, ruang)
    graf.bind("padi", PADI)
    for triple in _kb_tertutup():
        graf.add(triple)
    for triple in kasus:
        graf.add(triple)

    hasil = Hasil(graf=graf, kasus=kasus, laporan_abox=laporan)

    # a. closure OWL RL: subkelas, properti kebalikan, property chain.
    #    KB sudah tertutup; rules hanya membaca fakta kasus apa adanya dan
    #    hierarki kelas individu KB, jadi closure atas fakta kasus bisa ditunda.
    if closure_penuh:
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graf)

    # b. rules per strata, tiap strata diulang sampai tidak ada fakta baru
    rules = [r for r in muat_rules() if strata is None or r.strata in strata]
    for strata in sorted({r.strata for r in rules}):
        putaran = 0
        while True:
            putaran += 1
            if putaran > BATAS_PUTARAN:
                raise RuntimeError(f"Strata {strata} tidak mencapai fixpoint dalam {BATAS_PUTARAN} putaran.")
            if not sum(_terapkan(r, hasil, putaran) for r in rules if r.strata == strata):
                break

    # c. closure atas fakta kasus dan hasil rule: tipe, property chain, inverse
    if closure_penuh:
        owlrl.DeductiveClosure(owlrl.OWLRL_Semantics).expand(graf)
    else:
        _closure_ringkas(hasil)
    return hasil


# ----------------------------------------------------------------- penjelasan


def _label(graf, simpul):
    if isinstance(simpul, Literal):
        nilai = simpul.toPython()
        return f"{float(nilai):.4g}" if isinstance(nilai, (int, float)) or hasattr(nilai, "quantize") else str(nilai)
    label = [teks for teks in graf.objects(simpul, RDFS.label) if getattr(teks, "language", None) == "id"]
    if label:
        return str(label[0])
    try:
        return graf.namespace_manager.qname(simpul)
    except Exception:
        return str(simpul)


def kalimat(hasil, triple):
    """Tulis satu triple sebagai kalimat pendek berbahasa Indonesia."""
    s, p, o = triple
    graf = hasil.graf
    subjek = graf.namespace_manager.qname(s) if isinstance(s, URIRef) else str(s)
    if p == RDF.type:
        return f"{subjek} adalah {_label(graf, o)}"
    return f"{subjek} {_label(graf, p)} {_label(graf, o)}"


def jelaskan(hasil, triple, _jalur=()):
    """Pohon alasan sebuah fakta: rule pembuatnya dan premisnya, sampai fakta masukan."""
    simpul = {"fakta": kalimat(hasil, triple), "triple": triple}
    daftar = hasil.derivasi.get(triple)
    if not daftar:
        if triple in hasil.kasus:
            simpul["asal"] = "fakta kasus"
        elif triple in _kb_tertutup():
            simpul["asal"] = "basis pengetahuan"
        else:
            simpul["asal"] = "closure OWL"
        return simpul

    simpul["asal"] = "rule"
    simpul["alasan"] = []
    for d in daftar:
        meta = metadata_rules().get(d.rule, {})
        simpul["alasan"].append(
            {
                "rule": d.rule,
                "nama": meta.get("nama", ""),
                "penjelasan": meta.get("penjelasan", ""),
                "sumber": meta.get("sumber", ""),
                "status_sumber": meta.get("status_sumber", ""),
                "putaran": d.putaran,
                "premis": [
                    jelaskan(hasil, p, _jalur + (triple,)) for p in d.premis if p != triple and p not in _jalur
                ],
            }
        )
    return simpul


def pohon_teks(simpul, indentasi=0, _sudah=None):
    """Ubah keluaran jelaskan() menjadi teks berindentasi.

    Fakta turunan yang sama hanya diuraikan sekali; kemunculan berikutnya
    cukup dirujuk, supaya pohon tidak membengkak.
    """
    sudah = set() if _sudah is None else _sudah
    pad = "  " * indentasi
    if simpul["asal"] != "rule":
        return f"{pad}- {simpul['fakta']}  [{simpul['asal']}]"
    if simpul["triple"] in sudah:
        return f"{pad}- {simpul['fakta']}  [sudah diuraikan di atas]"
    sudah.add(simpul["triple"])
    baris = [f"{pad}- {simpul['fakta']}"]
    for alasan in simpul["alasan"]:
        baris.append(f"{pad}  karena {alasan['rule']} ({alasan['nama']}); sumber: {alasan['sumber']}")
        baris.extend(pohon_teks(premis, indentasi + 2, sudah) for premis in alasan["premis"])
    return "\n".join(baris)


# ------------------------------------------------------------------ ringkasan


def ringkasan(hasil):
    """Kesimpulan tiap pengamatan, siap ditampilkan atau diubah ke JSON."""
    graf = hasil.graf

    def nama(simpul):
        return simpul.split("#")[1] if str(simpul).startswith(NS) else graf.namespace_manager.qname(simpul)

    def butir(pengamatan, predikat):
        return sorted(
            ({"istilah": nama(o), "label": _label(graf, o)} for o in graf.objects(pengamatan, predikat)),
            key=lambda b: b["istilah"],
        )

    def angka(pengamatan, predikat):
        nilai = graf.value(pengamatan, predikat)
        return None if nilai is None else round(float(nilai), 2)

    daftar = []
    for pengamatan in sorted(hasil.kasus.subjects(RDF.type, PADI.Pengamatan)):
        daftar.append(
            {
                "pengamatan": graf.namespace_manager.qname(pengamatan),
                "dugaan": butir(pengamatan, PADI.didugaTerserang),
                "patogen": butir(pengamatan, PADI.didugaTerinfeksi),
                "kondisi_mendukung": butir(pengamatan, PADI.kondisiMendukung),
                "berisiko_berkembang_cepat": butir(pengamatan, PADI.berisikoBerkembangCepat),
                "rata_luas_daun_sakit": angka(pengamatan, PADI.rataLuasDaunSakit),
                "keparahan_hdb": angka(pengamatan, PADI.keparahanHDB),
                "status": butir(pengamatan, PADI.status),
                "tambahan_kehilangan_hasil": [
                    angka(pengamatan, PADI.tambahanKehilanganHasilMin),
                    angka(pengamatan, PADI.tambahanKehilanganHasilMax),
                ],
                "reaksi_lapangan_hdb": butir(pengamatan, PADI.reaksiLapanganHDB),
                "tingkat_serangan": butir(pengamatan, PADI.tingkatSerangan),
                "rekomendasi": butir(pengamatan, PADI.punyaRekomendasi),
                "alert": sorted(
                    (
                        {"istilah": nama(jenis), "label": _label(graf, jenis), "keterangan": str(graf.value(jenis, RDFS.comment) or "")}
                        for alert in graf.objects(pengamatan, PADI.punyaAlert)
                        for jenis in graf.objects(alert, PADI.jenisAlert)
                    ),
                    key=lambda b: b["istilah"],
                ),
            }
        )
    return daftar


def rule_terpicu(hasil):
    return sorted({d.rule for daftar in hasil.derivasi.values() for d in daftar})


def main(argumen):
    if len(argumen) != 1:
        print(__doc__)
        return 2
    try:
        hasil = jalankan(Path(argumen[0]).read_text(encoding="utf-8"))
    except AboxTidakValid as galat:
        import json

        print(json.dumps(galat.laporan, ensure_ascii=False, indent=2))
        return 1

    for r in ringkasan(hasil):
        print(f"== {r['pengamatan']}")
        for judul, kunci in (("Dugaan", "dugaan"), ("Patogen", "patogen"), ("Status", "status"),
                             ("Rekomendasi", "rekomendasi"), ("Alert", "alert")):
            print(f"{judul}: " + (", ".join(b["label"] for b in r[kunci]) or "-"))
        if r["keparahan_hdb"] is not None:
            print(f"Keparahan HDB: {r['keparahan_hdb']}%")
    print(f"\nRule terpicu ({len(rule_terpicu(hasil))}): " + " ".join(rule_terpicu(hasil)))

    print("\n== Alasan")
    sudah = set()
    for pengamatan in sorted(hasil.kasus.subjects(RDF.type, PADI.Pengamatan)):
        for predikat in (PADI.didugaTerserang, PADI.status, PADI.punyaRekomendasi):
            for objek in sorted(hasil.graf.objects(pengamatan, predikat)):
                print(pohon_teks(jelaskan(hasil, (pengamatan, predikat, objek)), _sudah=sudah))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
