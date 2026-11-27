"""Agen basis data: tahu semua kelas, properti, dan individu di knowledge graph.

Ada dua lapis.

1. BasisData: pengetahuan deterministik tentang isi database, tanpa LLM.
   Dibaca dari GraphDB bila kontainernya hidup, kalau tidak dari berkas TTL.
   Inilah yang memutuskan apakah sebuah kelas atau properti ada.

2. AgenDB: agen percakapan di atas lapis 1, memakai Claude. Ia menjawab
   pertanyaan tentang isi database dan meninjau ABox yang diajukan parser LLM.
   Keputusan ada-tidaknya istilah tetap datang dari lapis 1, bukan dari model.

    from app.agen_db import BasisData, AgenDB

    db = BasisData()
    db.ada("padi:padaFase")              # True
    db.periksa_abox(turtle)              # laporan deterministik

    agen = AgenDB(db)
    agen.tanya("Properti apa yang boleh diisi untuk Pengamatan?")
    agen.tinjau_abox(turtle)             # laporan + penjelasan + usulan perbaikan

Dari baris perintah (keluaran JSON):
    python app/agen_db.py skema
    python app/agen_db.py rincian padi:mencatatGejala
    python app/agen_db.py cari "belah ketupat"
    python app/agen_db.py individu padi:FasePertumbuhan
    python app/agen_db.py periksa data/cases/contoh_hdb.ttl
    python app/agen_db.py kueri queries/cq01_penyakit_per_golongan.rq
    python app/agen_db.py tanya "Penyakit bakteri apa saja yang ada?"
    python app/agen_db.py tinjau kasus.ttl

Perintah `tanya` dan `tinjau` butuh kredensial Anthropic: taruh
ANTHROPIC_API_KEY=... di berkas .env di akar proyek (tidak ikut Git).
Perintah lain tidak butuh LLM.
"""

import json
import os
import re
import sys
from pathlib import Path

AKAR = Path(__file__).resolve().parent.parent
if str(AKAR) not in sys.path:
    sys.path.insert(0, str(AKAR))

from rdflib import Graph, URIRef  # noqa: E402
from rdflib.namespace import OWL, RDF, RDFS, SKOS  # noqa: E402

from engine import cek_abox, graphdb  # noqa: E402
from engine.cek_abox import NS, PADI, Kosakata  # noqa: E402

MODEL = "claude-opus-5-5"
BATAS_BARIS_KUERI = 200
KATA_UBAH = re.compile(r"\b(INSERT|DELETE|LOAD|CLEAR|DROP|CREATE|COPY|MOVE|ADD)\b", re.IGNORECASE)


class GalatAgen(RuntimeError):
    """Kegagalan yang pesannya layak ditunjukkan ke pengguna."""


def muat_env():
    """Baca .env di akar proyek (KEY=nilai per baris) tanpa menimpa variabel yang sudah ada."""
    berkas = AKAR / ".env"
    if not berkas.exists():
        return
    for baris in berkas.read_text(encoding="utf-8").splitlines():
        baris = baris.strip()
        if baris and not baris.startswith("#") and "=" in baris:
            kunci, _, nilai = baris.partition("=")
            os.environ.setdefault(kunci.strip(), nilai.strip().strip('"').strip("'"))


def _nama(istilah):
    teks = str(istilah)
    return "padi:" + teks[len(NS):] if teks.startswith(NS) else teks


# ============================================================ lapis 1: BasisData


