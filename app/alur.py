"""Alur konsultasi per giliran, dengan jejak lengkap tiap langkah.

Satu giliran:
  1. masukan    teks dan/atau gambar dari pengguna
  2. parser     menyusun fakta kasus (ABox) dari masukan
  3. agen_db    parser bertanya ke agen basis data: istilah ini ada atau tidak?
  4. kueri      SPARQL ke basis data: rule terkait, syaratnya, kandidat penyakit
  5. inferensi  engine menjalankan rule atas semua fakta sesi
  6. keputusan  cukup untuk anjuran? kalau belum, pertanyaan apa berikutnya?
  7. jawaban    balasan ke pengguna
  8. memori     keadaan memori sesi setelah giliran ini

Setiap langkah menyimpan permintaan dan jawabannya apa adanya, supaya antarmuka
bisa menunjukkan bukti: kueri yang dijalankan, keluaran basis data, percakapan
dengan agen DB, dan isi memori.

Parser punya tiga wujud. ParserOpenRouter memanggil model lewat OpenRouter dan
dipakai bila ada OPENROUTER_API_KEY. ParserLLM memakai Claude lewat API Anthropic
dan dipakai bila hanya ada kredensial Anthropic. Keduanya bisa membaca gambar dan
memakai alat yang sama. ParserKataKunci adalah cadangan tanpa LLM: hanya teks,
mencocokkan kata dengan label dan sinonim di basis data.

    from app.alur import Sesi
    sesi = Sesi()
    giliran = sesi.proses("Daun menghawar mulai dari tepi")
    giliran["jawaban"]["teks"]
"""

import base64
import json
import os
import re
import time
import uuid
from datetime import datetime
from pathlib import Path

from rdflib import Graph, Literal, Namespace, URIRef
from rdflib.namespace import RDF, RDFS, XSD

from app.agen_db import AKAR, MODEL, BasisData, GalatAgen, muat_env
from app import telusur
from engine import reasoner
from engine.cek_abox import NS, PADI, _kata

KASUS = Namespace("http://example.org/kasus#")
OBS = KASUS.obs
FOLDER_SESI = AKAR / "data" / "sesi"
AWALAN_TURTLE = f"@prefix padi: <{NS}> .\n@prefix kasus: <{KASUS}> .\n@prefix xsd: <{XSD}> .\n"
AWALAN_SPARQL = (
    f"PREFIX padi: <{NS}>\n"
    "PREFIX rdfs: <http://www.w3.org/2000/01/rdf-schema#>\n"
    "PREFIX dcterms: <http://purl.org/dc/terms/>\n"
)
# Properti yang nilainya tunggal: nilai baru menggantikan nilai lama.
NILAI_TUNGGAL = {
    PADI.padaFase, PADI.hasilUjiLendir, PADI.hasilUjiSerologi, PADI.suhuUdara, PADI.kelembapanRelatif,
    PADI.lamaDaunBasahJam, PADI.pemupukanN, PADI.statusKaliumTanah, PADI.menanamVarietas,
}
TIPE_GAMBAR = {".png": "image/png", ".jpg": "image/jpeg", ".jpeg": "image/jpeg", ".webp": "image/webp", ".gif": "image/gif"}


URL_OPENROUTER = "https://openrouter.ai/api/v1/chat/completions"
MODEL_OPENROUTER = "anthropic/claude-sonnet-5.5"  # bisa diganti lewat OPENROUTER_MODEL di .env
BATAS_PUTARAN_LLM = 12
BATAS_CALON = 3  # gejala belum pasti yang boleh diajukan parser per giliran
BATAS_RIWAYAT = 24  # pesan percakapan terakhir yang dikirim ke parser
BATAS_TEKS_RIWAYAT = 600
BATAS_FOTO_LAMA = 2  # foto giliran sebelumnya yang dikirim ulang ke parser
JAWAB_SINGKAT = re.compile(
    r"^\s*(ya|iya|iyah|betul|benar|ada|terlihat|tidak|tdk|nggak|enggak|ngga|gak|ga|bukan|tak)"
    r"(\s+(ada|terlihat|kelihatan))?[\s.!]*$", re.IGNORECASE)


def penyedia_llm():
    """Penyedia LLM yang kuncinya tersedia: "openrouter", "anthropic", atau None."""
    muat_env()
    if os.environ.get("OPENROUTER_API_KEY"):
        return "openrouter"
    if os.environ.get("ANTHROPIC_API_KEY") or os.environ.get("ANTHROPIC_AUTH_TOKEN"):
        return "anthropic"
    return None


def llm_tersedia():
    return penyedia_llm() is not None


def model_llm():
    """Nama model yang dipakai parser LLM, atau None bila tidak ada kunci."""
    penyedia = penyedia_llm()
    if penyedia == "openrouter":
        return os.environ.get("OPENROUTER_MODEL") or MODEL_OPENROUTER
    return MODEL if penyedia == "anthropic" else None


def _nama(simpul):
    teks = str(simpul)
    if teks.startswith(NS):
        return "padi:" + teks[len(NS):]
    if teks.startswith(str(KASUS)):
        return "kasus:" + teks[len(str(KASUS)):]
    return teks


def _iri(nama):
    nama = nama.strip().strip("<>")
    if nama.startswith("padi:"):
        return PADI[nama[5:]]
    if nama.startswith("kasus:"):
        return KASUS[nama[6:]]
    if nama.startswith("http"):
        return URIRef(nama)
    return PADI[nama]


# ============================================================== saluran agen DB


class SaluranAgenDB:
    """Semua pertanyaan ke agen basis data lewat sini, dan semuanya dicatat.

    Catatannya adalah bukti komunikasi yang ditampilkan antarmuka.
    """

    def __init__(self, db):
        self.db = db
        self.catatan = []

    def _catat(self, dari, aksi, permintaan, fungsi):
        mulai = time.perf_counter()
        jawaban = fungsi()
        self.catatan.append(
            {
                "urutan": len(self.catatan) + 1,
                "dari": dari,
                "ke": "agen_db",
                "aksi": aksi,
                "permintaan": permintaan,
                "jawaban": jawaban,
                "durasi_ms": round((time.perf_counter() - mulai) * 1000, 1),
            }
        )
        return jawaban

    def tanya_istilah(self, istilah, dari="parser"):
        """Untuk tiap istilah: ada atau tidak, jenisnya, dan saran bila tidak ada."""

        def jalankan():
            hasil = []
            for nama in istilah:
                jenis = self.db.jenis(nama)
                butir = {"istilah": _nama(_iri(nama)), "ada": jenis is not None, "jenis": jenis}
                if jenis is None:
                    butir["saran"] = [s["istilah"] for s in self.db.cari(nama.split(":")[-1], batas=3)]
                else:
                    rincian = self.db.rincian(nama)
                    for kunci in ("label", "keterangan", "subjek", "nilai", "asal_fakta", "kelas"):
                        if kunci in rincian:
                            butir[kunci] = rincian[kunci]
                hasil.append(butir)
            return hasil

        return self._catat(dari, "tanya_istilah", {"istilah": list(istilah)}, jalankan)

    def cari(self, frasa, dari="parser"):
        return self._catat(dari, "cari_istilah", {"frasa": frasa}, lambda: self.db.cari(frasa, batas=5))

    def skema_masukan(self, dari="parser"):
        """Kelas dan properti yang boleh dipakai di ABox kasus, tanpa daftar individunya."""

        def jalankan():
            katalog = self.db.katalog()
            return {
                "prefix": katalog["prefix"],
                "kelas_kasus": katalog["kelas_kasus"],
                "properti_masukan": [
                    {k: v for k, v in p.items() if k != "pilihan"} for p in katalog["properti_masukan"]
                ],
            }

        return self._catat(dari, "skema_masukan", {}, jalankan)

    def individu(self, kelas, dari="parser"):
        return self._catat(dari, "daftar_individu", {"kelas": kelas}, lambda: self.db.individu(kelas))

    def periksa_abox(self, turtle, dari="parser"):
        return self._catat(dari, "periksa_abox", {"turtle": turtle}, lambda: self.db.periksa_abox(turtle))


# ====================================================================== memori


