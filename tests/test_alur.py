"""Tes alur konsultasi: parser, percakapan dengan agen DB, kueri, keputusan, memori, dan API.

Semua memakai basis data dari berkas, jadi tidak bergantung pada GraphDB.
Parser LLM diuji dengan klien palsu yang benar-benar memanggil alat parser,
sehingga jalur pertanyaan ke agen DB ikut teruji tanpa memanggil model.
"""

import json
from types import SimpleNamespace

import pytest
from rdflib import Graph

from app import alur
from app.agen_db import BasisData
from app.alur import KASUS, PADI, Memori, ParserKataKunci, SaluranAgenDB, Sesi

KUNCI_LANGKAH = ["masukan", "parser", "agen_db", "kueri", "inferensi", "keputusan", "jawaban", "memori"]


@pytest.fixture(scope="module")
def db():
    return BasisData("berkas")


@pytest.fixture(autouse=True)
def folder_sesi(tmp_path, monkeypatch):
    """Sesi tes disimpan di folder sementara, bukan di data/sesi/."""
    monkeypatch.setattr(alur, "FOLDER_SESI", tmp_path)
    return tmp_path


def langkah(giliran, kunci):
    return next(l for l in giliran["langkah"] if l["kunci"] == kunci)


# =========================================================== parser kata kunci


def urai(db, teks, memori=None):
    return ParserKataKunci(SaluranAgenDB(db)).urai(teks, [], memori or Memori())


@pytest.mark.parametrize(
    "teks,gejala",
    [
        ("Daunnya menghawar mulai dari tepi lalu mengering", "padi:HawarDariUjungAtauTepi"),
        ("ada bercak belah ketupat di daun", "padi:BercakRuncingDuaUjung"),
        ("bercaknya bulat oval", "padi:BercakBulatOval"),
        ("daun menguning oranye dari ujung", "padi:DaunKuningJinggaDariUjung"),
        ("tanaman kerdil", "padi:TanamanKerdil"),
        ("tulang daun bengkak", "padi:TulangDaunBengkak"),
    ],
)
def test_parser_mengenali_gejala_dari_kata_sehari_hari(db, teks, gejala):
    assert gejala in urai(db, teks)["gejala_ada"]


def test_parser_tidak_mengarang_dari_kata_umum(db):
    for teks in ("daun saya sakit", "ada bercak", "tanaman padi saya bermasalah", "halo"):
        assert urai(db, teks)["gejala_ada"] == [], teks


def test_parser_mengenali_penyangkalan(db):
    hasil = urai(db, "bercaknya bulat oval tapi tidak ada halo kuning")
    assert "padi:BercakBulatOval" in hasil["gejala_ada"]
    assert "padi:HaloKuning" in hasil["gejala_tidak_ada"]
    assert "padi:HaloKuning" not in hasil["gejala_ada"]


def test_parser_membaca_jawaban_ya_dan_tidak(db):
    memori = Memori()
    memori.pertanyaan_terakhir = {"jenis": "gejala", "istilah": "padi:TepiLesiBergelombang"}
    assert urai(db, "ya, terlihat", memori)["gejala_ada"] == ["padi:TepiLesiBergelombang"]
    assert urai(db, "Tidak", memori)["gejala_tidak_ada"] == ["padi:TepiLesiBergelombang"]
    assert urai(db, "kurang tahu", memori)["gejala_ada"] == []
    # Teks yang diawali "tidak" tetapi menyebut gejala lain bukan jawaban atas pertanyaan terakhir.
    lain = urai(db, "tidak ada halo kuning", memori)
    assert lain["gejala_tidak_ada"] == ["padi:HaloKuning"]


def test_parser_membaca_fase_uji_lendir_dan_angka(db):
    hasil = urai(db, "fase anakan maksimum, uji lendir airnya keruh, suhu 29 derajat, kelembapan 85%, urea berlebih")
    assert hasil["atribut"] == {
        "padi:padaFase": "padi:AnakanMaksimum",
        "padi:hasilUjiLendir": "padi:Keruh",
        "padi:suhuUdara": 29.0,
        "padi:kelembapanRelatif": 85.0,
        "padi:pemupukanN": "padi:Tinggi",
    }


def test_anakan_berkurang_bukan_fase_anakan(db):
    """'anakan' di dalam nama gejala tidak boleh dibaca sebagai fase."""
    hasil = urai(db, "tanaman kerdil dan anakan berkurang")
    assert "padi:padaFase" not in hasil["atribut"]
    assert "padi:AnakanBerkurang" in hasil["gejala_ada"]


