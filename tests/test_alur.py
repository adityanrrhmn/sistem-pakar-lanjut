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