class Memori:
    """Yang diingat sepanjang satu sesi."""

    def __init__(self):
        self.fakta = Graph()
        self.fakta.bind("padi", PADI)
        self.fakta.bind("kasus", KASUS)
        self.fakta.add((OBS, RDF.type, PADI.Pengamatan))
        self.asal_fakta = {}  # triple -> nomor giliran saat dicatat
        self.ditolak = {}  # istilah gejala yang dinyatakan tidak ada -> nomor giliran
        self.ditanya = []  # butir yang sudah ditanyakan, supaya tidak diulang
        self.pertanyaan_terakhir = None
        self.calon = []  # gejala yang menurut parser mungkin ada; dipastikan ke pengguna satu per satu
        self.pembuka = False  # pertanyaan pembuka hanya diajukan sekali
        self.gambar = []  # foto giliran sebelumnya (dengan isinya), dikirim ulang ke parser sebagai ingatan
        self.percakapan = []
        self.kueri = []
        self.kesimpulan = {}

    def turtle(self):
        return self.fakta.serialize(format="turtle")

    def catat_fakta(self, s, p, o, giliran):
        if p in NILAI_TUNGGAL:
            for lama in list(self.fakta.objects(s, p)):
                if lama != o:
                    self.fakta.remove((s, p, lama))
                    self.asal_fakta.pop((s, p, lama), None)
        if (s, p, o) not in self.fakta:
            self.fakta.add((s, p, o))
            self.asal_fakta[(s, p, o)] = giliran
            return True
        return False

    def tolak_gejala(self, istilah, giliran):
        iri = _iri(istilah)
        self.fakta.remove((OBS, PADI.mencatatGejala, iri))
        self.asal_fakta.pop((OBS, PADI.mencatatGejala, iri), None)
        self.ditolak[_nama(iri)] = giliran

    def gabung_turtle(self, turtle, giliran):
        """Masukkan ABox yang sudah lolos pemeriksaan. Kembalikan fakta yang benar-benar baru."""
        baru = []
        graf = Graph()
        graf.parse(data=turtle, format="turtle")
        for s, p, o in sorted(graf):
            if p == PADI.mencatatGejala:
                self.ditolak.pop(_nama(o), None)
            if self.catat_fakta(s, p, o, giliran):
                baru.append(self._baris_fakta((s, p, o), giliran))
        return baru

    @staticmethod
    def _baris_fakta(triple, giliran):
        s, p, o = triple
        return {
            "subjek": _nama(s),
            "properti": "a" if p == RDF.type else _nama(p),
            "nilai": _nama(o) if isinstance(o, URIRef) else str(o),
            "giliran": giliran,
        }

    def cuplikan(self):
        """Isi memori dalam bentuk yang bisa dikirim ke antarmuka."""
        return {
            "fakta": [
                self._baris_fakta(t, self.asal_fakta.get(t, 0))
                for t in sorted(self.fakta, key=lambda t: (self.asal_fakta.get(t, 0), str(t[0]), str(t[1]), str(t[2])))
            ],
            "turtle": self.turtle(),
            "gejala_tidak_ada": [{"istilah": k, "giliran": v} for k, v in self.ditolak.items()],
            "sudah_ditanyakan": list(self.ditanya),
            "calon_gejala": list(self.calon),
            "foto_diingat": [{"giliran": g["giliran"], "nama": g.get("nama")} for g in self.gambar],
            "pertanyaan_terakhir": self.pertanyaan_terakhir,
            "percakapan": list(self.percakapan),
            "kueri": list(self.kueri),
            "kesimpulan": self.kesimpulan,
        }


# ====================================================================== parser


class ParserKataKunci:
    """Cadangan tanpa LLM: cocokkan kata di teks dengan label dan sinonim di basis data."""

    nama = "kata kunci"
    YA = re.compile(r"^\s*(ya|iya|iyah|betul|benar|ada|terlihat|sudah)\b", re.IGNORECASE)
    TIDAK = re.compile(r"^\s*(tidak|tdk|nggak|enggak|ngga|gak|ga|bukan|belum|tak)\b", re.IGNORECASE)
    NEGASI = re.compile(r"\b(tidak|tdk|tanpa|bukan|nggak|enggak|gak|tak|belum)\b[^.,;]{0,30}$", re.IGNORECASE)

    def __init__(self, saluran):
        self.saluran = saluran

    @staticmethod
    def _varian(kata):
        """Bentuk dasar yang mungkin dari satu kata berimbuhan.

        Awalan me- meluluhkan huruf pertama kata dasar (kuning -> menguning,
        tulis -> menulis), jadi pencocokan potongan kata saja tidak cukup.
        """
        varian = {kata}
        for akhiran in ("nya", "kan"):
            if kata.endswith(akhiran) and len(kata) > len(akhiran) + 3:
                varian.add(kata[: -len(akhiran)])
        for awalan, luluh in (("meny", "s"), ("meng", "k"), ("mem", "p"), ("men", "t"), ("me", ""),
                              ("ber", ""), ("ter", ""), ("di", ""), ("ke", "")):
            for bentuk in list(varian):
                if bentuk.startswith(awalan) and len(bentuk) > len(awalan) + 2:
                    sisa = bentuk[len(awalan):]
                    varian.add(sisa)
                    if luluh:
                        varian.add(luluh + sisa)
        return varian

    @staticmethod
    def _skor(frasa, teks, kata_teks):
        kata = _kata(frasa)
        if not kata:
            return 0.0, 0
        if frasa.lower() in teks:
            return 1.0, len(kata)
        kena = sum(1 for k in kata if any(k in t or (len(t) >= 4 and t in k) for t in kata_teks))
        return kena / len(kata), kena

    def _cocok(self, butir, teks, kata_teks):
        """Skor terbaik antara label dan tiap sinonim."""
        terbaik = (0.0, 0, "")
        for frasa in [butir["label"]] + butir.get("sinonim", []):
            skor, kena = self._skor(frasa, teks, kata_teks)
            cukup = skor == 1.0 if len(_kata(frasa)) <= 2 else (skor >= 0.75 and kena >= 2)
            if cukup and (skor, kena) > terbaik[:2]:
                terbaik = (skor, kena, frasa)
        return terbaik

    def urai(self, teks, gambar, memori):
        hasil = {"gejala_ada": [], "gejala_tidak_ada": [], "atribut": {}, "catatan": [], "usulan": []}
        if gambar:
            hasil["catatan"].append("Gambar tidak dibaca: mode kata kunci hanya memproses teks. Pembacaan gambar butuh LLM.")
        teks_kecil = (teks or "").lower()
        if not teks_kecil.strip():
            return hasil
        kata_teks = set()
        for kata in re.findall(r"[a-z0-9]+", teks_kecil):
            if len(kata) > 2:
                kata_teks |= self._varian(kata)
        terakhir = memori.pertanyaan_terakhir or {}

        # Gejala yang disebut di teks.
        for butir in self.saluran.individu("padi:Gejala") or []:
            skor, _, frasa = self._cocok(butir, teks_kecil, kata_teks)
            if not skor:
                continue
            hasil["usulan"].append({"istilah": butir["istilah"], "dari_frasa": frasa, "skor": round(skor, 2)})
            kunci = next(iter(sorted(_kata(frasa), key=len, reverse=True)), "")
            posisi = teks_kecil.find(kunci[:5]) if kunci else -1
            dinegasikan = posisi > 0 and self.NEGASI.search(teks_kecil[:posisi])
            daftar = hasil["gejala_tidak_ada"] if dinegasikan else hasil["gejala_ada"]
            if butir["istilah"] not in hasil["gejala_ada"] + hasil["gejala_tidak_ada"]:
                daftar.append(butir["istilah"])

        # Jawaban ya/tidak atas pertanyaan giliran sebelumnya. Hanya berlaku bila teks tidak
        # menyebut gejala lain: "tidak ada tulang daun bengkak" menjawab soal tulang daun,
        # bukan soal gejala yang baru saja ditanyakan.
        if terakhir.get("jenis") == "gejala" and not (hasil["gejala_ada"] or hasil["gejala_tidak_ada"]):
            if self.YA.search(teks_kecil):
                hasil["gejala_ada"].append(terakhir["istilah"])
            elif self.TIDAK.search(teks_kecil):
                hasil["gejala_tidak_ada"].append(terakhir["istilah"])

        # Fase: hanya bila disebut sebagai fase, atau sedang menjawab pertanyaan fase.
        petunjuk = re.search(r"(fase|stadia|stadium|tahap|masa)\s+([a-z ]{3,30})", teks_kecil)
        cakupan = teks_kecil if terakhir.get("jenis") == "fase" else (petunjuk.group(2) if petunjuk else "")
        if cakupan:
            fase = sorted(self.saluran.individu("padi:FasePertumbuhan") or [], key=lambda f: -len(f["label"]))
            for butir in fase:
                if any(f.lower() in cakupan for f in [butir["label"]] + butir.get("sinonim", [])):
                    hasil["atribut"]["padi:padaFase"] = butir["istilah"]
                    break

        # Uji lendir.
        soal_lendir = "lendir" in teks_kecil or terakhir.get("jenis") == "uji_lendir"
        if soal_lendir and "keruh" in teks_kecil:
            hasil["atribut"]["padi:hasilUjiLendir"] = "padi:Keruh"
        elif soal_lendir and "jernih" in teks_kecil:
            hasil["atribut"]["padi:hasilUjiLendir"] = "padi:Jernih"

        # Angka dan pemupukan.
        suhu = re.search(r"suhu\D{0,15}(\d{2}(?:[.,]\d)?)|(\d{2}(?:[.,]\d)?)\s*(?:°|derajat)", teks_kecil)
        if suhu:
            hasil["atribut"]["padi:suhuUdara"] = float((suhu.group(1) or suhu.group(2)).replace(",", "."))
        lembap = re.search(r"kelembapan\D{0,15}(\d{2,3}(?:[.,]\d)?)|lembap\D{0,15}(\d{2,3})\s*%", teks_kecil)
        if lembap:
            hasil["atribut"]["padi:kelembapanRelatif"] = float((lembap.group(1) or lembap.group(2)).replace(",", "."))
        if re.search(r"(pupuk|urea|nitrogen)[^.]{0,40}(tinggi|banyak|berlebih)", teks_kecil):
            hasil["atribut"]["padi:pemupukanN"] = "padi:Tinggi"

        # Setiap istilah yang akan dipakai ditanyakan dulu ke agen DB.
        dipakai = hasil["gejala_ada"] + hasil["gejala_tidak_ada"] + list(hasil["atribut"])
        dipakai += [v for v in hasil["atribut"].values() if isinstance(v, str)]
        if dipakai:
            self.saluran.tanya_istilah(sorted(set(dipakai)))
        return hasil