def test_parser_kata_kunci_mencatat_gambar_yang_tidak_dibaca(db):
    hasil = ParserKataKunci(SaluranAgenDB(db)).urai("", [{"nama": "a.png", "tipe": "image/png", "data": b"x"}], Memori())
    assert "butuh LLM" in hasil["catatan"][0]


# ============================================================= saluran agen DB


def test_saluran_mencatat_setiap_pertukaran(db):
    saluran = SaluranAgenDB(db)
    jawaban = saluran.tanya_istilah(["padi:padaFase", "padi:faseTanam"])
    assert [j["ada"] for j in jawaban] == [True, False]
    assert "padi:padaFase" in jawaban[1]["saran"]
    saluran.cari("belah ketupat")
    saluran.periksa_abox("@prefix padi: <http://example.org/padi#> .")
    assert [c["aksi"] for c in saluran.catatan] == ["tanya_istilah", "cari_istilah", "periksa_abox"]
    assert [c["urutan"] for c in saluran.catatan] == [1, 2, 3]
    assert all(c["ke"] == "agen_db" and "durasi_ms" in c for c in saluran.catatan)


# ====================================================================== memori


def test_memori_nilai_tunggal_diganti_dan_gejala_bisa_ditolak():
    memori = Memori()
    memori.catat_fakta(alur.OBS, PADI.padaFase, PADI.Anakan, 1)
    memori.catat_fakta(alur.OBS, PADI.padaFase, PADI.Bunting, 2)
    assert list(memori.fakta.objects(alur.OBS, PADI.padaFase)) == [PADI.Bunting]

    memori.catat_fakta(alur.OBS, PADI.mencatatGejala, PADI.HaloKuning, 2)
    memori.tolak_gejala("padi:HaloKuning", 3)
    assert (alur.OBS, PADI.mencatatGejala, PADI.HaloKuning) not in memori.fakta
    assert memori.ditolak == {"padi:HaloKuning": 3}

    cuplikan = memori.cuplikan()
    assert {"subjek": "kasus:obs", "properti": "padi:padaFase", "nilai": "padi:Bunting", "giliran": 2} in cuplikan["fakta"]
    Graph().parse(data=cuplikan["turtle"], format="turtle")


# ================================================================ alur lengkap


def test_giliran_memuat_delapan_langkah_dengan_bukti(db):
    giliran = Sesi(db=db, pakai_llm=False).proses("Daunnya menghawar dari tepi daun")
    assert [l["kunci"] for l in giliran["langkah"]] == KUNCI_LANGKAH
    assert all("durasi_ms" in l and l["ringkas"] for l in giliran["langkah"])

    agen = langkah(giliran, "agen_db")["data"]
    assert agen["abox_diterima"] and agen["pertukaran"]
    assert agen["fakta_baru"] == [
        {"subjek": "kasus:obs", "properti": "padi:mencatatGejala", "nilai": "padi:HawarDariUjungAtauTepi", "giliran": 1}
    ]

    kueri = {q["nama"]: q for q in langkah(giliran, "kueri")["data"]["kueri"]}
    assert set(kueri) == {"rule_terkait", "syarat_rule", "kandidat_penyakit"}
    assert "VALUES ?butir { padi:HawarDariUjungAtauTepi }" in kueri["rule_terkait"]["sparql"]
    assert {b["id"] for b in kueri["rule_terkait"]["baris"]} == {"R-L2-04", "R-L2-05"}
    assert {b["label"] for b in kueri["kandidat_penyakit"]["baris"]} == {"hawar daun bakteri", "leaf scald"}