class BasisData:
    """Isi knowledge graph, siap ditanya secara deterministik."""

    def __init__(self, sumber="auto"):
        """sumber: "graphdb", "berkas", atau "auto" (GraphDB bila hidup, kalau tidak berkas)."""
        if sumber == "auto":
            sumber = "graphdb" if self._graphdb_siap() else "berkas"
        if sumber == "graphdb":
            graf = graphdb.graf_eksplisit()
        elif sumber == "berkas":
            graf = Graph()
            for berkas in cek_abox.BERKAS_KOSAKATA:
                graf.parse(berkas, format="turtle")
        else:
            raise ValueError(f"sumber tidak dikenal: {sumber}")
        self.sumber = sumber
        self.kosakata = Kosakata(graf)

    @staticmethod
    def _graphdb_siap():
        try:
            return graphdb.hidup() and graphdb.REPO in graphdb.daftar_repositori()
        except graphdb.GalatGraphDB:
            return False

    # ------------------------------------------------------------ pencarian nama

    def _iri(self, nama):
        """Terima "padi:X", "X", atau IRI penuh."""
        nama = nama.strip().strip("<>")
        if nama.startswith("padi:"):
            return PADI[nama[5:]]
        if nama.startswith("http://") or nama.startswith("https://"):
            return URIRef(nama)
        return PADI[nama]

    def jenis(self, nama):
        """"kelas", "properti", "individu", atau None bila istilah tidak ada."""
        iri, k = self._iri(nama), self.kosakata
        if iri in k.kelas:
            return "kelas"
        if iri in k.properti:
            return "properti"
        if iri in k.individu:
            return "individu"
        return None

    def ada(self, nama):
        return self.jenis(nama) is not None

    # ------------------------------------------------------------------- skema

    def _teks(self, iri, predikat):
        return self.kosakata.teks(iri, predikat)

    def _butir_kelas(self, iri):
        g = self.kosakata.graf
        return {
            "istilah": _nama(iri),
            "label": self._teks(iri, RDFS.label),
            "keterangan": self._teks(iri, RDFS.comment),
            "induk": sorted(_nama(o) for o in g.objects(iri, RDFS.subClassOf) if str(o).startswith(NS)),
            "jumlah_individu": len(self.kosakata.individu_kelas(iri)),
        }

    def _butir_properti(self, iri):
        g, k = self.kosakata.graf, self.kosakata
        butir = {
            "istilah": _nama(iri),
            "label": self._teks(iri, RDFS.label),
            "keterangan": self._teks(iri, RDFS.comment),
            "jenis_nilai": "objek" if iri in k.properti_objek else "data",
            "subjek": _nama(g.value(iri, RDFS.domain)),
            "nilai": _nama(g.value(iri, RDFS.range)),
            "asal_fakta": k.asal(iri),
        }
        kebalikan = g.value(iri, OWL.inverseOf) or g.value(None, OWL.inverseOf, iri)
        if kebalikan is not None:
            butir["kebalikan"] = _nama(kebalikan)
        return butir

    def _butir_individu(self, iri):
        g = self.kosakata.graf
        return {
            "istilah": _nama(iri),
            "label": self._teks(iri, RDFS.label),
            "keterangan": self._teks(iri, RDFS.comment),
            "kelas": sorted(_nama(o) for o in g.objects(iri, RDF.type) if str(o).startswith(NS)),
            "sinonim": sorted(str(o) for o in g.objects(iri, SKOS.altLabel)),
        }

    def skema(self):
        """Semua kelas dan properti, plus jumlah individu."""
        k = self.kosakata
        return {
            "sumber": self.sumber,
            "kelas": [self._butir_kelas(c) for c in sorted(k.kelas)],
            "properti": [self._butir_properti(p) for p in sorted(k.properti)],
            "jumlah_individu": len(k.individu),
        }

    def individu(self, kelas):
        """Individu sebuah kelas, termasuk individu subkelasnya."""
        iri = self._iri(kelas)
        if iri not in self.kosakata.kelas:
            return None
        return [self._butir_individu(i) for i in self.kosakata.individu_kelas(iri)]

    def rincian(self, nama):
        """Semua yang diketahui tentang satu istilah, atau None bila tidak ada."""
        iri, jenis, g = self._iri(nama), self.jenis(nama), self.kosakata.graf
        if jenis == "kelas":
            butir = self._butir_kelas(iri)
            butir["subkelas"] = sorted(_nama(s) for s in g.subjects(RDFS.subClassOf, iri))
            butir["properti_dengan_subjek_ini"] = sorted(_nama(p) for p in g.subjects(RDFS.domain, iri))
            butir["properti_dengan_nilai_ini"] = sorted(_nama(p) for p in g.subjects(RDFS.range, iri))
            butir["individu"] = [_nama(i) for i in self.kosakata.individu_kelas(iri)]
        elif jenis == "properti":
            butir = self._butir_properti(iri)
        elif jenis == "individu":
            butir = self._butir_individu(iri)
            butir["fakta"] = sorted(
                f"{_nama(iri)} {_nama(p)} {_nama(o)}"
                for p, o in g.predicate_objects(iri)
                if str(p).startswith(NS) and isinstance(o, URIRef)
            )
        else:
            return None
        butir["jenis"] = jenis
        return butir

    def cari(self, teks, batas=8):
        """Istilah yang nama, label, sinonim, atau keterangannya paling dekat dengan teks."""
        k = self.kosakata
        # saran() menerima IRI; teks bebas dibungkus sebagai nama semu di namespace padi.
        # Spasi diganti garis bawah supaya IRI-nya sah; pemecah kata memperlakukan keduanya sama.
        semu = self._iri(re.sub(r"\s+", "_", teks.strip()))
        # Individu padi:Rule bukan kosakata untuk menyusun fakta, jadi tidak ditawarkan.
        rule = set(k.graf.subjects(RDF.type, PADI.Rule))
        hasil = []
        for nama in k.saran(semu, k.semua - rule, jumlah=batas):
            iri = self._iri(nama)
            hasil.append({"istilah": nama, "jenis": self.jenis(nama), "label": self._teks(iri, RDFS.label),
                          "keterangan": self._teks(iri, RDFS.comment)})
        return hasil

    # ------------------------------------------------------------- ABox dan kueri

    def periksa_abox(self, turtle):
        """Laporan deterministik: istilah tak dikenal, pelanggaran, peringatan."""
        return cek_abox.periksa_abox(turtle, self.kosakata)

    def katalog(self):
        """Kosakata yang boleh dipakai parser LLM saat menyusun ABox."""
        return cek_abox.katalog(self.kosakata)

    def kueri(self, sparql):
        """Jalankan SELECT atau ASK, hanya-baca, dengan inferensi OWL."""
        # Buang IRI dan literal string dulu, baru komentar: tanda # di dalam IRI
        # (<http://example.org/padi#>) bukan awal komentar.
        inti = re.sub(r"<[^>\s]*>", " ", sparql)
        inti = re.sub(r'"(?:[^"\\]|\\.)*"|\'(?:[^\'\\]|\\.)*\'', " ", inti)
        inti = re.sub(r"#[^\n]*", " ", inti)
        if KATA_UBAH.search(inti) or not re.search(r"\b(SELECT|ASK)\b", inti, re.IGNORECASE):
            raise GalatAgen("Hanya kueri SELECT dan ASK yang diizinkan; agen ini tidak mengubah database.")

        if self.sumber == "graphdb":
            try:
                hasil = graphdb.kueri(sparql)
            except graphdb.GalatGraphDB as galat:
                raise GalatAgen(str(galat)) from galat
            if "boolean" in hasil:
                return {"boolean": hasil["boolean"]}
            kolom, baris = hasil["head"]["vars"], graphdb.baris(hasil)
        else:
            from engine.reasoner import _kb_tertutup

            try:
                hasil = _kb_tertutup().query(sparql)
            except Exception as galat:
                raise GalatAgen(f"Kueri tidak bisa dijalankan: {galat}") from galat
            if hasil.type == "ASK":
                return {"boolean": bool(hasil.askAnswer)}
            kolom = [str(v) for v in hasil.vars]
            baris = [{k: str(b[k]) for k in kolom if b[k] is not None} for b in hasil]

        ringkas = [{k: _nama(v) for k, v in b.items()} for b in baris[:BATAS_BARIS_KUERI]]
        return {"kolom": kolom, "baris": ringkas, "jumlah_baris": len(baris), "dipotong": len(baris) > BATAS_BARIS_KUERI}

    # --------------------------------------------------------- teks untuk prompt

    def teks_skema(self):
        """Seluruh kelas, properti, dan nama individu sebagai teks ringkas untuk prompt sistem."""
        k, baris = self.kosakata, []
        skema = self.skema()

        baris.append(f"KELAS ({len(skema['kelas'])})")
        for c in skema["kelas"]:
            induk = f" (subkelas {', '.join(c['induk'])})" if c["induk"] else ""
            baris.append(f"- {c['istilah']}{induk}: {c['keterangan'] or c['label']}")

        baris.append(f"\nPROPERTI ({len(skema['properti'])}), format: nama [asal] subjek -> nilai")
        for p in skema["properti"]:
            baris.append(
                f"- {p['istilah']} [{p['asal_fakta']}] {p['subjek']} -> {p['nilai']}: {p['keterangan'] or p['label']}"
            )

        baris.append(f"\nINDIVIDU ({skema['jumlah_individu']}), dikelompokkan per kelas terdekat")
        per_kelas = {}
        for i in sorted(k.individu):
            for kelas in k.graf.objects(i, RDF.type):
                if kelas in k.kelas:
                    per_kelas.setdefault(_nama(kelas), []).append(_nama(i)[5:])
        for kelas in sorted(per_kelas):
            baris.append(f"- {kelas}: {', '.join(per_kelas[kelas])}")
        return "\n".join(baris)