PROMPT_PARSER = """\
Kamu parser untuk sistem pakar penyakit daun padi. Tugasmu mengubah keterangan pengguna \
(teks, foto daun, atau keduanya) menjadi fakta pengamatan dalam bentuk ABox Turtle.

Kamu tidak mendiagnosis dan tidak bertanya ke pengguna. Kamu hanya mencatat apa yang terlihat \
atau dikatakan. Diagnosis, anjuran, dan pertanyaan lanjutan dikerjakan sistem setelah kamu selesai.

Kamu tidak hafal kosakata basis data, dan tidak boleh menebaknya. Agen basis data yang tahu. \
Urutan kerjamu:
1. Panggil skema_masukan untuk melihat kelas dan properti yang boleh dipakai.
2. Untuk tiap hal yang kamu amati, pastikan istilahnya ke agen basis data: cari_istilah untuk \
mencari dengan kata sehari-hari, tanya_istilah untuk memastikan istilah yang kamu usulkan \
memang ada. Kalau jawabannya tidak ada, pakai sarannya atau cari lagi.
3. Susun ABox hanya dari istilah yang dipastikan ada, lalu panggil serahkan_hasil. Bila \
ditolak, perbaiki sesuai laporannya dan serahkan lagi.

Memakai ingatan sesi:
- "percakapan" di bawah memuat semua pesan sebelumnya, dan foto dari giliran sebelumnya ikut \
dikirim lagi. Baca masukan giliran ini bersama semua itu.
- Gabungkan keterangan yang saling melengkapi antargiliran. Contoh: giliran lalu pengguna \
menyebut daunnya kuning jingga, giliran ini ia menyebut mulainya dari ujung daun. Itu satu \
gejala yang lengkap dan dicatat sekarang.
- Kata seperti "itu", "tadi", atau "foto tadi" merujuk ke percakapan dan foto sebelumnya.
- Bila pesan ini menjawab pertanyaan_terakhir_ke_pengguna dengan ya, catat istilah pada \
pertanyaan itu. Bila menjawab tidak, masukkan istilahnya ke gejala_tidak_ada.
- Jangan menulis ulang fakta yang sudah ada di fakta_tersimpan.

Cara mencatat:
- Awali Turtle persis dengan dua baris ini (http, bukan https):
  @prefix padi: <http://example.org/padi#> .
  @prefix kasus: <http://example.org/kasus#> .
- Pengamatan sesi ini selalu kasus:obs. Rumpun sampel kasus:obs-s1, kasus:obs-s2, dan \
seterusnya; lesi yang diukur kasus:obs-l1, dan seterusnya.
- Pengguna orang awam. Cocokkan ceritanya, atau yang terlihat di foto, dengan istilah yang \
paling dekat maknanya. Bila ciri utamanya cocok, catat. Jangan menuntut ketelitian yang tidak \
diminta istilah itu.
- Bila sebuah gejala mungkin ada tetapi belum pasti (terlihat samar di foto, atau ceritanya \
cocok dengan lebih dari satu istilah), jangan dicatat di ABox. Masukkan istilahnya ke \
perlu_dipastikan, paling banyak tiga, yang paling mungkin lebih dulu. Sistem akan \
menanyakannya ke pengguna satu per satu.
- Gejala yang dinyatakan pengguna tidak ada masuk ke gejala_tidak_ada, bukan ke ABox.
- Angka, fase, varietas, dan hasil uji dicatat hanya bila pengguna menyebutnya, dan hanya \
bila maknanya sama dengan keterangan propertinya. Angka yang maknanya lain dilewati dan \
disebut di catatan. Jangan memintanya.
- Bila tidak ada fakta baru, serahkan ABox yang hanya berisi deklarasi prefix.
- catatan paling banyak dua kalimat: apa yang belum bisa dicatat dan mengapa. Catatan hanya \
masuk jejak bukti, tidak ditampilkan ke pengguna, dan tidak boleh berisi pertanyaan.

Keadaan sesi saat ini:
{keadaan}
"""


def _terima_abox(saluran, wadah, turtle, gejala_tidak_ada, catatan, perlu_dipastikan=None):
    """Periksa serahan parser LLM. Hanya yang lolos pemeriksaan yang masuk ke wadah."""
    gejala_tidak_ada = list(gejala_tidak_ada or [])
    perlu_dipastikan = list(perlu_dipastikan or [])[:BATAS_CALON]
    laporan = saluran.periksa_abox(turtle)
    tak_dikenal = [g for g in gejala_tidak_ada if saluran.db.jenis(g) != "individu"]
    calon_tak_dikenal = [g for g in perlu_dipastikan if saluran.db.jenis(g) != "individu"]
    asing = _subjek_asing(turtle) if laporan["valid"] else []
    if laporan["valid"] and not tak_dikenal and not calon_tak_dikenal and not asing:
        wadah.update(turtle=turtle, gejala_tidak_ada=gejala_tidak_ada, catatan=catatan or "",
                     perlu_dipastikan=perlu_dipastikan)
        return {"diterima": True}
    hasil = {"diterima": False, "laporan": laporan, "gejala_tidak_ada_tak_dikenal": tak_dikenal,
             "perlu_dipastikan_tak_dikenal": calon_tak_dikenal}
    if asing:
        hasil["subjek_di_luar_kasus"] = asing
        hasil["petunjuk"] = (f"Semua subjek harus memakai prefix kasus: <{KASUS}> (http, bukan https), "
                             "misalnya kasus:obs. Perbaiki deklarasi prefix lalu serahkan lagi.")
    return hasil


def _subjek_asing(turtle):
    """Subjek di luar ruang nama kasus:. Fakta seperti itu tidak akan terlihat oleh rule."""
    graf = Graph()
    try:
        graf.parse(data=turtle, format="turtle")
    except Exception:  # noqa: BLE001 - Turtle yang tidak terbaca sudah dilaporkan pemeriksa ABox
        return []
    return sorted({str(s) for s in graf.subjects() if not str(s).startswith(str(KASUS))})


def _riwayat(memori):
    """Pesan sebelum giliran ini. Pesan terakhir adalah masukan giliran ini dan dikirim tersendiri."""
    pesan = memori.percakapan
    if pesan and pesan[-1]["peran"] == "pengguna":
        pesan = pesan[:-1]
    return pesan[-BATAS_RIWAYAT:]


def _foto_lama(memori):
    return memori.gambar[-BATAS_FOTO_LAMA:]


def _keadaan_sesi(memori):
    percakapan = []
    for p in _riwayat(memori):
        butir = {"giliran": p["giliran"], "peran": p["peran"],
                 "teks": (p["teks"] or ("(hanya foto)" if p.get("gambar") else ""))[:BATAS_TEKS_RIWAYAT]}
        if p.get("gambar"):
            butir["foto"] = p["gambar"]
        percakapan.append(butir)
    return json.dumps(
        {
            "fakta_tersimpan": [f for f in memori.cuplikan()["fakta"] if f["properti"] != "a"],
            "gejala_tidak_ada": list(memori.ditolak),
            "pertanyaan_terakhir_ke_pengguna": memori.pertanyaan_terakhir,
            "percakapan": percakapan,
        },
        ensure_ascii=False, indent=1,
    )


class ParserJawabanLangsung(ParserKataKunci):
    """Ya atau tidak atas pertanyaan sistem dicatat langsung; tidak ada yang perlu ditafsirkan model bahasa."""

    nama = "jawaban langsung"

    def urai(self, teks, gambar, memori):
        hasil = super().urai(teks, gambar, memori)
        hasil["catatan"].append("Jawaban ya atau tidak atas pertanyaan sistem dicatat langsung, tanpa model bahasa.")
        return hasil