def test_bertanya_dulu_lalu_memberi_anjuran(db):
    sesi = Sesi(db=db, pakai_llm=False)

    pertama = sesi.proses("Daunnya menghawar dari tepi daun")
    keputusan = langkah(pertama, "keputusan")["data"]
    assert pertama["jawaban"]["jenis"] == "pertanyaan"
    assert keputusan["pertanyaan"]["untuk_rule"] == "R-L2-05"
    assert keputusan["penilaian_rule"][0]["status"] == "parsial"
    assert keputusan["penilaian_rule"][0]["skor"] == 0.5
    ditanya = keputusan["pertanyaan"]["istilah"]
    assert ditanya in {"padi:TepiLesiBergelombang", "padi:LendirSepertiEmbunSusu"}

    kedua = sesi.proses("ya")
    assert kedua["jawaban"]["jenis"] == "rekomendasi"
    assert [b["istilah"] for b in kedua["jawaban"]["dugaan"]] == ["HawarDaunBakteri"]
    assert {b["istilah"] for b in kedua["jawaban"]["rekomendasi"]} == {
        "TanamVarietasTahan", "SanitasiLahan", "PerbaikiDrainase", "KeringkanLahanSaatBera",
    }
    assert "R-L2-05" in [r["id"] for r in langkah(kedua, "inferensi")["data"]["rule_terpicu"]]
    assert langkah(kedua, "inferensi")["data"]["pohon_alasan"]
    assert "keterangan_tindakan" in [q["nama"] for q in langkah(kedua, "kueri")["data"]["kueri"]]
    assert sesi.memori.pertanyaan_terakhir is None


def test_jawaban_tidak_menggugurkan_rule_dan_pertanyaan_tidak_diulang(db):
    sesi = Sesi(db=db, pakai_llm=False)
    sudah = []
    giliran = sesi.proses("Daunnya menghawar dari tepi daun")
    for _ in range(8):
        if giliran["jawaban"]["jenis"] != "pertanyaan":
            break
        pertanyaan = langkah(giliran, "keputusan")["data"]["pertanyaan"]
        if pertanyaan["jenis"] == "selesai":
            break
        assert pertanyaan["istilah"] not in sudah, "pertanyaan yang sama diulang"
        sudah.append(pertanyaan["istilah"])
        giliran = sesi.proses("tidak")

    assert len(sudah) >= 3
    penilaian = {r["id"]: r for r in langkah(giliran, "keputusan")["data"]["penilaian_rule"]}
    keadaan = {s["butir"]: s["keadaan"] for s in penilaian["R-L2-05"]["syarat"]}
    assert keadaan["padi:TepiLesiBergelombang"] == keadaan["padi:LendirSepertiEmbunSusu"] == "tidak ada"
    # "Tidak" atas pertanyaan uji lendir berarti ujinya belum dilakukan, bukan hasilnya negatif.
    # Jadi indikasi bakteri tetap belum diketahui dan rule ini belum boleh gugur.
    assert keadaan["padi:Bakteri"] == "belum diketahui"
    assert penilaian["R-L2-05"]["status"] == "parsial"
    assert giliran["jawaban"]["jenis"] == "pertanyaan"
    assert langkah(giliran, "keputusan")["data"]["pertanyaan"]["jenis"] == "selesai"
    assert not sesi.memori.kesimpulan["dugaan"]


def test_rule_gugur_bila_syarat_wajibnya_ditolak(db):
    sesi = Sesi(db=db, pakai_llm=False)
    sesi.proses("tanaman kerdil")
    giliran = sesi.proses("tidak ada tulang daun bengkak, tidak ada anakan berlebihan")
    penilaian = {r["id"]: r for r in langkah(giliran, "keputusan")["data"]["penilaian_rule"]}
    assert penilaian["R-L2-11"]["status"] == "gugur"   # kerdil hampa butuh tulang daun bengkak
    assert penilaian["R-L2-10"]["status"] == "gugur"   # kerdil rumput butuh anakan berlebihan
    assert penilaian["R-L2-09"]["status"] == "parsial"  # tungro masih mungkin


def test_tanpa_gejala_meminta_cerita(db):
    giliran = Sesi(db=db, pakai_llm=False).proses("halo, padi saya bermasalah")
    assert langkah(giliran, "keputusan")["data"]["pertanyaan"]["jenis"] == "pembuka"
    assert langkah(giliran, "kueri")["data"]["kueri"] == []


def test_hanya_fase_tanpa_gejala_tetap_meminta_cerita(db):
    """Regresi: fase saja pernah dijawab 'tidak ada lagi pertanyaan'."""
    giliran = Sesi(db=db, pakai_llm=False).proses("sekarang sudah fase keluar malai")
    assert langkah(giliran, "agen_db")["data"]["fakta_baru"][0]["nilai"] == "padi:KeluarMalai"
    assert langkah(giliran, "keputusan")["data"]["pertanyaan"]["jenis"] == "pembuka"