# =============================================================== lapis 2: AgenDB

PROMPT_SISTEM = """\
Kamu adalah agen basis data untuk knowledge graph sistem pakar penyakit daun padi. \
Komponen lain dan pengguna bertanya kepadamu tentang isi basis data: kelas, properti, \
individu, dan fakta di dalamnya. Kamu juga meninjau ABox kasus yang disusun parser LLM \
sebelum ABox itu masuk ke mesin inferensi.

Daftar di bawah adalah skema lengkap basis data saat ini. Tidak ada kelas atau properti \
lain di luar daftar itu.

Cara bekerja:
- Istilah yang tidak ada di daftar berarti tidak ada di basis data. Katakan terus terang, \
lalu pakai cari_istilah untuk menawarkan istilah terdekat yang memang ada. Jangan pernah \
menyebut istilah yang tidak ada seolah-olah ada: jawabanmu dipakai untuk menyusun data, \
dan istilah karangan akan merusak inferensi di hilir.
- Untuk menilai ABox, selalu panggil periksa_abox dan sampaikan hasilnya apa adanya. \
Pemeriksaan itu deterministik dan lebih berwenang daripada penilaianmu sendiri.
- ABox kasus hanya boleh berisi properti berasal "masukan". Properti "turunan" \
(dugaan, status, rekomendasi, alert) adalah hasil rule, dan properti "kb" adalah fakta \
tetap. Parser tidak boleh menulis keduanya.
- Untuk pertanyaan tentang fakta (penyakit apa yang disebabkan apa, gejala apa milik \
penyakit apa, tindakan apa mengendalikan apa), jalankan kueri_sparql. Jangan menjawab \
fakta dari ingatan.
- Kamu hanya membaca. Kamu tidak mengubah basis data dan tidak menarik diagnosis.

Jawab dalam bahasa Indonesia, ringkas, dan tulis istilah dengan prefix padi:.

"""