class ParserLLM:
    """Parser memakai Claude: membaca teks dan gambar, bertanya ke agen DB lewat alat."""

    nama = "LLM"
    penyedia = "anthropic"

    def __init__(self, saluran, klien=None, model=MODEL):
        self.saluran = saluran
        self._klien = klien
        self.model = model

    def _dapatkan_klien(self):
        if self._klien is None:
            import anthropic

            muat_env()
            self._klien = anthropic.Anthropic()
        return self._klien

    def _alat(self, wadah):
        from anthropic import beta_tool

        saluran = self.saluran

        def teks(objek):
            return json.dumps(objek, ensure_ascii=False)

        @beta_tool(description=(
            "Tanya agen basis data: kelas dan properti apa yang boleh dipakai di ABox kasus, beserta subjek "
            "dan jenis nilainya. Panggil ini sekali di awal sebelum menyusun fakta."
        ))
        def skema_masukan() -> str:
            """Skema ABox kasus."""
            return teks(saluran.skema_masukan())

        @beta_tool(description=(
            "Tanya agen basis data apakah istilah-istilah ini ada. Untuk tiap istilah dijawab ada atau tidak, "
            "jenisnya, keterangannya, dan saran bila tidak ada. Panggil ini untuk setiap istilah sebelum "
            "memakainya di ABox."
        ))
        def tanya_istilah(istilah: list[str]) -> str:
            """Pastikan istilah ada.

            Args:
                istilah: Daftar istilah usulan, misalnya ["padi:mencatatGejala", "padi:BercakBelahKetupat"].
            """
            return teks(saluran.tanya_istilah(istilah))

        @beta_tool(description=(
            "Minta agen basis data mencari istilah yang ada berdasarkan kata sehari-hari, misalnya "
            "'bercak belah ketupat' atau 'daun menguning dari ujung'. Panggil ini saat belum tahu nama "
            "istilahnya, atau saat tanya_istilah menjawab tidak ada."
        ))
        def cari_istilah(frasa: str) -> str:
            """Cari istilah terdekat.

            Args:
                frasa: Kata atau frasa yang menggambarkan hal yang diamati.
            """
            return teks(saluran.cari(frasa))

        @beta_tool(description=(
            "Serahkan ABox hasil akhir ke agen basis data untuk diperiksa. Diterima hanya bila lolos "
            "pemeriksaan; bila ditolak, laporannya menjelaskan apa yang salah. Panggil ini sebagai langkah "
            "terakhir, dan ulangi sampai diterima."
        ))
        def serahkan_hasil(turtle: str, gejala_tidak_ada: list[str], catatan: str,
                           perlu_dipastikan: list[str] | None = None) -> str:
            """Serahkan hasil.

            Args:
                turtle: ABox dalam Turtle, lengkap dengan deklarasi prefix padi: dan kasus:.
                gejala_tidak_ada: Istilah gejala yang dinyatakan tidak ada. Boleh kosong.
                catatan: Paling banyak dua kalimat untuk jejak bukti; bukan pertanyaan. Boleh kosong.
                perlu_dipastikan: Istilah gejala yang mungkin ada tetapi belum pasti, paling banyak tiga.
                    Sistem menanyakannya ke pengguna. Boleh kosong.
            """
            return teks(_terima_abox(saluran, wadah, turtle, gejala_tidak_ada, catatan, perlu_dipastikan))

        return [skema_masukan, tanya_istilah, cari_istilah, serahkan_hasil]

    def urai(self, teks, gambar, memori):
        import anthropic

        hasil = {"gejala_ada": [], "gejala_tidak_ada": [], "atribut": {}, "catatan": [], "usulan": [], "turtle": None}
        keadaan = _keadaan_sesi(memori)
        isi = []
        lama = _foto_lama(memori)
        for butir in lama:
            isi.append({"type": "text", "text": f"Foto dari giliran {butir['giliran']}, dikirim ulang sebagai ingatan:"})
            isi.append({"type": "image", "source": {
                "type": "base64", "media_type": butir["tipe"],
                "data": base64.standard_b64encode(butir["data"]).decode("ascii"),
            }})
        if lama and gambar:
            isi.append({"type": "text", "text": "Foto giliran ini:"})
        for butir in gambar or []:
            isi.append({"type": "image", "source": {
                "type": "base64", "media_type": butir["tipe"],
                "data": base64.standard_b64encode(butir["data"]).decode("ascii"),
            }})
        isi.append({"type": "text", "text": teks.strip() if teks and teks.strip() else "(Pengguna hanya mengirim gambar.)"})

        wadah = {}
        try:
            runner = self._dapatkan_klien().beta.messages.tool_runner(
                model=self.model,
                max_tokens=16000,
                system=PROMPT_PARSER.format(keadaan=keadaan),
                thinking={"type": "adaptive"},
                output_config={"effort": "medium"},
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                tools=self._alat(wadah),
                messages=[{"role": "user", "content": isi}],
                max_iterations=14,
            )
            akhir = runner.until_done()
        except anthropic.AuthenticationError as galat:
            raise GalatAgen("Kredensial Anthropic ditolak. Periksa ANTHROPIC_API_KEY di .env.") from galat
        except anthropic.RateLimitError as galat:
            raise GalatAgen("Batas laju API tercapai. Coba lagi sebentar lagi.") from galat
        except anthropic.APIStatusError as galat:
            raise GalatAgen(f"API mengembalikan galat {galat.status_code}: {galat.message}") from galat
        except anthropic.APIConnectionError as galat:
            raise GalatAgen("Tidak bisa menghubungi API Anthropic. Periksa koneksi internet.") from galat

        if akhir.stop_reason == "refusal":
            raise GalatAgen("Model menolak masukan ini.")
        narasi = "\n".join(b.text for b in akhir.content if b.type == "text").strip()
        if not wadah:
            hasil["catatan"].append("Parser tidak menyerahkan ABox yang lolos pemeriksaan pada giliran ini.")
            if narasi:
                hasil["catatan"].append(narasi)
            return hasil
        hasil["turtle"] = wadah["turtle"]
        hasil["gejala_tidak_ada"] = [_nama(_iri(g)) for g in wadah["gejala_tidak_ada"]]
        hasil["perlu_dipastikan"] = [_nama(_iri(g)) for g in wadah.get("perlu_dipastikan", [])]
        if wadah.get("catatan"):
            hasil["catatan"].append(wadah["catatan"])
        return hasil


ALAT_OPENROUTER = [
    {"type": "function", "function": {
        "name": "skema_masukan",
        "description": ("Tanya agen basis data: kelas dan properti apa yang boleh dipakai di ABox kasus, beserta "
                        "subjek dan jenis nilainya. Panggil ini sekali di awal sebelum menyusun fakta."),
        "parameters": {"type": "object", "properties": {}},
    }},
    {"type": "function", "function": {
        "name": "tanya_istilah",
        "description": ("Tanya agen basis data apakah istilah-istilah ini ada. Untuk tiap istilah dijawab ada atau "
                        "tidak, jenisnya, keterangannya, dan saran bila tidak ada. Panggil ini untuk setiap istilah "
                        "sebelum memakainya di ABox."),
        "parameters": {"type": "object", "required": ["istilah"], "properties": {"istilah": {
            "type": "array", "items": {"type": "string"},
            "description": 'Daftar istilah usulan, misalnya ["padi:mencatatGejala", "padi:BercakBelahKetupat"].',
        }}},
    }},
    {"type": "function", "function": {
        "name": "cari_istilah",
        "description": ("Minta agen basis data mencari istilah yang ada berdasarkan kata sehari-hari, misalnya "
                        "'bercak belah ketupat' atau 'daun menguning dari ujung'. Panggil ini saat belum tahu nama "
                        "istilahnya, atau saat tanya_istilah menjawab tidak ada."),
        "parameters": {"type": "object", "required": ["frasa"], "properties": {"frasa": {
            "type": "string", "description": "Kata atau frasa yang menggambarkan hal yang diamati.",
        }}},
    }},
    {"type": "function", "function": {
        "name": "serahkan_hasil",
        "description": ("Serahkan ABox hasil akhir ke agen basis data untuk diperiksa. Diterima hanya bila lolos "
                        "pemeriksaan; bila ditolak, laporannya menjelaskan apa yang salah. Panggil ini sebagai "
                        "langkah terakhir, dan ulangi sampai diterima."),
        "parameters": {"type": "object", "required": ["turtle", "gejala_tidak_ada", "catatan"], "properties": {
            "turtle": {"type": "string",
                       "description": "ABox dalam Turtle, lengkap dengan deklarasi prefix padi: dan kasus:."},
            "gejala_tidak_ada": {"type": "array", "items": {"type": "string"},
                                 "description": "Istilah gejala yang dinyatakan tidak ada. Boleh kosong."},
            "perlu_dipastikan": {"type": "array", "items": {"type": "string"},
                                 "description": ("Istilah gejala yang mungkin ada tetapi belum pasti, paling banyak "
                                                 "tiga, yang paling mungkin lebih dulu. Sistem menanyakannya ke "
                                                 "pengguna. Boleh kosong.")},
            "catatan": {"type": "string",
                        "description": "Paling banyak dua kalimat untuk jejak bukti; bukan pertanyaan. Boleh kosong."},
        }},
    }},
]