def test_info_tambahan_menambah_anjuran(db):
    sesi = Sesi(db=db, pakai_llm=False)
    sesi.proses("Daunnya menghawar dari tepi daun dan tepi lesi bergelombang")
    sebelum = set(sesi.memori.kesimpulan["rekomendasi"])
    sesi.proses("pupuk urea saya banyak sekali")
    assert set(sesi.memori.kesimpulan["rekomendasi"]) - sebelum == {"pupuk N sesuai kebutuhan dan dipecah"}


def test_memori_menyimpan_masukan_kueri_dan_jawaban(db, folder_sesi):
    sesi = Sesi(db=db, pakai_llm=False)
    sesi.proses("Daunnya menghawar dari tepi daun")
    sesi.proses("ya")
    cuplikan = sesi.memori.cuplikan()

    assert [(p["giliran"], p["peran"]) for p in cuplikan["percakapan"]] == [
        (1, "pengguna"), (1, "sistem"), (2, "pengguna"), (2, "sistem"),
    ]
    assert {k["giliran"] for k in cuplikan["kueri"]} == {1, 2}
    assert cuplikan["kesimpulan"]["dugaan"] == ["hawar daun bakteri"]
    assert len([f for f in cuplikan["fakta"] if f["properti"] == "padi:mencatatGejala"]) == 2

    tersimpan = json.loads((folder_sesi / sesi.id / "sesi.json").read_text(encoding="utf-8"))
    assert len(tersimpan["giliran"]) == 2 and tersimpan["mode_parser"] == "kata kunci"


def test_virus_dikenali_dan_diberi_alert_serologi(db):
    giliran = Sesi(db=db, pakai_llm=False).proses("daun menguning oranye dari ujung, tanaman kerdil, anakan berkurang")
    assert [b["istilah"] for b in giliran["jawaban"]["dugaan"]] == ["Tungro"]
    assert "KonfirmasiSerologi" in [b["istilah"] for b in giliran["jawaban"]["alert"]]


# ================================================================== parser LLM


class KlienPalsu:
    """Meniru Claude yang bekerja sesuai prompt: tanya skema, salah usul, perbaiki, serahkan."""

    def __init__(self):
        self.argumen = None
        self.beta = SimpleNamespace(messages=SimpleNamespace(tool_runner=self._tool_runner))

    def _tool_runner(self, **argumen):
        self.argumen = argumen
        alat = {a.name: a for a in argumen["tools"]}

        def jalankan():
            alat["skema_masukan"].call({})
            jawaban = json.loads(alat["tanya_istilah"].call({"istilah": ["padi:BercakBelahKetupat"]}))
            benar = jawaban[0]["saran"][0]
            alat["cari_istilah"].call({"frasa": "pusat bercak abu"})
            ditolak = json.loads(alat["serahkan_hasil"].call({
                "turtle": alur.AWALAN_TURTLE + "kasus:obs padi:mencatatGejala padi:BercakBelahKetupat .",
                "gejala_tidak_ada": [], "catatan": "",
            }))
            assert not ditolak["diterima"]
            diterima = json.loads(alur_serahkan(alat, benar))
            assert diterima["diterima"]
            return SimpleNamespace(stop_reason="end_turn", content=[SimpleNamespace(type="text", text="Selesai.")])

        return SimpleNamespace(until_done=jalankan)


def alur_serahkan(alat, gejala):
    return alat["serahkan_hasil"].call({
        "turtle": alur.AWALAN_TURTLE + f"kasus:obs a padi:Pengamatan ; padi:mencatatGejala {gejala}, padi:PusatBercakAbuKeputihan .",
        "gejala_tidak_ada": ["padi:HaloKuning"],
        "catatan": "Warna tepi bercak tidak jelas di foto.",
    })