PROMPT_TINJAU = """\
Parser menyerahkan ABox kasus berikut. Pemeriksa deterministik sudah menilainya; \
laporannya ada di bawah dan itulah keputusan yang berlaku.

Tugasmu:
1. Jelaskan singkat apa yang salah, per temuan.
2. Susun ABox perbaikan dalam satu blok ```turtle. Ganti istilah yang tidak dikenal \
dengan istilah yang benar-benar ada (pakai cari_istilah atau rincian_istilah bila perlu), \
dan buang triple yang berisi properti turunan atau kb. Kalau maksud sebuah triple tidak \
bisa dipastikan, buang triple itu dan sebutkan di penjelasan; jangan menebak.
3. Panggil periksa_abox pada ABox perbaikanmu sebelum menjawab, dan perbaiki lagi bila \
masih ada temuan.

ABox dari parser:
```turtle
{turtle}
```

Laporan pemeriksa:
```json
{laporan}
```
"""


class AgenDB:
    """Agen percakapan di atas BasisData, memakai Claude dengan tool runner."""

    def __init__(self, db=None, klien=None, model=MODEL, upaya="medium"):
        self.db = db or BasisData()
        self._klien = klien
        self.model = model
        self.upaya = upaya
        self.jejak = []  # alat yang dipanggil pada percakapan terakhir

    # ---------------------------------------------------------------------- alat

    def alat(self):
        """Alat yang boleh dipanggil model. Semuanya hanya-baca."""
        from anthropic import beta_tool

        db, jejak = self.db, self.jejak

        def catat(nama, masukan, hasil):
            jejak.append({"alat": nama, "masukan": masukan})
            return json.dumps(hasil, ensure_ascii=False)

        @beta_tool(
            description=(
                "Rincian lengkap satu istilah di basis data: kelas, properti, atau individu. "
                "Panggil ini saat perlu memastikan sebuah istilah ada, melihat subjek dan nilai sebuah "
                "properti, atau melihat individu dan properti milik sebuah kelas. "
                "Mengembalikan null bila istilah tidak ada."
            )
        )
        def rincian_istilah(nama: str) -> str:
            """Rincian satu istilah.

            Args:
                nama: Nama istilah, misalnya "padi:mencatatGejala" atau "Tungro".
            """
            return catat("rincian_istilah", {"nama": nama}, db.rincian(nama))

        @beta_tool(
            description=(
                "Cari istilah yang ada di basis data berdasarkan kemiripan nama, label, sinonim, atau "
                "keterangannya. Panggil ini setiap kali sebuah istilah tidak dikenal, atau saat pengguna "
                "menyebut sesuatu dengan kata sehari-hari (misalnya 'bercak belah ketupat', 'kresek')."
            )
        )
        def cari_istilah(teks: str) -> str:
            """Cari istilah terdekat.

            Args:
                teks: Kata atau frasa yang dicari.
            """
            return catat("cari_istilah", {"teks": teks}, db.cari(teks))

        @beta_tool(
            description=(
                "Daftar individu sebuah kelas beserta label, keterangan, dan sinonimnya, termasuk individu "
                "subkelasnya. Panggil ini saat perlu tahu nilai apa saja yang boleh dipakai untuk sebuah "
                "properti, misalnya semua padi:Gejala atau semua padi:FasePertumbuhan."
            )
        )
        def daftar_individu(kelas: str) -> str:
            """Individu sebuah kelas.

            Args:
                kelas: Nama kelas, misalnya "padi:Gejala".
            """
            return catat("daftar_individu", {"kelas": kelas}, db.individu(kelas))

        @beta_tool(
            description=(
                "Periksa ABox kasus (teks Turtle) terhadap basis data. Mengembalikan laporan: valid atau "
                "tidak, istilah yang tidak dikenal beserta sarannya, pelanggaran domain, range, dan asal "
                "fakta. Panggil ini setiap kali diminta menilai ABox, dan sebelum mengusulkan ABox perbaikan."
            )
        )
        def periksa_abox(turtle: str) -> str:
            """Periksa ABox kasus.

            Args:
                turtle: ABox dalam sintaks Turtle, lengkap dengan deklarasi prefix.
            """
            return catat("periksa_abox", {"turtle": turtle}, db.periksa_abox(turtle))

        @beta_tool(
            description=(
                "Jalankan kueri SPARQL SELECT atau ASK terhadap basis data, hanya-baca, dengan inferensi "
                "OWL aktif. Panggil ini untuk pertanyaan tentang fakta: penyakit dan patogennya, gejala "
                "tiap penyakit, tindakan pengendalian, faktor pemicu, varietas tahan. "
                "Prefix yang tersedia harus dideklarasikan di kueri; padi: adalah <http://example.org/padi#>."
            )
        )
        def kueri_sparql(sparql: str) -> str:
            """Jalankan kueri hanya-baca.

            Args:
                sparql: Kueri SPARQL SELECT atau ASK lengkap.
            """
            try:
                return catat("kueri_sparql", {"sparql": sparql}, db.kueri(sparql))
            except GalatAgen as galat:
                return catat("kueri_sparql", {"sparql": sparql}, {"galat": str(galat)})

        return [rincian_istilah, cari_istilah, daftar_individu, periksa_abox, kueri_sparql]

    # --------------------------------------------------------------------- klien

    def _dapatkan_klien(self):
        if self._klien is None:
            import anthropic

            muat_env()
            try:
                self._klien = anthropic.Anthropic()
            except anthropic.AnthropicError as galat:
                raise GalatAgen(
                    "Kredensial Anthropic tidak ditemukan. Taruh ANTHROPIC_API_KEY=... di berkas .env "
                    f"di akar proyek. ({galat})"
                ) from galat
        return self._klien

    def prompt_sistem(self):
        # Skema ditaruh di prompt sistem dan diberi cache_control: isinya sama di
        # setiap permintaan, jadi permintaan berikutnya membacanya dari cache.
        return [
            {
                "type": "text",
                "text": PROMPT_SISTEM + self.db.teks_skema(),
                "cache_control": {"type": "ephemeral"},
            }
        ]

    # ---------------------------------------------------------------- percakapan

    def tanya(self, pesan, riwayat=None):
        """Ajukan satu pertanyaan. Kembalikan {"jawaban", "alat_dipakai", "riwayat"}.

        riwayat: daftar pesan dari pemanggilan sebelumnya, untuk percakapan berlanjut.
        """
        import anthropic

        klien = self._dapatkan_klien()
        self.jejak.clear()
        pesan_semua = list(riwayat or []) + [{"role": "user", "content": pesan}]

        try:
            runner = klien.beta.messages.tool_runner(
                model=self.model,
                max_tokens=16000,
                system=self.prompt_sistem(),
                thinking={"type": "adaptive"},
                output_config={"effort": self.upaya},
                # Bila pengaman model menolak permintaan, API mengulanginya di model cadangan.
                betas=["server-side-fallback-2026-07-01"],
                fallbacks="default",
                tools=self.alat(),
                messages=pesan_semua,
                max_iterations=12,
            )
            akhir = runner.until_done()
        except anthropic.AuthenticationError as galat:
            raise GalatAgen("Kredensial Anthropic ditolak. Periksa ANTHROPIC_API_KEY di .env.") from galat
        except anthropic.PermissionDeniedError as galat:
            raise GalatAgen(f"Kredensial tidak punya izin untuk permintaan ini: {galat.message}") from galat
        except anthropic.NotFoundError as galat:
            raise GalatAgen(f"Model atau endpoint tidak ditemukan: {galat.message}") from galat
        except anthropic.RateLimitError as galat:
            raise GalatAgen("Batas laju API tercapai. Coba lagi sebentar lagi.") from galat
        except anthropic.APIStatusError as galat:
            raise GalatAgen(f"API mengembalikan galat {galat.status_code}: {galat.message}") from galat
        except anthropic.APIConnectionError as galat:
            raise GalatAgen("Tidak bisa menghubungi API Anthropic. Periksa koneksi internet.") from galat
        except anthropic.AnthropicError as galat:
            raise GalatAgen(f"Permintaan ke Anthropic gagal: {galat}") from galat
        except TypeError as galat:
            # SDK melempar TypeError saat tidak menemukan kredensial sama sekali.
            if "authentication" not in str(galat).lower():
                raise
            raise GalatAgen(
                "Kredensial Anthropic tidak ditemukan. Salin .env.example menjadi .env di akar proyek "
                "dan isi ANTHROPIC_API_KEY."
            ) from galat

        if akhir.stop_reason == "refusal":
            raise GalatAgen("Model menolak permintaan ini.")
        jawaban = "\n".join(blok.text for blok in akhir.content if blok.type == "text").strip()
        if akhir.stop_reason == "max_tokens":
            jawaban += "\n\n[Jawaban terpotong karena batas panjang keluaran.]"
        elif akhir.stop_reason == "tool_use":
            jawaban += "\n\n[Agen berhenti karena batas jumlah langkah; jawabannya mungkin belum lengkap.]"

        return {
            "jawaban": jawaban,
            "alat_dipakai": list(self.jejak),
            "riwayat": pesan_semua + [{"role": "assistant", "content": jawaban}],
        }

    def tinjau_abox(self, turtle, dengan_llm=True):
        """Tinjau ABox dari parser.

        Selalu mengembalikan laporan deterministik. Bila ABox tidak valid dan LLM
        tersedia, ditambah penjelasan dan usulan perbaikan. Usulan itu diperiksa
        ulang secara deterministik; `usulan_valid` adalah hasil pemeriksaan itu,
        bukan klaim model.
        """
        laporan = self.db.periksa_abox(turtle)
        hasil = {"valid": laporan["valid"], "laporan": laporan}
        if laporan["valid"] or not dengan_llm:
            return hasil

        try:
            balasan = self.tanya(
                PROMPT_TINJAU.format(turtle=turtle.strip(), laporan=json.dumps(laporan, ensure_ascii=False, indent=2))
            )
        except GalatAgen as galat:
            hasil["catatan"] = f"Penjelasan LLM tidak tersedia: {galat}"
            return hasil

        hasil["penjelasan"] = balasan["jawaban"]
        usulan = re.findall(r"```(?:turtle|ttl)\s*\n(.*?)```", balasan["jawaban"], flags=re.DOTALL)
        if usulan:
            hasil["usulan_turtle"] = usulan[-1].strip()
            hasil["laporan_usulan"] = self.db.periksa_abox(hasil["usulan_turtle"])
            hasil["usulan_valid"] = hasil["laporan_usulan"]["valid"]
        return hasil