class ParserOpenRouter:
    """Parser memakai model lewat OpenRouter (API serupa OpenAI), dengan alat yang sama seperti ParserLLM.

    Model hanya menyusun fakta pengamatan. Setiap istilah dipastikan ke agen DB lewat alat, dan ABox
    baru dipakai setelah lolos pemeriksaan deterministik.
    """

    nama = "LLM"
    penyedia = "openrouter"

    def __init__(self, saluran, model=None, kirim=None):
        self.saluran = saluran
        self.model = model or model_llm() or MODEL_OPENROUTER
        self._kirim = kirim or self._kirim_http
        self.pemakaian = {"permintaan": 0, "token_masuk": 0, "token_keluar": 0}

    def _kirim_http(self, muatan):
        import httpx

        muat_env()
        kunci = os.environ.get("OPENROUTER_API_KEY", "")
        try:
            jawab = httpx.post(URL_OPENROUTER, json=muatan, timeout=120,
                               headers={"Authorization": f"Bearer {kunci}"})
        except httpx.HTTPError as galat:
            raise GalatAgen("Tidak bisa menghubungi OpenRouter. Periksa koneksi internet.") from galat
        try:
            isi = jawab.json()
        except ValueError:
            isi = {}
        if jawab.status_code == 401:
            raise GalatAgen("Kunci OpenRouter ditolak. Periksa OPENROUTER_API_KEY di .env.")
        if jawab.status_code == 402:
            raise GalatAgen("Saldo OpenRouter tidak cukup untuk permintaan ini.")
        if jawab.status_code == 429:
            raise GalatAgen("Batas laju OpenRouter tercapai. Coba lagi sebentar lagi.")
        galat = isi.get("error") if isinstance(isi, dict) else None
        if jawab.status_code >= 400 or galat:
            pesan = galat.get("message") if isinstance(galat, dict) else None
            raise GalatAgen(f"OpenRouter mengembalikan galat {jawab.status_code}: {pesan or 'tanpa keterangan'}")
        return isi

    def _jalankan(self, nama, argumen, wadah):
        saluran = self.saluran
        try:
            if nama == "skema_masukan":
                hasil = saluran.skema_masukan()
            elif nama == "tanya_istilah":
                hasil = saluran.tanya_istilah([str(i) for i in argumen["istilah"]])
            elif nama == "cari_istilah":
                hasil = saluran.cari(str(argumen["frasa"]))
            elif nama == "serahkan_hasil":
                hasil = _terima_abox(saluran, wadah, str(argumen["turtle"]), argumen.get("gejala_tidak_ada"),
                                     argumen.get("catatan"), argumen.get("perlu_dipastikan"))
            else:
                hasil = {"galat": f"Alat {nama} tidak ada."}
        except (KeyError, TypeError) as galat:
            hasil = {"galat": f"Argumen alat {nama} tidak lengkap atau salah bentuk: {galat}"}
        return json.dumps(hasil, ensure_ascii=False)

    def urai(self, teks, gambar, memori):
        hasil = {"gejala_ada": [], "gejala_tidak_ada": [], "atribut": {}, "catatan": [], "usulan": [], "turtle": None}
        isi = []
        lama = _foto_lama(memori)
        for butir in lama:
            data = base64.standard_b64encode(butir["data"]).decode("ascii")
            isi.append({"type": "text", "text": f"Foto dari giliran {butir['giliran']}, dikirim ulang sebagai ingatan:"})
            isi.append({"type": "image_url", "image_url": {"url": f"data:{butir['tipe']};base64,{data}"}})
        if lama and gambar:
            isi.append({"type": "text", "text": "Foto giliran ini:"})
        for butir in gambar or []:
            data = base64.standard_b64encode(butir["data"]).decode("ascii")
            isi.append({"type": "image_url", "image_url": {"url": f"data:{butir['tipe']};base64,{data}"}})
        isi.append({"type": "text", "text": teks.strip() if teks and teks.strip() else "(Pengguna hanya mengirim gambar.)"})
        pesan = [
            {"role": "system", "content": PROMPT_PARSER.format(keadaan=_keadaan_sesi(memori))},
            {"role": "user", "content": isi},
        ]

        wadah, narasi = {}, ""
        for _ in range(BATAS_PUTARAN_LLM):
            jawab = self._kirim({"model": self.model, "messages": pesan, "tools": ALAT_OPENROUTER,
                                 "tool_choice": "auto", "max_tokens": 4000})
            pakai = jawab.get("usage") or {}
            self.pemakaian["permintaan"] += 1
            self.pemakaian["token_masuk"] += pakai.get("prompt_tokens") or 0
            self.pemakaian["token_keluar"] += pakai.get("completion_tokens") or 0
            pilihan = (jawab.get("choices") or [{}])[0]
            balasan = pilihan.get("message") or {}
            panggilan = balasan.get("tool_calls") or []
            narasi = (balasan.get("content") or "").strip() if isinstance(balasan.get("content"), str) else ""
            if not panggilan:
                break
            pesan.append({"role": "assistant", "content": balasan.get("content") or "", "tool_calls": panggilan})
            for butir in panggilan:
                fungsi = butir.get("function") or {}
                try:
                    argumen = json.loads(fungsi.get("arguments") or "{}")
                except ValueError:
                    argumen = None
                keluaran = (self._jalankan(fungsi.get("name", ""), argumen, wadah) if isinstance(argumen, dict)
                            else json.dumps({"galat": "Argumen bukan JSON yang sah."}))
                pesan.append({"role": "tool", "tool_call_id": butir.get("id"), "content": keluaran})
            if wadah:  # ABox sudah diterima agen DB; tidak perlu putaran lagi
                break

        hasil["pemakaian"] = dict(self.pemakaian)
        if not wadah:
            hasil["catatan"].append("Parser tidak menyerahkan ABox yang lolos pemeriksaan pada giliran ini.")
            if narasi:
                hasil["catatan"].append(narasi)
            return hasil
        hasil["turtle"] = wadah["turtle"]
        hasil["gejala_tidak_ada"] = [_nama(_iri(g)) for g in wadah["gejala_tidak_ada"]]
        hasil["perlu_dipastikan"] = [_nama(_iri(g)) for g in wadah.get("perlu_dipastikan", [])]
        if wadah.get("catatan"):
            hasil["catatan"].append(wadah["catatan"])
        return hasil


# ======================================================================= kueri

KUERI_ATURAN = """\
# Rule abstraksi (L1) dan dugaan (L2) yang syaratnya menyebut butir yang sudah diketahui
SELECT DISTINCT ?rule ?id ?strata ?nama ?penjelasan ?sumber ?status ?simpulan
WHERE {{
  VALUES ?butir {{ {butir} }}
  ?rule a padi:Rule ;
        padi:idRule ?id ;
        padi:strataRule ?strata ;
        rdfs:label ?nama ;
        rdfs:comment ?penjelasan ;
        dcterms:source ?sumber ;
        padi:statusSumber ?status ;
        padi:menyimpulkan ?simpulan .
  FILTER(?strata IN ("L1", "L2"))
  {{ ?rule padi:membutuhkanSemua ?butir }} UNION {{ ?rule padi:membutuhkanSalahSatu ?butir }}
}}
ORDER BY ?id
"""

KUERI_SYARAT = """\
# Semua syarat rule terkait: mana yang wajib, mana alternatif, mana yang membatalkan
SELECT ?id ?jenis ?butir ?label ?keterangan
WHERE {{
  VALUES ?rule {{ {rule} }}
  ?rule padi:idRule ?id .
  {{ ?rule padi:membutuhkanSemua ?butir . BIND("semua" AS ?jenis) }}
  UNION
  {{ ?rule padi:membutuhkanSalahSatu ?butir . BIND("salah_satu" AS ?jenis) }}
  UNION
  {{ ?rule padi:menolak ?butir . BIND("menolak" AS ?jenis) }}
  OPTIONAL {{ ?butir rdfs:label ?label }}
  OPTIONAL {{ ?butir rdfs:comment ?keterangan }}
}}
ORDER BY ?id ?jenis ?label
"""