def test_parser_llm_bertanya_ke_agen_db_lalu_menyerahkan_abox(db):
    klien = KlienPalsu()
    sesi = Sesi(db=db, pakai_llm=True, klien=klien)
    gambar = [{"nama": "g1-1.png", "tipe": "image/png", "data": b"\x89PNG-palsu", "url": "/x"}]
    giliran = sesi.proses("ini foto daunnya", gambar)

    # Permintaan ke model: gambar sebagai blok base64, lalu teks.
    isi = klien.argumen["messages"][0]["content"]
    assert [b["type"] for b in isi] == ["image", "text"]
    assert isi[0]["source"]["media_type"] == "image/png"
    assert klien.argumen["model"] == "claude-opus-5-5"
    assert klien.argumen["fallbacks"] == "default"
    assert {a.name for a in klien.argumen["tools"]} == {"skema_masukan", "tanya_istilah", "cari_istilah", "serahkan_hasil"}

    # Bukti komunikasi: usulan yang salah ditolak agen DB, lalu ABox yang benar diterima.
    assert giliran["mode_parser"] == "LLM"
    pertukaran = langkah(giliran, "agen_db")["data"]["pertukaran"]
    assert [p["aksi"] for p in pertukaran] == [
        "skema_masukan", "tanya_istilah", "cari_istilah", "periksa_abox", "periksa_abox", "periksa_abox",
    ]
    assert pertukaran[1]["jawaban"][0]["ada"] is False
    assert pertukaran[3]["jawaban"]["valid"] is False and pertukaran[4]["jawaban"]["valid"] is True

    # Hasilnya masuk memori dan mesin aturan menduga blas.
    assert [b["istilah"] for b in giliran["jawaban"]["dugaan"]] == ["BlasDaun"]
    assert sesi.memori.ditolak == {"padi:HaloKuning": 1}
    assert "Warna tepi bercak tidak jelas di foto." in langkah(giliran, "parser")["data"]["catatan"]


def test_parser_llm_yang_gagal_jatuh_ke_kata_kunci(db):
    def gagal(**_):
        raise alur.GalatAgen("Batas laju API tercapai.")

    klien = SimpleNamespace(beta=SimpleNamespace(messages=SimpleNamespace(tool_runner=gagal)))
    # GalatAgen dilempar dari dalam ParserLLM.urai; di sini dipicu lewat klien yang melemparnya langsung.
    giliran = Sesi(db=db, pakai_llm=True, klien=klien).proses("Daunnya menghawar dari tepi daun")
    assert giliran["mode_parser"] == "kata kunci"
    assert "Parser LLM gagal" in langkah(giliran, "parser")["data"]["catatan"][0]
    assert langkah(giliran, "agen_db")["data"]["fakta_baru"]


# ============================================================ parser OpenRouter


def _panggilan(nama, **argumen):
    return {"id": f"p-{nama}", "type": "function", "function": {"name": nama, "arguments": json.dumps(argumen)}}


def _balasan(*panggilan, teks=""):
    return {"choices": [{"message": {"role": "assistant", "content": teks, "tool_calls": list(panggilan)}}],
            "usage": {"prompt_tokens": 100, "completion_tokens": 10}}