# ====================================================================== perintah


def _cetak(objek):
    print(json.dumps(objek, ensure_ascii=False, indent=2))


def main(argumen):
    if not argumen:
        print(__doc__)
        return 2
    perintah, sisa = argumen[0], argumen[1:]
    try:
        db = BasisData()
        if perintah == "skema" and not sisa:
            _cetak(db.skema())
        elif perintah == "rincian" and len(sisa) == 1:
            rincian = db.rincian(sisa[0])
            _cetak(rincian if rincian else {"ada": False, "istilah": sisa[0], "saran": db.cari(sisa[0], batas=3)})
            return 0 if rincian else 1
        elif perintah == "cari" and sisa:
            _cetak(db.cari(" ".join(sisa)))
        elif perintah == "individu" and len(sisa) == 1:
            individu = db.individu(sisa[0])
            _cetak(individu if individu is not None else {"ada": False, "kelas": sisa[0]})
            return 0 if individu is not None else 1
        elif perintah == "periksa" and len(sisa) == 1:
            laporan = db.periksa_abox(Path(sisa[0]).read_text(encoding="utf-8"))
            _cetak(laporan)
            return 0 if laporan["valid"] else 1
        elif perintah == "kueri" and len(sisa) == 1:
            _cetak(db.kueri(Path(sisa[0]).read_text(encoding="utf-8")))
        elif perintah == "tanya" and sisa:
            balasan = AgenDB(db).tanya(" ".join(sisa))
            print(balasan["jawaban"])
            print("\nAlat dipakai: " + (", ".join(j["alat"] for j in balasan["alat_dipakai"]) or "-"))
        elif perintah == "tinjau" and len(sisa) == 1:
            hasil = AgenDB(db).tinjau_abox(Path(sisa[0]).read_text(encoding="utf-8"))
            _cetak(hasil)
            return 0 if hasil["valid"] else 1
        else:
            print(__doc__)
            return 2
    except (GalatAgen, graphdb.GalatGraphDB) as galat:
        print(f"Galat: {galat}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