KUERI_KANDIDAT = """\
# Penyakit yang menimbulkan gejala yang tercatat, diurutkan dari yang paling banyak cocok
SELECT ?penyakit ?label (COUNT(DISTINCT ?g) AS ?jumlah_cocok)
       (GROUP_CONCAT(DISTINCT ?lg; separator=" | ") AS ?gejala_cocok)
WHERE {{
  VALUES ?g {{ {gejala} }}
  ?penyakit padi:menimbulkanGejala ?g ;
            rdfs:label ?label .
  ?g rdfs:label ?lg .
}}
GROUP BY ?penyakit ?label
ORDER BY DESC(?jumlah_cocok) ?label
"""

KUERI_TINDAKAN = """\
# Keterangan dan sumber tiap tindakan yang dianjurkan rule
SELECT ?tindakan ?label ?keterangan ?sumber ?kimia
WHERE {{
  VALUES ?tindakan {{ {tindakan} }}
  ?tindakan rdfs:label ?label .
  OPTIONAL {{ ?tindakan rdfs:comment ?keterangan }}
  OPTIONAL {{ ?tindakan dcterms:source ?sumber }}
  BIND(EXISTS {{ ?tindakan a padi:TindakanKimia }} AS ?kimia)
}}
ORDER BY ?kimia ?label
"""


# ======================================================================== sesi