def test_parser_openrouter_memakai_alat_dan_berhenti_setelah_abox_diterima(db):
    awalan = "@prefix padi: <http://example.org/padi#> .\n@prefix kasus: <http://example.org/kasus#> .\n"
    urutan = [
        _balasan(_panggilan("skema_masukan"), _panggilan("tanya_istilah", istilah=["padi:Ngawur"])),
        _balasan(_panggilan("serahkan_hasil", turtle=awalan + "kasus:obs padi:mencatatGejala padi:Ngawur .",
                            gejala_tidak_ada=[], catatan="")),
        _balasan(_panggilan("serahkan_hasil", turtle=awalan + "kasus:obs padi:mencatatGejala padi:BercakRuncingDuaUjung .",
                            gejala_tidak_ada=["padi:HaloKuning"], catatan="Tepi bercak tidak jelas.")),
        _balasan(teks="tidak boleh sampai ke sini"),
    ]
    terkirim = []

    def kirim(muatan):
        terkirim.append(json.loads(json.dumps(muatan)))
        return urutan[len(terkirim) - 1]

    saluran = SaluranAgenDB(db)
    parser = alur.ParserOpenRouter(saluran, model="uji/model", kirim=kirim)
    hasil = parser.urai("bercak belah ketupat", [{"tipe": "image/png", "data": b"\x89PNG"}], Memori())

    assert len(terkirim) == 3 and hasil["pemakaian"] == {"permintaan": 3, "token_masuk": 300, "token_keluar": 30}
    assert "padi:BercakRuncingDuaUjung" in hasil["turtle"]
    assert hasil["gejala_tidak_ada"] == ["padi:HaloKuning"] and hasil["catatan"] == ["Tepi bercak tidak jelas."]
    assert [c["aksi"] for c in saluran.catatan] == ["skema_masukan", "tanya_istilah", "periksa_abox", "periksa_abox"]
    # Gambar dikirim sebagai data URL, dan jawaban alat dikembalikan ke model pada putaran berikutnya.
    assert terkirim[0]["model"] == "uji/model"
    assert terkirim[0]["messages"][1]["content"][0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert [m["role"] for m in terkirim[1]["messages"]] == ["system", "user", "assistant", "tool", "tool"]
    assert json.loads(terkirim[2]["messages"][-1]["content"])["diterima"] is False


def test_abox_dengan_subjek_di_luar_kasus_ditolak(db):
    """Regresi: model pernah menulis prefix kasus: dengan https, sehingga faktanya tidak terlihat oleh rule."""
    salah = ("@prefix padi: <http://example.org/padi#> .\n@prefix kasus: <https://example.org/kasus#> .\n"
             "kasus:obs padi:mencatatGejala padi:BercakRuncingDuaUjung .")
    wadah = {}
    jawab = alur._terima_abox(SaluranAgenDB(db), wadah, salah, [], "")
    assert jawab["diterima"] is False and wadah == {}
    assert jawab["subjek_di_luar_kasus"] == ["https://example.org/kasus#obs"]
    benar = salah.replace("https://example.org/kasus#", "http://example.org/kasus#")
    assert alur._terima_abox(SaluranAgenDB(db), wadah, benar, [], "")["diterima"] is True


def test_parser_openrouter_tanpa_abox_mencatat_alasannya(db):
    parser = alur.ParserOpenRouter(SaluranAgenDB(db), model="uji/model", kirim=lambda _: _balasan(teks="Saya tidak yakin."))
    hasil = parser.urai("halo", [], Memori())
    assert hasil["turtle"] is None and hasil["catatan"][-1] == "Saya tidak yakin."


def test_sesi_memilih_openrouter_bila_kuncinya_ada(db, monkeypatch):
    monkeypatch.setattr(alur, "penyedia_llm", lambda: "openrouter")
    monkeypatch.setattr(alur, "model_llm", lambda: "uji/model")
    sesi = Sesi(db=db, pakai_llm=True)
    assert isinstance(sesi._buat_parser(SaluranAgenDB(db)), alur.ParserOpenRouter)
    assert sesi.ke_dict()["model"] == "uji/model"
    assert isinstance(Sesi(db=db, pakai_llm=False)._buat_parser(SaluranAgenDB(db)), ParserKataKunci)


AWALAN_UJI = "@prefix padi: <http://example.org/padi#> .\n@prefix kasus: <http://example.org/kasus#> .\n"


def test_parser_openrouter_menerima_riwayat_dan_foto_lama(db):
    terkirim = []

    def kirim(muatan):
        terkirim.append(json.loads(json.dumps(muatan)))
        return _balasan(_panggilan("serahkan_hasil", turtle=AWALAN_UJI, gejala_tidak_ada=[], catatan=""))

    memori = Memori()
    memori.percakapan += [
        {"giliran": 1, "peran": "pengguna", "teks": "", "gambar": 1},
        {"giliran": 1, "peran": "sistem", "teks": "Ceritakan apa yang terlihat pada daun.", "jenis": "pertanyaan"},
        {"giliran": 2, "peran": "pengguna", "teks": "daunnya kuning jingga", "gambar": 0},
        {"giliran": 2, "peran": "sistem", "teks": "Apakah terlihat kerdil?", "jenis": "pertanyaan"},
        {"giliran": 3, "peran": "pengguna", "teks": "warna itu mulai dari ujung daun", "gambar": 0},
    ]
    memori.gambar.append({"giliran": 1, "nama": "g1-1.png", "tipe": "image/png", "data": b"\x89PNG"})
    alur.ParserOpenRouter(SaluranAgenDB(db), model="uji/model", kirim=kirim).urai(
        "warna itu mulai dari ujung daun", [], memori)

    sistem, pengguna = terkirim[0]["messages"][0]["content"], terkirim[0]["messages"][1]["content"]
    # Riwayat ikut dikirim, tetapi masukan giliran ini tidak diulang di dalamnya.
    assert "daunnya kuning jingga" in sistem and "(hanya foto)" in sistem
    assert sistem.count("warna itu mulai dari ujung daun") == 0
    # Foto giliran pertama dikirim ulang, diberi keterangan asalnya.
    assert "giliran 1" in pengguna[0]["text"]
    assert pengguna[1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert pengguna[-1]["text"] == "warna itu mulai dari ujung daun"


def test_calon_gejala_ditanyakan_lalu_dicatat_tanpa_model(db, monkeypatch):
    panggilan = []

    def kirim(muatan):
        panggilan.append(muatan)
        return _balasan(_panggilan(
            "serahkan_hasil", turtle=AWALAN_UJI, gejala_tidak_ada=[],
            perlu_dipastikan=["padi:DaunKuningJinggaDariUjung", "padi:Ngawur"],
            catatan="Warna terlihat, asal mulainya belum jelas. Apakah mulai dari ujung?"))

    sesi = Sesi(db=db, pakai_llm=True)
    monkeypatch.setattr(sesi, "_buat_parser",
                        lambda saluran: alur.ParserOpenRouter(saluran, model="uji/model", kirim=kirim))

    # Calon yang tidak ada di basis data ditolak agen DB; parser palsu ini tidak memperbaikinya.
    pertama = sesi.proses("daunnya kuning jingga")
    assert langkah(pertama, "parser")["data"]["perlu_dipastikan"] == []

    def kirim_benar(muatan):
        panggilan.append(muatan)
        return _balasan(_panggilan(
            "serahkan_hasil", turtle=AWALAN_UJI, gejala_tidak_ada=[],
            perlu_dipastikan=["padi:DaunKuningJinggaDariUjung"],
            catatan="Warna terlihat, asal mulainya belum jelas."))

    monkeypatch.setattr(sesi, "_buat_parser",
                        lambda saluran: alur.ParserOpenRouter(saluran, model="uji/model", kirim=kirim_benar))
    kedua = sesi.proses("pokoknya kuning jingga")
    tanya = kedua["jawaban"]["pertanyaan"]
    assert (tanya["jenis"], tanya["istilah"], tanya["asal"]) == ("gejala", "padi:DaunKuningJinggaDariUjung", "parser")
    # Catatan parser tinggal di jejak bukti, tidak ikut ke jawaban.
    assert "Catatan" not in kedua["jawaban"]["teks"] and "asal mulainya" not in kedua["jawaban"]["teks"]
    assert langkah(kedua, "parser")["data"]["catatan"] == ["Warna terlihat, asal mulainya belum jelas."]
    assert langkah(kedua, "parser")["data"]["ingatan_dikirim"]["pesan_sebelumnya"] == 2
    assert (KASUS.obs, PADI.mencatatGejala, PADI.DaunKuningJinggaDariUjung) not in sesi.memori.fakta

    # Jawaban "ya" dicatat langsung: model tidak dipanggil lagi, dan gejalanya baru sekarang menjadi fakta.
    sebelum = len(panggilan)
    ketiga = sesi.proses("ya")
    assert ketiga["mode_parser"] == "jawaban langsung" and len(panggilan) == sebelum
    assert (KASUS.obs, PADI.mencatatGejala, PADI.DaunKuningJinggaDariUjung) in sesi.memori.fakta
    assert {"jenis": "gejala", "istilah": "padi:DaunKuningJinggaDariUjung",
            "label": "daun kuning jingga dari ujung"} in ketiga["jawaban"]["tercatat"]
    assert sesi.memori.calon == []


def test_pertanyaan_pembuka_tidak_diulang_dan_ingatan_ditampilkan(db):
    sesi = Sesi(db=db, pakai_llm=False)
    pertama = sesi.proses("halo, padi saya bermasalah")
    kedua = sesi.proses("sekarang sudah fase keluar malai")
    ketiga = sesi.proses("saya bingung")
    assert pertama["jawaban"]["pertanyaan"]["jenis"] == "pembuka"
    assert kedua["jawaban"]["pertanyaan"]["teks"] != pertama["jawaban"]["pertanyaan"]["teks"]
    assert ketiga["jawaban"]["pertanyaan"]["teks"] != pertama["jawaban"]["pertanyaan"]["teks"]
    assert kedua["jawaban"]["teks"].startswith("Sudah dicatat: pada fase keluar malai.")
    assert kedua["jawaban"]["tercatat"] == [
        {"jenis": "atribut", "istilah": "padi:padaFase", "label": "pada fase keluar malai"}]


# ========================================================================= API


@pytest.fixture()
def klien_api(db, monkeypatch):
    from fastapi.testclient import TestClient

    from app import server

    monkeypatch.setattr(server, "_db", db)
    monkeypatch.setattr(alur, "llm_tersedia", lambda: False)
    server._sesi.clear()
    return TestClient(server.app)


def test_api_alur_lengkap(klien_api):
    status = klien_api.get("/api/status").json()
    assert status["parser"]["mode"] == "kata kunci"
    assert (status["basis_data"]["kelas"], status["basis_data"]["properti"], status["rules"]) == (32, 54, 40)

    sesi = klien_api.post("/api/sesi").json()
    alamat = f"/api/sesi/{sesi['id']}"
    assert klien_api.post(f"{alamat}/pesan", data={"teks": ""}).status_code == 400

    giliran = klien_api.post(f"{alamat}/pesan", data={"teks": "Daunnya menghawar dari tepi daun"}).json()
    assert giliran["nomor"] == 1 and giliran["jawaban"]["jenis"] == "pertanyaan"
    assert [l["kunci"] for l in giliran["langkah"]] == KUNCI_LANGKAH

    assert klien_api.post(f"{alamat}/pesan", data={"teks": "ya"}).json()["jawaban"]["jenis"] == "rekomendasi"
    assert len(klien_api.get(alamat).json()["giliran"]) == 2
    assert klien_api.get("/api/sesi/tidak-ada").status_code == 404
    assert klien_api.post(f"{alamat}/pesan", data={"teks": "x" * 4001}).status_code == 400


def test_antarmuka_web_disajikan(klien_api):
    beranda = klien_api.get("/")
    assert beranda.status_code == 200 and "/web/app.js" in beranda.text
    assert klien_api.get("/web/app.js").status_code == 200
    assert klien_api.get("/web/gaya.css").status_code == 200


def test_api_kiriman_ulang_tidak_menggandakan_giliran(klien_api):
    sesi = klien_api.post("/api/sesi").json()
    alamat = f"/api/sesi/{sesi['id']}"
    pertama = klien_api.post(f"{alamat}/pesan", data={"teks": "daun ada bercak belah ketupat", "kunci": "k-1"}).json()
    ulang = klien_api.post(f"{alamat}/pesan", data={"teks": "daun ada bercak belah ketupat", "kunci": "k-1"}).json()
    assert ulang["nomor"] == pertama["nomor"] == 1
    assert len(klien_api.get(alamat).json()["giliran"]) == 1
    # Kunci lain, atau tanpa kunci, tetap giliran baru.
    assert klien_api.post(f"{alamat}/pesan", data={"teks": "fase anakan", "kunci": "k-2"}).json()["nomor"] == 2
    assert klien_api.post(f"{alamat}/pesan", data={"teks": "fase anakan"}).json()["nomor"] == 3


def test_api_catatan_klien(klien_api, capsys):
    jawab = klien_api.post("/api/catatan-klien", json={"peristiwa": "kirim-gagal", "rincian": "TypeError: Failed\nto fetch"})
    assert jawab.status_code == 204
    assert "KLIEN kirim-gagal | TypeError: Failed to fetch" in capsys.readouterr().out
    assert klien_api.post("/api/catatan-klien", json={"peristiwa": "x" * 41}).status_code == 422


def test_api_unggah_gambar(klien_api, folder_sesi):
    sesi = klien_api.post("/api/sesi").json()
    alamat = f"/api/sesi/{sesi['id']}"

    giliran = klien_api.post(
        f"{alamat}/pesan", data={"teks": "ada bercak belah ketupat"},
        files=[("gambar", ("../../jahat.png", b"\x89PNG-palsu", "image/png"))],
    ).json()
    gambar = giliran["masukan"]["gambar"]
    # Nama berkas dibuat server, jadi nama berbahaya dari pengguna tidak dipakai sebagai jalur.
    assert gambar == [{"nama": "g1-1.png", "tipe": "image/png", "url": f"{alamat}/gambar/g1-1.png"}]
    assert (folder_sesi / sesi["id"] / "gambar" / "g1-1.png").read_bytes() == b"\x89PNG-palsu"
    assert klien_api.get(gambar[0]["url"]).content == b"\x89PNG-palsu"

    assert klien_api.get(f"{alamat}/gambar/..%2Fsesi.json").status_code == 404
    tolak = klien_api.post(f"{alamat}/pesan", data={"teks": "x"}, files=[("gambar", ("a.txt", b"x", "text/plain"))])
    assert tolak.status_code == 400