class Sesi:
    """Satu konsultasi: beberapa giliran, satu memori."""

    def __init__(self, db=None, id_sesi=None, pakai_llm=None, klien=None):
        self.id = id_sesi or datetime.now().strftime("%Y%m%d-%H%M%S-") + uuid.uuid4().hex[:4]
        self.dibuat = datetime.now().isoformat(timespec="seconds")
        self.db = db or BasisData()
        self.memori = Memori()
        self.giliran = []
        self.pakai_llm = llm_tersedia() if pakai_llm is None else pakai_llm
        self._klien = klien

    # ---------------------------------------------------------------- utilitas

    def _buat_parser(self, saluran):
        """Klien yang disuntikkan (tes) atau kredensial Anthropic memakai ParserLLM; OpenRouter didahulukan."""
        if not self.pakai_llm:
            return ParserKataKunci(saluran)
        if self._klien is None and penyedia_llm() == "openrouter":
            return ParserOpenRouter(saluran)
        return ParserLLM(saluran, klien=self._klien)

    def _model(self):
        if not self.pakai_llm:
            return None
        return MODEL if self._klien is not None else (model_llm() or MODEL)

    def _kueri(self, nama, tujuan, templat, **isi):
        sparql = AWALAN_SPARQL + templat.format(**isi)
        mulai = time.perf_counter()
        try:
            hasil = self.db.kueri(sparql)
            galat = None
        except GalatAgen as g:
            hasil, galat = {"kolom": [], "baris": [], "jumlah_baris": 0}, str(g)
        catatan = {
            "nama": nama,
            "tujuan": tujuan,
            "sparql": sparql,
            "sumber": self.db.sumber,
            "kolom": hasil.get("kolom", []),
            "baris": hasil.get("baris", []),
            "jumlah_baris": hasil.get("jumlah_baris", 0),
            "durasi_ms": round((time.perf_counter() - mulai) * 1000, 1),
        }
        if galat:
            catatan["galat"] = galat
        return catatan

    def _label(self, istilah):
        rincian = self.db.rincian(istilah) or {}
        return rincian.get("label") or istilah

    # --------------------------------------------------------------- satu giliran

    def proses(self, teks="", gambar=None):
        """Jalankan satu giliran. gambar: daftar {"nama", "tipe", "data": bytes, "url"}."""
        nomor = len(self.giliran) + 1
        mulai_giliran = time.perf_counter()
        langkah = []
        saluran = SaluranAgenDB(self.db)
        memori = self.memori

        def tambah(kunci, judul, ringkas, data, mulai):
            langkah.append({
                "kunci": kunci, "judul": judul, "ringkas": ringkas, "data": data,
                "durasi_ms": round((time.perf_counter() - mulai) * 1000, 1),
            })

        # 1. masukan
        t = time.perf_counter()
        gambar = gambar or []
        masukan = {"teks": teks or "", "gambar": [{"nama": g["nama"], "tipe": g["tipe"], "url": g.get("url")} for g in gambar]}
        memori.percakapan.append({"giliran": nomor, "peran": "pengguna", "teks": teks or "", "gambar": len(gambar)})
        tambah("masukan", "Masukan pengguna",
               f"{len((teks or '').split())} kata, {len(gambar)} gambar", masukan, t)

        # 2. parser
        t = time.perf_counter()
        parser = self._buat_parser(saluran)
        terakhir = memori.pertanyaan_terakhir or {}
        if (parser.nama == "LLM" and not gambar and terakhir.get("jenis") == "gejala"
                and JAWAB_SINGKAT.match(teks or "")):
            parser = ParserJawabanLangsung(saluran)
        ingatan = None
        if parser.nama == "LLM":
            ingatan = {"pesan_sebelumnya": len(_riwayat(memori)), "foto_sebelumnya": len(_foto_lama(memori)),
                       "fakta_tersimpan": len([f for f in memori.cuplikan()["fakta"] if f["properti"] != "a"])}
        galat_parser = None
        try:
            urai = parser.urai(teks, gambar, memori)
        except GalatAgen as galat:
            galat_parser = str(galat)
            ingatan = None
            parser = ParserKataKunci(saluran)
            urai = parser.urai(teks, gambar, memori)
            urai["catatan"].insert(0, f"Parser LLM gagal ({galat_parser}); giliran ini memakai mode kata kunci.")
        calon_baru = list(dict.fromkeys(urai.get("perlu_dipastikan") or []))
        memori.calon = calon_baru + [c for c in memori.calon if c not in calon_baru]
        memori.gambar += [{"giliran": nomor, "nama": g["nama"], "tipe": g["tipe"], "data": g["data"]} for g in gambar]
        del memori.gambar[:-BATAS_FOTO_LAMA]

        # Susun ABox usulan dari hasil parser kata kunci (parser LLM sudah menyerahkan Turtle).
        if urai.get("turtle") is None:
            baris = [f"kasus:obs a padi:Pengamatan ."]
            baris += [f"kasus:obs padi:mencatatGejala {g} ." for g in urai["gejala_ada"]]
            for properti, nilai in urai["atribut"].items():
                baris.append(f"kasus:obs {properti} {nilai if isinstance(nilai, str) else repr(float(nilai))} .")
            urai["turtle"] = AWALAN_TURTLE + "\n".join(baris) + "\n"
        tambah("parser", "Parser menyusun fakta",
               f"mode {parser.nama}; {len(urai['gejala_ada'])} gejala, {len(urai['atribut'])} atribut diusulkan"
               if parser.nama == "kata kunci" else f"mode {parser.nama}",
               {"mode": parser.nama, "model": getattr(parser, "model", None),
                "penyedia": getattr(parser, "penyedia", None), "pemakaian": urai.get("pemakaian"),
                "galat_llm": galat_parser,
                "usulan": urai["usulan"], "abox_usulan": urai["turtle"],
                "gejala_tidak_ada": urai["gejala_tidak_ada"], "perlu_dipastikan": calon_baru,
                "ingatan_dikirim": ingatan, "catatan": urai["catatan"]}, t)

        # 3. agen DB: periksa ABox usulan, lalu gabungkan ke memori bila lolos
        t = time.perf_counter()
        laporan = saluran.periksa_abox(urai["turtle"], dari="alur")
        fakta_baru = []
        if laporan["valid"]:
            fakta_baru = memori.gabung_turtle(urai["turtle"], nomor)
            fakta_baru = [f for f in fakta_baru if f["properti"] != "a"]
        for istilah in urai["gejala_tidak_ada"]:
            if self.db.jenis(istilah) == "individu":
                memori.tolak_gejala(istilah, nomor)
        if memori.pertanyaan_terakhir and memori.pertanyaan_terakhir.get("istilah"):
            if memori.pertanyaan_terakhir["istilah"] not in memori.ditanya:
                memori.ditanya.append(memori.pertanyaan_terakhir["istilah"])
        tidak_ada = sum(1 for c in saluran.catatan for j in (c["jawaban"] if c["aksi"] == "tanya_istilah" else []) if not j["ada"])
        tambah("agen_db", "Komunikasi dengan agen DB",
               f"{len(saluran.catatan)} pertukaran; {tidak_ada} istilah ditolak; ABox {'diterima' if laporan['valid'] else 'DITOLAK'}",
               {"sumber_agen": self.db.sumber, "pertukaran": list(saluran.catatan),
                "abox_diterima": laporan["valid"], "laporan_abox": laporan, "fakta_baru": fakta_baru}, t)

        # 4-5. inferensi lebih dulu dijalankan supaya kueri tahu butir turunan (mis. Kresek)
        t_inferensi = time.perf_counter()
        hasil = reasoner.jalankan(memori.turtle())
        ringkas = reasoner.ringkasan(hasil)[0]
        diketahui = {
            _nama(o) for _, p, o in hasil.graf.triples((OBS, None, None))
            if isinstance(o, URIRef) and str(p).startswith(NS) and str(o).startswith(NS)
        }
        gejala_tercatat = sorted(_nama(o) for o in hasil.graf.objects(OBS, PADI.mencatatGejala))
        durasi_inferensi = time.perf_counter() - t_inferensi

        # 4. kueri ke basis data
        t = time.perf_counter()
        daftar_kueri = []
        rules = {}
        if diketahui:
            q = self._kueri("rule_terkait", "Rule mana yang syaratnya menyebut hal yang sudah diketahui?",
                            KUERI_ATURAN, butir=" ".join(sorted(diketahui)))
            daftar_kueri.append(q)
            for b in q["baris"]:
                r = rules.setdefault(b["id"], {
                    "id": b["id"], "strata": b["strata"], "nama": b["nama"], "penjelasan": b["penjelasan"],
                    "sumber": b["sumber"], "status_sumber": b["status"], "simpulan": [],
                    "semua": [], "salah_satu": [], "menolak": [], "label": {},
                })
                if b["simpulan"] not in r["simpulan"]:
                    r["simpulan"].append(b["simpulan"])
        if rules:
            q = self._kueri("syarat_rule", "Apa saja syarat tiap rule terkait?",
                            KUERI_SYARAT, rule=" ".join(f"padi:{i}" for i in sorted(rules)))
            daftar_kueri.append(q)
            for b in q["baris"]:
                rules[b["id"]][b["jenis"]].append(b["butir"])
                rules[b["id"]]["label"][b["butir"]] = {"label": b.get("label", ""), "keterangan": b.get("keterangan", "")}
        if gejala_tercatat:
            daftar_kueri.append(self._kueri(
                "kandidat_penyakit", "Penyakit apa yang menimbulkan gejala yang tercatat?",
                KUERI_KANDIDAT, gejala=" ".join(gejala_tercatat)))
        rekomendasi = [f"padi:{b['istilah']}" for b in ringkas["rekomendasi"]]
        if rekomendasi:
            daftar_kueri.append(self._kueri(
                "keterangan_tindakan", "Apa keterangan dan sumber tiap tindakan yang dianjurkan?",
                KUERI_TINDAKAN, tindakan=" ".join(rekomendasi)))
        for q in daftar_kueri:
            memori.kueri.append({"giliran": nomor, "nama": q["nama"], "jumlah_baris": q["jumlah_baris"]})
        tambah("kueri", "Kueri ke basis data",
               f"{len(daftar_kueri)} kueri, {sum(q['jumlah_baris'] for q in daftar_kueri)} baris, sumber {self.db.sumber}",
               {"kueri": daftar_kueri}, t)

        # 5. inferensi (hasilnya sudah ada; di sini disusun untuk ditampilkan)
        t = time.perf_counter()
        terpicu = reasoner.rule_terpicu(hasil)
        meta = reasoner.metadata_rules()
        alasan = []
        for predikat in (PADI.didugaTerserang, PADI.status, PADI.punyaRekomendasi):
            for objek in sorted(hasil.graf.objects(OBS, predikat)):
                if (OBS, predikat, objek) in hasil.derivasi:
                    alasan.append(reasoner.pohon_teks(reasoner.jelaskan(hasil, (OBS, predikat, objek))))
        fakta_turunan = sorted(
            (reasoner.kalimat(hasil, t3), ", ".join(sorted({d.rule for d in ds})))
            for t3, ds in hasil.derivasi.items()
        )
        langkah.append({
            "kunci": "inferensi", "judul": "Inferensi mesin aturan",
            "ringkas": f"{len(terpicu)} rule terpicu, {len(hasil.derivasi)} fakta baru",
            "data": {
                "rule_terpicu": [{"id": i, "nama": meta[i]["nama"], "strata": meta[i]["strata"],
                                  "sumber": meta[i]["sumber"], "status_sumber": meta[i]["status_sumber"]} for i in terpicu],
                "fakta_turunan": [{"fakta": f, "rule": r} for f, r in fakta_turunan],
                "ringkasan": ringkas,
                "pohon_alasan": alasan,
                "penjelasan": telusur.penjelasan_lengkap(hasil),
            },
            "durasi_ms": round((durasi_inferensi + time.perf_counter() - t) * 1000, 1),
        })

        # 6. keputusan
        t = time.perf_counter()
        penilaian = self._nilai_rules(rules, diketahui, set(memori.ditolak))
        if ringkas["rekomendasi"]:
            keputusan = {"jenis": "rekomendasi", "alasan": "Rule rekomendasi (L4) terpicu, jadi anjuran bisa diberikan."}
            memori.pertanyaan_terakhir = None
        else:
            pertanyaan = self._pertanyaan_berikutnya(penilaian, gejala_tercatat, diketahui)
            keputusan = {"jenis": "pertanyaan", "alasan": pertanyaan.pop("alasan"), "pertanyaan": pertanyaan}
            memori.pertanyaan_terakhir = pertanyaan if pertanyaan.get("jenis") != "selesai" else None
        keputusan["penilaian_rule"] = penilaian
        tambah("keputusan", "Keputusan",
               "cukup untuk anjuran" if keputusan["jenis"] == "rekomendasi" else "belum cukup, bertanya lagi",
               keputusan, t)

        # 7. jawaban
        t = time.perf_counter()
        tindakan = next((q["baris"] for q in daftar_kueri if q["nama"] == "keterangan_tindakan"), [])
        jawaban = self._susun_jawaban(keputusan, ringkas, terpicu, meta, tindakan, self._tercatat())
        memori.percakapan.append({"giliran": nomor, "peran": "sistem", "teks": jawaban["teks"], "jenis": jawaban["jenis"]})
        tambah("jawaban", "Jawaban ke pengguna", jawaban["jenis"], jawaban, t)

        # 8. memori
        t = time.perf_counter()
        memori.kesimpulan = {
            "giliran": nomor,
            "dugaan": [b["label"] for b in ringkas["dugaan"]],
            "rekomendasi": [b["label"] for b in ringkas["rekomendasi"]],
            "alert": [b["label"] for b in ringkas["alert"]],
        }
        cuplikan = memori.cuplikan()
        tambah("memori", "Memori sesi",
               f"{len([f for f in cuplikan['fakta'] if f['properti'] != 'a'])} fakta, "
               f"{len(cuplikan['gejala_tidak_ada'])} gejala ditolak, {len(cuplikan['percakapan'])} pesan",
               cuplikan, t)

        giliran = {
            "nomor": nomor,
            "waktu": datetime.now().isoformat(timespec="seconds"),
            "durasi_ms": round((time.perf_counter() - mulai_giliran) * 1000, 1),
            "mode_parser": parser.nama,
            "masukan": masukan,
            "jawaban": jawaban,
            "langkah": langkah,
        }
        self.giliran.append(giliran)
        self.simpan()
        return giliran

    # ----------------------------------------------------------------- keputusan

    @staticmethod
    def _nilai_rules(rules, diketahui, ditolak):
        """Untuk tiap rule terkait: terpicu, parsial (dengan syarat yang kurang), gugur, atau batal."""
        hasil = []
        for r in rules.values():
            semua, alt, menolak = r["semua"], r["salah_satu"], r["menolak"]
            ada_semua = [b for b in semua if b in diketahui]
            kurang = [b for b in semua if b not in diketahui]
            alt_ada = [b for b in alt if b in diketahui]
            butir = {
                "id": r["id"], "strata": r["strata"], "nama": r["nama"], "simpulan": r["simpulan"],
                "sumber": r["sumber"], "penjelasan": r["penjelasan"],
                "syarat": [
                    {"butir": b, "jenis": j, "label": r["label"].get(b, {}).get("label", ""),
                     "keadaan": "ada" if b in diketahui else "tidak ada" if b in ditolak else "belum diketahui"}
                    for j, daftar in (("semua", semua), ("salah_satu", alt), ("menolak", menolak)) for b in daftar
                ],
            }
            if any(s in diketahui for s in r["simpulan"]):
                butir.update(status="terpicu", skor=1.0, perlu_ditanyakan=[])
            elif any(b in diketahui for b in menolak):
                butir.update(status="batal", skor=0.0, perlu_ditanyakan=[],
                             sebab="Ada butir yang membatalkan rule ini.")
            elif any(b in ditolak for b in semua) or (alt and all(b in ditolak for b in alt)):
                butir.update(status="gugur", skor=0.0, perlu_ditanyakan=[],
                             sebab="Syarat yang dibutuhkan sudah dinyatakan tidak ada.")
            else:
                if semua:
                    skor = (len(ada_semua) + (1 if alt and alt_ada else 0)) / (len(semua) + (1 if alt else 0))
                else:
                    skor = len(alt_ada) / len(alt) if alt else 0.0
                perlu = kurang or [b for b in alt if b not in diketahui and b not in ditolak]
                butir.update(status="parsial", skor=round(skor, 2), perlu_ditanyakan=perlu)
            hasil.append(butir)
        hasil.sort(key=lambda b: (b["status"] != "terpicu", -b["skor"], b["strata"] != "L2", b["id"]))
        return hasil

    def _tanya_gejala(self, butir):
        rincian = self.db.rincian(butir) or {}
        label, keterangan = rincian.get("label", butir), rincian.get("keterangan", "")
        if keterangan.strip().rstrip(".").lower() == label.lower():
            keterangan = ""  # keterangan yang hanya mengulang label tidak menambah apa-apa
        return label, f"Apakah terlihat {label}?" + (f" ({keterangan})" if keterangan else "")

    def _pertanyaan_berikutnya(self, penilaian, gejala_tercatat, diketahui=()):
        """Pilih satu butir untuk ditanyakan: calon dari parser dulu, lalu rule parsial yang paling dekat."""
        memori = self.memori
        # Gejala yang menurut parser mungkin ada. Ia baru menjadi fakta bila pengguna membenarkannya.
        memori.calon = [c for c in memori.calon
                        if c not in diketahui and c not in memori.ditolak and c not in memori.ditanya
                        and self._jenis_butir(c) == "gejala"]
        if memori.calon:
            butir = memori.calon[0]
            label, teks = self._tanya_gejala(butir)
            return {
                "jenis": "gejala", "istilah": butir, "label": label, "teks": teks, "asal": "parser",
                "alasan": (f"Parser menandai gejala ini ({label}) mungkin ada tetapi belum pasti. "
                           "Gejala itu baru dicatat bila pengguna membenarkannya."),
            }
        # Tanpa gejala belum ada yang bisa dibedakan. Pertanyaan pembuka hanya diajukan sekali.
        if not gejala_tercatat and not memori.pembuka:
            memori.pembuka = True
            return {
                "jenis": "pembuka", "istilah": None,
                "teks": ("Ceritakan apa yang terlihat pada daun: bentuk dan warna bercak atau garisnya, "
                         "dari bagian mana gejala mulai, dan kondisi tanaman secara umum."),
                "alasan": "Belum ada gejala yang tercatat.",
            }
        for rule in penilaian:
            if rule["status"] != "parsial":
                continue
            calon = [b for b in rule["perlu_ditanyakan"] if b not in self.memori.ditanya]
            # Gejala lebih dulu; hasil uji dan fase belakangan.
            calon.sort(key=lambda b: (self._jenis_butir(b) != "gejala", b))
            for butir in calon:
                jenis = self._jenis_butir(butir)
                label = self._label(butir)
                if jenis == "gejala":
                    label, teks = self._tanya_gejala(butir)
                elif jenis == "uji_lendir":
                    teks = ("Sudahkah dilakukan uji lendir? Potong lesi, celupkan ke air jernih sekitar lima "
                            "menit. Apakah airnya menjadi keruh atau tetap jernih?")
                elif jenis == "fase":
                    teks = "Tanaman sedang pada fase apa? Misalnya fase bibit, anakan, bunting, atau keluar malai."
                else:
                    continue
                return {
                    "jenis": jenis, "istilah": butir, "label": label, "teks": teks,
                    "untuk_rule": rule["id"],
                    "alasan": (f"Rule {rule['id']} ({rule['nama']}) paling dekat terpenuhi "
                               f"(skor {rule['skor']}); yang belum diketahui: {label}."),
                }
        if not gejala_tercatat:
            return {
                "jenis": "pembuka", "istilah": None,
                "teks": ("Belum ada gejala yang bisa dicatat dari keterangan tadi. Sebutkan satu ciri yang paling "
                         "jelas: warna daun atau bercaknya, bentuknya, atau dari bagian mana mulainya."),
                "alasan": "Belum ada gejala yang tercatat, dan tidak ada rule parsial yang bisa ditanyakan.",
            }
        return {
            "jenis": "selesai", "istilah": None,
            "teks": ("Dari keterangan yang ada belum ada rule yang terpenuhi, dan tidak ada lagi pertanyaan "
                     "yang bisa membedakannya. Coba gambarkan gejalanya dengan kata lain, atau tambahkan gejala lain."),
            "alasan": "Tidak ada rule parsial dengan syarat yang masih bisa ditanyakan.",
        }

    def _jenis_butir(self, butir):
        kelas = set((self.db.rincian(butir) or {}).get("kelas", []))
        if kelas & {"padi:GejalaDaun", "padi:GejalaTanaman", "padi:TandaPatogen"}:
            return "gejala"
        if kelas & {"padi:HasilUjiLendir", "padi:GolonganPatogen"}:
            return "uji_lendir"
        if "padi:FasePertumbuhan" in kelas:
            return "fase"
        return "lain"

    # ------------------------------------------------------------------- jawaban

    def _tercatat(self):
        """Isi memori dalam kata sehari-hari, supaya pengguna melihat apa yang sudah diingat sistem."""
        memori, butir = self.memori, []
        for s, p, o in sorted(memori.fakta, key=lambda t: (memori.asal_fakta.get(t, 0), str(t[1]), str(t[2]))):
            if p == RDF.type or (isinstance(o, URIRef) and not str(o).startswith(NS)):
                continue
            if p == PADI.mencatatGejala:
                butir.append({"jenis": "gejala", "istilah": _nama(o), "label": self._label(_nama(o))})
            else:
                nilai = self._label(_nama(o)) if isinstance(o, URIRef) else str(o)
                butir.append({"jenis": "atribut", "istilah": _nama(p), "label": f"{self._label(_nama(p))} {nilai}"})
        return butir

    def _susun_jawaban(self, keputusan, ringkas, terpicu, meta, tindakan, tercatat):
        if keputusan["jenis"] == "rekomendasi":
            dugaan = ", ".join(b["label"] for b in ringkas["dugaan"])
            patogen = ", ".join(b["label"] for b in ringkas["patogen"])
            baris = [f"Tanaman diduga terserang {dugaan}." + (f" Patogen yang diduga: {patogen}." if patogen else "")]
            dasar = [i for i in terpicu if i.startswith("R-L2")]
            if dasar:
                baris.append("Dasar dugaan: " + "; ".join(f"{i} ({meta[i]['nama']})" for i in dasar) + ".")
            if ringkas["keparahan_hdb"] is not None:
                baris.append(f"Keparahan hawar daun bakteri {ringkas['keparahan_hdb']}%.")
            if ringkas["status"]:
                tambah_min, tambah_max = ringkas["tambahan_kehilangan_hasil"]
                baris.append(f"Status: {ringkas['status'][0]['label']}; perkiraan tambahan kehilangan hasil "
                             f"{tambah_min} sampai {tambah_max}%.")
            baris.append("")
            baris.append("Anjuran:")
            keterangan = {b["tindakan"]: b for b in tindakan}
            for b in ringkas["rekomendasi"]:
                k = keterangan.get(f"padi:{b['istilah']}", {})
                kimia = " [kimia]" if k.get("kimia") == "true" else ""
                baris.append(f"- {b['label']}{kimia}" + (f": {k['keterangan']}" if k.get("keterangan") else ""))
            if ringkas["alert"]:
                baris.append("")
                baris.append("Perhatian:")
                baris += [f"- {b['keterangan'] or b['label']}" for b in ringkas["alert"]]
            return {"jenis": "rekomendasi", "teks": "\n".join(baris), "tercatat": tercatat,
                    "dugaan": ringkas["dugaan"], "rekomendasi": ringkas["rekomendasi"], "alert": ringkas["alert"]}

        # Catatan parser tidak ikut ke pengguna; ia tinggal di jejak bukti (langkah parser).
        pertanyaan = keputusan["pertanyaan"]
        baris = []
        if tercatat:
            baris.append("Sudah dicatat: " + "; ".join(b["label"] for b in tercatat) + ".")
        baris.append(pertanyaan["teks"])
        return {"jenis": "pertanyaan", "teks": "\n".join(baris), "pertanyaan": pertanyaan, "tercatat": tercatat}

    # ---------------------------------------------------------------- penyimpanan

    def ke_dict(self):
        return {
            "id": self.id,
            "dibuat": self.dibuat,
            "mode_parser": "LLM" if self.pakai_llm else "kata kunci",
            "model": self._model(),
            "sumber_db": self.db.sumber,
            "giliran": self.giliran,
            "memori": self.memori.cuplikan(),
        }

    def simpan(self):
        folder = FOLDER_SESI / self.id
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "sesi.json").write_text(json.dumps(self.ke_dict(), ensure_ascii=False, indent=2), encoding="utf-8")
